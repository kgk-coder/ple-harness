import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx
import openai

import serve


def tpm_error():
  message = (
      "Request too large on tokens per minute (TPM): "
      "Limit 8000, Requested 8776"
  )
  response = httpx.Response(
      413, request=httpx.Request("POST", "https://example.invalid")
  )
  return openai.APIStatusError(message, response=response, body=None)


def unknown_tool_error(name="apps__filesystem_search_files"):
  return (
      "Tool call validation failed: tool call validation failed: attempted to"
      f" call tool '{name}' which was not in request.tools"
  )


def rate_limit_error(message, headers=None):
  response = httpx.Response(
      429, headers=headers, request=httpx.Request("POST", "https://example.invalid")
  )
  return openai.APIStatusError(message, response=response, body=None)


class GroqRecoveryTest(unittest.IsolatedAsyncioTestCase):

  async def asyncSetUp(self):
    session = SimpleNamespace(log=AsyncMock(), time_left=lambda: None)
    self.agent = serve.Agent(session)
    self.agent.output_ceiling = 2000
    self.agent.max_output = 2000

  async def test_rate_limit_waits_at_least_as_long_as_groq_requests(self):
    reply = serve.Reply()
    reply.finish = "stop"
    for error, expected_wait in (
        (rate_limit_error("Please try again in 48.6075s."), 49),
        (rate_limit_error("Try again in 12s.", {"Retry-After": "35"}), 35),
        (rate_limit_error("Rate limit reached.", {"Retry-After": "NaN"}), 5),
    ):
      with (
          self.subTest(expected_wait=expected_wait),
          patch.object(serve, "GROQ_LOCAL_MODE", True),
          patch.object(serve, "GROQ_ENDPOINT", True),
          patch.object(serve.asyncio, "sleep", new_callable=AsyncMock) as sleep,
          patch.object(self.agent, "stream", side_effect=[error, reply]),
          patch.object(self.agent, "record", new_callable=AsyncMock),
      ):
        self.assertIs(await self.agent.complete([], []), reply)
        sleep.assert_awaited_once_with(expected_wait)

  async def test_rate_limit_does_not_wait_past_task_reserve(self):
    self.agent.session.time_left = lambda: 50
    error = rate_limit_error("Please try again in 48.6075s.")
    with (
        patch.object(serve, "GROQ_LOCAL_MODE", True),
        patch.object(serve, "GROQ_ENDPOINT", True),
        patch.object(serve.asyncio, "sleep", new_callable=AsyncMock) as sleep,
        patch.object(self.agent, "stream", side_effect=error) as stream,
    ):
      with self.assertRaises(serve.OutOfTime):
        await self.agent.complete([], [], reserve=10)
      sleep.assert_not_awaited()
      self.assertEqual(stream.await_count, 1)

  async def test_retries_oversized_request_with_smaller_completion(self):
    reply = serve.Reply()
    reply.finish = "stop"
    outputs = []

    async def stream(*args, **kwargs):
      self.agent.max_output = self.agent.output_limit()
      outputs.append(self.agent.max_output)
      if len(outputs) == 1:
        raise tpm_error()
      return reply

    with (
        patch.object(serve, "GROQ_LOCAL_MODE", True),
        patch.object(serve, "GROQ_ENDPOINT", True),
        patch.object(self.agent, "stream", side_effect=stream),
        patch.object(self.agent, "record", new_callable=AsyncMock),
    ):
      self.assertIs(await self.agent.complete([], []), reply)
    self.assertEqual(outputs, [2000, 1096])

  async def test_trims_unread_tool_result_when_output_at_minimum(self):
    self.agent.max_output = serve.MIN_OUTPUT
    self.agent.output_ceiling = serve.MIN_OUTPUT
    messages = [
        {"role": "assistant", "content": "Reading"},
        {"role": "tool", "content": "x" * 4000, "tool_call_id": "call"},
    ]
    self.assertTrue(await self.agent.recover_groq_tpm(str(tpm_error()), messages))
    self.assertLess(len(messages[-1]["content"]), 4000)

  async def test_repeated_oversize_errors_eventually_trim_input(self):
    messages = [
        {"role": "assistant", "content": "Reading"},
        {"role": "tool", "content": "x" * 4000, "tool_call_id": "call"},
    ]
    reply = serve.Reply()
    reply.finish = "stop"
    outputs = []

    async def stream(*args, **kwargs):
      self.agent.max_output = self.agent.output_limit()
      outputs.append(self.agent.max_output)
      if len(outputs) < 4:
        raise tpm_error()
      return reply

    with (
        patch.object(serve, "GROQ_LOCAL_MODE", True),
        patch.object(serve, "GROQ_ENDPOINT", True),
        patch.object(self.agent, "stream", side_effect=stream),
        patch.object(self.agent, "record", new_callable=AsyncMock),
    ):
      self.assertIs(await self.agent.complete(messages, []), reply)
    self.assertEqual(outputs, [2000, 1096, 1024, 1024])
    self.assertLess(len(messages[-1]["content"]), 4000)

  async def test_unreducible_or_unrelated_error_is_not_retried(self):
    self.agent.max_output = serve.MIN_OUTPUT
    self.agent.output_ceiling = serve.MIN_OUTPUT
    messages = [{"role": "user", "content": "short task"}]
    self.assertFalse(await self.agent.recover_groq_tpm(str(tpm_error()), messages))
    self.assertFalse(await self.agent.recover_groq_tpm("unrelated 413", messages))

  async def test_413_propagates_when_mode_is_disabled(self):
    with (
        patch.object(serve, "GROQ_LOCAL_MODE", False),
        patch.object(serve, "GROQ_ENDPOINT", True),
        patch.object(self.agent, "stream", new_callable=AsyncMock) as stream,
    ):
      stream.side_effect = tpm_error()
      with self.assertRaises(openai.APIStatusError):
        await self.agent.complete([], [])
      self.assertEqual(stream.await_count, 1)

  async def test_retries_unknown_tool_with_available_tool_guidance(self):
    messages = [{"role": "user", "content": "Do the task"}]
    tool_specs = [
        {"type": "function", "function": {"name": name}}
        for name in ("bash", "mcp_find", "mcp_call")
    ]
    reply = serve.Reply()
    reply.finish = "stop"
    seen = []

    async def stream(messages, *args, **kwargs):
      seen.append(list(messages))
      if len(seen) == 1:
        raise serve.StreamBadRequest(unknown_tool_error())
      return reply

    with (
        patch.object(serve, "GROQ_LOCAL_MODE", True),
        patch.object(serve, "GROQ_ENDPOINT", True),
        patch.object(self.agent, "stream", side_effect=stream),
        patch.object(self.agent, "record", new_callable=AsyncMock),
    ):
      self.assertIs(await self.agent.complete(messages, tool_specs), reply)
    self.assertEqual(len(seen), 2)
    self.assertIn("apps__filesystem_search_files", seen[1][-1]["content"])
    self.assertIn("mcp_find and then mcp_call", seen[1][-1]["content"])
    self.assertIn("bash", seen[1][-1]["content"])

  async def test_unknown_tool_retries_are_bounded(self):
    specs = [{"type": "function", "function": {"name": "bash"}}]
    with (
        patch.object(serve, "GROQ_LOCAL_MODE", True),
        patch.object(serve, "GROQ_ENDPOINT", True),
        patch.object(self.agent, "stream", new_callable=AsyncMock) as stream,
    ):
      stream.side_effect = serve.StreamBadRequest(unknown_tool_error())
      with self.assertRaises(serve.StreamBadRequest):
        await self.agent.complete([], specs)
      self.assertEqual(stream.await_count, 3)

  async def test_http_400_unknown_tool_is_retried(self):
    specs = [{"type": "function", "function": {"name": "bash"}}]
    response = httpx.Response(
        400, request=httpx.Request("POST", "https://example.invalid")
    )
    error = openai.APIStatusError(
        unknown_tool_error(), response=response, body=None
    )
    reply = serve.Reply()
    reply.finish = "stop"
    with (
        patch.object(serve, "GROQ_LOCAL_MODE", True),
        patch.object(serve, "GROQ_ENDPOINT", True),
        patch.object(self.agent, "stream", new_callable=AsyncMock) as stream,
        patch.object(self.agent, "record", new_callable=AsyncMock),
    ):
      stream.side_effect = [error, reply]
      self.assertIs(await self.agent.complete([], specs), reply)
      self.assertEqual(stream.await_count, 2)

  async def test_invalid_tool_recovery_is_scoped(self):
    specs = [{"type": "function", "function": {"name": "bash"}}]
    with (
        patch.object(serve, "GROQ_LOCAL_MODE", True),
        patch.object(serve, "GROQ_ENDPOINT", True),
    ):
      for error, tools_list, choice in (
          ("unrelated bad request", specs, "auto"),
          (unknown_tool_error("bash"), specs, "auto"),
          (unknown_tool_error(), [], "auto"),
          (unknown_tool_error(), specs, "none"),
      ):
        messages = []
        self.assertFalse(
            await self.agent.recover_groq_tool(error, messages, tools_list, choice)
        )
        self.assertEqual(messages, [])
    with (
        patch.object(serve, "GROQ_LOCAL_MODE", False),
        patch.object(serve, "GROQ_ENDPOINT", True),
    ):
      self.assertFalse(
          await self.agent.recover_groq_tool(
              unknown_tool_error(), [], specs, "auto"
          )
      )

  async def test_parse_failure_is_retried_with_guidance(self):
    specs = [{"type": "function", "function": {"name": "bash"}}]
    reply = serve.Reply()
    reply.finish = "stop"
    seen = []

    async def stream(messages, *args, **kwargs):
      seen.append(list(messages))
      if len(seen) == 1:
        raise serve.StreamBadRequest(
            "Parsing failed. The model generated output that could not be"
            " parsed. Please adjust your prompt."
        )
      return reply

    with (
        patch.object(serve, "GROQ_LOCAL_MODE", True),
        patch.object(serve, "GROQ_ENDPOINT", True),
        patch.object(self.agent, "stream", side_effect=stream),
        patch.object(self.agent, "record", new_callable=AsyncMock),
    ):
      self.assertIs(await self.agent.complete([], specs), reply)
    self.assertEqual(len(seen), 2)
    self.assertIn("could not be parsed", seen[1][-1]["content"])
    self.assertIn("bash", seen[1][-1]["content"])

  async def test_tool_call_when_tools_disabled_is_retried_as_plain_text(self):
    reply = serve.Reply()
    reply.finish = "stop"
    seen = []

    async def stream(messages, *args, **kwargs):
      seen.append(list(messages))
      if len(seen) == 1:
        raise serve.StreamBadRequest(
            "Tool choice is none, but model called a tool"
        )
      return reply

    with (
        patch.object(serve, "GROQ_LOCAL_MODE", True),
        patch.object(serve, "GROQ_ENDPOINT", True),
        patch.object(self.agent, "stream", side_effect=stream),
        patch.object(self.agent, "record", new_callable=AsyncMock),
    ):
      self.assertIs(
          await self.agent.complete([], [], tool_choice="none"),
          reply,
      )
    self.assertEqual(len(seen), 2)
    self.assertIn("without calling tools", seen[1][-1]["content"])

  async def test_tool_definitions_are_omitted_when_tools_are_disabled(self):
    reply = serve.Reply()
    reply.finish = "stop"
    specs = [{"type": "function", "function": {"name": "bash"}}]
    with (
        patch.object(serve, "GROQ_LOCAL_MODE", True),
        patch.object(serve, "GROQ_ENDPOINT", True),
        patch.object(self.agent, "stream", return_value=reply) as stream,
        patch.object(self.agent, "record", new_callable=AsyncMock),
    ):
      self.assertIs(
          await self.agent.complete([], specs, tool_choice="none"),
          reply,
      )
    self.assertEqual(stream.await_args.args[1], [])
    self.assertEqual(stream.await_args.args[2], "none")

  async def test_invalid_output_retries_are_bounded(self):
    errors = [
        serve.StreamBadRequest(unknown_tool_error()),
        serve.StreamBadRequest(
            "Parsing failed. The model generated output that could not be parsed."
        ),
        serve.StreamBadRequest(unknown_tool_error()),
    ]
    with (
        patch.object(serve, "GROQ_LOCAL_MODE", True),
        patch.object(serve, "GROQ_ENDPOINT", True),
        patch.object(self.agent, "stream", side_effect=errors) as stream,
    ):
      with self.assertRaises(serve.StreamBadRequest):
        await self.agent.complete(
            [], [{"type": "function", "function": {"name": "bash"}}]
        )
      self.assertEqual(stream.await_count, 3)

  async def test_compaction_rejection_preserves_history_and_logs_failure(self):
    messages = [{"role": "user", "content": str(i)} for i in range(16)]

    async def rejected_stream():
      yield SimpleNamespace(usage=None, choices=[])
      raise openai.APIError(
          "Tool choice is none, but model called a tool",
          request=httpx.Request("POST", "https://example.invalid"),
          body={"type": "invalid_request_error"},
      )

    with (
        patch.object(serve, "GROQ_LOCAL_MODE", True),
        patch.object(serve, "GROQ_ENDPOINT", True),
        patch.object(self.agent, "responses", False),
        patch.object(
            serve.client.chat.completions,
            "create",
            new_callable=AsyncMock,
            return_value=rejected_stream(),
        ) as create,
    ):
      self.assertFalse(await self.agent.compact(messages))
    self.assertEqual(
        messages, [{"role": "user", "content": str(i)} for i in range(16)]
    )
    create.assert_awaited_once()
    self.assertNotIn("tools", create.await_args.kwargs)
    self.assertNotIn("tool_choice", create.await_args.kwargs)
    self.agent.session.log.assert_awaited_once_with(
        "context: summary failed (Tool choice is none, but model called a tool)"
    )

  def test_provider_fields_are_removed_only_for_groq(self):
    messages = [{"role": "assistant", "content": "ok", "reasoning_content": "r"}]
    with patch.object(serve, "GROQ_ENDPOINT", True):
      self.assertNotIn("reasoning_content", serve.clean_messages(messages)[0])
    with patch.object(serve, "GROQ_ENDPOINT", False):
      self.assertIn("reasoning_content", serve.clean_messages(messages)[0])


if __name__ == "__main__":
  unittest.main()
