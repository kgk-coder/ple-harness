The submission is complete and verified on disk.

## Deliverable
`/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/submission.zip` — 104 817 B, 8 flat members (md5 `6c896cb0f686b5a9d444bc51e0e9d8cf`): `CT_SCHEDULE_{CUP,ANNEX,LAB}.dxf`, `CT_CALC_{CUP,ANNEX,LAB}.xlsx`, `constraint_register.csv` (123 rows), `design_basis.md`.

## Governing basis
- **DC-02 Rev 3** (authority routing) + **EC-01 Rev 0** (LCC: 10 CFR 436.18(e)/436.20, base date 1 Oct 2025, 1 yr construction + 25 yr service = 26 yr, 3 % real, NISTIR 85-3273-40 V2 2025 factors, 1.5 % implied inflation, SATURATED-EXIT water quantities priced per EC-01 ¶6).
- Outdoor basis: **UFC 3-410-01 ¶2-4.2.4** — 1.0 % annual WB 75.0 °F + 5 °F = **80.0 °F** sizing; robustness per **PBS-P100 ¶5.1.3** 0.4 % WB 76.0 + 5 = **81.0 °F**; 99.6 % DB **114 °F**; min DB 36 °F → no basin heater, no freeze protection.
- Water: **UFM 3-230-13 (2026) ¶5-2.1.3 LOSS-FACTOR** declared in the workbook and on the schedule; PSI ≥ 5.60 at the achieved design CWR (WT-01 ¶4) caps COC; PW-LTR-014 limits as amended by PW-LTR-019 (ANNEX 12 600 kgal/yr).
- Economics: UT-01 $0.0712/kWh + 12 × $17.80/kW-mo on peak coincident demand; water $1.94/kgal makeup + $3.20/kgal blowdown; treatment $0.42/kgal; $3 200/cell-yr O&M; VD-05 pricing.
- Conflicts recorded: 1 – UFC 3-410-01 ¶2-4.2.4 adopted / PBS-P100 ¶5.3.1 set aside; 2 – UFM 3-230-13 ¶5-2.1.1 adopted / UFC 3-230-13 (2023) ¶5-2.1.1 set aside; 3 – M-401 Rev C adopted / M-401 Rev B set aside. No register row cites a superseded, cancelled or non-adopted document.

## Designs (scheduled, all 180-bin / 8 760 h off-design tables, LOSS-FACTOR water balance)

| plant | model × cells | gpm (per cell) | CWSMIN / offset | COC (max) | E kWh | peak kW / spare | makeup kgal / alloc | LCC | basic LCC | **NS** | governing constraint |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CUP | CTX-0600-S × 4 | 1800 (450) | 65.5 / 11.5 | 4.14 (4.142) | 2 127 857 | 515.07 / 528.0 | 8 405.8 / 10 300 | 5 635 957 | 5 880 530 | **+244 572** | electrical capacity, margin 0.0245 |
| ANNEX | CTX-0900-S × 4 | 2847.5 (711.9) | 75.0 / 9.10 | 4.72 (4.721) | 3 757 286 | 586.56 / 590.0 | 12 599.6 / 12 600 | 8 080 287 | 7 884 847 | **−195 440** | water allocation, margin 0.0000 |
| LAB | CTX-0900-H × 3 | 2027.5 (675.8) | 57.5 / 8.75 | 3.88 (3.881) | 3 171 279 | 634.15 / 641.137 | 14 489.7 / 17 400 | 7 750 712 | 8 046 426 | **+295 714** | electrical capacity, margin 0.0109 |

All plants: SS-304, DE-2 (0.002 % drift), premium 6-pole TEFC motors, VFD, BASINCLR 4 ft, EVAPMETHOD LOSS-FACTOR, BLOWDOWNCTRL YES, EQUALIZING YES, BASINHEATER NO. Design point achieved at 80 °F WB: range/approach 12.66/5.36 (CUP), 8.63/4.28 (ANNEX), 14.58/5.99 (LAB); WFR 0.750 / 0.791 / 0.751; redundancy capacity 897.7 / 953.9 / 1182.0 t vs block 820 / 880 / 1070 t.

## Dispositions
- **CUP, LAB**: every hard gate passes with a positive relative margin; NS maximised (combos.py proved the delivered model/cell-count is the only feasible family — CUP 4×0600, LAB 3×0900-H since 3×0900-S exceeds the 641.137 kW MCC spare at 645.9–655.4 kW), and neighbourhood scans confirm the delivered points are the best evaluated (5 635 957 / 7 750 712).
- **ANNEX**: the best compliant design (4 cells is the minimum multiple of 2 chillers that clears the redundancy per-cell flow limit; 6×0600 does not fit the zone). Its optimum sits exactly on the 12 600 kgal/yr allocation boundary, so NS is negative; the governing constraint is water allocation with zero margin. No hedge is possible — COC is already at the PSI-capped maximum, and lowering it increases makeup.
- **Verification**: `verify.py` green; independent readers on the reopened zip: `/tmp/indep/geom.py` (all cells inside M-401 Rev C zone, 6.0–9.0 ft clearances ≥ 6 ft, cell gaps ≥ 6.5 ft, OAI separation 34.3–81.7 ft ≥ 25 ft, structural margins 0.0250 / 0.0591 / 0.0162), `cmp_od.py` (180 bins, Σhours 8 760.0 exact), `chk_york3.py` (YorkCalc CWS residual ≤ 0.07 °F, ≤ 1.02 °F at the 75 °F setpoint floor, ≤ 0.002 °F), `chk_wb.py` (evap/drift/blowdown/makeup/energy/peak reconcile to < 0.05 %). Two independent-verification fixes were made this round: the chiller-staging fixed-point solver (one LAB bin corrected to 3 chillers, CWS 75.75 °F) and a max-min-fair roof layout with a 1 ft inset at framing-zone boundaries.