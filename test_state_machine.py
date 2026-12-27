"""Boundary/race/state-machine tests (Neon P0-2). Offline, pure logic + mock."""
from unittest.mock import MagicMock

import pytest

from orbit_escrow import (
    MAX_REFUND_WINDOW_SECONDS,
    OrbitEscrow,
    ValidationError,
    escrow_state,
    validate_balance_id,
    validate_refund_window,
)
W="GAAZI4TCR3TY5OJHCTJC2A4QSY6CJWJH5IAJTGKIN2ER7LBNVKOCCWN7"
D=1_800_000_000
# deadline boundary: t-1, t, t+1
def test_before_deadline_poster_locked():
    s=escrow_state(D-1,D); assert s["worker_can_claim"] and not s["poster_can_claim"] and not s["race"] and s["seconds_until_refund"]==1
def test_at_deadline_poster_unlocks_race():
    s=escrow_state(D,D); assert s["poster_can_claim"] and s["race"] and s["seconds_until_refund"]==0
def test_after_deadline_race():
    assert escrow_state(D+9999,D)["race"]
@pytest.mark.parametrize("term",["CLAIMED","REFUNDED"])
def test_terminal_absorbing(term):
    for now in (D-10,D,D+10):
        s=escrow_state(now,D,settled=term)
        assert s["terminal"] and not s["worker_can_claim"] and not s["poster_can_claim"]
def test_bad_settled_state():
    with pytest.raises(ValidationError) as e: escrow_state(D,D,settled="PAID")
    assert e.value.code=="BAD_STATE"
@pytest.mark.parametrize("bad,code",[(0,"BAD_WINDOW"),(-5,"BAD_WINDOW"),
    (MAX_REFUND_WINDOW_SECONDS+1,"WINDOW_TOO_LONG"),(1.5,"BAD_WINDOW_TYPE"),
    ("60","BAD_WINDOW_TYPE"),(True,"BAD_WINDOW_TYPE"),(None,"BAD_WINDOW_TYPE")])
def test_window_rejected(bad,code):
    with pytest.raises(ValidationError) as e: validate_refund_window(bad)
    assert e.value.code==code
def test_window_edges_ok():
    assert validate_refund_window(1)==1
    assert validate_refund_window(MAX_REFUND_WINDOW_SECONDS)==MAX_REFUND_WINDOW_SECONDS
@pytest.mark.parametrize("bad",["","x","0"*71,"0"*73,"g"*72,None,123])
def test_balance_id_rejected(bad):
    with pytest.raises(ValidationError): validate_balance_id(bad)
def test_balance_id_normalised():
    assert validate_balance_id("A"*72)=="a"*72
def test_create_rejects_window_and_empty_task_before_network():
    esc=OrbitEscrow("testnet"); esc.server=MagicMock()
    for win,task in [(MAX_REFUND_WINDOW_SECONDS+1,"t"),(60,""),(60,"   "),(60,None)]:
        with pytest.raises(ValidationError): esc.create_escrow("SXXX",W,"5",win,task)
    esc.server.load_account.assert_not_called()
def test_claim_rejects_bad_balance_id_before_network():
    esc=OrbitEscrow("testnet"); esc.server=MagicMock()
    with pytest.raises(ValidationError): esc.claim("SXXX","not-an-id")
    esc.server.load_account.assert_not_called()
def test_status_rejects_bad_balance_id_before_network():
    esc=OrbitEscrow("testnet"); esc.server=MagicMock()
    with pytest.raises(ValidationError): esc.escrow_status("zz")
    esc.server.claimable_balances.assert_not_called()
