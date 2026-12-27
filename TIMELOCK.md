# OrbitEscrow — the timelock, explained plainly

## One sentence
The poster locks XLM in a Stellar **claimable balance** (CAP-23) with two
named claimants and two different time predicates; the protocol — not a
custodian, not our server (there is none), not a smart contract — decides
who may take the money and when.

## The two predicates
| Claimant | Predicate | Plain meaning |
|---|---|---|
| Worker | `unconditional` | May claim at any time, e.g. the moment work is delivered. |
| Poster | `NOT(before(refund_time))` | May claim **only at/after** `refund_time`. Before that, a poster claim is invalid at protocol level — not merely discouraged by our code. |

`refund_time = creation time + refund_after_seconds` (unix seconds, set in
`build_claimants()` in `orbit_escrow.py`).

## Timeline
```
t0 create ──────────────── refund_time ───────────────▶
worker:  claimable ████████████████████████████████████
poster:  locked ░░░░░░░░░░ claimable ██████████████████
```
- **Before the deadline:** only the worker can take the funds. The poster
  cannot change their mind and pull the money back early — that is the
  point: the worker can see payment is really locked before starting.
- **At/after the deadline:** both predicates hold. Whoever's claim lands
  first consumes the balance atomically; the other path then cannot pay
  out. There is no double-claim, but there **is** a race — set deadlines
  with slack, and a worker who delivered should claim promptly.
- **Nobody claims:** funds stay locked in the balance. There is no admin
  key, no expiry sweep, no recovery path in this version.

## What the timelock does / does not prove
Does: payment was locked, poster couldn't claw it back early, refund was
impossible before the deadline and possible after, exactly one side got paid.
Does not: that work was delivered, or delivered well. The worker can claim
early — predicates cannot judge quality. OrbitEscrow guarantees *payment
availability + refund*, not delivery. (Roadmap, not shipped: Soroban
variant with delivery-hash reveal or an arbiter claimant.)

## Task binding (memo)
The create transaction carries `orbit:<22 hex chars>` — an 88-bit truncated
SHA-256 prefix of the task spec (28-byte memo limit). It is a **reference**
both sides can check against the full spec they keep off-chain, not a full
on-chain proof of terms. Do not oversell it as "binding to exact terms".

## Worked example (real testnet run, 2026-12-24)
Escrow #2: 10 XLM, 20-second refund window. Worker never claimed; after the
window the poster refunded. Create
`82eca207e8c013d1e3b1bdf1ef631dd011ac84feb7e86c9c3696b3fca86d533b`,
refund `9ec6b286f770be4fcd1f5f48b05d6b97944339a48b90785511ad1b1ff3422d44`.
Escrow #1 shows the other path (25 XLM, worker claimed). Each path ran
**once** on testnet; mainnet behaviour/fees are untested and unclaimed.

## Try it
- Visual simulation (no keys, no signing): open `frontend/index.html`.
- Real testnet: `python cli.py demo` (Friendbot-funded, both paths).
