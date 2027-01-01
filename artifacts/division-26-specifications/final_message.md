The deliverable is complete, rebuilt and independently re-verified after the final tailoring pass.

## Deliverable
`/filesystem/final_batch4__electrical_task8_electrical_specs__blind/output/submission.zip` (181 069 bytes)

**`specs/`** — six project sections, each tailored from its UFGS master (not written from scratch; 60–82 % of ≥6-word paragraphs remain verbatim master text) with literal `SECTION nn nn nn` / title / `09/26` date line, PART 1–3 (`Not used.` where a part has no content), typed article/paragraph/list numbering and `-- End of Section --`:
- 26 05 73 POWER SYSTEM STUDIES (26 articles; PART 2 `Not used.`)
- 26 20 00 INTERIOR DISTRIBUTION SYSTEM (189 articles)
- 26 24 13 SWITCHBOARDS (83 articles)
- 26 32 15 ENGINE-GENERATOR SET STATIONARY 15-2500 KW, WITH AUXILIARIES (259 articles)
- 26 36 23 AUTOMATIC TRANSFER SWITCHES AND BY-PASS/ISOLATION SWITCH (60 articles)
- 26 51 00 INTERIOR LIGHTING (107 articles)

**`design_basis.xlsx`** — Sections 6, Feeders 17, ShortCircuit 11, Photometric 36, StepLoad 2, Register 80, Findings 21 (plus an extra allowed `Summary` sheet).

## Governing basis
SOW W912XX-27-C-0418 (10 Aug 2026) ¶3.1/3.4/3.5/3.8/3.9 and Table 1; OPR Rev B (30 Jun 2026); IES-26 Rev 4 (Feb 2026); DD-03 (2026-07-28); UP-4410 Rev 2 (1000 kVA, 480Y/277 V, Z 5.75 %, X/R 6.5); E-601/E-501/E-701 Rev C; IFC `BLDG4410-E_RevC`; CDS-7, RDS-1, GEN-1; FDB-01, SCB-01, GSB-01, PCB-01 Rev 1; UFC 3-520-01, UFC 3-501-01, UFC 1-200-01, UFS 1-300-02; 10 CFR 431.196(a)(3), 10 CFR 434, 40 CFR 60 Subpart IIII; FAR 11.002(a)(1)(ii). Superseded records (OPR Rev A, E-601 Rev B, UP-4410 Rev 1, SCB-01 Table 2 results) set aside and recorded.

## Key computed values (independently recomputed from the reopened export)
- Service 1000 kVA, Z 5.75 %; MSB 2000 A bus / 1600 A main, 18 kA.
- 17 feeders all copper: per-feeder VD ≤ 3.0 % normal (max 1.475 % MSB) and ≤ 2.0 % emergency (max 1.447 % GEN-ATSL); raceway fill ≤ 40 % (max 37.7 %, LE1 in 1.5 in EMT); cumulative longest path 2.713 % with 2.287 % branch residual (≤ 5 %); ampacity ≥ design load on all feeders.
- 11 buses: available 17.62/11.46/15.57/10.54/15.64/14.66/11.03 kA at 480 V and 5.86/4.06/2.79/2.86 kA at 208 V → specified 18/14/18/14/18/18/14 and 10/10/10/10 kA (next standard rating, above the UFC floor).
- 36 interior spaces: 10 905 W / 38 400 ft² = 0.2840 W/ft² ≤ 0.285; all 36 spaces ≥ 0.9 × target average, worst average:minimum 3.97 ≤ 4; 3500 K, CRI 80, LLF 0.81, stand-alone 0–10 V controls.
- Generator GEN-1 150 kW / 187.5 kVA, Xd″ 0.12, 96 h ULSD double-wall sub-base tank, NFPA 110 Level 1 Type 10 Class 96, 72 dBA @ 23 ft; 2 load steps: 177.8 kVA start → 10.217 % dip / 1.417 s, 189.0 kVA start (92.0 kVA running) → 10.252 % dip / 1.420 s (limits 15 %, 2 % recovery in ≤ 3 s).
- ATS-L 100 A bypass-isolation, Art 700, 14 kA; ATS-E 260 A, Art 702, 18 kA; grounding electrode system 10 Ω; seismic Ip 1.5.

## Findings and checks
21 findings F-01…F-21, including feeder re-sizing from FDB-01, superseded Rev B H2A model route, LE1 raceway fill failure, motor-contribution basis, superseded SCB-01 Table 2, photometric quantity re-set and mounting-height error, OPR Rev A vs Rev B, 72 h vs 96 h fuel, 25 Ω/5 Ω vs 10 Ω grounding, networked lighting controls and photometric-plan deletion, G, AE reviewer codes, SOW short titles, the non-project-equipment and incomplete-cross-reference guide-text corrections (F-20, F-21).
Independent re-verification `/tmp/w/verify.py` → **ALL CHECKS PASSED**; lint and placeholder scan clean.