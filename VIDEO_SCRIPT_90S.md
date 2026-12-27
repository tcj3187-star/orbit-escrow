# OrbitEscrow — 90-second demo video script (one take)

Status: **recorded 2026-12-27** as `docs/orbitescrow-demo-90s.mp4` (92s,
720p narrated screen recording, TTS narration, 12s+14s demo windows; not a
human one-take — the script below is the narration source). Original plan: record in one take, no
cuts that hide waiting. If a step fails on camera, keep recording, say so,
and re-shoot the whole take — never splice a success from another run.

## Setup (before pressing record)

- Browser tab 1: `frontend/index.html` opened from the repo (local file).
- Browser tab 2: Horizon testnet page for tx
  `3884d71389e490dd66ef31e155b6f7cca54c6c7b07b979b6541aa4033569d507`
  (optimistic silence-claim evidence, 2026-12-27).
- Terminal in repo root, font ≥16pt, command pre-typed but not run:
  `.venv/bin/python -m pytest -q`
- Window 1920×1080, zoom so the phase timeline + both buttons are readable.
- No secret keys on screen at any point. Sample keys only (demo preset).
- Say "testnet prototype, local simulation page" in the first 10 seconds.

## Second-by-second

| Time | On screen (do exactly this) | Narration (English, read verbatim or close) |
|---|---|---|
| 0:00–0:08 | Title + subtitle + pills visible. Cursor on "Testnet prototype / Simulator never signs". | "OrbitEscrow: time-locked micro-escrow for cross-border freelance work, on Stellar. This local simulator does not sign; the separate wallet flow is testnet-only." |
| 0:08–0:18 | Scroll to create card. Click **▶ 60s demo preset (20s + 30s, sample keys)**. | "A client locks 25 XLM for a deliverable. Delivery window twenty seconds, review window thirty. In production these are days — the schedule is the same." |
| 0:18–0:32 | LOCKED phase highlighted, countdown ticking, both buttons disabled. Hover each disabled button. | "Locked: neither side can move the funds. The freelancer cannot claim early, the client cannot snatch it back. That is enforced by claimable-balance time predicates, CAP-23 — no custodian, no custom contract." |
| 0:32–0:38 | Wait for flip to REVIEW (at ~20s after click; pad narration if early/late). | "Delivery window ends. Now review." |
| 0:38–0:52 | REVIEW: poster button enabled, worker disabled. Hover poster button, **do not click**. | "In review, only the client can dispute and reclaim. The freelancer waits. If the client does nothing — silence releases the payment. No arbiter judges quality; time is the only judge, and we say that plainly." |
| 0:52–1:00 | Wait for RELEASE flip. Point at both buttons flipping in the same tick. | "Review ends. Watch both buttons: they flip in the same second. The windows never overlap, so there is no post-deadline race." |
| 1:00–1:10 | Click **Worker: claim payment**. CLAIMED terminal + result line visible. | "The freelancer claims. Terminal state. On-chain, the claimable balance is consumed atomically — the refund path can no longer pay out. No double-claim." |
| 1:10–1:20 | Switch to Horizon tab, show the 2026-12-24 worker-claim tx. Then back, scroll to Evidence table. | "This simulation is not the proof. Both escrows ran live on testnet — base paths December 24, optimistic dispute and silence endings December 27, eight transactions, hashes in the README. Three claims that break the time rules were rejected by the network itself." |
| 1:20–1:30 | Terminal: run `.venv/bin/python -m pytest -q`, show `139 passed, 1 skipped`. End on README evidence table. | "121 offline tests, including boundary seconds dispute-minus-one to release. Mainnet is untested, XLM only. OrbitEscrow guarantees payment availability and a deadline — not delivery quality. Thank you." |

Total narration ≈ 230 words ≈ 90 seconds at a calm pace. If running long,
cut the CAP-23 clause (0:18–0:32) first; never cut the honesty lines at
0:38–0:52, 1:10–1:20, or 1:20–1:30.

## Optional second take (dispute path, +30s, only if the platform allows >90s)

Repeat the demo preset; in REVIEW click **Poster: dispute & reclaim**,
confirm the dialog, show REFUNDED terminal. Narration: "Same escrow, other
ending: the client disputes inside the review window and reclaims. After
the window, this button is dead — that deadline is the freelancer's
protection."

## Recording checklist

- [ ] One take, no spliced success; failed take = full re-shoot
- [ ] "Testnet / simulation / never signs" said in first 10s
- [ ] Both buttons visible at every flip; never both enabled on camera
- [ ] No secret key, token, or personal data anywhere on screen
- [ ] Horizon tx shown is the real 2026-12-27 hash above (re-verify it
      resolves before recording; if it does not, drop that shot and say so)
- [ ] `139 passed, 1 skipped` shown from a live run, not a screenshot
- [ ] Export 1080p MP4, filename `orbitescrow-demo-90s.mp4`; note duration
      and recording date in SUBMISSION.md when uploaded
- [ ] Upload location + public link confirmed by owner before submitting

## Fallbacks

- Horizon slow/down: skip tab 2, show README evidence table instead, and
  say "hashes are in the README for you to verify" — do not fake a load.
- Demo preset misclick: restart the take from 0:00; do not narrate over a
  half-run escrow.
- Platform limit <90s: use the 0:00–1:10 cut and move evidence/tests to
  the submission text; keep every honesty line.
