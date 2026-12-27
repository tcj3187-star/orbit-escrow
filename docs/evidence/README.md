# Evidence index

What each artefact proves — and what it does not. Read with the
"Evidence verification table" in the repo README.

| Artefact | Proves | Does not prove |
|---|---|---|
| `../../logs/test_121_output.txt` | 121 offline unit/mock tests passed 2026-12-26 (exit 0), incl. LOCKED/REVIEW/RELEASE boundary seconds | Live-network behaviour; coverage (not measured) |
| `05_test-log-card.png` | Visual summary of the log tail (text render) | Anything beyond the log itself |
| `01_create-form.png` … `07_evidence-table.png` | Real Chromium screenshots (2026-12-27) of the simulation: LOCKED both buttons disabled, REVIEW/RELEASE exactly one enabled, CLAIMED/REFUNDED "(simulated)" visible | On-chain behaviour — the simulator does not sign; §4 is a separate testnet wallet flow |
| `08_test-log.png` | Rendered page of real 2026-12-27 pytest (121 passed) + optimistic testnet transcript | A live terminal — it is a text render of real output |
| `01_locked-state-card.png` … `04_terminal-state-card.png` | State-machine summary cards, labelled on-image | That a browser rendered it (superseded by the real screenshots above) |
| 8 testnet tx hashes (README) | Base paths once (2026-12-24) + optimistic dispute/silence endings once (2026-12-27), plus 3 predicate-rejected claim attempts | Mainnet; fees; repeated-run reliability |
| `../orbitescrow-demo-90s.mp4` + `../../VIDEO_SCRIPT_90S.md` | 92s narrated screen recording (2026-12-27, TTS narration) of simulation + evidence + real run output | A human one-take recording; public upload (link pending) |
| `../../demo-output.txt` | Transcript of the 2026-12-24 live demo run | Post-fix behaviour (code changed since) |

Done 2026-12-27: optimistic testnet run with new hashes, real
screenshots, demo video. Still pending: public repo/URL and public video
link (owner confirmation), Freighter signing (spec only, not claimed).
