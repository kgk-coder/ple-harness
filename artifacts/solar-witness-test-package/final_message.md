## No [FAIL] items were raised — the flagged lines are the genuine open items; I re-verified each against the record, corrected two contract errors, and extended the package with the RTU supply position

**Deliverable (rebuilt and re-filed):** `/filesystem/Commissioning/Municipal/Municipal_Witness_Test_Package.docx` — **67,499 bytes, md5 `76ad52cf7027752eda572a38a0834d61`**, 15 tables, 23 pages; identical copy at `/DER_Program/Commissioning/Municipal/Municipal_Witness_Test_Package.docx` (WebDAV PUT HTTP 204, `get_file_info` 67,499 B, downloaded md5 identical). `verify_package.py`: **59 PASS / 0 FAIL**; contract lint **OK** (24 sources, 10 requirements, 14 findings, 10 prerequisites, 10 scenarios, 11 checks); gates ledger G1–G19.

### Disposition of each flagged class (export re-opened, sources re-read)

| Flag | Verification result | Action |
|---|---|---|
| PR1–PR9 "status is open" | Confirmed at source: no witness test performed, no witness-test or waiver disposition signed, no settings sheet / manufacturer evidence / test plan / named witness engineer on file, RTUs absent at three arrays. | **Left open** — closing them would assert facts the record does not contain. Each keeps owner, action, closure evidence (§9, OI-1…OI-10). |
| PR4←PR2, PR6←PR4/PR5, PR7←PR6 | Real chains: the test plan is measured against the settings sheet; the test needs settings, plan and named parties; the disposition needs the filed test record. | Retained. |
| **PR9←PR8** | **Wrongly linked.** The waiver disposition is a carriage decision by Standards Engineering and does not wait on the RTU; PTO separately requires PR8 plus the SOC shift-supervisor confirmation at request time (TCS-02 §5). | **Corrected** — PR9 `depends_on` cleared; decision point and action reworded. |
| F4–F12, F14 open/conflicting/missing | Confirmed genuine: F4 no signed disposition; F5 telemetry 3 of 5 pending; F6 checklist pre-marks not §4.1 determinations; F7 Marden Falls wording; F8 DIS-01 §6 cross-reference defect; F9/F11 test record; F10/F12 record gaps; F14 register-vs-checklist conflict. | **Left open** with owners and actions. **F11 status changed `unverified` → `open`** (the test record does not yet exist; it is not a doubt about a record). |
| SC3/SC4 `0 matches < min 1`; SC7 `0 < 5 signed dispositions`; SC8 `2 < 5 telemetry` | Re-checked: CEL-2025-Q2 Inverters (34 rows) + PCS (6 rows) contain no Arvexa PV-750 and no Selvix SV-720 (SV-720 only on superseded Q4 row 29); 0 signed dispositions; checklists show live telemetry at 2 of 5 arrays only. | **Deliberate reported failures** — they are the basis of the witness-test scope (Darnwick, Holcott) and of the empty SOC release list (§5, §7). Not "corrected". |

### New evidence pulled in this round (previously uncited, directly relevant to the open telemetry items)
- **SCADA-EQP-2025-06 Rev 1** (Supplier Lead-Time Report, 06/30/2025): ~8-month RTU lead time (reconfirmed 06/12/2025); **two complete RTU + POI recloser sets land 08/2025** (PO-ALN-2024-1187, PO-ALN-2024-1194); **next confirmed delivery 03/2026** (PO-ALN-2025-0403 / -0417: 5 RTUs, 3 POI reclosers); no site allocation stated.
- **OG-17 Rev 1** (04/07/2025): sequencing of constrained utility equipment runs off the completed-sites roster (essential-service function → committed in-service/grant deadline → construction-complete date → queue date; advocacy and school-year preference excluded).
- **Consequence now stated in §7 and OI-2:** DER-EQP-COMPL Rev 3 lists 7 sites and **none of the 5 in-scope arrays**; no RTU allocation exists for Cravenwood, Darnwick or Holcott, so live telemetry cannot be confirmed for them ahead of 08/15/2025 unless an allocation is made out of the 08/2025 sets — pressing for Cravenwood, whose waiver carriage is otherwise clear. OI-2 deadline 07/25/2025; Appendix A row **A17** added.

### Contract / ledger / app state
- Sources 22 → **24** (S23 lead-time report, S24 OG-17); new **CHK10** (batch arrays on roster: 0 = 0) and **CHK11** (08/2025 RTU sets: 2 = 2), both recounting the workbooks independently of the builder; evidence refs added to F5, F14, PR8.
- Gates: G14 updated to 67,499 B / new md5 / 23 pp; new **G19** RTU supply and allocation (reported FAIL of telemetry availability for the three arrays; arithmetic and roster recount PASS).
- OpenProject **WP 45** remains Closed at done_ratio 100 with the batch determination intact; **comment 64** records the supplementary supply basis; WP 47 and WP 48 still open — agreement 2 arrays named not carried = 2 scheduling items standing.

### Unresolved issues (by design, not failures)
- PR1–PR9 and F4–F12, F14 stay open/unverified: they are future work at the 07/14/2025 cut-off (tests not performed, dispositions not signed, RTUs not installed, witness engineer not named).
- SC3/SC4/SC7/SC8 remain in violation because the design as found fails those gates; the package reports each with its demand/shortfall.
- The waiver disposition remains with Standards Engineering (Evan Solberg) and is not made or pre-judged. Final answers unchanged: **5 arrays in scope, Tresbay out; CARRIED Cravenwood / Lockmere / Marden Falls; NOT CARRIED → witness test Darnwick (WP 47) and Holcott (WP 48); SOC release list at 07/14/2025 EMPTY** (0 signed dispositions, telemetry 2 of 5).

**Automated verification unresolved:** [REVIEW] verification contract:PR1: prerequisite status is open
[REVIEW] verification contract:PR2: prerequisite status is open
[REVIEW] verification contract:PR3: prerequisite status is open
[REVIEW] verification contract:PR4: prerequisite status is open
[REVIEW] verification contract:PR5: prerequisite status is open
[REVIEW] verification contract:PR6: prerequisite status is open
[REVIEW] verification contract:PR7: prerequisite status is open
[REVIEW] verification contract:PR8: prerequisite status is open
[REVIEW] verification contract:PR9: prerequisite status is open
[REVIEW] verification contract:F4: finding remains missing / open
[REVIEW] verification contract:F5: finding remains missing / open
[REVIEW] verification contract:F6: finding remains conflicting / open
[REVIEW] verification contract:F7: finding remains conflicting / open
[REVIEW] verification contract:F8: finding remains conflicting / open
[REVIEW] verification contract:F9: finding remains missing / open
[REVIEW] verification contract:F10: finding remains missing / open
[REVIEW] verification contract:F11: finding remains missing / open
[REVIEW] verification contract:F12: finding remains missing / open
[REVIEW] verification contract:F14: finding remains conflicting / open
[REVIEW] verification contract:SC3:limit 1: NUMERIC LIMIT - actual=0 matches violates minimum=1 matches; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:SC4:limit 1: NUMERIC LIMIT - actual=0 matches violates minimum=1 matches; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:SC7:limit 1: NUMERIC LIMIT - actual=0 signed dispositions violates minimum=5 signed dispositions; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:SC8:limit 1: NUMERIC LIMIT - actual=2 arrays violates minimum=5 arrays; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:PR4: prerequisite 'PR2' is not closed
[REVIEW] verification contract:PR6: prerequisite 'PR2' is not closed
[REVIEW] verification contract:PR6: prerequisite 'PR4' is not closed
[REVIEW] verification contract:PR6: prerequisite 'PR5' is not closed
[REVIEW] verification contract:PR7: prerequisite 'PR6' is not closed