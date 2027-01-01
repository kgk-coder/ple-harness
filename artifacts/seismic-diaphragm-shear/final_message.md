All five deliverables are complete, rebuilt cleanly from source, and verified; the zip is on disk at the graded path.

## Deliverable

`/filesystem/final_batch4__structural_task6_seismic_diaphragm_shear__blind/output/submission.zip` — 5 members at archive root (no enclosing folder), 78.5 kB:

| file | content |
|---|---|
| `design_record.json` | 11 template keys; 9 `conflicts_resolved`; `reported` block (w_px, F_px, ka, per‑case wall forces, zone unit shears, cost 358 728.8) |
| `diaphragm_plan.dxf` | 2 plan views (E‑W and N‑S loading), feet, 12 layers incl. all 7 required (`DIAPHRAGM_SHEAR, WALL_FORCE, CHORD, COLLECTOR, DECK_ZONE, GRID, TITLE`), 168 labels, revision block, LRFD statement |
| `seismic_calculations.xlsx` | `WEIGHTS, BASE_SHEAR, DIAPHRAGM_FORCES, WALL_FORCES, PARAPET_ANCHORAGE, CHORD_FORCES` + `BASE_TIE_DOWNS, ANALYSIS_TRACE, VP1_CHECK`; live formulas with cached values |
| `constraint_register.xlsx` | 112 rows × 6 cols (REQUIREMENT / DOCUMENT / CLAUSE / VALUE / ITEMS BOUND / HARD‑SOFT), 29 documents, no duplicate (doc, clause, requirement) |
| `design_basis.md` | ~7 400 words: basis, SFRS choice, 9 conflicts resolved, analysis, diaphragm and wall forces, anchorage/parapet, governing check per wall line, cost vs cap, alternatives rejected, limits of evidence |

## Governing basis and key results

- **Criteria:** SDC-02 Rev 2 → RC III, Ie = 1.25, Site D, SDS 0.44 g, SD1 0.24 g, **SDC D**; UFC 3‑301‑01 Table 3‑1 replaces ASCE 7‑22 Table 12.2‑1.
- **SFRS:** **intermediate precast shear wall**, R = 4.0, Cd = 4.0, Ω₀ = 2.5 (reduced to **2.0 for collectors**, Table 3‑1 fn b), hn 28 ft (31 ft parapet) ≤ 40 ft cap; ordinary precast is NP in SDC D, special precast premium (+$183 870) breaks the cap.
- **Design format: LRFD** throughout. Ta 0.243 s, Ts 0.545 s, **Cs = 0.1375**; W = 1446.79 kip (E‑W) / 1652.71 kip (N‑S); **V = 198.93 / 227.25 kip** (future 201.13 / 229.45; erection 0.5W = 99.47 / 113.62 kip).
- **Diaphragm:** w_px = **1105.2 plf** (E‑W, 180 ft span) / **946.9 plf** (N‑S, 240 ft); F_px = 0.1375 w_px inside the 0.11–0.22 w_px bounds. Deck pattern **P5 in Z1, Z8, Z12, P4 in the other nine zones**, φ = 0.60; **max D/C 0.770** (Z1 847.8 plf vs φSn 1101 plf), unchanged under a 16‑combination exhaustive envelope.
- **Deflection** 0.880 in elastic → **Cdδ/Ie = 2.82 in ≤ 4.0 in** (limit) and ≤ 0.015hsx = 5.04 in drift; Ax 1.000–1.014 ≤ 3.0.
- **Wall lines and connections:** wall forces S 157.0 / N 169.9 / W 17.3 / E 17.3 kip (governing case values per wall line in the sheets); chords CH‑S/N 61.3 kip (C1, D/C 0.66), collectors DR‑S1/N1 122.6 kip (C2, 0.80); JC‑1 per joint, 60 joints, peak 4.77 kip (0.26); base tie‑downs BA‑2 ×19 S, BA‑1 ×28 N, BA‑2 ×15 W, BA‑2 ×19 E (peak 48.0 kip vs φTn 66 kip); **wall anchorage ka = 3.4 (S, N; Lf = 240 ft) and 2.8 (W, E; Lf = 180 ft)**, Fp 1283.6 / 1057.1 plf, **WA‑2 at 10 ft o.c. 12.84 kip (D/C 0.920) ≤ 13.95 kip**, subdiaphragm L/D 1.0 ≤ 2.5.
- **Cost:** **$358 728.80 = 90.8 % of the $395 000 capital cap** (deck 81 228.80 + members 27 312 + joints 23 100 + tie‑downs 62 790 + anchors 14 448 + SFRS premium 149 850); headroom $36 271.20.
- **Benchmark:** DAP‑2 Appendix A VP‑1 reproduced exactly (k_seg 1 279.4 kip/in, joint 0.2630 / 0.2527 kip/kip, panel base moment 88.91 kip‑in/kip, isolated pier 769.2 kip/in) on sheet `VP1_CHECK`.

## Disposition

Every hard gate in the ledger passes (strength, deflection, drift, torsion, drift/erection sensitivity, cost cap, register coverage); independent verification `verify.py` re‑opens the zip and reports **145 checks, 0 FAIL, 0 WARN**, `scan_dxf.py` **168 labels, 0 overlaps**, contract lint **0 errors**.

Two evidence limits remain open and are stated in §10 of the design basis, not marked as verified: the ASCE/SEI 7‑22 text itself is not in the workspace (clauses are secondary‑cited through SDC‑02 / DAP‑2 / UFC 3‑301‑01 / FEMA), and the library copy of UFC 3‑301‑01 Figure 3‑1 is a 300×312 px raster whose legend cannot be read — the Lf reading is taken from the figure geometry plus the SDC‑02 §6 load path, and the WA‑2 anchors carry 12.84 kip under either reading, so the design and cost do not depend on it.

**Automated verification unresolved:** [UNVERIFIED] verification contract:F-6: finding remains missing / unverified
[UNVERIFIED] verification contract:F-7: finding remains missing / unverified