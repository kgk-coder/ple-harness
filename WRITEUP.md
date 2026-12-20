# Physical-Engineering's Last Exam: Harness Write-up

## Architecture

The harness separates producing engineering work from checking it. A worker
creates a complete first version of the deliverables early, a deterministic
linter checks the files, and a fresh-context auditor looks for substantive
errors before the worker finalizes. All model-driven stages use the same
declared model; the auditor gets a separate conversation, not a second model.

1. **Worker.** The worker identifies which documents govern, inventories the
   requested deliverables, and builds a first version at the requested paths.
   It can run calculations in the task container, inspect drawings and
   structured files, and use task-provided Model Context Protocol (MCP) tools
   when the request requires changes in an application as well as files.
   A scratchpad in the task container preserves document precedence, units,
   and decisions when the conversation is compacted.
2. **Deterministic lint.** The linter scans candidate deliverables in the task
   container without a model call. It checks for structural defects such as
   malformed files, ZIP layout problems, and unresolved placeholders. It
   infers candidate paths from the task and workspace, including container-
   root paths such as `/filesystem/...`; a clean scan does not establish that
   every requirement was met.
3. **Fresh-context audit and repair.** The auditor first investigates the
   task's source records without seeing the worker's summary. It then receives
   the summary and lint report and compares them with the deliverables and,
   where applicable, application state. It is prompted to identify unverified
   checks rather than assume missing evidence means compliance. Direct
   file-editing tools are disabled during review; read-only use of shell and
   MCP tools is requested by the prompt, not by a separate permission
   boundary. Findings go back to the worker for repair. The default allows up
   to two repair rounds; short tasks or insufficient time can skip review.

The [PLE WebSocket bridge](./taskbridge.py) handles evaluator communication.
[The orchestrator](./serve.py) runs the workflow and returns the final summary;
the deliverables remain in the task container for evaluation. Internal QA
checks are not a substitute for the competition's external score.
