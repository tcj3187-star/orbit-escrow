# OrbitEscrow — Time-Locked Micro-Escrow for Cross-Border Freelance Deliverables on Stellar

**Testnet prototype for $50-$500 cross-border digital deliverables:
Optimistic Release escrow on Stellar claimable-balance time predicates
(CAP-23) — LOCKED (neither side can move funds) → REVIEW (poster may
dispute & reclaim; silence releases) → RELEASE (worker claims, poster
cannot). Claim windows never overlap. Deterministic time settlement
only — no delivery judgement, no arbiter.**

Scope, exactly as implemented: Python library + CLI + single-file
frontend (simulation + Freighter/Varial testnet signing, verified live
2026-12-27 with Varial Wallet 5.55.0) at https://tcj3187-star.github.io/orbit-escrow/frontend/, native XLM and issued assets, Horizon status
lookup. Agent-board/bounty-platform/x402 integrations are future work, not
claimed; delivery/quality check and arbiter are out of scope. A naive base mode (worker unconditional,
poster after deadline, with its race) is included and labelled for
comparison. See `TRUST_BOUNDARIES.md`.

## Evidence verification table (read this first)

One command re-checks every claimed hash live on Horizon:
`python verify_evidence.py` → `ALL VERIFIED` (16/16, checked 2026-12-27).

Every claim below maps to evidence in this repo or on testnet, and to how
a reviewer can check it in minutes. Anything marked **pending** is not
claimed as done.

| Claim | Evidence | How to verify | Status |
|---|---|---|---|
| 141 offline tests pass + 1 opt-in live integration test (7 unit + 74 negative + 25 state-machine + 15 optimistic + 11 asset + 9 mock-network) | `logs/test_141_output.txt` (2026-12-28 run) + CI workflow `.github/workflows/ci.yml` | `.venv/bin/python -m pytest -q` → `141 passed, 1 skipped`; coverage `--cov=orbit_escrow` → 97% (2026-12-27) | ✅ Verified locally 2026-12-27; integration test passed live same day (`logs/integration_2026-12-27.txt`) |
| Base escrow: worker-claim path ran on testnet | Create `1bf57c96…bcc312`, claim `3291071e…eb2a` (full hashes below) | Open each hash on Horizon testnet / Stellar Expert | ✅ Ran once, 2026-12-24 |
| Base escrow: poster-refund-after-deadline path ran on testnet | Create `82eca207…533b`, refund `9ec6b286…2d44` (full hashes below) | Same as above | ✅ Ran once, 2026-12-24 |
| Optimistic Release state machine: LOCKED/REVIEW/RELEASE, no race, half-open boundaries | `orbit_escrow.optimistic_state` + `test_optimistic_release.py` (15 cases, in the 141) | Run that test file; boundary cases dispute-1/dispute/release-1/release | ✅ Offline-verified |
| Optimistic Release predicates built correctly | `build_optimistic_claimants` + predicate-structure tests | Inspect tests `test_worker_predicate_not_before_release`, `test_poster_predicate_and_window` | ✅ Offline-verified |
| Optimistic Release run live on testnet (dispute + silence-release) | Create `9e7a0daa…aee8` → dispute-refund `86f44faa…2024`; create `bf0e463a…e9b` → silence-claim `786ac560…d263`; `logs/optimistic_testnet_run.json` + `optimistic_demo.py` | Open each hash on Horizon testnet; re-run `.venv/bin/python optimistic_demo.py` | ✅ Ran once, 2026-12-27; 3 predicate-violating claims rejected on-chain (LOCKED worker, LOCKED poster, RELEASE poster) |
| Single-page frontend closed loop (create → LOCKED → REVIEW → RELEASE → terminal) | `frontend/index.html` (simulation offline; §4 wallet loads SDK via CDN) | Open the file in a browser, click demo preset; watch buttons never both enable | ✅ Simulation never signs; §4 wallet signing verified live (Varial 5.55.0, both poster-refund and worker-claim loops) |
| Horizon read-only status lookup, 404 vs 5xx distinguished | Frontend §3 + `status` handling tests | Paste a claimed balance ID (404) vs a malformed ID (rejected locally) | ✅ Implemented |
| Freighter wallet signing (testnet) | `frontend/index.html` §4: connect, build createClaimableBalance XDR, Freighter sign, submit to Horizon testnet; XDR construction checked offline in Node with @stellar/stellar-sdk 13.3.0 (`frontend/xdr_check.js`, roundtrip OK 2026-12-27) | Open frontend over http(s), connect Freighter/Varial (testnet; Freighter was renamed Varial in Oct 2026, same extension), lock an escrow | ✅ Verified live 2026-12-27 (Varial 5.55.0 real popup sign: lock [76981811…](https://stellar.expert/explorer/testnet/tx/769818118726de8d4197ff9bfcef991914667f16d7d6670b546f87d87c65adde) → REVIEW claim [728c1c71…](https://stellar.expert/explorer/testnet/tx/728c1c7114f1e05216507ba729beeb20b8194f6a395f52a98524cbb017946c9c); test-env CDN/Horizon egress proxied, screenshots docs/evidence/09–12); public frontend https://tcj3187-star.github.io/orbit-escrow/frontend/ |
| State-machine visuals + evidence index | `docs/evidence/` (17 PNGs: frontend states, test log, Varial wallet flow `09`–`12`, captured 2026-12-27) | Open the PNGs; LOCKED both buttons disabled, REVIEW/RELEASE exactly one enabled, CLAIMED/REFUNDED show "(simulated)" | ✅ Done 2026-12-27 |
| Demo video v2 | `docs/orbitescrow-demo-v2.mp4` (81s, 720p, real Varial wallet signing + worker claim + Circle USDC evidence, burned-in subtitles, TTS narration, 2026-12-27) | Play the MP4 | ✅ Recorded |
| Circle USDC escrow (stablecoin path) | Real Circle testnet USDC (issuer `GBBD47IF…FLA5`): create 10 USDC [1b10cb5c…](https://stellar.expert/explorer/testnet/tx/1b10cb5cecccf5e57b11e4c49bffa44f6cb8628cebe4fc65c5aa325fba79081e) → worker claim [9d8204c2…](https://stellar.expert/explorer/testnet/tx/9d8204c25c4ed3b967ec1d4f412c7e3e10692400f6808ddd9277191deb1a39d3); `logs/usdc_testnet_run.json`. Earlier tUSD test-issued run: create `dd90dfec…a9` → claim `1124e1ce…a9` (`asset_demo.py`) | Open hashes on Stellar Expert; `python verify_evidence.py` | ✅ Ran 2026-12-27 against Circle's testnet issuer |
| Mainnet safety, real users/revenue | — | — | ❌ Not claimed (mainnet untested) |

## How it works

Optimistic Release is the headline mechanism (three phases above). The
naive base mode, kept for comparison, works as follows:

1. The poster locks XLM in a claimable balance naming two claimants:
   - **Worker** — predicate `unconditional`: can claim at any time,
     including before delivering (no delivery check in code).
   - **Poster** — predicate `NOT(before(refund_time))`: can only reclaim
     the funds after the deadline, if the worker never claimed.
2. A truncated SHA-256 reference to the task specification is attached as
   the transaction memo (`orbit:` + 22 hex chars = 88-bit prefix). It is a
   pointer to terms held off-chain, not the terms themselves and not a
   full on-chain proof.
3. Whichever claim lands first consumes the balance atomically. Double-claim
   is impossible; nobody ever holds anyone else's money.

```
poster ──create claimable balance──▶ [ 25 XLM locked ]
                                        ├─ worker: claim anytime (delivery)
                                        └─ poster: claim only after deadline (refund)
```

## Optimistic Release variant (no-race schedule)

`create_optimistic_escrow` / `optimistic_state` implement a fixed
three-phase schedule whose claimant windows never overlap:

```
LOCKED  now < dispute_start             neither can claim (delivery window)
REVIEW  dispute_start <= now < release  poster only (dispute = reclaim)
RELEASE release <= now                  worker only (silence pays worker)
```

Predicates: worker `NOT(before(release))`, poster
`AND(NOT(before(dispute_start)), before(release))`. Unlike the base
escrow there is no post-deadline race and the worker cannot claim early;
in exchange the poster can reclaim for any reason during REVIEW, and
delivery/quality remains off-chain. State/predicate logic is covered by
`test_optimistic_release.py` (15 offline cases), and both optimistic
endings were run live on testnet on 2026-12-27 (hashes below).

## Market fit & positioning

### The problem: fee drag and payout friction on micro-contracts ($50-$500)
Cross-border micro-engagements (bug fixes, translations, design tweaks,
recurring contractor tasks) suffer a mismatch between contract size and
payment infrastructure:
- Marketplace escrow fees: Upwork's freelancer service fee is 0%-15% per
  contract (variable, shown before the contract starts), plus a separate
  client marketplace fee ([Upwork pricing](https://www.upwork.com/pricing/freelancer)).
- Cross-border payment friction: the World Bank's Remittance Prices
  Worldwide (Q3 2025) puts the global average cost of sending $200 at
  6.36% of the amount sent, banks at 14.99%
  ([RPW](https://remittanceprices.worldbank.org/sites/default/files/2026-04/RPW_main_report_and_annex_Q325.pdf)),
  which disproportionately erodes sub-$500 payouts.
- Invoice-chasing delay: without an automated release timer, repeat
  off-platform work waits days or weeks for manual approval.

### Target wedge (where time-locked optimistic release actually works)
OrbitEscrow is **not** a dispute platform for zero-trust strangers: CAP-23
predicates enforce time, not deliverable quality. It targets:
- Repeat client-contractor relationships moving off high-fee marketplaces
  after an initial trust-building job.
- Crypto-native developer bounties and open-source micro-tasks where work
  is publicly verifiable (merged PRs, reproducible deliverables) and
  reputational cost deters arbitrary refund abuse.
- Time-bounded retainers/micro-milestones where the failure mode is client
  inattention ("forgot to click approve"), not adversarial fraud.

### Competitive landscape
| Solution | Typical fee on $200 | Settlement | Contract risk | Arbitration | Best fit |
|---|---|---|---|---|---|
| Freelance marketplaces | Upwork freelancer fee 0%-15% + client fee (official pricing page) | Days | None (custodial) | Yes, centralized | Zero-trust strangers |
| PayPal / wire / Wise | ~6.36% global avg on $200 (World Bank RPW Q3 2025) | Hours-days | None (custodial) | Partial (chargebacks) | Fiat-only invoicing |
| Smart-contract escrow (Soroban/EVM) | Gas + protocol fee | Ledger close | Contract bugs, audit cost | Optional | High-value custom workflows |
| OrbitEscrow (CAP-23) | 1000 stroops base fee per tx (0.0001 XLM, as configured) | Ledger close | Zero custom contract code | No (time-lock only) | Repeat / reputation-backed $50-$500 tasks |

### Go-to-market wedge (zero-budget path)
Non-technical freelancers will not install a CLI, so adoption means
embedding the primitive where crypto-native builders already work:
developer/bounty communities (SDK + link generator for GitHub issue
rewards), freelancer-initiated escrow links for repeat clients, and an
expansion path of issued-asset support (done, see evidence), Freighter
browser signing (verified live on testnet 2026-12-27), and SEP-24 off-ramp links.

### Honest market limitations
No quality arbitration (REVIEW reclaim is unilateral); no early release
(predicates are immutable); browser Freighter/Varial signing verified live on testnet once (2026-12-27);
pre-launch: zero mainnet users, zero revenue.

## Who it is for
- Repeat client/contractor pairs and crypto-native bounty posters
  evaluating deadline-refund escrow for micro-deliverables — as a testnet
  prototype to evaluate, not yet a production payment tool (mainnet
  untested).

## How to run

Requires Python 3.10+. Testnet demo needs no funds (Friendbot pays).

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt pytest
.venv/bin/python -m pytest -q
# expected: 141 passed, 1 skipped (offline; integration test is opt-in)
.venv/bin/python cli.py demo        # separate manual live-testnet run
```

Verified locally 2026-12-27 with Python 3.12.3, stellar-sdk 17.1.0,
pytest 9.2.0: `141 passed, 1 skipped`, coverage of `orbit_escrow.py` 97%. `requirements.txt` pins the runtime deps
(`stellar-sdk>=17,<18`, `requests>=2.31,<3`); pytest is a test-only dep
and is not in `requirements.txt`, hence the explicit install above.

The demo creates fresh poster/worker accounts, funds them via Friendbot,
then runs both escrow paths: worker claims, and poster refunds
after the deadline on a second escrow.

Individual commands:

```bash
.venv/bin/python cli.py new-account
.venv/bin/python cli.py fund G...
.venv/bin/python cli.py create --poster-secret S... --worker G... \
    --amount 25 --delivery-seconds 3600 --review-seconds 86400 --task "Summarize this paper"
.venv/bin/python cli.py create --base --poster-secret S... --worker G... \
    --amount 25 --refund-after 3600 --task "Summarize this paper"
.venv/bin/python cli.py claim --secret S... --balance-id 0000...
.venv/bin/python cli.py status --balance-id 0000...
```

`create` defaults to Optimistic Release (1 hour for delivery and 24 hours
for review). Use `--base` for the original immediate worker claim and
deadline refund. The CLI is testnet-only; secrets on the CLI are demo-only.

## Tests: composition and reproduction

| File | Cases | Kind | Network |
|---|---|---|---|
| `test_orbit_escrow.py` | 7 | Offline unit tests: predicate construction, task digest, amount/public-key validation, status 404-vs-error (mock server) | None |
| `test_negative_cases.py` | 74 | Offline negative/adversarial tests (parametrized): bad amounts (28 cases), bad public keys, worker==poster, bad secrets/network, Friendbot-on-mainnet refusal, balance-id ambiguity/mismatch refusal, status error handling — all with a mock Horizon server, asserting rejection before any network call | None (mock only) |
| `test_state_machine.py` | 25 | Offline boundary/race tests: deadline t-1/t/t+1, terminal absorbing states, 90-day window cap, balance-id validation, typed error codes — rejection before network (mock) | None |
| `test_optimistic_release.py` | 15 | Offline Optimistic Release tests: LOCKED/REVIEW/RELEASE boundaries, terminal absorbing, bad schedule/window/timestamp, predicate structure (worker NOT(before(release)), poster AND-window), same-party/bad-key rejection | None |
| `test_asset_support.py` | 11 | Offline issued-asset validation (parse/label/half-specified rejection) | None |
| `test_mock_network.py` | 7 | Mocked-Horizon network paths (fund/balance/trustline/pay/create/claim/status, balance-id fallback) | None (mock) |
| `test_integration_testnet.py` | 1 | Opt-in live testnet optimistic escrow (`ORBIT_INTEGRATION=1`), skipped by default; passed live 2026-12-27 | Testnet |
| **Total** | **142** | **141 offline unit/mock + 1 opt-in live integration** | — |

- Reproduce: the three commands under "How to run" above; expected
  output `141 passed, 1 skipped`. Per-file: 7 + 74 + 25 + 15 + 11 + 9 (+1
  opt-in integration). Full verbose output from the 2026-12-26 run
  (121 tests then): `logs/test_121_output.txt`. CI: `.github/workflows/ci.yml`
  (pytest + coverage + ruff).
- Live testnet paths: base + optimistic + tUSD each ran once manually
  (hashes below, re-runnable demos), plus one opt-in pytest integration
  test (`ORBIT_INTEGRATION=1`, passed live 2026-12-27).
- Coverage of `orbit_escrow.py` measured 2026-12-27: **97%**
  (`pytest --cov=orbit_escrow`). Test count is not a safety proof;
  untested areas include the CLI surface and the frontend simulation.

## Testnet evidence — Optimistic Release (2026-12-27)

Both endings executed live via `optimistic_demo.py` (fresh Friendbot-funded
accounts, transcript `logs/optimistic_testnet_2026-12-27-rerun.txt`, machine-readable
`logs/optimistic_testnet_run.json`). Three claims that violate the predicates
were also submitted and rejected with Horizon result_codes
`{'transaction': 'tx_failed', 'operations': ['op_cannot_claim']}` (recorded
in the run JSON with attempt timestamps): worker claiming in LOCKED,
poster reclaiming in LOCKED, and poster reclaiming in RELEASE.

| Step | Transaction |
|---|---|
| A create (25 XLM, 25s delivery + 180s review) | `9e7a0daa5cecf39c379f4dfb3a2d4a1848dc5f8e31a539751f9ab9db6a25aee8` ([expert](https://stellar.expert/explorer/testnet/tx/9e7a0daa5cecf39c379f4dfb3a2d4a1848dc5f8e31a539751f9ab9db6a25aee8)) |
| A poster disputes in REVIEW (refund) | `86f44faa0bdfb63943420567764af6ad0ba1420e7551328db6a97fb598962024` ([expert](https://stellar.expert/explorer/testnet/tx/86f44faa0bdfb63943420567764af6ad0ba1420e7551328db6a97fb598962024)) |
| B create (10 XLM, 25s delivery + 50s review) | `bf0e463a84508b0daf59f838efca2924cb725f3539029684d8a5091cd9633e9b` ([expert](https://stellar.expert/explorer/testnet/tx/bf0e463a84508b0daf59f838efca2924cb725f3539029684d8a5091cd9633e9b)) |
| B worker claims in RELEASE (silence pays) | `786ac560cbce8b3e7f93e6747b600bd3cd73638e58fa7c18e9049b07ac95d263` ([expert](https://stellar.expert/explorer/testnet/tx/786ac560cbce8b3e7f93e6747b600bd3cd73638e58fa7c18e9049b07ac95d263)) |

Balance IDs: `000000003215165f95a38f6d2e8fa696e323aab7b462b541a3c04ff521538bfb6f97e2c3`
and `000000000b0ea5a22df947dec154e4d09d7dcac3b6f11c6c0d59114e931ce80e481bdfc5`
(both consumed). All four hashes re-verified `successful=true` on Horizon
testnet in the same run.

## Testnet evidence — issued asset tUSD (2026-12-27)

Same optimistic code path with an issued asset instead of native XLM:
fresh issuer created `tUSD` (test-issued stand-in, **not** Circle USDC),
poster/worker trustlines, issuer funded poster 100 tUSD, poster locked
50 tUSD (15s delivery + 20s review), worker claimed in RELEASE.
Transcript `logs/asset_testnet_2026-12-27.txt`, machine-readable
`logs/asset_testnet_run.json`, reproduce with `asset_demo.py`.

| Step | Transaction |
|---|---|
| Create 50 tUSD escrow | `dd90dfec0077c33f1959bcd3465ccd45a5b43cccc9a0c8b4c1e6df17e6aa72a9` ([expert](https://stellar.expert/explorer/testnet/tx/dd90dfec0077c33f1959bcd3465ccd45a5b43cccc9a0c8b4c1e6df17e6aa72a9)) |
| Worker claims in RELEASE | `1124e1ce693e2946aad10de830ea5f9b5dbd8579fd4143e6e633688dcb8856a9` ([expert](https://stellar.expert/explorer/testnet/tx/1124e1ce693e2946aad10de830ea5f9b5dbd8579fd4143e6e633688dcb8856a9)) |

## Testnet evidence — base escrow (2026-12-24)

Both paths were executed live on Stellar testnet; verify on Horizon or any
explorer:

| Step | Transaction |
|---|---|
| Create escrow #1 (25 XLM, worker claim) | `1bf57c969f42a2f7458db86d38efa5eeefc4fb4fe4123b7bfc688c06f3bcc312` ([expert](https://stellar.expert/explorer/testnet/tx/1bf57c969f42a2f7458db86d38efa5eeefc4fb4fe4123b7bfc688c06f3bcc312)) |
| Worker claims escrow #1 | `3291071e2f505ed90e79142fcc974ed1ce202a5b35566a2e12543c3e9f52eb2a` ([expert](https://stellar.expert/explorer/testnet/tx/3291071e2f505ed90e79142fcc974ed1ce202a5b35566a2e12543c3e9f52eb2a)) |
| Create escrow #2 (10 XLM, 20 s refund window) | `82eca207e8c013d1e3b1bdf1ef631dd011ac84feb7e86c9c3696b3fca86d533b` ([expert](https://stellar.expert/explorer/testnet/tx/82eca207e8c013d1e3b1bdf1ef631dd011ac84feb7e86c9c3696b3fca86d533b)) |
| Poster refunds escrow #2 after deadline | `9ec6b286f770be4fcd1f5f48b05d6b97944339a48b90785511ad1b1ff3422d44` ([expert](https://stellar.expert/explorer/testnet/tx/9ec6b286f770be4fcd1f5f48b05d6b97944339a48b90785511ad1b1ff3422d44)) |

Claimable balance IDs: `0000000029567f2a8248b0f2d793b0c32f28cdc9ce1996120adacd9a5428963f3201f2ca`
and `00000000ca985f865ca06e256830d0e3aa0bbc2e6e217ea26cb81c566156d0f46fd46fc2`
(both now claimed, as expected). Full demo transcript: `demo-output.txt`.

## Architecture

- `orbit_escrow.py` — library: account/funding helpers, escrow creation
  with dual predicates, claim/refund, status lookup via Horizon.
- `cli.py` — command-line interface and the one-command demo.
- `optimistic_demo.py` — live testnet run of both Optimistic Release endings
  plus three predicate-rejected claim attempts (2026-12-27 evidence).
- `test_*.py` (7 files) — offline unit/mock
  tests (see "Tests" above for composition).
- `TRUST_BOUNDARIES.md` — guarantees, non-guarantees, trust assumptions.
- `frontend/index.html` — single-file Optimistic Release closed-loop
  simulation: create → LOCKED → REVIEW → RELEASE → CLAIMED/REFUNDED,
  phase/button matrix mirroring `optimistic_state`, 60s demo preset,
  on-page boundary self-check, share-link state, read-only Horizon
  testnet lookup (404 vs 5xx distinguished), §4 Freighter/Varial wallet signing (verified live)
  testnet signing (create + claim; verified live 2026-12-27).
- `logs/test_121_output.txt` — full verbose pytest evidence (121 passed,
  2026-12-26 run; suite is now 141 + 1 opt-in integration).
- `asset_demo.py` — live issued-asset (tUSD stand-in) optimistic escrow
  on testnet (2026-12-27 evidence in `logs/asset_testnet_run.json`).
- `.github/workflows/ci.yml` — CI: pytest + coverage + ruff.
- `FRONTEND_SPEC.md` — Optimistic Release UI spec; §4 signing is
  implemented in the frontend, deployment (Pages) pending push.
- `TIMELOCK.md` — plain-language predicate/timeline explanation.
- `POSITIONING.md` — honest pitch copy and judge Q&A crib.
- `VIDEO_SCRIPT_90S.md` — 90-second demo script; recorded version at
  `docs/orbitescrow-demo-90s.mp4` (92s narrated screen recording, 2026-12-27).
- `docs/evidence/` — evidence index, real screenshots (2026-12-27),
  labelled state cards, capture checklist.
- `SUBMISSION.md` — DoraHacks submission draft + pre-submit checklist.

Built on the official `stellar-sdk` for Python. The escrow itself is a
claimable balance on-chain; this repo adds no server or database, and
status lookups trust the Horizon instance queried.

## Honest limitations / roadmap

- The worker can claim before delivering — claimable balances cannot check
  work quality. OrbitEscrow guarantees *payment availability and refund*,
  not delivery. Next step: a Soroban contract variant with a delivery-hash
  reveal or an arbiter design (note: CAP-23 predicates cannot express
  true 2-of-3 multisig arbitration; that needs Soroban or multisig).
- Issued assets are supported (`--asset-code/--asset-issuer`, trustline
  helpers) and proven on testnet with real Circle USDC (2026-12-27,
  create 1b10cb5c… → worker claim 9d8204c2…); claimants must hold a
  trustline before claiming.
- Secrets are passed on the CLI for demo simplicity; production use should
  sign via a wallet/agent signer.

## License

MIT

## Security baseline / threat model (strict)
Full trust-boundary analysis: [TRUST_BOUNDARIES.md](TRUST_BOUNDARIES.md).
Automated negative tests: `test_negative_cases.py` (offline, mock-server).
- Guarantees: funds locked in claimable balance; first valid claim consumes it; poster refund only after deadline predicate.
- Does NOT guarantee: delivery/quality (worker can claim early), post-deadline race, wrong worker address recovery, mainnet safety (untested).
- Validation (offline, before network): Decimal amount max 7dp/no exponent, worker!=poster, StrKey public-key check.
- balance_id: resolved from the creating transaction's `claimable_balance_created` effect, with up to five attempts. No fallback guessing.
- status: 404 => claimed/gone (None); other errors raise, not conflated.
- Secrets on CLI: testnet demo only, visible in process list; never mainnet.
- Evidence: 10 testnet tx hashes above (base 2026-12-24, optimistic + tUSD 2026-12-27), each path once, plus 3 predicate-rejected attempts. Re-verify on Horizon before submission.
