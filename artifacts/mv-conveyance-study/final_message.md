All deliverables are complete and verified on disk.

## Deliverable

`/filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip` (also copied to `/filesystem/output/submission.zip`), containing at zip root:

- **`conveyance_study.xlsx`** — 11 sheets, template sheet names and row‑1 headers: Items (7), Segments (33), Structures (24), Pulls (23), Alternatives (34), Takeoff (548), LaborRates (9), EquipmentRates (10), Markups (9), Register (46: R‑01…R‑46), Findings (12: F‑01…F‑12). Live formulas: `Alternatives` F…U (labor MH & $ → direct → JOOH → HOOH → profit → bond → escalation → contract → contingency → SIOH → total → $/lf) reference Takeoff SUMIFS and the Markups cells; `LaborRates.loaded_rate_usd = ROUND(base*(1+burden/100)+fringe,4)`; `Items` total = SUMIFS of the recommended Alternative, $/lf = total/length.
- **`conveyance_study_report.md`** — 678 lines: summary, governing documents and precedence, admissibility per item with deciding clause, roll‑up and rates used, item‑by‑item design (route, segment methods, cover, duct arrangement/spares, reinforcement, protective system/dewatering, structures, bores, ampacity, every pull), findings, requirements register, limitations, and the hard‑gate verification sections (ampacity/SCC, pulling, markup derivations, route length, manhole spacing/terminal distances).

## Governing basis used
RFP 01 11 00 Amd 0002 (2026‑08‑28), PCSFA‑IEDS Rev 3, UFC 3‑550‑01 Chg 3, UFC 3‑740‑05, UFS 3‑701‑01 + 2025 tables, UFGS 33 71 02/26 20 00, EP 1110‑1‑8 (2021) Vol 7 Reg VII, TD‑15AL‑133 Rev 3, approved submittal SUB‑33 71 02‑07 (600 lb/ft), PDSS E‑PDS‑001 Rev D, SUE/GEO/TS‑24‑0117, WD CA20260022 Mod 5, supplier quote Q‑2608‑114, rentals RQ‑26‑0419, subs ADD‑26‑311 / PJB‑8817, surety letter 2026‑08‑25. Amd 0001, IEDS Rev 2, PDSS Rev C, WD Mod 2 and other superseded matter are recorded but not cited as live.

## Recommendations (design current → sets × size, ampacity/set at governing condition, route, total project cost, $/lf)
| Item | Type | Sets × size | I (A) | Amp/set | Route ft | Total $ | $/lf |
|---|---|---|---|---|---|---|---|
| C01 | CEDB | 2 × 500 kcmil | 640 | 331.5 | 840.6 | 345,609 | 411.15 |
| C02 | CEDB | 2 × 500 | 560 | 331.5 | 1160.8 | 462,185 | 398.16 |
| C03 | CEDB | 1 × 350 | 400 | 410.1 | 438.3 | 97,468 | 222.38 |
| C04 | CEDB | 1 × 250 | 60 | 330.5 | 1384.1 | 343,935 | 248.49 |
| C05 | RMC (5 in in‑building) | 1 × 500 | 200 | 245.0 | 430.0 | 125,500 | 291.86 |
| C06 | OH, 250 riser + 1/0 ACSR | 1 | 40 | 196.0 | 1809.7 | 121,290 | 67.02 |
| C07 | CEDB | 1 × 250 | 120 | 321.2 | 755.3 | 189,508 | 250.90 |

Sum of recommended total project cost **$1,685,496**. C06 is the only item where two types are admissible (CEDB $469,041 vs OH $121,290 → OH); all other types are inadmissible with the deciding clause stated (IEDS 4.1 OH inside the industrial area, 4.2 CEDB mandatory, 4.7 bore length limits).

## Markups
JOOH 9.5 %, HOOH 4.5 % of DC+JOOH, profit 7.9494 % (UFC 3‑740‑05 11‑2.1/11‑2.2 weighted guidelines, $4.2 M/15 mo/30 % sub), bond 1.2400 % effective (surety Class B on the seven recommended designs' DC+JOOH+HOOH+profit base $1,471,540.10 → $18,246.86 incl. 3 % 15‑month surcharge), escalation factor 1.0193876 (UFS Table 4‑2 interpolated to the 2027‑08‑18 midpoint / 2026‑09‑15 study date), contingency 5 %, SIOH 5.7 % of contract cost including contingency (UFC 3‑740‑05 13‑3.2), area cost factor 1.00 (template's 1.16 rejected, finding F‑07).

## Hard gates (all recomputed from the submitted geometry by independent code)
- **Ampacity / short‑circuit**: 7/7 PASS (sets × ampacity ≥ phase pickup; SCC capability ≥ source‑bus available fault at 0.5 s clearing, tightest C06 16.6 kA vs 16.5 kA).
- **Pulling**: 23/23 pulls PASS — max tension 1,195.7 lb vs 6,000 lb, max SWBP 252.5 lb/ft vs 600 lb/ft, max fill 31.7 % vs 40 %; jam ratio: 21 pulls above the advisory 2.8–3.2 band, C05 at 3.077 inside the band (forced: 350 kcmil in air is only 195 A < 200 A) recorded as an **open limitation** with owner (contractor electrical EOR), due date (before 60 % design / RMC‑5 PO) and closure options (priced 6 in RMC take‑off or on‑site pull test).
- **Geometry/clearances**: utility crossings ≥ 12 in vertical, bores ≥ 40 ft and ≥ 5 ft beyond pavement, manholes ≥ 50 ft from paving (min 54.8) and ≥ 200 ft from FP‑1 (min 259.6), manhole spacing ≤ 400 ft, pad‑mounted transformer terminal distance 195.3 ft (C07) and 44.1 ft (C04) within the 200 ft cap, routes clear of tree protection zones, rail spur not crossed, OH line outside the industrial area.
- **Estimate arithmetic**: independent re‑take‑off of the recommended designs from the Segments/Structures sheets reproduces every trench, duct, concrete, rebar, sand, backfill, manhole, dewatering and cable quantity to 0.000 %; independent roll‑up from Takeoff sums + Markups reproduces `Alternatives` totals to ≤ $0.04 (cent rounding).

## Findings
12 Government‑furnished document defects reported with conflicting values and the correction used (F‑01 J‑3 cites WD Mod 2 vs Mod 5; F‑02 1000 vs 600 lb/ft SWBP; F‑03 transposed OD/weight columns; F‑04 geotech Table 2 soil types vs boring logs; F‑05 water main 72 vs 56 in; F‑06 PDSS Rev C F1 560 A vs Rev D 640 A; F‑07 template ACF 1.16; F‑08 14 in ceiling vs 18 in required; F‑09 tree T‑201 conflict; F‑10 HDD listed but not admissible; F‑11 rail spur in service; F‑12 C03 route blocked by gas main G‑4, rerouted).