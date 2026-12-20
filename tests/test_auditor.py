import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import linter
import serve
import taskbridge


def answer(text="", tool=None):
  reply = serve.Reply()
  reply.text = text
  reply.finish = "stop"
  if tool:
    reply.calls[0] = {
        "id": "call-1",
        "name": tool,
        "arguments": "{}",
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
        answer("Evidence: source A; source B remains unverified."),
        answer(tool="read_file"),
        answer("1. Check source B and update the deliverable."),
    ])

    async def complete(messages, *args, **kwargs):
      snapshots.append([m.copy() for m in messages])
      tool_sets.append([tool["function"]["name"] for tool in args[0]])
      return next(responses)

    with (
        patch.object(self.agent, "complete", side_effect=complete),
        patch.object(self.agent, "execute_turn_calls", new_callable=AsyncMock),
    ):
      verdict = await self.agent.run_auditor(
          "PRIVATE_LINT_REPORT", "PRIVATE_CANDIDATE_SUMMARY", reserve=60
      )

    self.assertIn("source B", verdict)
    for messages in snapshots[:2]:
      self.assertNotIn("PRIVATE_CANDIDATE_SUMMARY", str(messages))
      self.assertNotIn("PRIVATE_LINT_REPORT", str(messages))
    for messages in snapshots[2:]:
      self.assertIn("PRIVATE_CANDIDATE_SUMMARY", str(messages))
      self.assertIn("PRIVATE_LINT_REPORT", str(messages))
      self.assertIn("source B remains unverified", str(messages))
    self.assertNotIn("read_notes", tool_sets[0])
    self.assertIn("read_notes", tool_sets[2])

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

  async def test_phase_limits_request_separate_evidence_and_review_conclusions(self):
    seen = []
    responses = iter([
        answer(tool="read_file"),
        answer("Evidence checked."),
        answer(tool="read_file"),
        answer("PASS"),
    ])

    async def complete(messages, *args, **kwargs):
      seen.append(([m.copy() for m in messages], kwargs.get("tool_choice")))
      return next(responses)

    with (
        patch.object(serve, "MAX_AUDIT_TURNS", 2),
        patch.object(self.agent, "complete", side_effect=complete),
        patch.object(self.agent, "execute_turn_calls", new_callable=AsyncMock),
    ):
      verdict = await self.agent.run_auditor(
          "lint", "PRIVATE_SUMMARY_SENTINEL", reserve=60
      )

    self.assertEqual(verdict, "PASS")
    self.assertEqual([choice for _, choice in seen], [None, "none", None, "none"])
    self.assertNotIn("PRIVATE_SUMMARY_SENTINEL", str(seen[1][0]))
    self.assertIn("PRIVATE_SUMMARY_SENTINEL", str(seen[2][0]))
    self.assertIn("Evidence checked.", str(seen[2][0]))

  async def test_review_without_tool_inspection_is_incomplete(self):
    with (
        patch.object(
            self.agent,
            "complete",
            new_callable=AsyncMock,
            side_effect=[answer(tool="read_file"), answer("Source evidence."), answer("PASS")],
        ),
        patch.object(self.agent, "execute_turn_calls", new_callable=AsyncMock),
    ):
      verdict = await self.agent.run_auditor("lint", "candidate", reserve=60)
    self.assertEqual(verdict, "")
    self.agent.session.log.assert_awaited_with("auditor candidate inspection incomplete")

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
