# ple-harness: Phased Engineering Studio + Adversarial QA/QC Auditor

Autonomous agent harness for **Physical-Engineering's Last Exam (PLE)**, configured for `google-cloud/gemini-4-hydrogen`.

| File | Purpose |
|---|---|
| `serve.py` | Phased Worker → Container Linter → Fresh-Context Adversarial Auditor orchestrator, streaming, retries, and context compaction |
| `tools.py` | Container tools (`bash`, paginated `read_file`, `write_file`, `edit_file`, `inspect_file`, `view_image`, `/tmp` scratchpad `save_notes`/`read_notes`, hard-gate ledger `save_gates`, and MCP discovery) |
| `linter.py` | Deterministic container deliverable checker (ZIP root/member validation, CSV/XLSX/DOCX/JSON/PDF/IFC/DXF parseability, IFC generator smoke check, and placeholder/NaN detection) |
| `ifc_geometry.py` | Shared task-container IFC world-bounds measurement for lint and inspection |
| `prompts.py` | Engineering Worker, compaction handoff, and QA/QC Auditor prompts |
| `taskbridge.py` | PLE Serve Protocol v1 WebSocket implementation |
| `requirements.txt` | Pinned `openai` and `websockets` dependencies |
| `submission.yaml` | Model declaration, build command, and server startup configuration |

## Architecture Highlights

See the [architecture write-up](./WRITEUP.md#architecture) for the workflow and its review limits.
The [low-level design diagrams](./ARCHITECTURE.md) trace a sample task through the runtime, tool calls, and QA decisions.

### 1. Engineering & Document Inspection Tools (`tools.py`)
- **`inspect_file`**: Extracts structured intelligence directly inside the task container for `.pdf` (page counts, embedded text coordinates, **PDF review annotations/markups**, and **scanned image-only page flags**), `.xlsx`/`.xls` (sheet dimensions, row previews, and formula cell counts), `.docx` (paragraphs, headings, and tables), `.dxf` (units, bounding box, layers, entity counts, and text labels), `.ifc` (schema, entity counts, and property sets), `.zip` (archive manifest), and images (dimensions, color clusters, and OCR when `tesseract` is present).
- **`view_image`**: Renders `.pdf` pages or crops `.png`/`.jpg`/`.webp` drawings (`crop=[x0, y0, x1, y1]`). On text-only models (`gpt-oss-120b`), returns deterministic coordinate/annotation/color/OCR metadata without triggering multimodal `400` errors; on vision models (`claude-opus-5-5`, `gemini-4-argon`, etc.), attaches rendered image blocks and evicts older inspected images during compaction.
- **Paginated `read_file` & Concurrent Read Execution**: Returns 1-based line numbers with `offset`/`limit` paging (auto-delegating structured/binary files to `inspect_file`), and executes consecutive read-only tool calls concurrently (`asyncio.Semaphore(6)`) while serializing file writes under a lock.
- **Persistent `/tmp` Scratchpad (`save_notes` / `read_notes`)**: Stores governing-vs-superseded document rulings, unit conversions, and deliverable checklists in `/tmp/.ple_scratchpad/notes.md` (outside deliverable paths) and re-attaches them when older conversation turns are summarized.
- **Hard-gate ledger (`save_gates`)**: The worker records each hard constraint and explicit pass/fail threshold early in `/tmp/.ple_scratchpad/gates.md` (limit, governing clause, final value, margin, status, and the independent script that verified it). The ledger is re-attached after compaction and shown in fix rounds. During candidate review, the auditor also sees it, labelled as claims to test.
- **Draft checkpoint**: On budgets of 30 minutes or more, after about 40% of the time the worker is told to write a complete draft of every deliverable (with still-missing or unchanged expected outputs listed when the output check is on).
- **Reasoning-effort recovery**: If a reply spends its whole output allowance on hidden reasoning, the allowance is raised and, if configured, `RECOVERY_REASONING_EFFORT` applies. The previous effort returns after three successful tool turns, and the switch can happen again later.
- **Shell timeouts**: A timed-out `bash` call reports its effective limit and preserves partial output. For background work, the worker is guided to check progress without blocking on long sleeps and to checkpoint feasible results before further optimization.

### 2. Deterministic Linter + Fresh-Context Adversarial Auditor (`linter.py`, `serve.py`)
- For eligible substantive runs with sufficient time, `linter.py` checks deliverable presence, structure, parseability, and fatal placeholders. Missing required files trigger repair; optional files and default previews do not trigger output reminders. Ratio warnings apply to recognizable demand/capacity fields and matching result fields. If no PDF reader is available, PDF framing can be checked but page count and parseability are unverified.
- When the task explicitly requests a self-contained Python script that writes an IFC to `sys.argv[1]`, the linter runs it in a fresh temporary directory inside the task container, opens the new IFC with `ifcopenshell`, and checks the explicitly requested schema. The 30-second smoke timeout leaves verification incomplete, not a task-runtime failure. Unusual placement spans alone are advisory. If a short-span cluster also yields overlapping world bounds for a pair of substantial elements of the same IFC class, lint returns `[REVIEW]` with measured bounds. This requests source verification, not an automatic failure or rescale.
- When placements look sane, the linter also measures world bounds of every IFC element (up to 3,000, in a 15-second subprocess) and lists pairs whose bounds overlap by more than 1 micrometre, smallest first. Aggregate parts and door/window fillers of their hosts are excused. Exact box-box pairs are reported as penetrations; other pairs only as bounding-box overlaps. If the brief mentions clashes or collisions this is `[REVIEW]`, otherwise `[WARN]`. It does not excuse plenum penetrations a task's own checker may allow, so a legitimate riser through an access floor can still be listed.
- `inspect_file` accepts `ifc_elements` with two exact names or GlobalIds. It reports world-space sizes, centre deltas, and signed axis overlaps in metres from IfcOpenShell. Bounds that just touch are not proof of penetration; overlapping bounds for irregular shapes require a solid check against the task tolerance.
- Final lint can request one more follow-up for `[FAIL]`, `[REVIEW]`, or `[UNVERIFIED]`. The harness rechecks once and reports pending reviews, known failures, or incomplete checks in the final summary if they cannot be cleared.
- Next, a **Fresh-Context Adversarial Auditor** builds a checklist from primary source records before seeing the worker's summary, gate ledger, or verification contract. Only after that checklist is fixed does candidate review expose those worker claims and independently reconcile them with primary records and actual deliverables/MCP records. Every check needs a status and candidate evidence location; a bare `PASS`, missing checks, or unresolved findings cannot pass the audit. Findings and lint `[FAIL]`, `[REVIEW]`, and `[UNVERIFIED]` items go back to the worker for up to `MAX_AUDIT_ROUNDS` rounds. Direct file-editing tools are disabled, while read-only use of shell and MCP tools relies on the auditor prompt.
- The linter and output reminder share expected-path detection, including relative paths under an explicitly declared working directory. The auditor uses those paths first and falls back to paths in the candidate summary. When there are recognizable paths, an audit PASS requires a successful explicit file-inspection call on at least one of them. This is a minimum safeguard, not proof that every deliverable was fully reviewed.
- Each audit phase accepts a single JSON response, optionally fenced or on a separate line from surrounding prose. After tool use, a missing or malformed checklist gets one tool-free conclusion attempt if there is time. Source checks are sorted hard gates first, and candidate reviews are concluded in batches of eight check IDs: the first batch ends the tool investigation and later batches are tool-free, each with one retry. Results from all batches are merged; checks that no batch covered go back to the worker as unreviewed, not passed.
- If a candidate-review batch still has an empty or truncated response after its retry, it is split once into two smaller tool-free batches when time permits. This can add model calls; any checks still missing remain unreviewed.
- The worker is prompted to verify each gate with a separate script that reopens the exported file with a standard reader and does not reuse the builder's code, transforms, or unit helpers. The auditor treats verification that reuses builder code as not independent. The worker and auditor check the governing statistical definitions and prioritize explicit pass/fail thresholds, including those that gate objective credit.
- Where applicable, worker and auditor checks also reconcile revised totals and downstream rounding, re-derive governing scenarios, check service access separately from clashes, reconcile specification clauses with their register and references, and trace readiness decisions through their prerequisites and tracking records.
- Acceptance checks match evidence and limits to the actual case and distinguish unresolved inputs from verified results. Schedule checks recompute overlapping demand over the governing intervals and recheck equipment when the active configuration changes.
- The runtime linter checks explicit same-unit `demand`/`capacity` and `actual`/`minimum`/`maximum` records in JSON, CSV, fenced Markdown JSON, and inspected ZIP members. Violations produce `[REVIEW]` evidence even if the record says PASS; invalid numeric fields produce `[UNVERIFIED]`. This checks declared numbers, not source applicability, derived calculations, or unstructured prose.
- An optional `ple_check: "numeric_equality"` record, including in a scratchpad `checks` entry, compares finite `actual` and `expected` values in a shared `unit` against a nonnegative absolute `tolerance`. Mismatches are `[REVIEW]`; missing or invalid fields are `[UNVERIFIED]`. The check does not read the cited source or output values itself, establish their provenance, or prove completeness; independently extract and verify them.
- `/tmp/.ple_scratchpad/verification.json` version 2 records stable requirement and finding IDs, a top-level source registry (referenced by ID), applicability claims, prerequisites, affected outputs, stage/scenario calculations, explicit same-unit limits, and closure evidence. The runtime linter checks schema, registered source-file existence, missing or removed IDs across repair rounds, dangling/circular prerequisites, unsupported closures, declared limit violations, and simple arithmetic. The auditor independently checks source meaning, completeness, applicability, extracted inputs, operating-state transitions, and affected-output consistency. It does not execute arbitrary formulas or infer unit conversions. The contract is task scratchpad data, never a submission deliverable.
- Source `applies_to` accepts either a nonempty string or a nonempty list of strings; invalid source metadata is reported by field. Source-file existence and declared applicability do not prove source meaning.
- For readiness and compliance decisions, the worker records supported, contradicted, and unverified conditions in its scratchpad. The auditor generates its source checklist before seeing that contract, then inspects it as claims during candidate review. Even a complete audit checklist does not guarantee that the model found every issue or interpreted every rule correctly.

## Configuring the model

```yaml
model_api: google-cloud/gemini-4-hydrogen
```

A `google-cloud/<id>` entry contains no API key; the harness reads the key from
environment variables. To switch models, set `model_api` to another
`google-cloud/<id>` model. For a local run on your own OpenAI key, set
`model_api: openai/<model>` and put `OPENAI_API_KEY` in your environment or
`--env-file`; such an entry is not accepted for submission
([PLE model docs](https://github.com/google-research/ple/blob/main/docs/models.md#your-own-model-local-runs-only)).

Optional settings under `env:` in `submission.yaml`:

| Variable | Default | Description |
|---|---|---|
| `MAX_OUTPUT_TOKENS` | `32000` | Max completion tokens per call (lowered automatically if the endpoint enforces a smaller cap). For GPT 6 Astra in a local run, whose reasoning counts toward it, set its maximum, `128000` |
| `COMPACT_AT_TOKENS` | `90000` in this entry | Prompt token threshold for context compaction, kept the same as the local Gemini baseline. If unset, the harness selects a default by model family. |
| `REASONING_EFFORT` | the model's highest | Reasoning level sent with each call: `max` for Claude, GLM, GPT-6 and DeepSeek-V4, `high` for the others |
| `OUTPUT_TOKEN_PARAMETER` | `max_completion_tokens` | Request field for the output cap; set `max_tokens` for endpoints that only accept that name |
| `MAX_STREAM_RETRIES` | unset (full retry schedule) | Max retries of a dropped or unfinished stream within one model call |
| `STREAM_FAILURE_RECOVERIES` | `0` | Times the worker continues with a short "resume" prompt after a model call fails on a dropped stream, instead of stopping |
| `MODEL_STREAM_IDLE_TIMEOUT_SEC` | `0` (off) | Cuts a chat-completions call that sends no response or stream chunk for this many seconds, and retries it as a dropped stream. It does not limit a call's total length. Set it above the longest silence a working call can have; if the provider does not stream reasoning, that includes the whole reasoning phase. |
| `MAX_RECOVERY_OUTPUT_TOKENS` | `0` (off) | When a reply spends its whole output cap on hidden reasoning, double the cap up to this value and resume |
| `RECOVERY_REASONING_EFFORT` | unset | Reasoning level to switch to during that recovery (for example `low`) |

For a **local-only** Groq test, set `GROQ_LOCAL_MODE: "1"` in the local
entry's `env`, along with a lower `MAX_OUTPUT_TOKENS` (for example `2048`)
and `COMPACT_AT_TOKENS` (for example `5500`). If Groq rejects a call to an
unavailable tool, attempts a tool call when tools are disabled, or cannot parse
model output, the harness gives corrective guidance and retries at most twice
per model call. HTTP 429 responses use the standard retry schedule; the
harness does not apply Groq-specific rate-limit or TPM recovery. Repeated
failures still stop the call. A local `openai-compatible` model declaration is
not a competition submission configuration.
Chat Completions requests without tools omit both `tools` and `tool_choice`,
including context summaries and forced audit conclusions. If a context
summary is rejected, the harness logs it and keeps the unsummarized history
rather than aborting the task.

## Debugging on your host

To run `serve.py` directly on your host outside Docker:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
MODEL_BASE_URL=http://localhost:4000/v1 MODEL_API_KEY=$MODEL_PROXY_KEY MODEL_NAME=gemini-4-hydrogen PORT=8765 \
    .venv/bin/python serve.py
```

Then connect `eval/run.py` to it from the competition repository:

```bash
uv run python eval/run.py --url ws://127.0.0.1:8765 --name custom-openai --tasks data-center-site-model
```
