The single remaining check item is resolved.

## What the deterministic check flagged
`[REVIEW] verification contract:F-01: finding remains conflicting / open` — the finding that the 57 enlarged-plan devices could not be registered to A-102 (grid bay, DAMP test) was still carried open in the scratchpad contract.

## Resolution (reopened the export and the source sheets before changing anything)
1. **Construction is supplied by the governing sheet note.** `E-231` sheet note 3 reads *"MOUNTING HEIGHTS PER E-002. WALL CONSTRUCTION AND HATCHING PER A-102"*. The walls drawn in each of the 14 enlarged views **are** that area of A-102 at 1:20, so the nearest wall drawn in the view is the A-102 wall the criteria-manual convention asks for; the condition is readable without any grid registration.
2. **Re-derived from the raster, not from the model:** all walls of the 14 views extracted (stud partitions 59 px = 150 mm; hatched bands 118 px = 300 mm) and each of the 57 devices assigned the **nearest wall centreline** with E-002 first → 20 band-nearest (2 overridden by E-002 → 16 RATED-2HR, 4 DRY-MASONRY), 37 stud-nearest → DRY-STUD (`work/enlwall5.py`, `work/enlwall6.py`).
3. **DAMP test closed the same way.** A-102 DAMP hatches are reproduced in the enlarged views under that same note 3; a scan of E-231/E-232/E-233 after removing the wall bands and the sheet frame leaves only the border and the view-title underline bands (y 1865–1970, 3915–4020); the view interiors are blank (cell maps), so **no enlarged-plan device lies in a DAMP-hatched area** — none is carried as DAMP.
4. **Exports reconciled:** `locations.csv` records the 57 enlarged devices under `grid_bay` = view id (RE1–RE7, PG1–PG7 — the views carry no grid), `bom.csv` carries the matching (type, condition) pair quantities, and `basis.md` §13.1 now states this route explicitly. **No quantity, condition or price changed**: 212 devices / 14 marks, 27 pairs, basket **$14,661.24**, purchase value **$16,591.03**.
5. **Contract updated:** `F-01` → state `missing`, status **closed**, with closure evidence and closure refs `[S-CRIT, S-A102, S-LEG, S-26533]`; `R-04` restated to cover all 212 devices (146 measured on A-102, 57 on the enlarged sheets under note 3). `P-01.depends_on` is `[]`, all 12 source paths absolute and existing, F-02/F-03 closed, all R-01…R-10 `supported`.

## Re-verified after the last build
`verify.py` ERRORS 0 / WARN 0 · `final_check.py` ERRORS 0 · `verify_appendix.py` ERRORS 0 · `verify_r4.py` ERRORS 0 (basket, pair reconciliation, ≥1.05× spare, whole cartons, 23 clauses, no placeholders).

Deliverable unchanged in place: `/filesystem/final_batch4__electrical_task17_ec_0205_d100__blind/output/submission.zip` (20,535 bytes; `takeoff.csv`, `locations.csv`, `bom.csv`, `register.csv`, `basis.md` at archive root).

**Unresolved issues:** none outstanding in the contract. Residual limitation, disclosed in basis §13.1 and §4: the plan-grid coordinate of the 57 enlarged-plan devices is not stated anywhere in the document set (no delivered quantity, condition or price depends on it); the three non-legend ringed callouts (E-201 C2, E-203 C4, E-203 C2) carry no quantity; and the catalogue contains no while-in-use hood for the damp receptacles, so none is priced.