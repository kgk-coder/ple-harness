Fixed the one flagged defect.

## Repair applied
**Defect:** `verification contract: SC-01/02/03/04/06/07/10/11: limits must be a list` — the scenario `limits` records in `/tmp/.ple_scratchpad/verification.json` were written as bare JSON objects instead of one-element lists.

**Change (in `/tmp/work/mkver.py`, generator of the contract):** any dict limit is now wrapped as a list and every scenario carries a `limits` list (`[]` where none applies — SC-05, SC-08, SC-09). Re-ran the generator and re-validated:

- `version: 2`; 24 sources, 10 checks, 14 requirements, 4 prerequisites, 4 findings, 11 scenarios.
- Every `limits` field is now a JSON array: SC-01 (actual 46.0 ≤ max 46.0 °C), SC-02 (actual 27.45 ≥ min 27.45 °C), SC-03 (400.0 A demand / 415.8 A capacity), SC-04 (300.0 / 334.9 A), SC-06 (12.206 ≤ 16.20 in), SC-07 (4.999 ≤ 5.0 %), SC-10 (1.409 ≤ 5.0 %), SC-11 (0.362 ≤ 5.0 %); SC-05, SC-08, SC-09 = `[]`.
- Contract validator `/tmp/work/valver.py` → **0 errors**; limit entries are finite numerics in a single unit with a valid `source_ref`.

No deliverable inside `output/submission.zip` was altered by this repair: the archive is unchanged (54,890 bytes, 5 members at root — `wire_schedule.csv`, `E-621_wire_schedule.dxf`, `calc_book.xlsx`, `design_basis.md`, `constraint_register.xlsx`), and the independent verifiers still report **ALL INDEPENDENT CHECKS PASS** and **ALL ZIP-LEVEL CHECKS PASS** (32 circuits, 6,153 ft, worst cumulative VD 4.999 %, installed cost 153,546.48 USD = material 100,923.31 + labour 52,623.17).

**Unresolved issues:** none known. The remaining note in the scan — source meaning and input extraction require independent audit — is the standard reminder that the contract's numbers are my own re-derivation from the primary records (NOAA CSV, UFC 3-501-01 3-2.7, Cascadia §4 tables, equipment schedule lug ratings, E-61x/E-618 lengths), which is documented in the ledger `/tmp/.ple_scratchpad/gates.md`.