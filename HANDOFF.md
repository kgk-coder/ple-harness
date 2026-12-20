# PLE Harness Handoff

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

- `serve.py` incorporates the Windows Groq compatibility edits and an
  opt-in recovery path for Groq's request-too-large TPM 413: it lowers the
  completion limit, then tries to compact conversation history. It reports
  failure if it cannot reduce the request. This does not guarantee requests
  fit, prevent ordinary rate limits, or fix the judge.
- `tests/test_groq.py` contains six mock-only tests. They passed on both Mac
  and WSL; `kit validate` also passed on the Mac. No successful real Groq
  evaluation has yet verified the new recovery logic. The 5500/2048 limits
  apply to the harness, not necessarily to judge requests.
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
