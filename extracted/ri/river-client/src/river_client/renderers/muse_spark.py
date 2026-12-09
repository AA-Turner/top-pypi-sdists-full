"""Muse Spark Open text, reasoning, tool and supervised-training rendering.

The reference is the checkpoint's ``chat_template.jinja``
(``meta-models/Muse-Spark-Open-816B-A42B`` at revision
``0fb02478b02565b2ce7fc57e6051c91172774ac9``). Each message is
``<|start|>ROLE<|message|>BODY`` closed by ``<|eot|>`` (end of turn) or
``<|eom|>`` (end of message, the same role continues). Assistant messages
name a recipient in the header:

```text
<|start|>assistant to=self<|message|>REASONING<|eom|>
<|start|>assistant to=commentary<|message|>UPDATE<|eom|>
<|start|>assistant to=get_weather<|message|><atem:function_calls>
<atem:invoke name="get_weather">
<atem:parameter name="city">Tokyo</atem:parameter>
</atem:invoke>
</atem:function_calls><|eot|>
<|start|>assistant to=user<|message|>ANSWER<|eot|>
```

(line breaks between messages are illustration only). ``<|eom|>`` is not a
stop token, so one sample can hold several assistant messages; the
generation prompt is ``<|start|>assistant`` and the model writes the
recipient. Response parsing needs the special tokens kept in the decoded
sample text.

Image parts render as the template's ``<|patch|>`` placeholder. Sample
prompts send the images beside the prompt and the server expands each
placeholder to ``<|image_start|>`` + ``<|patch|>`` x N + ``<|image_end|>``.
Training examples carry that expansion as ``model_input`` chunks, with N from
:func:`muse_spark_image_tokens`. Video and audio parts are rejected. Literal
``<image>``, ``<video>``, ``<audio>`` and ``<|`` in text are escaped as the
template does, so text cannot forge structure or media placeholders.
"""

from __future__ import annotations

import datetime
import itertools
import json
import math
import re
import uuid
from collections.abc import Iterator
from typing import Any

from river_client.renderers.base import (
    ContentPart,
    ImagePart,
    Message,
    ParsedResponse,
    Renderer,
    SamplePrompt,
    Tokenizer,
    ToolCall,
    ToolSpec,
    TrainOnWhat,
    TrainingExample,
    UnparsedToolCall,
    _ChunkBuilder,
    _truncate_chunks_to_length,
    image_part_size,
)

BOS = "<|begin_of_text|>"
END_OF_TEXT = "<|end_of_text|>"
START = "<|start|>"
MESSAGE = "<|message|>"
EOM = "<|eom|>"
EOT = "<|eot|>"
GENERATION_PROMPT = START + "assistant"
PATCH = "<|patch|>"
IMAGE_START = "<|image_start|>"
IMAGE_END = "<|image_end|>"

#: ``reasoning_effort`` values and the "Reasoning strength" each renders.
REASONING_EFFORT_STRENGTH = {"low": 8, "medium": 32, "high": 256, "xhigh": 512}
DEFAULT_REASONING_EFFORT = "xhigh"
DEFAULT_CUTOFF_DATE = "2026-01-04"
DEFERRED_RENDER_MODES = ("tool_name_and_description", "tool_name_only")

_INVOKE = re.compile(r'<atem:invoke name="([^"]*)">\n?(.*?)</atem:invoke>', re.S)
_PARAMETER = re.compile(
    r'<atem:parameter name="([^"]*)">(.*?)</atem:parameter>\n?', re.S
)
_CALLS_OPEN = "<atem:function_calls>"
_CALLS_CLOSE = "</atem:function_calls>"

_TOOL_PREAMBLE = (
    "In this environment you have access to a set of tools you can use to answer the user's question.\n\n"
    'You can invoke a function by writing a "<atem:function_calls>" block like the following as part of your reply to the user:\n'
    '<atem:function_calls>\n<atem:invoke name="$FUNCTION_NAME">\n<atem:parameter name="$PARAMETER_NAME">$PARAMETER_VALUE</atem:parameter>\n...\n</atem:invoke>\n</atem:function_calls>\n\n'
    "String and scalar parameters should be specified as is, while lists and objects should use JSON format. Note that spaces for string values are not stripped. The output is not expected to be valid XML and is parsed with regular expressions.\n"
    "Here are the functions available in JSONSchema format:\n"
)
_TOOL_EXAMPLES = (
    "\n\n"
    "Here are examples of how to call functions in the tool set. To make parallel tool calls, emit each call as its own message (one tool call per message) in consecutive messages, as shown below:\n"
    "(If the tool namespace is not specified, invoke the function directly as `example_function_name_1` rather than `example_tool_name_1.example_function_name_1`)\n\n"
    "to=example_tool_name_1.example_function_name_1\n\n"
    '<atem:function_calls>\n<atem:invoke name="example_tool_name_1.example_function_name_1">\n'
    '<atem:parameter name="example_parameter_1">value_1</atem:parameter>\n'
    "</atem:invoke>\n</atem:function_calls>\n\n"
    "to=example_tool_name_2.example_function_name_2\n\n"
    '<atem:function_calls>\n<atem:invoke name="example_tool_name_2.example_function_name_2">\n'
    '<atem:parameter name="example_parameter_2">This is the value for the second parameter\nthat can span\n"multiple" lines\n</atem:parameter>\n'
    '<atem:parameter name="example_parameter_3">value_3</atem:parameter>\n'
    "</atem:invoke>\n</atem:function_calls>"
)
_UNDEFINED = object()


# ─── Template escaping macros ────────────────────────────────────────────


def _esc(value: Any) -> str:
    """``esc``: break ``<|`` and bare media placeholders in caller text."""
    return (
        _str(value)
        .replace("<|", "< |")
        .replace("<image>", "< image>")
        .replace("<video>", "< video>")
        .replace("<audio>", "< audio>")
    )


def _esc_header(value: Any) -> str:
    return _esc(value).replace("\r", " ").replace("\n", " ")


def _esc_attr(value: Any) -> str:
    return (
        _esc_header(value)
        .replace("&", "&amp;")
        .replace('"', "&quot;")
        .replace("'", "&#39;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _unesc_attr(value: str) -> str:
    """Invert the entity part of :func:`_esc_attr` (``&amp;`` last)."""
    return (
        value.replace("&gt;", ">")
        .replace("&lt;", "<")
        .replace("&#39;", "'")
        .replace("&quot;", '"')
        .replace("&amp;", "&")
    )


def _str(value: Any) -> str:
    """Jinja's ``string`` filter for the values a template can receive."""
    if value is None:
        return "None"
    return value if isinstance(value, str) else str(value)


def _tojson(value: Any) -> str:
    """The Hugging Face chat-template ``tojson`` filter."""
    return json.dumps(value, ensure_ascii=False)


def _get(obj: Any, key: str) -> Any:
    """Jinja attribute lookup on a mapping: the item, or undefined."""
    return obj.get(key, _UNDEFINED) if isinstance(obj, dict) else _UNDEFINED


def _truthy(obj: Any, key: str) -> bool:
    value = _get(obj, key)
    return value is not _UNDEFINED and bool(value)


# ─── Content and tool calls ──────────────────────────────────────────────


def _content(message: Message) -> tuple[str, str]:
    """Return the escaped body and the raw reasoning of a message.

    River content lists carry reasoning as ``thinking`` parts; they are the
    reasoning when the message has no ``reasoning_content`` field.
    """
    content = message.get("content")
    reasoning = message.get("reasoning_content") or message.get("reasoning") or ""
    if content is None or isinstance(content, str):
        return _esc(content or ""), reasoning
    texts, thoughts = [], []
    for part in content:
        kind = part.get("type", "")
        if kind in ("text", "input_text", "output_text"):
            texts.append(_esc(part.get("text", "")))
        elif kind == "image":
            texts.append(PATCH)
        elif kind == "thinking" and message["role"] == "assistant":
            thoughts.append(part["thinking"])
        else:
            raise ValueError(
                f"Muse Spark text rendering does not support {kind!r} content in "
                f"{message['role']} messages"
            )
    return "".join(texts), reasoning or "".join(thoughts)


def _arguments(call: ToolCall) -> dict[str, Any]:
    arguments = call["function"].get("arguments")
    if isinstance(arguments, str):
        arguments = json.loads(arguments) if arguments.strip() else {}
    if not isinstance(arguments, dict):
        raise ValueError("Muse Spark tool call arguments must be a JSON object")
    return arguments


def _atem(call: ToolCall) -> str:
    """``render_atem``: one ``<atem:function_calls>`` block for one call."""
    parts = [
        '<atem:function_calls>\n<atem:invoke name="',
        _esc_attr(call["function"]["name"]),
        '">\n',
    ]
    for key, value in _arguments(call).items():
        if isinstance(value, bool):
            rendered = "true" if value else "false"
        elif value is None:
            rendered = "null"
        elif isinstance(value, (dict, list, tuple)):
            rendered = _esc(_tojson(value))
        else:
            rendered = _esc(value)
        parts += ['<atem:parameter name="', _esc_attr(key), '">', rendered]
        parts.append("</atem:parameter>\n")
    parts.append("</atem:invoke>\n</atem:function_calls>")
    return "".join(parts)


# ─── Tool declarations and recipients ────────────────────────────────────


def _function(tool: Any) -> Any:
    function = _get(tool, "function")
    return tool if function is _UNDEFINED else function


def _fn_line(name: Any, fn: Any, deferred: bool, mode: str) -> str:
    desc = fn["description"] if _truthy(fn, "description") else ""
    params = fn["parameters"] if _truthy(fn, "parameters") else {}
    if deferred:
        desc = (
            "" if mode == "tool_name_only" else _str(desc) + " "
        ) + "[deferred: use tool_search to load full schema]"
        return (
            '\n{"name": '
            + _esc(_tojson(name))
            + ', "description": '
            + _esc(_tojson(desc))
            + ', "defer_loading": true}'
        )
    if isinstance(params, dict) and not params:
        rendered = '{"type": "object", "properties": {}, "additionalProperties": false}'
    elif isinstance(params, dict) and "additionalProperties" not in params:
        rendered = _tojson(params)[:-1] + ', "additionalProperties": false}'
    else:
        rendered = _tojson(params)
    return (
        '\n{"name": '
        + _esc(_tojson(name))
        + ', "description": '
        + _esc(_tojson(desc))
        + ', "parameters": '
        + _esc(rendered)
        + "}"
    )


def _is_namespace(tool: Any) -> bool:
    return _get(tool, "type") == "namespace"


def _tool_defs(tools: list[Any], mode: str) -> str:
    meta, fns, loose = "", "", False
    for tool in tools:
        if _is_namespace(tool):
            ns_deferred = _truthy(tool, "defer_loading")
            ns_desc = tool["description"] if _truthy(tool, "description") else ""
            members = tool["tools"] if _truthy(tool, "tools") else []
            flags = [_get(_function(member), "defer_loading") for member in members]
            some_true = any(flag is not False for flag in flags)
            some_false = any(flag is False for flag in flags)
            if ns_deferred:
                ns_desc = (
                    "[deferred: use tool_search to load descriptions and schemas]"
                    if mode == "tool_name_only"
                    else (_str(ns_desc) + " " if ns_desc else "")
                    + "[deferred: use tool_search to discover functions]"
                )
            meta += (
                '\n{"name": '
                + _esc(_tojson(tool["name"]))
                + ', "description": '
                + _esc(_tojson(ns_desc))
                + (', "has_deferred_functions": true}' if ns_deferred else "}")
            )
            for member in members:
                fn = _function(member)
                eager = some_true and some_false and _get(fn, "defer_loading") is False
                if not ns_deferred or eager or mode == "tool_name_only":
                    fns += _fn_line(
                        _str(tool["name"]) + "." + _str(fn["name"]),
                        fn,
                        (not eager) if ns_deferred else _truthy(fn, "defer_loading"),
                        mode,
                    )
        else:
            fn = _function(tool)
            if not loose:
                meta += '\n{"name": "", "description": ""}'
                loose = True
            fns += _fn_line(fn["name"], fn, _truthy(fn, "defer_loading"), mode)
    return (
        _TOOL_PREAMBLE
        + "// Tool metadata"
        + meta
        + "\n// Function schemas"
        + fns
        + _TOOL_EXAMPLES
    )


def _valid_recipients(tools: list[Any] | None) -> str:
    recipients = ['"self"', '"commentary"']
    lines = [
        "Use the appropriate recipient for each message:\n\n",
        '- "self": private reasoning and tool planning.\n',
        '- "commentary": user-visible intermediate updates while the assistant will continue working, including messages sent to the user before or between tool calls.\n',
    ]
    if tools:
        first, namespaces = None, []
        for tool in tools:
            if _is_namespace(tool):
                namespaces.append('"' + _esc_header(tool["name"]) + '.*"')
            elif first is None:
                first = _function(tool)["name"]
        if first is not None:
            recipients.append('"[func_name] (e.g., ' + _esc_header(first) + ')"')
        recipients += namespaces
        lines.append('- "tool" or "[tool name]": the name of the tool to call.\n')
    recipients.append('"user"')
    lines.append(
        '- "user": messages that end the assistant turn, such as a completed response or clarification question that waits for the user\'s reply; do not use for pre-tool updates or partial responses.\n'
    )
    lines.append("\n# Valid recipients: " + ", ".join(recipients) + ".")
    return "".join(lines).strip()


def _system_instructions(message: Message) -> str:
    instructions, _ = _content(message)
    for old, new in (
        ("Reasoning effort", "Reasoning strength"),
        ("Reasoning Effort", "Reasoning Strength"),
        ("reasoning effort", "reasoning strength"),
        ("REASONING EFFORT", "REASONING STRENGTH"),
    ):
        instructions = instructions.replace(old, new)
    return instructions


def _tool_name(message: Message, history: list[Message]) -> str:
    """The tool message's name, else the name of its call in ``history``.

    As in the template, an unmatched ``tool_call_id`` names the tool itself.
    """
    name = message.get("name")
    if name:
        return name
    call_id = message.get("tool_call_id")
    name = call_id or ""
    for item in history:
        for call in item.get("tool_calls") or []:
            if call_id is not None and call.get("id") == call_id:
                name = call["function"]["name"]
    if not name:
        raise ValueError("tool message has no name and no matching tool_call_id")
    return name


class MuseSparkRenderer(Renderer):
    """Muse Spark Open chat renderer (text and tools).

    Args:
        tokenizer: The Muse Spark tokenizer.
        reasoning_effort: ``low``, ``medium``, ``high`` or ``xhigh``
            (default). The system turn renders it as "Reasoning strength"
            8, 32, 256 or 512.
        current_date: The ``Current date:`` line. ``None`` (default) uses the
            local date at each render, as the template's ``strftime_now``
            does; an empty string omits the line.
        cutoff_date: The ``Knowledge cutoff:`` line.
        strip_thinking_from_history: Drop reasoning from assistant turns
            before the last user turn. The template keeps all reasoning, so
            the default is ``False``.
        deferred_render_mode: How deferred tools render
            (``tool_name_and_description`` or ``tool_name_only``).
    """

    def __init__(
        self,
        tokenizer: Tokenizer,
        *,
        reasoning_effort: str = DEFAULT_REASONING_EFFORT,
        current_date: str | None = None,
        cutoff_date: str = DEFAULT_CUTOFF_DATE,
        strip_thinking_from_history: bool = False,
        deferred_render_mode: str = DEFERRED_RENDER_MODES[0],
    ) -> None:
        super().__init__(tokenizer)
        if reasoning_effort not in REASONING_EFFORT_STRENGTH:
            raise ValueError(
                f"Unsupported reasoning_effort: {reasoning_effort}. Expected one of: "
                "low, medium, high, xhigh."
            )
        if deferred_render_mode not in DEFERRED_RENDER_MODES:
            raise ValueError(
                f"deferred_render_mode must be one of {DEFERRED_RENDER_MODES}"
            )
        self.reasoning_effort = reasoning_effort
        self.current_date = current_date
        self.cutoff_date = cutoff_date
        self.strip_thinking_from_history = strip_thinking_from_history
        self.deferred_render_mode = deferred_render_mode

    # ─── Rendering ──────────────────────────────────────────────────────

    def _date(self) -> str:
        if self.current_date is None:
            return datetime.datetime.now().strftime("%Y-%m-%d")
        return self.current_date

    def _system(self, messages: list[Message], tools: list[Any] | None) -> str:
        instructions = ""
        if messages and messages[0]["role"] in ("system", "developer"):
            instructions = _system_instructions(messages[0])
        parts = [
            "You are a helpful AI assistant.",
            f"Knowledge cutoff: {self.cutoff_date}.",
        ]
        if date := self._date():
            parts.append(f"Current date: {date}.")
        if instructions:
            parts.append(instructions)
        if tools:
            parts.append(_tool_defs(tools, self.deferred_render_mode).strip())
        if "reasoning strength:" not in instructions.lower():
            strength = REASONING_EFFORT_STRENGTH[self.reasoning_effort]
            parts.append(f"Reasoning strength: {strength}.")
        parts.append(_valid_recipients(tools))
        return START + "system" + MESSAGE + "\n\n".join(parts) + EOT

    def _render(
        self, messages: list[Message], history: list[Message]
    ) -> list[tuple[str, str, str]]:
        """Render messages to ``(role, header, body)`` triples.

        The first assistant header is the generation prompt; the body holds
        everything the model writes after it, including later assistant
        headers and the closing marker.
        """
        rendered = []
        last_user = max(
            (i for i, m in enumerate(messages) if m["role"] == "user"), default=-1
        )
        for index, message in enumerate(messages):
            role = message["role"]
            following = (
                messages[index + 1]["role"] if index + 1 < len(messages) else None
            )
            end_token = EOM if following == role else EOT
            body, reasoning = _content(message)
            if role in ("system", "developer"):
                rendered.append((role, START + role + MESSAGE, body + EOT))
            elif role == "user":
                stamp = ""
                timestamp = message.get("timestamp")
                if message.get("render_timestamp") and timestamp:
                    if isinstance(timestamp, str):
                        stamp = "[" + _esc_header(timestamp) + "] "
                    elif hasattr(timestamp, "strftime"):
                        stamp = (
                            "["
                            + timestamp.strftime("%a %Y-%m-%d %H:%M %Z").strip()
                            + "] "
                        )
                rendered.append((role, START + "user" + MESSAGE, stamp + body + EOT))
            elif role == "tool":
                name = _tool_name(message, history)
                rendered.append(
                    (
                        role,
                        START + "tool " + _esc_header(name) + MESSAGE,
                        '<tool_output name="'
                        + _esc_attr(name)
                        + '">\n'
                        + body
                        + "\n</tool_output>"
                        + EOT,
                    )
                )
            elif role == "assistant":
                if self.strip_thinking_from_history and index < last_user:
                    reasoning = ""
                rendered.append(
                    (
                        role,
                        GENERATION_PROMPT,
                        self._assistant(message, body, reasoning, end_token),
                    )
                )
        return rendered

    @staticmethod
    def _assistant(message: Message, body: str, reasoning: str, end_token: str) -> str:
        """An assistant message without its leading ``<|start|>assistant``."""
        out = []
        if reasoning:
            out.append(" to=self" + MESSAGE + _esc(reasoning) + EOM)
        calls = message.get("tool_calls") or []
        if calls:
            if body:
                out.append(" to=commentary" + MESSAGE + body + EOM)
            for position, call in enumerate(calls):
                last = position == len(calls) - 1
                out.append(
                    " to="
                    + _esc_header(call["function"]["name"])
                    + MESSAGE
                    + _atem(call)
                    + (end_token if last else EOM)
                )
        elif body or not reasoning:
            recipient = message.get("recipient") or "user"
            if recipient == "user":
                end_turn = True
            elif recipient in ("self", "commentary"):
                end_turn = False
            else:
                end_turn = bool(message.get("end_turn"))
            out.append(
                " to="
                + _esc_header(recipient)
                + MESSAGE
                + body
                + (EOT if end_turn else EOM)
            )
        return GENERATION_PROMPT.join(out)

    def _conversation(
        self, messages: list[Message], tools: list[Any] | None
    ) -> tuple[str, list[tuple[str, str, str]]]:
        rest = messages
        if messages and messages[0]["role"] in ("system", "developer"):
            rest = messages[1:]
        return BOS + self._system(messages, tools), self._render(rest, messages)

    def build_prompt_str(
        self,
        messages: list[Message],
        *,
        tools: list[ToolSpec] | None = None,
    ) -> str:
        prefix, rendered = self._conversation(messages, tools)
        return (
            prefix
            + "".join(header + body for _, header, body in rendered)
            + GENERATION_PROMPT
        )

    def build_sample_prompt(
        self,
        messages: list[Message],
        *,
        tools: list[ToolSpec] | None = None,
    ) -> SamplePrompt:
        return _with_images(self.build_prompt_str(messages, tools=tools), messages)

    def build_continuation_prompt(
        self, messages: list[Message], *, last_stop: str | None
    ) -> SamplePrompt:
        """Frame new user or tool messages after an exact sampled prefix.

        Tool messages need a ``name``: the earlier assistant calls are not
        available to resolve a ``tool_call_id``.
        """
        if any(m["role"] not in ("user", "tool") for m in messages):
            raise ValueError("Muse Spark continuations require user or tool messages")
        if last_stop not in (None, EOT):
            raise ValueError(f"Cannot continue Muse Spark after stop {last_stop!r}")
        if any(m["role"] == "tool" and not m.get("name") for m in messages):
            raise ValueError("Muse Spark continuation tool messages need a name")
        rendered = self._render(messages, [])
        return _with_images(
            ("" if last_stop == EOT else EOT)
            + "".join(header + body for _, header, body in rendered)
            + GENERATION_PROMPT,
            messages,
        )

    # ─── Parsing ────────────────────────────────────────────────────────

    def get_stop_strings(self) -> list[str]:
        return [EOT, END_OF_TEXT]

    def parse_response(
        self, text: str, *, tools: list[ToolSpec] | None = None
    ) -> ParsedResponse:
        """Parse a sample decoded with special tokens kept.

        ``self`` messages become thinking parts, ``user`` and ``commentary``
        messages text parts, and other recipients tool calls. Parameter values
        decode as JSON when they parse, else as the raw string; a parameter
        the tool schema types as ``string`` always keeps the raw string.
        """
        stop_found = False
        for stop in self.get_stop_strings():
            if text.endswith(stop):
                text, stop_found = text[: -len(stop)], True
                break
        text = text.removeprefix(GENERATION_PROMPT)
        parts: list[ContentPart] = []
        calls: list[ToolCall] = []
        errors: list[UnparsedToolCall] = []
        segments = re.split(r"<\|eom\|>|<\|eot\|>", text)
        for position, segment in enumerate(segments):
            complete = stop_found or position < len(segments) - 1
            header, separator, body = segment.partition(MESSAGE)
            if not separator:
                if segment and complete:
                    errors.append(
                        {"raw_text": segment, "error": "Muse message has no header"}
                    )
                continue
            recipient = _recipient(header)
            if recipient is None:
                parts.append({"type": "text", "text": body})
            elif recipient == "self":
                parts.append({"type": "thinking", "thinking": body})
            elif recipient in ("user", "commentary"):
                parts.append({"type": "text", "text": body})
            elif complete or body.rstrip().endswith(_CALLS_CLOSE):
                parsed, failed = _parse_tool_calls(body, tools)
                calls += parsed
                errors += failed
        message: Message = {"role": "assistant", "content": parts}
        if calls:
            # The model writes no call IDs, and tool results find their call
            # by ID across the whole conversation, so each ID is unique.
            for call in calls:
                call["id"] = f"call_{uuid.uuid4().hex}"
            message["tool_calls"] = calls
        if errors:
            message["unparsed_tool_calls"] = errors
        return ParsedResponse(message=message, stop_found=stop_found)

    # ─── Training ───────────────────────────────────────────────────────

    def build_training_example(
        self,
        messages: list[Message],
        *,
        train_on: TrainOnWhat = TrainOnWhat.LAST_ASSISTANT,
        train_on_eos: bool = True,
        max_length: int | None = None,
        tools: list[ToolSpec] | None = None,
    ) -> TrainingExample:
        """Weight the tokens the model writes after ``<|start|>assistant``.

        The closing ``<|eot|>`` is weighted when ``train_on_eos`` is set. An
        ``<|eom|>`` is never a stop token, so it is weighted as content.
        Images become ``model_input`` image chunks between unweighted
        ``<|image_start|>`` and ``<|image_end|>`` tokens.
        """
        if train_on not in (TrainOnWhat.LAST_ASSISTANT, TrainOnWhat.ALL_ASSISTANT):
            raise ValueError(f"Unsupported train_on={train_on!r}")
        if max_length is not None and max_length < 1:
            raise ValueError("max_length must be positive")
        prefix, rendered = self._conversation(messages, tools)
        last = max(
            (i for i, item in enumerate(rendered) if item[0] == "assistant"),
            default=-1,
        )
        images = iter(_images(messages))
        builder = _ChunkBuilder()
        encode = self.tokenizer.encode

        def emit(text: str, weight: float) -> None:
            # Escaping keeps caller text from forming PATCH, so every PATCH
            # here is an image part.
            for index, piece in enumerate(text.split(PATCH)):
                if index:
                    part = next(images)
                    height, width = image_part_size(part)
                    builder.add_text(encode(IMAGE_START, add_special_tokens=False), 0.0)
                    builder.add_image(
                        data=part["image"],
                        format=part["format"],
                        expected_tokens=muse_spark_image_tokens(height, width),
                        placeholder_id=self._patch_id(),
                    )
                    builder.add_text(encode(IMAGE_END, add_special_tokens=False), 0.0)
                builder.add_text(encode(piece, add_special_tokens=False), weight)

        emit(prefix, 0.0)
        for index, (role, header, body) in enumerate(rendered):
            trainable = role == "assistant" and (
                train_on == TrainOnWhat.ALL_ASSISTANT or index == last
            )
            emit(header, 0.0)
            if body.endswith(EOT):
                emit(body[: -len(EOT)], float(trainable))
                emit(EOT, float(trainable and train_on_eos))
            else:
                emit(body, float(trainable))
        builder.finish()
        if not any(chunk["type"] == "image" for chunk in builder.chunks):
            return TrainingExample(
                input_ids=builder.flat_ids[:max_length],
                weights=builder.weights[:max_length],
            )
        chunks, count = builder.chunks, len(builder.flat_ids)
        if max_length is not None:
            chunks, count = _truncate_chunks_to_length(chunks, max_length)
        return TrainingExample(
            builder.flat_ids[:count], builder.weights[:count], chunks
        )

    def _patch_id(self) -> int:
        ids = self.tokenizer.encode(PATCH, add_special_tokens=False)
        if len(ids) != 1:
            raise ValueError("the tokenizer does not encode <|patch|> as one token")
        return ids[0]

    @staticmethod
    def _escapes_image_placeholder(text: str) -> bool:
        return text not in _esc(text)

    def build_system_message_with_tools(
        self, tools: list[ToolSpec], system_prompt: str = ""
    ) -> Message:
        raise NotImplementedError(
            "Muse Spark renders tools in its own system turn; pass tools= to "
            "build_prompt_str or build_training_example"
        )


def _recipient(header: str) -> str | None:
    """The recipient of a generated message header, or None if malformed.

    The first header follows the ``<|start|>assistant`` prompt (`` to=X``);
    later ones repeat ``<|start|>assistant to=X``.
    """
    header = header.removeprefix(START).removeprefix("assistant")
    if not header.startswith(" to="):
        return None
    return header[len(" to=") :]


def _named_functions(tools: list[ToolSpec] | None) -> Iterator[tuple[str, Any]]:
    """Every callable function with the name the model invokes it by.

    Namespace members are called by their qualified name (``files.write``),
    as the system turn renders them.
    """
    for tool in tools or []:
        if _is_namespace(tool):
            for member in tool.get("tools") or []:
                fn = _function(member)
                if isinstance(fn, dict):
                    yield f"{tool.get('name')}.{fn.get('name')}", fn
        else:
            fn = _function(tool)
            if isinstance(fn, dict):
                yield fn.get("name"), fn


def _string_parameters(tools: list[ToolSpec] | None, name: str) -> set[str]:
    for qualified, fn in _named_functions(tools):
        if qualified == name:
            properties = (fn.get("parameters") or {}).get("properties") or {}
            return {
                key
                for key, schema in properties.items()
                if isinstance(schema, dict) and schema.get("type") == "string"
            }
    return set()


def _parse_tool_calls(
    body: str, tools: list[ToolSpec] | None
) -> tuple[list[ToolCall], list[UnparsedToolCall]]:
    stripped = body.strip()
    if not (stripped.startswith(_CALLS_OPEN) and stripped.endswith(_CALLS_CLOSE)):
        return [], [{"raw_text": body, "error": "Invalid Muse tool-call framing"}]
    inner = stripped[len(_CALLS_OPEN) : -len(_CALLS_CLOSE)].strip("\n")
    calls: list[ToolCall] = []
    errors: list[UnparsedToolCall] = []
    position = 0
    for match in _INVOKE.finditer(inner):
        if inner[position : match.start()].strip():
            errors.append(
                {
                    "raw_text": inner[position : match.start()],
                    "error": "Invalid Muse tool-call framing",
                }
            )
        position = match.end()
        name = _unesc_attr(match[1])
        strings = _string_parameters(tools, name)
        arguments: dict[str, Any] = {}
        consumed = 0
        valid = bool(name)
        for parameter in _PARAMETER.finditer(match[2]):
            key = _unesc_attr(parameter[1])
            if parameter.start() != consumed or key in arguments:
                valid = False
                break
            consumed = parameter.end()
            raw = parameter[2]
            arguments[key] = raw if key in strings else _json_or_raw(raw)
        if not valid or consumed != len(match[2]):
            errors.append({"raw_text": match[0], "error": "Invalid Muse tool call"})
            continue
        calls.append(
            {
                "type": "function",
                "id": None,
                "function": {
                    "name": name,
                    "arguments": json.dumps(arguments, ensure_ascii=False),
                },
            }
        )
    if inner[position:].strip():
        errors.append(
            {"raw_text": inner[position:], "error": "Incomplete Muse tool call"}
        )
    return calls, errors


def _json_or_raw(raw: str) -> Any:
    """The checkpoint's value parser: JSON when it parses, else the raw text."""
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


# ─── Images ─────────────────────────────────────────────────────────────


def _images(messages: list[Message]) -> list[ImagePart]:
    return [
        part
        for message in messages
        if isinstance(message.get("content"), list)
        for part in message["content"]
        if part.get("type") == "image"
    ]


def _with_images(prompt: str, messages: list[Message]) -> SamplePrompt:
    images = _images(messages)
    return SamplePrompt(
        prompt, [p["image"] for p in images], [p["format"] for p in images]
    )


def muse_spark_image_tokens(
    height: int,
    width: int,
    *,
    patch_size: int = 14,
    merge_size: int = 2,
    max_image_tokens: int = 4096,
) -> int:
    """``<|patch|>`` count of one image: the checkpoint processor's
    ``smart_resize`` grid of 28-px cells, without a training runtime."""
    if height <= 0 or width <= 0:
        raise ValueError("Muse Spark images must have positive dimensions")
    factor = patch_size * merge_size
    ideal_h, ideal_w = height / factor, width / factor
    ratio = ideal_w / ideal_h
    if ideal_h * ideal_w > max_image_tokens:
        ideal_h = (max_image_tokens / ratio) ** 0.5
        ideal_w = ideal_h * ratio
    # The reference takes min() over list(set(product)); keep its tie order.
    candidates = [
        (h, w)
        for h, w in set(
            itertools.product(
                [math.floor(ideal_h), math.ceil(ideal_h)],
                [math.floor(ideal_w), math.ceil(ideal_w)],
            )
        )
        if h >= 1 and w >= 1 and h * w <= max_image_tokens
    ]
    if not candidates:
        candidates = [(max(1, round(ideal_h)), max(1, round(ideal_w)))]
    h, w = min(candidates, key=lambda grid: abs(grid[0] / grid[1] - height / width))
    return h * w
