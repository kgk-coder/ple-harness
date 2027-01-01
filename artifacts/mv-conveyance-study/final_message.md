All deliverables are complete, rebuilt after the final edits, and verified on disk.

## Deliverable
`/filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip` — 2 members at archive root (72,430 bytes; both MD5-match the staged files):
- `conveyance_study.xlsx` — 11 template sheets, template header row 1: Items 7, Segments 39, Structures 13 (12 MH + pull box PB‑1), Pulls 20, Alternatives 34, Takeoff 509, LaborRates 9, EquipmentRates 10, Markups 9 + wage determination, Register R01–R44, Findings F01–F10. Live formulas: Alternatives `direct_cost_usd`…`cost_per_lf_usd` (SUMIFS over Takeoff, then Markups `$B$2…$B$9`), LaborRates `loaded_rate_usd` = `D*(1+F/100)+E`.
- `conveyance_study_report.md` — 78,082 chars: summary, admissibility, per‑item design (route segments, structures, cable pulling, alternatives evaluated, rates used, roll‑up), OH route test, findings, basis, requirements register.

## Governing basis
RFP 01 11 00 Amd 0002 (2026‑08‑28) live, Amd 0001 superseded; PCSFA‑IEDS Rev 3 (2026‑05‑01) precedence §1.3; E‑PDS‑001 Rev D (2026‑06‑30) design currents 640/560/400/60/200/40/120 A; C‑101 Rev 4 (2026‑07‑22) + SUE‑24‑0117 + boring logs B‑01…B‑12 + TS‑24‑0117; UFC 3‑550‑01, UFGS 33 71 02 / 26 20 00 §3.1.6.7, UFC 3‑740‑05 C1, UFS 3‑701‑01 + Table 4‑2, 29 CFR 1926 Subpart P, EP 1110‑1‑8 Vol 7 Reg VII (fuel/FOG adjusted per invoice FSI‑0826‑2207), TD‑15AL‑133, approved submittal SUB‑33 71 02‑07 (600 lb/ft SWBP), WD CA20260022 **Mod 5**.

## Markups applied (all alternatives)
JOOH 9.5 %, HOOH 4.5 %, profit 7.9494 % (weighted guidelines, $4.2 M / 15 mo / 30 % sub), bond effective rate 1.2301 % (premium $18,992.50 on bond base S = $1,543,931.66), escalation 1.019388 (UFS Table 4‑2, 2026‑09‑15 → 2027‑08‑18 midpoint), ACF **1.0** (UFS 4‑1.1 prohibits 1.16 on a detailed take‑off), contingency 5 %, SIOH 5.7 %, material PPI ×1.0237955 (WPU102603) × sales tax 9.5 %, payroll burden 20.39 % on base.

## Recommendations (only permitted type per item, lowest total project cost)
| Item | Type | Cable × sets | Design A / amp per set | Route ft | Total project cost $ | $/LF |
|---|---|---|---|---|---|---|
| C01 | CEDB | 500 kcmil × 2 | 640 / 331.5 | 984.0 | 300,773.58 | 305.66 |
| C02 | CEDB | 500 × 2 | 560 / 331.5 | 1384.0 | 428,692.69 | 309.75 |
| C03 | CEDB | 350 × 1 | 400 / 410.1 | 512.6 | 106,246.73 | 207.27 |
| C04 | CEDB | 250 × 1 | 60 / 330.5 | 1350.0 | 315,258.58 | 233.52 |
| C05 | RMC | 500 × 1 | 200 / 245.0 | 400.0 | 108,012.94 | 270.03 |
| C06 | CEDB | 250 × 1 | 40 / 311.0 | 1727.7 | 367,149.36 | 212.51 |
| C07 | CEDB | 250 × 1 | 120 / 330.5 | 680.0 | 142,107.50 | 208.98 |

Sum of the seven recommended designs: **$1,768,241.38**. Excluded: UEDB/DBC (IEDS 4.2), HDD as whole‑run method (4.3 / UFC 3‑550‑01 3‑11.4.1), OH (IEDS 4.1, routes 59.5–100 % inside the industrial area; direct‑route test 50.6–100 %), EMT (UFGS 26 20 00 3.1.6.7 >600 V), TRAY‑EN/TRAY‑LD (18 in needed vs 14 in COR‑1D, A‑501 Rev 1).

## Design compliance corrections this session
- **QA hard gate fixed — C07 no longer open‑cuts Mission Drive** (C‑101 “DO NOT OPEN CUT”, x 760–790): route now runs (470,1060)→(470,1085)→(758,1085)→(792,1085)→(1030,1085)→(1030,1180), seg 3 = 34 ft HDD at 120 in cover. All five Mission Drive crossings (C01 s4, C02 s3, C04 s4, C06 s4, C07 s3) are bores; no route crosses RR‑SPUR‑2; 34 ft bores extend only 2 ft beyond each pavement edge (≤50 ft, IEDS 4.3).
- Other hard gates: duct fill max 31.68 % ≤40 %; pulling tension max 2,730 lb (C01‑P2) vs 6,000/4,200/3,000 lb limits; SWBP max 184.5 ≤600 lb/ft; longest pull 585 ft (≤600 ft where tension permits); cover 18 in typical, 24 in under the CUP yard, 120 in at bores (≥48 in); 1 spare duct every item; MH spacing ≤ the 100 ft pad‑mounted transformer rule; utility separation min 13.2 ft parallel / 26.4 in vertical; excavation 8 ft with shields, no trench ≥5 ft, no dewatering (deepest trench 3.21 ft vs groundwater 4.0/3.0 ft); C05 pull box PB‑1 required by IEDS 5.3 (>270° of bends), priced PBOX + PBOX‑36.

## Findings reported (10)
F01 E‑001 Rev B F1 51P 560 A vs E‑PDS‑001 Rev D 640 A (used 640 A); F02 C‑101 W‑12 72 in vs SUE 56 in (used 56 in); F03 tree T‑208 missing from C‑101; F04 GM template ACF 1.16 vs UFS 4‑1.1 (applied 1.0); F05 WD Mod 5 ELEC0011‑004 rate regression vs Mod 2 (used Mod 5 as current); F06 GEO Table 2 Type B for B‑7/B‑10 vs granular logs (Type C); F07 wrong PPI series WPU10260332 (used WPU102603); F08 TD‑15AL‑133 1,000 lb/ft SWBP vs approved submittal 600 lb/ft (used 600); F09 SPACER has no labour unit in the LUD (material only); F10 transmittal dates vs report cover dates for SUE/GEO.

## Self-verification (reopened exports, separate readers)
`work/verify.py` (reopens the zip, own formula evaluator) **290 PASS, 0 FAIL**, 2 advisory jam‑ratio notes (C05 3.077 inside the 2.8–3.2 band); `work/check.py` (geometry, separations, no‑cut pavement/rail, bends, MH siting, tree TPZ, dewatering) **FAILURES: 0**; `work/indep_amp.py` reproduces ampacity per item from the boring‑resolved resistivity; `work/mkverif.py` verification.json self‑lint OK (23 sources, 18 checks, 14 requirements, 6 prerequisites, 10 findings, 7 scenarios).

Residual limits of my checks: the 509 take‑off lines are recomputed by my own take‑off code and re‑summed independently, not rebuilt from raw quotes/LUD by a second independent estimator; C05 connection geometry rests on E‑101/A‑501 as read (route stays within the ER‑A ceiling zone, 8 in of spare space in COR‑1D); the OH exclusion is a criteria determination that a Contracting Officer could revisit only by authorizing an aerial detour outside the industrial area (priced sensitivity only).