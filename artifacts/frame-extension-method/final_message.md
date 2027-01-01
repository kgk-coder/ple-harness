## QA/QC response — all spot-checked hard gates now enumerated over the full 42-lift set

I wrote a new independent reader, `work/fullset.py` (opens only `output/` + corpus, imports no builder module), that recomputes **every field the review spot-checked on L2-Z-A-N for all 42 zone-lifts**. It was run on the working tree and on the extracted `submission.zip` (`/tmp/ztest`): **FAILURES 0** in both places, alongside `work/verify.py` and `work/audit.py` (0 failures each).

### Resolutions of the flagged QA items

| QA item | result over 42/42 lifts |
|---|---|
| **R09 duty class / MIL** | 18 light / 6 medium / 18 heavy, derived from `slab_schedule.placement_method` + `existing_occupation`; `maximum_intended_load_lb` exact 750 / 1000 / 1750 on every row; `duty_class` matches the derived class |
| **R10 4× load + planking + legs** | planks_per_bay = ⌈4×MIL/1500⌉ = 2 / 3 / 5; platform_capacity = 3000 / 4500 / 7500 lb ≥ 4×MIL. **The reviewer's risk is confirmed absent:** SF-3 (legs 6000 lb) is used only on the 18 light (3000 lb) and 6 medium (4000 lb) lifts; **all 18 heavy lifts are on SF-5** (10 000 lb vs 7000 lb required). No heavy lift uses SF-3. Added as an explicit check in `fullset.py` |
| **R11 geometry / edge protection** | min platform width 19.0 in ≥ 18; gap 12.0 in ≤ 14 on all 42 → `front_edge_guardrail` = no on all 42; guardrail 42.0 in ∈ [38,45]; guardrails = (bays+2)×platform_levels |
| **R12 height/base + ties** | every tie elevation sits on a 6.5 ft frame member; first tie within 4:1 height (+½ lift); repeats ≤ 20 ft (SF-3) / 26 ft (SF-5); top tie within 4:1 of the top; tie columns ≥ ⌈face/30⌉+1 |
| **R13 bearing pressure** | reproduced to 0.1 psf on all 42 (max 237.1 vs 2000 psf); the derivation basis is labelled an assumption in `method_note.md` §3 because the catalogues ship no mud-sill section |
| **item 38 price composition** | reconciled for all 42: scaffold = frames×frame rate + planks×1 + guardrail bays×1 + ties×2 (L2-Z-A-N: 48 + 9 + 5 + 4 = **66 units**, the value queried); tw = 23 619 (14 055 shoring + 2 448 reshoring + 270 bracing + 6 846 scaffold); price = 23 619 + 4 × 4 197 = **40 407 units** |
| **item 39 CFR paragraph numbers** | `1926.250(b)(1)` is one paragraph carrying both the 6 ft hoistway/opening and the 10 ft exterior-wall rule, so both register rows cite it correctly; `1926.1408` has Option (3) at **(a)(2)(iii)** (Table A) and the elevated warning line/barricade at **(b)(3)** — both cited rows exist verbatim in the shipped text; `1926.450` is cited only for the definition TWP-09 cl. 2.2 adopts |
| shoring / reshore / bracing | grid inside the 5 catalogued options; design load per post = design psf × grid² exactly; ≤ post rating; posts = ⌈area/grid²⌉; reshore = ⌈area/64⌉, install = strike start, remove = pour finish + 28; bracing demand = max(12 psf×wind, 0.02×design load×area), bays = ⌈demand/4000⌉, capacity ≥ demand |

### Deliverable changes this pass
- `method_note.md` §3.2 added (now **4 201 words**): cost build-up per clause 10.1–10.2 with the package figures (tw 23 619, programme element 16 788, price 40 407, mean 962, range 437–1581), and the **frame-leg capacity rule** that excludes SF-3 from heavy duty.
- `work/fullset.py` added; `work/audit.py`, `work/verify.py`, `work/export.py` re-run; `/tmp/.ple_scratchpad/gates.md` and `verification.json` updated (new R-LEG, R-PRICE, closed finding F-QA-FULLSET, numeric check on the price total).

### Final state
`output/submission.zip` — **24 270 B, 6 members at archive root**, byte-identical to the loose files (`/tmp/ztest` cmp). Governing basis unchanged: TWP-09 rev C + the five adopted 29 CFR rules. Key values unchanged: makespan **208 d** (≤250), peak crane **9.60 h/day** (≤10), **7 gangs** (≤8), yard **3595.1 sf** of 3600 (half-open reading 3593.3 sf), scaffold face **114.03 ft** of 120 (half-open 105.0 ft), laydown **16 of 16**, stair cores shored **1 of 1**, max shore post **5961.6 lb** on SP-16 (6000 lb rating), max h/b **17.36**, max bearing **237.1 psf**, crane radii **43.12–82.27 ft** inside the charted range, register **113 rows**, price **40 407 units**. No unresolved defects remain; the only assumption carried is the mud-sill bearing footprint, stated as such in the note.