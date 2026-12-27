"""Automated negative / adversarial tests (offline, no network).

Every case here must fail *before* any Horizon call, or fail loudly
instead of guessing. Run: .venv/bin/python -m pytest test_negative_cases.py -q
"""
from unittest.mock import MagicMock

import pytest
from stellar_sdk import Keypair
from stellar_sdk.exceptions import Ed25519SecretSeedInvalidError

from orbit_escrow import OrbitEscrow, ValidationError

WORKER = "GAAZI4TCR3TY5OJHCTJC2A4QSY6CJWJH5IAJTGKIN2ER7LBNVKOCCWN7"
POSTER = "GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5"


def bare_escrow(network="testnet"):
    """OrbitEscrow with a mock server: any network use is observable."""
    esc = OrbitEscrow.__new__(OrbitEscrow)
    esc.network = network
    esc.server = MagicMock()
    esc.passphrase = "mock-passphrase"
    return esc


# --- amount validation -------------------------------------------------
@pytest.mark.parametrize("bad", [
    None, 5, 5.0, True, "", "   ", "0", "0.0000000", "-1", "-0.5", "+1",
    "1e3", "1E-3", "0.00000001", "1.", ".5", "1,000", "1_000", "NaN",
    "inf", "-inf", "abc", "1 2", "0x10", "100000000001",
    "999999999999999999999", "1.12345678", "٢٥",
])
def test_amount_rejects_bad(bad):
    with pytest.raises(ValueError):
        OrbitEscrow.validate_amount(bad)


@pytest.mark.parametrize("good,expected", [
    ("0.0000001", "0.0000001"), ("25", "25"), ("25.5", "25.5"),
    ("100000000000", "100000000000"), (" 10.25 ", "10.25"),
])
def test_amount_accepts_boundaries(good, expected):
    from decimal import Decimal
    assert OrbitEscrow.validate_amount(good) == Decimal(expected)


# --- public key validation ---------------------------------------------
@pytest.mark.parametrize("bad", [
    None, "", "GXXX", WORKER.lower(), WORKER[:-1], WORKER + "A",
    "S" + WORKER[1:], WORKER[:55] + ("A" if WORKER[55] != "A" else "B"),
    " " + WORKER, WORKER + " ", 12345,
])
def test_public_key_rejects_bad(bad):
    with pytest.raises((ValueError, TypeError, AttributeError)):
        OrbitEscrow.validate_public_key(bad)


def test_public_key_accepts_valid():
    assert OrbitEscrow.validate_public_key(WORKER) == WORKER
    assert OrbitEscrow.validate_public_key(POSTER) == POSTER


# --- create_escrow: reject before network ------------------------------
def test_create_worker_equals_poster_rejected_offline():
    kp = Keypair.random()
    esc = bare_escrow()
    with pytest.raises(ValueError, match="must differ"):
        esc.create_escrow(kp.secret, kp.public_key, "10", 3600, "task")
    esc.server.load_account.assert_not_called()
    esc.server.submit_transaction.assert_not_called()


@pytest.mark.parametrize("amount,worker,window", [
    ("0", WORKER, 3600), ("-5", WORKER, 3600), ("1e2", WORKER, 3600),
    ("10", "GXXX", 3600), ("10", WORKER.lower(), 3600),
    ("10", WORKER, 0), ("10", WORKER, -60),
])
def test_create_bad_inputs_never_touch_network(amount, worker, window):
    esc = bare_escrow()
    with pytest.raises(ValueError):
        esc.create_escrow(Keypair.random().secret, worker, amount, window, "task")
    esc.server.load_account.assert_not_called()
    esc.server.submit_transaction.assert_not_called()


def test_create_bad_poster_secret_rejected_offline():
    esc = bare_escrow()
    with pytest.raises(Ed25519SecretSeedInvalidError):
        esc.create_escrow("SXXX-not-a-secret", WORKER, "10", 3600, "task")
    esc.server.load_account.assert_not_called()


def test_claim_bad_secret_rejected_offline():
    esc = bare_escrow()
    with pytest.raises(ValidationError):
        esc.claim("SXXX-not-a-secret", "0000abc")
    esc.server.load_account.assert_not_called()
    esc.server.submit_transaction.assert_not_called()


# --- network / funding guards ------------------------------------------
@pytest.mark.parametrize("bad", ["", "TESTNET", "devnet", None, "mainnet "])
def test_bad_network_rejected(bad):
    with pytest.raises(ValueError):
        OrbitEscrow(bad)


def test_friendbot_refused_on_mainnet():
    esc = bare_escrow(network="mainnet")
    with pytest.raises(RuntimeError, match="testnet-only"):
        esc.fund_testnet(WORKER)


# --- balance_id resolution: never guess --------------------------------
def _esc_with_balances(records):
    esc = bare_escrow()
    esc.server.effects.return_value.for_transaction.return_value.call.return_value = {
        "_embedded": {"records": []}}
    esc.server.claimable_balances.return_value.for_sponsor.return_value \
        .order.return_value.limit.return_value.call.return_value = {
            "_embedded": {"records": records}}
    return esc


def _record(rid, amount="10", dests=(WORKER, POSTER), sponsor=POSTER):
    return {"id": rid, "sponsor": sponsor, "amount": amount,
            "claimants": [{"destination": d} for d in dests]}


def test_balance_id_ambiguous_matches_raise(monkeypatch):
    monkeypatch.setattr("orbit_escrow.time.sleep", lambda *_: None)
    esc = _esc_with_balances([_record("a"), _record("b")])
    with pytest.raises(RuntimeError, match="do not guess"):
        esc._balance_id_from_tx("tx", POSTER, "10", WORKER)


def test_balance_id_no_match_raises(monkeypatch):
    monkeypatch.setattr("orbit_escrow.time.sleep", lambda *_: None)
    esc = _esc_with_balances([])
    with pytest.raises(RuntimeError):
        esc._balance_id_from_tx("tx", POSTER, "10", WORKER)


@pytest.mark.parametrize("records", [
    [_record("a", amount="11")],                       # wrong amount
    [_record("a", dests=(WORKER, WORKER))],            # wrong claimants
    [_record("a", sponsor=WORKER)],                    # wrong sponsor
])
def test_balance_id_mismatched_record_not_accepted(records, monkeypatch):
    monkeypatch.setattr("orbit_escrow.time.sleep", lambda *_: None)
    esc = _esc_with_balances(records)
    with pytest.raises(RuntimeError):
        esc._balance_id_from_tx("tx", POSTER, "10", WORKER)


def test_balance_id_from_tx_operations_preferred():
    esc = bare_escrow()
    esc.server.effects.return_value.for_transaction.return_value.call.return_value = {
        "_embedded": {"records": [
            {"type": "payment", "balance_id": "wrong"},
            {"type": "claimable_balance_created", "balance_id": "right"}]}}
    assert esc._balance_id_from_tx("tx", POSTER, "10", WORKER) == "right"


# --- status: 404 (gone) vs every other failure -------------------------
def _status_esc(side_effect):
    esc = bare_escrow()
    esc.server.claimable_balances.return_value.claimable_balance \
        .return_value.call.side_effect = side_effect
    return esc


def test_status_404_means_claimed_or_gone():
    err = Exception("not found"); err.status = 404
    assert _status_esc(err).escrow_status("0"*72) is None
    # A bare "404" string without a status code must NOT be read as gone.
    with pytest.raises(RuntimeError):
        _status_esc(Exception("404 in some other context")).escrow_status("0"*72)


@pytest.mark.parametrize("err", [
    Exception("500 Internal Server Error"), Exception("503 unavailable"),
    TimeoutError("timed out"), ConnectionError("reset by peer"),
    Exception("429 too many requests"),
])
def test_status_other_errors_raise_not_none(err):
    with pytest.raises(RuntimeError):
        _status_esc(err).escrow_status("0"*72)


def test_status_success_returns_record():
    esc = bare_escrow()
    esc.server.claimable_balances.return_value.claimable_balance \
        .return_value.call.return_value = {"id": "x", "amount": "10"}
    assert esc.escrow_status("0"*72)["amount"] == "10"
