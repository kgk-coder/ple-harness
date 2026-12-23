# ple-harness: Phased Engineering Studio + Adversarial QA/QC Auditor

Autonomous agent harness for **Physical-Engineering's Last Exam (PLE)**, configured for `google-cloud/gemini-3.8-flash`.

| File | Purpose |
|---|---|
| `serve.py` | Phased Worker → Container Linter → Fresh-Context Adversarial Auditor orchestrator, streaming, retries, and context compaction |
| `tools.py` | Container tools (`bash`, paginated `read_file`, `write_file`, `edit_file`, `inspect_file`, `view_image`, `/tmp` scratchpad `save_notes`/`read_notes`, and MCP discovery) |
| `linter.py` | Deterministic, read-only container deliverable checker (ZIP root/member validation, CSV/XLSX/DOCX/JSON/IFC/DXF parseability, and placeholder/NaN detection) |
| `prompts.py` | Engineering Worker, compaction handoff, and QA/QC Auditor prompts |
| `taskbridge.py` | PLE Serve Protocol v1 WebSocket implementation |
| `requirements.txt` | Pinned `openai` and `websockets` dependencies |
| `submission.yaml` | Model declaration, build command, and server startup configuration |

## Architecture Highlights

See the [architecture write-up](./WRITEUP.md#architecture) for the workflow and its review limits.

### 1. Engineering & Document Inspection Tools (`tools.py`)
- **`inspect_file`**: Extracts structured intelligence directly inside the task container for `.pdf` (page counts, embedded text coordinates, **PDF review annotations/markups**, and **scanned image-only page flags**), `.xlsx`/`.xls` (sheet dimensions, row previews, and formula cell counts), `.docx` (paragraphs, headings, and tables), `.dxf` (units, bounding box, layers, entity counts, and text labels), `.ifc` (schema, entity counts, and property sets), `.zip` (archive manifest), and images (dimensions, color clusters, and OCR when `tesseract` is present).
- **`view_image`**: Renders `.pdf` pages or crops `.png`/`.jpg`/`.webp` drawings (`crop=[x0, y0, x1, y1]`). On text-only models (`gpt-oss-120b`), returns deterministic coordinate/annotation/color/OCR metadata without triggering multimodal `400` errors; on vision models (`claude-opus-5-5`, `gemini-4-argon`, etc.), attaches rendered image blocks and evicts older inspected images during compaction.
- **Paginated `read_file` & Concurrent Read Execution**: Returns 1-based line numbers with `offset`/`limit` paging (auto-delegating structured/binary files to `inspect_file`), and executes consecutive read-only tool calls concurrently (`asyncio.Semaphore(6)`) while serializing file writes under a lock.
- **Persistent `/tmp` Scratchpad (`save_notes` / `read_notes`)**: Stores governing-vs-superseded document rulings, unit conversions, and deliverable checklists in `/tmp/.ple_scratchpad/notes.md` (outside deliverable paths) and re-attaches them when older conversation turns are summarized.

### 2. Deterministic Linter + Fresh-Context Adversarial Auditor (`linter.py`, `serve.py`)
- For eligible substantive runs with sufficient time, `linter.py` runs a 0-token container check on candidate files, `.zip` archive structure, `.xlsx`/`.docx`/`.json`/`.ifc`/`.dxf`/`.py` parseability, fenced ````json` blocks, and fatal placeholder values (`TBD`, `TBA`, `NaN`, `Inf`, `#REF!`). A failed or empty lint run is reported as a failure, not a clean result.
- Next, a **Fresh-Context Adversarial Auditor** builds a checklist from the task's source records before seeing the worker's summary. Candidate review retains the independent source tool results (subject to normal compaction) and compares each check with actual deliverables and MCP records. The review is prompted to verify decisive inputs against primary records, not just draft tables. Every check needs a status and a candidate evidence location; a bare `PASS`, missing checks, or unresolved findings cannot pass the audit. Findings go back to the worker for up to `MAX_AUDIT_ROUNDS` rounds. Direct file-editing tools are disabled, while read-only use of shell and MCP tools relies on the auditor prompt.
- If the candidate summary contains recognizable file paths, an audit PASS requires a successful explicit file-inspection call on at least one of those paths. This is a minimum safeguard, not proof that every deliverable or its contents were fully reviewed; app-only tasks still rely on the auditor's review.
- For readiness and compliance decisions, the worker records supported, contradicted, and unverified conditions in its scratchpad. The auditor is not given these notes. Its checks are independently generated, so even a complete audit checklist does not guarantee that the model found every issue or interpreted every rule correctly.

## Configuring the model

```yaml
model_api: google-cloud/gemini-3.8-flash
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
MODEL_BASE_URL=http://localhost:4000/v1 MODEL_API_KEY=$MODEL_PROXY_KEY MODEL_NAME=gemini-3.8-flash PORT=8765 \
    .venv/bin/python serve.py
```

Then connect `eval/run.py` to it from the competition repository:

```bash
uv run python eval/run.py --url ws://127.0.0.1:8765 --name custom-openai --tasks data-center-site-model
```
