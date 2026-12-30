Deliverable is complete and in place at `/filesystem/final_batch4__electrical_task8_electrical_specs__blind/output/submission.zip` (7 members at archive root, `testzip()` clean, 178,728 bytes).

## Package contents

`specs/` — six project sections, each edited from its UFGS guide (guide text retained, specifier notes and out-of-scope families removed, brackets resolved, metric dual units converted per SOW 3.3, literal paragraph numbering, `-- End of Section --` last):

| Section | Title | Date line | Paras |
|---|---|---|---|
| 26 05 73 | POWER SYSTEM STUDIES | 08/23 | 122 |
| 26 20 00 | INTERIOR DISTRIBUTION SYSTEM | 05/25, CHG 2: 02/26 | 813 |
| 26 24 13 | SWITCHBOARDS | 08/21 | 456 |
| 26 32 15 | ENGINE-GENERATOR SET STATIONARY 15-2500 KW, WITH AUXILIARIES | 02/26 | 1273 |
| 26 36 23 | AUTOMATIC TRANSFER SWITCHES AND BY-PASS/ISOLATION SWITCH | 02/26 | 268 |
| 26 51 00 | INTERIOR LIGHTING | 05/20, CHG 2: 11/21 | 513 |

`design_basis.xlsx` — Sections 6, Feeders 17, ShortCircuit 11, Photometric 36, StepLoad 3, Register 88 (R-001…R-088), Findings 18 (F-01…F-18).

## Governing basis
SOW W912XX-27-C-0418 final (2026‑08‑10) > UFC 3‑520‑01 Chg 1 / federal regs > IES‑26 Rev 4 (Feb 2026) > OPR Rev B (30 Jun 2026). Supporting record: UP‑4410 Rev 2, DD‑03, SCB‑01 Rev 1, FDB‑01, PCB‑01, GSB‑01, GLC‑01, GEN‑1, CDS‑7, RDS‑1, E‑601/E‑501/E‑701 Rev C, A‑601, M‑601, G‑001, S‑001, IFC Rev C. Superseded items (UP‑4410 Rev 1, OPR Rev A, SCB‑01 old Table 2, E‑601 Rev B, IFC `E-SUPERSEDED`/H2A‑REVB, RS‑1/RS‑3 2018, comment 101) excluded and logged.

## Key computed values
- **Short circuit** (recomputed on UP‑4410 Rev 2, 1000 kVA 5.75 % X/R 6.5): MSB 17.52 kA → **18 kA** specified; HM1 11.46/14; H1A 15.57/18; H2A 10.54/14; ATS‑E 15.54/18; HE1 14.56/18; ATS‑L 11.03/14; LP1A 5.86/10; LP2A 4.06/10; LC1 2.79/10; LE1 2.86/10. Each is the next standard rating above the available fault (no 65 kA over‑specification).
- **Feeders** (17 runs): all VD ≤ 3 % normal / ≤ 2 % emergency, all fill ≤ 40 %, ampacity ≥ load. Worst cases: MSB 1.475 % VD, 1380 A vs 1250 A; HM1 1.238 %, 350 vs 310; LE1 corrected to 1×#1 Cu in 1‑1/2 in EMT (130 A vs 125 A, 0.200 %, 37.67 %).
- **Generator**: GEN‑1 150 kW / 187.5 kVA, 0.8 PF, 480Y/277 V, 1800 rpm, 226 A, Xd″ 0.12 pu; 96 h on‑site fuel (600 gal UL 142 double‑wall, leak detection); 72 dBA at 23 ft; 40 CFR 60 Subpart IIII; 4‑hour 100 % load bank; K‑factor/ISO 8528‑5 G2; single set so parallel operation, load sharing, synchronizing panel and parallel test are "Not used".
- **Step load** (GSB‑01 method): step 1 (ATS‑L loads, 40 kVA) 2.50 %, 0.80 s; step 2 (AHU‑1, CHWP‑1, RECEPT‑HE1, 159.8 kVA) 9.07 %, 1.33 s; step 3 (AHU‑2, CHWP‑2, EF‑1‑4, 167.0 kVA) 9.14 %, 1.33 s — all within 15 % / 3 s; total 144 kVA × 0.8 = 115.2 kW ≤ 150 kW.
- **ATS**: ATS‑L 100 A, 14 kA, 4‑pole open transition with in‑phase monitor, bypass‑isolation, Article 700, restores ≤ 10 s; ATS‑E 260 A, 18 kA, Article 702, transfers 30 s after ATS‑L; remote annunciator in Room 101.
- **Lighting**: 36 interior spaces, 417 luminaires, 10,905 W over 38,400 ft² → **LPD 0.2840 W/ft² ≤ 0.285**; 3500 K, CRI 80, efficacy 133/133/133/107/130 lm/W vs IES‑26 11.2 (120/90/105); every space meets its IES‑26 11.6 average and uniformity limit from the minimum compliant quantity (no over‑provision); stand‑alone room controls, no networked/wireless controls, no utility connection.
- Grounding electrode system ≤ 10 Ω (soil 60 Ω·m); SPD at service entrance + LC1, ≤ 3 ft leads; Form 9S, ANSI C12.20 class 0.2 meter, Modbus TCP 15‑minute interval data; NETA ATS Level III; SKM native models. Site data: 97 °F/36 °C design, 100 °F/38 °C max, 18 °F/−8 °C, 115 mph, Risk Cat II, SDC D, Ip 1.5.

## Defects found and corrected (18 findings)
Highlights: LE1 feeder undersized on E‑601 Rev C and unbuildable 1‑1/4 in raceway in the model (re‑sized and re‑racewayed); missing primary callouts for T‑1A/T‑2A/T‑C1/T‑E1; wrong "fed from" on E‑701; superseded H2A‑REVB system in the IFC; stale SCB‑01 Table 2 (UP‑4410 Rev 1); 65 kA over‑specification from review comment 101; M‑601 vs E‑601 motor FLA disagreement; modelled LPD 0.2940 over the limit; Rm 140 area conflict (A‑601 vs model); guide‑spec defects fixed this turn — 26 20 00 metering rewritten from self‑contained single‑phase Class 200 Form 2S ±1.0 % / "15 30 60 minutes" to the IES‑26 8.1 Form 9S class 0.2 meter at 15 minutes; garbled 26 32 15 cross‑reference; label‑only engine‑generator schedule rows given values; ID plate sentence repaired; IES‑26 11.2 efficacy minima stated and the LPW table aligned.

## Verification status
Ran my own recomputation (no verifier exists in this blind workspace): all 11 buses specified ≥ available fault, all 17 feeders within VD/fill/ampacity, step dips and recovery within limits, LPD within limit, 0 of 36 spaces over‑provided, paragraph/EOS/bracket/blank checks clean, xlsx headers and row counts as listed above. Open/unverified items are recorded, not filled with assumed values: the HM1 182 A motor note (motors absent from M‑601 — conservative value used, rating unchanged either way), T‑C1 sound level (no numeric value in the record; manufacturer certified dBA at 3 ft submittal plus NEMA ST 20 limit required), NFPA 70 text not furnished (cited by reference), and no site elevation stated in the record.