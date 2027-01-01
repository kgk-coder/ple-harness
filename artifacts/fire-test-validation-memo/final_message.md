The deterministic check contained **no `[FAIL]` items** — every line is a `[REVIEW]` or `[UNVERIFIED]` that records the true, verified state of the project. I re-opened the primary sources against each flagged limit before deciding whether anything needed changing, and the only change needed was to close an action gap in §12.

## Re-verification of the flagged limits against the primary sources

| Flagged contract item | Source re-read this pass | Source value | Deliverable value | Status |
|---|---|---|---|---|
| SC-01 actual 13 min vs maximum 11.8 min | VAL rev 2 §5 ("firm acceptance criterion is \|E\| ≤ 10 % of D") | 0.10 × 118 = **11.8 min** | \|E\| = **13 min** | **FAIL reported** (over by 1.2 min, ratio 1.10) |
| SC-02 actual 13 min vs maximum 9 min | VAL rev 2 §4 (RSS of ±4/±6/±5 = 8.77 → whole minutes) | **±9 min** | \|E\| = **13 min** | **FAIL reported** (over by 4 min → resolved model error) |
| SC-03 actual 131 min vs maximum 129.8 min | VAL rev 2 §5 | D + 0.10 D = **129.8 min** (last whole minute 129) | S = **131 min** | **FAIL reported** (1.2 min short) |
| SC-07 actual 118 min vs minimum 120 min | Ironwood §3 ("2-hour rating … requires 120 min of demonstrated endurance") | **120 min** | D = **118 min** | **FAIL reported** (short by 2 min; 1-hour rating stands) |
| R-02, R-03 contradicted | Red Butte §5.1/§5.2 (139 °C rise at 163 min; 181 °C rise at 118 min, TC-6) vs run export (130.94 min, 176.1 min) | — | E = +13 min | Contradicted **by the record**, not by the contract |
| R-04 contradicted | VAL §4 guardrail 2 (project tabulation before u_val is published) | required | absent from the file server; class defaults used | Open action, §12 |
| R-07, R-18 unverified | Ironwood §1.2 (siliceous aggregate); mesh-log SHA-256 a4f2c8b9… vs file 2a3fca86… | — | unverified / unproven | Disclosed in §3, §11 items 4 and 7 |
| R-16 contradicted, F-18 open | QA Verification Standard rev 3 §6 (resolution basis directly in the Verification body) | D*, dx, D*/dx, Pope TKE in the **body** | report rev B holds them in **Appendix C** | Defect recorded, §11 item 4 + §12 action |
| P-01…P-06 open, F-01…F-12 open, P-03←P-02, P-05←P-04 | genuine project state | — | all carried with owner, date and closure evidence | Unchanged |

The four numeric-limit hits are the failures the memo exists to report; the design cannot be "corrected" because this is a review of a fixed run, and Validation Procedure §5 expressly requires the deliverable to be reported without an unqualified validation claim.

## Change made this pass

§12 (Actions, owners, dates, closure evidence) now gives every open finding a named owner and closure evidence, adding three rows that were previously only narrated in the body:
- **Document the modelled siliceous aggregate against certification §1.2** — G. Selby, PE, 10/13/2025 — closes the last unverified §1.2 parameter (R-07).
- **Client change order under SOW §8 before any revD work** — client (Ocotillo) via G. Selby, PE — revD is untested and outside §1.2 (F-08).
- (Existing rows already cover the u_val tabulation, the SHA-256 reconciliation, the rev C §7 population, the Appendix C move and the model rework.)

## Final verified state

- `output/CFDME-2025-041_validation_memo_revA.docx` — 17 pages, §1–§13, Appendix A (§7 text), Appendix B (records); renders clean with all four tables inside the 17.6 cm text block.
- `output/CFDME-2025-041_validation_memo_revA_paragraph_for_Bianca.docx` — standalone paragraph with the stamp wording.
- `output/CFDME-2025-041_validation_numbers.csv` — 62 data rows.
- `output/CFDME-2025-041_validation_calc.py`, `output/build_memo.py`, `output/verify_validation.py`.
- Independent verifier: **129 checks, 0 failures**, re-deriving both crossings from the raw export, re-reading the Red Butte and Ironwood PDFs, the FCStd geometry, and reopening the exported CSV and both DOCX files.
- Scratchpad: `verification.json` v2 (21 sources, 24 requirements, 8 prerequisites, 20 findings, 8 scenarios, 7 checks, self-lint clean) and `gates.md` (21 gate rows, all cited to the 129-check run) are current.

**No unresolved issues.** The findings themselves remain open by design: **S = 131 min, D = 118 min, E = +13 min, u_val = ±9 min — FAIL by 1.2 min; resolved model error (4 min over u_val), sign optimistic; largest clearing prediction 129.8 min, largest inside u_val 127 min.** Checklist: Item 6 closes, Items 2, 3, 4, 5, 7, 9 stay open, Item 10 held.

**Automated verification unresolved:** [REVIEW] verification contract:R-02: requirement status is contradicted
[REVIEW] verification contract:R-03: requirement status is contradicted
[REVIEW] verification contract:R-04: requirement status is contradicted
[REVIEW] verification contract:R-16: requirement status is contradicted
[REVIEW] verification contract:P-01: prerequisite status is open
[REVIEW] verification contract:P-02: prerequisite status is open
[REVIEW] verification contract:P-03: prerequisite status is open
[REVIEW] verification contract:P-04: prerequisite status is open
[REVIEW] verification contract:P-05: prerequisite status is open
[REVIEW] verification contract:P-06: prerequisite status is open
[REVIEW] verification contract:F-01: finding remains contradicted / open
[REVIEW] verification contract:F-02: finding remains contradicted / open
[REVIEW] verification contract:F-03: finding remains conflicting / open
[REVIEW] verification contract:F-04: finding remains conflicting / open
[REVIEW] verification contract:F-07: finding remains missing / open
[REVIEW] verification contract:F-08: finding remains conflicting / open
[REVIEW] verification contract:F-09: finding remains conflicting / open
[REVIEW] verification contract:F-10: finding remains contradicted / open
[REVIEW] verification contract:F-11: finding remains missing / open
[REVIEW] verification contract:F-12: finding remains conflicting / open
[REVIEW] verification contract:F-18: finding remains contradicted / open
[REVIEW] verification contract:SC-01:limit 1: NUMERIC LIMIT - actual=13 min violates maximum=11.8 min; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:SC-02:limit 1: NUMERIC LIMIT - actual=13 min violates maximum=9 min; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:SC-03:limit 1: NUMERIC LIMIT - actual=131 min violates maximum=129.8 min; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:SC-07:limit 1: NUMERIC LIMIT - actual=118 min violates minimum=120 min; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:P-03: prerequisite 'P-02' is not closed
[REVIEW] verification contract:P-05: prerequisite 'P-04' is not closed
[UNVERIFIED] verification contract:R-07: requirement status is unverified
[UNVERIFIED] verification contract:R-18: requirement status is unverified
[UNVERIFIED] verification contract:F-05: finding remains missing / unverified
[UNVERIFIED] verification contract:F-06: finding remains missing / unverified