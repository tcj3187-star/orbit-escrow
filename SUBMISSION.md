# DoraHacks submission draft — Stellar Hacks: Full Orbit

**Title:** OrbitEscrow — Zero-Contract, Time-Locked Optimistic Escrow on Stellar (CAP-23)

**Tagline:** Non-custodial, three-phase optimistic escrow for $50–$500 cross-border micro-work — built purely on Stellar native CAP-23 claimable-balance predicates, zero smart-contract risk. Testnet prototype.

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
level (the naive two-predicate base mode, with its known race, is included
and labelled for comparison). A truncated SHA-256 reference to the
deliverable spec rides in the tx memo (88-bit pointer, not full terms).
Target wedge: repeat client–contractor pairs and reputation-backed
crypto-native micro-tasks, not zero-trust strangers.

Verified on-chain evidence (Stellar testnet, Horizon):
- Optimistic dispute path 2026-12-27: create
  https://stellar.expert/explorer/testnet/tx/9e7a0daa5cecf39c379f4dfb3a2d4a1848dc5f8e31a539751f9ab9db6a25aee8
  → poster refund in REVIEW
  https://stellar.expert/explorer/testnet/tx/86f44faa0bdfb63943420567764af6ad0ba1420e7551328db6a97fb598962024
- Optimistic silence path 2026-12-27: create
  https://stellar.expert/explorer/testnet/tx/bf0e463a84508b0daf59f838efca2924cb725f3539029684d8a5091cd9633e9b
  → worker claim in RELEASE
  https://stellar.expert/explorer/testnet/tx/786ac560cbce8b3e7f93e6747b600bd3cd73638e58fa7c18e9049b07ac95d263
- Issued-asset path 2026-12-27 (tUSD test-issued stand-in, not Circle
  USDC; same code path accepts USDC code+issuer): create 50 tUSD
  https://stellar.expert/explorer/testnet/tx/dd90dfec0077c33f1959bcd3465ccd45a5b43cccc9a0c8b4c1e6df17e6aa72a9
  → worker claim
  https://stellar.expert/explorer/testnet/tx/1124e1ce693e2946aad10de830ea5f9b5dbd8579fd4143e6e633688dcb8856a9
- Protocol enforcement: 3 predicate-violating claims (worker in LOCKED,
  poster in LOCKED, poster in RELEASE) rejected natively by the network.
- Base mode 2026-12-24: 4 verified testnet hashes in README.

Included: Python SDK + CLI (one-command demos `cli.py demo`,
`optimistic_demo.py`, `asset_demo.py`), 139 offline unit/mock tests +
1 opt-in live integration test (passed live 2026-12-27), 97% coverage of
the core module, CI (pytest + coverage + ruff), single-file browser
simulator + Freighter/Varial testnet signing section (live at https://tcj3187-star.github.io/orbit-escrow/frontend/), 8 real screenshots, 92-second narrated demo video, README
evidence verification table + market-fit section.

Honest boundaries: predicates enforce time, not deliverable quality;
REVIEW reclaim is unilateral (no arbitration); no early release
(predicates immutable); browser UI simulation never signs; Freighter testnet signing is
implemented in frontend §4 with XDR construction checked offline, but
browser signing verified live on testnet 2026-12-27 with Varial Wallet 5.55.0 (lock 769818118726de8d4197ff9bfcef991914667f16d7d6670b546f87d87c65adde, REVIEW claim 728c1c7114f1e05216507ba729beeb20b8194f6a395f52a98524cbb017946c9c); mainnet untested; zero live users/revenue.
Next steps after the hackathon: live-verify with real
users, USDC against Circle's issuer, SEP-24 off-ramp links.

**Tech stack:** Python, stellar-sdk, Stellar claimable balances (CAP-23), Horizon API, Friendbot (testnet)

**Repo:** (fill in after pushing — needs owner confirmation)
**Demo video:** `docs/orbitescrow-demo-90s.mp4` in repo (92s narrated screen recording, 2026-12-27); public link to fill after owner-confirmed upload

**Checklist:**
- [ ] Owner confirms public scope + repo name, then push (exclude .venv/)
- [x] Re-verify base hashes; optimistic + tUSD testnet runs done, hashes in README
- [x] Real screenshots (2026-12-27, Chromium)
- [x] Demo video recorded (92s MP4 in repo); [ ] upload + fill public link
- [ ] Submit before 2026-12-29 20:00 UTC on DoraHacks, verify recorded
