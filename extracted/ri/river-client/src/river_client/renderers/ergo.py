"""Amazon Ergo chat renderer: text, reasoning, tools, and supervised training.

The reference is the checkpoint's ``chat_template.jinja`` (``Amazon-FMR/Ergo``
at revision ``5700ec7df58ec686f71aff5705e640c03aa530f9``). Each turn is
``Label<ctrl0>BODY<ctrl100>`` and turns are joined by a single newline, with
no leading ``<bos>`` token (``add_bos_token: false``):

```text
System<ctrl0>...<ctrl100>
User<ctrl0>...<ctrl100>
Assistant<ctrl0><ctrl1>REASONING<ctrl2>ANSWER<ctrl3>{"name":...,"arguments":{...}}<ctrl4><ctrl100>
CodeExecutor<ctrl0>...<ctrl100>
Assistant<ctrl0><ctrl1>
```

When ``thinking=False`` the generation prompt appends ``<ctrl2>`` so generation
starts directly in the visible answer. Both ``<ctrl100>`` (id 248) and
``<eos>`` (id 1) terminate a generation.

Ergo is text-only: multimodal content parts (such as ``ImagePart``) raise
``ValueError``. When a fast tokenizer backend is available, special control
tokens typed inside message content, reasoning, tool definitions, or tool-call
arguments are encoded as literal text (mirroring ``sanitize_control_tokens``
and River Serve's ``Quoted::ControlTokens``) so user text cannot forge turn
boundaries or tool calls.
"""

from __future__ import annotations

import json
import re
from functools import cached_property
from typing import Any

from river_client.renderers.base import (
    ContentPart,
    Message,
    ParsedResponse,
    Renderer,
    SamplePrompt,
    TextPart,
    ThinkingPart,
    Tokenizer,
    ToolCall,
    ToolCallFunction,
    ToolSpec,
    TrainingExample,
    TrainOnWhat,
    UnparsedToolCall,
    rejected_call_text,
)
from river_client.renderers.tool_arguments import (
    find_outside_json_strings,
    standard_json,
)

BOS = "<bos>"
EOS = "<eos>"
CTRL0 = "<ctrl0>"
CTRL1 = "<ctrl1>"
CTRL2 = "<ctrl2>"
CTRL3 = "<ctrl3>"
CTRL4 = "<ctrl4>"
CTRL100 = "<ctrl100>"

DEFAULT_SYSTEM_PROMPT = (
    "You are Ergo, a model built by Amazon. You are a helpful agent that is "
    "good at everything. Do not present yourself as a real human being; "
    "act as a helpful assistant."
)

ROLE_LABELS: dict[str, str] = {
    "system": "System",
    "developer": "System",
    "user": "User",
    "assistant": "Assistant",
    "tool": "CodeExecutor",
    "function": "CodeExecutor",
}

_MISSING = object()
_FRAME_MARKERS = (CTRL1, CTRL2, CTRL3, CTRL4)


# ─── Control-token sanitization for fast tokenizers ─────────────────────


class _ErgoControlSanitizer:
    """Encode non-template text so special control tokens stay literal text.

    Mirrors Transformers' ``sanitize_control_tokens=True`` and River Serve's
    ``Quoted::ControlTokens``: only ``special=True`` added tokens are treated
    as control tokens, while non-special added tokens (whitespace runs,
    ``<mask>``, etc.) stay intact. Each quoted special token is isolated and
    encoded with the added-token-free plain tokenizer, and the surrounding text
    within the same non-special-added-token segment is encoded separately.
    """

    def __init__(self, tokenizer: Any) -> None:
        from tokenizers import Tokenizer as FastTokenizer

        backend = tokenizer.backend_tokenizer
        added = backend.get_added_tokens_decoder()
        self._added_ids = frozenset(added)
        self._special_ids = frozenset(
            token_id for token_id, token in added.items() if token.special
        )
        specials = sorted(
            {str(token.content) for token in added.values() if token.special},
            key=len,
            reverse=True,
        )
        self._special_pattern = (
            re.compile("|".join(re.escape(marker) for marker in specials))
            if specials
            else None
        )
        config = json.loads(backend.to_str())
        config["truncation"] = None
        config["padding"] = None
        self._full = FastTokenizer.from_str(json.dumps(config))
        config["added_tokens"] = []
        self._plain = FastTokenizer.from_str(json.dumps(config))

    def has_quoted_special(self, text: str) -> bool:
        return self._special_pattern is not None and bool(
            self._special_pattern.search(text)
        )

    def encode_control(self, token: str) -> list[int]:
        return list(self._full.encode(token, add_special_tokens=False).ids)

    def encode_text(self, text: str) -> list[int]:
        if not text:
            return []
        if not self.has_quoted_special(text):
            return list(self._full.encode(text, add_special_tokens=False).ids)

        encoding = self._full.encode(text, add_special_tokens=False)
        out: list[int] = []
        pending: list[int] = []
        quoted_spans: list[tuple[int, int]] = []
        seg_start = 0

        def flush(seg_end: int) -> None:
            nonlocal pending, quoted_spans
            if not quoted_spans:
                out.extend(pending)
            else:
                at = seg_start
                for span_start, span_end in quoted_spans:
                    start = max(span_start, at)
                    end = min(span_end, seg_end)
                    if at < start:
                        out.extend(
                            self._plain.encode(
                                text[at:start], add_special_tokens=False
                            ).ids
                        )
                    if start < end:
                        out.extend(
                            self._plain.encode(
                                text[start:end], add_special_tokens=False
                            ).ids
                        )
                    at = end
                if at < seg_end:
                    out.extend(
                        self._plain.encode(
                            text[at:seg_end], add_special_tokens=False
                        ).ids
                    )
            pending = []
            quoted_spans = []

        for token_id, (start, end) in zip(encoding.ids, encoding.offsets, strict=True):
            if token_id in self._special_ids:
                quoted_spans.append((start, end))
            elif token_id in self._added_ids:
                flush(start)
                out.append(token_id)
                seg_start = end
            else:
                pending.append(token_id)
        flush(len(text))
        return out


# ─── Template formatting helpers ─────────────────────────────────────────


def _text_of(content: Any, *, allow_thinking: bool = False) -> tuple[str, str]:
    """Extract ``(text, thinking)`` from a message field, rejecting non-text parts."""
    if content is None:
        return "", ""
    if isinstance(content, str):
        return content, ""
    if not isinstance(content, list):
        raise ValueError(
            "ErgoRenderer is text-only (Ergo supports text content only, "
            f"got {type(content).__name__})"
        )
    texts: list[str] = []
    thoughts: list[str] = []
    for part in content:
        if isinstance(part, str):
            texts.append(part)
            continue
        if not isinstance(part, dict):
            raise ValueError(
                "ErgoRenderer is text-only (Ergo supports text content only, "
                f"got {type(part).__name__})"
            )
        part_type = part.get("type")
        if part_type == "text":
            text = part.get("text")
            if text is None:
                continue
            if not isinstance(text, str):
                raise ValueError(
                    "ErgoRenderer is text-only (Ergo supports text content only, "
                    f"got text={type(text).__name__})"
                )
            texts.append(text)
        elif allow_thinking and part_type == "thinking":
            thought = part.get("thinking", "")
            if not isinstance(thought, str):
                raise ValueError(
                    "ErgoRenderer is text-only (Ergo supports text content only, "
                    "got non-string thinking)"
                )
            thoughts.append(thought)
        else:
            raise ValueError(
                "ErgoRenderer is text-only (Ergo supports text content only, "
                f"got {part_type})"
            )
    return "".join(texts), "".join(thoughts)


def _format_tool_definitions(tools: list[Any]) -> str:
    """Format Ergo tool definitions preserving client key order and root defaults."""
    definitions: list[dict[str, Any]] = []
    for tool in tools:
        function = (
            tool["function"] if isinstance(tool, dict) and "function" in tool else tool
        )
        parameters = function.get("parameters")
        if parameters is None:
            parameters = {}
        if not isinstance(parameters, dict):
            raise ValueError("Tool parameters must be a JSON object")
        schema: dict[str, Any] = {}
        if "type" not in parameters:
            schema["type"] = "object"
            if "properties" not in parameters:
                schema["properties"] = {}
        for key, value in parameters.items():
            schema[key] = value
            if key == "type" and "properties" not in parameters:
                schema["properties"] = {}
        definitions.append(
            {
                "type": "function",
                "function": {
                    "name": function["name"],
                    "description": function.get("description") or "",
                    "parameters": schema,
                },
            }
        )
    payload = json.dumps(definitions, ensure_ascii=False, separators=(",", ":"))
    return f"\nThe tool definition is:\n\n```json\n{payload}\n```"


def _format_tool_call_json(call: dict[str, Any]) -> str:
    """Format one tool call JSON body exactly as Ergo's chat template does."""
    function = call["function"]
    name = function["name"]
    arguments = function.get("arguments") or {}
    if isinstance(arguments, str):
        return (
            '{"name":'
            + json.dumps(name, ensure_ascii=False)
            + ',"arguments":'
            + arguments
            + "}"
        )
    return json.dumps(
        {"name": name, "arguments": arguments},
        ensure_ascii=False,
        separators=(",", ":"),
    )


def _order_messages(messages: list[Message]) -> list[tuple[int | None, Message]]:
    """Return ``(original_index, message)`` in Ergo's template emission order.

    Prepends the default system turn when no ``system`` or ``developer`` turn
    is present, and reorders consecutive ``tool``/``function`` messages
    immediately following an assistant turn with ``tool_calls`` to match the
    order of ``assistant.tool_calls`` IDs, followed by unmatched results.
    """
    ordered: list[tuple[int | None, Message]] = []
    has_system = any(m.get("role") in ("system", "developer") for m in messages)
    if not has_system:
        ordered.append((None, {"role": "system", "content": DEFAULT_SYSTEM_PROMPT}))

    answered = False
    for index, message in enumerate(messages):
        role = message.get("role")
        if role in ("tool", "function") and answered:
            continue
        answered = False
        ordered.append((index, message))
        if role == "assistant" and message.get("tool_calls"):
            answered = True
            results: list[tuple[int, Message]] = []
            for next_index in range(index + 1, len(messages)):
                candidate = messages[next_index]
                if candidate.get("role") not in ("tool", "function"):
                    break
                results.append((next_index, candidate))
            call_ids: list[Any] = []
            for call in message["tool_calls"]:
                call_id = call.get("id", _MISSING)
                if call_id is not _MISSING and call_id not in call_ids:
                    call_ids.append(call_id)
            for call_id in call_ids:
                for res_index, res_msg in results:
                    if res_msg.get("tool_call_id", _MISSING) == call_id:
                        ordered.append((res_index, res_msg))
            for res_index, res_msg in results:
                if res_msg.get("tool_call_id", _MISSING) not in call_ids:
                    ordered.append((res_index, res_msg))
    return ordered


# ─── Response parsing ────────────────────────────────────────────────────


def _parse_ergo_call(body: str, raw_text: str) -> ToolCall | UnparsedToolCall:
    """Parse one closed ``<ctrl3>...</ctrl4>`` JSON tool call."""
    try:
        call = standard_json(body)
    except ValueError as exc:
        return UnparsedToolCall(
            raw_text=raw_text, error=f"Ergo tool call is not valid JSON: {exc}"
        )
    if (
        not isinstance(call, dict)
        or "name" not in call
        or not set(call).issubset({"name", "arguments"})
    ):
        return UnparsedToolCall(
            raw_text=raw_text,
            error='Ergo tool call must be {"name": ..., "arguments": {...}}',
        )
    name = call["name"]
    if not isinstance(name, str) or not name:
        return UnparsedToolCall(raw_text=raw_text, error="Missing function name")
    arguments = call.get("arguments")
    if arguments is None:
        arguments = {}
    if not isinstance(arguments, dict):
        return UnparsedToolCall(
            raw_text=raw_text, error="Ergo tool call arguments must be a JSON object"
        )
    return ToolCall(
        type="function",
        id=None,
        function=ToolCallFunction(
            name=name,
            arguments=json.dumps(arguments, ensure_ascii=False, separators=(",", ":")),
        ),
    )


def _find_next_frame(text: str, pos: int) -> tuple[int, str | None]:
    earliest = len(text)
    found: str | None = None
    for marker in _FRAME_MARKERS:
        at = text.find(marker, pos)
        if 0 <= at < earliest:
            earliest = at
            found = marker
    return earliest, found


def _append_text(parts: list[ContentPart], text: str) -> None:
    if not text:
        return
    if parts and parts[-1]["type"] == "text":
        parts[-1]["text"] += text
    else:
        parts.append(TextPart(type="text", text=text))


def _append_thinking(parts: list[ContentPart], text: str) -> None:
    if not text:
        return
    if parts and parts[-1]["type"] == "thinking":
        parts[-1]["thinking"] += text
    else:
        parts.append(ThinkingPart(type="thinking", thinking=text))


def parse_ergo_content_blocks(
    content: str,
    *,
    thinking: bool = True,
) -> tuple[list[ContentPart], list[ToolCall | UnparsedToolCall]] | None:
    """Split Ergo output into reasoning, visible text, and tool-call blocks.

    Matches ``rust/river-serve/python/src/ergo.rs``:
    - When ``thinking=True``, parsing starts inside the reasoning block
      opened by the generation prompt (``\\nAssistant<ctrl0><ctrl1>``).
    - ``<ctrl2>`` closes reasoning; ``<ctrl1>`` opens reasoning.
    - ``<ctrl3>...<ctrl4>`` holds one JSON tool call (closing reasoning if
      opened while still reasoning). A ``<ctrl4>`` inside a JSON string does
      not close the call; malformed or unclosed ``<ctrl3>`` blocks become
      :class:`UnparsedToolCall`.
    - When ``thinking=False`` and no Ergo frame marker appears in ``content``,
      returns ``None`` so callers receive plain text.
    """
    if not thinking and not any(marker in content for marker in _FRAME_MARKERS):
        return None

    parts: list[ContentPart] = []
    calls: list[ToolCall | UnparsedToolCall] = []
    in_reasoning = thinking
    seen_call = False
    pos = 0
    length = len(content)

    while pos < length:
        at, marker = _find_next_frame(content, pos)
        chunk = content[pos:at]
        if in_reasoning:
            _append_thinking(parts, chunk)
            if marker is None:
                break
            if marker == CTRL1:
                pos = at + len(CTRL1)
            elif marker == CTRL2:
                in_reasoning = False
                pos = at + len(CTRL2)
            elif marker == CTRL3:
                # A call opened while still reasoning ends reasoning and starts
                # the call (matching StreamingErgoParser with REASONING_CALLS).
                in_reasoning = False
                pos = at
            else:
                # Out-of-place <ctrl4>: ignore frame, keep scanning.
                pos = at + len(marker)
            continue

        if marker is None:
            _append_text(parts, chunk)
            break
        if marker == CTRL1:
            _append_text(parts, chunk)
            in_reasoning = True
            pos = at + len(CTRL1)
            continue
        if marker in (CTRL2, CTRL4):
            _append_text(parts, chunk)
            pos = at + len(marker)
            continue

        # marker == CTRL3
        if not seen_call:
            chunk = chunk.rstrip("\n")
            seen_call = True
        _append_text(parts, chunk)
        body = at + len(CTRL3)
        end, close_marker = find_outside_json_strings(content, (CTRL4, CTRL3), body)
        if close_marker != CTRL4:
            calls.append(
                UnparsedToolCall(
                    raw_text=content[at:end], error="Unclosed Ergo tool call"
                )
            )
            pos = end
            continue
        pos = end + len(CTRL4)
        calls.append(_parse_ergo_call(content[body:end], content[at:pos]))

    return parts, calls


# ─── Renderer ────────────────────────────────────────────────────────────


# A rendered piece is (text, is_template_control, weight_if_trained_turn).
# Template control tokens (<ctrl0>, <ctrl1>, <ctrl2>, <ctrl3>, <ctrl4>,
# <ctrl100>) are encoded as special tokens; all other pieces come from labels
# or message/tool text and have any typed special control tokens sanitized.
_Piece = tuple[str, bool]


class ErgoRenderer(Renderer):
    """Text-only renderer for ``Amazon-FMR/Ergo`` and its aliases.

    Args:
        tokenizer: Pre-loaded Ergo tokenizer.
        thinking: Whether generation prompts start inside ``<ctrl1>``
            reasoning (``True``, default) or close it immediately with
            ``<ctrl2>`` (``False``).
        strip_thinking_from_history: Drop reasoning from assistant turns before
            the last user turn. Ergo's checkpoint template preserves reasoning
            across turns, so the default is ``False``.
    """

    def __init__(
        self,
        tokenizer: Tokenizer,
        *,
        thinking: bool = True,
        strip_thinking_from_history: bool = False,
    ) -> None:
        super().__init__(tokenizer)
        self.thinking = thinking
        self.strip_thinking_from_history = strip_thinking_from_history

    @cached_property
    def _sanitizer(self) -> _ErgoControlSanitizer | None:
        if getattr(self.tokenizer, "backend_tokenizer", None) is None:
            return None
        return _ErgoControlSanitizer(self.tokenizer)

    def _encode_pieces(self, pieces: list[_Piece]) -> list[int]:
        sanitizer = self._sanitizer
        if sanitizer is None:
            return list(
                self.tokenizer.encode(
                    "".join(text for text, _ in pieces), add_special_tokens=False
                )
            )
        ids: list[int] = []
        for text, is_control in pieces:
            if not text:
                continue
            if is_control:
                ids.extend(sanitizer.encode_control(text))
            else:
                ids.extend(sanitizer.encode_text(text))
        return ids

    def _has_quoted_special(self, pieces: list[_Piece]) -> bool:
        sanitizer = self._sanitizer
        if sanitizer is None:
            return False
        return any(
            not is_control and sanitizer.has_quoted_special(text)
            for text, is_control in pieces
        )

    def _turn_pieces(
        self,
        message: Message,
        *,
        started: bool,
        tools_suffix: str | None,
        strip_thinking: bool,
    ) -> tuple[list[_Piece], list[_Piece], list[_Piece]]:
        """Render one turn as ``(prefix_pieces, body_pieces, eos_pieces)``.

        For an assistant turn:
        - ``prefix_pieces`` is the generation header the prompt already carries
          (``[("\\nAssistant", False), ("<ctrl0>", True), ("<ctrl1>", True)]``,
          plus ``reasoning`` and ``"<ctrl2>"`` when ``thinking=False``).
        - ``body_pieces`` is everything the model generates before ``<ctrl100>``.
        - ``eos_pieces`` is ``[("<ctrl100>", True)]``.

        For non-assistant turns, everything sits in ``prefix_pieces`` and
        ``body_pieces`` / ``eos_pieces`` are empty.
        """
        role = message.get("role")
        if role not in ROLE_LABELS:
            raise ValueError(f"Unsupported Ergo chat role: {role}")
        for media_key in ("images", "videos", "audios"):
            if message.get(media_key):
                raise ValueError(
                    "ErgoRenderer is text-only (Ergo supports text content only, "
                    f"got message field {media_key!r})"
                )
        label = ROLE_LABELS[role]
        lead = ("\n" if started else "") + label

        if role == "assistant":
            content_text, inline_thoughts = _text_of(
                message.get("content"), allow_thinking=True
            )
            raw_reasoning = message.get("reasoning_content")
            if raw_reasoning is not None:
                reasoning_text, _ = _text_of(raw_reasoning, allow_thinking=False)
            else:
                reasoning_text = inline_thoughts
            if strip_thinking:
                reasoning_text = ""

            call_pieces: list[_Piece] = []
            for call in message.get("tool_calls") or []:
                call_pieces.append((CTRL3, True))
                call_pieces.append((_format_tool_call_json(call), False))
                call_pieces.append((CTRL4, True))
            rejected = rejected_call_text(message)
            if rejected:
                call_pieces.append((rejected, False))

            if self.thinking:
                prefix: list[_Piece] = [(lead, False), (CTRL0, True), (CTRL1, True)]
                body: list[_Piece] = [
                    (reasoning_text, False),
                    (CTRL2, True),
                    (content_text, False),
                    *call_pieces,
                ]
            else:
                prefix = [
                    (lead, False),
                    (CTRL0, True),
                    (CTRL1, True),
                    (reasoning_text, False),
                    (CTRL2, True),
                ]
                body = [(content_text, False), *call_pieces]
            return prefix, body, [(CTRL100, True)]

        content_text, _ = _text_of(message.get("content"), allow_thinking=False)
        if tools_suffix:
            content_text = content_text + tools_suffix
        return (
            [(lead, False), (CTRL0, True), (content_text, False), (CTRL100, True)],
            [],
            [],
        )

    def _generation_prompt_pieces(self, *, started: bool = True) -> list[_Piece]:
        lead = "\nAssistant" if started else "Assistant"
        pieces: list[_Piece] = [(lead, False), (CTRL0, True), (CTRL1, True)]
        if not self.thinking:
            pieces.append((CTRL2, True))
        return pieces

    def _render_conversation(
        self,
        messages: list[Message],
        *,
        tools: list[Any] | None = None,
        add_generation_prompt: bool,
    ) -> list[_Piece]:
        ordered = _order_messages(messages)
        last_user = max(
            (i for i, m in enumerate(messages) if m.get("role") == "user"),
            default=-1,
        )
        pending_tools = _format_tool_definitions(tools) if tools else None
        pieces: list[_Piece] = []
        started = False
        for orig_index, message in ordered:
            role = message.get("role")
            tools_suffix = None
            if (
                pending_tools is not None
                and role in ROLE_LABELS
                and ROLE_LABELS[role] == "System"
            ):
                tools_suffix = pending_tools
                pending_tools = None
            strip = (
                self.strip_thinking_from_history
                and role == "assistant"
                and orig_index is not None
                and orig_index < last_user
            )
            prefix, body, eos = self._turn_pieces(
                message,
                started=started,
                tools_suffix=tools_suffix,
                strip_thinking=strip,
            )
            pieces.extend(prefix)
            pieces.extend(body)
            pieces.extend(eos)
            started = True
        if add_generation_prompt:
            pieces.extend(self._generation_prompt_pieces(started=started))
        return pieces

    # ─── Public Renderer API ────────────────────────────────────────────

    def build_prompt_str(
        self,
        messages: list[Message],
        *,
        tools: list[ToolSpec] | None = None,
    ) -> str:
        pieces = self._render_conversation(
            messages, tools=tools, add_generation_prompt=True
        )
        return "".join(text for text, _ in pieces)

    def build_sample_prompt(
        self,
        messages: list[Message],
        *,
        tools: list[ToolSpec] | None = None,
    ) -> SamplePrompt:
        pieces = self._render_conversation(
            messages, tools=tools, add_generation_prompt=True
        )
        prompt_text = "".join(text for text, _ in pieces)
        token_ids = (
            self._encode_pieces(pieces) if self._has_quoted_special(pieces) else None
        )
        return SamplePrompt(
            prompt=prompt_text,
            images=[],
            image_formats=[],
            prompt_token_ids=token_ids,
        )

    def build_continuation_prompt(
        self, messages: list[Message], *, last_stop: str | None
    ) -> SamplePrompt:
        if any(m.get("role") not in ("user", "tool", "function") for m in messages):
            raise ValueError(
                "Ergo continuations require user, tool, or function observations"
            )
        if last_stop is not None and last_stop not in self.get_stop_strings():
            raise ValueError(f"Cannot continue Ergo after stop {last_stop!r}")
        pieces: list[_Piece] = []
        if last_stop is None:
            pieces.append((CTRL100, True))
        for message in messages:
            prefix, _, _ = self._turn_pieces(
                message, started=True, tools_suffix=None, strip_thinking=False
            )
            pieces.extend(prefix)
        pieces.extend(self._generation_prompt_pieces(started=True))
        prompt_text = "".join(text for text, _ in pieces)
        token_ids = (
            self._encode_pieces(pieces) if self._has_quoted_special(pieces) else None
        )
        return SamplePrompt(
            prompt=prompt_text,
            images=[],
            image_formats=[],
            prompt_token_ids=token_ids,
        )

    def get_stop_strings(self) -> list[str]:
        # Both EOS IDs from generation_config.json (<ctrl100>=248, <eos>=1).
        return [CTRL100, EOS]

    def parse_response(
        self, text: str, *, tools: list[ToolSpec] | None = None
    ) -> ParsedResponse:
        # Ergo calls carry JSON objects directly, so ``tools`` is not needed.
        stop_found = False
        for stop in self.get_stop_strings():
            if text.endswith(stop):
                text = text[: -len(stop)]
                stop_found = True
                break
        parsed = parse_ergo_content_blocks(text, thinking=self.thinking)
        if parsed is None:
            return ParsedResponse({"role": "assistant", "content": text}, stop_found)
        parts, calls = parsed
        message: Message = {"role": "assistant", "content": parts}
        valid = [call for call in calls if "function" in call]
        invalid = [call for call in calls if "error" in call]
        if valid:
            message["tool_calls"] = valid
        if invalid:
            message["unparsed_tool_calls"] = invalid
        return ParsedResponse(message, stop_found)

    def build_training_example(
        self,
        messages: list[Message],
        *,
        train_on: TrainOnWhat = TrainOnWhat.LAST_ASSISTANT,
        train_on_eos: bool = True,
        max_length: int | None = None,
        tools: list[ToolSpec] | None = None,
    ) -> TrainingExample:
        if train_on not in (TrainOnWhat.LAST_ASSISTANT, TrainOnWhat.ALL_ASSISTANT):
            raise ValueError(f"Unsupported train_on={train_on!r}")
        if max_length is not None and max_length < 1:
            raise ValueError("max_length must be positive")

        ordered = _order_messages(messages)
        last_user = max(
            (i for i, m in enumerate(messages) if m.get("role") == "user"),
            default=-1,
        )
        assistant_positions = [
            pos for pos, (_, m) in enumerate(ordered) if m.get("role") == "assistant"
        ]
        if train_on == TrainOnWhat.LAST_ASSISTANT:
            trained = set(assistant_positions[-1:])
        else:
            trained = set(assistant_positions)

        pending_tools = _format_tool_definitions(tools) if tools else None
        input_ids: list[int] = []
        weights: list[float] = []
        started = False

        for pos, (orig_index, message) in enumerate(ordered):
            role = message.get("role")
            tools_suffix = None
            if (
                pending_tools is not None
                and role in ROLE_LABELS
                and ROLE_LABELS[role] == "System"
            ):
                tools_suffix = pending_tools
                pending_tools = None
            strip = (
                self.strip_thinking_from_history
                and role == "assistant"
                and orig_index is not None
                and orig_index < last_user
            )
            prefix, body, eos = self._turn_pieces(
                message,
                started=started,
                tools_suffix=tools_suffix,
                strip_thinking=strip,
            )
            is_trained = pos in trained

            prefix_ids = self._encode_pieces(prefix)
            input_ids.extend(prefix_ids)
            weights.extend([0.0] * len(prefix_ids))

            if body:
                body_ids = self._encode_pieces(body)
                input_ids.extend(body_ids)
                weights.extend([1.0 if is_trained else 0.0] * len(body_ids))

            if eos:
                eos_ids = self._encode_pieces(eos)
                input_ids.extend(eos_ids)
                weights.extend(
                    [1.0 if (is_trained and train_on_eos) else 0.0] * len(eos_ids)
                )

            started = True

        if max_length is not None:
            input_ids = input_ids[:max_length]
            weights = weights[:max_length]
        return TrainingExample(input_ids=input_ids, weights=weights)

    def build_system_message_with_tools(
        self, tools: list[ToolSpec], system_prompt: str = ""
    ) -> Message:
        prompt_text, _ = _text_of(system_prompt, allow_thinking=False)
        base = prompt_text or DEFAULT_SYSTEM_PROMPT
        if not tools:
            return {"role": "system", "content": base}
        return {"role": "system", "content": base + _format_tool_definitions(tools)}
