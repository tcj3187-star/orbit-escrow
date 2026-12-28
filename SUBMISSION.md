# DoraHacks submission — Stellar Hacks: Full Orbit

**Title:** OrbitEscrow — Zero-Contract, Time-Locked Optimistic Escrow on Stellar (CAP-23)

**Tagline:** Non-custodial, three-phase optimistic escrow for $50–$500 cross-border micro-work — built purely on Stellar native CAP-23 claimable-balance predicates, no custom smart contract to audit or exploit. Testnet prototype.

**Links:** Repo: https://github.com/tcj3187-star/orbit-escrow · Live demo: https://tcj3187-star.github.io/orbit-escrow/frontend/ · Demo video: https://github.com/tcj3187-star/orbit-escrow/blob/main/docs/orbitescrow-demo-v2.mp4 · Evidence: https://github.com/tcj3187-star/orbit-escrow#evidence-verification-table-read-this-first

**Description:**

The problem: small cross-border freelance tasks ($50–$500) are squeezed
from both sides — centralized marketplaces take heavy fee cuts, while
off-platform work leaves contractors chasing late manual approvals.
Writing custom smart contracts for simple time-bounded payouts adds audit
overhead and contract-bug risk.

What OrbitEscrow does: a deterministic, non-overlapping three-phase
Optimistic Release escrow using only Stellar's native CAP-23 claimable
balance time predicates — no custom smart contracts, no custodian:
- LOCKED (t < dispute_start): delivery window, neither side can move funds.
- REVIEW (dispute_start <= t < release): only the poster can reclaim
  (`AND(NOT(before(dispute_start)), before(release)))`); silence releases.
- RELEASE (t >= release): only the worker can claim
  (`NOT(before(release))`); the poster can no longer claw back.

Disjoint windows eliminate the claim/refund race at expiry at protocol
level. A truncated SHA-256 reference to the
deliverable spec rides in the tx memo (88-bit pointer, not full terms).
Target wedge: repeat client–contractor pairs and reputation-backed
crypto-native micro-tasks, not zero-trust strangers.

**Market-fit hypothesis (unvalidated):** repeat client–contractor pairs doing $50–$500 tasks; a 10% marketplace fee on a $200 task is $20, and this escrow targets that fee/approval gap without a custom contract. Validation plan: 10 paid pilot escrows across 3 repeat pairs; success = 3 repeat pairs and 10 completed escrows.

Verified on-chain evidence (Stellar testnet, Horizon):
- Optimistic dispute path 2026-12-27: create
  https://stellar.expert/explorer/testnet/tx/9e7a0daa5cecf39c379f4dfb3a2d4a1848dc5f8e31a539751f9ab9db6a25aee8
  → poster refund in REVIEW
  https://stellar.expert/explorer/testnet/tx/86f44faa0bdfb63943420567764af6ad0ba1420e7551328db6a97fb598962024
- Optimistic silence path 2026-12-27: create
  https://stellar.expert/explorer/testnet/tx/bf0e463a84508b0daf59f838efca2924cb725f3539029684d8a5091cd9633e9b
  → worker claim in RELEASE
  https://stellar.expert/explorer/testnet/tx/786ac560cbce8b3e7f93e6747b600bd3cd73638e58fa7c18e9049b07ac95d263
- Circle USDC path 2026-12-27 (real Circle testnet USDC, issuer
  GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5): create 10 USDC
  https://stellar.expert/explorer/testnet/tx/1b10cb5cecccf5e57b11e4c49bffa44f6cb8628cebe4fc65c5aa325fba79081e
  → worker claim in RELEASE
  https://stellar.expert/explorer/testnet/tx/9d8204c25c4ed3b967ec1d4f412c7e3e10692400f6808ddd9277191deb1a39d3
- Issued-asset path 2026-12-27 (tUSD test-issued): create 50 tUSD
  https://stellar.expert/explorer/testnet/tx/dd90dfec0077c33f1959bcd3465ccd45a5b43cccc9a0c8b4c1e6df17e6aa72a9
  → worker claim
  https://stellar.expert/explorer/testnet/tx/1124e1ce693e2946aad10de830ea5f9b5dbd8579fd4143e6e633688dcb8856a9
- Protocol enforcement: 3 predicate-violating claims (worker in LOCKED,
  poster in LOCKED, poster in RELEASE) rejected natively by the network; raw run log: `logs/optimistic_testnet_run.json`.
- Base mode 2026-12-24: 4 verified testnet hashes in README.
- Browser-wallet loops verified live on testnet 2026-12-27 via Varial Wallet 5.55.0 (Freighter renamed Varial, Oct 2026; same extension, Freighter API v6): poster lock
  https://stellar.expert/explorer/testnet/tx/769818118726de8d4197ff9bfcef991914667f16d7d6670b546f87d87c65adde
  → REVIEW claim
  https://stellar.expert/explorer/testnet/tx/728c1c7114f1e05216507ba729beeb20b8194f6a395f52a98524cbb017946c9c
  and worker lock
  https://stellar.expert/explorer/testnet/tx/c81634800fa0d49b2d66d4e1108a91b00eee6f67d0e1b79fabc033d5af5fe27a
  → worker claim in RELEASE
  https://stellar.expert/explorer/testnet/tx/e90f430b2b783a9c6495faf1c09330aa4212fb02c92f22b4cc68d27f2a39dce5

Included: Python SDK + CLI (one-command demos `cli.py demo`,
`optimistic_demo.py`, `asset_demo.py`), 141 offline unit/mock tests +
1 opt-in live integration test (passed live 2026-12-27), 97% coverage of
the core module, CI (pytest + coverage + ruff), single-file browser
simulator + Freighter/Varial testnet signing section (live at https://tcj3187-star.github.io/orbit-escrow/frontend/), 17 evidence screenshots, 81-second narrated demo video (v2), README
evidence verification table + market-fit section.

**Scope boundaries by design:** predicates enforce time, not deliverable quality; REVIEW reclaim is unilateral (no arbiter); release timing is immutable (no early release). These are acceptable for repeat pairs with off-chain trust, not zero-trust strangers. Mainnet untested; no live users/revenue yet.
Next steps after the hackathon: live-verify with real
users, SEP-24 off-ramp links.

**Tech stack:** Python (stellar-sdk) SDK + CLI; vanilla JavaScript frontend (@stellar/stellar-sdk, @stellar/freighter-api) on GitHub Pages; Stellar claimable balances (CAP-23), Horizon API, Friendbot (testnet); GitHub Actions CI

**Repo:** https://github.com/tcj3187-star/orbit-escrow
**Live demo:** https://tcj3187-star.github.io/orbit-escrow/frontend/
**Demo video:** `docs/orbitescrow-demo-v2.mp4` in repo (81s, real wallet signing + on-chain evidence, 2026-12-27)
