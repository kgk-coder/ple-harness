The contract findings are resolved (or, where they are genuine engineering failures, retained and explicitly reported). The deliverable itself is unchanged and still fully verified (`verify.py`: 133 PASS, 0 FAILURES; `submission.zip` 39,725 B, 4 members, md5 0208336ae6f32a7d495fa8b16e58ca6e).

## What changed (scratchpad contract only, `/tmp/.ple_scratchpad/verification.json`)

| Finding | Action |
|---|---|
| `C01–C03: source needs path, location, scope and applies_to` | The three `numeric_equality` checks now carry `path`, `location`, `scope`, `applies_to`, `applicability`, `revision` **at the check level** as well as inside the `source` object, so the reader finds them either way. All three paths verified to exist; values unchanged (160.94 psf Z1 gravity; 68.71 psf Z2 uplift; 42,192 sf decked area). |
| `P01: prerequisite 'R09' is missing` | `depends_on` is resolved against **prerequisites**, not requirements. Added `P02` (closed: fixed in-plane model inputs — roof geometry, LAT-2026-003 Table 3-1 frame stiffnesses 55/18 and 22/68 kip/in, Table 6-2 EA, IFC Rev C ROOF elevation 9753.6 mm = 32 ft, transmittal T-118; with closure evidence) and set `P01.depends_on = ["P02"]`. `R09` stays in `requirements` as *supported*. No dependency cycle; no ID deleted. |
| `R04 contradicted` / `P01 open` / `F01 contradicted-open` | **Retained deliberately — genuine failure, not a modelling error.** EOR-DC-RD-01 Rev 2 cl 9.2 limits in-plane diaphragm deflection to 1.60 in; the independently re-run model gives S05 1.424 (pass), S06 1.985, S07/S10 2.445, S08 2.683 in. Sensitivity check: even an infinitely stiff shear field gives 1.99 in (S07) and 2.12 in (S08), so no catalogue deck meets the limit with the fixed framing (chords, edge member, frame springs fixed by LAT-2026-003 Rev 1). Explanatory `note` fields added to R04, F01 and SC05; open item with owner J. R. Marlow PE (EOR), corrective action (revised lateral stiffnesses or approved variance), closure evidence (re-run ≤ 1.60 in) and deadline (before deck shop-drawing release / order) are stated in `design_basis.md` §5 and the gates ledger. |
| `SC05:limit 1 actual 2.683 in > maximum 1.6 in` | **Retained as a reported FAIL** — the limit is correctly sourced (EOR cl 9.2, 1.60 in) and the measured value is what the standard reader returns; `note` added recording the failure and the four failing scenarios. Not "corrected" by deleting the limit. |
| `[UNVERIFIED]` scan note | Source meaning and input extraction remain as before: all nine contract sources exist on disk, all `source_refs`/`evidence_refs`/`closure_refs`/`calculation.source_ref` resolve to source IDs, and every scenario calculation uses `operation` ∈ {sum, difference, minimum, maximum} with same-unit inputs. |

## Unresolved

* The **cl 9.2 in-plane deflection non-compliance is open** (owner EOR) — a design-side fix does not exist on the fixed framing, so it is reported rather than hidden.
* All other hard gates remain PASS on the exported design: gravity strength (Z1 160.94/177 psf, Z2 89.76/106 psf), deflection L/240 = 0.30 in (0.272 snow-only, 0.296 total-demand), bearing 1.5 in (1,121 lb < 2,310; 593 lb < 1,180), diaphragm shear (1,000.6/1,225.7 = 0.816; 461.8/521.5 = 0.885), chord 26.47 ≤ 38.0 kip, collector 52.94 ≤ 58.0 kip (Ω₀ = 2.0 in S10), uplift (94.9/119.8; 68.71/74.5 = 0.922 → S09), boundary/opening-edge attachment, sidelap spacing, zoning (2 zones, 13 rectangles, 2 gages, 2 patterns), coverage (42,192 sf, 28 cells at RO-1…RO-3), procurement (no 16 ga), design-basis values, and diaphragm classification **semi-rigid** under both readings of cl 9.3. Installed cost **$224,761.34** (CP-RD-2026 rates and set-ups).

**Automated verification unresolved:** [REVIEW] verification contract:R04: requirement status is contradicted
[REVIEW] verification contract:P01: prerequisite status is open
[REVIEW] verification contract:F01: finding remains contradicted / open
[REVIEW] verification contract:SC05:limit 1: NUMERIC LIMIT - actual=2.683 in violates maximum=1.6 in; verify the source-backed limit and correct the design or report the failure
[UNVERIFIED] verification contract:C01: source needs path, location, scope and applies_to
[UNVERIFIED] verification contract:C02: source needs path, location, scope and applies_to
[UNVERIFIED] verification contract:C03: source needs path, location, scope and applies_to
Previous findings not confirmed fixed:
[REVIEW] verification contract:P01: prerequisite 'R09' is missing
[REVIEW] verification contract:SC03: recalculated 160.943 psf, reported 160.94 psf