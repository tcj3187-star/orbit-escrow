# Screenshot evidence — capture checklist

Honest status (2026-12-27): **real browser screenshots captured** with
headless Chromium (Playwright) from `frontend/index.html`:
`01_create-form.png` … `08_test-log.png` (08 is a rendered page of the real
2026-12-27 pytest + optimistic-testnet output, labelled as such on-image).
The older `*_state-card.png` / `05_test-log-card.png` are state cards
rendered from code/test data, labelled on-image, kept for reference.

## How to capture (same for every shot)

Open `frontend/index.html` from the repo, window ≥1280px wide, zoom 100%.
Click **▶ 60s demo preset (20s + 30s, sample keys)** once and shoot the
sequence as it runs — one run produces shots 02–05 in order.

| File | Moment | Must be visible | Acceptance |
|---|---|---|---|
| `01_create-form.png` | Before clicking demo | Title, testnet/simulation pills, create card, demo preset button | "never signs" pill readable |
| `02_locked.png` | 0–20s after demo click | LOCKED highlighted, countdown, **both** buttons disabled | Button labels "locked until review" |
| `03_review.png` | 20–50s | REVIEW highlighted, poster enabled, worker disabled | Exactly one button enabled |
| `04_release.png` | After 50s, before claiming | RELEASE highlighted, worker enabled, poster disabled | Exactly one button enabled (the other one) |
| `05_claimed.png` | After clicking worker claim | CLAIMED terminal, result line "(simulated)" | Word "simulated" visible — do not crop it out |
| `06_refunded.png` | Second demo run, dispute in REVIEW + confirm | REFUNDED terminal, result line "(simulated)" | Same as above |
| `07_evidence-table.png` | Scroll to bottom card | Evidence table with 4 truncated hashes + honesty note | Note about base-escrow-only readable |
| `08_test-log.png` | Terminal after `.venv/bin/python -m pytest -q` | `121 passed` line + command | Real terminal, not an editor |

## Rules

- No secret keys, tokens, or personal data in any shot (sample keys only).
- Do not crop out "simulation / simulated / testnet" labels.
- PNG, no filters, no annotation arrows baked in (annotate in the
  submission text instead).
- Capture date/browser: 2026-12-27, headless Chromium via Playwright, 1400×1000.
