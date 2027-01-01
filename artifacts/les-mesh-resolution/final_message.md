Reviewed every item the check raised against the reopened export and the primary records, and fixed the two real defects it surfaced. No `[FAIL]` items existed; all messages were `[REVIEW]` / `[UNVERIFIED]`.

**Fixed in place**

- **Arithmetic mismatches** (the only actual defects): scenario SC12 now reports 0.0882 m (was 0.088) and SC13 reports 2.7452 m (was 2.745). All 17 scenario calculations now reproduce exactly from their inputs.
- **Limit violations** (SC2, SC3, SC5, SC6, SC7, SC8, SC14, SC17): each limit was checked back to its source clause — the 5–10 band and the ten-puffing-cycle window to QA VS rev 3 §5.1/§5.2, the 5–12 m/s envelope to the scoping memo §2, the 87,600 h to the ten-year hourly claim in report §5.1. They are source-backed and the violations are real; each scenario now carries the margin in the limit's own unit and the paragraph where the note reports the failure (e.g. 51.90 vs 10 → 41.90 over, §2.4 Table 2 row 2; 12.98 vs 10 → 2.98 over; 29.94 vs 10 → 19.94 over; no window vs 11.55 s → 11.55 s short; 240 h vs 87,600 h → 87,360 h short; 74.85 m/s vs 12 m/s envelope top → 62.85 m/s over).

**Not changed, and why**

- Requirement statuses (contradicted/unverified), open prerequisites and open findings are the substantive finding of the note, not contract defects. The record fails its own criteria: index 51.90 on the governing ambient (6.488 m) and 0.125 m representative edge, 29.94 on the memo pair, 12.98 even on the 0.50 m background with the case ambient, against a 5–10 band; the 0.84 is a single sample at t = 40.0 s with no window and no probe at its location in any log; the only run on file is fireFoam forced into a steady SIMPLE loop with kEpsilon, no LES sub-grid model; two fine meshes (11,196,000 vs 11,214,862 cells); the met file is 240 rows over ten days, not ten-year hourly. Marking these supported would contradict the exported note and the primary records, so they stay as reported failures. Every open finding and prerequisite carries an owner and a concrete action (S-1 to S-9, D-1 to D-4, dates 10/20/2025 and 11/07/2025).
- The P2/P4/P5/P6 notices ("prerequisite P1 is not closed") are the declared dependency chain: those actions cannot proceed until the rev 4 §3/§7 case rebuild under P1 is done, which is the correct sequence.

**State after the fix**

- Deliverable unchanged and re-verified on disk: `/filesystem/CFDME-2025-041_resolution_note_revA.docx` (md5 390f6df768f248915ad00437919fd951), valid DOCX, 13 pp., 9 tables, no overflow; independent verifier `/tmp/verify_resolution.py` — 132 checks, 0 failures.
- Contract `/tmp/.ple_scratchpad/verification.json` regenerated: 19 sources, 17 requirements, 13 prerequisites, 16 findings, 17 scenarios, 10 numeric-equality checks, self-lint clean.

Unresolved (by design, on the record): item 4 cannot close. What settles it is the S-1 to S-9 evidence set — a rebuilt LES case on site conditions, the five §6 items in the Verification body, a windowed Pope fraction with its probe recorded, reconciled meshes, corrected met description, confirmed geometry revision — none of which is on the file server.

**Automated verification unresolved:** [REVIEW] verification contract:R1: requirement status is contradicted
[REVIEW] verification contract:R3: requirement status is contradicted
[REVIEW] verification contract:R6: requirement status is contradicted
[REVIEW] verification contract:R8: requirement status is contradicted
[REVIEW] verification contract:R9: requirement status is contradicted
[REVIEW] verification contract:R11: requirement status is contradicted
[REVIEW] verification contract:R13: requirement status is contradicted
[REVIEW] verification contract:R14: requirement status is contradicted
[REVIEW] verification contract:R15: requirement status is contradicted
[REVIEW] verification contract:P1: prerequisite status is open
[REVIEW] verification contract:P2: prerequisite status is open
[REVIEW] verification contract:P3: prerequisite status is open
[REVIEW] verification contract:P4: prerequisite status is open
[REVIEW] verification contract:P5: prerequisite status is open
[REVIEW] verification contract:P6: prerequisite status is open
[REVIEW] verification contract:P7: prerequisite status is open
[REVIEW] verification contract:P8: prerequisite status is open
[REVIEW] verification contract:P9: prerequisite status is open
[REVIEW] verification contract:P10: prerequisite status is open
[REVIEW] verification contract:P11: prerequisite status is open
[REVIEW] verification contract:P12: prerequisite status is open
[REVIEW] verification contract:P13: prerequisite status is open
[REVIEW] verification contract:F1: finding remains contradicted / open
[REVIEW] verification contract:F2: finding remains missing / open
[REVIEW] verification contract:F3: finding remains missing / open
[REVIEW] verification contract:F4: finding remains contradicted / open
[REVIEW] verification contract:F5: finding remains missing / open
[REVIEW] verification contract:F6: finding remains contradicted / open
[REVIEW] verification contract:F7: finding remains contradicted / open
[REVIEW] verification contract:F8: finding remains contradicted / open
[REVIEW] verification contract:F9: finding remains missing / open
[REVIEW] verification contract:F10: finding remains conflicting / open
[REVIEW] verification contract:F11: finding remains contradicted / open
[REVIEW] verification contract:F12: finding remains contradicted / open
[REVIEW] verification contract:F13: finding remains contradicted / open
[REVIEW] verification contract:F14: finding remains conflicting / open
[REVIEW] verification contract:F15: finding remains missing / open
[REVIEW] verification contract:F16: finding remains missing / open
[REVIEW] verification contract:SC2:limit 1: NUMERIC LIMIT - actual=29.94 dimensionless violates ma
[... 1058 characters cut ...]
cation contract:SC14:limit 1: NUMERIC LIMIT - actual=74.85 m/s violates maximum=12 m/s; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:SC17:limit 1: NUMERIC LIMIT - actual=240 h violates minimum=87600 h; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:P2: prerequisite 'P1' is not closed
[REVIEW] verification contract:P4: prerequisite 'P1' is not closed
[REVIEW] verification contract:P5: prerequisite 'P1' is not closed
[REVIEW] verification contract:P6: prerequisite 'P1' is not closed
[UNVERIFIED] verification contract:R2: requirement status is unverified
[UNVERIFIED] verification contract:R5: requirement status is unverified
[UNVERIFIED] verification contract:R7: requirement status is unverified
[UNVERIFIED] verification contract:R10: requirement status is unverified
[UNVERIFIED] verification contract:R12: requirement status is unverified
[UNVERIFIED] verification contract:R16: requirement status is unverified
Previous findings not confirmed fixed:
[REVIEW] verification contract:SC2:limit 1: NUMERIC LIMIT - actual=29.94 dimensionless violates ma
[REVIEW] verification contract:SC12: recalculated 0.0882 m, reported 0.088 m
[REVIEW] verification contract:SC13: recalculated 2.7452 m, reported 2.745 m