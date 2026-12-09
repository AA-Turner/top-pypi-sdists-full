"""Qwen4 chat and vision-language renderer.

Implements the Qwen4 chat encoding protocol (``encoding_qwen4.py``) with exact
segment-level anti-injection tokenization, reasoning-effort control, tool-result
reordering, tight ``<think>...</think>`` blocks, XML tool calls, and
``Qwen2VLImageProcessor``-compatible vision chunk rendering.
"""

from __future__ import annotations

import copy
import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any, Literal, cast

from river_client.images import Image
from river_client.renderers.base import (
    ContentPart,
    ImageChunk,
    ImagePart,
    Message,
    ParsedResponse,
    Renderer,
    SamplePrompt,
    ThinkingPart,
    Tokenizer,
    ToolCall,
    ToolCallFunction,
    ToolSpec,
    TrainingExample,
    TrainOnWhat,
    UnparsedToolCall,
    _ChunkBuilder,
    _truncate_chunks_to_length,
    append_visible_text,
    image_part,
    image_part_size,
    parsed_text_content,
    rejected_call_text,
)
from river_client.renderers.qwen3_vl import (
    IMAGE_PAD,
    VISION_END,
    VISION_START,
    _validate_image_part_renderable,
    smart_resize,
)
from river_client.renderers.tool_arguments import (
    _MAX_JSON_DEPTH,
    ToolArguments,
    warn_untyped_without_tools,
)

# ─── Canonical control-token strings ─────────────────────────────────────

IM_START = "<|im_start|>"
IM_END = "<|im_end|>"
ENDOFTEXT = "<|endoftext|>"
THINK_OPEN = "<think>"
THINK_CLOSE = "</think>"
TOOL_CALL_OPEN = "<tool_call>"
TOOL_CALL_CLOSE = "</tool_call>"
VIDEO_PAD = "<|video_pad|>"
AUDIO_START = "<|audio_start|>"
AUDIO_END = "<|audio_end|>"
AUDIO_PAD = "<|audio_pad|>"

SUPPORTED_ROLES = ("system", "user", "assistant", "tool")
SUPPORTED_REASONING_EFFORTS: tuple[Literal["xhigh", "high", "low", "off"], ...] = (
    "xhigh",
    "high",
    "low",
    "off",
)

QWEN4_REASONING_EFFORT_INSTRUCTIONS: dict[str, str] = {
    effort: f"Reasoning effort is set to {effort}."
    for effort in SUPPORTED_REASONING_EFFORTS
}

_THINKING_MAPPING: dict[tuple[bool | None, str | None], str | None] = {
    (None, None): "high",
    (None, "off"): "off",
    (None, "low"): "low",
    (None, "high"): "high",
    (None, "xhigh"): "xhigh",
    (False, None): "off",
    (False, "off"): "off",
    (False, "low"): None,
    (False, "high"): None,
    (False, "xhigh"): None,
    (True, None): "high",
    (True, "off"): None,
    (True, "low"): "low",
    (True, "high"): "high",
    (True, "xhigh"): "xhigh",
}


def normalize_qwen4_thinking_controls(
    thinking: bool | None = None,
    reasoning_effort: str | None = None,
) -> str:
    """Validate and resolve ``(thinking, reasoning_effort)`` to effective effort.

    Matches ``Qwen4ChatEncoder.normalize_thinking_controls``:
    - Default (both ``None``) is ``"high"`` (NOT ``"xhigh"``).
    - ``thinking=False`` with ``reasoning_effort=None`` or ``"off"`` -> ``"off"``.
    - Conflicting pairs (``thinking=False`` with ``low/high/xhigh``, or
      ``thinking=True`` with ``"off"``) raise ``ValueError``.
    """
    if thinking is not None and not isinstance(thinking, bool):
        raise ValueError(
            f"unsupported enable_thinking value: {thinking!r}, "
            "expected True, False, or None"
        )
    if (
        reasoning_effort is not None
        and reasoning_effort not in SUPPORTED_REASONING_EFFORTS
    ):
        raise ValueError(
            f"unsupported reasoning_effort value: {reasoning_effort!r}, "
            f"expected one of {SUPPORTED_REASONING_EFFORTS}"
        )
    effective = _THINKING_MAPPING.get((thinking, reasoning_effort))
    if effective is None:
        raise ValueError(
            f"conflict thinking settings: enable_thinking={thinking!r} "
            f"reasoning_effort={reasoning_effort!r}"
        )
    return effective


@dataclass
class _Segment:
    """One contiguous rendered chunk with its special-token and loss policy."""

    text: str
    allow_special: bool
    trainable: bool = False
    image_part: ImagePart | None = None


class _SegmentTokenizer:
    """Tokenize segments with exact ``allow_special`` control.

    Supports both ``Qwen4Tokenizer`` (which natively exposes
    ``tokenize_segment(text, allow_special=bool)``) and Hugging Face
    ``PreTrainedTokenizerFast`` (built from ``tokenizer-compat/tokenizer.json``),
    where ``allow_special=False`` runs on a private copy of the Rust backend
    tokenizer with ``added_tokens`` stripped.
    """

    def __init__(self, tokenizer: Tokenizer) -> None:
        self._tokenizer = tokenizer
        self._native = getattr(tokenizer, "tokenize_segment", None)
        self._fast_full: Any = None
        self._fast_plain: Any = None
        if self._native is None:
            backend = getattr(tokenizer, "backend_tokenizer", None)
            if backend is not None:
                from tokenizers import Tokenizer as FastBackend

                config = json.loads(backend.to_str())
                config["truncation"] = None
                config["padding"] = None
                self._fast_full = FastBackend.from_str(json.dumps(config))
                config["added_tokens"] = []
                self._fast_plain = FastBackend.from_str(json.dumps(config))

    def encode_segment(self, text: str, *, allow_special: bool) -> list[int]:
        if not text:
            return []
        if self._native is not None:
            return list(self._native(text, allow_special=allow_special))
        if self._fast_full is not None and self._fast_plain is not None:
            backend = self._fast_full if allow_special else self._fast_plain
            return list(backend.encode(text, add_special_tokens=False).ids)
        return list(self._tokenizer.encode(text, add_special_tokens=False))


# ─── Tool schema normalization & tool-call parsing ───────────────────────


def _normalize_tools(tools: list[Any] | None) -> list[dict[str, Any]]:
    """Normalize flat or OpenAI-wrapped tool specs into OpenAI function form."""
    if not tools:
        return []
    out: list[dict[str, Any]] = []
    for tool in tools:
        if (
            isinstance(tool, dict)
            and tool.get("type") == "function"
            and "function" in tool
        ):
            out.append(tool)
        elif isinstance(tool, dict) and "function" in tool:
            out.append({"type": "function", "function": tool["function"]})
        elif isinstance(tool, dict):
            out.append({"type": "function", "function": tool})
        else:
            raise ValueError(f"unsupported tool spec: {tool!r}")
    return out


def _normalize_tools_for_parsing(tools: list[Any] | None) -> list[ToolSpec] | None:
    """Unwrap flat or OpenAI-wrapped tool specs for :class:`ToolArguments`."""
    if tools is None:
        return None
    specs: list[ToolSpec] = []
    for wrapped in _normalize_tools(tools):
        fn = wrapped["function"]
        if not isinstance(fn, dict) or not isinstance(fn.get("name"), str):
            raise ValueError(f"unsupported tool spec: {wrapped!r}")
        if "parameters" in fn:
            specs.append(cast(ToolSpec, fn))
        else:
            specs.append(cast(ToolSpec, {**fn, "parameters": {"type": "object"}}))
    return specs


def _strip_edge_newlines(value: str) -> str:
    """Drop one structural framing newline from each end of a parameter value."""
    if value.startswith("\r\n"):
        value = value[2:]
        if value.endswith("\r\n"):
            value = value[:-2]
        elif value.endswith("\n"):
            value = value[:-1]
        return value
    if value.startswith("\n"):
        value = value[1:]
    if value.endswith("\n"):
        value = value[:-1]
    return value


_FORBIDDEN_RAW_STR_TAGS = ("<parameter=", "</parameter>", "</function>")
_EMBEDDED_COMPOSITE_TAGS = (
    "<parameter=",
    "</parameter>",
    "</function>",
    TOOL_CALL_OPEN,
    TOOL_CALL_CLOSE,
)
_COMPOSITE_NOT = "not_composite"
_COMPOSITE_COMPLETE = "complete"
_COMPOSITE_UNSAFE = "unsafe_composite"


def _scan_json_composite(text: str, start: int, limit: int) -> tuple[str, int | None]:
    """Scan ``{...}`` or ``[...]`` starting at ``start``.

    Returns ``("ok", end_idx)`` on a balanced composite within
    ``_MAX_JSON_DEPTH``, ``("unquoted_delimiter", delim_idx)`` if an unquoted
    Qwen4 structural tag appears before brackets balance, or ``(reason, None)``
    where ``reason`` is ``"depth"``, ``"mismatch"``, ``"unclosed_quote"``, or
    ``"unclosed_bracket"``.
    """
    if start >= limit or text[start] not in ("{", "["):
        return "not_started", None
    stack: list[str] = []
    in_string = False
    escaped = False
    for idx in range(start, limit):
        ch = text[idx]
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            elif ch in ("\n", "\r"):
                return "unclosed_quote", None
            continue
        if ch == "<" and (
            text.startswith("</parameter>", idx)
            or text.startswith("<parameter=", idx)
            or text.startswith("</function>", idx)
            or text.startswith(TOOL_CALL_OPEN, idx)
            or text.startswith(TOOL_CALL_CLOSE, idx)
        ):
            return "unquoted_delimiter", idx
        if ch == '"':
            in_string = True
        elif ch == "{":
            stack.append("}")
            if len(stack) > _MAX_JSON_DEPTH:
                return "depth", None
        elif ch == "[":
            stack.append("]")
            if len(stack) > _MAX_JSON_DEPTH:
                return "depth", None
        elif ch in ("}", "]"):
            if not stack or stack[-1] != ch:
                return "mismatch", None
            stack.pop()
            if not stack:
                return "ok", idx + 1
    if in_string:
        return "unclosed_quote", None
    return "unclosed_bracket", None


def _try_scan_json_param(
    text: str,
    val_start: int,
    limit: int,
    key: str,
    decoder: ToolArguments,
    *,
    allow_end_as_fn_close: bool,
) -> tuple[str, Any, int]:
    """Classify a parameter value as ``not_composite``, ``complete``, or ``unsafe_composite``.

    Only ``not_composite`` callers may fall back to plain XML tag-delimiter
    scanning. Any malformed bracket, nesting deeper than ``_MAX_JSON_DEPTH``,
    unclosed quote, or unusable closer on an attempted composite returns
    ``unsafe_composite`` so the entire tool call is rejected rather than
    fabricating partial/extra arguments from tags inside quoted JSON.
    """
    probe_start = val_start
    while probe_start < limit and text[probe_start] in " \t\r\n":
        probe_start += 1
    if probe_start >= limit or text[probe_start] not in ("{", "["):
        return _COMPOSITE_NOT, None, val_start

    admits_comp = decoder.key_admits_composite(key)
    admits_str = decoder.key_admits_strings(key)

    status, span_pos = _scan_json_composite(text, probe_start, limit)
    if status == "ok" and span_pos is not None:
        after_ws = span_pos
        while after_ws < limit and text[after_ws] in " \t\r\n":
            after_ws += 1

        if (
            text.startswith("</parameter>", after_ws)
            and after_ws + len("</parameter>") <= limit
        ):
            next_pos = after_ws + len("</parameter>")
        elif text.startswith("<parameter=", after_ws):
            next_pos = after_ws
        elif text.startswith("</function>", after_ws) or (
            allow_end_as_fn_close and after_ws == limit
        ):
            next_pos = after_ws
        else:
            if admits_str:
                close_at = text.find("</parameter>", probe_start, limit)
                if close_at >= 0 and not any(
                    tag in text[probe_start:close_at]
                    for tag in _EMBEDDED_COMPOSITE_TAGS
                ):
                    return _COMPOSITE_NOT, None, val_start
            return _COMPOSITE_UNSAFE, None, val_start

        decoded = decoder.decode(key, _strip_edge_newlines(text[val_start:after_ws]))
        return _COMPOSITE_COMPLETE, decoded, next_pos

    if status == "depth":
        return _COMPOSITE_UNSAFE, None, val_start

    if not admits_comp and admits_str:
        close_at = text.find("</parameter>", probe_start, limit)
        if close_at >= 0 and not any(
            tag in text[probe_start:close_at] for tag in _EMBEDDED_COMPOSITE_TAGS
        ):
            sub_status, _ = _scan_json_composite(text, probe_start, close_at)
            if sub_status != "unclosed_quote" or text[close_at - 1] in "\r\n":
                return _COMPOSITE_NOT, None, val_start
        return _COMPOSITE_UNSAFE, None, val_start

    if status in ("mismatch", "unclosed_quote"):
        return _COMPOSITE_UNSAFE, None, val_start

    close_at = (
        span_pos
        if (
            status == "unquoted_delimiter"
            and span_pos is not None
            and text.startswith("</parameter>", span_pos)
        )
        else text.find("</parameter>", probe_start, limit)
        if status == "unclosed_bracket"
        else -1
    )
    if close_at < 0:
        return _COMPOSITE_UNSAFE, None, val_start
    prefix = text[probe_start:close_at]
    if any(tag in prefix for tag in _EMBEDDED_COMPOSITE_TAGS):
        return _COMPOSITE_UNSAFE, None, val_start
    if status == "unclosed_bracket":
        sub_status, _ = _scan_json_composite(text, probe_start, close_at)
        if sub_status != "unclosed_bracket":
            return _COMPOSITE_UNSAFE, None, val_start
    if admits_str:
        decoded = decoder.decode(key, _strip_edge_newlines(text[val_start:close_at]))
        return _COMPOSITE_COMPLETE, decoded, close_at + len("</parameter>")
    tail_ws = close_at + len("</parameter>")
    while tail_ws < limit and text[tail_ws] in " \t\r\n":
        tail_ws += 1
    if not (
        text.startswith("</function>", tail_ws)
        or (allow_end_as_fn_close and tail_ws == limit)
    ):
        return _COMPOSITE_UNSAFE, None, val_start
    decoded = decoder.decode(key, _strip_edge_newlines(text[val_start:close_at]))
    return _COMPOSITE_COMPLETE, decoded, close_at + len("</parameter>")


def _parse_qwen4_function_body(
    tool_call_body: str,
    normalized_tools: list[ToolSpec] | None,
) -> tuple[str, dict[str, Any]] | str:
    """Parse ``<function=NAME>...</function>`` inside a ``<tool_call>`` block.

    Validates the full block structure character-by-character: any stray text
    outside ``<function=...>`` or ``<parameter=...>`` tags, unclosed/malformed
    tags, empty names, or duplicate parameter names return an error string so
    callers reject the whole block rather than emitting a partial call.
    JSON-valued object/array parameters are scanned with JSON string/bracket
    awareness so markup inside JSON string literals never splits a parameter.
    """
    stripped = tool_call_body.strip()
    if not stripped.startswith("<function="):
        return "No <function=...> in tool call"
    name_end = stripped.find(">", len("<function="))
    if name_end < 0:
        return "Malformed <function=...> tag"
    raw_name = stripped[len("<function=") : name_end]
    if "\n" in raw_name or "\r" in raw_name or "<" in raw_name:
        return "Malformed <function=...> tag"
    func_name = raw_name.strip()
    if not func_name:
        return "Missing function name"

    if not stripped.endswith("</function>"):
        return "Missing or malformed </function> tag"
    fn_close = len(stripped) - len("</function>")
    if fn_close < name_end + 1:
        return "Missing or malformed </function> tag"

    params_str = stripped[name_end + 1 : fn_close]
    decoder = ToolArguments(normalized_tools, func_name)
    arguments: dict[str, Any] = {}
    pos = 0
    end = len(params_str)
    while pos < end:
        while pos < end and params_str[pos] in " \t\r\n":
            pos += 1
        if pos == end:
            break
        if not params_str.startswith("<parameter=", pos):
            return "Malformed content inside <function=...> block"
        key_start = pos + len("<parameter=")
        key_end = params_str.find(">", key_start)
        if key_end < 0:
            return "Malformed <parameter=...> tag"
        raw_key = params_str[key_start:key_end]
        if "\n" in raw_key or "\r" in raw_key or "<" in raw_key:
            return "Malformed <parameter=...> tag"
        key = raw_key.strip()
        if not key:
            return "Missing parameter name"
        if key in arguments:
            return f"Duplicate Qwen4 parameter: {key}"

        val_start = key_end + 1
        comp_state, comp_val, comp_pos = _try_scan_json_param(
            params_str,
            val_start,
            end,
            key,
            decoder,
            allow_end_as_fn_close=True,
        )
        if comp_state == _COMPOSITE_UNSAFE:
            return f"Malformed or over-depth JSON composite for parameter: {key}"
        if comp_state == _COMPOSITE_COMPLETE:
            arguments[key] = comp_val
            pos = comp_pos
            continue

        candidates = [
            (idx, tag)
            for tag in ("</parameter>", "<parameter=", "</function>")
            if (idx := params_str.find(tag, val_start)) >= 0
        ]
        if candidates:
            hit_at, hit_tag = min(candidates, key=lambda item: item[0])
            raw_val = params_str[val_start:hit_at]
            pos = hit_at + len("</parameter>") if hit_tag == "</parameter>" else hit_at
        else:
            raw_val = params_str[val_start:]
            pos = end
        arguments[key] = decoder.decode(key, _strip_edge_newlines(raw_val))

    return func_name, arguments


def _consume_rejected_unsafe_composite_call(
    content: str,
    probe_start: int,
    *,
    require_fn_close: bool = True,
) -> int:
    """Find the safe end of an outer ``<tool_call>`` rejected for an unsafe composite.

    If a balanced ``{...}`` / ``[...]`` composite is simply truncated right
    before EOF or the next top-level ``<tool_call>`` (with only whitespace in
    between), ends the unclosed block at ``after_ws`` so unclosed-call
    round-trips never swallow a following valid call. Otherwise scans forward
    tracking JSON string quotes (and bracket depth when ``require_fn_close`` is
    ``False``) so any ``<tool_call>``, ``</tool_call>``, or ``</function>``
    inside quoted JSON strings is consumed inside the rejected block and never
    executed.
    """
    end = len(content)
    status, json_end = _scan_json_composite(content, probe_start, end)
    if status == "ok" and json_end is not None:
        after_ws = json_end
        while after_ws < end and content[after_ws] in " \t\r\n":
            after_ws += 1
        if after_ws == end or content.startswith(TOOL_CALL_OPEN, after_ws):
            return after_ws
    in_string = False
    escaped = False
    open_brackets = 0
    idx = probe_start
    while idx < end:
        ch = content[idx]
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            idx += 1
            continue
        if ch == '"':
            in_string = True
            idx += 1
            continue
        if ch in ("{", "["):
            open_brackets += 1
            idx += 1
            continue
        if ch in ("}", "]"):
            if open_brackets > 0:
                open_brackets -= 1
            idx += 1
            continue
        if content.startswith(TOOL_CALL_OPEN, idx):
            return end
        if content.startswith(TOOL_CALL_CLOSE, idx):
            if not require_fn_close and open_brackets == 0:
                return idx + len(TOOL_CALL_CLOSE)
            return end
        if require_fn_close and content.startswith("</function>", idx):
            ws = idx + len("</function>")
            while ws < end and content[ws] in " \t\r\n":
                ws += 1
            if content.startswith(TOOL_CALL_CLOSE, ws):
                return ws + len(TOOL_CALL_CLOSE)
            return end
        idx += 1
    return end


def _scan_tag_header(content: str, start: int, end: int) -> tuple[str, str, int]:
    """Scan ``<function=...`` or ``<parameter=...`` starting after ``=``.

    First checks whether ``>`` closes the header cleanly before ``<``, ``\\n``,
    or ``\\r`` so valid names such as ``filters[0]``, ``field{a}``, and
    ``field"quoted`` round-trip identically to the renderer and token parser.
    Enters composite/quote-aware recovery only once the header is established
    as malformed or incomplete.
    """
    term_idx = -1
    term_ch = ""
    for idx in range(start, end):
        ch = content[idx]
        if ch in (">", "<", "\n", "\r"):
            term_idx = idx
            term_ch = ch
            break
    if term_idx < 0:
        return "unclosed", "", end
    if term_ch == ">":
        return "ok", content[start:term_idx].strip(), term_idx + 1

    for idx in range(start, term_idx):
        ch = content[idx]
        if ch in ("{", "["):
            return "malformed_reenter", "", idx
        if ch == '"':
            return "malformed_quote", "", idx
    if term_ch == "<":
        return "malformed_reenter", "", term_idx

    for idx in range(term_idx + 1, end):
        ch = content[idx]
        if ch == ">":
            return "malformed_value", "", idx + 1
        if ch in ("<", "{", "["):
            return "malformed_reenter", "", idx
        if ch == '"':
            return "malformed_quote", "", idx
    return "unclosed", "", end


def _scan_plain_param_value(
    content: str, val_start: int, end: int
) -> tuple[int, str, int, bool, bool]:
    """Scan a non-composite parameter value up to its closing Qwen4 delimiter.

    Never seeks a matching ``}`` or ``]`` across unquoted parameter, function, or
    tool-call tags, so ordinary string values such as ``"prefix ["`` and
    ``"index = values[0"`` stop at their own ``</parameter>``. Quoted strings
    inside embedded ``{...}`` / ``[...]`` spans still protect quoted tag markers;
    an unescaped raw newline resets an ordinary unmatched quote unless a tag
    marker was already consumed inside that unclosed quote (which fails closed).
    """
    bracket_depth = 0
    in_quote = False
    escaped = False
    saw_marker_in_quote = False
    saw_xml_delim_in_quote = False
    first_unquoted_close = -1
    idx = val_start
    while idx < end:
        ch = content[idx]
        if in_quote:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_quote = False
                saw_marker_in_quote = False
            elif ch in ("\n", "\r"):
                if saw_marker_in_quote:
                    return -1, "", first_unquoted_close, True, saw_xml_delim_in_quote
                in_quote = False
            elif ch == "<":
                if (
                    content.startswith("</parameter>", idx)
                    or content.startswith("<parameter=", idx)
                    or content.startswith("</function>", idx)
                ):
                    saw_marker_in_quote = True
                    saw_xml_delim_in_quote = True
                elif content.startswith(TOOL_CALL_OPEN, idx) or content.startswith(
                    TOOL_CALL_CLOSE, idx
                ):
                    saw_marker_in_quote = True
            idx += 1
            continue

        if ch == "<":
            if content.startswith("</parameter>", idx):
                return (
                    idx,
                    "</parameter>",
                    first_unquoted_close,
                    False,
                    saw_xml_delim_in_quote,
                )
            if content.startswith("<parameter=", idx):
                return (
                    idx,
                    "<parameter=",
                    first_unquoted_close,
                    False,
                    saw_xml_delim_in_quote,
                )
            if content.startswith("</function>", idx):
                return (
                    idx,
                    "</function>",
                    first_unquoted_close,
                    False,
                    saw_xml_delim_in_quote,
                )
            if content.startswith(TOOL_CALL_OPEN, idx):
                return (
                    idx,
                    TOOL_CALL_OPEN,
                    first_unquoted_close,
                    False,
                    saw_xml_delim_in_quote,
                )
            if first_unquoted_close < 0 and content.startswith(TOOL_CALL_CLOSE, idx):
                first_unquoted_close = idx
        elif ch in ("{", "["):
            bracket_depth += 1
        elif ch in ("}", "]"):
            if bracket_depth > 0:
                bracket_depth -= 1
        elif ch == '"' and bracket_depth > 0:
            in_quote = True
            saw_marker_in_quote = False
        idx += 1

    return -1, "", first_unquoted_close, in_quote, saw_xml_delim_in_quote


def _lex_composite_span_at(
    content: str,
    val_start: int,
    probe_start: int,
    end: int,
    key: str,
    decoder: ToolArguments | None,
    *,
    has_prior_error: bool,
) -> tuple[str, str, int]:
    """Lexically scan a parameter value starting with ``{`` or ``[`` at ``probe_start``."""
    admits_comp = (
        True
        if (has_prior_error or not key or decoder is None)
        else decoder.key_admits_composite(key)
    )
    admits_str = (
        False
        if has_prior_error
        else (True if (not key or decoder is None) else decoder.key_admits_strings(key))
    )
    status, span_pos = _scan_json_composite(content, probe_start, end)
    if status == "ok" and span_pos is not None:
        after_ws = span_pos
        while after_ws < end and content[after_ws] in " \t\r\n":
            after_ws += 1
        if (
            content.startswith("</parameter>", after_ws)
            and after_ws + len("</parameter>") <= end
        ):
            return (
                _COMPOSITE_COMPLETE,
                content[val_start:after_ws],
                after_ws + len("</parameter>"),
            )
        if content.startswith("<parameter=", after_ws) or content.startswith(
            "</function>", after_ws
        ):
            return _COMPOSITE_COMPLETE, content[val_start:after_ws], after_ws
        if after_ws == end or content.startswith(TOOL_CALL_OPEN, after_ws):
            return "truncated_call", "Unclosed Qwen4 tool call", after_ws
        if admits_str:
            close_at = content.find("</parameter>", probe_start, end)
            if close_at >= 0 and not any(
                tag in content[probe_start:close_at] for tag in _EMBEDDED_COMPOSITE_TAGS
            ):
                return _COMPOSITE_NOT, "", val_start
        rejected_end = _consume_rejected_unsafe_composite_call(
            content, probe_start, require_fn_close=True
        )
        return (
            _COMPOSITE_UNSAFE,
            f"Malformed or over-depth JSON composite for parameter: {key or '<empty>'}",
            rejected_end,
        )

    if status == "depth":
        rejected_end = _consume_rejected_unsafe_composite_call(
            content, probe_start, require_fn_close=True
        )
        return (
            _COMPOSITE_UNSAFE,
            f"Malformed or over-depth JSON composite for parameter: {key or '<empty>'}",
            rejected_end,
        )

    if not admits_comp and admits_str:
        close_at = content.find("</parameter>", probe_start, end)
        if close_at >= 0 and not any(
            tag in content[probe_start:close_at] for tag in _EMBEDDED_COMPOSITE_TAGS
        ):
            sub_status, _ = _scan_json_composite(content, probe_start, close_at)
            if sub_status != "unclosed_quote" or content[close_at - 1] in "\r\n":
                return _COMPOSITE_NOT, "", val_start

    if status in ("unquoted_delimiter", "unclosed_bracket"):
        close_at = (
            span_pos
            if (
                status == "unquoted_delimiter"
                and span_pos is not None
                and content.startswith("</parameter>", span_pos)
            )
            else content.find("</parameter>", probe_start, end)
            if status == "unclosed_bracket"
            else -1
        )
        if close_at >= 0:
            prefix = content[probe_start:close_at]
            if not any(tag in prefix for tag in _EMBEDDED_COMPOSITE_TAGS):
                sub_ok = True
                if status == "unclosed_bracket":
                    sub_status, _ = _scan_json_composite(content, probe_start, close_at)
                    sub_ok = sub_status == "unclosed_bracket"
                if sub_ok:
                    if admits_str or has_prior_error:
                        return (
                            _COMPOSITE_COMPLETE,
                            content[val_start:close_at],
                            close_at + len("</parameter>"),
                        )
                    tail_ws = close_at + len("</parameter>")
                    while tail_ws < end and content[tail_ws] in " \t\r\n":
                        tail_ws += 1
                    if content.startswith("</function>", tail_ws):
                        return (
                            _COMPOSITE_COMPLETE,
                            content[val_start:close_at],
                            close_at + len("</parameter>"),
                        )

    rejected_end = _consume_rejected_unsafe_composite_call(
        content, probe_start, require_fn_close=True
    )
    return (
        _COMPOSITE_UNSAFE,
        f"Malformed or over-depth JSON composite for parameter: {key or '<empty>'}",
        rejected_end,
    )


def _parse_qwen4_tool_call_at(
    content: str,
    call_at: int,
    normalized_tools: list[ToolSpec] | None,
) -> tuple[ToolCall | UnparsedToolCall, int]:
    """Two-stage lexical scanner and semantic validator for one ``<tool_call>`` block.

    Stage 1 lexically consumes the entire ``<tool_call>`` block up to its outer
    boundary while respecting composite ``{...}`` / ``[...]`` and quoted-string
    boundaries across ALL parameters — even after an earlier lexical or header
    error (empty/malformed function or parameter name, stray text, or duplicate
    parameter). Stage 2 validates parameter uniqueness and decodes values only
    after the complete call span has been safely consumed.
    """
    end = len(content)
    pos = call_at + len(TOOL_CALL_OPEN)
    while pos < end and content[pos] in " \t\r\n":
        pos += 1
    if pos >= end:
        return (
            UnparsedToolCall(
                raw_text=content[call_at:end], error="Unclosed Qwen4 tool call"
            ),
            end,
        )

    lex_error: str | None = None
    saw_function_open = False
    func_name = ""
    decoder: ToolArguments | None = None

    if content.startswith("<function=", pos):
        saw_function_open = True
        name_start = pos + len("<function=")
        hdr_state, parsed_name, hdr_next = _scan_tag_header(content, name_start, end)
        if hdr_state == "unclosed":
            return (
                UnparsedToolCall(
                    raw_text=content[call_at:end], error="Unclosed Qwen4 tool call"
                ),
                end,
            )
        if hdr_state == "ok":
            func_name = parsed_name
            if not func_name:
                lex_error = "Missing function name"
            else:
                decoder = ToolArguments(normalized_tools, func_name)
            pos = hdr_next
        elif hdr_state == "malformed_quote":
            rejected_end = _consume_rejected_unsafe_composite_call(
                content, hdr_next, require_fn_close=True
            )
            return (
                UnparsedToolCall(
                    raw_text=content[call_at:rejected_end],
                    error="Malformed <function=...> tag",
                ),
                rejected_end,
            )
        else:
            lex_error = "Malformed <function=...> tag"
            pos = hdr_next
    else:
        lex_error = "No <function=...> in tool call"

    raw_params: list[tuple[str, str]] = []
    while pos < end:
        while pos < end and content[pos] in " \t\r\n":
            pos += 1
        if pos >= end:
            return (
                UnparsedToolCall(
                    raw_text=content[call_at:end], error="Unclosed Qwen4 tool call"
                ),
                end,
            )
        if content.startswith("</function>", pos):
            after_fn = pos + len("</function>")
            ws = after_fn
            while ws < end and content[ws] in " \t\r\n":
                ws += 1
            if content.startswith(TOOL_CALL_CLOSE, ws):
                call_end = ws + len(TOOL_CALL_CLOSE)
                if lex_error is not None or not saw_function_open:
                    return (
                        UnparsedToolCall(
                            raw_text=content[call_at:call_end],
                            error=lex_error or "No <function=...> in tool call",
                        ),
                        call_end,
                    )
                assert decoder is not None
                arguments: dict[str, Any] = {}
                for p_key, raw_slice in raw_params:
                    if p_key in arguments:
                        return (
                            UnparsedToolCall(
                                raw_text=content[call_at:call_end],
                                error=f"Duplicate Qwen4 parameter: {p_key}",
                            ),
                            call_end,
                        )
                    arguments[p_key] = decoder.decode(
                        p_key, _strip_edge_newlines(raw_slice)
                    )
                return (
                    ToolCall(
                        type="function",
                        id=None,
                        function=ToolCallFunction(
                            name=func_name,
                            arguments=json.dumps(
                                arguments, ensure_ascii=False, allow_nan=False
                            ),
                        ),
                    ),
                    call_end,
                )
            lex_error = lex_error or "Missing or malformed </function> tag"
            pos = after_fn
            continue

        if content.startswith(TOOL_CALL_CLOSE, pos):
            call_end = pos + len(TOOL_CALL_CLOSE)
            err = lex_error or (
                "Missing or malformed </function> tag"
                if saw_function_open
                else "No <function=...> in tool call"
            )
            return UnparsedToolCall(
                raw_text=content[call_at:call_end], error=err
            ), call_end

        if content.startswith(TOOL_CALL_OPEN, pos):
            return (
                UnparsedToolCall(
                    raw_text=content[call_at:pos], error="Unclosed Qwen4 tool call"
                ),
                pos,
            )

        if content.startswith("<parameter=", pos):
            if not saw_function_open and lex_error is None:
                lex_error = "No <function=...> in tool call"
            key_start = pos + len("<parameter=")
            key_state, parsed_key, key_next = _scan_tag_header(content, key_start, end)
            if key_state == "unclosed":
                return (
                    UnparsedToolCall(
                        raw_text=content[call_at:end], error="Unclosed Qwen4 tool call"
                    ),
                    end,
                )
            if key_state == "ok":
                key = parsed_key
                if not key:
                    lex_error = lex_error or "Missing parameter name"
                val_start = key_next
            elif key_state == "malformed_value":
                lex_error = lex_error or "Malformed <parameter=...> tag"
                key = ""
                val_start = key_next
            elif key_state == "malformed_quote":
                rejected_end = _consume_rejected_unsafe_composite_call(
                    content, key_next, require_fn_close=saw_function_open
                )
                return (
                    UnparsedToolCall(
                        raw_text=content[call_at:rejected_end],
                        error=lex_error or "Malformed <parameter=...> tag",
                    ),
                    rejected_end,
                )
            else:
                lex_error = lex_error or "Malformed <parameter=...> tag"
                pos = key_next
                continue

            probe_start = val_start
            while probe_start < end and content[probe_start] in " \t\r\n":
                probe_start += 1
            if probe_start < end and content[probe_start] in ("{", "["):
                c_state, c_payload, c_pos = _lex_composite_span_at(
                    content,
                    val_start,
                    probe_start,
                    end,
                    key,
                    decoder,
                    has_prior_error=(lex_error is not None),
                )
                if c_state == _COMPOSITE_COMPLETE:
                    raw_params.append((key, c_payload))
                    pos = c_pos
                    continue
                if c_state == "truncated_call":
                    return (
                        UnparsedToolCall(
                            raw_text=content[call_at:c_pos], error=c_payload
                        ),
                        c_pos,
                    )
                if c_state == _COMPOSITE_UNSAFE:
                    return (
                        UnparsedToolCall(
                            raw_text=content[call_at:c_pos],
                            error=lex_error or c_payload,
                        ),
                        c_pos,
                    )

            (
                hit_at,
                hit_tag,
                first_unquoted_close,
                ambiguous_quote,
                saw_xml_delim_in_quote,
            ) = _scan_plain_param_value(content, val_start, end)
            if saw_xml_delim_in_quote and lex_error is None:
                lex_error = "Malformed content inside <function=...> block"
            if ambiguous_quote:
                return (
                    UnparsedToolCall(
                        raw_text=content[call_at:end],
                        error=lex_error or "Unclosed Qwen4 tool call",
                    ),
                    end,
                )
            if hit_at < 0:
                if first_unquoted_close < 0:
                    return (
                        UnparsedToolCall(
                            raw_text=content[call_at:end],
                            error="Unclosed Qwen4 tool call",
                        ),
                        end,
                    )
                call_end = first_unquoted_close + len(TOOL_CALL_CLOSE)
                return (
                    UnparsedToolCall(
                        raw_text=content[call_at:call_end],
                        error=lex_error or "Missing or malformed </function> tag",
                    ),
                    call_end,
                )
            if hit_tag == TOOL_CALL_OPEN:
                if first_unquoted_close >= 0:
                    call_end = first_unquoted_close + len(TOOL_CALL_CLOSE)
                    return (
                        UnparsedToolCall(
                            raw_text=content[call_at:call_end],
                            error=lex_error or "Missing or malformed </function> tag",
                        ),
                        call_end,
                    )
                return (
                    UnparsedToolCall(
                        raw_text=content[call_at:hit_at],
                        error="Unclosed Qwen4 tool call",
                    ),
                    hit_at,
                )
            if hit_tag == "<parameter=" and first_unquoted_close >= 0:
                call_end = first_unquoted_close + len(TOOL_CALL_CLOSE)
                return (
                    UnparsedToolCall(
                        raw_text=content[call_at:call_end],
                        error=lex_error or "Missing or malformed </function> tag",
                    ),
                    call_end,
                )
            raw_params.append((key, content[val_start:hit_at]))
            pos = hit_at + len("</parameter>") if hit_tag == "</parameter>" else hit_at
            continue

        lex_error = lex_error or (
            "Malformed content inside <function=...> block"
            if saw_function_open
            else "No <function=...> in tool call"
        )
        if content[pos] in ("{", "["):
            status, json_end = _scan_json_composite(content, pos, end)
            if status == "ok" and json_end is not None:
                pos = json_end
                continue
            rejected_end = _consume_rejected_unsafe_composite_call(
                content, pos, require_fn_close=saw_function_open
            )
            return (
                UnparsedToolCall(
                    raw_text=content[call_at:rejected_end], error=lex_error
                ),
                rejected_end,
            )
        next_special = min(
            (idx for ch in ("<", "{", "[") if (idx := content.find(ch, pos + 1)) >= 0),
            default=end,
        )
        pos = next_special

    return (
        UnparsedToolCall(
            raw_text=content[call_at:end], error="Unclosed Qwen4 tool call"
        ),
        end,
    )


def _parse_qwen4_tool_call_block(
    tool_call_body: str,
    raw_call: str,
    normalized_tools: list[ToolSpec] | None,
) -> ToolCall | UnparsedToolCall:
    parsed = _parse_qwen4_function_body(tool_call_body, normalized_tools)
    if isinstance(parsed, str):
        return UnparsedToolCall(raw_text=raw_call, error=parsed)
    func_name, arguments = parsed
    return ToolCall(
        type="function",
        id=None,
        function=ToolCallFunction(
            name=func_name,
            arguments=json.dumps(arguments, ensure_ascii=False, allow_nan=False),
        ),
    )


def parse_qwen4_content_blocks(
    content: str,
    *,
    tools: list[ToolSpec] | None = None,
) -> tuple[list[ContentPart], list[ToolCall | UnparsedToolCall]] | None:
    """Parse Qwen4 ``<think>`` and XML ``<tool_call>`` blocks from text."""
    if THINK_OPEN not in content and TOOL_CALL_OPEN not in content:
        return None

    normalized_tools = _normalize_tools_for_parsing(tools)
    parts: list[ContentPart] = []
    tool_calls: list[ToolCall | UnparsedToolCall] = []
    pos = 0
    while True:
        think_at = content.find(THINK_OPEN, pos)
        call_at = content.find(TOOL_CALL_OPEN, pos)
        if think_at < 0 and call_at < 0:
            break
        if call_at < 0 or 0 <= think_at < call_at:
            append_visible_text(parts, content[pos:think_at])
            body = think_at + len(THINK_OPEN)
            close = content.find(THINK_CLOSE, body)
            if close >= 0:
                thinking, pos = content[body:close], close + len(THINK_CLOSE)
            else:
                next_call = content.find(TOOL_CALL_OPEN, body)
                end = len(content) if next_call < 0 else next_call
                thinking, pos = content[body:end], end
            if thinking:
                parts.append(ThinkingPart(type="thinking", thinking=thinking))
            continue

        append_visible_text(parts, content[pos:call_at])
        parsed_call, end = _parse_qwen4_tool_call_at(content, call_at, normalized_tools)
        tool_calls.append(parsed_call)
        pos = end

    append_visible_text(parts, content[pos:])
    if tools is None and tool_calls:
        warn_untyped_without_tools("Qwen4")
    return parts, tool_calls


def parse_qwen4_response_ids(
    token_ids: Iterable[int],
    tokenizer: Tokenizer,
    *,
    tools: list[ToolSpec] | None = None,
) -> dict[str, Any]:
    """Parse assistant body token IDs using control-token ID boundaries.

    Mirrors ``encoding_qwen4.parse_assistant_response_ids``: boundaries are
    control token IDs rather than string scans, so literal ``<tool_call>`` or
    ``</think>`` inside ordinary text tokens can never spoof structure.
    Incomplete think or tool blocks raise ``ValueError``.
    """
    normalized_tools = _normalize_tools_for_parsing(tools)
    seg_tok = _SegmentTokenizer(tokenizer)
    controls: dict[str, int] = {}
    for tag in (THINK_OPEN, THINK_CLOSE, TOOL_CALL_OPEN, TOOL_CALL_CLOSE, IM_END):
        encoded = seg_tok.encode_segment(tag, allow_special=True)
        if len(encoded) != 1:
            raise ValueError(f"{tag!r} must encode to one control token ID")
        controls[tag] = encoded[0]
    if len(set(controls.values())) != len(controls):
        raise ValueError("protocol control token IDs must be distinct")

    ids = list(token_ids)
    if controls[IM_END] in ids:
        ids = ids[: ids.index(controls[IM_END])]

    def decode(start: int, end: int) -> str:
        return tokenizer.decode(ids[start:end])

    def close_after(tag: str, start: int) -> int:
        try:
            return ids.index(controls[tag], start)
        except ValueError:
            raise ValueError(
                f"incomplete assistant block: missing {tag} control ID"
            ) from None

    reasoning: str | None = None
    start = 0
    if ids and ids[0] == controls[THINK_OPEN]:
        close = close_after(THINK_CLOSE, 1)
        reasoning = decode(1, close)
        start = close + 1

    first = next(
        (i for i in range(start, len(ids)) if ids[i] == controls[TOOL_CALL_OPEN]),
        len(ids),
    )
    prefix = decode(start, first)
    result: dict[str, Any] = {
        "reasoning_content": reasoning,
        "content": prefix or None,
        "tool_calls": [],
    }
    if first == len(ids):
        return result

    pos = first
    while pos < len(ids):
        close = close_after(TOOL_CALL_CLOSE, pos + 1)
        parsed = _parse_qwen4_function_body(decode(pos + 1, close), normalized_tools)
        if isinstance(parsed, str):
            raise ValueError(parsed)
        func_name, arguments = parsed
        result["tool_calls"].append(
            {
                "name": func_name,
                "arguments": arguments,
            }
        )
        pos = next(
            (
                i
                for i in range(close + 1, len(ids))
                if ids[i] == controls[TOOL_CALL_OPEN]
            ),
            len(ids),
        )
    return result


# ─── Qwen4 text renderer ─────────────────────────────────────────────────


class Qwen4Renderer(Renderer):
    """Text renderer implementing the Qwen4 chat encoding protocol.

    Matches ``encoding_qwen4.Qwen4ChatEncoder`` token-for-token:
    - Prepends a separate leading ``system`` turn carrying
      ``Reasoning effort is set to {effort}.`` (default ``"high"``) ahead of
      any user-supplied ``system`` turn.
    - Injects ``# Tools`` definitions into that leading ``system`` turn.
    - Preserves historical reasoning by default
      (``strip_thinking_from_history=False``).
    - Normalizes ``developer`` -> ``system`` and reorders consecutive ``tool``
      result turns by ``tool_call_id`` to match the preceding assistant's
      ``tool_calls`` order.
    - Renders ``tool`` turns as ``<|im_start|>tool\\n{content}\\n<|im_end|>\\n``
      without ``<tool_response>`` wrappers.
    - Tokenizes data segments with ``allow_special=False`` so literal control
      tags in message text or tool schemas cannot inject control tokens.
    """

    def __init__(
        self,
        tokenizer: Tokenizer,
        *,
        thinking: bool | None = None,
        reasoning_effort: str | None = None,
        strip_thinking_from_history: bool = False,
    ) -> None:
        super().__init__(tokenizer)
        self.effective_reasoning_effort = normalize_qwen4_thinking_controls(
            thinking, reasoning_effort
        )
        self.reasoning_effort = self.effective_reasoning_effort
        self.thinking = self.effective_reasoning_effort != "off"
        self.strip_thinking_from_history = strip_thinking_from_history
        self._seg_tokenizer = _SegmentTokenizer(tokenizer)
        self._control_ids: dict[str, int] | None = None

    # ── Message normalization & segment encoding ─────────────────────

    @staticmethod
    def _as_text(value: Any) -> str:
        if isinstance(value, str):
            return value
        return json.dumps(value, ensure_ascii=False)

    @classmethod
    def _reasoning_to_text(cls, reasoning: Any) -> str:
        if reasoning is None:
            return ""
        if isinstance(reasoning, str):
            return reasoning
        if isinstance(reasoning, list):
            out: list[str] = []
            for part in reasoning:
                if isinstance(part, str):
                    out.append(part)
                elif isinstance(part, dict) and part.get("type") in (None, "text"):
                    out.append(part.get("text", ""))
                else:
                    out.append(cls._as_text(part))
            return "".join(out)
        return cls._as_text(reasoning)

    @staticmethod
    def _normalize_tools(tools: list[Any] | None) -> list[dict[str, Any]]:
        return _normalize_tools(tools)

    @staticmethod
    def _tc_fields(tc: dict[str, Any]) -> tuple[str, Any]:
        if "function" in tc and isinstance(tc["function"], dict):
            fn = tc["function"]
            return fn.get("name", ""), fn.get("arguments")
        return tc.get("name", ""), tc.get("arguments")

    @staticmethod
    def _normalize_arguments(arguments: Any) -> list[tuple[str, Any]]:
        if arguments is None:
            return []
        if isinstance(arguments, str):
            stripped = arguments.strip()
            if stripped == "":
                return []
            try:
                arguments = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"tool arguments not valid JSON: {arguments!r}"
                ) from exc
        if isinstance(arguments, dict):
            return list(arguments.items())
        if isinstance(arguments, list):
            pairs: list[tuple[str, Any]] = []
            for item in arguments:
                if isinstance(item, dict):
                    pairs.extend(item.items())
                else:
                    raise ValueError(
                        f"list argument element must be dict, got {item!r}"
                    )
            return pairs
        raise ValueError(f"unsupported arguments type: {type(arguments)}")

    @staticmethod
    def _tool_call_id_index(tool_calls: Any) -> dict[str, tuple[int, Any]]:
        index: dict[str, tuple[int, Any]] = {}
        if not isinstance(tool_calls, list):
            return index
        for position, tool_call in enumerate(tool_calls, start=1):
            if not isinstance(tool_call, dict):
                continue
            call_id = tool_call.get("id")
            if call_id is None:
                continue
            key = str(call_id)
            if key in index:
                continue
            fn = tool_call.get("function")
            name = fn.get("name") if isinstance(fn, dict) else tool_call.get("name")
            index[key] = (position, name)
        return index

    def _reorder_tool_results(
        self, messages: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        id_index: dict[str, tuple[int, Any]] = {}
        i, n = 0, len(messages)
        while i < n:
            msg = messages[i]
            role = msg.get("role")
            if role == "assistant":
                id_index = self._tool_call_id_index(msg.get("tool_calls"))
                out.append(msg)
                i += 1
                continue
            if role != "tool":
                out.append(msg)
                i += 1
                continue
            run: list[tuple[int | None, int, dict[str, Any], Any]] = []
            off = 0
            unresolved = False
            while i < n and messages[i].get("role") == "tool":
                tm = messages[i]
                cid = tm.get("tool_call_id", tm.get("id"))
                matched = id_index.get(str(cid)) if cid is not None else None
                if matched is None:
                    unresolved = True
                    run.append((None, off, tm, None))
                else:
                    pos, name = matched
                    run.append((pos, off, tm, name))
                off += 1
                i += 1
            if unresolved:
                out.extend(item[2] for item in run)
            else:
                run.sort(key=lambda item: (cast(int, item[0]), item[1]))
                for _, _, tool_msg, name in run:
                    resolved = dict(tool_msg)
                    if name is not None:
                        resolved["tool"] = name
                        if "name" in resolved:
                            resolved["name"] = name
                    out.append(resolved)
        return out

    def _normalize_messages(self, messages: list[Message]) -> list[dict[str, Any]]:
        msgs: list[dict[str, Any]] = copy.deepcopy(cast(list[dict[str, Any]], messages))
        for msg in msgs:
            if msg.get("role") == "developer":
                msg["role"] = "system"
            if msg.get("role") not in SUPPORTED_ROLES:
                raise ValueError(
                    f"unsupported message role: {msg.get('role')!r}, "
                    f"expected {SUPPORTED_ROLES}"
                )
            if "reasoning_content" not in msg and "reasoning" in msg:
                msg["reasoning_content"] = msg.pop("reasoning")

            # Lift river-client ThinkingPart items out of structured assistant
            # content when reasoning_content was not explicitly supplied.
            content = msg.get("content")
            if msg["role"] == "assistant" and isinstance(content, list):
                thinking_parts = [
                    p["thinking"]
                    for p in content
                    if isinstance(p, dict) and p.get("type") == "thinking"
                ]
                if thinking_parts:
                    if "reasoning_content" not in msg:
                        msg["reasoning_content"] = "".join(thinking_parts)
                    msg["content"] = [
                        p
                        for p in content
                        if not (isinstance(p, dict) and p.get("type") == "thinking")
                    ]

        if self.strip_thinking_from_history:
            last_user = next(
                (
                    idx
                    for idx in range(len(msgs) - 1, -1, -1)
                    if msgs[idx].get("role") == "user"
                ),
                -1,
            )
            for idx, msg in enumerate(msgs):
                if idx < last_user and msg.get("role") == "assistant":
                    msg["reasoning_content"] = []

        return self._reorder_tool_results(msgs)

    @staticmethod
    def _sp(segs: list[_Segment], text: str, *, trainable: bool = False) -> None:
        if text:
            segs.append(_Segment(text=text, allow_special=True, trainable=trainable))

    @staticmethod
    def _dt(segs: list[_Segment], text: str, *, trainable: bool = False) -> None:
        if text:
            segs.append(_Segment(text=text, allow_special=False, trainable=trainable))

    def _render_image_part(self, segs: list[_Segment], part: ImagePart) -> None:
        raise ValueError(
            f"{type(self).__name__} cannot render 'image' content parts; "
            "use Qwen4VLRenderer for image input."
        )

    def _render_content(
        self, segs: list[_Segment], content: Any, *, trainable: bool
    ) -> None:
        if content is None:
            return
        if isinstance(content, str):
            self._dt(segs, content, trainable=trainable)
            return
        if isinstance(content, list):
            for part in content:
                if isinstance(part, str):
                    self._dt(segs, part, trainable=trainable)
                    continue
                if not isinstance(part, dict):
                    self._dt(segs, self._as_text(part), trainable=trainable)
                    continue
                ptype = part.get("type")
                if ptype == "text":
                    self._dt(segs, part.get("text", ""), trainable=trainable)
                elif ptype == "image" and part.get("image") is not None:
                    self._render_image_part(segs, cast(ImagePart, part))
                elif ptype in ("image", "image_url"):
                    self._sp(segs, f"{VISION_START}{IMAGE_PAD}{VISION_END}")
                elif ptype in ("video", "video_url"):
                    self._sp(segs, f"{VISION_START}{VIDEO_PAD}{VISION_END}")
                elif ptype in ("audio", "audio_url"):
                    self._sp(segs, f"{AUDIO_START}{AUDIO_PAD}{AUDIO_END}")
                else:
                    raise ValueError(f"unsupported content part type: {ptype!r}")
            return
        self._dt(segs, self._as_text(content), trainable=trainable)

    def _render_tools_block(
        self, segs: list[_Segment], tools_norm: list[dict[str, Any]]
    ) -> None:
        self._sp(
            segs,
            "# Tools\n\n"
            "You may call one or more functions to assist with the user query.\n\n"
            "You are provided with function signatures within <tools></tools> XML tags:\n"
            "<tools>\n",
        )
        for tool in tools_norm:
            self._dt(segs, json.dumps(tool, ensure_ascii=False))
            self._sp(segs, "\n")
        self._sp(
            segs,
            "</tools>\n\nIf you choose to call a function, use exactly this format:\n",
        )
        self._sp(segs, f"{TOOL_CALL_OPEN}\n")
        self._dt(
            segs,
            "<function={function-name}>\n"
            "<parameter={parameter-name}>\n"
            "{parameter-value}\n"
            "</parameter>\n"
            "</function>\n",
        )
        self._sp(segs, TOOL_CALL_CLOSE)

    def _tool_call_segments(
        self, tc: dict[str, Any], *, trainable: bool
    ) -> list[_Segment]:
        name, arguments = self._tc_fields(tc)
        pairs = self._normalize_arguments(arguments)
        body = ["<function=", name, ">\n"]
        for key, value in pairs:
            if isinstance(value, str):
                for tag in _FORBIDDEN_RAW_STR_TAGS:
                    if tag in value:
                        raise ValueError(
                            f"Qwen4 raw string parameter {key!r} cannot contain "
                            f"structural tag {tag!r}"
                        )
            body.extend(
                (
                    "<parameter=",
                    self._as_text(key),
                    ">\n",
                    self._as_text(value),
                    "\n</parameter>\n",
                )
            )
        body.append("</function>\n")
        return [
            _Segment(f"{TOOL_CALL_OPEN}\n", True, trainable),
            _Segment("".join(body), False, trainable),
            _Segment(TOOL_CALL_CLOSE, True, trainable),
        ]

    def _render_system(
        self,
        segs: list[_Segment],
        msg: dict[str, Any],
        tools_norm: list[dict[str, Any]] | None,
    ) -> None:
        self._sp(segs, f"{IM_START}system\n")
        content_segs: list[_Segment] = []
        self._render_content(content_segs, msg.get("content"), trainable=False)
        segs.extend(content_segs)
        if tools_norm:
            if any(seg.text for seg in content_segs):
                self._sp(segs, "\n\n")
            self._render_tools_block(segs, tools_norm)
        self._sp(segs, f"{IM_END}\n")

    def _render_user(self, segs: list[_Segment], msg: dict[str, Any]) -> None:
        self._sp(segs, f"{IM_START}user\n")
        self._render_content(segs, msg.get("content"), trainable=False)
        self._sp(segs, f"{IM_END}\n")

    def _render_tool(self, segs: list[_Segment], msg: dict[str, Any]) -> None:
        self._sp(segs, f"{IM_START}tool\n")
        self._render_content(segs, msg.get("content"), trainable=False)
        self._sp(segs, f"\n{IM_END}\n")

    def _render_assistant(
        self,
        segs: list[_Segment],
        msg: dict[str, Any],
        *,
        trainable: bool,
        train_on_eos: bool,
    ) -> None:
        self._sp(segs, f"{IM_START}assistant\n", trainable=False)
        content_block: list[_Segment] = []
        self._render_content(content_block, msg.get("content"), trainable=trainable)

        # Canonicalize outer data-text boundaries only, stopping at the first
        # media or special control segment (mirrors encoding_qwen4.py).
        for seg in content_block:
            if not seg.text:
                continue
            if seg.allow_special:
                break
            seg.text = seg.text.lstrip()
            if seg.text:
                break
        for seg in reversed(content_block):
            if not seg.text:
                continue
            if seg.allow_special:
                break
            seg.text = seg.text.rstrip()
            if seg.text:
                break

        reasoning_text = self._reasoning_to_text(msg.get("reasoning_content")).strip()
        thinking_off = not self.thinking
        self._sp(segs, THINK_OPEN, trainable=False)
        self._dt(segs, reasoning_text, trainable=trainable)
        self._sp(
            segs,
            THINK_CLOSE,
            trainable=trainable and not (thinking_off and not reasoning_text),
        )

        if content_block:
            segs.extend(content_block)
        rejected = rejected_call_text(cast(Message, msg))
        if rejected:
            self._dt(segs, rejected, trainable=trainable)
        for tc in msg.get("tool_calls") or []:
            segs.extend(self._tool_call_segments(tc, trainable=trainable))

        self._sp(segs, IM_END, trainable=trainable and train_on_eos)
        self._sp(segs, "\n", trainable=False)

    def _append_generation_prompt(self, segs: list[_Segment]) -> None:
        self._sp(segs, f"{IM_START}assistant\n", trainable=False)
        self._sp(segs, THINK_OPEN, trainable=False)
        if not self.thinking:
            self._sp(segs, THINK_CLOSE, trainable=False)

    def _encode_segments(
        self,
        messages: list[Message],
        *,
        tools: list[ToolSpec] | None = None,
        add_generation_prompt: bool = False,
        include_effort_system: bool = True,
        train_on: TrainOnWhat | None = None,
        train_on_eos: bool = True,
    ) -> list[_Segment]:
        msgs = self._normalize_messages(messages)
        tools_norm = self._normalize_tools(tools)

        if include_effort_system:
            effort_text = QWEN4_REASONING_EFFORT_INSTRUCTIONS[
                self.effective_reasoning_effort
            ]
            msgs.insert(0, {"role": "system", "content": effort_text})

        tools_target: int | None = None
        if tools_norm:
            if msgs and msgs[0].get("role") == "system":
                tools_target = 0
            else:
                msgs.insert(0, {"role": "system", "content": ""})
                tools_target = 0

        last_assistant_idx = max(
            (i for i, m in enumerate(msgs) if m.get("role") == "assistant"),
            default=-1,
        )

        segs: list[_Segment] = []
        for idx, msg in enumerate(msgs):
            role = msg["role"]
            if role == "system":
                self._render_system(
                    segs, msg, tools_norm if idx == tools_target else None
                )
            elif role == "user":
                self._render_user(segs, msg)
            elif role == "assistant":
                if train_on == TrainOnWhat.ALL_ASSISTANT:
                    trainable = True
                elif train_on == TrainOnWhat.LAST_ASSISTANT:
                    trainable = idx == last_assistant_idx
                else:
                    trainable = False
                self._render_assistant(
                    segs, msg, trainable=trainable, train_on_eos=train_on_eos
                )
            elif role == "tool":
                self._render_tool(segs, msg)
            else:
                raise ValueError(
                    f"unsupported message role: {role!r}, expected {SUPPORTED_ROLES}"
                )

        if add_generation_prompt:
            self._append_generation_prompt(segs)
        return segs

    def _segments_to_tokens(self, segs: list[_Segment]) -> list[int]:
        ids: list[int] = []
        for seg in segs:
            if seg.text:
                ids.extend(
                    self._seg_tokenizer.encode_segment(
                        seg.text, allow_special=seg.allow_special
                    )
                )
        return ids

    # ── Prompt & sampling entry points ───────────────────────────────

    def build_prompt_str(
        self,
        messages: list[Message],
        *,
        tools: list[ToolSpec] | None = None,
    ) -> str:
        segs = self._encode_segments(
            messages,
            tools=tools,
            add_generation_prompt=True,
            include_effort_system=True,
        )
        return "".join(seg.text for seg in segs)

    def build_prompt_token_ids(
        self,
        messages: list[Message],
        *,
        tools: list[ToolSpec] | None = None,
    ) -> list[int]:
        """Return exact segment-encoded token IDs (with anti-injection)."""
        segs = self._encode_segments(
            messages,
            tools=tools,
            add_generation_prompt=True,
            include_effort_system=True,
        )
        return self._segments_to_tokens(segs)

    def _segments_to_sample_prompt(self, segs: list[_Segment]) -> SamplePrompt:
        images: list[Image] = []
        image_formats: list[str] = []
        for seg in segs:
            if seg.image_part is not None:
                images.append(seg.image_part["image"])
                image_formats.append(seg.image_part["format"])
        prompt_str = "".join(seg.text for seg in segs)
        seg_ids = self._segments_to_tokens(segs)
        flat_ids = self._seg_tokenizer.encode_segment(prompt_str, allow_special=True)
        return SamplePrompt(
            prompt=prompt_str,
            images=images,
            image_formats=image_formats,
            prompt_token_ids=seg_ids if seg_ids != flat_ids else None,
        )

    def build_sample_prompt(
        self,
        messages: list[Message],
        *,
        tools: list[ToolSpec] | None = None,
    ) -> SamplePrompt:
        segs = self._encode_segments(
            messages,
            tools=tools,
            add_generation_prompt=True,
            include_effort_system=True,
        )
        return self._segments_to_sample_prompt(segs)

    def build_continuation_prompt(
        self, messages: list[Message], *, last_stop: str | None
    ) -> SamplePrompt:
        segs: list[_Segment] = []
        prefix = "\n" if last_stop in self.get_stop_strings() else f"{IM_END}\n"
        self._sp(segs, prefix, trainable=False)
        segs.extend(
            self._encode_segments(
                messages,
                tools=None,
                add_generation_prompt=True,
                include_effort_system=False,
            )
        )
        return self._segments_to_sample_prompt(segs)

    # ── SFT training entry point ─────────────────────────────────────

    def build_training_example(
        self,
        messages: list[Message],
        *,
        train_on: TrainOnWhat = TrainOnWhat.LAST_ASSISTANT,
        train_on_eos: bool = True,
        max_length: int | None = None,
        tools: list[ToolSpec] | None = None,
    ) -> TrainingExample:
        segs = self._encode_segments(
            messages,
            tools=tools,
            add_generation_prompt=False,
            include_effort_system=True,
            train_on=train_on,
            train_on_eos=train_on_eos,
        )
        all_ids: list[int] = []
        all_weights: list[float] = []
        for seg in segs:
            if not seg.text:
                continue
            toks = self._seg_tokenizer.encode_segment(
                seg.text, allow_special=seg.allow_special
            )
            all_ids.extend(toks)
            all_weights.extend([1.0 if seg.trainable else 0.0] * len(toks))

        if max_length is not None and len(all_ids) > max_length:
            all_ids = all_ids[:max_length]
            all_weights = all_weights[:max_length]

        return TrainingExample(input_ids=all_ids, weights=all_weights)

    # ── Stop strings & response parsing ──────────────────────────────

    def get_stop_strings(self) -> list[str]:
        return [IM_END, ENDOFTEXT]

    def parse_response(
        self, text: str, *, tools: list[ToolSpec] | None = None
    ) -> ParsedResponse:
        """Parse sampled assistant text into a structured ``Message``."""
        stop_found = False
        for stop in self.get_stop_strings():
            if text.endswith(stop):
                text = text[: -len(stop)]
                stop_found = True
                break

        # The generation prompt prefills bare ``<think>`` (no trailing newline)
        # when thinking is enabled; restore it if absent so reasoning (including
        # truncated mid-thought outputs) parses as ThinkingPart.
        if self.thinking and not text.startswith(THINK_OPEN):
            text = THINK_OPEN + text

        message: Message = {"role": "assistant", "content": parsed_text_content(text)}
        parsed = parse_qwen4_content_blocks(text, tools=tools)
        if parsed is not None:
            parts, tool_results = parsed
            message["content"] = parts
            tool_calls = [t for t in tool_results if "function" in t]
            unparsed = [t for t in tool_results if "error" in t]
            if tool_calls:
                message["tool_calls"] = tool_calls  # type: ignore[assignment]
            if unparsed:
                message["unparsed_tool_calls"] = unparsed  # type: ignore[assignment]

        return ParsedResponse(message=message, stop_found=stop_found)

    def _resolve_control_ids(self) -> dict[str, int]:
        if self._control_ids is None:
            controls: dict[str, int] = {}
            for tag in (
                THINK_OPEN,
                THINK_CLOSE,
                TOOL_CALL_OPEN,
                TOOL_CALL_CLOSE,
                IM_END,
                ENDOFTEXT,
            ):
                encoded = self._seg_tokenizer.encode_segment(tag, allow_special=True)
                if len(encoded) != 1:
                    raise ValueError(f"{tag!r} must encode to one control token ID")
                controls[tag] = encoded[0]
            if len(set(controls.values())) != len(controls):
                raise ValueError("protocol control token IDs must be distinct")
            self._control_ids = controls
        return self._control_ids

    def parse_response_tokens(
        self,
        token_ids: Sequence[int],
        *,
        tools: list[ToolSpec] | None = None,
    ) -> ParsedResponse:
        """Parse sampled assistant token IDs using Qwen4 control-token boundaries.

        Only ``<think>``/``</think>`` and ``<tool_call>``/``</tool_call>``
        segments delimited by actual special control token IDs are treated as
        structure; plain-BPE spellings of those tags remain literal visible text.
        Unclosed or malformed tool calls are returned on
        ``message["unparsed_tool_calls"]`` rather than raising.
        """
        controls = self._resolve_control_ids()
        think_open = controls[THINK_OPEN]
        think_close = controls[THINK_CLOSE]
        tool_call_open = controls[TOOL_CALL_OPEN]
        tool_call_close = controls[TOOL_CALL_CLOSE]
        stop_ids = {controls[IM_END], controls[ENDOFTEXT]}

        ids = list(token_ids)
        stop_found = False
        for idx, tid in enumerate(ids):
            if tid in stop_ids:
                ids = ids[:idx]
                stop_found = True
                break

        if self.thinking and (not ids or ids[0] != think_open):
            ids = [think_open, *ids]

        def decode_slice(start: int, end: int) -> str:
            return self.tokenizer.decode(ids[start:end]) if start < end else ""

        if think_open not in ids and tool_call_open not in ids:
            text = decode_slice(0, len(ids))
            return ParsedResponse(
                message={"role": "assistant", "content": parsed_text_content(text)},
                stop_found=stop_found,
            )

        normalized_tools = _normalize_tools_for_parsing(tools)
        parts: list[ContentPart] = []
        tool_results: list[ToolCall | UnparsedToolCall] = []

        def find_next(target: int, start: int) -> int:
            try:
                return ids.index(target, start)
            except ValueError:
                return -1

        pos = 0
        while pos < len(ids):
            think_at = find_next(think_open, pos)
            call_at = find_next(tool_call_open, pos)
            if think_at < 0 and call_at < 0:
                break
            if call_at < 0 or 0 <= think_at < call_at:
                append_visible_text(parts, decode_slice(pos, think_at))
                body = think_at + 1
                close = find_next(think_close, body)
                if close >= 0:
                    thinking, pos = decode_slice(body, close), close + 1
                else:
                    next_call = find_next(tool_call_open, body)
                    end = len(ids) if next_call < 0 else next_call
                    thinking, pos = decode_slice(body, end), end
                if thinking:
                    parts.append(ThinkingPart(type="thinking", thinking=thinking))
                continue

            append_visible_text(parts, decode_slice(pos, call_at))
            body = call_at + 1
            close = find_next(tool_call_close, body)
            next_call = find_next(tool_call_open, body)
            if close < 0 or 0 <= next_call < close:
                end = len(ids) if next_call < 0 else next_call
                tool_results.append(
                    UnparsedToolCall(
                        raw_text=TOOL_CALL_OPEN + decode_slice(body, end),
                        error="Unclosed Qwen4 tool call",
                    )
                )
                pos = end
                continue
            body_text = decode_slice(body, close)
            raw_call = TOOL_CALL_OPEN + body_text + TOOL_CALL_CLOSE
            tool_results.append(
                _parse_qwen4_tool_call_block(body_text, raw_call, normalized_tools)
            )
            pos = close + 1

        append_visible_text(parts, decode_slice(pos, len(ids)))
        if tools is None and tool_results:
            warn_untyped_without_tools("Qwen4")

        message: Message = {"role": "assistant", "content": parts}
        tool_calls = [t for t in tool_results if "function" in t]
        unparsed = [t for t in tool_results if "error" in t]
        if tool_calls:
            message["tool_calls"] = tool_calls  # type: ignore[assignment]
        if unparsed:
            message["unparsed_tool_calls"] = unparsed  # type: ignore[assignment]
        return ParsedResponse(message=message, stop_found=stop_found)

    def parse_response_ids(
        self,
        token_ids: Iterable[int],
        *,
        tools: list[ToolSpec] | None = None,
    ) -> dict[str, Any]:
        """Parse sampled assistant token IDs via control-token ID boundaries."""
        return parse_qwen4_response_ids(token_ids, self.tokenizer, tools=tools)


# ─── Qwen4 vision-language renderer ──────────────────────────────────────


class Qwen4VLRenderer(Qwen4Renderer):
    """Vision-aware Qwen4 renderer (``Qwen4MoeForConditionalGeneration``).

    Extends :class:`Qwen4Renderer` with ``Qwen2VLImageProcessor``-compatible
    image chunking (``patch_size=16``, ``merge_size=2``, ``min_pixels=65536``,
    ``max_pixels=16777216``) emitting ``<|vision_start|><|image_pad|>×N<|vision_end|>``
    for training and single-placeholder ``<|vision_start|><|image_pad|><|vision_end|>``
    for inference.
    """

    DEFAULT_PATCH_SIZE = 16
    DEFAULT_MERGE_SIZE = 2
    DEFAULT_MIN_PIXELS = 65536
    DEFAULT_MAX_PIXELS = 16777216

    def __init__(
        self,
        tokenizer: Tokenizer,
        *,
        thinking: bool | None = None,
        reasoning_effort: str | None = None,
        strip_thinking_from_history: bool = False,
        patch_size: int = DEFAULT_PATCH_SIZE,
        merge_size: int = DEFAULT_MERGE_SIZE,
        min_pixels: int = DEFAULT_MIN_PIXELS,
        max_pixels: int = DEFAULT_MAX_PIXELS,
    ) -> None:
        super().__init__(
            tokenizer,
            thinking=thinking,
            reasoning_effort=reasoning_effort,
            strip_thinking_from_history=strip_thinking_from_history,
        )
        self.patch_size = patch_size
        self.merge_size = merge_size
        self.factor = patch_size * merge_size
        self.min_pixels = min_pixels
        self.max_pixels = max_pixels

        self._image_pad_id = self._lookup_token_id(IMAGE_PAD)
        self._vision_start_id = self._lookup_token_id(VISION_START)
        self._vision_end_id = self._lookup_token_id(VISION_END)

    def _lookup_token_id(self, token: str) -> int:
        tid = self.tokenizer.convert_tokens_to_ids(token)
        unk_id = getattr(self.tokenizer, "unk_token_id", None)
        if tid is None or (unk_id is not None and tid == unk_id):
            raise ValueError(
                f"Tokenizer does not recognize {token!r}. Qwen4VLRenderer "
                "requires a vision-enabled Qwen4 tokenizer."
            )
        return int(tid)

    def image_token_count(self, height: int, width: int) -> int:
        """Return the number of ``<|image_pad|>`` slots for an image."""
        h_bar, w_bar = smart_resize(
            height,
            width,
            factor=self.factor,
            min_pixels=self.min_pixels,
            max_pixels=self.max_pixels,
        )
        return (h_bar // self.factor) * (w_bar // self.factor)

    def image_chunk(
        self,
        data: Image,
        *,
        format: str = "png",
        height: int | None = None,
        width: int | None = None,
    ) -> ImageChunk:
        """Build an :class:`ImageChunk` with ``expected_tokens`` precomputed."""
        if height is None or width is None:
            height, width = image_part_size(
                image_part(data, format=format)  # type: ignore[arg-type]
            )
        return ImageChunk(
            type="image",
            data=data,
            format=format,  # type: ignore[typeddict-item]
            expected_tokens=self.image_token_count(height, width),
        )

    def _render_image_part(self, segs: list[_Segment], part: ImagePart) -> None:
        _validate_image_part_renderable(part)
        segs.append(
            _Segment(
                text=f"{VISION_START}{IMAGE_PAD}{VISION_END}",
                allow_special=True,
                trainable=False,
                image_part=part,
            )
        )

    def build_training_example(
        self,
        messages: list[Message],
        *,
        train_on: TrainOnWhat = TrainOnWhat.LAST_ASSISTANT,
        train_on_eos: bool = True,
        max_length: int | None = None,
        tools: list[ToolSpec] | None = None,
    ) -> TrainingExample:
        """Build chunked SFT example with interleaved text and image chunks."""
        segs = self._encode_segments(
            messages,
            tools=tools,
            add_generation_prompt=False,
            include_effort_system=True,
            train_on=train_on,
            train_on_eos=train_on_eos,
        )
        builder = _ChunkBuilder()
        for seg in segs:
            if seg.image_part is not None:
                part = seg.image_part
                h, w = image_part_size(part)
                expected = self.image_token_count(h, w)
                builder.add_text([self._vision_start_id], 0.0)
                builder.add_image(
                    data=part["image"],
                    format=part["format"],
                    expected_tokens=expected,
                    placeholder_id=self._image_pad_id,
                )
                builder.add_text([self._vision_end_id], 0.0)
            elif seg.text:
                toks = self._seg_tokenizer.encode_segment(
                    seg.text, allow_special=seg.allow_special
                )
                builder.add_text(toks, 1.0 if seg.trainable else 0.0)

        builder.finish()
        input_ids = builder.flat_ids
        weights = builder.weights
        model_input = builder.chunks

        if max_length is not None and len(input_ids) > max_length:
            model_input, expanded_length = _truncate_chunks_to_length(
                model_input, max_length
            )
            input_ids = input_ids[:expanded_length]
            weights = weights[:expanded_length]

        return TrainingExample(
            input_ids=input_ids,
            weights=weights,
            model_input=model_input,
        )


__all__ = [
    "AUDIO_END",
    "AUDIO_PAD",
    "AUDIO_START",
    "ENDOFTEXT",
    "IMAGE_PAD",
    "IM_END",
    "IM_START",
    "QWEN4_REASONING_EFFORT_INSTRUCTIONS",
    "SUPPORTED_REASONING_EFFORTS",
    "SUPPORTED_ROLES",
    "THINK_CLOSE",
    "THINK_OPEN",
    "TOOL_CALL_CLOSE",
    "TOOL_CALL_OPEN",
    "VIDEO_PAD",
    "VISION_END",
    "VISION_START",
    "Qwen4Renderer",
    "Qwen4VLRenderer",
    "normalize_qwen4_thinking_controls",
    "parse_qwen4_content_blocks",
    "parse_qwen4_response_ids",
]
