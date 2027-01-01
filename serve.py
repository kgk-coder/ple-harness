# Copyright 2026 Google LLC
# Copyright 2026-2027 Koushik Ganesh K (github.com/kgk-coder)
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Phased Engineering Studio + Adversarial QA/QC Auditor harness for PLE.

Connects to `MODEL_BASE_URL` using `MODEL_API_KEY` and `MODEL_NAME`, while
automatically enabling multimodal drawing inspection for supported models.

Architecture:
1. Worker Agent: Solves the engineering task using container tools (`bash`,
   paginated `read_file`, `write_file`, `edit_file`, `inspect_file`,
   `view_image`, `/tmp` scratchpad `save_notes`/`read_notes`) plus task MCP
   tools, with concurrent read-tool execution and scratchpad-preserving context
   compaction.
2. Deterministic Container Linter (`linter.py`): Inspects deliverables on disk
   (including inside `.zip` packages) for missing files, nested zip roots,
   0-byte files, syntax/XML/JSON errors, and fatal placeholders (`TBD`, `NaN`).
3. Fresh-Context Adversarial Auditor: Starts with a clean conversation and
   read-only tools to independently verify hard constraints, calculations,
   constraint-register authority hygiene, and MCP app state for up to
   `MAX_AUDIT_ROUNDS` fix cycles before finalizing `done`.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import os
import re
import sys
import time
import types
from typing import Any

import linter
import openai
import prompts
import taskbridge
import tools

MODEL = os.environ.get("MODEL_NAME", "")
MAX_EFFORT_MODELS = ("claude", "glm", "gpt-6", "deepseek-v4")
EFFORT = os.environ.get("REASONING_EFFORT") or (
    "max" if any(m in MODEL.lower() for m in MAX_EFFORT_MODELS) else "high"
)
RESPONSES_MODELS = ("gpt-6",)
RESPONSES_ONLY = re.compile(
    r"/v1/responses|not supported.{0,80} in /v1/chat/completions"
)
VISION_MODELS = (
    "claude",
    "gemini",
    "gpt-4",
    "gpt-5",
    "gpt-6",
    "llama-4",
    "gemma-4",
    "qwen",
    "vl",
)
LARGE_WINDOW_MODELS = ("claude", "gemini-4", "gemini-3")
CACHE_MARK = "claude" in MODEL.lower()


def _default_compact_tokens() -> int:
  low = MODEL.lower()
  if any(m in low for m in LARGE_WINDOW_MODELS):
    return 500_000
  if "gpt-oss" in low or "gemma" in low:
    return 90_000
  return 150_000


def _default_vision() -> bool:
  env_val = os.environ.get("VISION_ENABLED", "").strip().lower()
  if env_val in ("1", "true", "yes"):
    return True
  if env_val in ("0", "false", "no"):
    return False
  low = MODEL.lower()
  if "gpt-oss" in low:
    return False
  return any(m in low for m in VISION_MODELS)


COMPACT_AT_TOKENS = int(
    os.environ.get("COMPACT_AT_TOKENS") or _default_compact_tokens()
)
KEEP_RECENT_RESULTS = 10
FINISH_MARGIN_SEC = int(os.environ.get("FINISH_MARGIN_SEC", "360"))
MAX_AUDIT_ROUNDS = int(os.environ.get("MAX_AUDIT_ROUNDS", "2"))
MAX_AUDIT_TURNS = 16
AUDIT_REVIEW_BATCH = 8
DRAFT_CHECKPOINT_FRACTION = 0.4
RECOVERY_EFFORT_TURNS = 3
MIN_TOOLS_FOR_AUDIT = 3
MIN_AUDIT_WINDOW_SEC = 240
TOOL_CONCURRENCY = 6
RETRY_WAITS = (5, 15, 30, 60, 120)

CONTEXT_FULL = re.compile(
    r"context.?(length|window|size|limit)|maximum context|too many"
    r" tokens|prompt is too long|maximum prompt length"
    r"|(input|prompt|request|messages?)\b[^.]{0,40}(too long|exceed)"
    r"|exceed[^.]{0,40}(token|context)",
    re.I,
)
WINDOW_RE = re.compile(
    r"maximum context length (?:is |of )?(\d+)"
    r"|context (?:window|length|size)(?: limit)?(?: is| of)? (\d+)"
    r"|tokens? > (\d+) maximum|maximum number of tokens allowed \((\d+)\)"
    r"|maximum prompt length is (\d+)",
    re.I,
)
PROMPT_RE = re.compile(
    r"(\d+) input tokens|(\d+) in the messages|prompt is too long: (\d+)"
    r"|input token count \((\d+)\)|request contains (\d+) tokens",
    re.I,
)
VISION_UNSUPPORTED = re.compile(
    r"image_url|input_image|image input|vision|multimodal|does not support"
    r" images",
    re.I,
)
MIN_OUTPUT = 1024
UNREAD_KEEP = 600
CONTEXT_MARGIN = 1024
UNSUPPORTED = re.compile(
    r"unsupported|unrecogni[sz]ed|unknown|not supported|does not support|not"
    r" (allowed|permitted)"
    r"|extra (inputs|fields)|unexpected",
    re.I,
)
CALL_FIELDS = {"index", "id", "type", "function"}
FUNCTION_FIELDS = {"name", "arguments"}
DELTA_FIELDS = {
    "role",
    "content",
    "tool_calls",
    "function_call",
    "refusal",
    "audio",
    "annotations",
    "reasoning_content",
    "reasoning",
}

client = openai.AsyncOpenAI(
    base_url=os.environ.get("MODEL_BASE_URL"),
    api_key=os.environ.get("MODEL_API_KEY") or "none",
    max_retries=0,
    timeout=1200,
)
GROQ_ENDPOINT = "api.groq.com" in os.environ.get("MODEL_BASE_URL", "").lower()
GROQ_LOCAL_MODE = os.environ.get("GROQ_LOCAL_MODE") == "1"
GROQ_PARSE_FAILED = re.compile(
    r"Parsing failed\. The model generated output that could not be parsed",
    re.I,
)
GROQ_TOOL_CHOICE_NONE = re.compile(
    r"tool choice is none, but model called a tool",
    re.I,
)
GROQ_UNKNOWN_TOOL = re.compile(
    r"attempted to call tool '([a-zA-Z0-9_.-]{1,128})'"
    r" which was not in request\.tools",
    re.I,
)


def parse_arguments(call: dict[str, Any]) -> dict[str, Any] | str:
  """Parses a tool call's arguments into a dict or returns an error string."""

  def reject(constant: str) -> Any:
    raise ValueError(f"{constant} is not valid JSON")

  try:
    args = json.loads(call["arguments"] or "{}", parse_constant=reject)
    if not isinstance(args, dict):
      raise ValueError("the arguments must be a JSON object")
    call["arguments"] = (
        json.dumps(args, ensure_ascii=False)
        .encode("utf-8", "replace")
        .decode("utf-8")
    )
    return args
  except ValueError as exc:
    call["arguments"] = "{}"
    return (
        f"error: the arguments are not a valid JSON object ({exc}); send the"
        " call again"
    )


def visible(text: str) -> str:
  """Strips `<think>...</think>` reasoning blocks from `text`."""
  return re.sub(r"<think>.*?(</think>|$)", "", text or "", flags=re.S).strip()


def is_pass_verdict(text: str) -> bool:
  """Returns True if `text` is an unambiguous Auditor `PASS` verdict."""
  cleaned = re.sub(r"[`*_.\s]+", "", visible(text)).upper()
  return cleaned == "PASS"


def parse_audit_json(text: str) -> Any:
  text = text.strip()
  try:
    return json.loads(text)
  except json.JSONDecodeError:
    pass

  # Only look at fenced blocks or containers starting a line, not inline
  # fragments in the prose or nested values inside an outer container.
  starts = re.compile(
      r"^[ \t]*(?:```(?:json)?[ \t]*\r?\n(.*?)^[ \t]*```[ \t]*\r?$|(?=[{\[]))",
      re.I | re.M | re.S,
  )
  documents = []
  end = 0
  decoder = json.JSONDecoder()
  while match := starts.search(text, end):
    if match[1] is not None:
      documents.append(json.loads(match[1]))
      end = match.end()
    else:
      document, end = decoder.raw_decode(text, match.end())
      if text[end:].lstrip().startswith(("[", "{")):
        raise ValueError("expected a single audit JSON document")
      documents.append(document)
  if len(documents) != 1:
    raise ValueError("expected a single audit JSON document")
  return documents[0]


def audit_source_checks(text: str) -> list[dict[str, Any]]:
  """Reads independently identified checks before the candidate is revealed."""
  raw = parse_audit_json(text)
  if not isinstance(raw, list) or not raw:
    raise ValueError("expected a nonempty array of source checks")
  fields = ("check", "source", "observation")
  checks = []
  for index, row in enumerate(raw, 1):
    if not isinstance(row, dict) or not all(
        isinstance(row.get(key), str) and row[key].strip() for key in fields
    ):
      raise ValueError(f"source check {index} needs a check, source, and observation")
    check: dict[str, Any] = {key: row[key].strip() for key in fields}
    conflicts = row.get("conflicts", [])
    if conflicts is None:
      conflicts = []
    if not isinstance(conflicts, list) or not all(
        isinstance(item, str) for item in conflicts
    ):
      raise ValueError(f"source check {index} conflicts must be an array of strings")
    conflicts = [item.strip() for item in conflicts if item.strip()]
    if conflicts:
      check["conflicts"] = conflicts
    gate = row.get("gate", False)
    if gate is not None and not isinstance(gate, bool):
      raise ValueError(f"source check {index} gate must be true or false")
    if gate:
      check["gate"] = True
    checks.append(check)
  return checks


def parse_audit_review(
    text: str, first_id: int, last_id: int
) -> tuple[dict[int, dict[str, Any]], list[str]]:
  """Parses one review batch covering check IDs `first_id`..`last_id`."""
  raw = parse_audit_json(text)
  if (
      not isinstance(raw, dict)
      or not isinstance(raw.get("checks"), list)
      or not isinstance(raw.get("findings"), list)
      or not all(isinstance(item, str) and item.strip() for item in raw["findings"])
  ):
    raise ValueError("expected a review object with checks and findings arrays")
  reviewed = {}
  for row in raw["checks"]:
    index = row.get("id") if isinstance(row, dict) else None
    if (
        not isinstance(index, int)
        or isinstance(index, bool)
        or not first_id <= index <= last_id
    ):
      raise ValueError("review contains an unknown check ID")
    if index in reviewed:
      raise ValueError(f"review repeats check {index}")
    if (
        row.get("status") not in ("verified", "defect", "unverified")
        or not all(
            isinstance(row.get(key), str) and row[key].strip()
            for key in ("location", "evidence")
        )
    ):
      raise ValueError(f"review of check {index} needs a status, location, and evidence")
    resolution = row.get("resolution", "")
    if resolution is not None and not isinstance(resolution, str):
      raise ValueError(f"review of check {index} resolution must be a string")
    reviewed[index] = row
  return reviewed, [item.strip() for item in raw["findings"]]


def audit_review_findings(
    text: str | None,
    checks: list[dict[str, Any]],
    *,
    review_limit: int | None = None,
) -> list[str]:
  """Returns defects and uncovered checks; only a complete review can pass."""
  if text is None:
    return review_findings({}, [], checks)
  last_id = len(checks) if review_limit is None else review_limit
  reviewed, findings = parse_audit_review(text, 1, last_id)
  return review_findings(reviewed, findings, checks)


def review_findings(
    reviewed: dict[int, dict[str, Any]],
    extra_findings: list[str],
    checks: list[dict[str, Any]],
) -> list[str]:
  """Merges reviewed rows into findings, hard gates first."""
  findings = list(dict.fromkeys(extra_findings))
  gate_findings = []
  for index, check in enumerate(checks, 1):
    row = reviewed.get(index)
    conflicts = check.get("conflicts") or []
    resolution = (row or {}).get("resolution") or ""
    if row is not None and row["status"] == "verified":
      if not conflicts or resolution.strip():
        continue
      detail = (
          f'Unresolved source conflict at {row["location"]}: the review did'
          " not state which value governs under the requirement's definition"
          " and why the competing values do not."
      )
    elif row is None:
      detail = "Audit did not address this check."
    else:
      detail = f'{row["status"].capitalize()} at {row["location"]}: {row["evidence"]}'
    if conflicts:
      detail += (
          " Competing source values: " + "; ".join(conflicts) + ". Apply the"
          " governing definition to the primary as-built/as-run record and state"
          " in the deliverable which value governs and why the others do not."
      )
    finding = (
        f'{check["check"]} (source: {check["source"]}): {detail} '
        f'Source observation: {check["observation"]}'
    )
    if check.get("gate"):
      gate_findings.append(
          "[HARD GATE] " + finding + " Verify this gate before lower-priority"
          " items. Correct failures within scope or report them in every"
          " affected deliverable when the design is fixed."
      )
    else:
      findings.append(finding)
  return gate_findings + findings


def clean_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  """Strips internal and provider-specific fields before sending to an API."""
  return [
      {
          k: v
          for k, v in m.items()
          if not k.startswith("_")
          and k not in ({"channel", "reasoning_content"} if GROQ_ENDPOINT else set())
      }
      for m in messages
  ]


def extra_fields(part: Any, known: set[str]) -> dict[str, Any]:
  fields = getattr(part, "model_extra", None) or {}
  return {k: v for k, v in fields.items() if k not in known and v is not None}


def merged(old: Any, new: Any, key: str = "") -> Any:
  if key == "thinking_blocks" and isinstance(new, list):
    return thinking_blocks(old if isinstance(old, list) else [], new)
  if isinstance(old, dict) and isinstance(new, dict):
    return {**old, **{k: merged(old.get(k), v, k) for k, v in new.items()}}
  if isinstance(old, list) and isinstance(new, list):
    return old + new
  return new


def thinking_blocks(
    blocks: list[dict[str, Any]], new: list[Any]
) -> list[dict[str, Any]]:
  out = [dict(b) for b in blocks]
  for b in new:
    if not isinstance(b, dict):
      continue
    last = out[-1] if out else None
    if (
        last is None
        or last.get("signature")
        or last.get("data")
        or b.get("data")
        or last.get("type") != b.get("type")
    ):
      out.append(dict(b))
      continue
    last["thinking"] = (last.get("thinking") or "") + (b.get("thinking") or "")
    if b.get("signature"):
      last["signature"] = b["signature"]
  return out


def signed(block: Any) -> bool:
  return isinstance(block, dict) and bool(
      block.get("signature") or block.get("data")
  )


def drop_thinking(
    message: dict[str, Any], unless: Any = lambda block: False
) -> dict[str, Any]:
  if isinstance(message.get("thinking_blocks"), list):
    message["thinking_blocks"] = [
        b for b in message["thinking_blocks"] if unless(b)
    ]
  fields = message.get("provider_specific_fields")
  if isinstance(fields, dict) and isinstance(
      fields.get("thinking_blocks"), list
  ):
    message["provider_specific_fields"] = {
        **fields,
        "thinking_blocks": [b for b in fields["thinking_blocks"] if unless(b)],
    }
  return message


def marked(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  """Adds Claude `cache_control` breakpoints on clean message copies."""
  cleaned = clean_messages(messages)
  if not CACHE_MARK or not cleaned:
    return cleaned
  out = list(cleaned)
  indices = {0, len(out) - 1}
  if len(out) > 2:
    indices.add(1)
  for i in sorted(indices):
    m, content = out[i], out[i].get("content")
    if isinstance(content, str) and content:
      out[i] = {
          **m,
          "content": [{
              "type": "text",
              "text": content,
              "cache_control": {"type": "ephemeral"},
          }],
      }
    elif isinstance(content, list) and content:
      parts = [dict(p) for p in content]
      parts[-1] = {**parts[-1], "cache_control": {"type": "ephemeral"}}
      out[i] = {**m, "content": parts}
    else:
      out[i] = {**m, "cache_control": {"type": "ephemeral"}}
  return out


def response_input(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  """Converts Chat Completions messages into Responses API input items."""
  items = []
  for m in clean_messages(messages):
    if m["role"] == "tool":
      items.append({
          "type": "function_call_output",
          "call_id": m["tool_call_id"],
          "output": m["content"],
      })
    elif m["role"] != "assistant":
      content = m["content"]
      if isinstance(content, list):
        converted = []
        for part in content:
          if part.get("type") == "text":
            converted.append({"type": "input_text", "text": part.get("text", "")})
          elif part.get("type") == "image_url":
            url = (part.get("image_url") or {}).get("url", "")
            if url:
              converted.append({"type": "input_image", "image_url": url})
        items.append({"role": m["role"], "content": converted})
      else:
        items.append({"role": m["role"], "content": content})
    elif "output_items" in m:
      calls = iter(m.get("tool_calls") or [])
      for item in m["output_items"]:
        call = None
        if item.get("type") == "function_call":
          call = next(calls, None)
        if call:
          item = {
              **item,
              "call_id": call["id"],
              "name": call["function"]["name"],
              "arguments": call["function"]["arguments"],
          }
        items.append(item)
    else:
      if m.get("content"):
        items.append({"role": "assistant", "content": m["content"]})
      items += [
          {
              "type": "function_call",
              "call_id": c["id"],
              "name": c["function"]["name"],
              "arguments": c["function"]["arguments"],
          }
          for c in m.get("tool_calls") or []
      ]
  return items


def chat_usage(usage: Any) -> Any:
  if usage is None:
    return None
  details = getattr(usage, "input_tokens_details", None)
  return types.SimpleNamespace(
      prompt_tokens=usage.input_tokens or 0,
      completion_tokens=usage.output_tokens or 0,
      prompt_tokens_details=types.SimpleNamespace(
          cached_tokens=getattr(details, "cached_tokens", 0) or 0
      ),
  )


class Reply:
  """Accumulates a streamed chat-completion response and its tool calls."""

  def __init__(self):
    self.text, self.reasoning, self.calls, self.usage, self.finish = (
        "",
        "",
        {},
        None,
        None,
    )
    self.extra = {}
    self._by_index, self._by_id, self._last = {}, {}, None

  def add_call(self, part: Any) -> None:
    index, call_id = (
        getattr(part, "index", None),
        getattr(part, "id", None) or "",
    )
    function = getattr(part, "function", None)
    name = (getattr(function, "name", None) or "") if function else ""
    key = self._by_index.get(index) if index is not None else None
    if (
        key is not None
        and call_id
        and self.calls[key]["id"] not in ("", call_id)
    ):
      key = None
    if (
        key is not None
        and not call_id
        and name
        and self._another_call(self.calls[key], name)
    ):
      key = None
    if key is None and call_id:
      key = self._by_id.get(call_id)
    if (
        key is None
        and index is None
        and not call_id
        and self._last is not None
        and not (name and self._another_call(self.calls[self._last], name))
    ):
      key = self._last
    if key is None:
      key = len(self.calls)
      self.calls[key] = {
          "id": "",
          "name": "",
          "arguments": "",
          "extra": {},
          "function_extra": {},
      }
    if index is not None:
      self._by_index[index] = key
    if call_id:
      self._by_id[call_id] = key
    call = self.calls[key]
    call["id"] = call["id"] or call_id
    call["name"] = call["name"] or name
    call["arguments"] += (
        (getattr(function, "arguments", None) or "") if function else ""
    )
    call["extra"] = merged(call["extra"], extra_fields(part, CALL_FIELDS))
    if function:
      call["function_extra"] = merged(
          call["function_extra"], extra_fields(function, FUNCTION_FIELDS)
      )
    self._last = key

  @staticmethod
  def _another_call(call: dict[str, Any], name: str) -> bool:
    if not call["name"]:
      return False
    if name != call["name"]:
      return True
    try:
      return isinstance(json.loads(call["arguments"]), dict)
    except ValueError:
      return False

  def message(self) -> dict[str, Any]:
    message = {**self.extra, "role": "assistant", "content": self.text or None}
    if self.calls:
      message["tool_calls"] = [
          {
              **c["extra"],
              "id": c["id"],
              "type": "function",
              "function": {
                  **c["function_extra"],
                  "name": c["name"],
                  "arguments": c["arguments"],
              },
          }
          for c in self.calls.values()
      ]
    if self.reasoning:
      message["reasoning_content"] = self.reasoning
    return drop_thinking(message, unless=signed)


class OutOfTime(Exception):  # pylint: disable=g-bad-exception-name
  """Raised when retrying a failed model call would exceed the time budget."""


class CutOff(asyncio.TimeoutError):  # pylint: disable=g-bad-exception-name
  """Raised when a streamed reply is cut off by its per-call deadline."""


class StreamBadRequest(openai.OpenAIError):  # pylint: disable=g-bad-exception-name
  """Raised when an SSE stream reports a non-retryable bad request error."""


BAD_REQUEST = frozenset({
    "invalid_request_error",
    "context_length_exceeded",
    "invalid_value",
    "invalid_prompt",
})


def stream_error(error: Any) -> openai.OpenAIError:
  def field(name: str) -> Any:
    if isinstance(error, dict):
      return error.get(name)
    return getattr(error, name, None)

  message = str(field("message") or "")
  named = {field("type"), field("code")} & BAD_REQUEST
  if named or CONTEXT_FULL.search(message):
    return StreamBadRequest(message)
  return StreamCut(f"the stream reported an error: {message}")


class StreamCut(openai.OpenAIError):  # pylint: disable=g-bad-exception-name
  """Raised when an SSE stream ends before reporting a finish reason."""


class Agent:
  """Orchestrates Worker execution, container linting, and fresh-context QA/QC."""

  def __init__(self, session: taskbridge.Session):
    self.session = session
    self.vision = _default_vision()
    self.registry = tools.ToolRegistry(session, vision=self.vision)
    self.messages: list[dict[str, Any]] = []
    self.prompt_tokens = 0
    self.output_ceiling = int(os.environ.get("MAX_OUTPUT_TOKENS", "32000"))
    self.context_window: int | None = None
    self.max_output = self.output_ceiling
    self.token_limit = os.environ.get(
        "OUTPUT_TOKEN_PARAMETER", "max_completion_tokens"
    )
    if self.token_limit not in ("max_tokens", "max_completion_tokens"):
      raise ValueError(
          "OUTPUT_TOKEN_PARAMETER must be max_tokens or max_completion_tokens"
      )
    # Unset keeps the full RETRY_WAITS schedule for dropped streams.
    retries = os.environ.get("MAX_STREAM_RETRIES", "").strip()
    self.max_stream_retries = int(retries) if retries else None
    if self.max_stream_retries is not None and self.max_stream_retries < 0:
      raise ValueError("MAX_STREAM_RETRIES must be non-negative")
    self.stream_recoveries = max(
        0, int(os.environ.get("STREAM_FAILURE_RECOVERIES", "0") or 0)
    )
    self.recovery_output_cap = int(
        os.environ.get("MAX_RECOVERY_OUTPUT_TOKENS", "0") or 0
    )
    self.recovery_effort = os.environ.get("RECOVERY_REASONING_EFFORT", "")
    # Opt-in: cut a chat-completions stream that sends nothing for this long.
    self.stream_idle_timeout = float(
        os.environ.get("MODEL_STREAM_IDLE_TIMEOUT_SEC", "0") or 0
    )
    if self.stream_idle_timeout < 0:
      raise ValueError("MODEL_STREAM_IDLE_TIMEOUT_SEC must be non-negative")
    self.effort = {"reasoning_effort": EFFORT}
    self.responses = MODEL.lower().startswith(RESPONSES_MODELS)
    self.finish_margin = float(FINISH_MARGIN_SEC)
    self.worker_tool_turns = 0
    self.final_lint_done = False
    self.final_lint_pending = False
    self.final_lint_unresolved = ""
    self.base_effort = dict(self.effort)
    self.recovery_turns_left = 0
    self.started_epoch = time.time()
    self._sem = asyncio.Semaphore(TOOL_CONCURRENCY)

  async def run(self) -> str:
    """Runs the Worker -> Linter -> Fresh-Context Auditor loop."""
    mcp_prompt = await self.registry.connect_mcp()
    initial_left = self.session.time_left()
    self.finish_margin = (
        float(FINISH_MARGIN_SEC)
        if initial_left is None
        else min(float(FINISH_MARGIN_SEC), max(initial_left, 0.0) / 4.0)
    )
    # Reserve time on long engineering runs so QA/QC can run even if the Worker
    # takes most of the budget.
    audit_nudge_at = (
        min(2100.0, max(self.finish_margin + 360.0, initial_left * 0.18))
        if (
            initial_left is not None
            and initial_left >= 1800.0
            and MAX_AUDIT_ROUNDS > 0
        )
        else None
    )
    nudged_for_audit = False
    # After ~40% of a long budget, make sure a complete draft exists on disk.
    draft_check_at = (
        initial_left * (1.0 - DRAFT_CHECKPOINT_FRACTION)
        if initial_left is not None and initial_left >= 1800.0
        else None
    )
    audit_round = 0
    output_paths, output_baseline = await self._output_guard_setup()
    output_check_every = max(
        0, int(os.environ.get("OUTPUT_CHECK_EVERY_TOOL_TURNS", "25") or 0)
    )
    output_finish_retries = 0
    stream_failures = 0
    resources = await tools.detect_resources(self.session)
    if resources:
      await self.session.log(resources)

    self.messages = [
        {
            "role": "system",
            "content": prompts.WORKER_SYSTEM.format(
                workdir=self.session.workdir,
                mcp=mcp_prompt,
                minutes=int(initial_left / 60) if initial_left else "unlimited",
            )
            + (f"\n\n{resources}" if resources else ""),
        },
        {"role": "user", "content": self.session.instruction},
    ]

    nudges, head = 0, ""
    worker_tools = self.registry.specs(read_only=False)

    while True:
      left = self.session.time_left()
      if left is not None and left < self.finish_margin:
        return await self.finish("Time is almost up.")
      if (
          draft_check_at is not None
          and audit_round == 0
          and left is not None
          and left < draft_check_at
      ):
        draft_check_at = None
        pending = (
            await self._pending_outputs(output_paths, output_baseline)
            if output_paths else []
        )
        self.messages.append({
            "role": "user",
            "content": prompts.DRAFT_CHECKPOINT.format(minutes=int(left // 60))
            + (
                "\nStill missing or unchanged: "
                + ", ".join(f"`{path}`" for path in pending)
                if pending else ""
            ),
        })
        await self.session.log(
            f"draft checkpoint: {len(pending)} required output(s) pending"
        )
      if (
          not nudged_for_audit
          and audit_round == 0
          and audit_nudge_at is not None
          and left is not None
          and left < audit_nudge_at
      ):
        nudged_for_audit = True
        self.messages.append({
            "role": "user",
            "content": (
                f"Time check ({int(left // 60)} minutes remaining): ensure a"
                " complete version of every deliverable is written to disk now"
                " and conclude your summary so QA/QC verification can run."
            ),
        })

      try:
        reply = await self.complete(
            self.messages, worker_tools, head=head, update_final=True
        )
      except OutOfTime:
        return await self.finish(
            "Time is almost up, and the model is not answering."
        )
      except CutOff:
        return await self.finish("Time is almost up.")
      except (StreamCut, openai.APIConnectionError) as exc:
        if stream_failures >= self.stream_recoveries:
          raise
        stream_failures += 1
        pending = (
            await self._pending_outputs(output_paths, output_baseline)
            if output_paths else []
        )
        nudges, head = 0, ""
        self.messages.append({
            "role": "user",
            "content": (
                "The previous model response stream failed before completing."
                " Keep reasoning brief and continue with one concrete tool"
                " action; write or update the required deliverables now rather"
                " than repeating lengthy analysis."
                + (
                    "\nStill missing or unchanged: "
                    + ", ".join(f"`{path}`" for path in pending)
                    if pending else ""
                )
            ),
        })
        await self.session.log(
            f"recovering from interrupted model stream"
            f" ({stream_failures}/{self.stream_recoveries}): {str(exc)[:200]}"
        )
        continue

      arguments = [parse_arguments(call) for call in reply.calls.values()]
      if reply.text or reply.calls:
        self.messages.append(reply.message())
      text = visible(head + reply.text)
      if text:
        self.session.final_message = text

      if not reply.calls:
        effort_switchable = bool(
            self.recovery_effort
            and self.effort
            and self.effort.get("reasoning_effort") != self.recovery_effort
        )
        if (
            reply.finish == "length"
            and not visible(reply.text)
            and self.recovery_output_cap
            and (
                self.output_ceiling < self.recovery_output_cap
                or effort_switchable
            )
        ):
          # The whole allowance went to hidden reasoning: allow more output
          # and, if configured, think less on the next attempt.
          self.output_ceiling = min(
              self.recovery_output_cap, self.output_ceiling * 2
          )
          if effort_switchable:
            self.base_effort = dict(self.effort)
            self.effort = {"reasoning_effort": self.recovery_effort}
          if self.recovery_effort:
            self.recovery_turns_left = RECOVERY_EFFORT_TURNS
          nudges, head = 0, ""
          self.messages.append({
              "role": "user",
              "content": (
                  "Your previous response used its entire output allowance on"
                  " reasoning without an answer or tool call. The allowance has"
                  " been increased. Skip further analysis and make the next"
                  " concrete tool call; write work to files incrementally."
              ),
          })
          await self.session.log(
              f"output allowance raised to {self.output_ceiling} tokens;"
              " reasoning effort"
              f" {self.effort.get('reasoning_effort') or 'provider default'}"
          )
          continue
        if visible(reply.text) and reply.finish == "length":
          nudges, head = 0, head + reply.text
          self.messages.append({
              "role": "user",
              "content": (
                  f"Your reply was cut off at the {self.max_output}-token"
                  " output limit. Continue where it stopped, and put long"
                  " content in files with write_file rather than in a reply."
              ),
          })
          continue
        if visible(reply.text) or nudges >= 2:
          candidate = text or self.session.final_message
          if output_paths and output_finish_retries < 2:
            pending = await self._pending_outputs(output_paths, output_baseline)
            if pending:
              output_finish_retries += 1
              nudges, head = 0, ""
              self.messages.append({
                  "role": "user",
                  "content": self._output_reminder(pending, finishing=True),
              })
              continue
          feedback = await self.maybe_verify(candidate, audit_round)
          if feedback is None:
            return self._with_final_lint_status(candidate)
          audit_round += 1
          nudges, head = 0, ""
          self.messages.append({"role": "user", "content": feedback})
          if self.prompt_tokens > self.compact_at():
            await self.compact(self.messages)
          continue
        nudges += 1
        self.messages.append({
            "role": "user",
            "content": (
                "Continue the task; when all deliverables are verified on disk,"
                " answer with your summary of the deliverables."
            ),
        })
        continue

      nudges, head = 0, ""
      self.worker_tool_turns += 1
      if self.recovery_turns_left:
        self.recovery_turns_left -= 1
        if not self.recovery_turns_left and self.effort and self.base_effort:
          self.effort = dict(self.base_effort)
          await self.session.log(
              "reasoning effort restored to"
              f" {self.effort.get('reasoning_effort') or 'provider default'}"
          )
      await self.execute_turn_calls(
          list(reply.calls.values()),
          arguments,
          self.messages,
          hit_length=(reply.finish == "length"),
          read_only=False,
      )
      left = self.session.time_left()
      if left is not None:
        self.messages[-1]["content"] = (
            self._append_note(
                self.messages[-1]["content"], f"[{int(left // 60)} minutes left]"
            )
        )
      if (
          output_paths
          and output_check_every
          and self.worker_tool_turns % output_check_every == 0
      ):
        pending = await self._pending_outputs(output_paths, output_baseline)
        if pending:
          self.messages[-1]["content"] = self._append_note(
              self.messages[-1]["content"], self._output_reminder(pending)
          )
      if self.prompt_tokens > self.compact_at():
        await self.compact(self.messages)

  async def _output_guard_setup(
      self,
  ) -> tuple[list[str], dict[str, str | None]]:
    """Finds required outputs and records their starting state, if enabled."""
    if os.environ.get("CHECK_OUTPUT_CHANGES") != "1":
      return [], {}
    instruction = self.session.instruction
    paths = linter.extract_required_output_paths(
        instruction,
        linter.extract_expected_output_paths(instruction, self.session.workdir),
    )
    if not paths:
      return [], {}
    try:
      return paths, await linter.snapshot_output_files(self.session, paths)
    except Exception as exc:  # The guard is advisory; never block the task.
      await self.session.log(f"output check disabled: {exc}")
      return [], {}

  async def _pending_outputs(
      self, paths: list[str], baseline: dict[str, str | None]
  ) -> list[str]:
    """Returns required outputs that are still missing or unchanged."""
    left = self.session.time_left()
    if left is not None and left < self.finish_margin + 60:
      return []
    try:
      current = await linter.snapshot_output_files(self.session, paths)
    except Exception as exc:
      await self.session.log(f"output check skipped: {exc}")
      return []
    return [
        path for path in paths
        if current.get(path) is None or current.get(path) == baseline.get(path)
    ]

  @staticmethod
  def _output_reminder(pending: list[str], finishing: bool = False) -> str:
    listed = ", ".join(f"`{path}`" for path in pending)
    if finishing:
      return (
          f"Output check: required deliverable(s) {listed} are missing or"
          " unchanged from the starting files. Write the completed"
          " deliverables to exactly those paths now, verify them, then give"
          " your summary."
      )
    return (
        f"[Output check: {listed} still missing or unchanged. Write a complete"
        " baseline version now and refine it afterwards.]"
    )

  @staticmethod
  def _append_note(content: Any, note: str) -> Any:
    if isinstance(content, str):
      return f"{content}\n{note}"
    if isinstance(content, list) and content:
      out = [dict(p) for p in content]
      if out[0].get("type") == "text":
        out[0]["text"] = f"{out[0].get('text', '')}\n{note}"
      return out
    return content

  async def execute_turn_calls(
      self,
      calls: list[dict[str, Any]],
      arguments: list[dict[str, Any] | str],
      target_messages: list[dict[str, Any]],
      hit_length: bool = False,
      read_only: bool = False,
  ) -> None:
    """Executes a turn's tool calls (batching parallel-safe reads concurrently)."""
    outputs: list[tools.ToolOutput] = [tools.ToolOutput("")] * len(calls)

    async def run_one(idx: int, call: dict[str, Any], args: dict[str, Any] | str) -> None:
      if isinstance(args, str):
        msg = args
        if hit_length:
          msg += (
              f" Your reply hit the {self.max_output}-token output limit; write"
              " large files in parts."
          )
        outputs[idx] = tools.ToolOutput(msg)
        return
      async with self._sem:
        outputs[idx] = await self.registry.execute(
            call["name"], args, self.finish_margin, read_only=read_only
        )

    i = 0
    while i < len(calls):
      call_i, args_i = calls[i], arguments[i]
      if isinstance(args_i, dict) and self.registry.is_parallel_safe(call_i["name"]):
        batch = []
        while (
            i < len(calls)
            and isinstance(arguments[i], dict)
            and self.registry.is_parallel_safe(calls[i]["name"])
        ):
          batch.append((i, calls[i], arguments[i]))
          i += 1
        await asyncio.gather(*(run_one(idx, c, a) for idx, c, a in batch))
      else:
        await run_one(i, call_i, args_i)
        i += 1

    images: list[tuple[str, str]] = []
    for call, out in zip(calls, outputs):
      target_messages.append({
          "role": "tool",
          "tool_call_id": call["id"],
          "content": out.text,
      })
      if self.vision and out.image_data_url:
        images.append((out.image_label, out.image_data_url))

    if images:
      parts: list[dict[str, Any]] = [{
          "type": "text",
          "text": "Visual inspection attachment(s): " + ", ".join(lbl for lbl, _ in images),
      }]
      for _, url in images:
        parts.append({"type": "image_url", "image_url": {"url": url}})
      target_messages.append({
          "role": "user",
          "content": parts,
          "_transient_image": True,
          "_image_labels": ", ".join(lbl for lbl, _ in images),
      })

  async def maybe_verify(
      self, candidate_summary: str, audit_round: int
  ) -> str | None:
    """Runs container linting + fresh-context Auditor when appropriate.

    Returns:
      Fix prompt string if defects were found, or `None` if verification passed
      (or was skipped for trivial tasks / low remaining time).
    """
    # Skip multi-round QA/QC on trivial 1-2 step smoke/check tasks.
    if self.worker_tool_turns < MIN_TOOLS_FOR_AUDIT:
      return None
    if self.final_lint_pending or audit_round >= MAX_AUDIT_ROUNDS:
      return await self.final_lint()
    left = self.session.time_left()
    if left is not None and left < self.finish_margin + MIN_AUDIT_WINDOW_SEC:
      return await self.final_lint() if self.final_lint_unresolved else None

    await self.session.log(
        f"qa/qc round {audit_round + 1}: running deterministic deliverable linter"
    )
    lint_report, has_lint_fail = await self._check_deliverables()
    needs_followup = has_lint_fail or any(
        linter.lint_findings(lint_report, severity)
        for severity in ("REVIEW", "UNVERIFIED")
    )
    await self.session.log(f"linter summary: {lint_report[:500]}")

    left = self.session.time_left()
    # Keep enough time after the Auditor for the Worker to apply fixes.
    worker_fix_reserve = self.finish_margin + 180.0
    verdict = None
    if left is None or left >= worker_fix_reserve + 120.0:
      verdict = await self.run_auditor(
          lint_report, candidate_summary, reserve=worker_fix_reserve
      )

    if verdict is None:
      await self.session.log(
          f"qa/qc round {audit_round + 1}: auditor skipped (insufficient time)"
      )
      if not needs_followup:
        return None
    elif not verdict.strip():
      verdict = (
          "The independent audit did not produce a verdict. Recheck the"
          " source evidence and all deliverables; report any unresolved gaps."
      )
    elif not needs_followup and is_pass_verdict(verdict):
      outcome = "lint incomplete" if self.final_lint_unresolved else "PASS"
      await self.session.log(f"qa/qc round {audit_round + 1}: {outcome}")
      return None
    elif is_pass_verdict(verdict):
      verdict = "The audit independently passed its checklist; the automated findings below still need attention."

    await self.session.log(
        f"qa/qc round {audit_round + 1}: returning findings to worker"
    )
    return prompts.FIX_ROUND_TEMPLATE.format(
        lint_report=tools.clip(lint_report, 10000),
        audit_feedback=tools.clip(
            (verdict or "").strip()
            or "Fix [FAIL] items and verify [REVIEW] evidence. Treat [WARN] items as leads.",
            12000,
        ),
        gate_ledger=tools.clip(await self._gate_ledger(), 6000),
    )

  async def final_lint(self) -> str | None:
    """Offers one last repair, then verifies it without opening another round."""
    recheck = self.final_lint_pending
    if self.final_lint_done and not recheck:
      return None
    self.final_lint_done = True
    left = self.session.time_left()
    minimum = 45.0 if self.final_lint_unresolved else 120.0
    if left is not None and left < self.finish_margin + minimum:
      if self.final_lint_unresolved:
        self.final_lint_pending = False
        self.final_lint_unresolved = (
            f"Not rechecked: insufficient time.\n{self.final_lint_unresolved}"
        )
        await self.session.log("final lint not rechecked: insufficient time")
      return None
    lint_report, has_lint_fail = await self._check_deliverables()
    phase = "recheck" if recheck else "summary"
    await self.session.log(f"final lint {phase}: {lint_report[:500]}")
    if recheck:
      self.final_lint_pending = False
      return None
    if not has_lint_fail and not any(
        linter.lint_findings(lint_report, severity)
        for severity in ("REVIEW", "UNVERIFIED")
    ):
      return None
    left = self.session.time_left()
    if left is not None and left < self.finish_margin + 120.0:
      await self.session.log("final lint unresolved: insufficient time for another repair")
      return None
    self.final_lint_pending = True
    return prompts.FINAL_LINT_TEMPLATE.format(
        lint_report=tools.clip(lint_report, 10000)
    )

  async def _check_deliverables(self) -> tuple[str, bool]:
    report, failed = await linter.run_deliverable_lint(
        self.session, since_epoch=self.started_epoch
    )
    incomplete = linter.lint_findings(report, "UNVERIFIED")
    failures = linter.lint_findings(report, "FAIL")
    review = linter.lint_findings(report, "REVIEW")
    if failed and not failures:
      failures = [report]
    findings = failures + review
    details = findings + incomplete
    if incomplete:
      previous = [
          item for severity in ("FAIL", "REVIEW")
          for item in linter.lint_findings(self.final_lint_unresolved, severity)
          if item not in findings
      ]
      if previous:
        details += ["Previous findings not confirmed fixed:", *previous]
    self.final_lint_unresolved = tools.clip("\n".join(details), 4000)
    return report, failed

  def _with_final_lint_status(self, summary: str) -> str:
    detail = self.final_lint_unresolved
    if self.final_lint_pending:
      detail = f"The last repair was not rechecked before the task ended.\n{detail}".rstrip()
    if detail:
      return f"{summary}\n\n**Automated verification unresolved:** {detail}".strip()
    return summary

  async def run_auditor(
      self, lint_report: str, candidate_summary: str, reserve: float
  ) -> str:
    """Investigates source evidence first, then reviews the candidate in batches."""
    mcp_note = (
        ", plus task MCP read/inspection tools" if self.registry.mcp else ""
    )
    audit_messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": prompts.AUDITOR_SYSTEM.format(
                workdir=self.session.workdir,
                mcp_note=mcp_note,
            ),
        },
        {
            "role": "user",
            "content": prompts.AUDITOR_SOURCE_TEMPLATE.format(
                instruction=self.session.instruction,
                format_instructions=prompts.AUDITOR_SOURCE_FORMAT,
            ),
        },
    ]
    audit_tools = [
        tool for tool in self.registry.specs(read_only=True)
        if tool.get("function", {}).get("name") != "read_notes"
    ]
    candidate_paths = set(
        linter.extract_expected_output_paths(
            self.session.instruction, self.session.workdir
        )
        or linter.extract_referenced_paths(candidate_summary, self.session.workdir)
    )
    checks: list[dict[str, Any]] = []

    def review_feedback(findings: list[str] | None = None) -> str:
      if findings is None:
        findings = audit_review_findings(None, checks)
      return "\n".join(f"{n}. {item}" for n, item in enumerate(findings, 1))

    def time_low() -> bool:
      left = self.session.time_left()
      return left is not None and left <= reserve

    # Source phase: the candidate stays hidden until the checks are fixed.
    text, tool_turns, _ = await self._audit_investigate(
        audit_messages, audit_tools, reserve, "source", set()
    )
    if text is None:
      return ""
    if not tool_turns:
      await self.session.log("auditor source investigation incomplete")
      return ""
    for attempt in range(2):
      if text:
        try:
          checks = audit_source_checks(text)
          checks.sort(key=lambda check: not check.get("gate"))
          break
        except ValueError as exc:
          await self.session.log(f"auditor source checklist invalid: {exc}")
      else:
        await self.session.log("auditor source checklist missing or truncated")
      if attempt or time_low():
        return ""
      text = await self._audit_conclude(
          audit_messages, prompts.AUDITOR_SOURCE_CONCLUSION, reserve, "source"
      )
      if text is None:
        return ""
    await self.session.log(f"auditor source checklist: {len(checks)} checks")

    # Review phase: one investigation, then tool-free conclusions in batches
    # so a long checklist is not lost to a truncated reply.
    batches = [
        (first, min(first + AUDIT_REVIEW_BATCH - 1, len(checks)))
        for first in range(1, len(checks) + 1, AUDIT_REVIEW_BATCH)
    ]
    batch_note = (
        prompts.AUDITOR_REVIEW_BATCH_NOTE.format(
            total=len(checks), first_id=1, last_id=batches[0][1]
        )
        if len(batches) > 1
        else ""
    )
    audit_messages.append({
        "role": "user",
        "content": prompts.AUDITOR_REVIEW_TEMPLATE.format(
            instruction=self.session.instruction,
            source_checks=json.dumps(
                [{"id": index, **check} for index, check in enumerate(checks, 1)],
                ensure_ascii=False,
            ),
            batch_note=batch_note,
            lint_report=tools.clip(lint_report, 12000),
            candidate_summary=tools.clip(candidate_summary, 12000),
            gate_ledger=tools.clip(await self._gate_ledger(), 6000),
            format_instructions=prompts.AUDITOR_REVIEW_FORMAT,
        ),
    })
    text, tool_turns, candidate_inspected = await self._audit_investigate(
        audit_messages, audit_tools, reserve, "review", candidate_paths
    )
    if text is None:
      return review_feedback()
    if not tool_turns:
      await self.session.log("auditor candidate inspection incomplete")
      return review_feedback()

    reviewed: dict[int, dict[str, Any]] = {}
    extra: list[str] = []
    stopped = False
    split_batches: set[tuple[int, int]] = set()
    for number, (first_id, last_id) in enumerate(batches):
      conclusion = prompts.AUDITOR_BATCH_REVIEW_CONCLUSION.format(
          first_id=first_id,
          last_id=last_id,
          review_format=prompts.AUDITOR_REVIEW_FORMAT,
      )
      if number:
        if time_low():
          break
        await self.session.log(
            f"auditor candidate batch {number + 1}/{len(batches)}:"
            f" checks {first_id}-{last_id}"
        )
        text = await self._audit_conclude(
            audit_messages, conclusion, reserve, "review"
        )
        if text is None:
          break
      for attempt in range(2):
        if text:
          try:
            rows, found = parse_audit_review(text, first_id, last_id)
            reviewed.update(rows)
            extra.extend(found)
            break
          except ValueError as exc:
            await self.session.log(f"auditor candidate checklist invalid: {exc}")
        else:
          await self.session.log("auditor candidate checklist missing or truncated")
        if attempt or time_low():
          break
        text = await self._audit_conclude(
            audit_messages, conclusion, reserve, "review"
        )
        if text is None:
          stopped = True
          break
      if stopped:
        break
      if not text and first_id < last_id and (first_id, last_id) not in split_batches and not time_low():
        middle = (first_id + last_id) // 2
        smaller = [(first_id, middle), (middle + 1, last_id)]
        split_batches.update(smaller)
        batches[number + 1:number + 1] = smaller
        await self.session.log(
            f"auditor candidate batch {first_id}-{last_id} truncated;"
            " retrying as two smaller batches"
        )

    if len(reviewed) < len(checks):
      await self.session.log(
          f"auditor candidate review covered {len(reviewed)} of"
          f" {len(checks)} checks; the rest are returned as unreviewed"
      )
    findings = review_findings(reviewed, extra, checks)
    if findings:
      return review_feedback(findings)
    if candidate_paths and not candidate_inspected:
      await self.session.log(
          "auditor candidate inspection incomplete: no declared file inspected"
      )
      return review_feedback()
    return "PASS"

  async def _audit_investigate(
      self,
      audit_messages: list[dict[str, Any]],
      audit_tools: list[dict[str, Any]],
      reserve: float,
      phase: str,
      candidate_paths: set[str],
  ) -> tuple[str | None, int, bool]:
    """Runs auditor tool turns; returns (final text or None if stopped, turns, inspected)."""
    phase_text = ""
    tool_turns = 0
    candidate_inspected = False
    for _ in range(MAX_AUDIT_TURNS // 2):
      left = self.session.time_left()
      if left is not None and left < reserve:
        break
      try:
        reply = await self.complete(
            audit_messages,
            audit_tools,
            reserve=reserve,
            update_final=False,
        )
      except (CutOff, OutOfTime, openai.OpenAIError) as exc:
        await self.session.log(
            f"auditor {phase} phase stopped early: {str(exc)[:200]}"
        )
        return None, tool_turns, candidate_inspected
      arguments = [parse_arguments(call) for call in reply.calls.values()]
      if reply.text or reply.calls:
        audit_messages.append(reply.message())
      if not reply.calls:
        if reply.finish not in ("length", "content_filter"):
          phase_text = visible(reply.text)
        break
      tool_turns += 1
      result_start = len(audit_messages)
      await self.execute_turn_calls(
          list(reply.calls.values()),
          arguments,
          audit_messages,
          hit_length=(reply.finish == "length"),
          read_only=True,
      )
      if phase == "review" and candidate_paths:
        results = {
            msg["tool_call_id"]: msg.get("content", "")
            for msg in audit_messages[result_start:]
            if msg.get("role") == "tool"
        }
        for call, args in zip(reply.calls.values(), arguments):
          if (
              call["name"] not in ("read_file", "inspect_file", "view_image")
              or not isinstance(args, dict)
              or not isinstance(args.get("path"), str)
              or self.registry.resolve(args["path"]) not in candidate_paths
          ):
            continue
          result = results.get(call["id"], "")
          archive_contents_inspected = (
              not args["path"].lower().endswith(".zip")
              or "ARCHIVE MEMBER CONTENT PREVIEWS:" in result
          )
          if (
              isinstance(result, str)
              and result.strip()
              and not result.lower().startswith(("error:", "(no output", "(empty file)"))
              and "\nerror:" not in result.lower()
              and archive_contents_inspected
          ):
            candidate_inspected = True
      if self.estimate_tokens_for(audit_messages) > self.compact_at():
        await self.compact(audit_messages)
    return phase_text, tool_turns, candidate_inspected

  async def _audit_conclude(
      self,
      audit_messages: list[dict[str, Any]],
      prompt: str,
      reserve: float,
      phase: str,
  ) -> str | None:
    """Requests a tool-free conclusion; returns None if the call failed."""
    audit_messages.append({"role": "user", "content": prompt})
    try:
      reply = await self.complete(
          audit_messages,
          [],
          tool_choice="none",
          reserve=reserve,
          update_final=False,
      )
    except (CutOff, OutOfTime, openai.OpenAIError) as exc:
      await self.session.log(f"auditor {phase} conclusion failed: {str(exc)[:200]}")
      return None
    if reply.text or reply.calls:
      audit_messages.append(reply.message())
    if reply.calls or reply.finish in ("length", "content_filter"):
      return ""
    return visible(reply.text)

  async def _gate_ledger(self) -> str:
    try:
      return await self.registry.read_gates()
    except Exception as exc:  # Advisory context only.
      await self.session.log(f"gate ledger unavailable: {str(exc)[:200]}")
      return tools.NO_GATES


  async def finish(self, why: str) -> str:
    """Prompts the Worker for a final summary without tools when time is up."""
    self.messages.append({
        "role": "user",
        "content": (
            f"{why} Stop working now and answer with your final summary: every"
            " deliverable path, key dispositions, and computed results."
        ),
    })
    left = self.session.time_left()
    reserve = (
        0.0
        if left is None
        else left - max(5.0, taskbridge.time_share(left, 30))
    )
    try:
      reply = await self.complete(
          self.messages,
          self.registry.specs(read_only=False),
          tool_choice="none",
          reserve=reserve,
          head="",
          update_final=True,
      )
      text = visible(reply.text)
    except (CutOff, openai.OpenAIError, OutOfTime):
      text = ""
    return self._with_final_lint_status(text or self.session.final_message)

  async def complete(
      self,
      messages: list[dict[str, Any]],
      tools_list: list[dict[str, Any]],
      tool_choice: str = "auto",
      reserve: float | None = None,
      head: str | None = None,
      update_final: bool = True,
  ) -> Reply:
    """Streams one model completion on `messages` with retries and recovery."""
    reserve = self.finish_margin if reserve is None else reserve
    waits = iter(RETRY_WAITS)
    invalid_output_retries = 0
    stream_retries = 0
    while True:
      try:
        request_tools = [] if tool_choice == "none" else tools_list
        reply = await self.stream(
            messages,
            request_tools,
            tool_choice,
            reserve,
            head=head if update_final else None,
        )
        if reply.finish is None:
          raise StreamCut("the stream ended without a finish reason")
        await self.record(reply, messages)
        return reply
      except openai.APIStatusError as exc:
        if (
            exc.status_code == 400
            and invalid_output_retries < 2
            and await self.recover_groq_output(
                str(exc), messages, tools_list, tool_choice
            )
        ):
          invalid_output_retries += 1
          continue
        if exc.status_code == 400 and await self.remedy(str(exc), messages):
          continue
        if not (exc.status_code in (408, 409, 429) or exc.status_code >= 500):
          raise
        failure = exc
      except StreamBadRequest as exc:
        if (
            invalid_output_retries < 2
            and await self.recover_groq_output(
                str(exc), messages, tools_list, tool_choice
            )
        ):
          invalid_output_retries += 1
          continue
        if await self.remedy(str(exc), messages):
          continue
        raise
      except (openai.APIError, StreamCut) as exc:
        if (
            self.max_stream_retries is not None
            and isinstance(exc, (openai.APIConnectionError, StreamCut))
        ):
          if stream_retries >= self.max_stream_retries:
            await self.session.log(
                f"model stream retry limit reached ({self.max_stream_retries})"
            )
            raise
          stream_retries += 1
        failure = exc
      wait = next(waits, None)
      if wait is None:
        raise failure
      left = self.session.time_left()
      if left is not None and left - wait < reserve:
        await self.session.log(
            f"model call failed ({str(failure)[:300]}); no time left to wait"
            f" {wait}s"
        )
        raise OutOfTime(str(failure)[:300]) from failure
      await self.session.log(
          f"model call failed ({str(failure)[:300]}); again in {wait}s"
      )
      await asyncio.sleep(wait)

  async def recover_groq_output(
      self,
      error: str,
      messages: list[dict[str, Any]],
      tools_list: list[dict[str, Any]],
      tool_choice: str,
  ) -> bool:
    """Retries Groq output rejected for invalid tool use or parse failure."""
    if await self.recover_groq_tool(error, messages, tools_list, tool_choice):
      return True
    if (
        not GROQ_LOCAL_MODE
        or not GROQ_ENDPOINT
        or not (
            GROQ_PARSE_FAILED.search(error)
            or GROQ_TOOL_CHOICE_NONE.search(error)
        )
    ):
      return False
    available = [
        tool["function"]["name"]
        for tool in tools_list
        if tool.get("type") == "function" and tool.get("function", {}).get("name")
    ]
    tools_note = (
        f" If calling a tool, use only: {', '.join(available)}, with one valid"
        " JSON object as its arguments."
        if available and tool_choice != "none"
        else " Reply in plain text without calling tools."
    )
    messages.append({
        "role": "user",
        "content": (
            "Your previous output could not be parsed or was rejected by the"
            " model endpoint."
            f"{tools_note} Continue the task."
        ),
    })
    await self.session.log("Groq returned invalid output; retrying")
    return True

  async def recover_groq_tool(
      self,
      error: str,
      messages: list[dict[str, Any]],
      tools_list: list[dict[str, Any]],
      tool_choice: str,
  ) -> bool:
    """Corrects a Groq-generated call to a tool not offered in this request."""
    if not GROQ_LOCAL_MODE or not GROQ_ENDPOINT or tool_choice == "none":
      return False
    match = GROQ_UNKNOWN_TOOL.search(error)
    if not match:
      return False
    name = match.group(1)
    available = [
        tool["function"]["name"]
        for tool in tools_list
        if tool.get("type") == "function" and tool.get("function", {}).get("name")
    ]
    if name in available or not available:
      return False
    guidance = (
        " For MCP tools, use mcp_find and then mcp_call."
        if "mcp_find" in available and "mcp_call" in available
        else ""
    )
    messages.append({
        "role": "user",
        "content": (
            f"The attempted tool {name!r} is not available. Only call tools"
            f" offered in this request: {', '.join(available)}.{guidance}"
            " Continue the task using available tools."
        ),
    })
    await self.session.log(f"Groq rejected unavailable tool {name!r}; retrying")
    return True

  async def remedy(
      self, error: str, messages: list[dict[str, Any]]
  ) -> bool:
    """Adjusts request parameters or compacts `messages` after a 400 error."""
    if self.vision and VISION_UNSUPPORTED.search(error):
      self.disable_vision(messages)
      return True
    if CONTEXT_FULL.search(error):
      sent, measured = self.max_output, self.learn_context(error)
      if (
          measured
          and self.room() >= MIN_OUTPUT
          and self.output_limit() < sent
      ):
        return True
      return bool(
          await self.compact(messages, force=True)
          or (not measured and self.output_limit() < sent)
          or self.cut_unread(messages)
      )
    return (
        self.use_responses(error)
        or self.use_max_tokens(error)
        or self.drop_effort(error)
        or self.shrink_output(error)
    )

  def disable_vision(self, messages: list[dict[str, Any]]) -> None:
    """Disables image blocks if an endpoint rejects multimodal input."""
    self.vision = False
    self.registry.vision = False
    for target in (self.messages, messages):
      for idx, m in enumerate(target):
        if m.get("_transient_image"):
          labels = m.get("_image_labels") or "image"
          target[idx] = {
              "role": "user",
              "content": (
                  f"[Endpoint is text-only; visual attachment omitted for"
                  f" {labels}. Use OCR/metadata above or PIL/numpy in bash.]"
              ),
          }

  def use_responses(self, error: str) -> bool:
    if self.responses or not RESPONSES_ONLY.search(error):
      return False
    self.responses = True
    return True

  def use_max_tokens(self, error: str) -> bool:
    if (
        self.token_limit != "max_completion_tokens"
        or "max_completion_tokens" not in error
        or not UNSUPPORTED.search(error)
    ):
      return False
    self.token_limit = "max_tokens"
    return True

  def drop_effort(self, error: str) -> bool:
    if not self.effort or not re.search(r"reasoning[._]effort", error):
      return False
    self.effort = {}
    return True

  def shrink_output(self, error: str) -> bool:
    if UNSUPPORTED.search(error):
      return False
    limit = re.search(r"(\d+)\s*\(exclusive\)", error)
    stated = re.search(
        r"at most (\d+)|(\d+), which is the maximum|maximum (?:allowed"
        r" )?(?:number of )?(?:output|"
        r"completion) tokens (?:is |of )?(\d+)",
        error,
        re.I,
    )
    if limit:
      new = int(limit.group(1)) - 1
    elif stated:
      new = int(next(g for g in stated.groups() if g))
    elif re.search(
        r"max_?(completion_)?tokens|maxOutputTokens|output tokens", error, re.I
    ):
      new = self.max_output // 2
    else:
      return False
    if new >= self.max_output or new < MIN_OUTPUT:
      return False
    self.output_ceiling = new
    return True

  def learn_context(self, error: str) -> bool:
    window, prompt = WINDOW_RE.search(error), PROMPT_RE.search(error)
    if window:
      self.context_window = int(next(g for g in window.groups() if g))
    if prompt:
      self.prompt_tokens = int(next(g for g in prompt.groups() if g))
    return bool(prompt and self.context_window)

  def room(self) -> int | None:
    return (
        self.context_window - self.prompt_tokens - CONTEXT_MARGIN
        if self.context_window
        else None
    )

  def output_limit(self) -> int:
    room = self.room()
    return (
        self.output_ceiling
        if room is None
        else max(MIN_OUTPUT, min(self.output_ceiling, room))
    )

  def compact_at(self) -> int:
    if not self.context_window:
      return COMPACT_AT_TOKENS
    room = min(self.output_ceiling, self.context_window // 2)
    return max(
        self.context_window // 4,
        min(COMPACT_AT_TOKENS, self.context_window - room - CONTEXT_MARGIN),
    )

  @staticmethod
  def estimate_tokens_for(messages: list[dict[str, Any]]) -> int:
    total = 0
    for m in messages:
      if m.get("_transient_image"):
        parts = m.get("content") if isinstance(m.get("content"), list) else []
        n_imgs = sum(1 for p in parts if isinstance(p, dict) and p.get("type") == "image_url")
        total += 1600 * max(1, n_imgs)
      else:
        total += (
            len(
                json.dumps({
                    k: v
                    for k, v in m.items()
                    if k != "output_items" and not k.startswith("_")
                })
            )
            // 4
        )
    return total

  async def stream(
      self,
      messages: list[dict[str, Any]],
      tools_list: list[dict[str, Any]],
      tool_choice: str,
      reserve: float,
      head: str | None = None,
  ) -> Reply:
    left = self.session.time_left()
    self.max_output = self.output_limit()
    reply = Reply()

    async def read() -> None:
      if self.responses:
        await self.respond(reply, messages, tools_list, tool_choice)
        return
      idle = self.stream_idle_timeout or None

      def stalled() -> StreamCut:
        return StreamCut(f"no data from the model for {idle:g}s")

      try:
        stream = await asyncio.wait_for(
            client.chat.completions.create(
                model=MODEL,
                messages=marked(messages),
                **(
                    {"tools": tools_list, "tool_choice": tool_choice}
                    if tools_list and tool_choice != "none"
                    else {}
                ),
                stream=True,
                stream_options={"include_usage": True},
                **(
                    {"temperature": 1, "top_p": 1, "stop": None}
                    if GROQ_ENDPOINT
                    else {}
                ),
                **self.effort,
                **{self.token_limit: self.max_output},
            ),
            idle,
        )
      except asyncio.TimeoutError:
        raise stalled() from None
      chunks = stream.__aiter__()
      while True:
        try:
          chunk = await asyncio.wait_for(chunks.__anext__(), idle)
        except StopAsyncIteration:
          break
        except asyncio.TimeoutError:
          with contextlib.suppress(Exception):
            await stream.close()
          raise stalled() from None
        reply.usage = chunk.usage or reply.usage
        if not chunk.choices:
          continue
        delta = chunk.choices[0].delta
        reply.finish = chunk.choices[0].finish_reason or reply.finish
        reply.text += delta.content or ""
        reply.reasoning += (
            getattr(delta, "reasoning_content", None)
            or getattr(delta, "reasoning", None)
            or ""
        )
        reply.extra = merged(reply.extra, extra_fields(delta, DELTA_FIELDS))
        for part in delta.tool_calls or []:
          reply.add_call(part)

    timeout = None if left is None else max(1.0, left - reserve)
    try:
      await asyncio.wait_for(read(), timeout)
    except (asyncio.TimeoutError, asyncio.CancelledError) as exc:
      if head is not None:
        self.session.final_message = (
            visible(head + reply.text) or self.session.final_message
        )
      if isinstance(exc, asyncio.CancelledError):
        raise
      raise CutOff() from None
    except openai.APIError as exc:
      said = {
          "message": getattr(exc, "message", None) or str(exc),
          "type": getattr(exc, "type", None),
          "code": getattr(exc, "code", None),
      }
      if isinstance(exc, openai.APIStatusError) or isinstance(
          stream_error(said), StreamCut
      ):
        raise
      raise StreamBadRequest(said["message"]) from exc
    for n, call in reply.calls.items():
      call["id"] = call["id"] or f"call_{n}_{len(messages)}"
      call["name"] = call["name"].split("<|")[0].strip()
    return reply

  async def respond(
      self,
      reply: Reply,
      messages: list[dict[str, Any]],
      tools_list: list[dict[str, Any]],
      tool_choice: str,
  ) -> None:
    effort = self.effort.get("reasoning_effort")
    stream = await client.responses.create(
        model=MODEL,
        input=response_input(messages),
        **(
            {
                "tools": [
                    {"type": "function", **t["function"], "strict": False}
                    for t in tools_list
                ],
                "tool_choice": tool_choice,
            }
            if tools_list and tool_choice != "none"
            else {}
        ),
        stream=True,
        store=False,
        include=["reasoning.encrypted_content"],
        max_output_tokens=self.max_output,
        **({"reasoning": {"effort": effort}} if effort else {}),
    )
    async for event in stream:
      kind = getattr(event, "type", "")
      if kind == "response.output_text.delta":
        reply.text += event.delta or ""
      elif kind in ("error", "response.failed"):
        raise stream_error(
            getattr(getattr(event, "response", None), "error", None) or event
        )
      elif kind in ("response.completed", "response.incomplete"):
        done = event.response
        items = [i.model_dump(exclude_none=True) for i in done.output or []]
        reply.extra = {"output_items": items}
        reply.text = "".join(
            part.get("text", "")
            for item in items
            if item.get("type") == "message"
            for part in item.get("content") or []
            if part.get("type") == "output_text"
        )
        for item in items:
          if item.get("type") == "function_call":
            reply.calls[len(reply.calls)] = {
                "id": item.get("call_id") or "",
                "name": item.get("name") or "",
                "arguments": item.get("arguments") or "",
                "extra": {},
                "function_extra": {},
            }
        reply.usage = chat_usage(done.usage)
        reason = getattr(done.incomplete_details, "reason", None)
        if kind == "response.completed":
          reply.finish = "tool_calls" if reply.calls else "stop"
        else:
          reply.finish = reason if reason == "content_filter" else "length"

  async def record(
      self, reply: Reply, messages: list[dict[str, Any]]
  ) -> None:
    if reply.usage is None:
      if messages is self.messages:
        self.prompt_tokens = self.estimate_tokens_for(messages)
      return
    if messages is self.messages:
      self.prompt_tokens = reply.usage.prompt_tokens or 0
    await self.report(reply)

  async def report(self, reply: Reply) -> None:
    usage = reply.usage
    if usage is None:
      return
    cached = (
        getattr(
            getattr(usage, "prompt_tokens_details", None), "cached_tokens", 0
        )
        or 0
    )
    await self.session.usage(
        MODEL, usage.prompt_tokens or 0, usage.completion_tokens or 0, cached
    )

  @staticmethod
  def unread_for(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    last = max(
        (n for n, m in enumerate(messages) if m["role"] == "assistant"),
        default=0,
    )
    return [
        m
        for m in messages[last:]
        if m["role"] == "tool" or m.get("_transient_image")
    ]

  async def compact(
      self,
      messages: list[dict[str, Any]],
      force: bool = False,
  ) -> bool:
    """Compacts `messages`, evicting old images/tool outputs and preserving notes."""
    unread = {id(m) for m in self.unread_for(messages)}
    evicted_images = 0
    for idx, m in enumerate(messages):
      if m.get("_transient_image") and id(m) not in unread:
        labels = m.get("_image_labels") or "drawing"
        messages[idx] = {
            "role": "user",
            "content": (
                f"[Earlier visual attachment ({labels}) evicted to save"
                " context; call view_image again if needed.]"
            ),
        }
        evicted_images += 1

    results = [(n, m) for n, m in enumerate(messages) if m["role"] == "tool"]
    cuts = []
    size = max(
        self.estimate_tokens_for(messages),
        self.prompt_tokens if (force and messages is self.messages) else 0,
    )
    for n, m in results if force else results[:-KEEP_RECENT_RESULTS]:
      if force and self.context_window and size <= self.compact_at():
        break
      if isinstance(m.get("content"), str) and len(m["content"]) > 600 and id(m) not in unread:
        size -= (len(m["content"]) - 400) // 4
        m["content"] = (
            m["content"][:400]
            + "\n[... removed to save context; re-run tool if needed ...]"
        )
        cuts.append(n)
    if cuts or evicted_images:
      await self.session.log(
          f"context: trimmed {len(cuts)} old tool results and"
          f" {evicted_images} image(s)"
      )
      est = self.estimate_tokens_for(messages)
      if messages is self.messages:
        self.prompt_tokens = est
      if (
          not force
          or not self.context_window
          or est <= self.compact_at()
      ):
        return True

    cut = len(messages) - 6
    while cut > 3 and (
        messages[cut]["role"] == "tool" or messages[cut].get("_transient_image")
    ):
      cut -= 1
    if cut < 10:
      return bool(cuts or evicted_images)

    try:
      notes = await self.stream(
          messages[:cut]
          + [{"role": "user", "content": prompts.COMPACT_SUMMARY_PROMPT}],
          [],
          "none",
          self.finish_margin,
      )
    except (
        openai.APIError, StreamBadRequest, StreamCut, asyncio.TimeoutError
    ) as exc:
      await self.session.log(
          f"context: summary failed ({str(exc)[:200] or 'out of time'})"
      )
      return bool(cuts or evicted_images)
    await self.report(notes)
    if notes.finish is None:
      return bool(cuts or evicted_images)
    text = visible(notes.text)
    if not text:
      return bool(cuts or evicted_images)
    if notes.finish == "length":
      text += "\n[notes truncated at output limit]"

    scratchpad_block = ""
    if messages is self.messages:
      saved = await self.registry.read_notes()
      if saved and not saved.startswith("(no engineering notes"):
        scratchpad_block = (
            "\n\n--- Persistent /tmp/.ple_scratchpad/notes.md ---\n"
            + tools.clip(saved, 8000)
        )
      gates = await self._gate_ledger()
      if gates != tools.NO_GATES:
        scratchpad_block += (
            "\n\n--- Hard-gate ledger /tmp/.ple_scratchpad/gates.md ---\n"
            + tools.clip(gates, 6000)
        )

    messages[:] = (
        messages[:2]
        + [{
            "role": "user",
            "content": (
                "Handoff notes from compacted earlier turns:\n"
                + text
                + scratchpad_block
            ),
        }]
        + messages[cut:]
    )
    await self.session.log(f"context: compacted {cut - 2} messages into notes")
    if messages is self.messages:
      self.prompt_tokens = self.estimate_tokens_for(messages)
    return True

  def cut_unread(self, messages: list[dict[str, Any]]) -> bool:
    """Truncates unread tool results as a last resort when context overflows."""
    unread = [
        m
        for m in self.unread_for(messages)
        if m["role"] == "tool"
        and isinstance(m.get("content"), str)
        and len(m["content"]) > 2 * UNREAD_KEEP
    ]
    if not unread:
      return False
    share = None
    if self.context_window:
      rest = (
          self.estimate_tokens_for(messages)
          - sum(len(m["content"]) for m in unread) // 4
      )
      share = (self.compact_at() - rest) * 4 // len(unread)
    for m in unread:
      size = len(m["content"])
      keep = size // 2 if share is None or share >= size - 100 else share
      m["content"] = tools.clip(m["content"], max(UNREAD_KEEP, keep))
    if messages is self.messages:
      self.prompt_tokens = self.estimate_tokens_for(messages)
    return True


async def solve(session: taskbridge.Session) -> str:
  """Runs the Plan 2 `Agent` on `session` and returns the final summary."""
  print(
      f"task: workdir={session.workdir}, model={MODEL}, vision={_default_vision()},"
      f" mcp_servers={len(session.mcp_servers)}",
      file=sys.stderr,
  )
  agent = Agent(session)
  try:
    return await agent.run()
  except (asyncio.CancelledError, taskbridge.Cancelled):
    session.final_message = agent._with_final_lint_status(session.final_message)
    raise


if __name__ == "__main__":
  taskbridge.run(solve)
