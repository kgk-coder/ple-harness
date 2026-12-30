Final deliverable is written and verified on disk.

## Deliverable

`/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/submission.zip` — 8 members at archive root:

| Member | Content |
|---|---|
| `CT_SCHEDULE_{CUP,ANNEX,LAB}.dxf` | Layers `M-CTWR-SCHD` (one `<TAG> <KEY> <VALUE>` TEXT per cell and plant key), `M-CTWR-PLAN` (one closed LWPOLYLINE per cell, M-401 Rev C coordinates, feet), `G-TBLK` (revision "REV C – 95 % CDs") |
| `CT_CALC_{CUP,ANNEX,LAB}.xlsx` | `DesignPoint`, `OffDesign` (180 bins, hours sum 8760.0), `WaterBalance`, `Energy`, `LifeCycleCost` |
| `constraint_register.csv` | 114 rows, columns `id,document,clause,requirement,value,items_bound`; no superseded/cancelled document cited as authority |
| `design_basis.md` | governing documents, conflicts, method, margins, judgement calls, redundancy table, MCC-R3 derivation |

## Governing basis (DC-02 Rev 3 allocation)

- **UFC 3-410-01 ¶2-4.2.4** — design WB = 1.0 % annual WB (75.0 °F) + 5 °F = **80.0 °F**; **PBS-P100 5.1.3** — failure/redundancy WB = 0.4 % annual WB (76.0 °F) + 5 °F = **81.0 °F** (DC-02 ¶5.2, RFI-031 R1). 99.6 % DB = 114 °F → BASINHEATER = NO.
- **UFM 3-230-13 (2026)** water treatment; **EC-01 Rev 0 + 10 CFR 436 + 2025 NIST 135 supplement** (r = 0.0300, 26-yr study, UPV* 15.335 / 21.783 / 16.906); **EnergyPlus** variable-speed tower + ElectricEIR chiller + psychrometrics; **10 CFR 431** motors.
- Evaporation formulation **SATURATED-EXIT** declared, used and priced (EC-01 ¶6 prices saturated-exit water quantities regardless of declaration).
- Conflicts recorded: 1 — adopted UFC 3-410-01 2-4.2.4, set aside GSA PBS-P100 5.3.1; 2 — adopted UFM 3-230-13 (2026), set aside UFC 3-230-13 (2023); 3 — adopted M-401 Rev C, set aside M-401 Rev B.
- MCC-R3 spare corrected by the later record RFI-034 R1: 660 − 3 × 7.5 hp/(0.917 × 0.97) = **641.14 kW** (E-601 Rev C row is a survey claim superseded for MCC-R3 only).

## Final designs and computed results

| Plant | Cells | gpm tot (per cell) | CWSMIN / offset | COC (max) | Plant kWh/yr | Peak kW vs spare | Makeup kgal vs alloc | LCC $ | NS $ | Governing |
|---|---|---|---|---|---|---|---|---|---|---|
| CUP | 4 × CTX-0600-S | 1800 (450) | 65.5 / 11.5 °F | 4.14 (4.142) | 2,633,594 | 515.07 vs 528 | 9,588 vs 10,300 | 5,647,243 | 247,355 | **electrical capacity 0.0245** |
| ANNEX | 4 × CTX-0600-S | 1800 (450) | 79.5 / 11.75 °F | 4.00 (4.001) | 3,003,571 | 571.68 vs 590 | 12,579 vs 12,600 | 7,644,066 | 265,835 | **water allocation 0.0016** |
| LAB | 3 × CTX-0900-H | 2025 (675) | 57.5 / 8.75 °F | 3.87 (3.879) | 3,177,321 | 634.06 vs 641.14 | 16,979 vs 17,400 | 7,777,561 | 288,523 | **electrical capacity 0.0110** |

Design point (achieved): CWS 85.36 / 85.70 / 85.99 °F; approach 5.36 / 5.70 / 5.99 °F; range 12.66 / 13.68 / 14.60 °F. Redundancy (81.0 °F WB, one cell out): 917.8 / 945.9 / 1233.8 tons available vs 820 / 880 / 1070 block, WFRR 1.000 / 1.000 / 1.125, ECWT 87.86 / 88.34 / 90.18 °F < 95 °F machine limit.

## Verification performed

Self-built verifier rebuilt each plant from the delivered DXF schedule and workbook: **ALL CHECKS PASS**; hard-gate ledger **132 gates, 0 FAIL** (flow, envelope, redundancy, COC/PSI, allocation, peak-day, blowdown, MCC spare, roof area, structural, sound, drift, motor efficiency, cell multiple, workbook-vs-recomputation agreement within every stated tolerance), and the three stated governing margins reproduce exactly from the workbook-reported quantities (WORST margins: CUP 0.0245 electrical, ANNEX 0.0016 water, LAB 0.0110 electrical). Judgement calls held on the record: ANNEX offset set at 11.75 °F rather than the 11.5 °F life-cycle optimum so annual makeup keeps a 0.16 % margin under the firm allocation; no basin heater (99.6 % DB 114 °F); DE-2 eliminators at the 0.002 % drift limit; premium-efficiency 6-pole TEFC motors only.