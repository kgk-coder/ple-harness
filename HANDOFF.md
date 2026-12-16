# PLE Harness Handoff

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
