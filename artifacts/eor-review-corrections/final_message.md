## Disposition of the two remaining [REVIEW] items — both confirmed open, not cured

There were **no [FAIL] items**. I reopened the current-issue PDFs with a standard reader and compared the title blocks against the source before touching anything:

| sheet | read from source title block | defect | confirms |
|---|---|---|---|
| BP-2 E-501 | `REGISTERED PROFESSIONAL - MECHANICAL` on an electrical sheet | SEAL_DISCIPLINE_MISMATCH | P03 / F05 |
| BP-2 S-301 | `DRAWN BY: RCM`, `CHECKED BY: RCM` | CHK_EQUALS_DRW | P03 / F05 |
| BP-3 A-501 | `DESIGNED BY: HGB`, `CHECKED BY: HGB` | CHK_EQUALS_DES | P03 / F05 |
| BP-3 M-101 | `REGISTERED PROFESSIONAL - ELECTRICAL` on a mechanical sheet | SEAL_DISCIPLINE_MISMATCH | P03 / F05 |
| BP-3 T-101 | `DRAWN BY: TDM`, `CHECKED BY: TDM` | CHK_EQUALS_DRW | P03 / F05 |

A full-set sweep of all 52 current-issue sheets also confirms the single non-reissued remark sheet (BP-2 C-102, `DESIGNED BY: PDN` / `CHECKED BY: PDN`) — carried as a remark only, because C-102 is not reissued in this amendment.

Because the record shows the defect **uncorrected**, closing P03/F05 would be a false claim of compliance. They stay **open**, now with a due date and re-verification note attached in the contract, and the condition is carried in every applicable output (`design_basis.md` §9 and the ledger): owner = Designer of Record sealing in the discipline of each sheet; action = replace the duplicate preparer in the three title blocks and reseal E-501 and M-101 with the seal of the sheet discipline; due = before the corrected package is issued (BP-2 production ends 13 Sep 2026, BP-3 ends 14 Sep 2026); closure evidence = the corrected and sealed title block on the issued sheet. No pass is claimed for title-block compliance on those five sheets.

## Final state
- `/filesystem/dc_structural__eor_revision__blind/output/submission.zip` — 28,867 B, 7 files at archive root; independent verifier `/tmp/work/verify.py` on the reopened export: **64 checks, 0 failures**.
- Ledger `/tmp/.ple_scratchpad/gates.md` updated with the open title-block condition; verification contract v2 holds 16 sources, 4 checks, 12 requirements, 4 prerequisites (P03 open, others closed with evidence), 8 findings (F05 open/contradicted, rest closed with closure evidence), 4 scenarios.
- Key results unchanged: **BP-2 AMENDMENT 0003, $57,093.95** (3 bundles, 14 production days, D = 0, overflow Option 2 set-wide, layers Z-ANNO-REVC/Z-ANNO-REVS); **BP-3 PRE_ADVERTISEMENT_REISSUE, $53,658.24** (3 bundles, 15 production days, 30-calendar-day window per ER 415-1-11 ¶g with the advance of ER 1165-2-217 §5.8.1 that it sets no numeric window, finish 14 Sep 2026, D = 0, one non-concurrence EOR-3-030); 8 void markups; 5 title-block defects outstanding for DOR correction.

**Automated verification unresolved:** [REVIEW] verification contract:P03: prerequisite status is open
[REVIEW] verification contract:F05: finding remains contradicted / open