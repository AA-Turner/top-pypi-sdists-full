"""``harmony-v1``: a Harmony-style chat format on a 128,256-token vocabulary.

The seven structural markers are special tokens at seven consecutive ids, with
no vocabulary resize. Where they start depends on the vocabulary, and the
renderer reads them from the tokenizer (:func:`harmony_v1_token_ids`):

=================  ==========================  ===========================
marker             tool-token block layout     layout after media tokens
=================  ==========================  ===========================
``<|start|>``      ``128015``                  ``128022``
``<|message|>``    ``128016``                  ``128023``
``<|end|>``        ``128017``                  ``128024``
``<|channel|>``    ``128018``                  ``128025``
``<|constrain|>``  ``128019``                  ``128026``
``<|call|>``       ``128020``                  ``128027``
``<|return|>``     ``128021``                  ``128028``
=================  ==========================  ===========================

The first layout follows the tool-token block (``128000``-``128014``); the
second serves a vocabulary that keeps media tokens at ``128018``-``128021``.

A conversation renders as::

    <|start|>system<|message|>{system}\\n\\nReasoning: {effort}<|end|>
    <|start|>developer<|message|>namespace functions {
      type get_weather = (_: { city: string }) => any;
    }
    <|end|>
    <|start|>user<|message|>{text}<|end|>
    <|start|>assistant<|channel|>analysis<|message|>{reasoning}<|end|>
    <|start|>assistant<|channel|>commentary<|message|>{preamble}<|end|>
    <|start|>assistant<|channel|>commentary to=functions.get_weather <|constrain|>json<|message|>{args}<|call|>
    <|start|>functions.get_weather to=assistant<|channel|>commentary<|message|>{output}<|end|>
    <|start|>assistant<|channel|>final<|message|>{answer}<|return|>

(line breaks between messages are illustration only). A generation starts
after ``<|start|>assistant`` and stops on ``<|return|>`` (a final answer) or
``<|call|>`` (tool calls). With thinking off the prompt ends in an empty
analysis message and an opened final message instead.

Message text is always encoded with special tokens disabled, so a user or tool
text that spells ``<|start|>`` reaches the model as ordinary tokens, never as
structure. Parsing works on token ids (:class:`HarmonyV1StreamParser`), where
the same holds for output; :meth:`HarmonyV1Renderer.parse_response` reads
decoded text with the markers visible.

River's serving stack implements the same format server-side.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from river_client.renderers.base import (
    Message,
    ParsedResponse,
    Renderer,
    SamplePrompt,
    Tokenizer,
    ToolCall,
    ToolCallFunction,
    ToolSpec,
    TrainingExample,
    TrainOnWhat,
    UnparsedToolCall,
)

START = "<|start|>"
MESSAGE = "<|message|>"
END = "<|end|>"
CHANNEL = "<|channel|>"
CONSTRAIN = "<|constrain|>"
CALL = "<|call|>"
RETURN = "<|return|>"
END_OF_TEXT = "<|end_of_text|>"

#: The seven markers in id order: a vocabulary keeps them at consecutive ids.
HARMONY_V1_MARKERS = (START, MESSAGE, END, CHANNEL, CONSTRAIN, CALL, RETURN)
#: Where a vocabulary may keep ``<|start|>``: after the tool-token block, or
#: after media tokens at ``128018``-``128021``. A tokenizer whose markers sit
#: anywhere else is refused.
HARMONY_V1_FIRST_IDS = (128015, 128022)
HARMONY_V1_LAYOUTS: tuple[dict[str, int], ...] = tuple(
    {marker: first + i for i, marker in enumerate(HARMONY_V1_MARKERS)}
    for first in HARMONY_V1_FIRST_IDS
)
#: The tool-token block layout of the seven markers (the first layout).
HARMONY_V1_TOKENS: dict[str, int] = dict(HARMONY_V1_LAYOUTS[0])
START_ID = HARMONY_V1_TOKENS[START]
MESSAGE_ID = HARMONY_V1_TOKENS[MESSAGE]
END_ID = HARMONY_V1_TOKENS[END]
CHANNEL_ID = HARMONY_V1_TOKENS[CHANNEL]
CONSTRAIN_ID = HARMONY_V1_TOKENS[CONSTRAIN]
CALL_ID = HARMONY_V1_TOKENS[CALL]
RETURN_ID = HARMONY_V1_TOKENS[RETURN]

REASONING_EFFORTS = ("max", "high", "medium", "low", "none")
DEFAULT_REASONING_EFFORT = "high"
_EFFORT_ALIASES = {
    "/nothink": "none",
    "/think": "high",
    "xhigh": "max",
    "minimal": "low",
}


def normalize_reasoning_effort(effort: str) -> str:
    """Return ``max``, ``high``, ``medium``, ``low`` or ``none`` for the system message.

    Ignore case and the ``kimi-`` prefix. ``xhigh`` means ``max``, ``/think``
    means ``high``, ``minimal`` means ``low`` and ``/nothink`` means ``none``.
    """
    norm = str(effort).strip().lower().removeprefix("kimi-")
    norm = _EFFORT_ALIASES.get(norm, norm)
    if norm not in REASONING_EFFORTS:
        raise ValueError(
            f"harmony-v1 reasoning_effort must be one of {REASONING_EFFORTS}, got {effort!r}"
        )
    return norm


_FUNCTIONS = "functions."
_RECIPIENT = " to="
_MAX_HEADER = 512
# A UTF-8 character spans at most four byte-level tokens.
_MAX_PENDING_IDS = 4
# Pending ids no cut divides into whole characters: invalid bytes.
_MAX_INVALID_IDS = 64


def harmony_v1_token_ids(tokenizer: Tokenizer | None) -> dict[str, int] | None:
    """The ids ``tokenizer`` gives the seven markers, or None unless they are
    one of :data:`HARMONY_V1_LAYOUTS`."""
    convert = getattr(tokenizer, "convert_tokens_to_ids", None)
    if convert is None:
        return None
    try:
        found = {marker: convert(marker) for marker in HARMONY_V1_MARKERS}
    except Exception:  # a foreign tokenizer simply does not match
        return None
    return found if found in HARMONY_V1_LAYOUTS else None


def is_harmony_v1_tokenizer(tokenizer: Tokenizer) -> bool:
    """Whether ``tokenizer`` maps all seven markers to a harmony-v1 layout."""
    return harmony_v1_token_ids(tokenizer) is not None


def _end_of_text_id(tokenizer: Tokenizer | None) -> int | None:
    """The id of ``<|end_of_text|>``, else of the tokenizer's EOS token."""
    if tokenizer is None:
        return None
    for token in (END_OF_TEXT, getattr(tokenizer, "eos_token", None)):
        if isinstance(token, str) and token:
            id_ = tokenizer.convert_tokens_to_ids(token)
            if isinstance(id_, int) and id_ >= 0:
                return id_
    return None


# ─── Tool declarations ───────────────────────────────────────────────────


def _comment_lines(text: Any, indent: str) -> list[str]:
    return [f"{indent}// {line}".rstrip() for line in str(text).strip().splitlines()]


def _literal(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def _union(parts: Sequence[str]) -> str:
    seen: list[str] = []
    for part in parts:
        if part not in seen:
            seen.append(part)
    return " | ".join(seen) if seen else "any"


# Keywords that only annotate or constrain values; dropping them loses no
# argument structure.
_SCHEMA_ANNOTATIONS = frozenset(
    {
        "description", "default", "title", "$schema", "$id", "$comment",
        "examples", "format", "pattern", "minLength", "maxLength", "minimum",
        "maximum", "exclusiveMinimum", "exclusiveMaximum", "multipleOf",
        "minItems", "maxItems", "uniqueItems", "minProperties",
        "maxProperties", "deprecated", "readOnly", "writeOnly", "nullable",
        "strict",
    }
)  # fmt: skip
_SCHEMA_STRUCTURE = frozenset(
    {
        "type", "properties", "required", "additionalProperties", "items",
        "enum", "const", "anyOf", "oneOf", "allOf", "$ref", "$defs",
        "definitions",
    }
)  # fmt: skip
_SCALAR_TS = {
    "string": "string",
    "number": "number",
    "integer": "number",
    "boolean": "boolean",
    "null": "null",
}


def _resolve_ref(ref: Any, root: dict[str, Any]) -> Any:
    if not isinstance(ref, str) or not ref.startswith(("#/$defs/", "#/definitions/")):
        raise ValueError(
            f"harmony-v1 resolves only local $defs/definitions refs, got {ref!r}"
        )
    section, _, name = ref[2:].partition("/")
    defs = root.get(section)
    if not isinstance(defs, dict) or name not in defs:
        raise ValueError(f"unresolvable schema ref {ref!r}")
    return defs[name]


def json_schema_to_typescript(
    schema: Any,
    indent: str = "",
    *,
    root: dict[str, Any] | None = None,
    refs: tuple[str, ...] = (),
) -> str:
    """TypeScript type of a JSON schema, as harmony-v1 training data writes it.

    Objects are multi-line, one ``name?: T,`` line per property in schema
    order, each after its description and default as ``//`` comments; nested
    objects indent two more spaces. Enums are unions of JSON literals, arrays
    ``T[]``, ``anyOf``/``oneOf``/type lists deduplicated unions, and local
    ``$ref``s into ``$defs``/``definitions`` their target's type. An object
    without properties is ``object``, or ``{ [key: string]: T }`` with an
    ``additionalProperties`` schema.

    Fails closed: value constraints and annotations are ignored, and
    structure that cannot be rendered faithfully (unknown keywords,
    compositions with sibling structure, multi-branch ``allOf``, recursive or
    non-local refs, properties beside an ``additionalProperties`` schema,
    unknown types) raises. The same conversion as River's serving
    chat template.
    """
    if schema is None or schema is True:
        return "any"
    if not isinstance(schema, dict):
        raise ValueError(f"harmony-v1 cannot render schema {schema!r}")
    root = schema if root is None else root
    unknown = sorted(set(schema) - _SCHEMA_ANNOTATIONS - _SCHEMA_STRUCTURE)
    if unknown:
        raise ValueError(f"harmony-v1 cannot render schema keywords {unknown}")
    structure = set(schema) & (_SCHEMA_STRUCTURE - {"$defs", "definitions"})

    def sub(s: Any, ind: str = indent) -> str:
        return json_schema_to_typescript(s, ind, root=root, refs=refs)

    if "$ref" in schema:
        if structure != {"$ref"}:
            raise ValueError(
                "harmony-v1 cannot render $ref with sibling schema keywords"
            )
        ref = schema["$ref"]
        if ref in refs:
            raise ValueError(f"harmony-v1 cannot render recursive schema ref {ref!r}")
        return json_schema_to_typescript(
            _resolve_ref(ref, root), indent, root=root, refs=(*refs, ref)
        )
    comps = [k for k in ("anyOf", "oneOf", "allOf") if k in schema]
    if comps:
        # A bare "type" next to the composition is redundant; other structure is not.
        if len(comps) > 1 or structure - {comps[0], "type"}:
            raise ValueError(
                f"harmony-v1 cannot render {comps[0]} combined with "
                f"{sorted(structure - {comps[0]})}"
            )
        branches = schema[comps[0]]
        if not isinstance(branches, list) or not branches:
            raise ValueError(f"{comps[0]} must be a non-empty list")
        if comps[0] == "allOf":
            if len(branches) != 1:
                raise ValueError("harmony-v1 renders allOf only with a single schema")
            return sub(branches[0])
        return _union([sub(b) for b in branches])
    if "enum" in schema:
        if not isinstance(schema["enum"], list) or not schema["enum"]:
            raise ValueError("enum must be a non-empty list")
        return _union([_literal(v) for v in schema["enum"]])
    if "const" in schema:
        return _literal(schema["const"])
    kind = schema.get("type")
    if isinstance(kind, list):
        return _union([sub({**schema, "type": k}) for k in kind])
    if kind in _SCALAR_TS:
        return _SCALAR_TS[kind]
    if kind == "array":
        items = sub(schema.get("items"))
        return f"({items})[]" if " | " in items else f"{items}[]"
    extra = schema.get("additionalProperties")
    if (
        kind == "object"
        or "properties" in schema
        or (kind is None and isinstance(extra, dict))
    ):
        props = schema.get("properties")
        if not isinstance(props, dict) or not props:
            if isinstance(extra, dict):
                return f"{{ [key: string]: {sub(extra)} }}"
            return "object"
        if isinstance(extra, dict) and extra:
            raise ValueError(
                "harmony-v1 cannot render properties together with an "
                "additionalProperties schema"
            )
        required = set(schema.get("required") or [])
        inner = indent + "  "
        lines = ["{"]
        for name, prop in props.items():
            if isinstance(prop, dict):
                if prop.get("description"):
                    lines.extend(_comment_lines(prop["description"], inner))
                if "default" in prop:
                    lines.append(f"{inner}// default: {_literal(prop['default'])}")
            optional = "" if name in required else "?"
            lines.append(f"{inner}{name}{optional}: {sub(prop, inner)},")
        lines.append(f"{indent}}}")
        return "\n".join(lines)
    if kind is None and not structure:
        return "any"
    raise ValueError(f"harmony-v1 cannot render schema type {kind!r}")


def _tool_function(tool: Any) -> dict[str, Any]:
    # OpenAI ``{"type": "function", "function": {...}}`` or a bare ToolSpec.
    if isinstance(tool, dict) and isinstance(tool.get("function"), dict):
        return tool["function"]
    return tool


def _params_ts(params: Any) -> str | None:
    """TypeScript for a tool's parameters, or None when it declares none."""
    if params is None:
        return None
    if not isinstance(params, dict):
        raise ValueError(
            f"tool parameters must be a JSON Schema object, got {params!r}"
        )
    ts = json_schema_to_typescript(params, "  ")
    return None if ts in ("object", "any") else ts


def developer_tools_text(tools: Sequence[Any]) -> str:
    """The developer message body that declares ``tools``."""
    lines = ["namespace functions {"]
    for index, tool in enumerate(tools):
        fn = _tool_function(tool)
        if index:
            lines.append("")
        if fn.get("description"):
            lines.extend(_comment_lines(fn["description"], "  "))
        name = _required_name(fn.get("name"), "tool definition")
        params_ts = _params_ts(fn.get("parameters"))
        if params_ts is not None:
            lines.append(f"  type {name} = (_: {params_ts}) => any;")
        else:
            lines.append(f"  type {name} = () => any;")
    lines.append("}")
    return "\n".join(lines) + "\n"


def _required_name(name: Any, what: str) -> str:
    """A function name; harmony-v1 cannot address a message to ``functions.``."""
    if not isinstance(name, str) or not name.strip():
        raise ValueError(f"harmony-v1: {what} has no function name")
    return name


def _call_function(call: Any) -> dict[str, Any]:
    """An OpenAI tool call's function, or a flat ``{name, arguments}`` call."""
    fn = call.get("function") if isinstance(call, dict) else None
    return fn if isinstance(fn, dict) else call


def system_text(system: str, reasoning_effort: str) -> str:
    """The system message body: the caller's system text, then the effort line."""
    effort = f"Reasoning: {reasoning_effort}"
    return f"{system}\n\n{effort}" if system else effort


# ─── Token-level rendering ───────────────────────────────────────────────

# A rendered prompt is a run of pieces: an int is a marker id, a str is text
# encoded with special tokens disabled. Adjacent text pieces are one run.
Piece = int | str


class _TextEncoder:
    """Encode text with every added token disabled.

    A fast tokenizer is encoded through a copy of its backend without added
    tokens, as ``literal_markup`` does; otherwise ``split_special_tokens``.
    """

    def __init__(self, tokenizer: Tokenizer) -> None:
        self._tokenizer = tokenizer
        self._plain = None
        backend = getattr(tokenizer, "backend_tokenizer", None)
        if backend is not None:
            from tokenizers import Tokenizer as HfTokenizer

            config = json.loads(backend.to_str())
            config["truncation"] = None
            config["padding"] = None
            config["added_tokens"] = []
            self._plain = HfTokenizer.from_str(json.dumps(config))

    def __call__(self, text: str) -> list[int]:
        if not text:
            return []
        if self._plain is not None:
            return list(self._plain.encode(text, add_special_tokens=False).ids)
        return list(
            self._tokenizer.encode(
                text, add_special_tokens=False, split_special_tokens=True
            )
        )


def _tool_output_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if content is None:
        return ""
    if (
        isinstance(content, list)
        and content
        and all(isinstance(p, dict) and p.get("type") == "text" for p in content)
    ):
        return _content_text(content)
    return json.dumps(content, ensure_ascii=False)


def _tool_result_name(message: Any, call_names: dict[str, Any]) -> str:
    """The function a tool result answers: its ``name``, else its call's."""
    name = message.get("name") or call_names.get(message.get("tool_call_id") or "")
    return _required_name(name, "tool result")


def _content_text(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, dict):
        return str(content.get("text", ""))
    out = []
    for part in content:
        if isinstance(part, dict) and part.get("type") == "text":
            out.append(part.get("text", ""))
        elif isinstance(part, dict) and part.get("type") == "image":
            raise ValueError("harmony-v1 is text-only; image parts are not supported")
    return "".join(out)


def _reasoning_text(message: dict[str, Any]) -> str:
    reasoning = message.get("reasoning_content")
    if reasoning is None:
        reasoning = message.get("reasoning")
    if reasoning is None and isinstance(message.get("content"), list):
        reasoning = "".join(
            p["thinking"] for p in message["content"] if p.get("type") == "thinking"
        )
    return str(reasoning or "")


def _arguments_text(arguments: Any) -> str:
    if arguments is None:
        return "{}"
    if isinstance(arguments, str):
        return arguments
    # Insertion order, compact separators, as the model is trained to write.
    return json.dumps(arguments, ensure_ascii=False)


@dataclass
class _Segments:
    """Pieces with a loss weight per piece; ``markers`` names their ids."""

    markers: dict[int, str]
    pieces: list[tuple[Piece, float]] = field(default_factory=list)

    def add(self, *pieces: Piece, weight: float = 0.0) -> None:
        self.pieces.extend((p, weight) for p in pieces if p != "")

    def text(self) -> str:
        return "".join(
            self.markers.get(p, f"<|id:{p}|>") if isinstance(p, int) else p
            for p, _ in self.pieces
        )


class HarmonyV1Renderer(Renderer):
    """Renderer and parser for ``harmony-v1`` checkpoints.

    Args:
        tokenizer: A tokenizer whose vocabulary carries the seven
            markers at a harmony-v1 layout (checked at construction); the
            renderer writes and parses the ids it reads from it.
        thinking: ``False`` is effort ``none``: the system effort line says
            ``none`` and the generation prompt pre-fills an empty analysis
            message, so the model answers or calls a tool without reasoning.
        reasoning_effort: ``max``, ``high`` (default), ``medium``, ``low`` or ``none``
            (see :func:`normalize_reasoning_effort`).
        strip_thinking_from_history: Drop analysis from assistant turns
            before the last user message.
        add_bos: Start the prompt with the tokenizer's BOS token.
    """

    def __init__(
        self,
        tokenizer: Tokenizer,
        *,
        thinking: bool = True,
        reasoning_effort: str | None = None,
        strip_thinking_from_history: bool = False,
        add_bos: bool = True,
    ) -> None:
        super().__init__(tokenizer)
        ids = harmony_v1_token_ids(tokenizer)
        if ids is None:
            found = {
                token: tokenizer.convert_tokens_to_ids(token)
                for token in HARMONY_V1_MARKERS
            }
            raise ValueError(
                "tokenizer does not carry the pinned harmony-v1 markers: "
                f"<|start|> at one of {HARMONY_V1_FIRST_IDS} and the rest in order "
                f"after it ({list(HARMONY_V1_MARKERS)}); found {found}"
            )
        #: The marker ids this renderer writes and parses, read from the tokenizer.
        self.token_ids: dict[str, int] = ids
        self._markers = {v: k for k, v in ids.items()}
        self._start, self._message, self._end = ids[START], ids[MESSAGE], ids[END]
        self._channel, self._constrain = ids[CHANNEL], ids[CONSTRAIN]
        self._call, self._return = ids[CALL], ids[RETURN]
        effort = (
            normalize_reasoning_effort(reasoning_effort)
            if reasoning_effort is not None
            else (DEFAULT_REASONING_EFFORT if thinking else "none")
        )
        self.thinking = thinking and effort != "none"
        self.reasoning_effort = effort if self.thinking else "none"
        self.strip_thinking_from_history = strip_thinking_from_history
        self._encode_text = _TextEncoder(tokenizer)
        bos = getattr(tokenizer, "bos_token_id", None) if add_bos else None
        self._bos_id: int | None = bos
        self.end_of_text_id: int | None = _end_of_text_id(tokenizer)

    # ── rendering ────────────────────────────────────────────────────────

    def stop_token_ids(self) -> list[int]:
        """Token ids that end a generation: ``<|return|>``, ``<|call|>``, EOT."""
        ids = [self._return, self._call]
        if self.end_of_text_id is not None and self.end_of_text_id not in ids:
            ids.append(self.end_of_text_id)
        return ids

    def get_stop_strings(self) -> list[str]:
        return [RETURN, CALL, END_OF_TEXT]

    def _segments(
        self,
        messages: Sequence[Message],
        tools: Sequence[Any] | None,
        *,
        train_indices: frozenset[int] = frozenset(),
    ) -> _Segments:
        seg = _Segments(self._markers)
        messages = list(messages)
        system = ""
        if messages and messages[0].get("role") == "system":
            system = _content_text(messages[0].get("content")).strip()
            messages_start = 1
        else:
            messages_start = 0
        seg.add(
            self._start,
            "system",
            self._message,
            system_text(system, self.reasoning_effort),
            self._end,
        )
        if tools:
            seg.add(
                self._start,
                "developer",
                self._message,
                developer_tools_text(tools),
                self._end,
            )
        last_user = max(
            (i for i, m in enumerate(messages) if m.get("role") == "user"), default=-1
        )
        call_names: dict[str, str] = {}
        for index in range(messages_start, len(messages)):
            message = messages[index]
            role = message.get("role")
            if role == "assistant":
                weight = 1.0 if index in train_indices else 0.0
                strip = self.strip_thinking_from_history and index < last_user
                self._assistant(seg, message, weight=weight, strip=strip)
                for call in message.get("tool_calls") or []:
                    if call.get("id"):
                        call_names[call["id"]] = _call_function(call).get("name")
            elif role == "tool":
                name = _tool_result_name(message, call_names)
                seg.add(
                    self._start,
                    f"{_FUNCTIONS}{name}{_RECIPIENT}assistant",
                    self._channel,
                    "commentary",
                    self._message,
                    _tool_output_text(message.get("content")),
                    self._end,
                )
            else:
                seg.add(
                    self._start,
                    role if role in ("system", "developer") else "user",
                    self._message,
                    _content_text(message.get("content")).strip(),
                    self._end,
                )
        return seg

    def _assistant(
        self, seg: _Segments, message: Message, *, weight: float, strip: bool
    ) -> None:
        # Every turn opens with an analysis message, empty without reasoning.
        reasoning = (
            ""
            if strip or self.reasoning_effort == "none"
            else _reasoning_text(message).strip()
        )
        content = _content_text(
            [p for p in message["content"] if p.get("type") != "thinking"]
            if isinstance(message.get("content"), list)
            else message.get("content")
        ).strip()
        calls = message.get("tool_calls") or []
        # The generation prompt (``<|start|>assistant``; with effort ``none``
        # the empty analysis message and the next ``<|start|>assistant``
        # too) has weight 0. Everything the model writes after it carries the
        # turn's weight, the headers of its later messages included.
        none = self.reasoning_effort == "none"
        seg.add(self._start, "assistant")
        seg.add(
            self._channel, "analysis", self._message, reasoning, self._end,
            weight=0.0 if none else weight,
        )  # fmt: skip
        headers = 0

        def message(*pieces: Piece) -> None:
            nonlocal headers
            seg.add(
                self._start, "assistant", weight=0.0 if none and not headers else weight
            )
            seg.add(*pieces, weight=weight)
            headers += 1

        if calls:
            if content:
                message(self._channel, "commentary", self._message, content, self._end)
            # Parallel calls: each closes with <|end|>, the last with the
            # <|call|> stop token that hands the batch to the tools.
            for index, call in enumerate(calls):
                fn = _call_function(call)
                name = _required_name(fn.get("name"), "tool call")
                message(
                    self._channel,
                    f"commentary{_RECIPIENT}{_FUNCTIONS}{name} ",
                    self._constrain,
                    "json",
                    self._message,
                    _arguments_text(fn.get("arguments")),
                    self._call if index == len(calls) - 1 else self._end,
                )
        else:
            message(self._channel, "final", self._message, content, self._return)

    def _generation_pieces(self) -> list[Piece]:
        # Effort ``none`` pre-fills the empty analysis message; either way the
        # model writes the next header, so it may answer or call a tool.
        if self.thinking:
            return [self._start, "assistant"]
        return [
            self._start, "assistant", self._channel, "analysis", self._message,
            self._end, self._start, "assistant",
        ]  # fmt: skip

    def _encode(
        self, pieces: Iterable[tuple[Piece, float]]
    ) -> tuple[list[int], list[float]]:
        ids: list[int] = []
        weights: list[float] = []
        if self._bos_id is not None:
            ids.append(self._bos_id)
            weights.append(0.0)
        run: list[str] = []
        run_weight = 0.0

        def flush() -> None:
            nonlocal run
            if run:
                encoded = self._encode_text("".join(run))
                ids.extend(encoded)
                weights.extend([run_weight] * len(encoded))
                run = []

        for piece, weight in pieces:
            if isinstance(piece, int):
                flush()
                ids.append(piece)
                weights.append(weight)
            else:
                if run and weight != run_weight:
                    flush()
                run.append(piece)
                run_weight = weight
        flush()
        return ids, weights

    def build_prompt_token_ids(
        self, messages: list[Message], *, tools: list[ToolSpec] | None = None
    ) -> list[int]:
        """Exact prompt ids, generation prompt included."""
        seg = self._segments(messages, tools)
        seg.add(*self._generation_pieces())
        return self._encode(seg.pieces)[0]

    def build_prompt_str(
        self, messages: list[Message], *, tools: list[ToolSpec] | None = None
    ) -> str:
        seg = self._segments(messages, tools)
        seg.add(*self._generation_pieces())
        bos = (
            getattr(self.tokenizer, "bos_token", None)
            if self._bos_id is not None
            else None
        )
        return (bos or "") + seg.text()

    def build_sample_prompt(
        self, messages: list[Message], *, tools: list[ToolSpec] | None = None
    ) -> SamplePrompt:
        # Ids, not the string: the server would read markup quoted in message
        # text as markers.
        return SamplePrompt(
            prompt=self.build_prompt_str(messages, tools=tools),
            prompt_token_ids=self.build_prompt_token_ids(messages, tools=tools),
        )

    def build_continuation_prompt(
        self, messages: list[Message], *, last_stop: str | None
    ) -> SamplePrompt:
        """Frame new environment messages after an exact sampled reply.

        ``messages`` are only the new ones (tool results, user turns), as RL
        continuations pass them; an assistant message in them is refused. A
        reply whose stop was not kept is closed first: with ``<|call|>`` when
        tool results answer it, else ``<|return|>``. A tool result names its
        function; one that does not (the observation an environment returns
        for a call that did not parse) reaches the model as a developer
        message, since no function can be named for it.
        """
        if any(m.get("role") == "assistant" for m in messages):
            raise ValueError("continuations accept only new environment messages")
        seg = _Segments(self._markers)
        if last_stop not in (CALL, RETURN):
            called = any(m.get("role") == "tool" for m in messages)
            seg.add(self._call if called else self._return)
        start, message_id, end = self._start, self._message, self._end
        for message in messages:
            if message.get("role") == "tool" and message.get("name"):
                seg.add(
                    start, f"{_FUNCTIONS}{message['name']}{_RECIPIENT}assistant",
                    self._channel, "commentary", message_id,
                    _tool_output_text(message.get("content")), end,
                )  # fmt: skip
            elif message.get("role") == "tool":
                seg.add(start, "developer", message_id,
                        _tool_output_text(message.get("content")), end)  # fmt: skip
            else:
                seg.add(start, message.get("role") or "user", message_id,
                        _content_text(message.get("content")).strip(), end)  # fmt: skip
        seg.add(*self._generation_pieces())
        bos, self._bos_id = self._bos_id, None
        try:
            ids = self._encode(seg.pieces)[0]
        finally:
            self._bos_id = bos
        return SamplePrompt(prompt=seg.text(), prompt_token_ids=ids)

    def build_training_example(
        self,
        messages: list[Message],
        *,
        train_on: TrainOnWhat = TrainOnWhat.LAST_ASSISTANT,
        train_on_eos: bool = True,
        max_length: int | None = None,
        tools: list[ToolSpec] | None = None,
    ) -> TrainingExample:
        assistant = [i for i, m in enumerate(messages) if m.get("role") == "assistant"]
        if not assistant:
            raise ValueError("training example needs an assistant message")
        train = (
            frozenset(assistant[-1:])
            if train_on == TrainOnWhat.LAST_ASSISTANT
            else frozenset(assistant)
        )
        seg = self._segments(messages, tools, train_indices=train)
        ids, weights = self._encode(seg.pieces)
        if not train_on_eos:
            weights = [
                0.0 if token in (self._return, self._call) else w
                for token, w in zip(ids, weights, strict=True)
            ]
        if max_length is not None:
            ids, weights = ids[:max_length], weights[:max_length]
        return TrainingExample(input_ids=ids, weights=weights)

    # ── parsing ──────────────────────────────────────────────────────────

    def parse_tokens(
        self, token_ids: Sequence[int], *, stop_stripped: bool = False
    ) -> tuple[ParsedResponse, FinishReason]:
        """Parse a generation's ids: the message and its finish reason.

        ``stop_stripped``: the caller removed the stop token that ended the
        generation, so the last message is complete (see
        :meth:`HarmonyV1StreamParser.finish`).
        """
        parser = HarmonyV1StreamParser(self.tokenizer, token_ids=self.token_ids)
        for token in token_ids:
            parser.feed(token)
        parser.finish(stop_stripped=stop_stripped)
        finish = parser.finish_reason or "length"
        return ParsedResponse(parser.message(), finish != "length"), finish

    def parse_response_tokens(
        self,
        token_ids: Sequence[int],
        *,
        tools: list[ToolSpec] | None = None,
        stop_stripped: bool = False,
    ) -> ParsedResponse:
        """Parse sampled ids, where only the marker ids are markers.

        Calls carry JSON, so ``tools`` is not needed to decode them.
        """
        del tools
        return self.parse_tokens(token_ids, stop_stripped=stop_stripped)[0]

    def parse_response(
        self, text: str, *, tools: list[ToolSpec] | None = None
    ) -> ParsedResponse:
        """Parse decoded text in which the markers are visible.

        The text may end with its stop marker or where a server removed it;
        either way the last message is complete. ``stop_found`` says whether
        the text itself holds the stop.
        """
        del tools  # Calls carry JSON; the schema is not needed to decode them.
        parser = HarmonyV1StreamParser(None)
        parser.feed_text(text)
        stopped = parser.finish_reason is not None
        parser.finish(stop_stripped=True)
        return ParsedResponse(parser.message(), stopped)


# ─── Streaming parser ────────────────────────────────────────────────────

FinishReason = Literal["stop", "tool_calls", "length"]


@dataclass
class HarmonyV1Delta:
    """What one fed token or text chunk added to the reply."""

    reasoning_content: str = ""
    content: str = ""
    #: Tool calls completed by this feed, in order.
    tool_calls: list[ToolCall] = field(default_factory=list)
    unparsed_tool_calls: list[UnparsedToolCall] = field(default_factory=list)

    def __bool__(self) -> bool:
        return bool(
            self.reasoning_content
            or self.content
            or self.tool_calls
            or self.unparsed_tool_calls
        )


_HEADER, _BODY, _DONE = "header", "body", "done"


class HarmonyV1StreamParser:
    """Incremental ``harmony-v1`` reply parser.

    Feed ids one at a time (:meth:`feed`, the token-exact path: only the
    marker ids are structure) or decoded text with visible markers
    (:meth:`feed_text`, for OpenAI-compatible servers that return text).
    Each feed returns a :class:`HarmonyV1Delta`.

    Routing: ``analysis`` bodies are ``reasoning_content``; ``final`` bodies
    and ``commentary`` bodies without a recipient are ``content``;
    ``commentary to=functions.NAME`` bodies are tool calls, emitted whole
    when the body ends. A call body that is not a JSON object is an
    :class:`UnparsedToolCall` and its raw text is kept in ``content`` so
    nothing the model wrote is lost. ``<|return|>`` ends the reply with
    ``finish_reason="stop"``; ``<|call|>`` with ``"tool_calls"``;
    ``<|end_of_text|>`` with ``"stop"`` (or ``"tool_calls"`` after a call).
    A reply that ends otherwise finishes with ``"length"``.

    The marker ids are ``token_ids``, else those ``tokenizer`` carries
    (:func:`harmony_v1_token_ids`), else :data:`HARMONY_V1_TOKENS`.
    """

    def __init__(
        self, tokenizer: Tokenizer | None, *, token_ids: dict[str, int] | None = None
    ) -> None:
        self._tokenizer = tokenizer
        ids = token_ids or harmony_v1_token_ids(tokenizer) or HARMONY_V1_TOKENS
        self._id_to_marker = {v: k for k, v in ids.items()}
        # Every generation prompt ends in ``<|start|>assistant``.
        self._state = _HEADER
        # Whether the header follows a ``<|start|>`` the reply wrote, so it
        # opens with a role rather than a marker or recipient.
        self._role_header = False
        self._header: list[int | str] = []
        self._channel = "final"
        self._recipient: str | None = None
        # A body is the text of ``_body_chunks`` and the decode of
        # ``_body_ids``, the ids not yet decoded because they may end inside a
        # character. Text accumulates in chunk lists, joined when read, so
        # parsing stays linear in the reply.
        self._body_ids: list[int] = []
        self._body_chunks: list[str] = []
        self._emitted = 0
        self._text_buffer = ""
        self._reasoning_chunks: list[str] = []
        self._content_chunks: list[str] = []
        self.tool_calls: list[ToolCall] = []
        self.unparsed_tool_calls: list[UnparsedToolCall] = []
        self.finish_reason: FinishReason | None = None
        self._eot_id: int | None = _end_of_text_id(tokenizer)

    @property
    def reasoning_content(self) -> str:
        return "".join(self._reasoning_chunks)

    @property
    def content(self) -> str:
        return "".join(self._content_chunks)

    # ── token path ───────────────────────────────────────────────────────

    def feed(self, token: int) -> HarmonyV1Delta:
        delta = HarmonyV1Delta()
        if self._state == _DONE:
            return delta
        marker = self._id_to_marker.get(token)
        if marker is None and token == self._eot_id and self._eot_id is not None:
            marker = END_OF_TEXT
        if marker is None:
            if self._state == _HEADER:
                self._header.append(token)
                self._leave_bad_header(delta)
            else:
                self._body_ids.append(token)
                self._decode_pending()
                self._stream_body(delta, final=False)
            return delta
        self._marker(marker, delta)
        return delta

    # ── text path ────────────────────────────────────────────────────────

    def feed_text(self, text: str) -> HarmonyV1Delta:
        """Feed decoded text; markers may be split across chunks."""
        delta = HarmonyV1Delta()
        self._text_buffer += text
        while self._text_buffer and self._state != _DONE:
            at = self._text_buffer.find("<|")
            if at < 0:
                # A trailing ``<`` may open a marker the next chunk completes.
                hold = 1 if self._text_buffer.endswith("<") else 0
                self._text(self._text_buffer[: len(self._text_buffer) - hold], delta)
                self._text_buffer = self._text_buffer[len(self._text_buffer) - hold :]
                break
            if at > 0:
                self._text(self._text_buffer[:at], delta)
                self._text_buffer = self._text_buffer[at:]
                continue
            match = next(
                (m for m in _TEXT_MARKERS if self._text_buffer.startswith(m)), None
            )
            if match is not None:
                self._text_buffer = self._text_buffer[len(match) :]
                self._marker(match, delta)
                continue
            if any(m.startswith(self._text_buffer) for m in _TEXT_MARKERS):
                break  # a marker may still be arriving
            self._text("<|", delta)
            self._text_buffer = self._text_buffer[2:]
        return delta

    def _text(self, text: str, delta: HarmonyV1Delta) -> None:
        if self._state == _HEADER:
            self._header.append(text)
            self._leave_bad_header(delta)
        elif self._state == _BODY:
            self._body_chunks.append(text)
            self._stream_body(delta, final=False)

    # ── shared ───────────────────────────────────────────────────────────

    def _header_text(self) -> str:
        parts = []
        ids: list[int] = []
        for piece in self._header:
            if isinstance(piece, int):
                ids.append(piece)
            else:
                if ids:
                    parts.append(self._decode(ids))
                    ids = []
                parts.append(piece)
        if ids:
            parts.append(self._decode(ids))
        return "".join(parts)

    def _decode(self, ids: list[int]) -> str:
        if not ids:
            return ""
        assert self._tokenizer is not None
        return self._tokenizer.decode(ids, skip_special_tokens=False)

    def _decode_pending(self) -> None:
        """Move the text of the pending ids onto the body, keeping back the
        ids of a character whose bytes have not all arrived.

        A decode ending in U+FFFD may be a split character or the character
        itself; the split is found where decoding two parts gives the whole
        decode, which a cut inside a character never does. Each token is
        decoded a bounded number of times, so parsing stays linear.
        """
        ids = self._body_ids
        text = self._decode(ids)
        if not text.endswith("\ufffd"):
            self._body_chunks.append(text)
            self._body_ids = []
            return
        for keep in range(1, min(len(ids) - 1, _MAX_PENDING_IDS) + 1):
            head = self._decode(ids[:-keep])
            if head + self._decode(ids[-keep:]) == text:
                self._body_chunks.append(head)
                self._body_ids = ids[-keep:]
                return
        if len(ids) > _MAX_INVALID_IDS:
            # Bytes that are no character at any cut: their decode is the
            # whole decode, so committing all of them loses nothing.
            self._body_chunks.append(text)
            self._body_ids = []

    def _body(self) -> str:
        return "".join(self._body_chunks) + self._decode(self._body_ids)

    def _header_ok(self) -> bool:
        """Whether the header so far is, or can still grow into, a header:
        after whitespace, a header marker or a ``to=`` recipient, on one
        short line."""
        text = self._header_text().lstrip()
        if len(text) > _MAX_HEADER or "\n" in text:
            return False
        if self._role_header:
            return True
        to = _RECIPIENT.strip()
        return (
            not text
            or text.startswith((CHANNEL, CONSTRAIN))
            or text.startswith(to)
            or to.startswith(text)
        )

    def _leave_bad_header(self, delta: HarmonyV1Delta) -> None:
        """Text that cannot be a header: the model answered outside the
        format, and what it wrote is content."""
        if self._header_ok():
            return
        self._channel, self._recipient = "final", None
        self._header_to_body()
        self._header = []
        self._state = _BODY
        self._stream_body(delta, final=False)

    def _header_to_body(self) -> None:
        """Make the header so far the body: its ids through the pending
        decoder, so a character split across tokens stays whole."""
        self._emitted = 0
        if all(isinstance(piece, int) for piece in self._header):
            self._body_ids, self._body_chunks = list(self._header), []
            self._decode_pending()
        else:
            self._body_ids, self._body_chunks = [], [self._header_text()]

    def _unframed_header_to_body(self) -> None:
        """Make held header text content when it was only text: no frame
        in it, and not a role header after an explicit <|start|>."""
        if (
            self._state == _HEADER
            and not self._role_header
            and not any(p in (CHANNEL, CONSTRAIN) for p in self._header)
            and self._header_text().strip()
        ):
            self._header_to_body()
            self._channel, self._recipient, self._state = "final", None, _BODY

    def _marker(self, marker: str, delta: HarmonyV1Delta) -> None:
        if marker not in (CHANNEL, CONSTRAIN, MESSAGE):
            # A marker that ends the header without a body: held text that
            # only looked like a header (`t`, `to`) is the answer.
            self._unframed_header_to_body()
        if marker == START:
            if self._state == _BODY:
                # A body with no terminator: the model left the format.
                self._close_body(delta)
            self._state = _HEADER
            self._header = []
            self._role_header = True
        elif marker in (CHANNEL, CONSTRAIN):
            # Header structure; inside a body the model left the format and
            # the marker is dropped.
            if self._state == _HEADER:
                self._header.append(marker)
        elif marker == MESSAGE:
            if self._state == _HEADER:
                self._open_body()
        elif marker == END:
            if self._state == _BODY:
                self._close_body(delta)
            self._state = _HEADER
            self._header = []
            self._role_header = False
        elif marker in (CALL, RETURN, END_OF_TEXT):
            if self._state == _BODY:
                self._close_body(delta)
            if marker == CALL or (marker == END_OF_TEXT and self.tool_calls):
                self.finish_reason = "tool_calls"
            else:
                self.finish_reason = "stop" if not self.tool_calls else "tool_calls"
            self._state = _DONE

    def _open_body(self) -> None:
        header = self._header_text()
        # Header pieces: "assistant", CHANNEL, "commentary to=functions.x ",
        # CONSTRAIN, "json". Read the channel text after <|channel|>.
        channel_text = header
        if CHANNEL in header:
            channel_text = header.split(CHANNEL, 1)[1]
        channel_text = channel_text.split(CONSTRAIN, 1)[0]
        name, _, recipient = channel_text.partition(_RECIPIENT.strip())
        channel = (name.split() or ["final"])[0]
        role_part = header.split(CHANNEL, 1)[0]
        if not recipient and _RECIPIENT.strip() in role_part:
            # ``<|start|>assistant to=functions.x<|channel|>commentary``
            recipient = role_part.split(_RECIPIENT.strip(), 1)[1]
        # The first word: ``to=functions.x json`` omits ``<|constrain|>``.
        to = (recipient.split() or [None])[0]
        self._channel = channel
        self._recipient = to or None
        self._body_ids = []
        self._body_chunks = []
        self._emitted = 0
        self._state = _BODY

    def _is_call(self) -> bool:
        return bool(self._recipient and self._recipient.startswith(_FUNCTIONS))

    def _stream_body(self, delta: HarmonyV1Delta, *, final: bool) -> None:
        if self._is_call():
            return
        if final and self._body_ids:
            self._body_chunks.append(self._decode(self._body_ids))
            self._body_ids = []
        # ``_emitted`` counts the body chunks already passed on.
        new = "".join(self._body_chunks[self._emitted :])
        self._emitted = len(self._body_chunks)
        if not new:
            return
        if self._channel == "analysis":
            self._reasoning_chunks.append(new)
            delta.reasoning_content += new
        else:
            self._content_chunks.append(new)
            delta.content += new

    def _close_body(self, delta: HarmonyV1Delta) -> None:
        if self._is_call():
            raw = self._body()
            name = self._recipient[len(_FUNCTIONS) :] if self._recipient else ""
            call = _parse_call(name, raw)
            if "function" in call:
                # Unique across turns, as a conversation's ids must be.
                call["id"] = f"call_{uuid.uuid4().hex[:24]}"
                self.tool_calls.append(call)  # type: ignore[arg-type]
                delta.tool_calls.append(call)  # type: ignore[arg-type]
            else:
                self.unparsed_tool_calls.append(call)  # type: ignore[arg-type]
                delta.unparsed_tool_calls.append(call)  # type: ignore[arg-type]
                if raw:
                    self._content_chunks.append(raw)
                    delta.content += raw
        else:
            self._stream_body(delta, final=True)
        self._state = _HEADER
        self._header = []

    def finish(self, *, stop_stripped: bool = False) -> HarmonyV1Delta:
        """End of generation without a stop marker (or after one).

        With ``stop_stripped`` the text ended where a server removed the
        matched stop (``<|call|>`` or ``<|return|>``): an open message is
        complete, and an open call is a call. Otherwise an open call was cut
        off and is never run.
        """
        delta = HarmonyV1Delta()
        if self._text_buffer and self._state != _DONE:
            pending, self._text_buffer = self._text_buffer, ""
            self._text(pending, delta)
        # Short text that only looked like a recipient: content. A header
        # after an explicit <|start|> is structure and stays hidden.
        self._unframed_header_to_body()
        if self._state == _BODY:
            if self._is_call() and stop_stripped:
                self._close_body(delta)
                self.finish_reason = "tool_calls"
            elif self._is_call():
                # Cut inside a call: never run a truncated call.
                self._state = _DONE
            else:
                self._stream_body(delta, final=True)
                if stop_stripped:
                    self.finish_reason = "tool_calls" if self.tool_calls else "stop"
        if self.finish_reason is None:
            self.finish_reason = "length"
        self._state = _DONE
        return delta

    def message(self) -> Message:
        """The reply as an OpenAI-shaped :class:`Message`: text ``content``
        and, when the reply reasoned, ``reasoning_content``."""
        message: Message = {"role": "assistant", "content": self.content}
        if self.reasoning_content:
            message["reasoning_content"] = self.reasoning_content
        if self.tool_calls:
            message["tool_calls"] = list(self.tool_calls)
        if self.unparsed_tool_calls:
            message["unparsed_tool_calls"] = list(self.unparsed_tool_calls)
        return message


_TEXT_MARKERS = tuple(sorted((*HARMONY_V1_MARKERS, END_OF_TEXT), key=len, reverse=True))


def _parse_call(name: str, raw: str) -> ToolCall | UnparsedToolCall:
    """A call body: one JSON object, kept as the model wrote it (key order)."""
    if not name:
        return UnparsedToolCall(raw_text=raw, error="Missing function name")
    try:
        value = json.loads(raw)
    except ValueError as exc:
        return UnparsedToolCall(
            raw_text=raw, error=f"harmony-v1 call is not valid JSON: {exc}"
        )
    if not isinstance(value, dict):
        return UnparsedToolCall(
            raw_text=raw, error="harmony-v1 call arguments must be a JSON object"
        )
    return ToolCall(
        type="function",
        id=None,
        function=ToolCallFunction(name=name, arguments=raw.strip()),
    )


__all__ = [
    "FinishReason",
    "DEFAULT_REASONING_EFFORT",
    "HARMONY_V1_FIRST_IDS",
    "HARMONY_V1_LAYOUTS",
    "HARMONY_V1_MARKERS",
    "HARMONY_V1_TOKENS",
    "HarmonyV1Delta",
    "HarmonyV1Renderer",
    "HarmonyV1StreamParser",
    "developer_tools_text",
    "harmony_v1_token_ids",
    "is_harmony_v1_tokenizer",
    "json_schema_to_typescript",
    "normalize_reasoning_effort",
    "system_text",
]
