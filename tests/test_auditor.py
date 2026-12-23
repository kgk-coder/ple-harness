import json
import unittest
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

  async def test_source_investigation_precedes_candidate_review(self):
    snapshots = []
    tool_sets = []
    responses = iter([
        answer(tool="read_file"),
        answer(source_checklist()),
        answer(tool="read_file"),
        answer(candidate_review(VERIFIED_CHECK, findings=["Check source B."])),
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
    for messages in snapshots[2:]:
      self.assertIn("PRIVATE_CANDIDATE_SUMMARY", str(messages))
      self.assertIn("PRIVATE_LINT_REPORT", str(messages))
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
            side_effect=[answer(tool="read_file"), answer('[{"check":"clearance"}]')],
        ) as complete,
        patch.object(self.agent, "execute_turn_calls", new_callable=AsyncMock),
    ):
      verdict = await self.agent.run_auditor("lint", "candidate", reserve=60)
    self.assertEqual(verdict, "")
    self.assertEqual(complete.await_count, 2)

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
    self.assertEqual(verdict, "")
    self.agent.session.log.assert_awaited_with("auditor candidate inspection incomplete")

  async def test_pass_requires_inspection_of_declared_candidate_file(self):
    for tool, arguments, output, expected in (
        ("mcp_find", {"query": "get_record"}, "tool catalog", ""),
        ("inspect_file", {"path": "/work/source.txt"}, "source text", ""),
        ("inspect_file", {"path": "/work/output/result.json"}, "error: file not found", ""),
        ("read_file", {"path": "/work/output/result.json"}, '{"ok": true}', "PASS"),
        ("inspect_file", {"path": "/work/output/result.zip"}, "ZIP entries: result.csv", ""),
        (
            "inspect_file",
            {"path": "/work/output/result.zip"},
            "ARCHIVE MEMBER CONTENT PREVIEWS:\n--- result.csv ---\nbeam,12.5 kN",
            "PASS",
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
          candidate_summary = (
              "Created output/result.zip"
              if arguments.get("path", "").endswith(".zip")
              else "Created output/result.json"
          )
          verdict = await self.agent.run_auditor(
              "lint", candidate_summary, reserve=60
          )
        self.assertEqual(verdict, expected)

  async def test_file_inspection_cannot_turn_invalid_review_into_pass(self):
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
        self.assertEqual(verdict, "")
        self.assertTrue(
            self.agent.session.log.await_args.args[0].startswith(
                "auditor candidate checklist invalid:"
            )
        )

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


if __name__ == "__main__":
  unittest.main()
