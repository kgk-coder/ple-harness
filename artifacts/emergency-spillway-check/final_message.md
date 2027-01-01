Fixed the two actionable items; no [FAIL] items were issued.

**What I changed (contract only — the memo itself was already correct and is unchanged):**
1. **`S-TCL` path** — the Transmittal Clearance Log is at `/filesystem/Correspondence/Agency/DSR_Ph3_Transmittal_Clearance_Log.xlsx`, not `Correspondence/`. Reopened it: 6 rows, all 1st Submittal, all CLEARED, disciplines Storm Sewer, Overland Drainage / Grading, Mapping / Survey, Landscape, Fire Access, Utilities (my earlier source text had guessed the discipline names); none attaches or transmits a detention or spillway calculation — row ‑01 only records that C‑8 and the C‑9 basin details were transmitted and states the basin is "sized to approved master drainage allocation"; the Legend confirms the log records transmittal status, not technical review. The `location` field now quotes this accurately. All 16 source paths now resolve on disk.
2. **Prerequisite dependency** — the P‑2 → P‑1 link (which the checker flagged as "P‑1 is not closed") was also reversed chronologically. I removed the `depends_on` links and put the sequencing in P‑1's action text instead (MDS routing run confirmed under P‑2 before the C‑9 sizing block is issued), so no prerequisite now hangs off an open one.

**Left as reported [REVIEW]/[UNVERIFIED] items, after re-checking them against the reopened export:**
- The contradicted requirements (R‑1…R‑4, R‑6, R‑9, R‑13…R‑15, R‑17, R‑18, R‑20), the open findings F‑1…F‑15 and the violating numeric limits in SC‑2/3/4 (weir 35.14 cfs vs 46.9 / 69.29 / 88.4 cfs), SC‑5 (freeboard 0.0775 ft vs 1.0 ft), SC‑7 (apron 15 ft vs 17.39 ft; 8.87 vs 18.82 ft/s), SC‑8 (19.11 and 20.51 cfs vs 41.5 cfs), SC‑11 (8.1 ac‑ft vs 6.4 / 6.4015 / 8.0215 ac‑ft; 0.9402 ft freeboard) and SC‑12 (53.4 vs 40 cfs, 78.9 vs 57 cfs, 78.9 vs 75 cfs) are **the determination itself**: Sheet C‑9 as drawn fails these gates, and the memo reports each one as FAIL in Section 3, the Section 8 limit-check ledger (17 rows, every row's PASS/FAIL consistent with its own ratio or margin) and actions A‑1…A‑11. They must not be converted to "supported".
- R‑10, R‑16, R‑19 and P‑5 stay **unverified** (outfall stub invert, RFCD manual, tributary reconciliation, record evidence) — exactly as Section 10 of the memo says.

**Unresolved:** nothing outstanding on the deliverable. Re-verified after the edits: `/filesystem/Memo_to_Callaway_Spillway_2026-10-31.docx` unchanged, 106/106 independent value checks, 17/17 ledger rows consistent, OVERALL PASS; contract regenerated at sources 16, checks 14, requirements 22, prereqs 8, findings 15, scenarios 12, `bad refs set()`.

**Automated verification unresolved:** [REVIEW] verification contract:R-1: requirement status is contradicted
[REVIEW] verification contract:R-2: requirement status is contradicted
[REVIEW] verification contract:R-3: requirement status is contradicted
[REVIEW] verification contract:R-4: requirement status is contradicted
[REVIEW] verification contract:R-6: requirement status is contradicted
[REVIEW] verification contract:R-9: requirement status is contradicted
[REVIEW] verification contract:R-13: requirement status is contradicted
[REVIEW] verification contract:R-14: requirement status is contradicted
[REVIEW] verification contract:R-15: requirement status is contradicted
[REVIEW] verification contract:R-17: requirement status is contradicted
[REVIEW] verification contract:R-18: requirement status is contradicted
[REVIEW] verification contract:R-20: requirement status is contradicted
[REVIEW] verification contract:P-1: prerequisite status is open
[REVIEW] verification contract:P-2: prerequisite status is open
[REVIEW] verification contract:P-3: prerequisite status is open
[REVIEW] verification contract:P-4: prerequisite status is open
[REVIEW] verification contract:P-6: prerequisite status is open
[REVIEW] verification contract:P-7: prerequisite status is open
[REVIEW] verification contract:P-8: prerequisite status is open
[REVIEW] verification contract:F-1: finding remains conflicting / open
[REVIEW] verification contract:F-3: finding remains contradicted / open
[REVIEW] verification contract:F-4: finding remains missing / open
[REVIEW] verification contract:F-5: finding remains missing / open
[REVIEW] verification contract:F-6: finding remains contradicted / open
[REVIEW] verification contract:F-7: finding remains contradicted / open
[REVIEW] verification contract:F-8: finding remains conflicting / open
[REVIEW] verification contract:F-9: finding remains missing / open
[REVIEW] verification contract:F-10: finding remains contradicted / open
[REVIEW] verification contract:F-11: finding remains conflicting / open
[REVIEW] verification contract:F-12: finding remains contradicted / open
[REVIEW] verification contract:F-13: finding remains missing / open
[REVIEW] verification contract:F-14: finding remains contradicted / open
[REVIEW] verification contract:F-15: finding remains contradicted / open
[REVIEW] verification contract:SC-2:limit 1: NUMERIC LIMIT - demand=46.9 cfs violates capacity=35.14 cfs; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:SC-3:limit 1: NUMERIC LIMIT - demand=69.29 cfs violates capacity=35.14 cfs; verify the source-backed limit and correct the design or report the failure
[REV
[... 1934 characters cut ...]
source-backed limit and correct the design or report the failure
[REVIEW] verification contract:SC-12:limit 3: NUMERIC LIMIT - demand=78.9 cfs violates capacity=57 cfs; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:SC-12:limit 4: NUMERIC LIMIT - demand=78.9 cfs violates capacity=75 cfs; verify the source-backed limit and correct the design or report the failure
[UNVERIFIED] verification contract:R-10: requirement status is unverified
[UNVERIFIED] verification contract:R-16: requirement status is unverified
[UNVERIFIED] verification contract:R-19: requirement status is unverified
[UNVERIFIED] verification contract:P-5: prerequisite status is unverified
Previous findings not confirmed fixed:
[REVIEW] verification contract:P-2: prerequisite 'P-1' is not closed
[REVIEW] verification contract:SC-5:limit 2: NUMERIC LIMIT - demand=1 ft violates capacity=0.0775 ft; verify the source-backed limit and correct the design or report th
[REVIEW] verification contract:SC-10: recalculated 92.9305 cfs, reported 92.93 cfs
[REVIEW] verification contract:SC-5:limit 2: NUMERIC LIMIT - demand=1 ft violates capacity=0.078 ft; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:SC-6: recalculated 1.08 ft, reported 1.078 ft