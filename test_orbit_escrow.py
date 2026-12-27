"""Offline unit tests: predicate construction and input validation.
Run: python -m pytest test_orbit_escrow.py -q   (or plain python, see bottom)
"""

import pytest
from stellar_sdk import ClaimPredicate

from orbit_escrow import OrbitEscrow

WORKER = "GAAZI4TCR3TY5OJHCTJC2A4QSY6CJWJH5IAJTGKIN2ER7LBNVKOCCWN7"
POSTER = "GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5"


def test_claimants_encode_escrow_rules():
    refund_after = 1_800_000_000
    worker_c, poster_c = OrbitEscrow.build_claimants(WORKER, POSTER, refund_after)
    assert worker_c.destination == WORKER
    assert worker_c.predicate == ClaimPredicate.predicate_unconditional()
    assert poster_c.destination == POSTER
    assert poster_c.predicate == ClaimPredicate.predicate_not(
        ClaimPredicate.predicate_before_absolute_time(refund_after)
    )


def test_task_digest_is_stable_and_sensitive():
    assert OrbitEscrow.task_digest("task A") == OrbitEscrow.task_digest("task A")
    assert OrbitEscrow.task_digest("task A") != OrbitEscrow.task_digest("task B")
    assert len(OrbitEscrow.task_digest("task A")) == 64


def test_create_rejects_bad_inputs_before_network():
    esc = OrbitEscrow("testnet")
    with pytest.raises(ValueError):
        esc.create_escrow("SXXX", WORKER, "0", 60, "task")
    with pytest.raises(ValueError):
        esc.create_escrow("SXXX", WORKER, "5", 0, "task")


def test_bad_network_rejected():
    with pytest.raises(ValueError):
        OrbitEscrow("devnet")


if __name__ == "__main__":
    import sys
    sys.exit(pytest.main([__file__, "-q"]))

def test_amount_decimal_validation():
    for bad in ["0","-1","1e3","0.00000001","abc","", "999999999999"]:
        with pytest.raises(ValueError): OrbitEscrow.validate_amount(bad)
    assert str(OrbitEscrow.validate_amount("25.0000001"))=="25.0000001"
def test_public_key_validation():
    with pytest.raises(ValueError): OrbitEscrow.validate_public_key("GXXX")
def test_status_404_vs_error():
    from unittest.mock import MagicMock
    esc=OrbitEscrow.__new__(OrbitEscrow)
    esc.server=MagicMock()
    err=Exception("not found"); err.status=404
    esc.server.claimable_balances.return_value.claimable_balance.return_value.call.side_effect=err
    assert esc.escrow_status("0"*72) is None
    esc.server.claimable_balances.return_value.claimable_balance.return_value.call.side_effect=Exception("500 boom")
    with pytest.raises(RuntimeError): esc.escrow_status("0"*72)
