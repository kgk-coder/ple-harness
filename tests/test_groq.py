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


class GroqRecoveryTest(unittest.IsolatedAsyncioTestCase):

  async def asyncSetUp(self):
    session = SimpleNamespace(log=AsyncMock(), time_left=lambda: None)
    self.agent = serve.Agent(session)
    self.agent.output_ceiling = 2000
    self.agent.max_output = 2000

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

  def test_provider_fields_are_removed_only_for_groq(self):
    messages = [{"role": "assistant", "content": "ok", "reasoning_content": "r"}]
    with patch.object(serve, "GROQ_ENDPOINT", True):
      self.assertNotIn("reasoning_content", serve.clean_messages(messages)[0])
    with patch.object(serve, "GROQ_ENDPOINT", False):
      self.assertIn("reasoning_content", serve.clean_messages(messages)[0])


if __name__ == "__main__":
  unittest.main()
