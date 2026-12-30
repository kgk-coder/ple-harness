## Final submission — Cattail Run Data Campus, Phase 1 foundation strategy

**Deliverable (last file on disk):** `/filesystem/dc_structural__foundation_strategy__blind/output/submission.zip` — 45,763 B, 6 files at archive root, CRC clean (identical copy also at `/filesystem/output/submission.zip`).

| Member | Content |
|---|---|
| `foundation_geometry.json` | BIM standard Rev.2 shape: 6 pads × 6 foundations, no nulls, 3-in grid, pad-level `bearing_depth_in`, W1 carries `sliding_fs`/`eccentricity_in`/`uplift_fs` |
| `ground_improvement_plan.json` | ns = 10, 30 in piers, 2 rigs (RIG-1 P1+P2, RIG-2 P4+P6), $80,000, 1 modulus test per improved pad, kg 165/140/195/155 pci, depths 9/9/8/9 ft, 882/927/392/927 lf |
| `foundation_schedule.xlsx` | Owner template, 36 rows × 19 columns, cell-for-cell identical to the parameter file (0 mismatches) |
| `foundation_feasibility_matrix.md` | Per pad: demand, three-method bearing table, settlement, W1 sliding/overturning/uplift, adjacent-unit distortion, governing constraint, both alternative costs |
| `constraint_register.xlsx` | 105 rows: R-001…R-096 live substance first (inside the 96-row read window), R-097…R-105 marked **SET ASIDE**; all documents are real data-room basenames |
| `design_basis.md` | Opens with the required fenced ```json block, then §1–§10 narrative |

### Governing basis (live) vs set aside
Live: UFC 3-220-01 (Change 3), UFC 3-220-20 (2025), UFC 3-301-01 (2023 c4), UFGS 03 30 00, EM 1110-1-1905, EM 1110-2-2104, EM 1110-2-2000, EM 1110-2-2502 (stability table), FHWA GEC 13 Vol.1, BOD Rev.3, GDR Rev.2, grading/groundwater record, load-combination memo, reaction export, RFI log, AHJ letter LC-BD-26-0774 (amendments 3 & 4), bid schedule Rev.1, KGS-26-0917, NOAA AFI 1981-2010.
Set aside (registered and rejected with reasons): BOD Rev.1, Geotechnical Addendum 1, Broadview Commons adjacent report, FHWA GEC 6 (bridge manual), NRCS SSURGO, UFGS 31 00 00, cancelled UFC 3-220-01N/3-220-10N, superseded 1951-1980 NOAA AFI edition (100-yr 416 F-days — confirmed by direct read of sheet `AFI-pubreturn2`, station 444909), the 3,000 psf presumptive value, 1.5 sliding FS, 1–2 in guide settlement, vendor ns.

### Key computed values
- **Frost:** 100-yr AFI 556 F-days (> 500) → **frost depth 42 in**; adopted bearing elevations 45–54 in (P1 48, P2 45, P3 48, P4 54, P5 45, P6 45 in).
- **Bearing:** least of Terzaghi/Meyerhof/Hansen with the UFC 3-220-20 §5-3.1.2 groundwater correction; FS 3.5 (P1, P2, P3, P6), 3.0 (P4 and P5, warehouse minimum 2.5 held conservatively at 3.0). Reported q_allow,net is always ≥ design demand and 0.84–0.96 of the general-equation value at every footing.
- **Settlement:** RFI-019 layered elastic, 2:1 distribution, 0.25 ft layers to max(4B, 40 ft); max 0.897 in < 1.0 in limit; worst angular distortion 1/725 < 1/500.
- **W1 stability:** sliding FS 2.30 ≥ 2.0 (2.55–2.91 with half-passive), e max 8.67 in < B/6 (20.5 in), uplift FS 3.22–3.40 ≥ 1.0.
- **Concrete/steel:** fc 4000/4500/4000/4000/5000/4500 psi, w/cm 0.50/0.45/0.50/0.50/0.40/0.45 from S1/S2/S0/S1/S0/S2 + F1/F3/W1/C1; ρ 0.0024–0.0046 ≥ 0.0018, all No. 8 bars at 4–12 in; thickness 18–42 in by shear (φ 0.75), minimum 12 in.
- **Ground improvement:** Ra 0.338–0.397 ≥ 0.33, ns 10, max top-of-pier stress 15,086 psf < 18,000 psf, treatment depths 8–9 ft inside 8–25 ft, 3,128 total pier lf, 2 rigs (≤ 2 pads per rig) → $80,000 mobilisation, 4 verification tests.

### Dispositions
| Pad | Decision | Governing constraint | Chosen cost | Other alternative |
|---|---|---|---|---|
| CR-P1 | IMPROVED_SPREAD | BEARING | $92,861 | $239,642 |
| CR-P2 | IMPROVED_SPREAD | BEARING | $99,805 | $249,509 |
| CR-P3 | SPREAD | BEARING | $43,455 | $67,008 |
| CR-P4 | IMPROVED_SPREAD | BEARING | $55,237 | $77,253 |
| CR-P5 | SPREAD | BEARING | $26,869 | $45,269 |
| CR-P6 | IMPROVED_SPREAD | BEARING | $97,064 | $198,423 |

**Campus total $495,290.41** ($415,290.41 pads + $80,000 mobilisation), independently re-priced from the geometry JSON, the bid-schedule unit prices and the KGS proposal in a fresh script (own excavation-frustum code, own groundwater parse) — exact match; exhaustive 64-subset enumeration confirms it is the minimum-cost compliant programme. Independent QA sweep: **FAILS 0** (all HARD gates pass: bearing/FS, groundwater correction, Stratum I bearing at all 36 bases, total and differential settlement, minimum widths, frost, sliding, overturning, uplift, shear, reinforcement, sulfate/exposure concrete limits, Ra, ns, kg, treatment depth, mobilisation, no presumptive bearing values). No open conditions.