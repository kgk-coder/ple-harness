Corrected the verification contract's dangling dependency references in `/tmp/.ple_scratchpad/verification.json`:

- `PRE-01.depends_on` and `PRE-02.depends_on` no longer point to `REQ-07`/`REQ-08` as if they were prerequisite IDs; both are now `[]` (their governing requirements remain linked through `requirement_id`). JSON re-validated.
- The two prerequisites (`PRE-01`, `PRE-02`) and two findings (`F-07`, `F-08`) remain **open** deliberately: they record unresolved external conditions with no fresh evidence available — County acceptance/pricing for the nine Type G inlets, and the missing Addendum No. 1 11.05/11.06 written Department agreement and 11.06 professional services agreements. Closing them without that evidence would misstate the record; they are reported in the memo with owner and required action.
- The memo deliverable was not changed; `/tmp/verify_memo.py` remains 65/65 PASS on the reopened DOCX. No `[FAIL]` items remain.

**Automated verification unresolved:** [REVIEW] verification contract:PRE-01: prerequisite status is open
[REVIEW] verification contract:PRE-02: prerequisite status is open
[REVIEW] verification contract:F-07: finding remains missing / open
[REVIEW] verification contract:F-08: finding remains missing / open