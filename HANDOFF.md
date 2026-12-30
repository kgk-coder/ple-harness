# PLE Harness Handoff

## Pending follow-up — 2026-12-27

The user stopped the evaluation and asked to apply general harness fixes. Do
not restart evaluations on their behalf. The current local development
setup uses DeepSeek as worker and Qwen as judge; `submission.yaml` is temporary.
Do not inspect graders or hidden reference files. Preserve uncommitted changes
and add focused tests for verified fixes.

- [x] Accept one unambiguous auditor JSON document, retain schema checks, and
  allow one tool-free conclusion attempt for missing/invalid output after tool
  use. This addresses a failure mode; the exact prior replies were not verified.
- [x] Both QA rounds for data-hall routing offset and heat rejection built
  source checklists but failed to complete their candidate reviews. The
  harness now limits the tool-free recovery for large reviews to six checks,
  hard gates first, and passes unreviewed source checks back to the worker.
  Worker and auditor prompts distinguish export measurements from builder
  self-checks and require checking the applicable statistic and explicit gates.
- [ ] Validate the focused audit recovery and export checks on a future live
  run. Previous scores do not measure these changes.
- [x] Improve timeout feedback and long-job polling guidance. On the
  heat-rejection task the worker ran `sleep 200; tail ...` with the default
  120-second command timeout, so the tail could not run. Do not treat every
  long gap as a proven timeout.
- [x] Resource-aware parallelism: at task start `tools.detect_resources` reads
  the container's processor count and cgroup v1/v2 CPU quota and memory limit,
  and the worker's system message states the usable CPUs, a matching
  process-pool size, the memory limit, and `OMP_NUM_THREADS`. Nothing is
  hardcoded, and no hint is given if the probe fails. Unit-tested with the
  values observed in the heat-rejection container; not yet confirmed in a live
  task, and no speedup has been measured yet.
- [x] Fix the pilot's output-path mismatch: the linter now shares the guard's
  expected-path detection, and that detection scans past the first paragraph.
  The auditor also prefers expected paths to those in the worker summary.
- [x] Recovery reasoning effort now reverts after three successful tool turns
  and can switch again if a later reply exhausts the allowance at the cap.
- [x] Harness hardening (2026-12-27): batched candidate-review conclusions
  (eight IDs per batch, merged); `save_gates` hard-gate ledger re-attached after
  compaction and shown in fix rounds and to the reviewer; guidance for
  independent verification scripts; PDF and IFC placement-span lint checks; one
  final lint pass after the last audit round; draft checkpoint at about 40% of
  the time budget; consolidated worker prompt. Unit-tested only; validate on a
  live run (look for `auditor candidate batch`, `draft checkpoint`,
  `final lint summary`, and `save_gates` calls in the harness log).
- [x] IFC unit regression (2026-12-27): the data-hall rerun still scored zero;
  its IFC linter reported a 27.5-project-unit span as 0.0275 m but did not warn
  because the old heuristic treated raw coordinates as a second possible metre
  interpretation. The linter warns on a declared-unit span below 0.5 m or a
  tight cluster hidden by outlier placements. Span warnings are advisory;
  compare with a known source dimension before changing placement. The
  generator smoke check enforces the requested schema on the fresh output.
  Worker and auditor prompts require checking IFC raw placements, declared-unit
  coordinates, a known source location, and the downstream-consumer convention.
  Regression tested with the observed 27.5 units / 0.001 m-per-unit case.
  Re-run locally; the previous zero-score run is unchanged.
- [x] Opt-in `MODEL_STREAM_IDLE_TIMEOUT_SEC` (default 0, off): cuts a
  chat-completions call that sends no response headers or chunk for that long and
  retries it like a dropped stream; the total length of a call is not limited. The
  temporary DeepSeek config sets 180 s: the longest healthy pilot call took 87 s in
  total, while two dead calls sent almost nothing for 511 s and 796 s. It is not
  yet confirmed whether the Ford gateway streams DeepSeek reasoning. Watch for
  `no data from the model` in the logs, and raise the value if healthy calls are
  cut.
- [ ] After the run ends, check automatic regrades, scores, auditor logs, and
  artifact provenance. The initial `eor-review-corrections` judge failed to
  parse, so its partial metrics are not a final score. Freeze code before a
  consistent final evaluation; restore the intended submission model and
  validate against current competition rules.

Run: `/Volumes/PLETasks/run-20261226-183352-deepseek-gates7`.
Pilot: `/Volumes/PLETasks/run-20261226-163812-pilot-lv-cable-sizing`.
Additional local notes: `../HARNESS_TODO.md` (outside this Git repository).

## Latest session update — 2026-12-18

This update supersedes the older snapshot below. The user wants to run
evaluations themselves on the Windows/WSL machine. Do not start evaluations,
task containers, or modify their existing files without asking. Local mock
tests are acceptable. Never display or commit API keys.

### Repositories and configuration

- Mac: `/Users/kganes43/google_ple/ple-harness` declared
  `google-cloud/gpt-oss-120b` at commit `8d18aec`. See the current
  [submission.yaml](./submission.yaml) for the competition model.
- Windows `D:\ple-harness`: a separate clean checkout last observed at
  `8d18aec`; its competition configuration is unchanged.
- Windows `D:\google_ple_exam\ple-harness`: a separate, dirty checkout last
  observed at `c25ce5b`; it has the same updated harness source copied over
  SSH, plus existing uncommitted local Groq settings and artifacts. Do not
  overwrite, reset, or blindly pull over these changes. Both Windows
  checkouts reported `kgk-coder/ple-harness` as their Git origin.
- The Groq checkout declares `openai-compatible/openai/gpt-oss-120b` at
  Groq. Its local-only settings include `GROQ_LOCAL_MODE=1`,
  `MAX_OUTPUT_TOKENS=2048`, and `COMPACT_AT_TOKENS=5500`.
  The private env file is `/mnt/d/google_ple_exam/.groq-kit.env` in WSL.
  Its `JUDGE_MODEL` is `qwen/qwen3.8-27b`; with no explicit judge endpoint
  or proxy override, the evaluator falls back to the harness's Groq endpoint
  and model key. This resolution was tested locally without an API call.
  Check for inherited shell overrides if the resolved judge differs.
- The env file also retains an **inactive** `OPENROUTER_API_KEY`. A malformed
  earlier judge setting placed that key in three local verifier logs for run
  `ple-harness-20261217-190650`. The user said those files remain on that
  computer and will clear them later; leave them untouched. The key should be
  rotated. Never copy those logs or the env file into the repository.

### Harness changes and validation

- `serve.py` retains the Windows Groq compatibility edits. Groq-specific
  handling for TPM 413 errors and retry-delay hints has been removed; generic
  transient-error retries remain in place.
- `tests/test_groq.py` contains mock-only compatibility and regression tests;
  they passed on both Mac and WSL. `kit validate` also passed on the Mac. No
  successful real Groq evaluation has verified the compatibility edits. The
  5500/2048 settings apply to the harness, not necessarily to judge requests.
- The original auditor is not technically read-only: `bash` and task MCP tools
  can mutate state. Vision image transport, linter heuristics and error paths
  also need targeted verification before claiming production readiness.

### Latest observed runs

The WSL evaluation runner is `/home/kg/ple-official-linux/eval/run.py`.
All runs inspected targeted only `backfeed-energization-reply`, not the full
dev set. The latest run observed, `ple-harness-20261217-190650`, had no final
`results.json` and no active evaluator when checked:

- The harness reached Groq but stopped when the model attempted to call an
  unavailable `ls` tool (`StreamBadRequest`, `NonZeroAgentExitCodeError`).
- The judge failed because its OpenRouter URL and other settings were
  accidentally combined on one line. The private config has since been
  switched to Groq Qwen, but that judge has not been tested end-to-end.
- Earlier run `ple-harness-20261217-182331` failed the harness with HTTP 401:
  the Groq key had embedded whitespace, subsequently removed. The judge
  separately returned HTTP 403 with error 1010. Cloudflare documents 1010 as
  a client-signature block, but the exact cause here was not established.
- Disk D: had approximately 19 GB free when last checked; verify before builds.
  The user starts any future evaluation; use `--no-export` for experiments
  when existing artifacts must remain untouched. Local Groq runs and their
  scores are not proof of submission readiness.

### Competition and fair-play caution

The submitted harness must use an allowed `google-cloud/<id>` model, and
submitted artifacts must be exported by the evaluator from the submitted
harness and declared model. A local Qwen judge is permitted for development,
but official judging differs. Refer to the current official rules and artifact
documentation rather than assuming old scores or local-only Groq artifacts
are valid for submission.

During the 403 investigation, the previous assistant inspected part of a dev
grader script. The rules prohibit inspecting grading scripts; the user was
informed and should seek organizer guidance on the implications. Do not inspect
grading scripts, reference files, or test-task materials, or use their content
to modify the harness.

The older analysis and progress documents contain overconfident generalizations
about task scoring and capabilities. Treat those claims as unverified, not as
rules applying to every task.

### Next steps

1. Let the user decide when to run the next local experiment. Check the
   resulting `results.json` and redacted runtime logs, not grader scripts.
2. Investigate generic handling of model calls to unavailable tools, with
   focused mock tests and no task-specific branching, if the user requests it.
3. If Qwen judging still fails, diagnose its reported error; switching models
   does not establish that the earlier 403 is resolved. Respect the user's
   decision about API costs and providers.
4. For final artifacts, restore the allowed competition model configuration
   and follow the current official evaluation and artifact instructions.

---

## Older snapshot (historical; superseded by the update above)

## Repository and working copies

This repository is `D:\ple-harness` (`https://github.com/kgk-coder/ple-harness.git`). It is a separate clone from `D:\google_ple_exam\ple-harness`; do not assume uncommitted edits or files in one clone exist in the other.

## Current state in this repository

- Current `HEAD` observed: `c25ce5ba33b3aae6a19b6f2057a527f706fa9216`.
- This clone's `submission.yaml` still selects `google-cloud/gpt-oss-120b`.
- The Groq compatibility edits were made in the other clone at `D:\google_ple_exam\ple-harness` and are uncommitted there; they are not present here unless manually ported.
- No credentials should be committed. For local eval, provide a private env file with `MODEL_API_KEY` for the model and, if using a separate judge, `JUDGE_BASE_URL`, `JUDGE_API_KEY`, and `JUDGE_MODEL`.

## Work completed in the other clone

- Switched its `submission.yaml` to `openai-compatible/openai/gpt-oss-120b` with `https://api.groq.com/openai/v1`.
- Set `REASONING_EFFORT: "medium"`.
- Updated its `serve.py` Groq request path to send `temperature=1`, `top_p=1`, `stop=None`, streaming and `max_completion_tokens`; it filters `channel` and `reasoning_content` from assistant history.
- Created a private `.groq-kit.env` outside the repository's tracked source, mapping `GROQ_API_KEY` to `MODEL_API_KEY` and configuring OpenRouter GPT-OSS as the separate judge.

## Evaluation history and findings

Task used: `backfeed-energization-reply`.

- Earlier OpenRouter-based harness attempt reached the task but returned HTTP 402 due to the OpenRouter in-flight credit budget; no deliverable was saved successfully.
- First Groq run used the wrong env file and returned HTTP 401 invalid API key.
- Subsequent Groq attempts exposed unsupported assistant history fields (`channel`, then `reasoning_content`); those were filtered in the other clone's code.
- Grading through Groq returned HTTP 403 Cloudflare error 1010 on all three grader attempts. A separate judge endpoint was then added to `.groq-kit.env` using OpenRouter GPT-OSS; this needs a fresh run to verify.
- One attempt also timed out during the task Docker environment build after 3600 seconds. A manual diagnostic image build later completed successfully.

## Suggested next steps

1. Decide which clone is canonical. If this `D:\ple-harness` clone is the one to continue with, port the Groq `submission.yaml` and `serve.py` edits from the other clone.
2. Recreate private API env files on the machine being used; never copy credentials into Git.
3. Run only `backfeed-energization-reply` first and confirm both the harness call and separate judge call succeed.
4. Inspect the newest `results.json`, the trial `agent/serve.log`, and the verifier `grade.log` before running more tasks.
5. Once the harness and artifacts are final, regenerate artifacts with the official evaluator and commit the intended submission state.
