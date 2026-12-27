"""Live issued-asset optimistic escrow on Stellar testnet.

Issues a test asset `tUSD` from a fresh issuer (NOT Circle USDC — a
testnet stand-in proving the same code path works for issued assets
such as USDC), funds poster/worker trustlines, then runs an optimistic
escrow: create 50 tUSD -> wait LOCKED+REVIEW -> worker claims in
RELEASE. Writes logs/asset_testnet_run.json. No secrets on disk.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import requests

from orbit_escrow import HORIZON_TESTNET, OrbitEscrow

LOG = Path(__file__).parent / "logs" / "asset_testnet_run.json"


def horizon_tx(tx_hash: str) -> dict:
    r = requests.get(f"{HORIZON_TESTNET}/transactions/{tx_hash}", timeout=30)
    r.raise_for_status()
    d = r.json()
    return {"successful": d["successful"], "ledger": d["ledger"],
            "created_at": d["created_at"]}


def main() -> None:
    esc = OrbitEscrow("testnet")
    issuer, poster, worker = (esc.new_account() for _ in range(3))
    asset = OrbitEscrow.parse_asset("tUSD", issuer.public_key)
    print("== Issued-asset optimistic escrow on Stellar testnet ==")
    print(f"issuer {issuer.public_key}\nposter {poster.public_key}\n"
          f"worker {worker.public_key}\nasset  tUSD:{issuer.public_key} "
          "(test-issued stand-in, not Circle USDC)")
    for kp in (issuer, poster, worker):
        esc.fund_testnet(kp.public_key)
    steps = []
    for label, kp in (("poster_trustline", poster), ("worker_trustline", worker)):
        h = esc.add_trustline(kp.secret, asset)
        print(f"{label} tx {h}")
        steps.append({"step": label, "tx_hash": h})
    h = esc.pay(issuer.secret, poster.public_key, "100", asset)
    print(f"issuer -> poster 100 tUSD tx {h}")
    steps.append({"step": "issue_to_poster", "tx_hash": h, "amount": "100"})
    assert esc.has_trustline(worker.public_key, asset)

    r = esc.create_optimistic_escrow(
        poster.secret, worker.public_key, "50", delivery_seconds=15,
        review_seconds=20, task_spec="OrbitEscrow tUSD asset demo 2026-12-27",
        asset_code="tUSD", asset_issuer=issuer.public_key)
    print(f"created 50 tUSD escrow balance {r.balance_id}\n  tx {r.tx_hash}")
    steps.append({"step": "create_escrow", "tx_hash": r.tx_hash,
                  "balance_id": r.balance_id, "amount": "50",
                  "asset": r.asset, "release_after_unix": r.refund_after_unix})
    wait = max(0, r.refund_after_unix - int(time.time()) + 8)
    print(f"waiting {wait}s for RELEASE (silence pays worker)...")
    time.sleep(wait)
    h = esc.claim(worker.secret, r.balance_id)
    print(f"worker claimed 50 tUSD tx {h}")
    steps.append({"step": "worker_claim_release", "tx_hash": h})

    for s in steps:
        s["horizon"] = horizon_tx(s["tx_hash"])
        print(f"  {s['step']}: successful={s['horizon']['successful']}")
    run = {"network": "testnet", "asset": f"tUSD:{issuer.public_key}",
           "issuer": issuer.public_key, "poster": poster.public_key,
           "worker": worker.public_key, "steps": steps,
           "balance_gone": esc.escrow_status(r.balance_id) is None,
           "finished_unix": int(time.time())}
    LOG.write_text(json.dumps(run, indent=2))
    print(f"Done. Evidence written to {LOG}")


if __name__ == "__main__":
    main()
