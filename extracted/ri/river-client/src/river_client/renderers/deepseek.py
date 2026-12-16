"""DeepSeek V4 / V4.1 renderer for chat template formatting.

DeepSeek V4 and V4.1 checkpoints (``deepseek-ai/DeepSeek-V4-Flash-0731``,
``deepseek-ai/DeepSeek-V4.1-Flash`` and their quantized twins) ship **no**
``chat_template.jinja`` — each release carries a reference Python encoder
instead — so ``tokenizer.apply_chat_template`` is unavailable and every
caller has to hand-roll the format. Hand-rolling it is
what this renderer exists to stop: the V4 generation prompt MUST end with a
thinking marker, and dropping it does not fail loudly, it silently produces
a model that decides per sample whether it is reasoning.

Format (this renderer and river-serve's built-in
``DEEPSEEK_V4_CHAT_TEMPLATE`` are two implementations of ONE authority, the
reference encoder — never of each other; see ``_schema_json``)::

    <｜begin▁of▁sentence｜>{system}
    <｜User｜>{question}
    <｜Assistant｜></think>{previous answer}<｜end▁of▁sentence｜>
    <｜User｜>{follow-up}
    <｜Assistant｜><think>

The generation prompt closes with ``<think>`` in thinking mode and
``</think>`` in chat mode — those two tokens ARE the mode switch. A prompt
that stops at the bare ``<｜Assistant｜>`` marker selects neither: the model
then opens a reasoning block on roughly half of samples and never closes it
on the rest, which burns the token budget without ever reaching an answer.

History assistant turns render with the reasoning dropped
(``<｜Assistant｜></think>``), matching the reference encoder's
``drop_thinking`` default — EXCEPT when the request carries tools, which
turns dropping off for the whole conversation, so every past assistant turn
keeps ``<think>{reasoning}</think>``. Reasoning comes from
``reasoning_content`` when present, else from a ``<think>`` block in the
content. Pass ``strip_thinking_from_history=False`` to keep it in the
tool-less case too.

Tool calls use the DSML dialect that river-serve parses with
``--tool-call-parser deepseek``.

V4.1 (``v41=True``) keeps this structure and changes three things, mirroring
the checkpoint's ``encoding/encoding.py``: the DSML tag names carry a leading
space (``<｜DSML｜ calls>`` / `` invoke`` / `` parameter``) and tools may be
namespaced (``ns::name``); thinking mode opens the conversation with a
numeric effort prefix behind the ``<｜System｜>`` token; and a leading or
mid-conversation system message is framed by that token too. Like SGLang,
the empty tools-hosting system message is only inserted when tools are
present, because V4.1 renders even an empty one as a token.

V4.1-Flash-1214 (``v41_1214=True``) renders the same text as V4.1 but
tokenizes it the way its ``encoding/encoding.py`` ``tokenize_prompt`` does:
only the control tokens the template itself writes are encoded as control
tokens. Control-token spellings inside message text (user, system and tool
text, tool schemas, tool names, and assistant content and reasoning) are
encoded as ordinary text, except the eight grounding markers
(``<｜ref｜>`` / ``<｜/ref｜>``, ``<｜box｜>`` / ``<｜/box｜>``, ``<｜point｜>``
/ ``<｜/point｜>`` and ``<｜polygon｜>`` / ``<｜/polygon｜>``), which stay
control tokens in assistant content, reasoning and tool-call arguments.
Prompts and training examples therefore carry token ids built by the
renderer; a 1214 prompt string encoded verbatim would turn quoted markup
into control tokens.
"""

from __future__ import annotations

import bisect
import json
import math
import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, cast

from river_client.images import Image
from river_client.renderers.tool_arguments import (
    decode_json_marked,
    find_outside_json_strings,
    standard_json,
)
from river_client.renderers.base import (
    parsed_text_content,
    _ChunkBuilder,
    _truncate_chunks_to_length,
    ContentPart,
    ImageChunk,
    ImageFormat,
    ImagePart,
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
    TrainOnWhat,
    TrainingExample,
    UnparsedToolCall,
    image_part,
    image_part_size,
)

# ─── Constants ───────────────────────────────────────────────────────────

# DeepSeek's marker tokens are delimited by FULLWIDTH VERTICAL LINE (U+FF5C),
# not ASCII "|", and the word separators are LOWER ONE EIGHTH BLOCK (U+2581).
# They are single vocab entries; substituting the ASCII lookalikes tokenizes
# into unrelated pieces.
_BOS = "<｜begin▁of▁sentence｜>"
_EOS = "<｜end▁of▁sentence｜>"
_USER = "<｜User｜>"
_ASSISTANT = "<｜Assistant｜>"
#: V4.1 only: frames the conversation opener (effort prefix and/or a leading
#: system message) and every mid-conversation system message.
_SYSTEM = "<｜System｜>"

_THINK_OPEN = "<think>"
_THINK_CLOSE = "</think>"

_TOOL_RESULT_OPEN = "<tool_result>"
_TOOL_RESULT_CLOSE = "</tool_result>"

#: V4.1's reference encoder replaces each structured image content block with
#: one placeholder. The serving image processor expands it to the model's full
#: image-token span after decoding the corresponding image bytes.
_IMAGE_PLACEHOLDER = "<｜deepseek_image｜>"

# Defaults from DeepSeek-V4.1-Flash's vision_config. The worker verifies the
# resulting expected_tokens against its own processor before using the sample.
_VISION_PATCH_SIZE = 14
_VISION_DOWNSAMPLE_RATIO = 3
_VISION_MAX_IMAGE_TOKENS = 1024
_VISION_MIN_PIXELS = 295936  # 544 x 544

_DSML = "｜DSML｜"

#: V4.1's `render_reasoning_effort`: the numeric budget prefix thinking mode
#: opens with, and the tier names it maps onto it. Default `high`, like the
#: encoder and SGLang's `SGLANG_DSV41_REASONING_EFFORT`.
_EFFORT_TEMPLATE = (
    "Reasoning Effort: {budget} "
    "(range 1-100, the higher the value, the more thorough the reasoning)\n\n"
)
_EFFORT_TIERS = {"low": 50, "high": 75, "max": 100}
_EFFORT_DEFAULT = "high"

#: V4.1-Flash-1214's grounding markers: the only control tokens that keep
#: their ids inside assistant-written text (``_GROUNDING_TOKENS`` in its
#: ``encoding/encoding.py``, same order).
_GROUNDING_TOKENS = (
    "<｜/polygon｜>",
    "<｜polygon｜>",
    "<｜/point｜>",
    "<｜point｜>",
    "<｜/box｜>",
    "<｜box｜>",
    "<｜/ref｜>",
    "<｜ref｜>",
)


def _token_pattern(tokens: Iterable[str]) -> re.Pattern[str]:
    return re.compile("|".join(re.escape(token) for token in tokens))


_GROUNDING_PATTERN = _token_pattern(_GROUNDING_TOKENS)
# A rejected call block written back is DSML the model produced.
_REJECTED_CALL_PATTERN = _token_pattern((_DSML, *_GROUNDING_TOKENS))
# The control tokens the tools instruction block writes around its prose.
_TOOLS_TEMPLATE_PATTERN = _token_pattern((_DSML, _THINK_OPEN, _THINK_CLOSE))


@dataclass(frozen=True)
class _Marked:
    """Rendered text and the spans of it the template wrote as control tokens.

    Only V4.1-Flash-1214 tokenizes by the spans (the encoder's ``_Prompt``);
    every other generation encodes :attr:`text` as one string.
    """

    text: str = ""
    spans: tuple[tuple[int, int], ...] = ()

    def __add__(self, other: _Marked | str) -> _Marked:
        return _join((self, other))

    def __radd__(self, other: str) -> _Marked:
        return _join((other, self))

    def removesuffix(self, suffix: str) -> _Marked:
        if not suffix or not self.text.endswith(suffix):
            return self
        end = len(self.text) - len(suffix)
        return _Marked(self.text[:end], tuple(s for s in self.spans if s[1] <= end))


def _join(parts: Iterable[_Marked | str], separator: str = "") -> _Marked:
    texts: list[str] = []
    spans: list[tuple[int, int]] = []
    offset = 0
    for part in parts:
        if texts:
            offset += len(separator)
        if isinstance(part, _Marked):
            spans.extend((start + offset, end + offset) for start, end in part.spans)
            part = part.text
        texts.append(part)
        offset += len(part)
    return _Marked(separator.join(texts), tuple(spans))


def _control(token: str) -> _Marked:
    """A control token the template writes."""
    return _Marked(token, ((0, len(token)),) if token else ())


def _mark_matches(text: _Marked | str, pattern: re.Pattern[str]) -> _Marked:
    """``text`` with every match of ``pattern`` marked as a control token."""
    marked = text if isinstance(text, _Marked) else _Marked(text)
    spans = [*marked.spans, *(m.span() for m in pattern.finditer(marked.text))]
    return _Marked(marked.text, tuple(sorted(spans)))


def _assistant_text(text: _Marked | str) -> _Marked:
    """Assistant-written text: grounding markers stay control tokens."""
    return _mark_matches(text, _GROUNDING_PATTERN)


def _dsml_tag(prefix: str, name: str, suffix: str = "") -> _Marked:
    return _join((prefix, _control(_DSML), name + suffix))


#: The control tokens a 1214 reply is parsed by, and the spellings that are
#: text when they are not those ids.
_RESPONSE_MARKUP = (_DSML, _THINK_OPEN, _THINK_CLOSE)
_RESPONSE_LITERALS = (*_RESPONSE_MARKUP, _EOS)
_RESPONSE_LITERAL_PATTERN = _token_pattern(
    sorted(_RESPONSE_LITERALS, key=len, reverse=True)
)


def _sentinel(texts: Iterable[str]) -> str:
    """A private-use character none of ``texts`` contains."""
    seen = set("".join(texts))
    return next(chr(c) for c in range(0xF0000, 0xFFFFE) if chr(c) not in seen)


def _restore_marked(
    text: str, literals: dict[str, str]
) -> tuple[str, tuple[tuple[int, int], ...]]:
    """Restore fenced literals in ``text`` and locate the control markup left.

    Markup still spelled out in ``text`` came from control-token ids (literal
    spellings are fenced), so its spans in the restored text are controls.
    """
    pattern = _token_pattern(
        sorted([*literals, *_RESPONSE_MARKUP], key=len, reverse=True)
    )
    pieces: list[str] = []
    spans: list[tuple[int, int]] = []
    length = cursor = 0
    for match in pattern.finditer(text):
        plain = text[cursor : match.start()]
        token = literals.get(match.group(), match.group())
        if match.group() not in literals:
            spans.append((length + len(plain), length + len(plain) + len(token)))
        pieces += [plain, token]
        length += len(plain) + len(token)
        cursor = match.end()
    pieces.append(text[cursor:])
    return "".join(pieces), tuple(spans)


def _rejected_calls(message: Message) -> _Marked:
    """A message's rejected call blocks, as the model wrote them.

    Blocks parsed by token id carry their control spans. Any other block is
    model output whose DSML and grounding markers are taken as controls.
    """
    blocks: list[_Marked] = []
    for call in message.get("unparsed_tool_calls", []):
        spans = call.get("control_spans")
        if spans is None:
            blocks.append(_mark_matches(call["raw_text"], _REJECTED_CALL_PATTERN))
        else:
            controls = _Marked(call["raw_text"], tuple((s, e) for s, e in spans))
            blocks.append(_mark_matches(controls, _GROUNDING_PATTERN))
    return _join(blocks)


def _restore_literals(value: Any, literals: dict[str, str]) -> Any:
    if isinstance(value, str):
        for key, token in literals.items():
            value = value.replace(key, token)
        return value
    if isinstance(value, list):
        return [_restore_literals(item, literals) for item in value]
    if isinstance(value, dict):
        return {key: _restore_literals(item, literals) for key, item in value.items()}
    return value


def _control_ids(tokenizer: Any) -> dict[str, int]:
    """The ids of ``tokenizer``'s added tokens (needs a fast tokenizer)."""
    return _literal_parts(tokenizer)[1]


def _literal_parts(tokenizer: Any) -> tuple[Any, dict[str, int]]:
    backend = getattr(tokenizer, "backend_tokenizer", None)
    if backend is None:
        raise TypeError(
            "DeepSeek V4.1-Flash-1214 prompts need a Hugging Face fast tokenizer"
        )
    return _literal_tokenizer(
        backend,
        backend.get_vocab_size(with_added_tokens=False),
        len(backend.get_added_tokens_decoder()),
    )


@lru_cache(maxsize=2)
def _literal_tokenizer(
    backend: Any, model_vocab_size: int, added_token_count: int
) -> tuple[Any, dict[str, int]]:
    """A copy of ``backend`` without its added tokens, and their ids.

    The encoder's ``_literal_tokenizer``: both counts are part of the cache
    key, so vocabulary additions invalidate the copy, and padding and
    truncation a caller enabled on the shared backend never apply to slices.
    """
    del model_vocab_size, added_token_count
    data = json.loads(backend.to_str())
    special_ids = {token["content"]: token["id"] for token in data["added_tokens"]}
    data["added_tokens"] = []
    data["padding"] = None
    data["truncation"] = None
    return type(backend).from_str(json.dumps(data, ensure_ascii=False)), special_ids


def _tokenize_marked(
    tokenizer: Any, prompt: _Marked, weights: list[tuple[int, float]] | None = None
) -> tuple[list[int], list[float], list[int]]:
    """V4.1-Flash-1214's ``tokenize_prompt`` with per-token weights.

    Marked spans become their control-token ids; the text between them is
    encoded with no added tokens at all. ``weights`` lists ``(start, weight)``
    regions in character order; a token takes the weight of the region its
    first character is in. Returns ``(ids, weights, image_positions)``, the
    last being the indices of image placeholder ids the template wrote.
    """
    plain, special_ids = _literal_parts(tokenizer)
    starts = [start for start, _ in weights or [(0, 0.0)]]
    region_weights = [weight for _, weight in weights or [(0, 0.0)]]

    def weight_at(position: int) -> float:
        return region_weights[max(bisect.bisect_right(starts, position) - 1, 0)]

    ids: list[int] = []
    token_weights: list[float] = []
    images: list[int] = []

    def encode_text(start: int, end: int) -> None:
        if start >= end:
            return
        encoding = plain.encode(prompt.text[start:end], add_special_tokens=False)
        ids.extend(encoding.ids)
        token_weights.extend(
            weight_at(start + offset[0]) for offset in encoding.offsets
        )

    cursor = 0
    for start, end in prompt.spans:
        encode_text(cursor, start)
        token = prompt.text[start:end]
        if token not in special_ids:
            raise ValueError(f"Tokenizer does not define control token {token!r}")
        if token == _IMAGE_PLACEHOLDER:
            images.append(len(ids))
        ids.append(special_ids[token])
        token_weights.append(weight_at(start))
        cursor = end
    encode_text(cursor, len(prompt.text))
    return ids, token_weights, images


@dataclass(frozen=True)
class DsmlDialect:
    """The DSML tag names of one DeepSeek encoder generation.

    V4 names the block, invoke and parameter tags ``tool_calls`` / ``invoke``
    / ``parameter``. V4.1's ``encoding/encoding.py`` renames them
    `` calls`` / `` invoke`` / `` parameter``, leading space included, and
    introduces tool namespaces, which qualify the rendered name as
    ``ns::name``. Both parsers on both sides accept either grammar; only the
    rendering side has to pick one.
    """

    calls: str
    invoke: str
    param: str
    namespaces: bool

    @property
    def calls_open(self) -> str:
        return f"<{_DSML}{self.calls}>"

    @property
    def calls_close(self) -> str:
        return f"</{_DSML}{self.calls}>"

    @property
    def invoke_open(self) -> str:
        return f"<{_DSML}{self.invoke}"

    @property
    def invoke_close(self) -> str:
        return f"</{_DSML}{self.invoke}>"

    @property
    def param_open(self) -> str:
        return f"<{_DSML}{self.param}"

    @property
    def param_close(self) -> str:
        return f"</{_DSML}{self.param}>"

    @property
    def close_markers(self) -> tuple[str, str, str]:
        """Every marker that terminates an enclosing DSML element. A
        parameter value containing any of them truncates the block at parse
        time."""
        return (self.param_close, self.invoke_close, self.calls_close)


DSML_V4 = DsmlDialect(
    calls="tool_calls", invoke="invoke", param="parameter", namespaces=False
)
DSML_V41 = DsmlDialect(
    calls=" calls", invoke=" invoke", param=" parameter", namespaces=True
)
_DIALECTS = (DSML_V4, DSML_V41)
# A message with none of these holds no DSML markup worth parsing.
_DSML_OPENERS = tuple(tag for d in _DIALECTS for tag in (d.calls_open, d.invoke_open))

# The tools instruction block, verbatim from the encoders' ``TOOLS_TEMPLATE``
# (format placeholders resolved per dialect). Model-family syntax the
# checkpoint was post-trained on — not prose we own, so it must not be
# paraphrased. river-serve renders the identical block from
# ``tokenizer.rs::render_tools_block``; the two must stay byte-identical or a
# client-rendered prompt and a `/v1/chat/completions` prompt disagree.
_TOOLS_TEMPLATE = """## Tools

You have access to a set of tools to help answer the user's question. \
You can invoke tools by writing a "<｜DSML｜{calls}>" block like the following:

<｜DSML｜{calls}>
<｜DSML｜{invoke} name="$TOOL_NAME">
<｜DSML｜{param} name="$PARAMETER_NAME" string="true|false">$PARAMETER_VALUE\
</｜DSML｜{param}>
...
</｜DSML｜{invoke}>
<｜DSML｜{invoke} name="$TOOL_NAME2">
...
</｜DSML｜{invoke}>
</｜DSML｜{calls}>

String parameters should be specified as is and set `string="true"`. \
For all other types (numbers, booleans, arrays, objects), pass the value in \
JSON format and set `string="false"`.

If thinking_mode is enabled (triggered by <think>), you MUST output your \
complete reasoning inside <think>...</think> BEFORE any tool calls or final response.

Otherwise, output directly after </think> with tool calls or final response.

### Available Tool Schemas

{schemas}

You MUST strictly follow the above defined tool name and parameter schemas \
to invoke tool calls.
"""


def _schema_json(schema: object) -> str:
    """Serialize one tool schema the way the V4 REFERENCE encoder does.

    The encoder shipped with the checkpoint uses a plain
    ``json.dumps(t, ensure_ascii=False)`` — spaced separators, insertion
    order. That is the authority, and both river-serve and this renderer
    reproduce it.

    This used to emit ``separators=(",", ":"), sort_keys=True`` instead, to
    match river-serve's ``serde_json::to_string`` over a ``Value``. Matching
    the other River implementation rather than the reference is precisely
    how the two drifted together, away from what the model was trained on
    and away from what SGLang builds for the same request.
    """
    return json.dumps(schema, ensure_ascii=False)


def qualified_tool_name(name: str, namespace: str | None = None) -> str:
    """The V4.1 encoder's ``_tool_name_for_encoding``.

    A namespace, given separately or as the ``ns::`` prefix of the name
    itself, qualifies the rendered name. The two spellings must agree, and
    neither side may itself contain ``::`` — the encoder asserts on both.
    """
    prefix, separator, bare = name.partition("::")
    if separator:
        if namespace not in (None, prefix):
            raise ValueError(f"Conflicting tool namespaces: {namespace} != {prefix}")
        namespace, name = prefix, bare
    if "::" in name:
        raise ValueError(f"Tool name must not contain '::': {name}")
    if namespace is not None and "::" in namespace:
        raise ValueError(f"Tool namespace must not contain '::': {namespace}")
    return name if namespace is None else f"{namespace}::{name}"


def _v41_function_schema(tool: Any, function: dict[str, Any]) -> dict[str, Any]:
    """The V4.1 encoder's ``tools_from_openai_format`` for one schema.

    A tool-level ``namespace`` (a string, or ``{name, description}``) moves
    onto the function, the rendered ``name`` becomes ``ns::name``, the
    namespace's description is prepended to the function's, and the
    ``namespace`` key itself is not rendered. Every other key keeps the
    caller's order.
    """
    function = dict(function)
    if (
        isinstance(tool, dict)
        and "function" in tool
        and tool.get("namespace") is not None
    ):
        function["namespace"] = tool["namespace"]
    namespace: Any = function.pop("namespace", None)
    ns_name: str | None = (
        namespace["name"] if isinstance(namespace, dict) else namespace
    )
    function["name"] = qualified_tool_name(function["name"], ns_name)
    if isinstance(namespace, dict) and namespace.get("description"):
        function["description"] = (
            namespace["description"] + "\n" + (function.get("description") or "")
        )
    return function


def dsml_tools_block(tools: list[ToolSpec], dialect: DsmlDialect = DSML_V4) -> str:
    """Render the DSML tools instruction block for ``tools``.

    Each schema is emitted as one JSON line. OpenAI-wrapped entries
    (``{"type": "function", "function": {...}}``) are unwrapped to the bare
    function schema, matching river-serve's renderer. The V4.1 dialect also
    resolves tool namespaces into the rendered name.
    """
    return _tools_block(tools, dialect).text


def _tools_block(tools: list[ToolSpec], dialect: DsmlDialect) -> _Marked:
    """The tools block, its DSML and think markers marked; schemas are text."""
    schemas = []
    for tool in tools:
        spec: Any = tool
        function: Any = spec.get("function", spec) if isinstance(spec, dict) else spec
        if dialect.namespaces and isinstance(function, dict):
            function = _v41_function_schema(spec, function)
        schemas.append(_schema_json(function))
    before, after = (
        _mark_matches(
            part.format(
                calls=dialect.calls, invoke=dialect.invoke, param=dialect.param
            ),
            _TOOLS_TEMPLATE_PATTERN,
        )
        for part in _TOOLS_TEMPLATE.split("{schemas}")
    )
    return _join((before, "\n".join(schemas), after))


# ─── Response parsing ────────────────────────────────────────────────────


def _reject_unrenderable_name(name: str) -> None:
    """Reject a tool name DSML cannot represent.

    Attribute values are delimited by plain double quotes with no escape, so
    a name with ``"`` cannot be written; no parsed name contains one. Fail at
    render time, where the offending name is still in hand.
    """
    if '"' in name:
        raise ValueError(
            f"tool name {name!r} contains '\"', which DSML attribute values "
            "cannot encode."
        )


def _format_dsml_invoke(d: DsmlDialect, name: str, args: dict[str, Any]) -> _Marked:
    """One invoke, written so the parser reads back exactly ``args``.

    The encoder's form carries one parameter per key: a string as written
    (``string="true"``), anything else as JSON. A string holding one of the
    dialect's close markers would end its element early, so it goes as a JSON
    string instead, where quoted markers are content. A key holding ``"``
    cannot sit in an attribute, so such an invoke carries one JSON body.
    Both forms are what the model may itself emit and both parsers accept.

    Keys and values are assistant text (their grounding markers stay control
    tokens); the name is plain text, as in the encoder.
    """
    invoke_open = _dsml_tag("<", d.invoke, f' name="{name}">')
    invoke_close = _dsml_tag("</", d.invoke, ">\n")
    if any('"' in key for key in args):
        body = _assistant_text(json.dumps(args, ensure_ascii=False))
        return _join((invoke_open, body, invoke_close))
    params = []
    for key, value in args.items():
        raw = isinstance(value, str) and not any(
            marker in value for marker in d.close_markers
        )
        text = value if raw else json.dumps(value, ensure_ascii=False)
        params.append(
            _join(
                (
                    _dsml_tag("<", d.param, ' name="'),
                    _assistant_text(key),
                    f'" string="{"true" if raw else "false"}">',
                    _assistant_text(text),
                    _dsml_tag("</", d.param, ">"),
                )
            )
        )
    # The encoder builds the body as "\n".join(params) and wraps it in
    # "\n...\n", so a zero-parameter invoke carries TWO newlines, not one.
    return _join((invoke_open, "\n", _join(params, "\n"), "\n", invoke_close))


def _dsml_attrs(attrs: str) -> dict[str, str]:
    """Parse a ``k="v"`` attribute list, tolerating order and whitespace."""
    return {
        m.group(1): m.group(2) for m in re.finditer(r'(\w+)\s*=\s*"([^"]*)"', attrs)
    }


def _split_dsml_tag(segment: str) -> tuple[str, str] | None:
    """Split ``attrs...>body`` at the first ``>`` outside a quoted value."""
    in_quotes = False
    for i, ch in enumerate(segment):
        if ch == '"':
            in_quotes = not in_quotes
        elif ch == ">" and not in_quotes:
            return segment[:i], segment[i + 1 :]
    return None


def _skip_space(text: str, position: int) -> int:
    while position < len(text) and text[position].isspace():
        position += 1
    return position


def _scan_dsml_invoke(
    text: str, inv: int, dialect: DsmlDialect, restore: Callable[[str], str] = str
) -> tuple[int, ToolCall | UnparsedToolCall]:
    """Parse the invoke opening at ``inv``: where it ends, and the result.

    An invoke self-closes (``name="x"/>``, no arguments), carries one JSON
    object as its body, or carries parameter elements; River Serve accepts all
    three. A value marked as JSON (the body, or ``string="false"``) runs to the
    first close tag outside a JSON string: marker text inside a string is
    content, so it can neither end the invoke early nor start another one.
    Rejections match River Serve's parser so client and server agree on which
    blocks are calls: stray text, a missing or unrecognized ``string`` flag, a
    duplicate key, a JSON body that is not one standard object, or an invoke
    the output ends inside.
    """
    tag_at = inv + len(dialect.invoke_open)
    split = _split_dsml_tag(text[tag_at:])
    if split is None:
        return len(text), UnparsedToolCall(
            raw_text=text[inv:], error="Unclosed DSML invoke"
        )
    attrs = split[0]
    body_at = tag_at + len(attrs) + 1
    if attrs.rstrip().endswith("/"):
        attrs = attrs.rstrip().removesuffix("/")
        end = body_at
        arguments: dict[str, Any] | None = {}
        error = None
    else:
        end, arguments, error = _scan_dsml_arguments(text, body_at, dialect, restore)
    segment = text[inv:end]
    name = restore(_dsml_attrs(attrs).get("name", ""))
    if error is None and not name:
        error = "Missing invoke name"
    if error is not None or arguments is None:
        return end, UnparsedToolCall(raw_text=segment, error=error or "Malformed DSML")
    return end, ToolCall(
        type="function",
        id=None,
        function=ToolCallFunction(
            name=name, arguments=json.dumps(arguments, ensure_ascii=False)
        ),
    )


def _scan_dsml_arguments(
    text: str, body_at: int, dialect: DsmlDialect, restore: Callable[[str], str] = str
) -> tuple[int, dict[str, Any] | None, str | None]:
    """Read a long-form invoke's body: (end of the invoke, arguments, error)."""
    position = _skip_space(text, body_at)
    if text.startswith("{", position):
        close, marker = find_outside_json_strings(
            text, (dialect.invoke_close,), position
        )
        if marker is None:
            return len(text), None, "Unclosed DSML invoke"
        end = close + len(dialect.invoke_close)
        try:
            body = standard_json(restore(text[position:close]))
        except ValueError:
            return end, None, "DSML invoke body is not one standard JSON object"
        if not isinstance(body, dict):
            return end, None, "DSML invoke body is not one standard JSON object"
        return end, body, None

    params: dict[str, Any] = {}
    error = None
    while True:
        position = _skip_space(text, position)
        if text.startswith(dialect.invoke_close, position):
            return position + len(dialect.invoke_close), params, error
        if not text.startswith(dialect.param_open, position):
            # Stray text: resume at the next element so its JSON values still
            # read as content, never as markup.
            found = [
                at
                for at in (
                    text.find(dialect.param_open, position),
                    text.find(dialect.invoke_close, position),
                )
                if at != -1
            ]
            if not found:
                return len(text), None, "Unclosed DSML invoke"
            error = error or "Malformed DSML parameters"
            position = min(found)
            continue
        tag_at = position + len(dialect.param_open)
        split = _split_dsml_tag(text[tag_at:])
        if split is None:
            return len(text), None, "Unclosed DSML invoke"
        attributes = _dsml_attrs(split[0])
        value_at = tag_at + len(split[0]) + 1
        key, flag = attributes.get("name"), attributes.get("string")
        key = None if key is None else restore(key)
        if flag == "false":
            close, marker = find_outside_json_strings(
                text, (dialect.param_close,), value_at
            )
            close = close if marker is not None else -1
        else:
            close = text.find(dialect.param_close, value_at)
        if close == -1:
            return len(text), None, "Unclosed DSML invoke"
        raw = text[value_at:close]
        position = close + len(dialect.param_close)
        if key is None or flag not in ("true", "false") or key in params:
            error = error or "Malformed DSML parameters"
            continue
        # Non-string params carry JSON; a value that is not standard JSON
        # stays the text the model wrote rather than failing the invoke.
        raw = restore(raw)
        params[key] = raw if flag == "true" else decode_json_marked(raw)


def parse_deepseek_content_blocks(
    content: str,
    *,
    restore: Callable[[str], str] = str,
) -> tuple[list[ContentPart], list[ToolCall | UnparsedToolCall]] | None:
    """Parse DeepSeek ``<think>`` and DSML tool-call blocks (V4 or V4.1 tags).

    Returns ``None`` when the text carries neither, so callers can keep the
    plain-string content form. A trailing unclosed ``<think>`` block is
    treated as thinking: long generations truncate before ``</think>``.
    ``restore`` maps each tool name, argument key and value to its text
    before it is decoded: a caller that rewrote some markup before parsing
    puts it back there, so JSON is decoded from what the model wrote.
    """
    # A think block is only recognized at the very start: the model emits
    # its reasoning before anything else, and the generation prompt opens
    # the block, so that is the only position it can legitimately occupy. A
    # `<think>` appearing mid-text is the model quoting the tag, not
    # reasoning — return None there rather than handing back parts with raw
    # tags embedded in the TextPart, so the caller keeps the plain string.
    has_reasoning = content.startswith(_THINK_OPEN)
    if not has_reasoning and not any(tag in content for tag in _DSML_OPENERS):
        return None

    parts: list[ContentPart] = []
    tool_calls: list[ToolCall | UnparsedToolCall] = []

    # Reasoning first: the format puts the whole think block ahead of any
    # tool call or answer, so a single leading split is enough.
    remainder = content
    if has_reasoning:
        after_open = content[len(_THINK_OPEN) :]
        close = after_open.find(_THINK_CLOSE)
        if close == -1:
            thinking, remainder = after_open, ""
        else:
            thinking = after_open[:close]
            remainder = after_open[close + len(_THINK_CLOSE) :].lstrip("\n")
        if thinking.strip():
            parts.append(ThinkingPart(type="thinking", thinking=thinking.strip()))

    visible, calls = _extract_dsml_tool_calls(remainder, restore)
    tool_calls.extend(calls)
    if visible:
        parts.append(TextPart(type="text", text=visible))
    return parts, tool_calls


def _extract_dsml_tool_calls(
    text: str, restore: Callable[[str], str] = str
) -> tuple[str, list[ToolCall | UnparsedToolCall]]:
    """Split ``text`` into (visible text, one call or rejected block per invoke).

    Every invoke of either dialect is a block wherever it sits, as Kimi K2
    parses every call; the calls tags only delimit. Marker text inside an
    invoke's values is content, so a block quoted in a value is no call, and
    visible text never holds an invoke, so no rendering of it can become one.
    Visible text is everything outside the invokes, less the calls tags that
    frame them; pieces the invokes separated stay separated by a newline.
    Text with no invoke is returned whole.
    """
    results: list[ToolCall | UnparsedToolCall] = []
    pieces: list[str] = []
    dialects: list[DsmlDialect] = []
    position = 0
    while True:
        found = [
            (at, d)
            for d in _DIALECTS
            if (at := text.find(d.invoke_open, position)) != -1
        ]
        if not found:
            break
        at, dialect = min(found, key=lambda opener: opener[0])
        pieces.append(text[position:at])
        dialects.append(dialect)
        position, result = _scan_dsml_invoke(text, at, dialect, restore)
        results.append(result)
    if not results:
        return text, []
    pieces.append(text[position:])
    visible = []
    for index, piece in enumerate(pieces):
        if index:
            # After an invoke: drop the calls close tag that frames it.
            rest = piece.lstrip()
            close = dialects[index - 1].calls_close
            piece = rest[len(close) :] if rest.startswith(close) else piece
            piece = piece.lstrip("\n")
        if index < len(dialects):
            # Before an invoke: drop the calls open tag that frames it.
            rest = piece.rstrip()
            opener = dialects[index].calls_open
            piece = rest[: -len(opener)] if rest.endswith(opener) else piece
            piece = piece.rstrip("\n")
        if 0 < index < len(dialects):
            piece = piece.strip()
        if piece:
            visible.append(piece)
    return "\n".join(visible), results


def strip_deepseek_thinking_from_text(text: str) -> str:
    """Remove DeepSeek reasoning blocks (closed or trailing) from text."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    text = re.sub(r"<think>.*$", "", text, flags=re.DOTALL)
    return text.lstrip()


def resolve_reasoning_effort(effort: int | str | None) -> int:
    """The V4.1 encoder's effort validation: a tier name or an integer budget
    in ``[1, 100]``; ``None`` is the encoder default (``high`` = 75)."""
    if effort is None:
        effort = _EFFORT_DEFAULT
    if isinstance(effort, str):
        if effort not in _EFFORT_TIERS:
            raise ValueError(
                f"Invalid reasoning effort for deepseek_v41: {effort!r}, should "
                f"be int within [1,100] or {list(_EFFORT_TIERS)}"
            )
        return _EFFORT_TIERS[effort]
    if (
        isinstance(effort, bool)
        or not isinstance(effort, int)
        or not 1 <= effort <= 100
    ):
        raise ValueError(
            f"Invalid reasoning effort for deepseek_v41: {effort!r}, should "
            f"be int within [1,100] or {list(_EFFORT_TIERS)}"
        )
    return effort


# ─── Renderer ────────────────────────────────────────────────────────────


class DeepSeekV4Renderer(Renderer):
    """Renderer for the DeepSeek V4 family.

    ``thinking`` selects the generation-prompt marker: ``<think>`` (reason,
    then close the block and answer) or ``</think>`` (answer directly). This
    is the model's actual mode switch, so it also decides how the last
    assistant turn is laid out for SFT — training on a turn shaped
    differently from what inference prefills would fit the adapter against a
    prompt prefix the served model never sees.

    ``strip_thinking_from_history`` drops ``<think>`` blocks from assistant
    turns before the last user message, matching the reference encoder's
    ``drop_thinking`` default.

    ``v41`` selects the V4.1 encoder's format (see the module docstring);
    ``reasoning_effort`` is its numeric thinking budget — ``low`` / ``high``
    / ``max`` or an integer in ``[1, 100]``, default ``high`` — and is only
    meaningful there. V4.1 image parts are supported for sampling and RL
    continuation prompts; V4 remains text-only.

    ``v41_1214`` (requires ``v41``) selects V4.1-Flash-1214's span-aware
    tokenization (see the module docstring): sample and continuation prompts
    then carry ``prompt_token_ids`` and training examples are encoded the same
    way, which needs a Hugging Face fast tokenizer.
    """

    def __init__(
        self,
        tokenizer: Tokenizer,
        *,
        thinking: bool = True,
        strip_thinking_from_history: bool = True,
        v41: bool = False,
        v41_1214: bool = False,
        reasoning_effort: int | str | None = None,
        vision_patch_size: int = _VISION_PATCH_SIZE,
        vision_downsample_ratio: int = _VISION_DOWNSAMPLE_RATIO,
        vision_max_image_tokens: int = _VISION_MAX_IMAGE_TOKENS,
        vision_min_pixels: int = _VISION_MIN_PIXELS,
        vision_max_wh_ratio: int | None = None,
    ) -> None:
        super().__init__(tokenizer)
        self.thinking = thinking
        self.strip_thinking_from_history = strip_thinking_from_history
        if v41_1214 and not v41:
            raise ValueError("v41_1214 selects a V4.1 encoder; pass v41=True too")
        self.v41 = v41
        self.v41_1214 = v41_1214
        self.dialect = DSML_V41 if v41 else DSML_V4
        if not v41 and reasoning_effort is not None:
            raise ValueError(
                "reasoning_effort is a DeepSeek V4.1 control; the V4 encoder "
                "has no numeric budget, so it would be silently dropped."
            )
        self.reasoning_effort = (
            resolve_reasoning_effort(reasoning_effort) if v41 else None
        )
        self.vision_patch_size = vision_patch_size
        self.vision_downsample_ratio = vision_downsample_ratio
        self.vision_max_image_tokens = vision_max_image_tokens
        self.vision_min_pixels = vision_min_pixels
        self.vision_max_wh_ratio = vision_max_wh_ratio

    # ── Prompt building ──────────────────────────────────────────────

    def build_prompt_str(
        self,
        messages: list[Message],
        *,
        tools: list[ToolSpec] | None = None,
    ) -> str:
        return self._prompt(messages, tools).text

    def _prompt(self, messages: list[Message], tools: list[ToolSpec] | None) -> _Marked:
        pieces = [self._prefix(messages, tools)]
        for header, content in self._render_all(messages, tools):
            pieces += [header, content]
        pieces.append(self._generation_prompt())
        return _join(pieces)

    def _sample_prompt(self, prompt: _Marked, messages: list[Message]) -> SamplePrompt:
        """The prompt, its images in placeholder order, and for 1214 its ids."""
        image_parts = self._image_parts(messages)
        return SamplePrompt(
            prompt=prompt.text,
            images=[part["image"] for part in image_parts],
            image_formats=[part["format"] for part in image_parts],
            prompt_token_ids=(
                _tokenize_marked(self.tokenizer, prompt)[0] if self.v41_1214 else None
            ),
        )

    def build_sample_prompt(
        self,
        messages: list[Message],
        *,
        tools: list[ToolSpec] | None = None,
    ) -> SamplePrompt:
        """Render a V4.1 prompt and collect its images in placeholder order.

        The prompt contains one unexpanded ``<｜deepseek_image｜>`` per
        :class:`ImagePart`. River Serve performs the model-specific resize and
        expands each placeholder to its complete image-token span.

        V4.1-Flash-1214 prompts also carry their span-aware
        ``prompt_token_ids`` (one unexpanded placeholder id per image).
        """
        return self._sample_prompt(self._prompt(messages, tools), messages)

    def image_token_count(self, height: int, width: int) -> int:
        """Return the expanded V4.1 image span length for these dimensions."""
        if not self.v41:
            raise ValueError("DeepSeek V4 has no vision tower; use a V4.1 renderer")
        if height <= 0 or width <= 0:
            raise ValueError("image height and width must be positive")

        patch = self.vision_patch_size
        ratio = self.vision_downsample_ratio
        max_tokens = self.vision_max_image_tokens
        min_pixels = self.vision_min_pixels
        if min(patch, ratio, max_tokens, min_pixels) <= 0:
            raise ValueError("DeepSeek V4.1 vision configuration must be positive")

        resized_height, resized_width = height, width
        if (
            self.vision_max_wh_ratio is not None
            and resized_width > resized_height * self.vision_max_wh_ratio
        ):
            resized_width = resized_height * self.vision_max_wh_ratio
        pixels = resized_height * resized_width
        if pixels < min_pixels:
            scale = math.sqrt(min_pixels / pixels)
            resized_height = int(resized_height * scale)
            resized_width = int(resized_width * scale)

        best_height = math.ceil(resized_height / patch) * patch
        best_width = math.ceil(resized_width / patch) * patch

        def grid_size(h: int, w: int) -> tuple[int, int]:
            return (
                math.ceil((h // patch) / ratio),
                math.ceil((w // patch) / ratio),
            )

        def token_count(h: int, w: int) -> int:
            grid_h, grid_w = grid_size(h, w)
            return grid_h * (grid_w + 1) + 2

        if token_count(best_height, best_width) <= max_tokens:
            return token_count(best_height, best_width)

        aspect_ratio = resized_height / resized_width
        max_width = math.sqrt((max_tokens - 2) / aspect_ratio + 0.25) - 0.5
        max_height = max_width * aspect_ratio
        cell = patch * ratio
        if max_width < 1.0:
            best_height, best_width = (max_tokens - 2) // 2 * cell, cell
        elif max_height < 1.0:
            best_height, best_width = cell, (max_tokens - 3) * cell
        else:
            scale = min(
                math.floor(max_width) * cell / resized_width,
                math.floor(max_height) * cell / resized_height,
            )
            best_height = math.floor(resized_height * scale / patch) * patch
            best_width = math.floor(resized_width * scale / patch) * patch
        count = token_count(best_height, best_width)
        if count > max_tokens:
            raise ValueError(
                f"DeepSeek V4.1 image resize produced {count} tokens, above "
                f"the configured maximum of {max_tokens}"
            )
        return count

    def image_chunk(
        self,
        data: Image,
        *,
        format: str = "png",
        height: int | None = None,
        width: int | None = None,
    ) -> ImageChunk:
        """Build a V4.1 image chunk with the expected expanded span length."""
        if height is None or width is None:
            height, width = image_part_size(
                image_part(data, format=cast("ImageFormat", format))
            )
        return ImageChunk(
            type="image",
            data=data,
            format=cast("ImageFormat", format),
            expected_tokens=self.image_token_count(height, width),
        )

    def build_continuation_prompt(self, messages, *, last_stop):
        if any(m["role"] not in ("user", "tool") for m in messages):
            raise ValueError("DeepSeek continuations require user or tool observations")
        prefix = _Marked() if last_stop == _EOS else _control(_EOS)
        rendered = self._render_all(messages, None)
        prompt = _join(
            (
                prefix,
                *(part for pair in rendered for part in pair),
                self._generation_prompt(),
            )
        )
        return self._sample_prompt(prompt, messages)

    def get_stop_strings(self) -> list[str]:
        """EOS, which names a control token.

        Client code compares stops by token id (``rl.rendering.sample_stop``
        encodes this to EOS's id), so for 1214 a reply that writes the EOS
        spelling as ordinary text is no stop here. The sampler must likewise
        stop on the id alone for 1214: see :meth:`get_sampler_stop_strings`.
        """
        return [_EOS]

    def get_sampler_stop_strings(self) -> list[str]:
        """None for 1214: the sampler ends on the EOS token by itself.

        River's sampler stops on the model's EOS id unless told to ignore it,
        and it would also match an EOS stop string as text, ending a 1214 reply
        that only writes the spelling. Older generations send EOS as before.
        """
        return [] if self.v41_1214 else self.get_stop_strings()

    def _generation_prompt(self) -> _Marked:
        """The generation prompt — and the model's thinking-mode switch.

        ``<think>`` opens a reasoning block the model closes itself before
        answering; ``</think>`` presents an already-closed block so it
        answers directly. Ending at the bare marker instead selects neither
        and leaves the mode to chance.
        """
        return _control(_ASSISTANT) + _control(
            _THINK_OPEN if self.thinking else _THINK_CLOSE
        )

    def _prefix(self, messages: list[Message], tools: list[ToolSpec] | None) -> _Marked:
        """BOS, the V4.1 opener, and a standalone tools block when there is
        no system turn.

        The V4 encoder always inserts an EMPTY system message (it renders to
        nothing) and joins it to the tools block with "\n\n", so the
        separator is there even with nothing in front of it. V4.1 frames the
        conversation with ``<｜System｜>`` whenever thinking mode opens it
        with the effort prefix OR there is a system message — and SGLang
        inserts the empty host only when tools need it, so a tool-less
        chat-mode request starts straight at the user marker.
        """
        prefix = _control(_BOS)
        has_system = bool(messages) and messages[0]["role"] == "system"
        if self.v41:
            if self.thinking:
                prefix += _control(_SYSTEM) + _EFFORT_TEMPLATE.format(
                    budget=self.reasoning_effort
                )
            elif has_system or tools:
                prefix += _control(_SYSTEM)
        if tools and not has_system:
            prefix += "\n\n" + _tools_block(tools, self.dialect)
        return prefix

    def _render_all(
        self,
        messages: list[Message],
        tools: list[ToolSpec] | None,
        *,
        generated_turn: int | None = None,
    ) -> list[tuple[_Marked, _Marked]]:
        """Render every message to ``(header, content)`` pairs.

        The split is the training seam: headers are prompt scaffolding the
        model never emits (weight 0), contents are what it generates.

        ``generated_turn`` is the index of the one assistant turn the model
        is producing *right now* — the only turn laid out like the
        generation prompt (``<｜Assistant｜><think>`` + reasoning + close).
        Every other assistant turn is history and renders the way the server
        template renders history, i.e. reasoning dropped behind a bare
        ``</think>``. ``None`` (prompt building) means every turn is
        history.
        """
        last_user, separators = self._merged_turns(messages)
        return [
            self._render_message_text(
                messages,
                idx,
                is_generated_turn=(idx == generated_turn),
                tools=tools,
                after_last_user=idx > last_user,
                separator=separators[idx],
            )
            for idx in range(len(messages))
        ]

    def _merged_turns(self, messages: list[Message]) -> tuple[int, list[str]]:
        """The last user turn, and what joins each message to its turn.

        The encoder's `merge_tool_messages` folds each run of user and tool
        messages into one user turn of content blocks, joined by blank
        lines. 1214 follows it exactly: a message that adds no block (a user
        message with an empty part list) adds no separator either, and
        `find_last_user_index` skips a turn whose blocks are only tool
        results. The older generations keep their layout: a blank line before
        every merged message (their renderer reads no last-user boundary).
        """
        separators = ["\n\n"] * len(messages)
        if not self.v41_1214:
            return len(messages), separators
        last_user = before_turn = -1
        blocks = counts = False
        for idx, message in enumerate(messages):
            role = message["role"]
            if role not in ("user", "tool"):
                blocks = counts = False
                if role == "system" and idx:
                    last_user = idx
                continue
            if idx == 0 or messages[idx - 1]["role"] not in ("user", "tool"):
                blocks = counts = False
                before_turn = last_user
            content = message["content"]
            if role == "tool":
                added, user_blocks = True, False
            elif isinstance(content, list):
                user_blocks = any(p["type"] in ("text", "image") for p in content)
                added = user_blocks
            else:
                added = user_blocks = True
            separators[idx] = "\n\n" if added and blocks else ""
            blocks = blocks or added
            # A turn counts unless its blocks are all tool results; the whole
            # turn decides, so a later message can still change the answer.
            counts = counts or user_blocks
            last_user = idx if counts or not blocks else before_turn
        return last_user, separators

    def _render_message_text(
        self,
        messages: list[Message],
        idx: int,
        *,
        is_generated_turn: bool,
        tools: list[ToolSpec] | None,
        after_last_user: bool,
        separator: str,
    ) -> tuple[_Marked, _Marked]:
        message = messages[idx]
        role = message["role"]

        if role == "system":
            content = self._text_of(message)
            if tools and idx == 0:
                content += "\n\n" + _tools_block(tools, self.dialect)
            # V4.1 frames a mid-conversation system message with the system
            # token (the leading one is framed by `_prefix`); it also counts
            # as a user turn for the assistant header that follows, which
            # the assistant branch emits itself.
            header = _control(_SYSTEM) if self.v41 and idx > 0 else _Marked()
            return header, content

        if role in ("user", "tool"):
            # `merge_tool_messages` folds a run of consecutive user AND tool
            # messages into ONE user turn, its parts joined by "\n\n" — not
            # just a run of tool results. The `[assistant(calls), tool…,
            # user]` shape every agentic loop produces hits this on the very
            # next request: the follow-up question belongs to the same turn
            # as the tool results before it, with no second `<｜User｜>`.
            prev = messages[idx - 1]["role"] if idx else None
            header = (
                _control(_USER) if prev not in ("user", "tool") else _Marked(separator)
            )
            text = self._text_of(message)
            if role == "tool":
                # The encoder's tool_output_template writes these as text.
                text = _join((_TOOL_RESULT_OPEN, text, _TOOL_RESULT_CLOSE))
            return header, text

        if role == "assistant":
            # Only the turn being generated mirrors the prefill. For history
            # turns the encoder resolves `drop_thinking`, and its one
            # non-obvious rule is that ANY message carrying tools turns
            # dropping OFF for the whole conversation:
            #
            #     effective_drop_thinking = drop_thinking
            #     if any(m.get("tools") for m in full_messages):
            #         effective_drop_thinking = False
            #
            # so a tool trajectory keeps `<think>{reasoning}</think>` on
            # every past assistant turn. Rendering them all closed — which
            # this did, to match river-serve — feeds the model a transcript
            # where it made each tool call with no reasoning at all, and the
            # damage compounds per hop. Reasoning is never emitted in chat
            # mode, where the encoder writes no think markers into history.
            #
            # The encoder drops reasoning only BEFORE the last user turn, and
            # a turn of tool results alone does not count as one, so an
            # assistant turn answered only by tool results keeps it. 1214
            # follows that rule; the older generations keep their layout.
            emit_reasoning = (
                self.thinking
                if is_generated_turn
                else self.thinking
                and (
                    bool(tools)
                    or not self.strip_thinking_from_history
                    or (self.v41_1214 and after_last_user)
                )
            )
            reasoning, text = self._split_reasoning(message)
            header = _control(_ASSISTANT) + _control(
                _THINK_OPEN if emit_reasoning else _THINK_CLOSE
            )
            body = (
                _assistant_text(reasoning) + _control(_THINK_CLOSE)
                if emit_reasoning
                else _Marked()
            )
            if (
                not emit_reasoning
                and not self.v41_1214
                and text.text.startswith(_THINK_OPEN)
            ):
                # Reasoning is read only at the start of a turn, where text
                # that begins with <think>, such as text that followed a call
                # the turn writes last, would open it. An empty block first
                # keeps it text. 1214 encodes that <think> as text, so like
                # its encoder it writes the text alone.
                body = _control(_THINK_OPEN) + _control(_THINK_CLOSE)
            body += _assistant_text(text)
            rejected = _rejected_calls(message)
            if message.get("tool_calls") or rejected.text:
                body += self._tool_calls_block(message.get("tool_calls", []), rejected)
            return header, body + _control(_EOS)

        raise ValueError(f"{type(self).__name__} cannot render role {role!r}")

    # ── Response parsing ─────────────────────────────────────────────

    def parse_response(
        self, text: str, *, tools: list[ToolSpec] | None = None
    ) -> ParsedResponse:
        if self.v41_1214:
            # 1214 markup is structure only as control-token ids: decoded text
            # cannot tell a real tool call from one the reply quotes, so it is
            # never parsed for tool calls or reasoning.
            raise ValueError(
                "DeepSeek-V4.1-Flash-1214 replies are parsed from their token "
                "ids: use parse_response_tokens(sample.tokens), not "
                "parse_response(text)"
            )
        return self._parse_text(text)

    def _parse_text(
        self, text: str, restore: Callable[[str], str] = str
    ) -> ParsedResponse:
        """Parse sampled text (``restore``: see parse_deepseek_content_blocks)."""
        stop_found = text.endswith(_EOS)
        if stop_found:
            text = text[: -len(_EOS)]

        # In thinking mode the generation prompt prefills the opening
        # ``<think>``, so sampled text starts INSIDE the block and carries
        # only the closing tag. Restore the opener so it parses as thinking
        # instead of being mistaken for the answer.
        #
        # Gated on the mode, and NOT on the close tag being present: in
        # thinking mode sampling always starts inside the block, so every
        # reply is reasoning-first whether or not it got far enough to close
        # it. Requiring ``</think>`` here meant a `finish_reason=length`
        # generation — which never contains either tag — fell through as
        # plain content, and `get_text_content` handed back the whole
        # unfinished chain of thought as if it were the answer.
        #
        # In chat mode the prompt already ends with ``</think>`` and the
        # model is answering directly, so a bare ``</think>`` in the reply is
        # ordinary text. Restoring an opener there would reclassify
        # everything before it as reasoning and truncate the answer — and the
        # tools block this renderer emits literally instructs "output
        # directly after </think>", so an echo is not hypothetical.
        if self.thinking and _THINK_OPEN not in text:
            text = _THINK_OPEN + text

        message: Message = {"role": "assistant", "content": parsed_text_content(text)}
        result = parse_deepseek_content_blocks(text, restore=restore)
        if result is not None:
            parts, tool_results = result
            message["content"] = parts
            calls = [t for t in tool_results if "function" in t]
            unparsed = [t for t in tool_results if "error" in t]
            if calls:
                message["tool_calls"] = calls  # type: ignore[assignment]
            if unparsed:
                message["unparsed_tool_calls"] = unparsed  # type: ignore[assignment]
        return ParsedResponse(message=message, stop_found=stop_found)

    def parse_response_tokens(
        self,
        token_ids: Sequence[int],
        *,
        tools: list[ToolSpec] | None = None,
    ) -> ParsedResponse:
        """Parse sampled ids; for 1214 only control-token ids are structure.

        1214 encodes ``｜DSML｜``, ``<think>``, ``</think>`` and EOS spellings
        in assistant text as ordinary text, so a reply that quotes a DSML
        block is text, not a call: only the control-token ids end the reply,
        close its reasoning, or delimit a call. Literal spellings are fenced
        off before the text parser runs and restored in its result.
        """
        if not self.v41_1214:
            return super().parse_response_tokens(token_ids, tools=tools)
        control = _control_ids(self.tokenizer)
        ids = list(token_ids)
        stop_found = control[_EOS] in ids
        if stop_found:
            ids = ids[: ids.index(control[_EOS])]
        markup = {control[token]: token for token in _RESPONSE_MARKUP}
        pieces: list[tuple[str, bool]] = []
        run: list[int] = []
        for token_id in [*ids, None]:
            if token_id is not None and token_id not in markup:
                run.append(token_id)
                continue
            if run:
                pieces.append((self.tokenizer.decode(run), False))
                run = []
            if token_id is not None:
                pieces.append((markup[token_id], True))
        fence = _sentinel(piece for piece, _ in pieces)
        literals = {f"{fence}{i}{fence}": t for i, t in enumerate(_RESPONSE_LITERALS)}
        index = {token: key for key, token in literals.items()}
        text = "".join(
            piece
            if is_control
            else _RESPONSE_LITERAL_PATTERN.sub(lambda m: index[m.group()], piece)
            for piece, is_control in pieces
        )

        def restore(fenced: str) -> str:
            return _restore_literals(fenced, literals)

        parsed = self._parse_text(text, restore)
        message = parsed.message
        # A rejected block keeps which of its markers were control tokens, so
        # rendering it back cannot turn literal DSML into a call.
        rejected: Any = message.get("unparsed_tool_calls") or []
        for call in rejected:
            call["raw_text"], spans = _restore_marked(call["raw_text"], literals)
            call["control_spans"] = [list(span) for span in spans]
        # Calls were restored field by field before decoding; restoring their
        # decoded JSON again could rewrite what a value decodes to.
        calls = message.pop("tool_calls", None)
        message = cast(Message, _restore_literals(message, literals))
        if calls is not None:
            message["tool_calls"] = calls
        return ParsedResponse(message=message, stop_found=stop_found)

    # ── SFT training ─────────────────────────────────────────────────

    def build_training_example(
        self,
        messages: list[Message],
        *,
        train_on: TrainOnWhat = TrainOnWhat.LAST_ASSISTANT,
        train_on_eos: bool = True,
        max_length: int | None = None,
        tools: list[ToolSpec] | None = None,
    ) -> TrainingExample:
        has_images = self._contains_images(messages)
        placeholder_id = None
        if has_images and not self.v41:
            raise ValueError(
                "DeepSeek V4 has no vision tower; use a V4.1 renderer for "
                "image-bearing prompts"
            )
        if has_images and not self.v41_1214:
            placeholder_id = self.tokenizer.convert_tokens_to_ids(_IMAGE_PLACEHOLDER)
            if placeholder_id is None or placeholder_id == getattr(
                self.tokenizer, "unk_token_id", None
            ):
                raise ValueError(
                    f"Tokenizer does not recognize {_IMAGE_PLACEHOLDER!r}; "
                    "DeepSeek V4.1 image training requires the vision tokenizer."
                )
        segments = self._training_segments(
            messages, train_on=train_on, train_on_eos=train_on_eos, tools=tools
        )
        if self.v41_1214:
            return self._build_marked_training_example(
                messages, segments, max_length=max_length
            )
        if placeholder_id is not None:
            return self._build_image_training_example(
                messages,
                segments,
                placeholder_id=int(placeholder_id),
                max_length=max_length,
            )
        ids: list[int] = []
        weights: list[float] = []
        for segment, weight, _ in segments:
            if not segment.text:
                continue
            tokens = self.tokenizer.encode(segment.text, add_special_tokens=False)
            ids.extend(tokens)
            weights.extend([weight] * len(tokens))
        if max_length is not None and len(ids) > max_length:
            ids = ids[:max_length]
            weights = weights[:max_length]
        return TrainingExample(input_ids=ids, weights=weights)

    def _training_segments(
        self,
        messages: list[Message],
        *,
        train_on: TrainOnWhat,
        train_on_eos: bool,
        tools: list[ToolSpec] | None,
    ) -> list[tuple[_Marked, float, int | None]]:
        """The example as ``(text, weight, message index)`` in order.

        The index is set for a message's content, the only text that holds
        its image placeholders. Headers are prompt scaffolding the model
        never emits (weight 0).
        """
        last_assistant = max(
            (idx for idx, msg in enumerate(messages) if msg["role"] == "assistant"),
            default=-1,
        )
        # The turn being TRAINED is the one the model generates, so it — and
        # only it — is laid out like the generation prompt; anything before
        # it is history. Keyed off the trained turn rather than the trailing
        # message: with an agentic `[user, assistant(tool_calls), tool]`
        # example the target is the assistant turn even though a tool result
        # follows it, and rendering that as history would train the adapter
        # to answer after a `</think>` prefix thinking-mode inference never
        # presents, with the reasoning dropped from the target entirely.
        #
        # Anything after the trained turn is inert context (weight 0, and
        # causally after every weighted position), so laying the target out
        # for generation costs nothing there.
        if self.thinking and train_on == TrainOnWhat.ALL_ASSISTANT:
            assistants = sum(1 for m in messages if m["role"] == "assistant")
            if assistants > 1:
                raise ValueError(
                    "train_on=ALL_ASSISTANT cannot be represented in thinking "
                    "mode: the DeepSeek V4 template drops reasoning from every "
                    "history assistant turn, so only the final one can carry "
                    "the target layout. Train one turn per example "
                    "(LAST_ASSISTANT over progressively longer prefixes), or "
                    "use thinking=False, where history and generation share "
                    "the same `</think>` prefill."
                )
        segments: list[tuple[_Marked, float, int | None]] = [
            (self._prefix(messages, tools), 0.0, None)
        ]
        rendered = self._render_all(
            messages,
            tools,
            generated_turn=last_assistant if last_assistant >= 0 else None,
        )
        for idx, (header, content) in enumerate(rendered):
            is_assistant = messages[idx]["role"] == "assistant"
            if train_on == TrainOnWhat.LAST_ASSISTANT:
                trainable = is_assistant and idx == last_assistant
            elif train_on == TrainOnWhat.ALL_ASSISTANT:
                trainable = is_assistant
            else:
                trainable = False

            segments.append((header, 0.0, None))
            if trainable and not train_on_eos and content.text.endswith(_EOS):
                segments.append((content.removesuffix(_EOS), 1.0, idx))
                segments.append((_control(_EOS), 0.0, None))
            else:
                segments.append((content, 1.0 if trainable else 0.0, idx))
        return segments

    def _build_image_training_example(
        self,
        messages: list[Message],
        segments: list[tuple[_Marked, float, int | None]],
        *,
        placeholder_id: int,
        max_length: int | None,
    ) -> TrainingExample:
        """Build V4.1 chunks while keeping image bytes in document order."""
        builder = _ChunkBuilder()

        def emit(text: str, weight: float) -> None:
            if text:
                builder.add_text(
                    self.tokenizer.encode(text, add_special_tokens=False), weight
                )

        for segment, weight, idx in segments:
            if idx is None:
                emit(segment.text, weight)
                continue
            image_parts = self._image_parts([messages[idx]])
            pieces = segment.text.split(_IMAGE_PLACEHOLDER)
            if len(pieces) != len(image_parts) + 1:
                raise ValueError(
                    "DeepSeek V4.1 rendered image placeholders do not match "
                    f"image parts ({len(pieces) - 1} placeholders, "
                    f"{len(image_parts)} images)"
                )
            emit(pieces[0], weight)
            for part, suffix in zip(image_parts, pieces[1:], strict=True):
                self._add_image(builder, part, placeholder_id)
                emit(suffix, weight)
        return self._chunked_example(builder, max_length)

    def _build_marked_training_example(
        self,
        messages: list[Message],
        segments: list[tuple[_Marked, float, int | None]],
        *,
        max_length: int | None,
    ) -> TrainingExample:
        """Encode a V4.1-Flash-1214 example as one span-aware prompt.

        Encoding the whole example at once, as the encoder does, keeps text
        that runs across two segments (a merged tool result after its
        separator, a system message after the effort prefix) in one piece.
        """
        regions: list[tuple[int, float]] = []
        offset = 0
        for segment, weight, _ in segments:
            regions.append((offset, weight))
            offset += len(segment.text)
        ids, weights, image_positions = _tokenize_marked(
            self.tokenizer, _join(segment for segment, _, _ in segments), regions
        )
        if not image_positions:
            if max_length is not None and len(ids) > max_length:
                ids = ids[:max_length]
                weights = weights[:max_length]
            return TrainingExample(input_ids=ids, weights=weights)

        image_parts = self._image_parts(messages)
        if len(image_parts) != len(image_positions):
            raise ValueError(
                "DeepSeek V4.1 rendered image placeholders do not match image "
                f"parts ({len(image_positions)} placeholders, "
                f"{len(image_parts)} images)"
            )
        builder = _ChunkBuilder()

        def emit(start: int, end: int) -> None:
            for position in range(start, end):
                builder.add_text([ids[position]], weights[position])

        start = 0
        for position, part in zip(image_positions, image_parts, strict=True):
            emit(start, position)
            self._add_image(builder, part, ids[position])
            start = position + 1
        emit(start, len(ids))
        return self._chunked_example(builder, max_length)

    def _add_image(
        self, builder: _ChunkBuilder, part: ImagePart, placeholder_id: int
    ) -> None:
        height, width = image_part_size(part)
        builder.add_image(
            data=part["image"],
            format=part["format"],
            expected_tokens=self.image_token_count(height, width),
            placeholder_id=placeholder_id,
        )

    @staticmethod
    def _chunked_example(
        builder: _ChunkBuilder, max_length: int | None
    ) -> TrainingExample:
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

    # ── Tool support ─────────────────────────────────────────────────

    def build_system_message_with_tools(
        self, tools: list[ToolSpec], system_prompt: str = ""
    ) -> Message:
        """Bake the DSML tools block into a system message.

        Produces exactly what passing ``tools=`` to :meth:`build_prompt_str`
        renders, so pre-baking and inline rendering are interchangeable —
        but do BOTH and the block lands in the prompt twice.

        Not for V4.1-Flash-1214, which encodes system text literally: its
        DSML and think markers would reach the model as text. Pass ``tools=``
        instead.
        """
        if self.v41_1214 and tools:
            raise ValueError(
                "DeepSeek V4.1-Flash-1214 encodes system message text literally, "
                "so a baked tools block loses its control tokens; pass tools= "
                "to build_sample_prompt or build_training_example instead."
            )
        block = dsml_tools_block(tools, self.dialect) if tools else ""
        if system_prompt and block:
            return Message(role="system", content=system_prompt + "\n\n" + block)
        return Message(role="system", content=block or system_prompt)

    def _format_tool_calls(self, tool_calls: list[ToolCall], rejected: str = "") -> str:
        """Format tool calls as one DSML ``tool_calls`` block."""
        return self._tool_calls_block(tool_calls, rejected).text

    def _tool_calls_block(
        self, tool_calls: list[ToolCall], rejected: _Marked | str = ""
    ) -> _Marked:
        """Format tool calls as one DSML ``tool_calls`` block.

        Rejected blocks follow the calls, as the model wrote them: markup the
        model produced, so their DSML and grounding markers stay control
        tokens.

        Values carry an explicit ``string`` flag: ``true`` means the element
        text IS the string value, ``false`` means it is JSON. That flag is
        how the model (and both parsers) tell ``"3"`` from ``3``.
        """
        d = self.dialect
        invokes: list[_Marked] = []
        for call in tool_calls:
            name = call["function"]["name"]
            if d.namespaces:
                # `tool_calls_from_openai_format`: the call-level namespace
                # wins over the function-level one; `::` in the name is the
                # same information spelled inline.
                fields: Any = call
                namespace = fields.get("namespace") or fields["function"].get(
                    "namespace"
                )
                if namespace is not None and not isinstance(namespace, str):
                    raise ValueError(
                        f"tool call namespace must be a string, got {namespace!r}"
                    )
                name = qualified_tool_name(name, namespace)
            raw_args = call["function"].get("arguments") or {}
            if isinstance(raw_args, str):
                try:
                    args = json.loads(raw_args)
                except (json.JSONDecodeError, ValueError):
                    args = None
            else:
                args = raw_args
            if not isinstance(args, dict):
                # Anything that is not a JSON object becomes ONE `arguments`
                # parameter carrying the raw text — the encoder's own
                # fallback, and what river-serve's `dsml_tool_calls_block`
                # does. Dropping them instead lost what the model asked for,
                # silently and only on this side.
                args = {"arguments": raw_args if isinstance(raw_args, str) else ""}

            _reject_unrenderable_name(name)
            invokes.append(_format_dsml_invoke(d, name, args))
        return _join(
            (
                "\n\n",
                _dsml_tag("<", d.calls, ">\n"),
                *invokes,
                rejected
                if isinstance(rejected, _Marked)
                else _mark_matches(rejected, _REJECTED_CALL_PATTERN),
                _dsml_tag("</", d.calls, ">"),
            )
        )

    # ── Internal helpers ─────────────────────────────────────────────

    def _split_reasoning(self, message: Message) -> tuple[str, _Marked]:
        """Split assistant content into ``(reasoning, answer_text)``.

        ``reasoning_content`` — the OpenAI-shaped field both this client and
        `/v1/chat/completions` return reasoning in — wins when present, so a
        caller replaying a response it just received gets that reasoning back
        into the prompt. Without this, a tool trajectory round-tripped
        through the API loses its reasoning on every hop.

        It is passed through VERBATIM. The encoder interpolates it with
        ``thinking_template.format(reasoning_content=rc)`` and never strips,
        so a streamed reply whose reasoning carries leading or trailing
        newlines has to render with them — river-serve emits
        ``{{ message.reasoning_content }}`` unchanged for the same reason.
        Stripping here made the two sides disagree on exactly that input.
        """
        explicit = message.get("reasoning_content")
        if isinstance(explicit, str):
            self._reject_literal_image_placeholder(explicit)
            return explicit, self._text_of(message)
        content = message["content"]
        if isinstance(content, str):
            self._reject_literal_image_placeholder(content)
            # 1214's encoder reads reasoning only from reasoning_content, and
            # think markers in content are literal text there.
            if not self.v41_1214 and _THINK_CLOSE in content:
                head, _, tail = content.partition(_THINK_CLOSE)
                reasoning = head.rstrip("\n").split(_THINK_OPEN)[-1]
                return reasoning.strip(), _Marked(tail.lstrip("\n"))
            return "", _Marked(content)
        reasoning = "".join(p["thinking"] for p in content if p["type"] == "thinking")
        self._reject_literal_image_placeholder(reasoning)
        text = self._text_of(message)
        return reasoning.strip(), text

    def _text_of(self, message: Message) -> _Marked:
        """Rendered text/placeholder content of one message.

        Only image placeholders are control tokens; the text is text.
        """
        # The encoder renders absent content as nothing.
        content = message["content"] or ""
        if isinstance(content, str):
            self._reject_literal_image_placeholder(content)
            return _Marked(content)
        if not self.v41:
            self._reject_non_text_parts(content)
            return _Marked("".join(p["text"] for p in content if p["type"] == "text"))

        rendered: list[_Marked | str] = []
        for part in content:
            if part["type"] == "text":
                text = cast(TextPart, part)["text"]
                self._reject_literal_image_placeholder(text)
                rendered.append(text)
            elif part["type"] == "image":
                rendered.append(_control(_IMAGE_PLACEHOLDER))
            elif part["type"] != "thinking":
                raise ValueError(f"Unsupported content part type: {part['type']!r}")
        # V4.1's process_image_messages + render_message pair joins structured
        # content blocks with blank lines, including adjacent text blocks.
        return _join(rendered, "\n\n")

    def _image_parts(self, messages: list[Message]) -> list[ImagePart]:
        """Return validated V4.1 images in prompt/document order."""
        parts: list[ImagePart] = []
        for message in messages:
            content = message["content"]
            if isinstance(content, str):
                continue
            for part in content:
                if part["type"] != "image":
                    continue
                if not self.v41:
                    self._reject_non_text_parts(content)
                image = cast(ImagePart, part)
                # Validate inline bytes (or explicit ImageHandle dimensions)
                # before the request reaches the server-side processor.
                _ = image_part_size(image)
                parts.append(image)
        return parts

    @staticmethod
    def _contains_images(messages: list[Message]) -> bool:
        return any(
            not isinstance(message["content"], str)
            and any(part["type"] == "image" for part in message["content"])
            for message in messages
        )

    def _reject_literal_image_placeholder(self, text: str) -> None:
        if self.v41 and _IMAGE_PLACEHOLDER in text:
            raise ValueError(
                f"Message text contains image placeholder {_IMAGE_PLACEHOLDER!r}; "
                "provide images as image_part(...) content blocks instead."
            )

    def _reject_non_text_parts(self, parts: list[ContentPart]) -> None:
        """Fail loudly on content this text-only renderer cannot express.

        DeepSeek V4 Flash has no vision tower. Silently dropping image parts
        would produce a corrupt prompt rather than an obvious error.
        """
        for p in parts:
            if p["type"] not in ("text", "thinking"):
                raise ValueError(
                    f"{type(self).__name__} cannot render {p['type']!r} content "
                    "parts; this renderer is text-only."
                )
