# OrbitEscrow Frontend Spec — Optimistic Release (Neon 70-point variant)

Status: **simulation built, Freighter signing experimental**. `frontend/index.html` now
implements the single-page Optimistic Release closed loop as a local
simulation (create → LOCKED → REVIEW → RELEASE → terminal, phase/button
matrix, 50s demo preset, boundary self-check). The simulator does not sign.
Section 4 implements separate Freighter testnet signing, not yet verified live
with the extension. The Python optimistic demo ran live on testnet; public
frontend deployment is pending.

## Product shape

One page, two roles (poster / worker), one escrow per shareable link.
No account system, no backend, no custodian: the page reads Horizon
(testnet) and asks the user's wallet to sign. Target: a judge understands
the whole mechanism in 60 seconds without reading the README.

## State model (must mirror `orbit_escrow.optimistic_state` exactly)

| Phase | Condition (unix) | Worker button | Poster button | Banner copy |
|---|---|---|---|---|
| LOCKED | `now < dispute_start` | disabled "Locked until review" | disabled "Locked until review" | "Delivery window — neither side can move the funds." |
| REVIEW | `dispute_start <= now < release_after` | disabled "Waiting out review" | **enabled "Dispute & reclaim"** | "Review window — poster silence releases payment." |
| RELEASE | `release_after <= now` | **enabled "Claim payment"** | disabled "Review window closed" | "Optimistic release — worker can claim; poster can no longer reclaim." |
| CLAIMED | balance consumed by worker | — | — | "Paid to worker. Terminal." |
| REFUNDED | balance consumed by poster | — | — | "Reclaimed by poster during review. Terminal." |

Rules:
- Boundaries are half-open `[dispute_start, release_after)`; at exactly
  `release_after` the worker button enables and the poster button
  disables in the same tick. There is never a moment both are enabled
  (no race — this is the headline difference from the base escrow).
- Client clock is display-only. Before enabling any claim button the page
  re-reads Horizon ledger time / balance status; if Horizon disagrees
  with the local clock, Horizon wins and the banner says so.
- Terminal states come from Horizon (balance gone + claim operation
  claimant), never from local optimism. A submitted-but-unconfirmed
  claim shows "pending confirmation", buttons disabled.

## Create flow (poster)

Fields: worker `G...` address (StrKey checksum validated inline),
amount XLM (decimal string, ≤7 dp, same rules as
`OrbitEscrow.validate_amount`), delivery window (hours, 1h–90d),
review window (hours, 1h–90d, default 48h), task description
(SHA-256 computed in-page; only the 22-hex memo prefix goes on-chain —
label it "reference, not proof", matching TRUST_BOUNDARIES.md).
Validation errors use the library's stable error codes
(`BAD_WINDOW`, `WINDOW_TOO_LONG`, `SAME_PARTY`, `BAD_SCHEDULE`, …)
mapped to plain language; no raw exception text.
On submit: build `create_claimable_balance` with
`build_optimistic_claimants` predicates, sign via Freighter
(testnet passphrase enforced — refuse to sign if wallet is on mainnet),
then show balance ID + share link `?balance=<72hex>&dispute=<unix>&release=<unix>`.

## Escrow view (both roles, from share link)

- Amount, both addresses (truncated, copy button), task memo prefix.
- Phase banner + countdown to next phase boundary (review start or
  release), ticking each second, `seconds_until_review` /
  `seconds_until_release` semantics.
- Horizontal timeline: LOCKED → REVIEW → RELEASE with current phase
  highlighted; terminal state replaces it.
- Horizon status poll every 10s and on focus; 404 = consumed (then fetch
  claim op to label CLAIMED vs REFUNDED), other errors = "status
  unknown — retrying", never rendered as claimed.
- Explorer links: balance ID and every tx hash to Stellar Expert testnet.

## Signing & safety

- Freighter only; **never** a secret-key input field anywhere (the
  simulation's "Never paste a secret key" warning stays).
- Network guard: if Freighter reports public network, block all signing
  with an explicit testnet-only message (mainnet is untested).
- Wrong-role guard: connected wallet matching neither claimant sees
  read-only view; matching poster in REVIEW sees dispute; matching
  worker in RELEASE sees claim.
- Dispute is destructive and final: confirm dialog stating "reclaiming
  ends the escrow; the worker cannot be paid from it afterwards."

## 90-second demo script (judge path)

1. (0–15s) Create escrow: delivery 20s, review 30s, 25 XLM testnet.
2. (15–35s) LOCKED: both buttons disabled, countdown visible.
3. (35–65s) REVIEW: poster button enables, worker's stays disabled;
   poster does nothing — silence is the mechanism.
4. (65–90s) RELEASE flips at the boundary; worker claims via Freighter;
   terminal CLAIMED + explorer link. Optional second run: poster
   disputes in REVIEW → REFUNDED.

## Acceptance criteria

- [ ] Phase/button matrix matches the table at boundary seconds
      `dispute-1, dispute, release-1, release` (same cases as
      `test_optimistic_release.py`).
- [ ] No state renders both claim buttons enabled.
- [ ] Mainnet wallet cannot sign; no secret-key field exists.
- [ ] Horizon 404 vs 5xx rendered distinctly; pending claim never
      rendered as terminal before confirmation.
- [ ] One real testnet optimistic escrow created, disputed-or-released,
      hashes linked from README (replaces "not yet live-run" note).
- [ ] Works from share link in a fresh browser profile, read-only
      without a wallet.
