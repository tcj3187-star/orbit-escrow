"""Mocked-Horizon tests for network paths (no real network).

Covers fund/balance/trustline/pay/create/claim/status and the
balance-id fallback, using a fake server that records submissions.
"""
from unittest.mock import MagicMock, patch

import pytest
from stellar_sdk import Account, Asset, Keypair

import orbit_escrow
from orbit_escrow import OrbitEscrow

POSTER = Keypair.random()
WORKER = Keypair.random()
ISSUER = Keypair.random()
BALANCE_ID = "00000000" + "ab" * 32


class FakeCall:
    def __init__(self, payload):
        self.payload = payload

    def call(self):
        return self.payload


class FakeServer:
    def __init__(self):
        self.submitted = []
        self.account_payload = {"balances": [
            {"asset_type": "native", "balance": "9999.5"},
            {"asset_code": "tUSD", "asset_issuer": ISSUER.public_key,
             "balance": "100"},
        ]}
        self.ops_payload = {"_embedded": {"records": [
            {"type": "claimable_balance_created", "balance_id": BALANCE_ID}]}}
        self.cb_payload = {"_embedded": {"records": []}}
        self.status_payload = {"id": BALANCE_ID, "amount": "25.0000000"}

    def load_account(self, public_key):
        return Account(public_key, 123456)

    def submit_transaction(self, tx):
        self.submitted.append(tx)
        return {"hash": "cd" * 32}

    def accounts(self):
        m = MagicMock()
        m.account_id.return_value = FakeCall(self.account_payload)
        return m

    def effects(self):
        m = MagicMock()
        m.for_transaction.return_value = FakeCall(self.ops_payload)
        return m

    def claimable_balances(self):
        m = MagicMock()
        chain = m.for_sponsor.return_value.order.return_value.limit.return_value
        chain.call.return_value = self.cb_payload
        m.claimable_balance.return_value = FakeCall(self.status_payload)
        return m


@pytest.fixture()
def esc():
    e = OrbitEscrow("testnet")
    e.server = FakeServer()
    return e


def test_fund_testnet_and_mainnet_guard(esc):
    with patch.object(orbit_escrow.requests, "get") as get:
        get.return_value.json.return_value = {"successful": True}
        assert esc.fund_testnet(POSTER.public_key) == {"successful": True}
    main = OrbitEscrow("mainnet")
    with pytest.raises(RuntimeError):
        main.fund_testnet(POSTER.public_key)


def test_balance_and_trustline(esc):
    assert esc.balance_xlm(POSTER.public_key) == "9999.5"
    asset = OrbitEscrow.parse_asset("tUSD", ISSUER.public_key)
    assert esc.has_trustline(POSTER.public_key, asset) is True
    assert esc.has_trustline(POSTER.public_key, Asset.native()) is True
    other = OrbitEscrow.parse_asset("EURC", ISSUER.public_key)
    assert esc.has_trustline(POSTER.public_key, other) is False
    esc.server.account_payload = {"balances": []}
    assert esc.balance_xlm(POSTER.public_key) == "0"


def test_add_trustline_and_pay(esc):
    asset = OrbitEscrow.parse_asset("tUSD", ISSUER.public_key)
    assert esc.add_trustline(POSTER.secret, asset) == "cd" * 32
    assert esc.pay(ISSUER.secret, POSTER.public_key, "100", asset) == "cd" * 32
    ops = [type(tx.transaction.operations[0]).__name__ for tx in esc.server.submitted]
    assert ops == ["ChangeTrust", "Payment"]


def test_create_optimistic_and_claim_mocked(esc):
    r = esc.create_optimistic_escrow(
        POSTER.secret, WORKER.public_key, "25", 60, 60, "task",
        asset_code="tUSD", asset_issuer=ISSUER.public_key)
    assert r.balance_id == BALANCE_ID
    assert r.asset == f"tUSD:{ISSUER.public_key}"
    tx = esc.server.submitted[0]
    assert type(tx.transaction.operations[0]).__name__ == "CreateClaimableBalance"
    assert len(tx.transaction.operations[0].claimants) == 2
    assert esc.claim(WORKER.secret, BALANCE_ID) == "cd" * 32
    assert type(esc.server.submitted[1].transaction.operations[0]).__name__ == \
        "ClaimClaimableBalance"


def test_create_base_mocked(esc):
    r = esc.create_escrow(POSTER.secret, WORKER.public_key, "10", 3600, "t")
    assert r.asset == "native" and r.balance_id == BALANCE_ID


def test_balance_id_never_guesses(esc, monkeypatch):
    monkeypatch.setattr("orbit_escrow.time.sleep", lambda *_: None)
    esc.server.ops_payload = {"_embedded": {"records": []}}
    # Even a perfect sponsor/amount/claimant match must not be guessed.
    esc.server.cb_payload = {"_embedded": {"records": [
        {"id": BALANCE_ID, "sponsor": POSTER.public_key, "amount": "25.0",
         "claimants": [{"destination": WORKER.public_key},
                       {"destination": POSTER.public_key}]}]}}
    with pytest.raises(RuntimeError):
        esc._balance_id_from_tx("cd" * 32, POSTER.public_key, "25",
                                WORKER.public_key)


def test_escrow_status_mocked(esc):
    assert esc.escrow_status(BALANCE_ID)["id"] == BALANCE_ID


def test_optimistic_receipt_schedule_and_time_bounds(esc):
    receipt = esc.create_optimistic_escrow(
        POSTER.secret, WORKER.public_key, "10", 3600, 86400, "task")
    assert receipt.dispute_start_unix is not None
    assert receipt.release_after_unix == receipt.dispute_start_unix + 86400
    assert receipt.refund_after_unix == receipt.release_after_unix
    tx = esc.server.submitted[-1].transaction
    assert tx.preconditions.time_bounds.max_time == receipt.dispute_start_unix - 1


def test_ambiguous_submit_surfaces_hash(esc):
    def boom(tx):
        raise ConnectionError("timeout")
    esc.server.submit_transaction = boom
    with pytest.raises(RuntimeError, match="outcome unknown for tx [0-9a-f]{64}"):
        esc.create_escrow(POSTER.secret, WORKER.public_key, "10", 3600, "task")
