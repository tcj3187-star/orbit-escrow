# OrbitEscrow — Trust Boundaries

Strict version. If a property is not listed under "Guaranteed", assume it
does **not** hold. This is a testnet prototype; mainnet behaviour is
untested and no mainnet safety claim is made anywhere in this repo.

## Guaranteed (by the Stellar protocol, CAP-23 claimable balances)

1. Funds locked in a claimable balance can only leave via a claim by a
   named claimant whose predicate is satisfied at claim time.
2. Worker predicate is unconditional; poster predicate is
   `NOT(before(refund_time))`, so the poster cannot reclaim before the
   deadline.
3. The first successful claim consumes the balance atomically; the other
   path cannot also pay out (no double-claim).
4. No custodian holds the funds between create and claim; this code never
   takes possession of either party's money.

## NOT guaranteed

| Risk | Reality |
|---|---|
| Worker claims before delivering / delivers garbage | Possible. Claimable balances cannot check delivery or quality. Payment *availability* is guaranteed, delivery is not. |
| Post-deadline race | After `refund_time` both predicates hold; whoever's claim lands first wins. A worker who delivered late can still lose to the poster's refund, and vice versa. |
| Wrong worker address | Irreversible. Funds sit claimable by that address (or refundable to poster after deadline). No recovery, no admin override. |
| Task-spec binding | Memo carries only a 22-hex-char (88-bit) truncated SHA-256 prefix (`orbit:<prefix>`, 28-byte memo limit). It is a reference/pointer to agreed terms, not a full on-chain proof; collisions are not practically expected but the full spec must be kept off-chain by both sides. |
| Dispute resolution | None. No arbiter, no partial release, no milestone split in this version. |
| Mainnet fees / latency / behaviour | Untested. No claim is made. |
| Horizon availability / correctness | Status and balance-id lookup trust the configured Horizon instance; a lying or stale Horizon can mislead the *client* (it cannot move funds — claims are still protocol-checked). |
| Key safety | Secrets passed on the CLI are visible in the process list and shell history. Testnet demo only; never use with mainnet keys. |

## Optimistic Release variant

Three disjoint phases (`optimistic_state`): LOCKED (neither claims),
REVIEW (poster only — dispute means reclaim), RELEASE (worker only).
Guaranteed by predicates: no overlap, hence no race; worker cannot claim
before release; poster cannot reclaim during LOCKED or at/after release.
NOT guaranteed: delivery/quality (still off-chain); the poster may
reclaim during REVIEW for any reason, including after good delivery —
the worker's protection is the fixed schedule, not an arbiter. The
optimistic create path is offline-tested only (15 cases); it has not
been run live on testnet yet.

## Who/what you must trust

- **Stellar network & protocol** — predicate enforcement, atomic claim.
- **Your own machine** — secret keys are handled in-process by
  `stellar-sdk`; a compromised host loses everything regardless of escrow.
- **The counterparty's address as given to you** — the code validates
  StrKey format/checksum and rejects worker == poster, but cannot know
  whether an address really belongs to your intended worker.
- **Horizon (read path only)** — `escrow_status` and the balance-id
  fallback read from Horizon. `status` distinguishes 404 (claimed/gone)
  from other errors (raises); balance-id resolution prefers the creating
  transaction's operations and refuses ambiguous fallback matches rather
  than guessing.
- **Friendbot (testnet only)** — funding demo accounts; refused on
  mainnet by code.

## Input validation boundary (offline, before any network call)

- Amount: decimal string, max 7 decimal places, no sign/exponent,
  `0 < amount ≤ 100,000,000,000` XLM (`Decimal`, never float).
- Worker public key: valid ed25519 StrKey; worker ≠ poster.
- Refund window must be positive.
- Network must be exactly `testnet` or `mainnet`.

Covered by automated negative tests in `test_negative_cases.py`
(bad amounts/keys, worker == poster, ambiguous balance-id, status
404-vs-5xx, mainnet Friendbot refusal — all asserted offline with a
mock server proving no network call is made on rejection).

## Evidence boundary

Testnet evidence is exactly four transactions from 2026-12-24 (worker
claim path once, poster refund path once; hashes at the top of the
submission pack and in the README). That proves those two paths executed
once on testnet. It does not prove concurrency safety, mainnet
behaviour, fee levels, or fitness for real funds. Re-verify every hash
on Horizon before submission; drop any hash that no longer resolves.
