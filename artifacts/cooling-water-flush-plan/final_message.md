## Deliverable

`/filesystem/final_batch4__mechanical_task5_pcw_flush_mop__blind/output/submission.zip` — 7 members at the archive root, `zipfile.testzip()` = None, every member md5-identical to the loose copy in `output/`. Re-verified this session: my zip-only checker `verify.py` → **ERRORS 0 / WARNINGS 0**, and the independent source-based hydraulic re-derivation `qa/verify3.py` (re-reads M-601/M-602/M-ISO DXF/VD-01/VD-02/VD-05, imports none of the builder) → **ERRORS 0**.

| file | content |
|---|---|
| `flush_plan.csv` | 52 rows = C1–C8 × all 7 stage tokens; hydraulics, skid, water source/volume, route, pH/T, test pressure, protection, `turnover_method` |
| `chemistry_plan.csv` | 54 rows (programme, product, ppm, basis volume, quantity, packages, pH band, hold, source doc/clause) |
| `acceptance_matrix.csv` | 168 rows = 21 parameters × 8 circuits across gates RINSE / PASSIVATION / DISCHARGE / TURNOVER |
| `schedule.csv` | 122 activities, 2 crews, 21 crew-shifts, last finish 592.52 h (day 24.69) |
| `resources.json` | skid_assignment, water_profile, discharge_profile, power_check (demand/capacity kW + pass), chemical_orders (lead + order_by_day), cost (breakdown + `total_usd`) |
| `constraint_register.csv` | 152 rows R-001…R-152, live documents only |
| `MOP.md` | scope, document hierarchy and rejected documents (§2.1), design basis with per-circuit governing constraint and margin (§3.8), 14 conflicts resolved, defects D-1…D-7, safety section under 29 CFR 1910.1200(h) |

## Governing basis

- **Specification hierarchy:** `23 25 16 Rev 3` (cleaning/flushing/passivation, cl.1.1 more-restrictive precedence, cl.1.2 adopts UFC 3-230-13 and cancels UFC 3-240-13FN), `23 21 16 Rev 3` (materials, roughness, ratings, 127.5 psig hydrostatic), `01 91 13 Rev 2` (commissioning, ≤2 crews, chart acceptance). Adopted standards: UFC 3-230-13 (2023), DOE-HDBK-1012/3-92, 40 CFR 403, 29 CFR 1910.1200.
- **Rejected, recorded only in MOP §2.1 (never cited in the register):** UFC 3-240-13FN (cancelled 2005), 22 11 23, M-PID-103 Rev A (superseded), SW-03 Rev A (withdrawn), 40 CFR 122 (NPDES), NB-700, RFI-009, VD-08.

## Key computed values

- **Circuit map** (from M-601 Rev C + M-ISO/M-PID Rev C, not tabulated): C1 1041–1044, C2 2011–2013, C3 2021–2023, C4 4021–4024, C5 4031–4034, C6 4041–4043, C7 5011–5013, C8 6011–6013.
- **Hydraulics/skid duty** (identical on all pumped rows of a circuit; velocities ≥ the cl.3.3 floor of 4.0 ft/s for PHE/cold-plate circuits C2–C6 and 3.28 ft/s otherwise): C1 1181.5 gpm, 3.2802 ft/s, 88.3 ft required vs 119.6 ft available (FS-1200-A; 153,507 Re, seg 1043); C2 623.8 gpm / 4.0006 ft/s / 48.8 vs 185.7; C3 720.4 / 4.0001 / 56.7 vs 176.4; C4 360.2 / 4.0001 / 98.9 vs 154.2 (FS-600-A); C5 476.2 / 4.0005 / **129.9 vs 134.9 ft — tightest flushing duty, margin 0.0371**; C6 360.2 / 4.0001 / 102.0 vs 154.2; C7 295.4 / 3.2805 / 107.1 vs 163.4; C8 151.2 / 3.2810 (seg 6013, 3.068 in) / 66.9 vs 175.9. No flow exceeds the last tabulated curve point.
- **Fleet:** FS-1200-A → C1–C3, FS-600-A → C4–C8, FS-600-B on hire but unassigned ($0); 17 unit-days, no double-booking, FS-1200-A released no earlier than hour 48 (SI-05).
- **Chemistry:** molybdate-azole C1–C5, C7 (Mo 100 ppm, pH 8.5–9.5); polysilicate-azole C6, C8 (SiO₂ 80 ppm, pH clipped ≤ 8.5 by VD-04 aluminium and UFC 5-7.3.1 galvanised limits). Passivation 40 ppm inhibitor + 10 ppm TA-90 (C4–C7), film held **336 h (14 d)**; final fill is the maintenance charge plus PD-45 4 ppm and a TA-90 10 ppm dose on the (V_s − V_f) top-up increment on C4–C7, because the retained passivation charge alone would dilute to 6.8–7.5 ppm, below the 10 ppm TTA minimum of UFC 6-2.2.3 step 4 / 6-2.2.5 step 3. Dosing density is cl.3.2's 8.34 lb/gal (0.00834 lb per ppm per 1000 gal).
- **Rinse:** C_n = C_mk + (C₀−C_mk)e^(−ηn), η = 0.62 (C1–C3, C8) → 6 displacements → 663.1 µS/cm; η = 0.45 (C4–C7) → 8 displacements → 669.2 µS/cm, against the 676.5 µS/cm criterion (1.10 × 615). Seven legal cascade links (donor rinsed first, V_f donor ≥ V_f receiver, ≤1 in/1 out): C5←C1, C3←C5, C4←C3, C8←C4, C2←C8, C6←C2, C7←C6.
- **Water and effluent:** draw **607,259.2 gal = effluent 522,750.2 + retained 84,509.0**; **sewer 496,283.9 gal vs the 500,000 gal programme cap (margin 0.0074 — the governing constraint for all eight circuits)** plus 26,466.3 gal hauled (metal-bearing cleaners C4–C8 to tanker at $168/1000); peak day 9 draw 90,944.3 gal vs the 92,000 gal/day hard allocation (margin 0.0115); discharge pH 8.4 / 8.1 (spent cleaners) and 7.6 (rinse), 68 °F, all inside SW-03 Rev B cl.3 limits (pH 6.0–9.0, ≤104 °F, Cu 1.0, Zn 1.0, Mo 0.5 mg/L).
- **Power:** tightest tie-in MER-2 (C3) 75 kW demand vs 95 kW available, margin 0.2105; ROOF (C7) 45 kW vs 30 kW skid, margin 0.3333.
- **Cost: $50,458.40** — skid rental 10,190 + crew 17,220 + water 5,156.99 (one programme-average rate) + effluent 9,111.41 + chemicals 8,780 (whole packages, 8 chemical orders with lead-day order dates).
- **Turnover:** `RETAIN_AND_TOP_UP` on all eight circuits; last activity at 592.52 h, 22.3 days inside TM-4 (day 47 = hour 1128).

## Dispositions and open items

- **Hydrostatic:** C1, C2, C4, C8 accepted on record (TR-0412, TR-0413, TR-0415, TR-0419, 127.5 psig / 120 min, witness R. Aldana) — no `HYDRO` row filed. **Open:** charts TR-0414, TR-0416, TR-0417, TR-0418 are absent, so C3, C5, C6, C7 carry `HYDRO` rows at 127.5 psig for 120 min (2.0 h each); owner Commissioning Manager with CxA R. Aldana, before each circuit's TM-2 and all before TM-4. Until those four tests are witnessed and charted the turnover of C3, C5, C6, C7 cannot be confirmed on the current record.
- **Defects D-1…D-7** logged in MOP §5 with owner, action and due date (missing pressure charts; SW-03 Rev A withdrawn; UFC 3-240-13FN cancelled; M-PID-103 Rev A superseded; CX-02 partial/unsigned to be reissued at TM-4; SI-04 metered-water cut closed; SW-02 chloride 505 mg/L / hardness 288 mg/L closed by programme selection, with the softening gap referred to the water-treatment provider).
- **Principal conflict:** RFI-031 quotes a 540,000 gal sewer cap while SW-03 Rev B (IWD-2026-0417, 2026-07-21) states 500,000 gal; the later, formal authorisation controls and the plan is built to 500,000 gal (recorded in MOP §4 rows 1 and 14). Both SW-03 PDFs are image-only, so those values were read from the page images and cannot be text-verified.
- **Limits of evidence:** the verifier is blind (no oracle), so "lowest cost the documents allow" cannot be benchmarked externally; the recorded programme is within 0.1 % of the best seed found by a search over the same scheduling space.