All deliverables are final and independently re-verified on the exported file.

## Deliverables
| path | size | content |
|---|---|---|
| `output/solution.py` | 58.5 kB, 1261 lines | self-contained IFC4 builder — `python3 output/solution.py [out.ifc]` (default `output/model.ifc`); imports only stdlib + numpy + ifcopenshell 0.8.4; `validate(express_rules=True)`; no PNG reads, no network; 3.3 s; deterministic |
| `output/model.ifc` | 640 522 B | IFC4, mm project units, 10 007 entities, 298 placed solids, express_rules 0 statements / 0 errors |
| `output/reconciliation.json` | 32.8 kB | 63 drawing notes (62 applied, 1 note superseded at note level), precedence, conflicts resolved, pset inventory, route summary, `verified_geometry` |

## Governing basis and conflicts resolved
- **Authority:** the seven live sheets in `input/` (A-101, A-301, A-601, A-602, M-101, E-101, F-101); no superseded sheet revision exists in the set.
- **A-602 Detail 1** (only permitted pathway zone = under-floor plenum, z ∈ [−600, −55]) supersedes **A-301 Note 2** at note level, because Note 2's overhead band (2600 → 2564.6) is numerically empty.
- **Grid conflict:** columns stay on the 7200 mm structural grid (7050/14250/21450, 150 mm off the 600 mm tile lines; 8 columns, the 9th grid point falls in the NE notch); racks follow the A-601 tile addresses at row ends with bays packed contiguously; containment roof notched around the two aisle columns.
- **Tighter sprinkler rule** kept: 460 mm standoff (A-301/F-101) rather than A-602's 425 mm.

## Key numbers (measured on the exported IFC by independent scripts)
- Fit-out: 94 racks (`IfcFurniture/USERDEFINED/"Rack"`, z 0..2000), 16 CRAHs, 4 PDUs, 8 columns 600×600×3050 (z 0..3050), 104 sprinkler heads (94 ceiling @ 3024.6 + 10 in-aisle @ 1890), containment roof z 2000..2055.5 Y 6370..7900. Room 27.0 × 24.0 m with the dimensioned 8400 × 8400 NE notch → footprint **577.44 m²** (measured top-facing area 577.4400 m² on all three slabs).
- Routes (100 % under floor): TRAY 683×127 z −187..−60, **42 008.0 mm**; BUSWAY 128×147 z −207..−60, **59 237.0 mm** (48 supports, max span 1329.1 mm ≤ 1500); CHW DN100 + 25.4 mm insulation (OD 165.1 measured) z −512.55..−347.45, **68 567.3 mm**. Total **169 812.3 mm**.
- Entries: TRAY 0.0 mm, CHW 0.0 mm, BUSWAY 336.0 mm from the shaft axis (0, 12476) — the geometric minimum for the busway is 300 mm given the 683 mm tray on the axis plus the hard 300 mm separation; held at 336 mm.
- Clashes: 0 pairs > 2 mm at box level and 0 at triangulated-solid level (12 752 triangles; 2 face contacts at exactly 0 mm; closest routed service to any solid 8.000 mm, busway to its support; positive controls flag 5 mm and 50 mm shifts).
- Connectivity: one connected network per service; row coverage TRAY 99.5–100 %, BUSWAY 93.1–100 %, CHW 98.7–100 % (worst 93.1 % ≥ 80 %); CHW max 1799.9 mm to a CRAH centre, 1062.0 mm to a CRAH edge (≤ 2500).
- Code: soffit 3050, 0 service intrusions into the 0..2600 clear zone; 0 intrusions into the 460 mm standoff (3084.6 mm clear ceiling, 1950.0 mm in-aisle); no run > 1200 mm wide (tray 683 max); 10 heads under the 1530 mm containment roof; tray–busway minimum separation **326.0 mm** (X gap at the lane end; 336 mm at the shaft) ≥ 300 mm; PDU dedicated space 0 CHW violations (nearest CHW top 2306.4 mm below PDU top).
- Diagnostics: 112 `Pset_DCM_Clearance` entries (104 heads + 4 PDUs + 4 tray segments), `Pset_DCM_Routing` + `Pset_DCM_ServiceClearance` give a measurable under-floor/overhead split (100 % / 0 mm) and unambiguous elevations, 48 `BuswaySupport` proxies; drops not modelled (optional — no drawing support, and a drop in a 540 mm plenum would breach the 2 mm clash rule against a 5 mm top clearance); `reconciliation.json` present.
- Determinism: DATA-section sha256 `1bb1a285…` identical across `PYTHONHASHSEED` 1/2/3; fresh-directory run of the submitted script reproduces the model and passes the verifier.

## Corrections made this round (from re-reading the sheets against the export)
1. NE notch is dimensioned **8400 × 8400** → outline at X 18600, Y 15600 (was 18557/15628 from an un-dimensioned pixel read); area 577.44 m². Nothing placed enters the notch.
2. The earlier claim that every cabinet's SW corner sits on a tile line is retracted: A-601 sets out only row ends, so 17 racks downstream of the 5 × 800 mm cabinets sit 200 mm off the module — matching the drawn row-A bay pitch.

Verifiers (diagnostics, not deliverables): `/tmp/work/verify.py` (VERIFY OK — all gates pass), `/tmp/work/verify_solid.py` (solid-level OK), `/tmp/work/verify_dims.py` (measured geometry dump). Ledger and notes updated in `/tmp/.ple_scratchpad/`.

Remaining caveat: the sheets are raster PNGs whose text is not machine-extractable, so re-confirmation of transcribed coordinates rests on the drawing images themselves, not on automated re-extraction.