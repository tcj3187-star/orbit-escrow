# OrbitEscrow — judge / agent run guide

Zero-contract, time-locked optimistic escrow on Stellar (CAP-23 claimable-balance predicates).

## Fastest verification (no keys, no funds)

```bash
python verify_evidence.py   # re-queries all 16 claimed testnet tx hashes on Horizon; expect ALL VERIFIED
```

Live demo (sandbox simulator + real Varial/Freighter-API wallet signing on testnet):
https://tcj3187-star.github.io/orbit-escrow/frontend/

## Run the tests

```bash
pip install -r requirements.txt
python -m pytest -q         # 141 passed, 1 skipped (opt-in live integration)
```

## Try the CLI (testnet only, Friendbot-funded)

```bash
python cli.py --help
```

Default create mode is Optimistic Release (LOCKED → REVIEW → RELEASE);
the base variant is behind `--base` for comparison only.

## Where things are

- `orbit_escrow.py` — core library (predicates, create/claim, issued assets incl. Circle testnet USDC)
- `frontend/index.html` — single-file demo; §1–3 sandbox never signs, §4 real wallet signing
- `docs/evidence/` — 17 screenshots incl. real Varial signing flow
- `docs/orbitescrow-demo-v2.mp4` — 81s demo video, testnet labelled throughout
- `SUBMISSION.md` — full submission text with hashes and honest boundaries

## Honest boundaries

Predicates express time, not judgement: no arbitration, no early release,
REVIEW-window reclaim is unilateral. Testnet only, zero live users.
See `TRUST_BOUNDARIES.md`.
