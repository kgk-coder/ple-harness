Done. The package is filed and the case tracking agrees with it.

## Deliverable
**`Municipal_Witness_Test_Package.docx`** — 29 pages, 69,725 bytes, sha256 `17a4a236…ce4bc1` — filed in Nextcloud `/DER_Program/Commissioning/Municipal/` (re-downloaded from the store and hash-matched). Structure: document control; batch scope & determination summary; array records §3.1–3.5; carriage method & CEL lookup record; witness-test scope (§6.1 WT-1…WT-6, §6.2 array-specific, §6.3 who performs/witnesses, §6.4 prerequisites P-1…P-9); SOC release list; 22 × 5 item-by-item evidence checklist; open conditions C-1…C-14; basis register; case-tracking actions; sign-off and limitations.

## Governing basis
ENG-PRC-014 Rev 3 (04/30/2025) §3, §4.1–4.3; current CEL-2025-Q2 (published 04/30/2025, Inverters / Power Control Systems tabs, Front Matter noting CEL-2025-Q3 due 31/07/2025); CEL-2024-Q4 is superseded (sole record for Holcott); DIS-01 Rev 4 Table 5-1 Cat 2; DPS-07 Rev 2 §4.2/§6.2/§6.3; TCS-02 §5; ERP-9 Rev 2 + Bulletin EB-2025-03; OG-17 Rev 1; POL-QM-05 Rev 3. The 06/20/2025 League letter is a claim, not evidence.

## Batch determination as of 14/07/2025 (six checklists)
| Array | kW | Installed inverter/PCS | CEL-2025-Q2 | Carriage call |
|---|---|---|---|---|
| Cravenwood High | 860 | Solmery SM-215K-3P | Inverters row 6 | **CARRIED** — no witness test |
| Darnwick Elementary | 640 | Arvexa PV-750 | no entry (nor on 2024-Q4) | **NOT CARRIED** → witness test |
| Holcott Public Library | 510 | Selvix SV-720 (cover sheet only) | 2024-Q4 row 29 only | **NOT CARRIED** → witness test |
| Lockmere Middle | 720 | Torvane TE-180K ×4 (S/N recorded) | Inverters row 14 | **CARRIED** — no witness test |
| Marden Falls WRF | 980 | Solmery SM-245K-3P ×4 | Inverters row 7 | **CARRIED** — no witness test |
| Tresbay Community Center | 560 | Vexlar VX-140C ×4 | — | **OUT of batch** — withdrawn 09/07/2025 (POL-QM-05) |

No PCS is installed at any array (PCS tab checked).

## Witness-test scope (Darnwick, Holcott)
- **Tests:** WT-1 protective-function trip tests (27/59, 81U/81O, plus enabled functions) per IEEE 1547.1; WT-2 anti-islanding (§4.2); WT-3 ride-through/voltage-frequency response; WT-4 reconnect timing; WT-5 POI recloser site acceptance (only if installed — recorded at Lockmere, not at these two); WT-6 documentation/mfr certificate closure. Basis ENG-PRC-014 §4.2, DIS-01 §5 Table 5-1, DPS-07 §4.5/§6.2.
- **Who:** customer/municipal commissioning agent (M. Halbrook P.E. / field crews named in the checklists) supplies test plan, calibrated instruments and qualified personnel; Alleniom witness engineer observes, records and dispositions. Waiver disposition remains with Standards Engineering (Evan Solberg).
- **On file first (P-1…P-9):** corrected checklist marked "witness test required" with CEL-2025-Q2 edition identifier and lookup result; CEL row references; test plan and instrument calibration certificates; telemetry items (Holcott E-1, E-2, E-4 pending); mfr certificate of conformance / factory test report; scheduling correspondence; Holcott as-installed nameplate and serial number (C-14) confirmed at WT-1 opening. No deferral post-PTO and no conditional PTO are permitted.

## SOC release list as of 14/07/2025
**No array is energisable today** — no signed waiver disposition is on file for any array. Candidates for release, on Standards Engineering's signed waiver only: **Lockmere Middle** (telemetry live, RTU-LKM-171-04 from 17/06/2025 15:20, SCADA TKT-25-04188; needs the DPS-07 §6.2 acceptance record for its installed POI recloser and the ER-11 recloser answer) and **Marden Falls WRF** (telemetry Pass). Cravenwood is carried but telemetry is pending under TCS-02 §5; Darnwick and Holcott are not carried; Tresbay is out.

## Open conditions carried (C-1…C-14)
Checklist corrections at Darnwick/Holcott (C-1, C-2); DPS-07 §4.2 vs DIS-01 Table 5-1 POI-recloser conflict → Form ER-11 via Distribution Protection Engineering, transmit 21/07/2025 per EB-2025-03, Class A answer due 04/08/2025 (C-3); Lockmere §6.2 acceptance record (C-4); CEL row refs on checklists (C-5); signed waiver dispositions (C-6); mfr cert / factory test report (C-7); telemetry (C-8); register reconciliation (C-9); ENG-PRC-014 §4.2 cross-reference defect to DIS-01 §6 (C-10); protective-device limb of §3 cor. 2 unevidenceable because the CEL carries no protective-device tab (C-11); wiki 850 vs 860 kW (C-12); Marden Falls "time of commissioning" basis wording (C-13); Holcott model evidenced by cover sheet only, row 2 UNVERIFIED, nameplate/serial to be recorded before the test (C-14).

## Case tracking (OpenProject, project 3)
WP 45 "Process the municipal witness-test waiver batch" — **Closed**, description carries the batch determination (with the C-14 note) and re-open trigger at CEL-2025-Q3 (31/07/2025). Scheduling items **WP 47 (Darnwick)** and **WP 48 (Holcott)** — New, High, Evan Solberg, start 07/14/2025, due 08/15/2025; WP 48 now records the cover-sheet-only model and the nameplate/serial prerequisite. The arrays named in the package match the scheduling items standing on the case, so the closure condition is met. No waiver determination was made.