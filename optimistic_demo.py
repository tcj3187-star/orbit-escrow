"""Live Optimistic Release run on Stellar testnet (both endings).

Creates fresh poster/worker accounts, funds them via Friendbot (free
testnet XLM, no real funds), then runs two optimistic escrows in
parallel schedules:

  A dispute path : delivery 25s + review 180s; worker early-claim attempt
                   in LOCKED must fail; poster disputes in REVIEW.
  B silence path : delivery 25s + review 50s; worker claims in RELEASE;
                   poster late-claim attempt after RELEASE must fail.

Prints a transcript and writes logs/optimistic_testnet_run.json with
public keys, balance IDs, tx hashes and Horizon verification results.
Secret keys are never written to disk or printed.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import requests

from orbit_escrow import HORIZON_TESTNET, OrbitEscrow

LOG = Path(__file__).parent / "logs" / "optimistic_testnet_run.json"


def horizon_tx(tx_hash: str) -> dict:
    r = requests.get(f"{HORIZON_TESTNET}/transactions/{tx_hash}", timeout=30)
    r.raise_for_status()
    d = r.json()
    return {"hash": d["hash"], "successful": d["successful"],
            "ledger": d["ledger"], "created_at": d["created_at"],
            "source_account": d["source_account"]}


def attempt_claim(esc: OrbitEscrow, secret: str, balance_id: str, label: str) -> dict:
    """A claim that should be rejected by the time predicates."""
    attempted_unix = int(time.time())
    try:
        tx_hash = esc.claim(secret, balance_id)
    except Exception as e:
        extras = getattr(e, "extras", None)
        codes = extras.get("result_codes") if isinstance(extras, dict) else None
        operations = codes.get("operations") if isinstance(codes, dict) else None
        if not isinstance(operations, list) or "op_cannot_claim" not in operations:
            raise
        print(f"  {label}: rejected as expected, result_codes={codes}")
        return {"label": label, "result": "rejected",
                "error": str(e)[:300], "result_codes": str(codes),
                "attempted_unix": attempted_unix}
    raise RuntimeError(f"{label}: unexpectedly succeeded (tx {tx_hash})")


def wait_until(ts: float, label: str) -> None:
    while time.time() < ts:
        left = int(ts - time.time())
        print(f"  waiting {left}s -> {label}", flush=True)
        time.sleep(min(10, max(1, left)))


def main() -> None:
    esc = OrbitEscrow("testnet")
    poster = OrbitEscrow.new_account()
    worker_a = OrbitEscrow.new_account()
    worker_b = OrbitEscrow.new_account()
    print("== Optimistic Release live run on Stellar testnet ==")
    print(f"poster   {poster.public_key}")
    print(f"worker A {worker_a.public_key}  (dispute path)")
    print(f"worker B {worker_b.public_key}  (silence path)")
    for kp in (poster, worker_a, worker_b):
        esc.fund_testnet(kp.public_key)
    print("funded via Friendbot (testnet XLM only)")

    run: dict = {"network": "testnet", "started_unix": int(time.time()),
                 "poster": poster.public_key,
                 "worker_dispute": worker_a.public_key,
                 "worker_silence": worker_b.public_key, "steps": []}

    t0 = time.time()
    a = esc.create_optimistic_escrow(
        poster.secret, worker_a.public_key, "25", delivery_seconds=25,
        review_seconds=180, task_spec="OrbitEscrow optimistic dispute demo 2026-12-27")
    dispute_start_a = t0 + 25
    print(f"\n[A dispute] created 25 XLM balance {a.balance_id}\n  tx {a.tx_hash}")
    run["steps"].append({"step": "A_create", "balance_id": a.balance_id,
                         "tx_hash": a.tx_hash, "amount_xlm": "25",
                         "dispute_start_unix": int(dispute_start_a),
                         "release_after_unix": a.refund_after_unix})

    b = esc.create_optimistic_escrow(
        poster.secret, worker_b.public_key, "10", delivery_seconds=25,
        review_seconds=50, task_spec="OrbitEscrow optimistic silence demo 2026-12-27")
    release_b = b.refund_after_unix
    print(f"[B silence] created 10 XLM balance {b.balance_id}\n  tx {b.tx_hash}")
    run["steps"].append({"step": "B_create", "balance_id": b.balance_id,
                         "tx_hash": b.tx_hash, "amount_xlm": "10",
                         "release_after_unix": release_b})

    print("\nLOCKED: neither side may claim")
    run["steps"].append(attempt_claim(esc, worker_a.secret, a.balance_id,
                                      "A worker early claim in LOCKED"))
    run["steps"].append(attempt_claim(esc, poster.secret, a.balance_id,
                                      "A poster early reclaim in LOCKED"))

    wait_until(dispute_start_a + 8, "A enters REVIEW")
    print("\nREVIEW (A): poster disputes and reclaims")
    h = esc.claim(poster.secret, a.balance_id)
    print(f"  poster refunded, tx {h}")
    run["steps"].append({"step": "A_poster_dispute_refund", "tx_hash": h})

    wait_until(release_b + 8, "B enters RELEASE")
    print("\nRELEASE (B): poster window closed, worker claims")
    run["steps"].append(attempt_claim(esc, poster.secret, b.balance_id,
                                      "B poster late reclaim in RELEASE"))
    h = esc.claim(worker_b.secret, b.balance_id)
    print(f"  worker claimed, tx {h}")
    run["steps"].append({"step": "B_worker_silence_claim", "tx_hash": h})

    print("\nVerifying every hash on Horizon testnet...")
    for s in run["steps"]:
        if s.get("tx_hash") and s.get("result") != "rejected":
            s["horizon"] = horizon_tx(s["tx_hash"])
            print(f"  {s.get('step', s.get('label'))}: successful="
                  f"{s['horizon']['successful']} ledger={s['horizon']['ledger']}")
    run["status_after"] = {
        "A_balance_gone": esc.escrow_status(a.balance_id) is None,
        "B_balance_gone": esc.escrow_status(b.balance_id) is None,
    }
    print(f"  balances consumed: {run['status_after']}")
    run["finished_unix"] = int(time.time())
    LOG.write_text(json.dumps(run, indent=2))
    print(f"\nDone. Evidence written to {LOG}")


if __name__ == "__main__":
    main()
