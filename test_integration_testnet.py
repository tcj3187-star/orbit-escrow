"""Opt-in live testnet integration test.

Skipped unless ORBIT_INTEGRATION=1. Creates fresh Friendbot-funded
accounts and runs one optimistic escrow to RELEASE claim. Testnet only,
no real funds. Run: ORBIT_INTEGRATION=1 .venv/bin/python -m pytest \
    test_integration_testnet.py -v
"""
import os
import time

import pytest

from orbit_escrow import OrbitEscrow

pytestmark = pytest.mark.skipif(
    os.environ.get("ORBIT_INTEGRATION") != "1",
    reason="opt-in live testnet test; set ORBIT_INTEGRATION=1")


def test_optimistic_silence_release_live():
    esc = OrbitEscrow("testnet")
    poster, worker = esc.new_account(), esc.new_account()
    esc.fund_testnet(poster.public_key)
    esc.fund_testnet(worker.public_key)
    r = esc.create_optimistic_escrow(
        poster.secret, worker.public_key, "5",
        delivery_seconds=5, review_seconds=5,
        task_spec="integration test escrow")
    assert esc.escrow_status(r.balance_id) is not None
    time.sleep(max(0, r.refund_after_unix - int(time.time()) + 6))
    tx = esc.claim(worker.secret, r.balance_id)
    assert len(tx) == 64
    assert esc.escrow_status(r.balance_id) is None
