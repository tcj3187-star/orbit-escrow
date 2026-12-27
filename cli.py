#!/usr/bin/env python3
"""OrbitEscrow CLI.

Examples (testnet):
  python cli.py new-account
  python cli.py fund G...
  python cli.py create --poster-secret S... --worker G... --amount 25 \
      --delivery-seconds 3600 --review-seconds 86400 --task "Summarize this paper"
  python cli.py claim --secret S... --balance-id 0000...
  python cli.py status --balance-id 0000...
  python cli.py demo
"""

import argparse
import json
import time

from orbit_escrow import OrbitEscrow


def cmd_new_account(esc: OrbitEscrow, _args) -> None:
    kp = esc.new_account()
    print(json.dumps({"public": kp.public_key, "secret": kp.secret}, indent=2))


def cmd_fund(esc: OrbitEscrow, args) -> None:
    esc.fund_testnet(args.public)
    print(f"funded {args.public}: {esc.balance_xlm(args.public)} XLM")


def cmd_create(esc: OrbitEscrow, args) -> None:
    create_args = dict(
        poster_secret=args.poster_secret,
        worker_public=args.worker,
        amount_xlm=args.amount,
        task_spec=args.task,
        asset_code=args.asset_code,
        asset_issuer=args.asset_issuer,
    )
    if args.base:
        receipt = esc.create_escrow(refund_after_seconds=args.refund_after, **create_args)
    else:
        receipt = esc.create_optimistic_escrow(delivery_seconds=args.delivery_seconds,
                                               review_seconds=args.review_seconds, **create_args)
    print(json.dumps(receipt.__dict__, indent=2))


def cmd_claim(esc: OrbitEscrow, args) -> None:
    tx = esc.claim(args.secret, args.balance_id)
    print(json.dumps({"claimed": args.balance_id, "tx_hash": tx}, indent=2))


def cmd_status(esc: OrbitEscrow, args) -> None:
    record = esc.escrow_status(args.balance_id)
    print(json.dumps(record if record else {"status": "claimed or unknown"}, indent=2))


def cmd_demo(esc: OrbitEscrow, _args) -> None:
    """End-to-end testnet demo: happy-path claim + deadline refund."""
    print("== OrbitEscrow demo on Stellar testnet ==")
    poster, worker = esc.new_account(), esc.new_account()
    print(f"poster {poster.public_key}\nworker {worker.public_key}")
    esc.fund_testnet(poster.public_key)
    esc.fund_testnet(worker.public_key)
    print(f"funded via friendbot: poster {esc.balance_xlm(poster.public_key)} XLM, "
          f"worker {esc.balance_xlm(worker.public_key)} XLM")

    print("\n-- escrow 1: worker delivers and claims 25 XLM --")
    r1 = esc.create_escrow(poster.secret, worker.public_key, "25", 3600,
                           "Summarize the attached paper in 200 words")
    print(f"created balance {r1.balance_id}\n  tx {r1.tx_hash}\n  task sha256 {r1.task_sha256}")
    tx = esc.claim(worker.secret, r1.balance_id)
    print(f"worker claimed, tx {tx}\nworker balance now {esc.balance_xlm(worker.public_key)} XLM")

    print("\n-- escrow 2: worker ghosts, poster refunds after deadline --")
    r2 = esc.create_escrow(poster.secret, worker.public_key, "10", 20,
                           "Translate the README to Spanish")
    print(f"created balance {r2.balance_id}\n  tx {r2.tx_hash}\n  refund opens at unix {r2.refund_after_unix}")
    wait = max(0, r2.refund_after_unix - int(time.time()) + 6)
    print(f"waiting {wait}s for the refund predicate to open...")
    time.sleep(wait)
    tx = esc.claim(poster.secret, r2.balance_id)
    print(f"poster refunded, tx {tx}\nposter balance now {esc.balance_xlm(poster.public_key)} XLM")
    print("\nDemo complete: both escrow paths settled on testnet.")


def main() -> None:
    parser = argparse.ArgumentParser(prog="orbit-escrow")
    parser.add_argument("--network", default="testnet", choices=["testnet"],
                        help="testnet only in this prototype CLI (no mainnet writes)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("new-account")
    p = sub.add_parser("fund"); p.add_argument("public")
    create = sub.add_parser("create", help="lock an Optimistic Release escrow (default) or a base escrow")
    create.add_argument("--poster-secret", required=True)
    create.add_argument("--worker", required=True)
    create.add_argument("--amount", required=True)
    create.add_argument("--base", action="store_true", help="use the original immediate worker claim mode")
    create.add_argument("--refund-after", type=int, help="base mode only (default: 3600 seconds)")
    create.add_argument("--delivery-seconds", type=int, help="optimistic delivery window (default: 3600)")
    create.add_argument("--review-seconds", type=int, help="optimistic review window (default: 86400)")
    create.add_argument("--task", required=True)
    create.add_argument("--asset-code", default=None,
                        help="issued asset code (e.g. tUSD/USDC); default native XLM")
    create.add_argument("--asset-issuer", default=None,
                        help="issued asset issuer G... (required with --asset-code)")
    p = sub.add_parser("claim")
    p.add_argument("--secret", required=True)
    p.add_argument("--balance-id", required=True)
    p = sub.add_parser("status"); p.add_argument("--balance-id", required=True)
    sub.add_parser("demo")
    args = parser.parse_args()
    if args.command == "create":
        if args.base:
            if args.delivery_seconds is not None or args.review_seconds is not None:
                create.error("--delivery-seconds and --review-seconds cannot be used with --base")
            if args.refund_after is None:
                args.refund_after = 3600
        else:
            if args.refund_after is not None:
                create.error("--refund-after requires --base")
            if args.delivery_seconds is None:
                args.delivery_seconds = 3600
            if args.review_seconds is None:
                args.review_seconds = 86400
    esc = OrbitEscrow(args.network)
    {
        "new-account": cmd_new_account,
        "fund": cmd_fund,
        "create": cmd_create,
        "claim": cmd_claim,
        "status": cmd_status,
        "demo": cmd_demo,
    }[args.command](esc, args)


if __name__ == "__main__":
    main()
