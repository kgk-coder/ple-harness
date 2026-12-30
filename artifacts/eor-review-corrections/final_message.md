The submission is complete and verified on disk.

## Deliverable
`/filesystem/dc_structural__eor_revision__blind/output/submission.zip` — 7 members at archive root, 30,903 bytes (69,826 uncompressed), mirrored identically at `/filesystem/output/submission.zip`:

| member | extent |
|---|---|
| `disposition_register.csv` | 34 EOR comments (BP-2 + BP-3), full evaluation/response/closure |
| `sheet_index.csv` | 56 rows (31 BP-2 + 25 BP-3) in A/E/C CAD Standard r6.2 Table 2-3 discipline order |
| `revision_log.csv` | 31 rows (15 BP-2 + 16 BP-3) in Revision (Issue) block position order |
| `issue_plan.csv` | 31 rows — delivered bundles, sheets, plot sizes, sequence |
| `continuation_sheet.md` | Amendment 0003 continuation sheet + DOCUMENT 00 01 15 LIST OF DRAWINGS + BP-3 short statement |
| `constraint_register.xlsx` | 63 requirement rows (RQ-001…RQ-063), template columns, no blanks |
| `design_basis.md` | exactly one fenced ```json block + narrative resolving the three judged items |

## Governing basis (live authority)
FC 1-300-09N (17 May 2024, Ch.1 17 Apr 2025) — 12-3.3.4 precedence, 12-3.5.1/12-3.5.2/12-3.5.2.1 PDF cap and unbroken discipline sets, 12-3.5.5–12-3.5.7 file naming, 12-4.1 title-block signing/sealing, 18-3/18-5.1 change numbering and continuation sheet; A/E/C CAD Standard **Release 6.2** (SR-24-3) Table 2-3/2-4, 2.4.4.1–2.4.4.2, Appendix A; A/E/C Graphics Standard **Release 2.2** (SR-23-1) 2.1.9, 7.1, 7.2, 7.3; ER 415-1-11 para 6.b/6.e(4)/6.g; ER 1165-2-217 5.8.x/5.9.1.2; FAR 52.236-25; CO memorandum 26 Aug 2026; production rate schedule eff. 2026-08-26. Rejected and recorded: UFC 1-300-09N 2005 Ch.7 (cancelled), CAD Std r6.0 TR-12-6 (superseded), GSA PBS 2021 (other agency), SR-21-6 (record-only; colour convention only), other-discipline fire log, FY23 record prints and superseded 90 %/60 % prints.

## Results
- **BP-2 — AMENDMENT 0003** (already advertised 2026-07-06; 15-day backcheck window per ER 415-1-11 para 6.e(4)), 15-sheet issue (13 re-issued incl. sweep-only E-501, M-501, M-502, S-102, S-301 + 2 added M-503, S-202), 3 bundles (32.6/38.3/46.0 MB), 14 production days → finish 2026-09-14, **D = 1** (delay $2,740). Ledger: bundles 14,400 + sheets 19,071.23 + added 12,800 + revision marks 3,600 + overflow 1,760 + non-concurrence 2,400 + delay 2,740 = **$56,771.23**. Overflow **option 2, applied set-wide** ($1,760 vs option 1 $3,120 on 6 full blocks). Title-block defects: **S-301** (CHK equals DRW), **E-501** (seal discipline mismatch).
- **BP-3 — PRE_ADVERTISEMENT_REISSUE** (advertises 2026-11-09 per CO memo, bid opening 2026-11-12; 30-day window per ER 415-1-11 para 6.g), 16-sheet issue (14 re-issued + 2 added A-402, M-502), 2 bundles (42.5/47.0 MB), 11 production days → finish 2026-09-11, **D = 0**. Ledger: 9,600 + 20,608.24 + 12,800 + 0 + 0 + 2,400 + 0 = **$45,408.24**. No revision entries (row states N/A). Title-block defects: **A-501** (CHK equals DES), **M-101** (seal discipline mismatch).
- **9 void markups** (off-roster authors EOR-2-017/3-022, no PE registration EOR-2-027, untimestamped annotations EOR-2-019/3-020, superseded-print markups EOR-2-021/3-012, 60 % closures elevated for resolution EOR-2-033/3-036), each with its ground; **2 documented non-concurrences** (EOR-2-011, EOR-3-030) each with a ≥6-word resolution.
- **Revision graphics** resolved by FC 1-300-09N 12-3.3.4 precedence: `G-ANNO-REVC` + `G-ANNO-REVS` (CAD Std r6.2 App A), record-only `Z-ANNO-REVC/REVS` not used.
- Checks: internal verifier 0 errors / 0 warnings, verbatim-run licence check 0 hits at a stricter 10-word window, every cited clause traced to shipped text, callout sweep independently re-derived by BFS with 0 mismatches, bundle/sheet sets reconciled, and an exhaustive enumeration confirming the adopted preferential-comment set is the global cost minimum for both packages.