## Deterministic recheck: no [FAIL] items; one genuine contract defect found and fixed

### [FAIL] items
There were none in this report. Every entry is a **[REVIEW]** or **[UNVERIFIED]** line of the verification contract, i.e. a state of the record at 07/14/2025 rather than a defect in a deliverable. I reopened the export and re-derived each class against the primary sources before leaving any of them in place.

### Defect found and corrected (a real one)
Contract check **C4** declared its location as `§4 table, row "Customer's interconnection facilities"`. Reopening the exported .docx and resolving that location failed: the row label in the export is `Customer’s interconnection facilities — design checks` (typographic apostrophe, longer label). The declared location has been corrected in `make_verification.py` / `verification.json`, and a new independent audit script (`/tmp/.ple_scratchpad/verify_checks_locations.py`) now reopens `/filesystem/Corwyn_PTO_Memo.docx`, locates each of the six declared check locations and extracts the value from that location:
- C1 3.88 h, C2 3.11 h (§3.2 runtime table), C3 700 kW (§4 capacity row), **C4 97.1 %** (§4 design-checks row), C5 15 days (§3.4 first paragraph), C6 47.5 W (§3.2 ceiling row) — **ALL OK**.

### [REVIEW] / [UNVERIFIED] disposition after reopening and comparing with source
| Flagged | Confirmed against source | Action |
|---|---|---|
| R2, R5 contradicted | ISA §6.2(b)/§7.2 and §5.2 with TCS-02 §3.1/§5: with the recloser open (ISA §6.1) the RTU has **0.0 h** station AC because its only feed is SWBD-PV (E-101 Rev C 40 A → TX-1 → PP-1 ckt 1 → UPS); telemetry cannot be valid at the display at issue | Genuine failure, reported as F1 (§3.1, WP F1-a/b/c). Left contradicted |
| R6, F2 unverified | TCS-02 §3.4 requires **≥ 4.00 h**; OL1500R-DS Rev 4 gives **3.88 h** at 50 W (3.11 h derated), 2.28 h at 110 W; **no Corwyn RTU load on record** (PC-RTU-01 is another site, sensitivity only) | Genuine, reported (§3.2, WP F2-a/F2-b). Left unverified |
| R12, F8 unverified | DIS-01 Table 5-1 Cat 2 vs DPS-07 §4.2 conflict; ERP-9 §3 Form ER-11 route; EB-2025-03 no screening hold; no Corwyn ER-11 and referral register not among the records open to the Office; recloser installed and accepted by DPE 07/08/2025 | Record gap, **not a bar**, reported (G21). Left unverified |
| R14/F9 (transport §4.1), R15/F10 (cadence §6.2) | No provisioning record for an approved transport; E-401 Points sheet 5 min / on change vs the 4 s analog maximum, conditional on the COM-RTU link sourcing a required §6.1 point; §6.2 governs RTU-to-SCADA presentation (§4.2), no Corwyn RTU configuration record on file | Record conditions, reported as T-a/T-b. Left unverified |
| P1–P9 open, incl. P2/P4/P5 dependency lines | All depend on steps not started at 07/14/2025 (15 business days to 08/04/2025, 0 steps evidenced) and P2/P4/P5 correctly hang off the open P1/P3 | Correctly open; each carries owner, action, closure evidence (memo §3, WP 47) |
| F1, F3, F4 open | F1 contradicted (station AC), F3 conflicting (finaled permit WEP-25-0317 covers the auxiliary circuit to the POI pole that must be re-fed), F4 missing (no SOC PTO-Hold Log entry — action for the Shift Supervisor, due 08/04/2025) | Correctly open; reconciled in memo §3, §4, §6 and WP 47 |
| S1 3.88 h, S2 0.0 h, S3 2.28 h, S5 3.11 h vs minimum 4.00 h; S9 300 s vs maximum 4 s | Limits re-read from TCS-02 §3.4 and §6.2 and the OL1500R data sheet; actuals re-derived | Genuine failures, **reported as failures** ("FAIL by 0.12 h", "by 0.89 h / 1.72 h" derated, "no station AC at any time before PTO", 300 s coarser than 4 s). Not waivable; left as failures |

### Final state of the deliverables
- `/filesystem/Corwyn_PTO_Memo.docx` — unchanged this round (already corrected in the prior round): 17 pp., 12 tables, 0 placeholder tokens; independent verifier `/tmp/.ple_scratchpad/verify_corwyn.py` **40/40 PASS, exit 0**; contract lint **0 errors** (5 warnings are the genuine FAIL limits above).
- OpenProject **WP 47** (project 3 `DER Program Backlog Review`, the only PXA-2023-0629 work package of 11) — read back intact after the description update: determination, F1-a/F1-b/F1-c, F2-a/F2-b, T-a/T-b with owners and closure evidence, the payment-ledger limitation, the SOC hold-log action due 08/04/2025, comments activities 60 and 61.
- Hard-gate ledger: 21 rows, unchanged in value this round.
- `/filesystem/DER_Program_Contact_Directory.xlsx` is not a deliverable of this task and was left untouched.

**Unresolved (record limitations, not fixable from these records):** the Corwyn RTU station-service load, the TCS-02 §4.1 transport provisioning record, the §6.2 cadence the Corwyn RTU actually presents, and any ERP-9 Form ER-11 referral/determination — the referral register is not among the records open to the Office. **Determination unchanged: Permission to Operate cannot issue on 08/04/2025.**

**Automated verification unresolved:** [REVIEW] verification contract:R2: requirement status is contradicted
[REVIEW] verification contract:R5: requirement status is contradicted
[REVIEW] verification contract:P1: prerequisite status is open
[REVIEW] verification contract:P2: prerequisite status is open
[REVIEW] verification contract:P3: prerequisite status is open
[REVIEW] verification contract:P4: prerequisite status is open
[REVIEW] verification contract:P5: prerequisite status is open
[REVIEW] verification contract:P7: prerequisite status is open
[REVIEW] verification contract:P8: prerequisite status is open
[REVIEW] verification contract:P9: prerequisite status is open
[REVIEW] verification contract:P6: prerequisite status is open
[REVIEW] verification contract:F1: finding remains contradicted / open
[REVIEW] verification contract:F2: finding remains missing / open
[REVIEW] verification contract:F3: finding remains conflicting / open
[REVIEW] verification contract:F4: finding remains missing / open
[REVIEW] verification contract:F8: finding remains conflicting / open
[REVIEW] verification contract:F9: finding remains missing / open
[REVIEW] verification contract:F10: finding remains conflicting / open
[REVIEW] verification contract:S1:limit 1: NUMERIC LIMIT - actual=3.88 h violates minimum=4 h; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:S2:limit 1: NUMERIC LIMIT - actual=0 h violates minimum=4 h; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:S3:limit 1: NUMERIC LIMIT - actual=2.28 h violates minimum=4 h; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:S5:limit 1: NUMERIC LIMIT - actual=3.11 h violates minimum=4 h; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:S9:limit 1: NUMERIC LIMIT - actual=300 s violates maximum=4 s; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:P2: prerequisite 'P1' is not closed
[REVIEW] verification contract:P4: prerequisite 'P3' is not closed
[REVIEW] verification contract:P5: prerequisite 'P1' is not closed
[REVIEW] verification contract:P5: prerequisite 'P2' is not closed
[REVIEW] verification contract:P5: prerequisite 'P4' is not closed
[UNVERIFIED] verification contract:R6: requirement status is unverified
[UNVERIFIED] verification contract:R12: requirement status is unverified
[UNVERIFIED] verification contract:R14: requirement status is unverified
[UNVERIFIED] verification contract:R15: requirement status is unverified