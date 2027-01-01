No `[FAIL]` items were reported.

- **Fixed `[UNVERIFIED]` CHK1/CHK2:** added explicit `path`, `location`, `scope`, `applies_to`, `applicability` and `revision` metadata to both the check records and their nested `source` objects in the verification contract; `applies_to` is a nonempty string. `verification.json` was regenerated with 13 sources, 2 checks, 13 requirements, 4 prerequisites, 3 findings and 2 scenarios.
- **`[REVIEW]` items retained as factual open conditions:** P1, P2, P3, F1 and SC1 remain open/failing at the **07/14/2025** cutoff because Kelloway Township final approval under **EP-25-0418** is not on record — **0 of 1 required approval**. Those items cannot be closed without evidence that does not exist in the record; closing them would misstate the basis. SC1’s `actual = 0`, `minimum = 1 final approvals` correctly records the failed gate, which the letter and OpenProject WP 47 report.

The letter `/filesystem/Halbray_Backfeed_Reply.docx` is unchanged and re-verified on the reopened export: **71/71 checks passed**. OpenProject work package **47** remains in project 3 with the clearing actions and 07/28/2025 evidence deadline.

**Automated verification unresolved:** [REVIEW] verification contract:P1: prerequisite status is open
[REVIEW] verification contract:P2: prerequisite status is open
[REVIEW] verification contract:P3: prerequisite status is open
[REVIEW] verification contract:F1: finding remains supported / open
[REVIEW] verification contract:SC1:limit 1: NUMERIC LIMIT - actual=0 final approvals violates minimum=1 final approvals; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:P2: prerequisite 'P1' is not closed
[REVIEW] verification contract:P3: prerequisite 'P2' is not closed