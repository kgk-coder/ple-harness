Submission is final and verified on disk.

## Deliverable
`/filesystem/final_batch4__electrical_task17_ec_0205_d100__blind/output/submission.zip` (md5 `e7b0bf5a5593738db989312b82c19b7f`, identical copy at `/filesystem/output/submission.zip`) containing at archive root: `takeoff.csv` (17 rows), `locations.csv` (142 rows), `bom.csv` (60 rows), `register.csv` (23 rows), `basis.md` (123 lines).

## Governing basis
Drawings/specifications dated 2026-07-24 as revised; **Addendum No. 02 (2026-08-07)** governs for what it describes (criteria E-07): item 02-1 on E-201 deletes the four R1 duplex receptacles inside the revision-2 cloud (scalloped boundary, triangle "2" tag, south-west corner) and adds two R2 quadraplex receptacles at the two southernmost deleted positions → net **−4 R1, +2 R2**. Takeoff criteria manual (E-01…E-22, C1–C9, §2 conditions, §3 schemas, §4 pricing) is the contract; its four unstated conventions were applied as given (E-002 precedence, DAMP hatch, nearest-wall-centreline, keyed-note wall/DRY-STUD default).

## Takeoff (17 type marks, 218 devices)
R1 51 · R2 8 · R3 8 · R4 6 · R5 20 · R6 4 · R7 8 · R8 0 · J1 38 · P1 7 · F1 12 · F2 4 · F3 3 · F4 6 · F5 30 · F6 0 · D1 27. R8 and F6 are legend marks with no instance (quantity 0). Counted from E-201–E-204, E-211, E-231–E-233; keyed notes supplied R5 16 (16 CRAH units, A-601), R7 6 (PDU 01–06), F1 8 (keynote 1<1>: 3 vertical grid lines → 4 bay columns × 2 N/S walls) + 4 (keynote 4<4>: 4 EGRESS doors, A-102) = 12. Three F5 symbols missed by the first component pass were recovered by a high-threshold template re-scan (E-211, E-232, E-233) → F5 30. **Unresolved symbols: none** — every plan symbol resolves to an E-001 legend mark.

## Conditions (per-type totals reconcile exactly with takeoff)
DRY-STUD 133 · DRY-MASONRY 13 · DAMP 4 · IG 6 · EMERGENCY 4 · CEILING 33 · ACCESS-FLOOR 35. No device lands in a 2-hour-rated wall, so no RATED-2HR attribution and no firestop pad quantity arises.

## Priced bill
44 attribution rows (one per type-mark/condition pair, quantity = pair count × multiplicity, priced at the band rate earned by the item's own required quantity: 1–24 / 25–99 / 100+) and 16 `(PURCHASE)`/`(STOCK)` rows (required × 1.05 rounded up to whole cartons) — all 16 pass whole-carton and ≥1.05× checks; every extended price = qty × unit.
- **Basket total (work required): $14,762.80**
- **Purchase value (with 5 % owner's spare, whole cartons): $16,473.67**

## Stated catalogue gaps (in basis.md, no line carried)
No extra-duty while-in-use hood and no gasketed weather-resistant plate (required by UFGS 26 20 00 2.12.2 for DAMP); no quadraplex catalogue item (R2 carried at DEV-DUP-20); no 50 A receptacle (R8 = 0); no projected-beam detector (F6 = 0); duct detectors furnished under Div 23 (INS-DUCT-DET install-only).

No MCP applications exist in this workspace, so no app actions were required.