"""OrbitEscrow — Time-Locked Micro-Escrow for Cross-Border Freelance Deliverables on Stellar.

Testnet prototype for $50-$500-equivalent cross-border digital deliverables:
a client (poster) locks XLM until a deadline; the freelancer (worker) can
claim, and the poster can reclaim only after the deadline if unclaimed.
Deterministic time settlement only — no delivery judgement, no arbiter.

A poster locks XLM in a claimable balance with two claimants:

* the worker agent, with an unconditional predicate -- it can claim the
  moment the work is delivered;
* the poster, with predicate NOT(before(refund_time)) -- it can only
  reclaim the funds after the deadline if the worker never claimed.

Whichever claim lands first wins; the balance is consumed atomically by
the network, so double-spend / double-claim is impossible. No custodian,
no smart contract to audit: the escrow rules are enforced by the Stellar
protocol itself (claimable balances, CAP-23).

The SHA-256 of the task specification is attached as the transaction
memo, as a truncated reference (22 hex chars, 88-bit prefix) to the agreed terms; it is a pointer, not a full on-chain proof.
"""

from __future__ import annotations

import hashlib
import re
import time
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext

import requests
from stellar_sdk import (
    Asset,
    Claimant,
    ClaimPredicate,
    Keypair,
    Network,
    Server,
    TransactionBuilder,
)

HORIZON_TESTNET = "https://horizon-testnet.stellar.org"
HORIZON_MAINNET = "https://horizon.stellar.org"
FRIENDBOT = "https://friendbot.stellar.org"
BASE_FEE = 1000  # stroops; comfortably above the 100-stroop minimum

MAX_REFUND_WINDOW_SECONDS = 90 * 24 * 3600  # 90-day cap (Neon P0)
MIN_REFUND_WINDOW_SECONDS = 1

class EscrowError(Exception):
    """Typed error with stable machine-readable code for UI/CLI."""
    code = "ESCROW_ERROR"
    def __init__(self, message, code=None):
        super().__init__(message)
        if code: self.code = code

class ValidationError(EscrowError, ValueError):
    code = "VALIDATION_ERROR"

# --- Deterministic state machine (pure, offline-testable) ---
# States: FUNDED -> CLAIMED (worker, any time) | REFUNDED (poster, >=deadline)
# Terminal states are absorbing: no transition out (no double-claim locally;
# on-chain the claimable balance is consumed atomically by first claim).
STATES = ("FUNDED", "CLAIMED", "REFUNDED")
def escrow_state(now_unix: int, refund_after_unix: int, settled: str | None = None) -> dict:
    """Return who may claim at `now_unix`. Pure function, no network.
    Boundary: poster refund unlocks at now >= refund_after_unix (matches
    NOT(before(t)) predicate); worker unconditional at all times while FUNDED.
    After deadline BOTH may claim -> race=True, first landed wins."""
    if settled is not None:
        if settled not in ("CLAIMED", "REFUNDED"):
            raise ValidationError(f"unknown settled state: {settled!r}", "BAD_STATE")
        return {"state": settled, "worker_can_claim": False,
                "poster_can_claim": False, "race": False, "terminal": True}
    poster = now_unix >= refund_after_unix
    return {"state": "FUNDED", "worker_can_claim": True,
            "poster_can_claim": poster, "race": poster, "terminal": False,
            "seconds_until_refund": max(0, refund_after_unix - now_unix)}

def validate_refund_window(seconds) -> int:
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise ValidationError("refund window must be int seconds", "BAD_WINDOW_TYPE")
    if seconds < MIN_REFUND_WINDOW_SECONDS:
        raise ValidationError("refund window must be positive", "BAD_WINDOW")
    if seconds > MAX_REFUND_WINDOW_SECONDS:
        raise ValidationError("refund window exceeds 90-day cap", "WINDOW_TOO_LONG")
    return seconds

def validate_balance_id(balance_id) -> str:
    if not isinstance(balance_id, str) or not re.fullmatch(r"[0-9a-fA-F]{72}", balance_id.strip()):
        raise ValidationError("balance_id must be 72 hex chars", "BAD_BALANCE_ID")
    return balance_id.strip().lower()

# --- Optimistic Release state machine (Neon 70-point variant) ---
# Fixed three-phase schedule, partitioned by claim predicates so the two
# claimants' windows never overlap (no race, unlike the base escrow):
#   LOCKED   now < dispute_start            neither can claim (delivery window)
#   REVIEW   dispute_start <= now < release poster only (dispute = reclaim)
#   RELEASE  release_after <= now           worker only (optimistic release:
#                                           silence during REVIEW pays worker)
#   CLAIMED / REFUNDED                      terminal, absorbing
# Predicates: worker NOT(before(release_after));
#             poster AND(NOT(before(dispute_start)), before(release_after)).
# Honest limit: delivery/quality is still off-chain. In REVIEW the poster
# can reclaim for any reason; the worker's protection is that the poster
# cannot reclaim during LOCKED, and cannot block release after REVIEW.
OPTIMISTIC_STATES = ("LOCKED", "REVIEW", "RELEASE", "CLAIMED", "REFUNDED")

def _validate_unix(value, label):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"{label} must be int unix seconds", "BAD_TIMESTAMP_TYPE")
    if value <= 0:
        raise ValidationError(f"{label} must be positive", "BAD_TIMESTAMP")
    return value

def validate_optimistic_schedule(dispute_start_unix, release_after_unix):
    dispute = _validate_unix(dispute_start_unix, "dispute_start_unix")
    release = _validate_unix(release_after_unix, "release_after_unix")
    if dispute >= release:
        raise ValidationError("dispute window must start before release", "BAD_SCHEDULE")
    if release - dispute > MAX_REFUND_WINDOW_SECONDS:
        raise ValidationError("review window exceeds 90-day cap", "WINDOW_TOO_LONG")
    return dispute, release

def optimistic_state(now_unix: int, dispute_start_unix: int,
                     release_after_unix: int, settled: str | None = None) -> dict:
    """Who may claim under Optimistic Release at `now_unix`. Pure, offline.
    Boundaries match predicate semantics: before(t) holds iff ledger
    time < t, so REVIEW is [dispute_start, release_after) and RELEASE
    starts exactly at release_after. race is always False by construction."""
    _validate_unix(now_unix, "now_unix")
    dispute, release = validate_optimistic_schedule(dispute_start_unix, release_after_unix)
    if settled is not None:
        if settled not in ("CLAIMED", "REFUNDED"):
            raise ValidationError(f"unknown settled state: {settled!r}", "BAD_STATE")
        return {"state": settled, "worker_can_claim": False,
                "poster_can_claim": False, "poster_can_dispute": False,
                "race": False, "terminal": True,
                "seconds_until_review": 0, "seconds_until_release": 0}
    if now_unix < dispute:
        state, worker, poster = "LOCKED", False, False
    elif now_unix < release:
        state, worker, poster = "REVIEW", False, True
    else:
        state, worker, poster = "RELEASE", True, False
    return {"state": state, "worker_can_claim": worker,
            "poster_can_claim": poster, "poster_can_dispute": poster,
            "race": False, "terminal": False,
            "seconds_until_review": max(0, dispute - now_unix),
            "seconds_until_release": max(0, release - now_unix)}


@dataclass
class EscrowReceipt:
    balance_id: str
    tx_hash: str
    poster: str
    worker: str
    amount_xlm: str
    refund_after_unix: int
    task_sha256: str
    asset: str = "native"  # "native" or "CODE:ISSUER" for issued assets
    dispute_start_unix: int | None = None  # optimistic only
    release_after_unix: int | None = None  # optimistic only


class OrbitEscrow:
    def __init__(self, network: str = "testnet"):
        if network == "testnet":
            self.server = Server(HORIZON_TESTNET)
            self.passphrase = Network.TESTNET_NETWORK_PASSPHRASE
        elif network == "mainnet":
            self.server = Server(HORIZON_MAINNET)
            self.passphrase = Network.PUBLIC_NETWORK_PASSPHRASE
        else:
            raise ValueError("network must be 'testnet' or 'mainnet'")
        self.network = network

    # -- accounts ------------------------------------------------------
    @staticmethod
    def new_account() -> Keypair:
        return Keypair.random()

    def fund_testnet(self, public_key: str) -> dict:
        if self.network != "testnet":
            raise RuntimeError("friendbot funding is testnet-only")
        resp = requests.get(FRIENDBOT, params={"addr": public_key}, timeout=30)
        resp.raise_for_status()
        return resp.json()

    def balance_xlm(self, public_key: str) -> str:
        account = self.server.accounts().account_id(public_key).call()
        for bal in account["balances"]:
            if bal["asset_type"] == "native":
                return bal["balance"]
        return "0"

    # -- escrow lifecycle ----------------------------------------------
    @staticmethod
    def task_digest(task_spec: str) -> str:
        return hashlib.sha256(task_spec.encode("utf-8")).hexdigest()

    @staticmethod
    def build_claimants(worker: str, poster: str, refund_after_unix: int) -> list[Claimant]:
        return [
            Claimant(worker, ClaimPredicate.predicate_unconditional()),
            Claimant(
                poster,
                ClaimPredicate.predicate_not(
                    ClaimPredicate.predicate_before_absolute_time(refund_after_unix)
                ),
            ),
        ]

    @staticmethod
    def build_optimistic_claimants(worker: str, poster: str,
                                   dispute_start_unix: int,
                                   release_after_unix: int) -> list[Claimant]:
        """Optimistic Release predicates: disjoint windows, no race.
        Worker only at/after release; poster only inside the review window."""
        OrbitEscrow.validate_public_key(worker, "worker public key")
        OrbitEscrow.validate_public_key(poster, "poster public key")
        if worker == poster:
            raise ValidationError("worker and poster must differ", "SAME_PARTY")
        dispute, release = validate_optimistic_schedule(dispute_start_unix, release_after_unix)
        return [
            Claimant(worker, ClaimPredicate.predicate_not(
                ClaimPredicate.predicate_before_absolute_time(release))),
            Claimant(poster, ClaimPredicate.predicate_and(
                ClaimPredicate.predicate_not(
                    ClaimPredicate.predicate_before_absolute_time(dispute)),
                ClaimPredicate.predicate_before_absolute_time(release))),
        ]

    @staticmethod
    def validate_amount(amount_xlm: str) -> Decimal:
        if not isinstance(amount_xlm, str) or not re.fullmatch(r"[0-9]+(\.[0-9]{1,7})?", amount_xlm.strip()):
            raise ValueError("amount must be decimal string, max 7 decimal places, no exponent/sign")
        try:
            with localcontext() as ctx:
                ctx.prec = 28
                amt = Decimal(amount_xlm.strip())
        except InvalidOperation: raise ValueError("invalid amount")
        if amt<=0 or amt>Decimal(100000000000): raise ValueError("amount out of range")
        return amt
    @staticmethod
    def validate_public_key(pk: str, label="public key") -> str:
        # StrKey check if available, else format check
        try:
            from stellar_sdk import StrKey
            if not StrKey.is_valid_ed25519_public_key(pk): raise ValueError(f"invalid {label}")
        except ImportError:
            if not re.fullmatch(r"G[A-Z2-7]{55}", pk or ""): raise ValueError(f"invalid {label}")
        return pk
    def _validate_create_inputs(self, worker_public, amount_xlm, task_spec):
        amt = self.validate_amount(amount_xlm)
        self.validate_public_key(worker_public, "worker public key")
        if not isinstance(task_spec, str) or not task_spec.strip():
            raise ValidationError("task_spec must be non-empty", "EMPTY_TASK")
        if len(task_spec.encode("utf-8")) > 100_000:
            raise ValidationError("task_spec too large", "TASK_TOO_LARGE")
        with localcontext() as ctx:
            ctx.prec = 28
            return format(amt.normalize(), "f")

    @staticmethod
    def parse_asset(asset_code: str | None = None,
                    asset_issuer: str | None = None) -> Asset:
        """Native XLM by default; issued asset (e.g. USDC/tUSD) when both
        code and issuer are given. Rejects half-specified assets offline."""
        if asset_code is None and asset_issuer is None:
            return Asset.native()
        if not asset_code or not asset_issuer:
            raise ValidationError(
                "asset_code and asset_issuer must be given together",
                "BAD_ASSET")
        if not re.fullmatch(r"[A-Za-z0-9]{1,12}", asset_code):
            raise ValidationError("asset_code must be 1-12 alphanumeric chars",
                                  "BAD_ASSET_CODE")
        OrbitEscrow.validate_public_key(asset_issuer, "asset issuer")
        return Asset(asset_code, asset_issuer)

    @staticmethod
    def asset_label(asset: Asset) -> str:
        return "native" if asset.is_native() else f"{asset.code}:{asset.issuer}"

    def has_trustline(self, public_key: str, asset: Asset) -> bool:
        if asset.is_native():
            return True
        account = self.server.accounts().account_id(public_key).call()
        return any(b.get("asset_code") == asset.code
                   and b.get("asset_issuer") == asset.issuer
                   for b in account["balances"])

    def add_trustline(self, secret: str, asset: Asset) -> str:
        kp = Keypair.from_secret(secret)
        source = self.server.load_account(kp.public_key)
        tx = (TransactionBuilder(source, self.passphrase, base_fee=BASE_FEE)
              .append_change_trust_op(asset=asset)
              .set_timeout(120).build())
        tx.sign(kp)
        return self.server.submit_transaction(tx)["hash"]

    def pay(self, secret: str, destination: str, amount: str,
            asset: Asset) -> str:
        """Plain payment; used to fund a poster with an issued asset."""
        self.validate_amount(amount)
        self.validate_public_key(destination, "destination")
        kp = Keypair.from_secret(secret)
        source = self.server.load_account(kp.public_key)
        tx = (TransactionBuilder(source, self.passphrase, base_fee=BASE_FEE)
              .append_payment_op(destination=destination, amount=amount,
                                 asset=asset)
              .set_timeout(120).build())
        tx.sign(kp)
        return self.server.submit_transaction(tx)["hash"]

    def _submit_create(self, poster_secret, worker_public, amount_xlm,
                       task_spec, claimants, receipt_deadline_unix,
                       asset: Asset | None = None,
                       dispute_start_unix: int | None = None,
                       release_after_unix: int | None = None) -> EscrowReceipt:
        asset = asset or Asset.native()
        poster = Keypair.from_secret(poster_secret)
        if worker_public == poster.public_key:
            raise ValueError("worker and poster must differ")
        digest = self.task_digest(task_spec)
        source = self.server.load_account(poster.public_key)
        builder = (
            TransactionBuilder(source, self.passphrase, base_fee=BASE_FEE)
            .add_text_memo(f"orbit:{digest[:22]}")  # 28-byte memo limit
            .append_create_claimable_balance_op(
                asset=asset, amount=amount_xlm, claimants=claimants)
        )
        if dispute_start_unix is not None:
            # Never land already in REVIEW/RELEASE: tx must expire
            # before the dispute window opens (Sol round-5 audit).
            if int(time.time()) >= dispute_start_unix:
                raise ValidationError(
                    "delivery window expired before submit; use a longer window",
                    "WINDOW_EXPIRED")
            builder = builder.add_time_bounds(0, dispute_start_unix - 1)
        else:
            builder = builder.set_timeout(120)
        tx = builder.build()
        tx.sign(poster)
        try:
            resp = self.server.submit_transaction(tx)
        except Exception as e:
            # Ambiguous: Horizon may have accepted it. Surface the hash
            # so a retry does not lock funds twice (Sol round-5 audit).
            raise RuntimeError(
                f"submit outcome unknown for tx {tx.hash_hex()}; check "
                f"that hash on Horizon before retrying: {e}") from e
        balance_id = self._balance_id_from_tx(resp["hash"], poster.public_key, amount_xlm, worker_public)
        return EscrowReceipt(balance_id=balance_id, tx_hash=resp["hash"],
            poster=poster.public_key, worker=worker_public, amount_xlm=amount_xlm,
            refund_after_unix=receipt_deadline_unix, task_sha256=digest,
            asset=self.asset_label(asset),
            dispute_start_unix=dispute_start_unix,
            release_after_unix=release_after_unix)

    def create_escrow(self, poster_secret: str, worker_public: str,
                      amount_xlm: str, refund_after_seconds: int,
                      task_spec: str, asset_code: str | None = None,
                      asset_issuer: str | None = None) -> EscrowReceipt:
        validate_refund_window(refund_after_seconds)
        asset = self.parse_asset(asset_code, asset_issuer)
        amount_xlm = self._validate_create_inputs(worker_public, amount_xlm, task_spec)
        poster_public = Keypair.from_secret(poster_secret).public_key
        refund_after = int(time.time()) + refund_after_seconds
        return self._submit_create(poster_secret, worker_public, amount_xlm, task_spec,
            self.build_claimants(worker_public, poster_public, refund_after),
            refund_after, asset)

    def create_optimistic_escrow(self, poster_secret: str, worker_public: str,
                                 amount_xlm: str, delivery_seconds: int,
                                 review_seconds: int, task_spec: str,
                                 asset_code: str | None = None,
                                 asset_issuer: str | None = None) -> EscrowReceipt:
        """Optimistic Release: LOCKED delivery window, then REVIEW dispute
        window (poster only), then RELEASE (worker only). Receipt's
        refund_after_unix carries release_after. Run live on testnet
        2026-12-27 (optimistic_demo.py); predicate/state logic also
        offline-tested (test_optimistic_release.py)."""
        validate_refund_window(delivery_seconds)
        validate_refund_window(review_seconds)
        asset = self.parse_asset(asset_code, asset_issuer)
        amount_xlm = self._validate_create_inputs(worker_public, amount_xlm, task_spec)
        poster_public = Keypair.from_secret(poster_secret).public_key
        dispute_start = int(time.time()) + delivery_seconds
        release_after = dispute_start + review_seconds
        return self._submit_create(poster_secret, worker_public, amount_xlm, task_spec,
            self.build_optimistic_claimants(worker_public, poster_public,
                                            dispute_start, release_after),
            release_after, asset,
            dispute_start_unix=dispute_start,
            release_after_unix=release_after)

    def _balance_id_from_tx(self, tx_hash: str, sponsor: str, amount_xlm=None, worker=None) -> str:
        """Deterministic: the balance_id on this tx's own
        claimable_balance_created effect. Retries briefly for Horizon
        ingestion lag; never guesses from sponsor/amount matching."""
        last_err = None
        for attempt in range(5):
            try:
                eff = self.server.effects().for_transaction(tx_hash).call()
                for rec in eff.get("_embedded", {}).get("records", []):
                    if rec.get("type") == "claimable_balance_created" and rec.get("balance_id"):
                        return rec["balance_id"]
                last_err = "effect not visible yet"
            except Exception as e:  # noqa: BLE001 - retry ingestion lag
                last_err = str(e)
            if attempt < 4:
                time.sleep(2)
        raise RuntimeError(
            f"claimable balance_id for tx {tx_hash} not found on its "
            f"effects ({last_err}); check Horizon manually, do not guess")

    def claim(self, claimant_secret: str, balance_id: str) -> str:
        """Claim an escrow (worker delivery path, or poster refund path
        once the deadline has passed). Returns the transaction hash."""
        balance_id = validate_balance_id(balance_id)
        claimant = Keypair.from_secret(claimant_secret)
        source = self.server.load_account(claimant.public_key)
        tx = (
            TransactionBuilder(source, self.passphrase, base_fee=BASE_FEE)
            .append_claim_claimable_balance_op(balance_id=balance_id)
            .set_timeout(120)
            .build()
        )
        tx.sign(claimant)
        resp = self.server.submit_transaction(tx)
        return resp["hash"]

    def escrow_status(self, balance_id: str) -> dict | None:
        """Return the live claimable-balance record, or None once claimed."""
        balance_id = validate_balance_id(balance_id)
        try:
            return self.server.claimable_balances().claimable_balance(balance_id).call()
        except Exception as e:
            status=getattr(e,"status",None) or getattr(getattr(e,"response",None),"status_code",None)
            if status==404: return None
            raise RuntimeError(f"status lookup failed (not claimed/unknown): {e}") from e
