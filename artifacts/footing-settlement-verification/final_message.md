Item 051 is worked through and the verification memorandum is issued.

## Deliverable

**`/filesystem/Thelbridge_Verification_Memo_Item051_BlockC.docx`** — Rahul Nimkar, Geotechnical Reviewer → Adrian Vance, Project Engineer, cc Rachel Marlbeck; dated 07/20/2026; on the project memorandum form (Sections 1 PURPOSE, 2 DOCUMENTS REVIEWED, 3 BASIS OF REVIEW, 4 FINDINGS, 5 CONCLUSION AND RECOMMENDATION, signature block; 17 pp, 11 tables).

Supporting record: `/filesystem/_working/` — `item051_calc_v2.py` / `item051_calc_out.json` (single calculation source), `verify_item051.py` (independent re-derivation from the primary PDF/XLSX records and reopening of the exported .docx — **24/24 PASS, OVERALL PASS**), `check_memo_numbers.py` (second reader check, **5/5 verified**), `verify_item051_result.json`, `numcheck.json`. Hard-gate ledger and contract held in `/tmp/.ple_scratchpad/`.

## Governing basis

- **Spec 31 20 00 Rev. 3 (03/06/2026) Art. 3.6.A/B/C** — total ≤ 1.0 in, differential ≤ 0.5 in over 30 ft; Art. 3.6.B notice-and-hold on further load. Scope confirmed at §1.1.A.1 (footings in scope), no exception for Block C. Rev. 1/Rev. 2 set aside.
- **CB-DBM-001 Rev. 2 §7.3** adopts the Art. 3.6 criteria; controls interpretation over subordinate documents.
- **GIR KGI-2024-0417 Rev. 2 §8.1/§9.1, Table 5-1** (Cc 0.28, e0 0.92, σ′0 1,850 psf, H 18 ft) and **Vantree VMT-2025-0109-CON** (cv 4.4×10⁻⁴ cm²/s, Hdr 9 ft, double drainage).
- **CB-GEO-007 Rev. 0** (SEOR Calloway Braddock) Sheets 2–5; **SM-BLKC-2026-Rev14** (12 MPs, 15 rounds, 12/12/2025–06/26/2026); S-101/S-201 Rev. 4; Register; MPR No. 14; Submittal 31-BM-B; directives of 07/06 and 07/14/2026.

## Findings (with the working)

- **Predicted total settlement at design load: 6.32 in** = clay consolidation **5.42 in** (2.625 × log₁₀(2,750/1,850) = 0.17216 × 12 ft) + immediate **0.90 in** (CB-GEO-007 Sheet 3) → **632 % of the 1.0 in limit**; the clay component alone is 542 %. The governing 6.32 in fails whether or not the immediate component is counted.
- **Method gap:** Sheet 4 of CB-GEO-007 is blank — the consolidation analysis required by GIR §8.1/§9.1 was never performed; Sheet 3's "0.2 in maximum differential" is a 35.8 ft diagonal spread, not the 30 ft gauge.
- **Predicted differential:** 0.97 in over 24 ft between adjacent footings (194 % of 0.5 in); 1.05 in on a 30 ft gauge (210 %).
- **Monitored to 06/26/2026 (15 rounds):** 0.61 in at MP-7 (61 % of 1.0 in); worst 30 ft gauge 0.278 in (56 % of 0.5 in); widest spread 0.30 in; 14-day increments rising 0.03 → 0.07 in (rate 0.0021 → 0.0050 in/day) — approaching tolerance.
- **Rate-of-consolidation check:** T_v 0.099, U 35.5 % at 196 d; t₅₀ 390 d, t₉₀ 1,679 d (4.6 yr) — the long-term value governs, not the Sheet 3 t = 0.1 yr elastic factor.
- **Sensitivities (all still FAIL):** σ′0 1,685 psf → 5.86 in; 1,810 psf → 5.52 in; S-201 Detail 3 geometry (7′-6″ sq, El. 746.0) → 3.27 in total; per-footing 2:1 range 4.00–5.17 in.
- **Open conflicts:** footing geometry/underside elevation not reconciled (CB-GEO-007 El. 740.5 / 8.5–10.5 ft vs S-201 Detail 3 El. 746.0 / 7′-6″); CB-GEO-007 cites S-101 Rev. 2; the 1,685 psf σ′0 recomputation vs the record's 1,850 psf is unexplained; no Block C subgrade observation on file (KGI-FO-2026-0528 covers Blocks A and B only).

## Disposition

**NOT VERIFIED — Item 051 remains OPEN.** Item 051 is *not* a listed condition of the 07/22/2026 Level-3 release (Items 052, 053, 057 with 050, 055), but Spec 31 20 00 Art. 3.6.B is triggered independently: written SEOR notification and no additional load on the Block C foundation system until the SEOR's written disposition.

Required before closure: **(1)** SEOR (Gregory Nash PE, Calloway Braddock) — CB-GEO-007 Rev. 1 completing Sheet 4 per GIR §8.1 (per-footing Δσ, Sc, total, differential on the 30 ft gauge, Art. 3.6 criteria), reconciled to S-201 Rev. 4/as-builts, with a sealed written disposition under Art. 3.6.B (basis of acceptance or remedial scheme per GIR §9.1); **(2)** Contractor (Steven Kendrow / Marcus Whitfield, Rowan Bay) — hold on additional load, continued 14-day monitoring, Rounds 16 onward and immediate written notice as tolerance is approached.

The verification contract was hardened this turn (S-17 added for the exported memo; each numeric-equality check now carries path/location/scope/applies_to/applicability at both check level and in its `source` object with `source_refs`), and the deliverable was re-verified unchanged after that edit.

**Automated verification unresolved:** [REVIEW] verification contract:R-1: requirement status is contradicted
[REVIEW] verification contract:R-2: requirement status is contradicted
[REVIEW] verification contract:R-5: requirement status is contradicted
[REVIEW] verification contract:P-1: prerequisite status is open
[REVIEW] verification contract:P-2: prerequisite status is open
[REVIEW] verification contract:P-3: prerequisite status is open
[REVIEW] verification contract:P-4: prerequisite status is open
[REVIEW] verification contract:P-5: prerequisite status is open
[REVIEW] verification contract:P-6: prerequisite status is open
[REVIEW] verification contract:P-7: prerequisite status is open
[REVIEW] verification contract:F-1: finding remains contradicted / open
[REVIEW] verification contract:F-2: finding remains contradicted / open
[REVIEW] verification contract:F-4: finding remains contradicted / open
[REVIEW] verification contract:F-5: finding remains conflicting / open
[REVIEW] verification contract:F-6: finding remains supported / open
[REVIEW] verification contract:F-7: finding remains supported / open
[REVIEW] verification contract:F-8: finding remains conflicting / open
[REVIEW] verification contract:F-9: finding remains missing / open
[REVIEW] verification contract:F-10: finding remains conflicting / open
[REVIEW] verification contract:SC-1:limit 1: NUMERIC LIMIT - demand=6.323 in violates capacity=1 in; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:SC-2:limit 1: NUMERIC LIMIT - demand=5.17 in violates capacity=1 in; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:SC-3:limit 1: NUMERIC LIMIT - demand=3.27 in violates capacity=1 in; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:SC-4:limit 1: NUMERIC LIMIT - demand=5.855 in violates capacity=1 in; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:SC-5:limit 1: NUMERIC LIMIT - demand=5.52 in violates capacity=1 in; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:SC-8:limit 1: NUMERIC LIMIT - demand=1.048 in violates capacity=0.5 in; verify the source-backed limit and correct the design or report the failure
[REVIEW] verification contract:P-2: prerequisite 'P-1' is not closed
[UNVERIFIED] verification contract:R-3: requirement status is unverified
[UNVERIFIED] verification contract:R-4: requirement status is unverified
[UNVERIFIED] verification contract:R-6: requirement status is unverified
[UNVERIFIED] verification contract:NC-1: source needs path, location, scope and applies_to
[UNVERIFIED] verification contract:NC-2: source needs path, location, scope and applies_to
[UNVERIFIED] verification contract:NC-3: source needs path, location, scope and applies_to
[UNVERIFIED] verification contract:NC-4: source needs path, location, scope and applies_to
[UNVERIFIED] verification contract:NC-5: source needs path, location, scope and applies_to
Previous findings not confirmed fixed:
[REVIEW] verification contract:R-3: requirement status is contradicted
[REVIEW] verification contract:F-5: finding remains supported / open
[REVIEW] verification contract:F-8: finding remains supported / open
[REVIEW] verification contract:P-1: prerequisite 'P-5' is not closed