# PLE harness: low-level design

**The worker produces deliverables, the harness checks them, and the
evaluator scores them.** The diagrams follow one fictional cooling retrofit
through the actual harness. Open this file with VS Code's **Markdown: Open
Preview** command, or view it on GitHub.

## 1. Runtime boundaries

```mermaid
flowchart TB
    subgraph EV["Evaluator / Harbor trial"]
        TRIAL["Trial runner and tool relay"]
        VERIFY["External verifier"]
        TRIAL -->|"Captured outputs and final message"| VERIFY
    end

    subgraph HARNESS["Submission harness"]
        SESSION["taskbridge.Session"]
        AGENT["Per-task Agent: worker, lint, audit, repair"]
        REGISTRY["ToolRegistry"]
        SESSION -->|"Instruction, workdir, deadline"| AGENT
        AGENT -->|"Tool requests"| REGISTRY
        REGISTRY <-->|"Container RPCs"| SESSION
    end

    subgraph TASK["Task environment"]
        WORKSPACE["Source files, tools, notes, deliverables"]
        MCP["Task-provided MCP apps, when available"]
    end

    TRIAL <-->|"PLE WebSocket: task, tool RPCs, done"| SESSION
    TRIAL <-->|"Run tools and capture outputs"| WORKSPACE
    REGISTRY <-->|"App operations and results"| MCP
    AGENT <-->|"Worker and fresh-context auditor calls"| MODEL["Configured model endpoint"]
    VERIFY -.->|"Only for applicable grading modes"| JUDGE["Grading judge"]
```

Tool calls act in the task environment, not the harness host shell. The
`done` message carries a text summary; the deliverable files stay in the task
workspace for capture. The auditor uses the same configured model as the
worker, but starts with a separate conversation. The grading judge is not
the harness auditor.

## 2. Worker and tool-call sequence

```mermaid
sequenceDiagram
    participant E as Evaluator
    participant H as Session + Agent
    participant M as Model endpoint
    participant T as Task container

    E->>H: task (instruction, workspace, deadline)
    Note over H,T: Discover tools and infer required output paths
    loop Worker turns until candidate or finish margin
        H->>M: Task, conversation history, and available tools
        M-->>H: Streamed text or tool calls
        opt Container tool requested
            H->>E: Tool RPC over the task WebSocket
            E->>T: Execute against task files
            T-->>E: Tool result
            E-->>H: RPC result added to worker history
        end
    end
    Note over H,T: Candidate files remain on disk while QA runs
    opt Candidate needs QA and there is time
        H->>H: Route lint, audit, and bounded repairs
    end
    H-->>E: done (final message)
    E->>T: Capture deliverables for external verification
```

- Independent reads can run concurrently; writes are serialized. Optional
  app calls use the MCP route shown in the first diagram.
- Context compaction can reattach notes and the worker's hard-gate ledger
  from `/tmp/.ple_scratchpad/`. The ledger records claims to check, not proof.
- On runs with an initial budget of at least 30 minutes, a checkpoint around
  40% elapsed asks the worker to get a complete draft onto disk. This is a
  nudge, not an automatic save. Required-output reminders are also bounded.

## 3. QA routing and stop conditions

```mermaid
flowchart TD
    CAND["Candidate after bounded output reminders"] --> TOOLS{"At least 3 worker tool turns?"}
    TOOLS -->|"No"| DONE["Return summary and any known unresolved lint status"]
    TOOLS -->|"Yes"| LIMIT{"Final recheck pending or QA round limit reached?"}
    LIMIT -->|"Yes"| FINAL["Final lint if time allows"]
    LIMIT -->|"No"| TIME{"Enough time for regular QA?"}
    TIME -->|"No, known lint findings"| FINAL
    TIME -->|"No, no known lint findings"| DONE
    TIME -->|"Yes"| LINT["Run deterministic lint on the candidate"]
    LINT --> RESERVE{"Enough time for audit and worker repair?"}
    RESERVE -->|"Yes"| AUDIT["Run fresh-context audit"]
    RESERVE -->|"No: audit skipped"| FINDINGS{"Lint FAIL, geometry REVIEW, or audit feedback?"}
    AUDIT --> FINDINGS
    FINDINGS -->|"No"| DONE
    FINDINGS -->|"Yes"| FIX["Send findings to worker and advance QA round"]
    FIX --> CAND
    FINAL --> LAST{"First final scan found a FAIL or REVIEW and follow-up time remains?"}
    LAST -->|"Yes"| REPAIR["Allow one more lint-driven worker repair"]
    REPAIR --> RECHECK["Recheck once if time allows; no further repair loop"]
    RECHECK --> DONE
    LAST -->|"No, skipped, or already rechecking"| DONE
```

Regular QA allows up to two rounds of feedback by default. A clean regular
QA round can finish without a separate final-lint pass. The worker can also
hit its finish margin before it gets to QA; a skipped audit is not a pass.

| Lint status | What the harness does with it |
| --- | --- |
| `FAIL` | Requests a repair when the route and time budget allow it. |
| `REVIEW` | Prompts a source comparison for suspicious IFC placement, or removal of overlapping solids in a clash-checked brief, backed by world-geometry measurements; not an automatic fail. |
| `WARN` | Treats it as a lead, not a confirmed defect. |
| `UNVERIFIED` | Records an incomplete check. A later incomplete scan does not erase an earlier known failure. |

## 4. How the auditor gets independent evidence

```mermaid
flowchart TD
    SOURCE["Task brief and governing source records"] --> CHECKS["Build checklist from sources"]
    CHECKS --> SORT["Order hard gates first"]
    SORT --> INSPECT["Inspect candidate files or app records"]
    HINTS["Candidate summary, lint report, worker ledger"] -.->|"Revealed only after checklist"| INSPECT
    INSPECT --> BATCH["Return JSON conclusions, up to 8 check IDs per batch"]
    BATCH --> MERGE["Merge status and evidence locations"]
    MERGE --> RESULT{"Any findings or missing review evidence?"}
    RESULT -->|"Yes"| WORKER["Send to worker; omitted IDs stay unreviewed"]
    RESULT -->|"No"| PASS["Internal audit pass, not a score"]
```

The auditor's source-phase inputs exclude the candidate handoff. During
review, the ledger and summary help locate the evidence; they do not prove a
pass. When candidate paths are known, an audit pass requires a successful
explicit inspection of at least one of them. Direct edit tools are disabled
during review, but read-only shell and MCP behavior is prompt-guided, not
enforced by a separate permission sandbox.

## 5. Walkthrough: fictional cooling retrofit

**Task:** Select a retrofit with at least **6 ft service clearance** and
**10% modeled annual energy savings**. Submit `output/retrofit.zip` with a
workbook and a decision memo containing the proposed layout. The values
below are illustrative, not benchmark criteria.

```mermaid
flowchart TD
    SOURCE["Inputs: layout drawing, service minimum, baseline of 1,000 MWh per year"]
    DRAFT["Worker exports workbook and layout memo into the ZIP"]
    LINT["Lint: ZIP and member files open"]
    SOURCE --> DRAFT --> LINT
    LINT --> ENERGY["Energy: 890 MWh per year gives 11% savings. Pass."]
    LINT --> CLEAR["Clearance: exported layout measures 5.5 ft, not the claimed 6.5 ft. Fail."]
    ENERGY --> FEEDBACK["Audit returns the failed clearance gate with its evidence location"]
    CLEAR --> FEEDBACK
    FEEDBACK --> REBUILD["Worker adjusts the layout and regenerates the ZIP"]
    REBUILD --> REREAD["Reopen the export: 6.5 ft on the revised layout and 11% checked in the workbook"]
    REREAD --> CAPTURE["Evaluator captures the ZIP and scores it separately"]
```

What varies by task is **what you reopen and check**, not the worker/QA
handoff:

| Task pattern | Evidence to check after export |
| --- | --- |
| Spreadsheet, drawing, or memo | Trace decisive cells and dimensions back to the governing sources and compare against the exact thresholds. |
| IFC generator | Run the requested generator in a fresh directory and open the new IFC. Check one known object size **and** the distance between two named objects in the declared units. A correct object size alone can hide a placement scale error. |
| MCP-heavy workflow | Read back the saved record or application state. A successful tool response alone does not prove the requested change persisted. |

## Code map

| Responsibility | Implementation |
| --- | --- |
| WebSocket lifecycle and task-container RPCs | [`taskbridge.py`](./taskbridge.py) |
| Worker loop, audit routing, final-lint recheck, and time handling | [`serve.py`](./serve.py) |
| Tool dispatch, optional MCP, notes, and gate ledger | [`tools.py`](./tools.py) |
| Output path discovery and deterministic file checks | [`linter.py`](./linter.py) |
| Worker, auditor, and repair instructions | [`prompts.py`](./prompts.py) |
