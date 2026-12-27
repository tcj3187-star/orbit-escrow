# OrbitEscrow — positioning copy (honest version)

Use verbatim or trim. Every claim below is checkable in this repo; anything
not yet true is labelled roadmap. Do not re-add "fraction of a cent",
"settlement in seconds", or "mainnet is a flag flip" — none were measured.

## Tagline options (only claims the code backs)
1. **Testnet prototype: XLM escrow via Stellar claimable-balance predicates.**
2. LOCKED, then REVIEW, then RELEASE — claim windows never overlap, no race.
3. Two claimants, two time predicates, first claim consumes the balance.

## 30-second pitch
OrbitEscrow is a testnet prototype (Python library + CLI + frontend
simulation) that locks XLM in a Stellar claimable balance on a fixed
three-phase schedule: LOCKED (neither side can move funds), REVIEW (only
the client can dispute and reclaim; silence releases payment), RELEASE
(only the freelancer can claim). The windows never overlap. It does not
check delivery or work quality. Base paths ran once on testnet
(2026-12-24) and both optimistic endings ran once on testnet
(2026-12-27, hashes in README, plus three predicate-violating claims the
network rejected); 139 offline unit/mock tests + 1 opt-in live integration test, 0 integration tests.

## Who it's for
- Repeat client/contractor pairs and crypto-native bounties ($50-$500),
  testnet evaluation only. No platform integration; Freighter signing
  experimental/unverified live.

## Why Stellar
Claimable balances with time predicates are native to the protocol
(CAP-23), so this prototype needs no custom contract code: it is a thin
library + CLI on the official SDK. The trade-off is real: predicates
express *time*, not *judgement* — see limitations.

## Limitations, said out loud (judges will find them anyway)
- Delivery/quality is not guaranteed; in REVIEW the client can reclaim
  for any reason (no arbiter). The worker's protection is the fixed
  schedule: no reclaim in LOCKED, no blocking release after REVIEW.
- Base variant (also in repo) lets the worker claim anytime and races
  after the deadline — labelled as such; optimistic variant has no race.
- Wrong worker address is irreversible; no arbiter, no partial release.
- Memo holds an 88-bit task-spec reference, not the full terms on-chain.
- Testnet prototype: each path/ending executed once (2026-12-24 base,
  2026-12-27 optimistic, hashes in README). Mainnet untested; CLI
  secrets demo-only; simulation never signs; Freighter signing experimental/unverified live.

## Roadmap (not shipped, don't present as done)
Soroban variant with delivery-hash reveal / true arbiter (CAP-23 cannot do 2-of-3),
USDC against Circle's issuer, live-verified wallet signing, milestone splits.

## Judge Q&A crib
- *"Isn't this just a claimable balance?"* — Yes, deliberately: the
  contribution is packaging CAP-23 predicates into an agent-task escrow
  (dual-predicate construction, task-spec memo reference, balance-id
  resolution that refuses ambiguous guesses, strict input validation,
  negative tests, one-command demo) with trust boundaries stated plainly.
- *"What stops the client stealing in REVIEW?"* — Nothing judges the
  dispute; the schedule bounds it (cannot reclaim in LOCKED, cannot
  block RELEASE). Delivery proofs/arbiter are the roadmap item.
- *"Why not a Soroban contract?"* — More expressive, more audit surface.
  For time-based escrow the native primitive is the safer default.
