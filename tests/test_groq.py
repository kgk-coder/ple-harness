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

  async def test_configured_max_tokens_is_sent_to_chat_endpoint(self):
    async def events():
      yield SimpleNamespace(
          usage=None,
          choices=[SimpleNamespace(
              delta=SimpleNamespace(
                  content="ok", reasoning_content=None, reasoning=None,
                  tool_calls=None, model_extra=None,
              ),
              finish_reason="stop",
          )],
      )

    with patch.dict("os.environ", {"OUTPUT_TOKEN_PARAMETER": "max_tokens"}):
      agent = serve.Agent(self.agent.session)
    agent.output_ceiling = 2000
    with patch.object(
        serve.client.chat.completions, "create",
        new_callable=AsyncMock, return_value=events()
    ) as create:
      reply = await agent.stream([], [], "auto", reserve=0)
    self.assertEqual(reply.text, "ok")
    self.assertEqual(create.await_args.kwargs["max_tokens"], 2000)
    self.assertNotIn("max_completion_tokens", create.await_args.kwargs)
    with patch.dict("os.environ", {"OUTPUT_TOKEN_PARAMETER": "invalid"}):
      with self.assertRaisesRegex(ValueError, "OUTPUT_TOKEN_PARAMETER"):
        serve.Agent(self.agent.session)

  async def test_stream_disconnect_retries_are_bounded_only_when_configured(self):
    self.assertIsNone(self.agent.max_stream_retries)
    self.agent.max_stream_retries = 1
    with (
        patch.object(self.agent, "stream", side_effect=serve.StreamCut("interrupted")) as stream,
        patch.object(serve.asyncio, "sleep", new_callable=AsyncMock) as sleep,
    ):
      with self.assertRaisesRegex(serve.StreamCut, "interrupted"):
        await self.agent.complete([], [])
    self.assertEqual(stream.await_count, 2)
    sleep.assert_awaited_once_with(5)
    self.agent.session.log.assert_any_await("model stream retry limit reached (1)")

  async def test_idle_stream_is_cut_and_retried_when_configured(self):
    def chunk(content, finish=None):
      return SimpleNamespace(
          usage=None,
          choices=[SimpleNamespace(
              delta=SimpleNamespace(
                  content=content, reasoning_content=None, reasoning=None,
                  tool_calls=None, model_extra=None,
              ),
              finish_reason=finish,
          )],
      )

    class Events:
      def __init__(self, delays):
        self.delays = list(delays)
        self.close = AsyncMock()

      def __aiter__(self):
        return self

      async def __anext__(self):
        if not self.delays:
          raise StopAsyncIteration
        delay = self.delays.pop(0)
        await serve.asyncio.sleep(delay)
        return chunk("x", "stop" if not self.delays else None)

    with patch.dict("os.environ", {"MODEL_STREAM_IDLE_TIMEOUT_SEC": "0.05"}):
      agent = serve.Agent(self.agent.session)
    agent.output_ceiling = 2000
    stalled = Events([0, 1.0])
    # Steady chunks each under the idle limit pass even when the total is longer.
    steady = Events([0.03] * 4)
    with patch.object(
        serve.client.chat.completions, "create",
        new_callable=AsyncMock, side_effect=[stalled, steady],
    ) as create:
      with self.assertRaisesRegex(serve.StreamCut, "no data from the model for 0.05s"):
        await agent.stream([], [], "auto", reserve=0)
      stalled.close.assert_awaited_once()
      reply = await agent.stream([], [], "auto", reserve=0)
    self.assertEqual((reply.text, reply.finish), ("xxxx", "stop"))
    self.assertEqual(create.await_count, 2)

    async def slow_headers(*args, **kwargs):
      await serve.asyncio.sleep(1.0)

    with patch.object(serve.client.chat.completions, "create", side_effect=slow_headers):
      with self.assertRaises(serve.StreamCut):
        await agent.stream([], [], "auto", reserve=0)

    self.assertEqual(self.agent.stream_idle_timeout, 0)
    with patch.dict("os.environ", {"MODEL_STREAM_IDLE_TIMEOUT_SEC": "-1"}):
      with self.assertRaisesRegex(ValueError, "MODEL_STREAM_IDLE_TIMEOUT_SEC"):
        serve.Agent(self.agent.session)
  async def test_http_429_uses_generic_retry_schedule(self):
    reply = serve.Reply()
    reply.finish = "stop"
    error = rate_limit_error(
        "Please try again in 48.6075s.", {"Retry-After": "35"}
    )
    with (
        patch.object(serve, "GROQ_LOCAL_MODE", True),
        patch.object(serve, "GROQ_ENDPOINT", True),
        patch.object(serve.asyncio, "sleep", new_callable=AsyncMock) as sleep,
        patch.object(self.agent, "stream", side_effect=[error, reply]),
        patch.object(self.agent, "record", new_callable=AsyncMock),
    ):
      self.assertIs(await self.agent.complete([], []), reply)
      sleep.assert_awaited_once_with(5)

  async def test_oversized_tpm_request_is_not_special_cased(self):
    with (
        patch.object(serve, "GROQ_LOCAL_MODE", True),
        patch.object(serve, "GROQ_ENDPOINT", True),
        patch.object(self.agent, "stream", side_effect=tpm_error()) as stream,
    ):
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

  async def test_responses_text_only_request_omits_tool_fields(self):
    async def events():
      yield SimpleNamespace(type="response.output_text.delta", delta="ok")
      yield SimpleNamespace(
          type="response.completed",
          response=SimpleNamespace(
              status="completed", usage=None, output=[], incomplete_details=None
          ),
      )

    specs = [{"type": "function", "function": {"name": "bash"}}]
    with patch.object(
        serve.client.responses,
        "create",
        new_callable=AsyncMock,
        return_value=events(),
    ) as create:
      reply = serve.Reply()
      await self.agent.respond(reply, [], specs, "none")
    create.assert_awaited_once()
    self.assertNotIn("tools", create.await_args.kwargs)
    self.assertNotIn("tool_choice", create.await_args.kwargs)
    self.assertEqual(reply.finish, "stop")

  def test_provider_fields_are_removed_only_for_groq(self):
    messages = [{"role": "assistant", "content": "ok", "reasoning_content": "r"}]
    with patch.object(serve, "GROQ_ENDPOINT", True):
      self.assertNotIn("reasoning_content", serve.clean_messages(messages)[0])
    with patch.object(serve, "GROQ_ENDPOINT", False):
      self.assertIn("reasoning_content", serve.clean_messages(messages)[0])


if __name__ == "__main__":
  unittest.main()
