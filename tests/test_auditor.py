import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import linter
import serve
import taskbridge


SOURCE_CHECK = {
    "check": "Check the proposed service clearance.",
    "source": "Layout plan A, grid B3",
    "observation": "The measured clearance is below the specified minimum.",
}
VERIFIED_CHECK = {
    "id": 1,
    "status": "verified",
    "location": "Decision record, section 2",
    "evidence": "Records the clearance shortfall and assigns the correction.",
}


def source_checklist(*extra_checks):
  return json.dumps([SOURCE_CHECK, *extra_checks])


def candidate_review(*checks, findings=()):
  return json.dumps({"checks": checks, "findings": findings})


def answer(text="", tool=None, arguments=None):
  reply = serve.Reply()
  reply.text = text
  reply.finish = "stop"
  if tool:
    reply.calls[0] = {
        "id": "call-1",
        "name": tool,
        "arguments": json.dumps(arguments or {}),
        "extra": {},
        "function_extra": {},
    }
  return reply


class AuditorTest(unittest.IsolatedAsyncioTestCase):

  async def asyncSetUp(self):
    session = SimpleNamespace(
        instruction="Review the available project records.",
        workdir="/work",
        log=AsyncMock(),
        time_left=lambda: None,
    )
    self.agent = serve.Agent(session)
    self.agent.worker_tool_turns = 3

  async def test_reasoning_only_length_raises_allowance_when_configured(self):
    self.agent.output_ceiling = 2048
    self.agent.recovery_output_cap = 8192
    self.agent.recovery_effort = "low"
    truncated = answer()
    truncated.finish = "length"
    with (
        patch.object(self.agent.registry, "connect_mcp", new_callable=AsyncMock, return_value=""),
        patch.object(
            self.agent, "complete",
            side_effect=[truncated, truncated, truncated, answer("Finished.")],
        ),
        patch.object(self.agent, "maybe_verify", new_callable=AsyncMock, return_value=None),
    ):
      self.assertEqual(await self.agent.run(), "Finished.")
    self.assertEqual(self.agent.output_ceiling, 8192)
    self.assertEqual(self.agent.effort, {"reasoning_effort": "low"})
    self.assertIn("allowance has been increased", str(self.agent.messages))

  async def test_interrupted_stream_recovers_only_when_configured(self):
    with (
        patch.object(self.agent.registry, "connect_mcp", new_callable=AsyncMock, return_value=""),
        patch.object(self.agent, "complete", side_effect=serve.StreamCut("interrupted")),
    ):
      with self.assertRaises(serve.StreamCut):
        await self.agent.run()

    self.agent.stream_recoveries = 1
    with (
        patch.object(self.agent.registry, "connect_mcp", new_callable=AsyncMock, return_value=""),
        patch.object(
            self.agent, "complete",
            side_effect=[serve.StreamCut("interrupted"), answer("Done.")],
        ),
        patch.object(self.agent, "maybe_verify", new_callable=AsyncMock, return_value=None),
    ):
      self.assertEqual(await self.agent.run(), "Done.")
    self.assertIn("previous model response stream failed", str(self.agent.messages))

    with (
        patch.object(self.agent.registry, "connect_mcp", new_callable=AsyncMock, return_value=""),
        patch.object(
            self.agent, "complete",
            side_effect=[serve.StreamCut("one"), serve.StreamCut("two")],
        ),
    ):
      with self.assertRaisesRegex(serve.StreamCut, "two"):
        await self.agent.run()
  async def test_unchanged_output_gets_reminder_before_audit(self):
    self.agent.session.instruction = "## Expected output\nSubmit `submission/model.ifc`."
    self.agent.session.final_message = ""
    path = "/work/submission/model.ifc"
    baseline = {path: "a" * 64}
    changed = {path: "b" * 64}
    with (
        patch.dict("os.environ", {"CHECK_OUTPUT_CHANGES": "1"}),
        patch.object(self.agent.registry, "connect_mcp", new_callable=AsyncMock, return_value=""),
        patch.object(linter, "snapshot_output_files", side_effect=[baseline, baseline, changed]),
        patch.object(self.agent, "complete", side_effect=[answer("I'll start."), answer("Done.")]),
        patch.object(self.agent, "maybe_verify", new_callable=AsyncMock, return_value=None) as verify,
    ):
      result = await self.agent.run()
    self.assertEqual(result, "Done.")
    verify.assert_awaited_once_with("Done.", 0)
    self.assertIn("missing or unchanged", str(self.agent.messages))

  async def test_missing_output_reminders_are_bounded_then_audit_runs(self):
    self.agent.session.instruction = "## Expected output\nSubmit `output/result.zip`."
    self.agent.session.final_message = ""
    snapshot = {"/work/output/result.zip": None}
    with (
        patch.dict("os.environ", {"CHECK_OUTPUT_CHANGES": "1"}),
        patch.object(self.agent.registry, "connect_mcp", new_callable=AsyncMock, return_value=""),
        patch.object(linter, "snapshot_output_files", return_value=snapshot),
        patch.object(self.agent, "complete", side_effect=[answer("Starting.")] * 3),
        patch.object(self.agent, "maybe_verify", new_callable=AsyncMock, return_value=None) as verify,
    ):
      self.assertEqual(await self.agent.run(), "Starting.")
    verify.assert_awaited_once_with("Starting.", 0)
    self.assertEqual(str(self.agent.messages).count("Output check:"), 2)

  async def test_periodic_output_check_reminds_without_stopping(self):
    self.agent.session.instruction = "## Expected output\nSubmit `output/result.zip`."
    self.agent.worker_tool_turns = 0
    self.agent.session.final_message = ""
    path = "/work/output/result.zip"
    snapshots = [{path: "a" * 64}] * 3 + [{path: "b" * 64}]
    replies = [answer(tool="bash")] * 4 + [answer("Done.")]

    async def run_calls(calls, arguments, messages, **kwargs):
      messages.append({"role": "tool", "tool_call_id": "call-1", "content": "ok"})

    with (
        patch.dict("os.environ", {
            "CHECK_OUTPUT_CHANGES": "1",
            "OUTPUT_CHECK_EVERY_TOOL_TURNS": "2",
        }),
        patch.object(self.agent.registry, "connect_mcp", new_callable=AsyncMock, return_value=""),
        patch.object(linter, "snapshot_output_files", side_effect=snapshots),
        patch.object(self.agent.registry, "specs", return_value=[]),
        patch.object(self.agent, "complete", side_effect=replies),
        patch.object(self.agent, "execute_turn_calls", side_effect=run_calls),
        patch.object(self.agent, "maybe_verify", new_callable=AsyncMock, return_value=None) as verify,
    ):
      self.assertEqual(await self.agent.run(), "Done.")
    self.assertEqual(self.agent.worker_tool_turns, 4)
    self.assertEqual(str(self.agent.messages).count("[Output check:"), 2)
    verify.assert_awaited_once_with("Done.", 0)

  async def test_output_check_off_by_default(self):
    self.agent.session.instruction = "## Expected output\nSubmit `output/result.zip`."
    self.agent.session.final_message = ""
    with (
        patch.dict("os.environ", {"CHECK_OUTPUT_CHANGES": ""}),
        patch.object(self.agent.registry, "connect_mcp", new_callable=AsyncMock, return_value=""),
        patch.object(linter, "snapshot_output_files", new_callable=AsyncMock) as snapshot,
        patch.object(self.agent, "complete", return_value=answer("Done.")),
        patch.object(self.agent, "maybe_verify", new_callable=AsyncMock, return_value=None),
    ):
      self.assertEqual(await self.agent.run(), "Done.")
    snapshot.assert_not_awaited()

  async def test_source_investigation_precedes_candidate_review(self):
    snapshots = []
    tool_sets = []
    responses = iter([
        answer(tool="read_file"),
        answer(f"Here is the checklist:\n```json\n{source_checklist()}\n```"),
        answer(tool="read_file"),
        answer("Review follows:\n" + candidate_review(
            VERIFIED_CHECK, findings=["Check source B."]
        )),
    ])

    async def complete(messages, *args, **kwargs):
      snapshots.append([m.copy() for m in messages])
      tool_sets.append([tool["function"]["name"] for tool in args[0]])
      return next(responses)

    with (
        patch.object(self.agent, "complete", side_effect=complete),
        patch.object(
            self.agent.registry,
            "execute",
            side_effect=[
                serve.tools.ToolOutput("PRIMARY_SOURCE_INPUT"),
                serve.tools.ToolOutput("CANDIDATE_FILE_CONTENT"),
            ],
        ),
    ):
      verdict = await self.agent.run_auditor(
          "PRIVATE_LINT_REPORT", "PRIVATE_CANDIDATE_SUMMARY", reserve=60
      )

    self.assertEqual(verdict, "1. Check source B.")
    for messages in snapshots[:2]:
      self.assertNotIn("PRIVATE_CANDIDATE_SUMMARY", str(messages))
      self.assertNotIn("PRIVATE_LINT_REPORT", str(messages))
      self.assertNotIn("If `/tmp/.ple_scratchpad/verification.json` exists", str(messages))
    for messages in snapshots[2:]:
      self.assertIn("PRIVATE_CANDIDATE_SUMMARY", str(messages))
      self.assertIn("PRIVATE_LINT_REPORT", str(messages))
      self.assertIn("If `/tmp/.ple_scratchpad/verification.json` exists", str(messages))
      self.assertIn(SOURCE_CHECK["observation"], str(messages))
      self.assertIn("PRIMARY_SOURCE_INPUT", str(messages))
    self.assertNotIn("read_notes", tool_sets[0])
    self.assertNotIn("read_notes", tool_sets[2])

  async def test_source_phase_without_tool_inspection_is_incomplete(self):
    with patch.object(
        self.agent, "complete", new_callable=AsyncMock, return_value=answer("PASS")
    ) as complete:
      verdict = await self.agent.run_auditor(
          "lint", "PRIVATE_SUMMARY_SENTINEL", reserve=60
      )
    self.assertEqual(verdict, "")
    self.assertEqual(complete.await_count, 1)
    self.agent.session.log.assert_awaited_with("auditor source investigation incomplete")

  async def test_source_phase_failure_does_not_expose_candidate_or_pass(self):
    with patch.object(
        self.agent, "complete", new_callable=AsyncMock, side_effect=serve.OutOfTime
    ) as complete:
      verdict = await self.agent.run_auditor("lint", "PRIVATE_CANDIDATE", reserve=60)
    self.assertEqual(verdict, "")
    self.assertNotIn("PRIVATE_CANDIDATE", str(complete.await_args.args[0]))
    self.agent.session.log.assert_awaited()

  async def test_invalid_source_checklist_does_not_start_candidate_review(self):
    with (
        patch.object(
            self.agent,
            "complete",
            side_effect=[
                answer(tool="read_file"),
                answer('[{"check":"clearance"}]'),
                answer(source_checklist() + "\n" + source_checklist()),
            ],
        ) as complete,
        patch.object(self.agent, "execute_turn_calls", new_callable=AsyncMock),
    ):
      verdict = await self.agent.run_auditor("lint", "candidate", reserve=60)
    self.assertEqual(verdict, "")
    self.assertEqual(complete.await_count, 3)
    self.assertEqual(complete.await_args.kwargs["tool_choice"], "none")

  async def test_invalid_checklists_get_one_repair_without_repeating_inspection(self):
    with (
        patch.object(
            self.agent,
            "complete",
            side_effect=[
                answer(tool="read_file"),
                answer("Checklist: forthcoming."),
                answer(source_checklist()),
                answer(tool="read_file", arguments={"path": "/work/output/result.json"}),
                answer("PASS"),
                answer(candidate_review(VERIFIED_CHECK)),
            ],
        ) as complete,
        patch.object(
            self.agent.registry, "execute", return_value=serve.tools.ToolOutput("content")
        ) as execute,
    ):
      verdict = await self.agent.run_auditor(
          "lint", "Created output/result.json", reserve=60
      )
    self.assertEqual(verdict, "PASS")
    self.assertEqual(execute.await_count, 2)
    self.assertEqual(
        [call.kwargs.get("tool_choice") for call in complete.await_args_list],
        [None, None, "none", None, None, "none"],
    )

  async def test_phase_limits_request_separate_evidence_and_review_conclusions(self):
    seen = []
    actual_complete = self.agent.complete
    conclusions = iter([source_checklist(), candidate_review(VERIFIED_CHECK)])

    async def complete(messages, *args, **kwargs):
      seen.append(([m.copy() for m in messages], kwargs.get("tool_choice")))
      if kwargs.get("tool_choice") == "none":
        return await actual_complete(messages, *args, **kwargs)
      return answer(tool="read_file")

    async def create(**request):
      self.assertNotIn("tool_choice", request)
      self.assertNotIn("tools", request)

      async def stream():
        yield SimpleNamespace(
            usage=None,
            choices=[SimpleNamespace(
                delta=SimpleNamespace(content=next(conclusions), tool_calls=None),
                finish_reason="stop",
            )],
        )

      return stream()

    with (
        patch.object(serve, "MAX_AUDIT_TURNS", 2),
        patch.object(serve, "GROQ_ENDPOINT", False),
        patch.object(self.agent, "responses", False),
        patch.object(serve.client.chat.completions, "create", side_effect=create),
        patch.object(self.agent, "complete", side_effect=complete),
        patch.object(self.agent, "record", new_callable=AsyncMock),
        patch.object(self.agent, "execute_turn_calls", new_callable=AsyncMock),
    ):
      verdict = await self.agent.run_auditor(
          "lint", "PRIVATE_SUMMARY_SENTINEL", reserve=60
      )

    self.assertEqual(verdict, "PASS")
    self.assertEqual([choice for _, choice in seen], [None, "none", None, "none"])
    self.assertNotIn("PRIVATE_SUMMARY_SENTINEL", str(seen[1][0]))
    self.assertIn("PRIVATE_SUMMARY_SENTINEL", str(seen[2][0]))
    self.assertIn(SOURCE_CHECK["observation"], str(seen[2][0]))

  async def test_review_without_tool_inspection_is_incomplete(self):
    with (
        patch.object(
            self.agent,
            "complete",
            new_callable=AsyncMock,
            side_effect=[
                answer(tool="read_file"),
                answer(source_checklist()),
                answer(candidate_review(VERIFIED_CHECK)),
            ],
        ),
        patch.object(self.agent, "execute_turn_calls", new_callable=AsyncMock),
    ):
      verdict = await self.agent.run_auditor("lint", "candidate", reserve=60)
    self.assertIn("Audit did not address this check.", verdict)
    self.assertIn(SOURCE_CHECK["source"], verdict)
    self.agent.session.log.assert_awaited_with("auditor candidate inspection incomplete")

  async def test_pass_requires_inspection_of_declared_candidate_file(self):
    for tool, arguments, output, passes in (
        ("mcp_find", {"query": "get_record"}, "tool catalog", False),
        ("inspect_file", {"path": "/work/source.txt"}, "source text", False),
        ("inspect_file", {"path": "/work/output/result.json"}, "error: file not found", False),
        ("read_file", {"path": "/work/output/result.json"}, '{"ok": true}', True),
        ("inspect_file", {"path": "/work/output/result.zip"}, "ZIP entries: result.csv", False),
        (
            "inspect_file",
            {"path": "/work/output/result.zip"},
            "ARCHIVE MEMBER CONTENT PREVIEWS:\n--- result.csv ---\nbeam,12.5 kN",
            True,
        ),
    ):
      with self.subTest(tool=tool, arguments=arguments, output=output):
        responses = [
            answer(tool="read_file", arguments={"path": "/work/source.txt"}),
            answer(source_checklist()),
            answer(tool=tool, arguments=arguments),
            answer(candidate_review(VERIFIED_CHECK)),
        ]
        with (
            patch.object(self.agent, "complete", side_effect=responses),
            patch.object(
                self.agent.registry,
                "execute",
                new_callable=AsyncMock,
                return_value=serve.tools.ToolOutput(output),
            ),
        ):
          filename = (
              "result.zip" if arguments.get("path", "").endswith(".zip")
              else "result.json"
          )
          self.agent.session.instruction = f"## Deliverables\nWrite `output/{filename}`."
          verdict = await self.agent.run_auditor(
              "lint", "Created the deliverable.", reserve=60
          )
        if passes:
          self.assertEqual(verdict, "PASS")
        else:
          self.assertIn("Audit did not address this check.", verdict)

  async def test_invalid_candidate_review_returns_source_checks_as_unverified(self):
    for text in (
        "PASS",
        candidate_review(VERIFIED_CHECK, VERIFIED_CHECK),
        candidate_review(dict(VERIFIED_CHECK, evidence="")),
    ):
      with (
          self.subTest(text=text),
          patch.object(
              self.agent,
              "complete",
              side_effect=[
                  answer(tool="read_file", arguments={"path": "/work/source.txt"}),
                  answer(source_checklist()),
                  answer(tool="read_file", arguments={"path": "/work/output/result.json"}),
                  answer(text),
                  answer(text),
              ],
          ),
          patch.object(
              self.agent.registry, "execute", return_value=serve.tools.ToolOutput("content"),
          ),
      ):
        self.agent.session.log.reset_mock()
        verdict = await self.agent.run_auditor(
            "lint", "Created output/result.json", reserve=60
        )
        self.assertIn("Audit did not address this check.", verdict)
        self.assertIn(SOURCE_CHECK["source"], verdict)
        logs = [call.args[0] for call in self.agent.session.log.await_args_list]
        self.assertTrue(
            any(log.startswith("auditor candidate checklist invalid:") for log in logs)
        )

  async def test_large_review_is_concluded_in_batches_hard_gates_first(self):
    checks = [
        dict(SOURCE_CHECK, check=f"Advisory check {i}") for i in range(1, 10)
    ]
    checks.append(dict(SOURCE_CHECK, check="Minimum separation", gate=True))
    truncated = answer()
    truncated.finish = "length"
    gate_defect = dict(VERIFIED_CHECK, status="defect", evidence="2 m < 3 m.")
    prompts_seen = []
    responses = iter([
        answer(tool="read_file", arguments={"path": "/work/source.txt"}),
        answer(json.dumps(checks)),
        answer(tool="read_file", arguments={"path": "/work/output/result.json"}),
        truncated,
        answer(candidate_review(gate_defect, dict(VERIFIED_CHECK, id=2))),
        answer(candidate_review(
            dict(VERIFIED_CHECK, id=9), dict(VERIFIED_CHECK, id=10),
            findings=["Title block revision is stale."],
        )),
    ])

    async def complete(messages, *args, **kwargs):
      prompts_seen.append(str(messages[-1].get("content")))
      return next(responses)

    with (
        patch.object(self.agent, "complete", side_effect=complete),
        patch.object(
            self.agent.registry, "execute", return_value=serve.tools.ToolOutput("content")
        ),
    ):
      verdict = await self.agent.run_auditor(
          "lint", "Created output/result.json", reserve=60
      )

    self.assertTrue(verdict.startswith("1. [HARD GATE] Minimum separation"))
    self.assertIn(gate_defect["evidence"], verdict)
    self.assertIn("Title block revision is stale.", verdict)
    self.assertNotIn("Advisory check 1 ", verdict)
    self.assertIn("Advisory check 2", verdict)
    self.assertNotIn("Advisory check 8", verdict)
    self.assertNotIn("Advisory check 9", verdict)
    self.assertIn("There are 10 checks", prompts_seen[2])
    self.assertIn("IDs 1 through 8", prompts_seen[4])
    self.assertIn("IDs 9 through 10", prompts_seen[5])

  async def test_truncated_review_batch_retries_smaller_batches(self):
    checks = [dict(SOURCE_CHECK, check=f"Check {i}") for i in range(1, 5)]
    truncated = answer()
    truncated.finish = "length"
    responses = [
        answer(tool="read_file", arguments={"path": "/work/source.txt"}),
        answer(json.dumps(checks)),
        answer(tool="read_file", arguments={"path": "/work/output/result.json"}),
        truncated, truncated,
        answer(candidate_review(VERIFIED_CHECK, dict(VERIFIED_CHECK, id=2))),
        answer(candidate_review(dict(VERIFIED_CHECK, id=3), dict(VERIFIED_CHECK, id=4))),
    ]
    with (
        patch.object(self.agent, "complete", side_effect=responses) as complete,
        patch.object(self.agent.registry, "execute", return_value=serve.tools.ToolOutput("content")),
    ):
      verdict = await self.agent.run_auditor("lint", "Created output/result.json", reserve=60)
    self.assertEqual(verdict, "PASS")
    self.assertEqual(complete.await_count, 7)
    logs = [call.args[0] for call in self.agent.session.log.await_args_list]
    self.assertTrue(any("retrying as two smaller batches" in log for log in logs))

  async def test_truncated_split_remains_unreviewed_without_unbounded_retry(self):
    checks = [dict(SOURCE_CHECK, check=f"Check {i}") for i in range(1, 5)]
    truncated = answer()
    truncated.finish = "length"
    responses = [
        answer(tool="read_file"),
        answer(json.dumps(checks)),
        answer(tool="read_file"),
        truncated, truncated,
        answer(candidate_review(VERIFIED_CHECK, dict(VERIFIED_CHECK, id=2))),
        truncated, truncated,
    ]
    with (
        patch.object(self.agent, "complete", side_effect=responses) as complete,
        patch.object(self.agent.registry, "execute", return_value=serve.tools.ToolOutput("content")),
    ):
      verdict = await self.agent.run_auditor("lint", "candidate", reserve=60)
    self.assertEqual(complete.await_count, 8)
    self.assertNotIn("Check 1", verdict)
    self.assertIn("Check 3", verdict)
    self.assertIn("Check 4", verdict)
    self.assertIn("Audit did not address this check.", verdict)

  async def test_omitted_and_unverified_checks_are_returned_for_repair(self):
    second = {
        "check": "Confirm the current anchor inspection.",
        "source": "Inspection register, row 7",
        "observation": "No inspection result has been recorded.",
    }
    third = {
        "check": "Report the revised load limit.",
        "source": "Design report, table 3",
        "observation": "Revision B lowered the load limit.",
    }
    unverified = dict(
        VERIFIED_CHECK,
        id=2,
        status="unverified",
        evidence="Only a planned inspection date is shown.",
    )
    with (
        patch.object(
            self.agent,
            "complete",
            side_effect=[
                answer(tool="read_file"),
                answer(source_checklist(second, third)),
                answer(tool="read_file", arguments={"path": "/work/output/result.json"}),
                answer(candidate_review(VERIFIED_CHECK, unverified)),
            ],
        ),
        patch.object(
            self.agent.registry, "execute", return_value=serve.tools.ToolOutput("content"),
        ),
        patch.object(linter, "run_deliverable_lint", return_value=("clean", False)),
    ):
      feedback = await self.agent.maybe_verify("Created output/result.json", 0)
    self.assertIn(second["source"], feedback)
    self.assertIn(unverified["evidence"], feedback)
    self.assertIn(third["check"], feedback)
    self.assertIn("Audit did not address this check.", feedback)
    self.assertNotIn(SOURCE_CHECK["observation"], feedback)

  def test_conflicting_source_values_need_explicit_resolution(self):
    conflicted = dict(
        SOURCE_CHECK,
        conflicts=["0.5 m per planning memo", "0.1 m per as-built log"],
    )
    checks = serve.audit_source_checks(json.dumps([conflicted, SOURCE_CHECK]))
    self.assertEqual(checks[0]["conflicts"], conflicted["conflicts"])
    self.assertNotIn("conflicts", checks[1])

    findings = serve.audit_review_findings(
        candidate_review(VERIFIED_CHECK, dict(VERIFIED_CHECK, id=2)), checks
    )
    self.assertEqual(len(findings), 1)
    self.assertIn("Unresolved source conflict", findings[0])
    self.assertIn("0.1 m per as-built log", findings[0])

    resolved = dict(VERIFIED_CHECK, resolution="As-built log governs by definition.")
    self.assertEqual(
        serve.audit_review_findings(
            candidate_review(resolved, dict(VERIFIED_CHECK, id=2)), checks
        ),
        [],
    )
    with self.assertRaises(ValueError):
      serve.audit_source_checks(json.dumps([dict(SOURCE_CHECK, conflicts="x")]))

  def test_failed_hard_gate_checks_are_returned_first(self):
    checks = serve.audit_source_checks(
        json.dumps([SOURCE_CHECK, dict(SOURCE_CHECK, check="Chord capacity", gate=True)])
    )
    self.assertNotIn("gate", checks[0])
    self.assertTrue(checks[1]["gate"])
    defect = dict(VERIFIED_CHECK, status="defect", evidence="D/C 1.08 > 1.0")
    findings = serve.audit_review_findings(
        candidate_review(dict(defect, id=1), dict(defect, id=2)), checks
    )
    self.assertEqual(len(findings), 2)
    self.assertTrue(findings[0].startswith("[HARD GATE] Chord capacity"))
    self.assertNotIn("[HARD GATE]", findings[1])
    with self.assertRaises(ValueError):
      serve.audit_source_checks(json.dumps([dict(SOURCE_CHECK, gate="yes")]))

  async def test_app_only_candidate_can_be_reviewed_without_file_path(self):
    with (
        patch.object(
            self.agent,
            "complete",
            side_effect=[
                answer(tool="read_file", arguments={"path": "/work/source.txt"}),
                answer(source_checklist()),
                answer(tool="mcp_call", arguments={"tool": "get_record"}),
                answer(candidate_review(VERIFIED_CHECK)),
            ],
        ),
        patch.object(
            self.agent.registry,
            "execute",
            new_callable=AsyncMock,
            return_value=serve.tools.ToolOutput("inspection result"),
        ),
    ):
      verdict = await self.agent.run_auditor("lint", "Created an app record", reserve=60)
    self.assertEqual(verdict, "PASS")

  async def test_forced_compaction_does_not_reveal_worker_notes_to_auditor(self):
    messages = [{"role": "user", "content": str(i)} for i in range(16)]
    with (
        patch.object(self.agent, "stream", return_value=answer("Source summary")),
        patch.object(
            self.agent.registry, "read_notes", return_value="WORKER_NOTES",
        ) as read_notes,
    ):
      self.assertTrue(await self.agent.compact(messages, force=True))
      read_notes.assert_not_awaited()
      self.assertNotIn("WORKER_NOTES", str(messages))

      self.agent.messages = [{"role": "user", "content": str(i)} for i in range(16)]
      self.assertTrue(await self.agent.compact(self.agent.messages))
      read_notes.assert_awaited_once()
      self.assertIn("WORKER_NOTES", str(self.agent.messages))

  async def test_empty_audit_requests_recheck_instead_of_pass(self):
    with (
        patch.object(linter, "run_deliverable_lint", return_value=("clean", False)),
        patch.object(self.agent, "run_auditor", return_value=""),
    ):
      feedback = await self.agent.maybe_verify("candidate", 0)
    self.assertIn("did not produce a verdict", feedback)
    self.assertNotIn(
        "qa/qc round 1: PASS",
        [call.args[0] for call in self.agent.session.log.await_args_list],
    )

  async def test_skipped_auditor_is_not_logged_as_pass(self):
    self.agent.session.time_left = lambda: self.agent.finish_margin + 250
    with (
        patch.object(linter, "run_deliverable_lint", return_value=("clean", False)),
        patch.object(self.agent, "run_auditor", new_callable=AsyncMock) as audit,
    ):
      self.assertIsNone(await self.agent.maybe_verify("candidate", 0))
    audit.assert_not_awaited()
    self.agent.session.log.assert_any_await(
        "qa/qc round 1: auditor skipped (insufficient time)"
    )

  async def test_explicit_auditor_pass_is_accepted(self):
    with (
        patch.object(linter, "run_deliverable_lint", return_value=("clean", False)),
        patch.object(self.agent, "run_auditor", return_value="PASS"),
    ):
      self.assertIsNone(await self.agent.maybe_verify("candidate", 0))
    self.agent.session.log.assert_any_await("qa/qc round 1: PASS")

  async def test_linter_failure_is_returned_even_when_auditor_passes(self):
    with (
        patch.object(linter, "run_deliverable_lint", return_value=("[FAIL] Bad", True)),
        patch.object(self.agent, "run_auditor", return_value="PASS"),
    ):
      feedback = await self.agent.maybe_verify("candidate", 0)
    self.assertIn("[FAIL] Bad", feedback)

  async def test_unverified_lint_is_returned_for_repair_even_when_auditor_passes(self):
    issue = "[UNVERIFIED] verification contract: source reference must be an ID or object"
    with (
        patch.object(linter, "run_deliverable_lint", return_value=(issue, False)),
        patch.object(self.agent, "run_auditor", return_value="PASS") as audit,
    ):
      feedback = await self.agent.maybe_verify("candidate", 0)
    self.assertIn(issue, feedback)
    audit.assert_awaited_once()


  async def test_ifc_geometry_review_requests_followup_and_survives_incomplete_recheck(self):
    issue = "[REVIEW] model.ifc: IFC placement scale unresolved"
    with (
        patch.object(
            linter, "run_deliverable_lint",
            side_effect=[(issue, False), (issue, False),
                         ("[UNVERIFIED] Linter timed out", False)],
        ),
        patch.object(self.agent, "run_auditor", return_value="PASS"),
    ):
      self.assertIn(issue, await self.agent.maybe_verify("candidate", 0))
      self.assertIn(issue, await self.agent.maybe_verify("candidate", serve.MAX_AUDIT_ROUNDS))
      self.assertIsNone(await self.agent.maybe_verify("done", serve.MAX_AUDIT_ROUNDS + 1))
    summary = self.agent._with_final_lint_status("Finished.")
    self.assertIn(issue, summary)
    self.assertIn("Linter timed out", summary)

  async def test_final_lint_rechecks_last_repair_without_another_round(self):
    with (
        patch.object(
            linter, "run_deliverable_lint",
            side_effect=[("[FAIL] Bad PDF", True), ("[FAIL] Still truncated", True)],
        ) as lint,
        patch.object(self.agent, "run_auditor", new_callable=AsyncMock) as audit,
    ):
      feedback = await self.agent.maybe_verify("candidate", serve.MAX_AUDIT_ROUNDS)
      self.assertIn("[FAIL] Bad PDF", feedback)
      self.assertIsNone(
          await self.agent.maybe_verify("candidate", serve.MAX_AUDIT_ROUNDS + 1)
      )
      self.assertIsNone(
          await self.agent.maybe_verify("candidate", serve.MAX_AUDIT_ROUNDS + 2)
      )
    self.assertEqual(lint.await_count, 2)
    audit.assert_not_awaited()

  async def test_final_lint_requests_repair_for_unverified_contract(self):
    issue = "[UNVERIFIED] verification contract: unknown source reference ID"
    with patch.object(
        linter, "run_deliverable_lint", return_value=(issue, False)
    ):
      feedback = await self.agent.maybe_verify(
          "candidate", serve.MAX_AUDIT_ROUNDS
      )
    self.assertIn(issue, feedback)
    self.assertTrue(self.agent.final_lint_pending)
    summary = self.agent._with_final_lint_status("Finished.")
    self.assertIn("Automated verification unresolved", summary)

  async def test_final_lint_disposition_after_repair(self):
    for recheck_has_time in (True, False):
      with self.subTest(recheck_has_time=recheck_has_time):
        self.agent.final_lint_done = False
        self.agent.final_lint_unresolved = ""
        self.agent.session.time_left = lambda: None
        with patch.object(
            linter, "run_deliverable_lint",
            side_effect=[("[FAIL] Bad PDF", True), ("Clean", False)],
        ) as lint:
          self.assertIn("Bad PDF", await self.agent.final_lint())
          if not recheck_has_time:
            self.agent.session.time_left = lambda: self.agent.finish_margin + 10
            self.assertIn("not rechecked", self.agent._with_final_lint_status("Done."))
          self.assertIsNone(await self.agent.final_lint())
        summary = self.agent._with_final_lint_status("Done.")
        if recheck_has_time:
          self.assertEqual(lint.await_count, 2)
          self.assertEqual(summary, "Done.")
        else:
          lint.assert_awaited_once()
          self.assertIn("insufficient time", summary)

  async def test_required_file_deleted_during_repair_stays_unresolved(self):
    async def execute(command, timeout_sec):
      process = await asyncio.create_subprocess_shell(
          command, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT
      )
      output, _ = await asyncio.wait_for(process.communicate(), timeout_sec)
      return {"exit_code": process.returncode, "output": output.decode()}

    with tempfile.TemporaryDirectory() as directory:
      self.agent.session.workdir = directory
      self.agent.session.instruction = "## Required outputs\nWrite output/report.csv."
      self.agent.session.exec = execute
      required = Path(directory) / "output" / "report.csv"
      required.parent.mkdir()
      required.touch()
      self.assertIn("0 bytes", await self.agent.final_lint())
      required.unlink()
      self.assertIsNone(await self.agent.final_lint())
      summary = self.agent._with_final_lint_status("Finished.")
    self.assertIn("required deliverable missing", summary)
    self.assertNotIn("not rechecked", summary)

  async def test_low_time_after_normal_qa_preserves_known_lint_failure(self):
    with (
        patch.object(
            linter, "run_deliverable_lint",
            return_value=("[FAIL] Missing required CSV", True),
        ) as lint,
        patch.object(self.agent, "run_auditor", return_value="PASS"),
        patch.object(serve, "MAX_AUDIT_ROUNDS", 2),
    ):
      self.assertIn("Missing required CSV", await self.agent.maybe_verify("Draft", 0))
      self.agent.session.time_left = lambda: self.agent.finish_margin + 10
      self.assertIsNone(await self.agent.maybe_verify("Done", 1))
    lint.assert_awaited_once()
    summary = self.agent._with_final_lint_status("Done")
    self.assertIn("insufficient time", summary)
    self.assertIn("Missing required CSV", summary)

  async def test_incomplete_final_recheck_does_not_clear_known_failure(self):
    with patch.object(
        linter, "run_deliverable_lint",
        side_effect=[
            ("[FAIL] Missing required CSV", True),
            ("[UNVERIFIED] Linter timed out", False),
        ],
    ):
      self.assertIn("Missing required CSV", await self.agent.final_lint())
      self.assertIsNone(await self.agent.final_lint())
    summary = self.agent._with_final_lint_status("Finished.")
    self.assertIn("Missing required CSV", summary)
    self.assertIn("Linter timed out", summary)

  async def test_recovery_effort_is_restored_after_successful_tool_turns(self):
    self.agent.output_ceiling = 4096
    self.agent.recovery_output_cap = 8192
    self.agent.recovery_effort = "low"
    self.agent.effort = {"reasoning_effort": "max"}
    truncated = answer()
    truncated.finish = "length"
    efforts = []

    async def complete(*args, **kwargs):
      efforts.append(self.agent.effort.get("reasoning_effort"))
      return next(responses)

    responses = iter(
        [truncated]
        + [answer(tool="read_file", arguments={"path": "a"})] * 3
        + [truncated, answer("Finished.")]
    )
    with (
        patch.object(self.agent.registry, "connect_mcp", new_callable=AsyncMock, return_value=""),
        patch.object(serve.tools, "detect_resources", new_callable=AsyncMock, return_value=""),
        patch.object(self.agent, "complete", side_effect=complete),
        patch.object(self.agent, "execute_turn_calls", new_callable=AsyncMock),
        patch.object(self.agent, "maybe_verify", new_callable=AsyncMock, return_value=None),
    ):
      self.assertEqual(await self.agent.run(), "Finished.")
    # Restored after three tool turns; a later truncation at the output cap
    # can still lower the effort again.
    self.assertEqual(efforts, ["max", "low", "low", "low", "max", "low"])

  async def test_draft_checkpoint_lists_pending_outputs_once(self):
    self.agent.session.instruction = "## Expected output\nSubmit `output/report.pdf`."
    clock = iter([4000.0, 3900.0, 2000.0, 1900.0, 1800.0, 1700.0, 1600.0])
    last = [4000.0]

    def time_left():
      last[0] = next(clock, last[0])
      return last[0]

    self.agent.session.time_left = time_left
    snapshot = {"/work/output/report.pdf": None}
    with (
        patch.dict("os.environ", {"CHECK_OUTPUT_CHANGES": "1"}),
        patch.object(self.agent.registry, "connect_mcp", new_callable=AsyncMock, return_value=""),
        patch.object(serve.tools, "detect_resources", new_callable=AsyncMock, return_value=""),
        patch.object(linter, "snapshot_output_files", return_value=snapshot),
        patch.object(
            self.agent, "complete",
            side_effect=[answer(tool="read_file", arguments={"path": "a"})] * 3
            + [answer("Done.")],
        ),
        patch.object(self.agent, "execute_turn_calls", new_callable=AsyncMock),
        patch.object(
            self.agent, "_pending_outputs",
            side_effect=[["/work/output/report.pdf"], [], [], []],
        ),
        patch.object(self.agent, "maybe_verify", new_callable=AsyncMock, return_value=None),
    ):
      await self.agent.run()
    checkpoints = [
        m["content"] for m in self.agent.messages
        if m["role"] == "user" and str(m["content"]).startswith("Checkpoint")
    ]
    self.assertEqual(len(checkpoints), 1)
    self.assertIn("`/work/output/report.pdf`", checkpoints[0])

  async def test_compaction_keeps_gate_ledger_and_fix_round_shows_it(self):
    self.agent.messages = [{"role": "user", "content": str(i)} for i in range(16)]
    with (
        patch.object(self.agent, "stream", return_value=answer("Summary")),
        patch.object(self.agent.registry, "read_notes", return_value="NOTES"),
        patch.object(self.agent.registry, "read_gates", return_value="| clearance | 3 m |"),
    ):
      await self.agent.compact(self.agent.messages)
      self.assertIn("| clearance | 3 m |", str(self.agent.messages))
      with (
          patch.object(linter, "run_deliverable_lint", return_value=("clean", False)),
          patch.object(self.agent, "run_auditor", return_value="1. Fix the gate."),
      ):
        feedback = await self.agent.maybe_verify("candidate", 0)
    self.assertIn("| clearance | 3 m |", feedback)


class LinterFailureTest(unittest.IsolatedAsyncioTestCase):

  def session(self, execute):
    return SimpleNamespace(
        instruction="Create output/result.json",
        workdir="/work",
        time_left=lambda: None,
        exec=execute,
    )

  async def test_nonzero_linter_exit_is_a_failure(self):
    session = self.session(AsyncMock(return_value={"exit_code": 2, "output": "bad"}))
    report, failed = await linter.run_deliverable_lint(session)
    self.assertTrue(failed)
    self.assertIn("exited with code 2", report)
    self.assertIn("bad", report)

  async def test_linter_transport_error_is_a_failure(self):
    session = self.session(AsyncMock(side_effect=taskbridge.TaskError("unavailable")))
    report, failed = await linter.run_deliverable_lint(session)
    self.assertTrue(failed)
    self.assertIn("unavailable", report)

  async def test_empty_linter_output_is_a_failure(self):
    session = self.session(AsyncMock(return_value={"exit_code": 0, "output": ""}))
    report, failed = await linter.run_deliverable_lint(session)
    self.assertTrue(failed)
    self.assertIn("no output", report)

  async def test_linter_timeout_reports_incomplete_inspection(self):
    session = self.session(AsyncMock(return_value={"exit_code": 124, "timed_out": True}))
    report, failed = await linter.run_deliverable_lint(session)
    self.assertFalse(failed)
    self.assertIn("[UNVERIFIED] Linter timed out", report)

  async def test_suspicious_ifc_span_does_not_trigger_mandatory_repair(self):
    session = self.session(AsyncMock(return_value={
        "exit_code": 0,
        "output": (
            "[WARN] model.ifc: 422 placed elements span only 0.0275 m"
        ),
    }))
    report, failed = await linter.run_deliverable_lint(session)
    self.assertFalse(failed)
    self.assertIn("0.0275 m", report)


if __name__ == "__main__":
  unittest.main()
