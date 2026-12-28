"""Mistral 5 / NemoChonk (`tekken.json` n4-v6 / v15) tokenizer and chat renderer.

Implements Mistral's InstructTokenizerV15 wire protocol and Tekken byte-level
BPE tokenizer directly on top of ``tiktoken`` (no ``mistral-common`` runtime
dependency), with exact token-ID parity against ``mistral-common`` 2.0.0rc1 on
``mistralai/NemoChonk-Flash-422B-A24B-Preview``:

- Special / control tokens occupy IDs ``0..num_special_tokens - 1`` (0..999);
  regular BPE tokens are shifted by ``+num_special_tokens`` (1000..262143).
- Ordinary text encoding (``encode_ordinary``) NEVER matches control-token
  spellings inside message text, preventing prompt-structure spoofing.
- Conversation structure:

  ```text
  <s>[SYSTEM_PROMPT]...[/SYSTEM_PROMPT]
  [AVAILABLE_TOOLS][...][/AVAILABLE_TOOLS]
  [MODEL_SETTINGS]{"reasoning_effort": "high"}[/MODEL_SETTINGS]
  [INST]...[/INST]
  [THINK]...[/THINK]...
  [TOOL_CALLS]fn[ARGS]{...}</s>
  [TOOL_RESULTS]...[/TOOL_RESULTS]
  ```

- Multimodal Pixtral images use ``[IMG]`` (10), ``[IMG_BREAK]`` (12), and
  ``[IMG_END]`` (13) with ``patch_size=14``, ``spatial_merge_size=2``, and
  ``max_image_size=1540``. Inference prompts carry one unexpanded ``[IMG]``
  placeholder per image; training examples emit an :class:`ImageChunk` whose
  ``expected_tokens`` equals ``(width_tokens + 1) * height_tokens`` and whose
  flat ``input_ids`` contain the exact expanded ``[IMG]``/``[IMG_BREAK]``/
  ``[IMG_END]`` sequence.
"""

from __future__ import annotations

import base64
import json
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from itertools import groupby
from pathlib import Path
from typing import Any, Literal, cast

import tiktoken

from river_client.images import Image
from river_client.renderers.base import (
    ContentPart,
    EncodedTextChunk,
    ImageChunk,
    ImageFormat,
    ImagePart,
    Message,
    ModelInputChunk,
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
    _truncate_chunks_to_length,
    append_visible_text,
    image_part,
    image_part_size,
    rejected_call_text,
)
from river_client.renderers.tool_arguments import (
    find_outside_json_strings,
    standard_json,
)

# ─── Canonical Tekken v15 (n4-v6) special tokens ─────────────────────────

UNK = "<unk>"
BOS = "<s>"
EOS = "</s>"
INST_OPEN = "[INST]"
INST_CLOSE = "[/INST]"
TOOLS_OPEN = "[AVAILABLE_TOOLS]"
TOOLS_CLOSE = "[/AVAILABLE_TOOLS]"
TOOL_RESULTS_OPEN = "[TOOL_RESULTS]"
TOOL_RESULTS_CLOSE = "[/TOOL_RESULTS]"
TOOL_CALLS = "[TOOL_CALLS]"
IMG = "[IMG]"
PAD = "<pad>"
IMG_BREAK = "[IMG_BREAK]"
IMG_END = "[IMG_END]"
SYSTEM_OPEN = "[SYSTEM_PROMPT]"
SYSTEM_CLOSE = "[/SYSTEM_PROMPT]"
TOOL_CONTENT = "[TOOL_CONTENT]"
ARGS = "[ARGS]"
CALL_ID = "[CALL_ID]"
THINK_OPEN = "[THINK]"
THINK_CLOSE = "[/THINK]"
MODEL_SETTINGS_OPEN = "[MODEL_SETTINGS]"
MODEL_SETTINGS_CLOSE = "[/MODEL_SETTINGS]"

DEFAULT_SPECIAL_TOKEN_IDS: dict[str, int] = {
    UNK: 0,
    BOS: 1,
    EOS: 2,
    INST_OPEN: 3,
    INST_CLOSE: 4,
    TOOLS_OPEN: 5,
    TOOLS_CLOSE: 6,
    TOOL_RESULTS_OPEN: 7,
    TOOL_RESULTS_CLOSE: 8,
    TOOL_CALLS: 9,
    IMG: 10,
    PAD: 11,
    IMG_BREAK: 12,
    IMG_END: 13,
    SYSTEM_OPEN: 17,
    SYSTEM_CLOSE: 18,
    TOOL_CONTENT: 19,
    ARGS: 32,
    CALL_ID: 33,
    THINK_OPEN: 34,
    THINK_CLOSE: 35,
    MODEL_SETTINGS_OPEN: 36,
    MODEL_SETTINGS_CLOSE: 37,
}

# ─── Pixtral vision geometry constants ───────────────────────────────────

PIXTRAL_PATCH_SIZE = 14
PIXTRAL_SPATIAL_MERGE_SIZE = 2
PIXTRAL_MAX_IMAGE_SIZE = 1540
PIXTRAL_IMAGE_TOKEN_ID = 10
PIXTRAL_IMAGE_BREAK_TOKEN_ID = 12
PIXTRAL_IMAGE_END_TOKEN_ID = 13

SUPPORTED_REASONING_EFFORTS: tuple[Literal["low", "high", "max"], ...] = (
    "low",
    "high",
    "max",
)
DEFAULT_REASONING_EFFORT: Literal["high"] = "high"


# ─── Pixtral image token math ────────────────────────────────────────────


def pixtral_image_grid(
    height: int,
    width: int,
    *,
    patch_size: int = PIXTRAL_PATCH_SIZE,
    spatial_merge_size: int = PIXTRAL_SPATIAL_MERGE_SIZE,
    max_image_size: int = PIXTRAL_MAX_IMAGE_SIZE,
) -> tuple[int, int]:
    """Return ``(height_tokens, width_tokens)`` for Pixtral image resizing.

    Exact port of ``mistral_common.tokens.tokenizers.image.ImageEncoder._image_to_num_tokens``.
    """
    if height <= 0 or width <= 0:
        raise ValueError(f"height/width must be positive (got {height}x{width})")
    if patch_size <= 0 or spatial_merge_size <= 0 or max_image_size <= 0:
        raise ValueError(
            "patch_size, spatial_merge_size, and max_image_size must be positive"
        )
    ratio = max(height / max_image_size, width / max_image_size)
    if ratio > 1.0:
        width = max(round(width / ratio), 1)
        height = max(round(height / ratio), 1)
    stride = patch_size * spatial_merge_size
    width_tokens = (width - 1) // stride + 1
    height_tokens = (height - 1) // stride + 1
    return height_tokens, width_tokens


def pixtral_image_token_count(
    height: int,
    width: int,
    *,
    patch_size: int = PIXTRAL_PATCH_SIZE,
    spatial_merge_size: int = PIXTRAL_SPATIAL_MERGE_SIZE,
    max_image_size: int = PIXTRAL_MAX_IMAGE_SIZE,
) -> int:
    """Total expanded token count for one Pixtral image: ``(width_tokens + 1) * height_tokens``.

    Includes ``width_tokens * height_tokens`` ``[IMG]`` patch slots,
    ``height_tokens - 1`` ``[IMG_BREAK]`` row breaks, and one final ``[IMG_END]``.
    """
    height_tokens, width_tokens = pixtral_image_grid(
        height,
        width,
        patch_size=patch_size,
        spatial_merge_size=spatial_merge_size,
        max_image_size=max_image_size,
    )
    return (width_tokens + 1) * height_tokens


def pixtral_image_token_ids(
    height: int,
    width: int,
    *,
    patch_size: int = PIXTRAL_PATCH_SIZE,
    spatial_merge_size: int = PIXTRAL_SPATIAL_MERGE_SIZE,
    max_image_size: int = PIXTRAL_MAX_IMAGE_SIZE,
    image_token_id: int = PIXTRAL_IMAGE_TOKEN_ID,
    image_break_token_id: int = PIXTRAL_IMAGE_BREAK_TOKEN_ID,
    image_end_token_id: int = PIXTRAL_IMAGE_END_TOKEN_ID,
) -> list[int]:
    """Exact expanded Pixtral token-ID sequence (``[IMG]``, ``[IMG_BREAK]``, ``[IMG_END]``)."""
    height_tokens, width_tokens = pixtral_image_grid(
        height,
        width,
        patch_size=patch_size,
        spatial_merge_size=spatial_merge_size,
        max_image_size=max_image_size,
    )
    tokens = ([image_token_id] * width_tokens + [image_break_token_id]) * height_tokens
    tokens[-1] = image_end_token_id
    return tokens


# ─── Tekken (`tekken.json`) tokenizer ────────────────────────────────────


@dataclass(frozen=True)
class TekkenImageConfig:
    image_patch_size: int = PIXTRAL_PATCH_SIZE
    max_image_size: int = PIXTRAL_MAX_IMAGE_SIZE
    spatial_merge_size: int = PIXTRAL_SPATIAL_MERGE_SIZE


class TekkenTokenizer:
    """Pure-Python Mistral Tekken (``tekken.json``) tokenizer backed by ``tiktoken``.

    Mirrors ``mistral_common.tokens.tokenizers.tekken.Tekkenizer`` without
    requiring ``mistral-common`` as a runtime dependency. Special tokens occupy
    ``0..num_special_tokens - 1`` and ordinary BPE tokens are shifted by
    ``+num_special_tokens``.
    """

    is_tekken: bool = True

    def __init__(
        self,
        *,
        vocab: Sequence[Mapping[str, Any]],
        special_tokens: Sequence[Mapping[str, Any]],
        pattern: str,
        vocab_size: int,
        num_special_tokens: int,
        version: str = "v15",
        name: str = "tekken",
        name_or_path: str | None = None,
        image_config: TekkenImageConfig | None = None,
        model_settings_builder: Mapping[str, Any] | None = None,
    ) -> None:
        if vocab_size < num_special_tokens:
            raise ValueError(
                f"vocab_size ({vocab_size}) < num_special_tokens ({num_special_tokens})"
            )
        inner_vocab_size = vocab_size - num_special_tokens
        if inner_vocab_size > len(vocab):
            raise ValueError(
                f"vocab has {len(vocab)} entries but needs {inner_vocab_size} "
                f"(vocab_size={vocab_size}, num_special_tokens={num_special_tokens})"
            )

        specials: list[dict[str, Any]] = [
            {
                "rank": int(item["rank"]),
                "token_str": str(item["token_str"]),
                "is_control": bool(item.get("is_control", True)),
            }
            for item in special_tokens
        ]
        if len(specials) > num_special_tokens:
            raise ValueError(
                f"special_tokens length ({len(specials)}) exceeds "
                f"num_special_tokens ({num_special_tokens})"
            )
        for rank in range(len(specials), num_special_tokens):
            specials.append(
                {
                    "rank": rank,
                    "token_str": f"<SPECIAL_{rank}>",
                    "is_control": True,
                }
            )
        if any(item["rank"] != idx for idx, item in enumerate(specials)):
            raise ValueError("Tekken special_tokens ranks must be contiguous 0..N-1")
        if len({item["token_str"] for item in specials}) != len(specials):
            raise ValueError("Tekken special_tokens must have unique token_str entries")

        mergeable_ranks: dict[bytes, int] = {}
        for idx in range(inner_vocab_size):
            entry = vocab[idx]
            rank = int(entry["rank"])
            if rank != idx:
                raise ValueError(
                    f"Tekken vocab rank mismatch at index {idx}: got {rank}"
                )
            token_bytes = base64.b64decode(entry["token_bytes"])
            if token_bytes in mergeable_ranks:
                raise ValueError(f"Duplicate Tekken vocab bytes at rank {rank}")
            mergeable_ranks[token_bytes] = rank

        self._encoding = tiktoken.Encoding(
            name=name,
            pat_str=pattern,
            mergeable_ranks=mergeable_ranks,
            special_tokens={},
        )
        self._mergeable_ranks = mergeable_ranks
        self._vocab_size = vocab_size
        self._num_special_tokens = num_special_tokens
        self._special_tokens = specials
        self._special_to_id: dict[str, int] = {
            item["token_str"]: item["rank"] for item in specials
        }
        self._id_to_special: dict[int, str] = {
            item["rank"]: item["token_str"] for item in specials
        }
        self.version = version
        self.name_or_path = name_or_path or name
        self.image_config = image_config
        self.model_settings_builder = (
            dict(model_settings_builder) if model_settings_builder is not None else None
        )

        self.unk_token = UNK
        self.bos_token = BOS
        self.eos_token = EOS
        self.pad_token = PAD
        self.unk_token_id = self._special_to_id.get(UNK, 0)
        self.bos_token_id = self._special_to_id.get(BOS, 1)
        self.eos_token_id = self._special_to_id.get(EOS, 2)
        self.pad_token_id = self._special_to_id.get(PAD, 11)

    @classmethod
    def from_file(
        cls,
        path: str | Path,
        *,
        name_or_path: str | None = None,
    ) -> TekkenTokenizer:
        file_path = Path(path)
        data = json.loads(file_path.read_text(encoding="utf-8"))
        config = data["config"]
        image_raw = data.get("image")
        image_config = (
            TekkenImageConfig(
                image_patch_size=int(image_raw["image_patch_size"]),
                max_image_size=int(image_raw["max_image_size"]),
                spatial_merge_size=int(image_raw.get("spatial_merge_size", 1)),
            )
            if isinstance(image_raw, Mapping)
            else None
        )
        return cls(
            vocab=data["vocab"],
            special_tokens=data.get("special_tokens") or [],
            pattern=str(config["pattern"]),
            vocab_size=int(config["default_vocab_size"]),
            num_special_tokens=int(config["default_num_special_tokens"]),
            version=str(config.get("version", "")),
            name=file_path.stem,
            name_or_path=name_or_path or str(file_path),
            image_config=image_config,
            model_settings_builder=data.get("model_settings_builder"),
        )

    @property
    def vocab_size(self) -> int:
        return self._vocab_size

    @property
    def num_special_tokens(self) -> int:
        return self._num_special_tokens

    @property
    def all_special_ids(self) -> list[int]:
        return list(range(self._num_special_tokens))

    @property
    def all_special_tokens(self) -> list[str]:
        return [item["token_str"] for item in self._special_tokens]

    def __len__(self) -> int:
        return self._vocab_size

    def is_special_token(self, token_id: int) -> bool:
        return 0 <= token_id < self._num_special_tokens

    def _encode_ordinary(self, text: str) -> list[int]:
        try:
            return self._encoding.encode_ordinary(text)
        except BaseException as exc:
            if (type(exc).__module__, type(exc).__name__) != (
                "pyo3_runtime",
                "PanicException",
            ):
                raise
            raise ValueError(f"Regex error while tokenizing: {exc}") from exc

    def encode(self, text: str, add_special_tokens: bool = True) -> list[int]:
        """Encode ordinary text into Tekken token IDs (never matches control tokens)."""
        n_special = self._num_special_tokens
        ids = [tok + n_special for tok in self._encode_ordinary(text)]
        if add_special_tokens:
            ids.insert(0, self.bos_token_id)
        return ids

    def decode(
        self,
        token_ids: Sequence[int] | int,
        skip_special_tokens: bool = False,
    ) -> str:
        ids = [token_ids] if isinstance(token_ids, int) else list(token_ids)
        if not ids:
            return ""
        n_special = self._num_special_tokens
        out: list[str] = []
        for is_special, group in groupby(ids, lambda tid: tid < n_special):
            group_list = list(group)
            if is_special:
                min_id = min(group_list)
                if min_id < 0:
                    raise ValueError(
                        f"Token ID must be in [0, {self._vocab_size}), got {min_id}"
                    )
                if not skip_special_tokens:
                    out.extend(self._id_to_special[tid] for tid in group_list)
            else:
                max_id = max(group_list)
                if max_id >= self._vocab_size:
                    raise ValueError(
                        f"Token ID must be in [0, {self._vocab_size}), got {max_id}"
                    )
                out.append(
                    self._encoding.decode([tid - n_special for tid in group_list])
                )
        return "".join(out)

    def batch_decode(
        self,
        sequences: Sequence[Sequence[int]],
        skip_special_tokens: bool = False,
    ) -> list[str]:
        return [
            self.decode(seq, skip_special_tokens=skip_special_tokens)
            for seq in sequences
        ]

    def convert_tokens_to_ids(
        self, tokens: str | Sequence[str]
    ) -> int | None | list[int | None]:
        if isinstance(tokens, str):
            special_id = self._special_to_id.get(tokens)
            if special_id is not None:
                return special_id
            rank = self._mergeable_ranks.get(tokens.encode("utf-8"))
            return None if rank is None else rank + self._num_special_tokens
        return [cast("int | None", self.convert_tokens_to_ids(tok)) for tok in tokens]

    def id_to_piece(self, token_id: int) -> str:
        if token_id < 0 or token_id >= self._vocab_size:
            raise ValueError(
                f"Token ID must be in [0, {self._vocab_size}), got {token_id}"
            )
        if token_id < self._num_special_tokens:
            return self._id_to_special[token_id]
        raw = self._encoding.decode_single_token_bytes(
            token_id - self._num_special_tokens
        )
        return raw.decode("utf-8", errors="replace")

    def convert_ids_to_tokens(
        self,
        ids: Sequence[int] | int,
        skip_special_tokens: bool = False,
    ) -> str | list[str]:
        if isinstance(ids, int):
            return self.id_to_piece(ids)
        return [
            self.id_to_piece(tid)
            for tid in ids
            if not (skip_special_tokens and self.is_special_token(tid))
        ]

    def __call__(
        self,
        text: str | Sequence[str],
        *,
        add_special_tokens: bool = True,
    ) -> dict[str, Any]:
        if isinstance(text, str):
            ids = self.encode(text, add_special_tokens=add_special_tokens)
            return {"input_ids": ids, "attention_mask": [1] * len(ids)}
        encoded = [
            self.encode(item, add_special_tokens=add_special_tokens) for item in text
        ]
        return {
            "input_ids": encoded,
            "attention_mask": [[1] * len(seq) for seq in encoded],
        }


# ─── Piece representation & chunk builder ────────────────────────────────


@dataclass(frozen=True)
class _Piece:
    """One rendered element: either a control token, ordinary text, or an image."""

    kind: Literal["control", "text", "image"]
    text: str = ""
    image_part: ImagePart | None = None


class _PixtralChunkBuilder:
    """Stream text token IDs and Pixtral image chunks into a ``TrainingExample``.

    Unlike :class:`_ChunkBuilder`, Pixtral images expand into a structured
    ``[IMG]`` / ``[IMG_BREAK]`` / ``[IMG_END]`` token grid rather than a uniform
    run of a single placeholder ID. ``flat_ids`` preserves that exact token grid
    while ``chunks`` emits one :class:`ImageChunk` per image with
    ``expected_tokens == len(expanded_ids)``.
    """

    def __init__(self) -> None:
        self.chunks: list[ModelInputChunk] = []
        self.weights: list[float] = []
        self.flat_ids: list[int] = []
        self._buf_ids: list[int] = []
        self._buf_weights: list[float] = []

    def add_text(self, tokens: list[int], weight: float) -> None:
        if not tokens:
            return
        self._buf_ids.extend(tokens)
        self._buf_weights.extend([weight] * len(tokens))

    def _flush(self) -> None:
        if self._buf_ids:
            self.chunks.append(
                EncodedTextChunk(type="text", tokens=list(self._buf_ids))
            )
            self.weights.extend(self._buf_weights)
            self.flat_ids.extend(self._buf_ids)
            self._buf_ids = []
            self._buf_weights = []

    def add_image(
        self,
        *,
        data: Image,
        format: str,
        expanded_ids: list[int],
    ) -> None:
        self._flush()
        expected = len(expanded_ids)
        self.chunks.append(
            ImageChunk(
                type="image",
                data=data,
                format=cast("ImageFormat", format),
                expected_tokens=expected,
            )
        )
        self.weights.extend([0.0] * expected)
        self.flat_ids.extend(expanded_ids)

    def finish(self) -> None:
        self._flush()


# ─── Tool / content helpers ──────────────────────────────────────────────


def _normalize_tools(tools: Sequence[Any]) -> list[dict[str, Any]]:
    """Normalize flat ``ToolSpec`` or OpenAI tool dicts to Mistral v15 schema."""
    normalized: list[dict[str, Any]] = []
    for tool in tools:
        if not isinstance(tool, Mapping):
            raise TypeError(f"Unsupported tool spec: {tool!r}")
        if "function" in tool and isinstance(tool["function"], Mapping):
            fn_raw = dict(tool["function"])
        else:
            fn_raw = dict(tool)
        fn_raw.pop("strict", None)
        if "name" not in fn_raw or not isinstance(fn_raw["name"], str):
            raise ValueError(f"Tool specification must include string 'name': {tool!r}")
        fn: dict[str, Any] = {"name": fn_raw["name"]}
        if "description" in fn_raw and fn_raw["description"] is not None:
            fn["description"] = fn_raw["description"]
        else:
            fn["description"] = ""
        if "parameters" in fn_raw and fn_raw["parameters"] is not None:
            fn["parameters"] = fn_raw["parameters"]
        else:
            fn["parameters"] = {}
        normalized.append({"type": "function", "function": fn})
    return normalized


def _parse_json_content(raw: Any) -> Any:
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except (ValueError, RecursionError):
            return raw
    return raw


def _maybe_put_image_first(parts: Sequence[ContentPart]) -> list[ContentPart]:
    """Mirror ``InstructTokenizerV3._maybe_put_image_first`` (``force_img_first=True``).

    When a multimodal content list consists solely of text parts followed by one
    trailing image part, Mistral's instruct tokenizer moves that image first.
    """
    if (
        len(parts) >= 2
        and parts[-1].get("type") == "image"
        and all(part.get("type") == "text" for part in parts[:-1])
    ):
        return [parts[-1], *parts[:-1]]
    return list(parts)


def _content_pieces(
    content: Any,
    *,
    allow_images: bool,
    allow_thinking: bool,
    role: str,
) -> tuple[list[_Piece], list[str]]:
    """Extract rendered pieces and inline thinking strings from ``message['content']``."""
    if content is None:
        return [], []
    if isinstance(content, str):
        return ([_Piece("text", text=content)] if content else []), []
    if not isinstance(content, list):
        raise TypeError(
            f"Unsupported content type {type(content).__name__} in {role!r} message"
        )
    parts: list[Any] = content
    if allow_images and all(isinstance(p, dict) for p in parts):
        parts = _maybe_put_image_first(parts)
    pieces: list[_Piece] = []
    thoughts: list[str] = []
    for part in parts:
        if isinstance(part, str):
            if part:
                pieces.append(_Piece("text", text=part))
            continue
        if not isinstance(part, dict):
            raise TypeError(
                f"Unsupported content part {type(part).__name__} in {role!r} message"
            )
        kind = part.get("type")
        if kind == "text":
            text = part.get("text")
            if text is None:
                continue
            if not isinstance(text, str):
                raise ValueError(
                    f"TextPart.text must be a string, got {type(text).__name__}"
                )
            if text:
                pieces.append(_Piece("text", text=text))
        elif kind == "image":
            if not allow_images:
                raise ValueError(
                    f"Mistral5Renderer does not support image parts in {role!r} messages"
                )
            pieces.append(_Piece("image", image_part=cast("ImagePart", part)))
        elif kind == "thinking":
            if not allow_thinking:
                raise ValueError(
                    f"Mistral5Renderer does not support thinking parts in {role!r} messages"
                )
            thinking = part.get("thinking", "")
            if not isinstance(thinking, str):
                raise ValueError(
                    f"ThinkingPart.thinking must be a string, got {type(thinking).__name__}"
                )
            thoughts.append(thinking)
        else:
            raise ValueError(
                f"Mistral5Renderer does not support {kind!r} content in {role!r} messages"
            )
    return pieces, thoughts


# ─── Response parsing (text and token-ID) ────────────────────────────────


def _parse_single_tool_call_text(
    text: str,
    start: int,
) -> tuple[int, ToolCall | UnparsedToolCall]:
    """Parse one ``[TOOL_CALLS]name([CALL_ID]id)?[ARGS]{...}`` block starting at ``start``."""
    body_start = start + len(TOOL_CALLS)
    next_call = text.find(TOOL_CALLS, body_start)
    header_limit = len(text) if next_call == -1 else next_call
    args_pos = text.find(ARGS, body_start, header_limit)
    if args_pos == -1:
        end = header_limit
        return end, UnparsedToolCall(
            raw_text=text[start:end],
            error="Mistral tool call missing [ARGS] marker",
        )

    header = text[body_start:args_pos]
    call_id_pos = header.find(CALL_ID)
    if call_id_pos != -1:
        name = header[:call_id_pos]
        call_id: str | None = header[call_id_pos + len(CALL_ID) :]
    else:
        name = header
        call_id = None

    args_start = args_pos + len(ARGS)
    next_marker_pos, _ = find_outside_json_strings(
        text, (TOOL_CALLS, ARGS, CALL_ID, THINK_OPEN, THINK_CLOSE), args_start
    )
    end = next_marker_pos
    raw_args = text[args_start:end].strip()

    if not name.strip():
        return end, UnparsedToolCall(
            raw_text=text[start:end],
            error="Mistral tool call has empty function name",
        )
    if not raw_args:
        return end, UnparsedToolCall(
            raw_text=text[start:end],
            error="Mistral tool call has empty arguments",
        )
    try:
        parsed_args = standard_json(raw_args)
    except ValueError as exc:
        return end, UnparsedToolCall(
            raw_text=text[start:end],
            error=f"Mistral tool call arguments are not valid JSON: {exc}",
        )
    if not isinstance(parsed_args, dict):
        return end, UnparsedToolCall(
            raw_text=text[start:end],
            error="Mistral tool call arguments must be a JSON object",
        )

    call = ToolCall(
        type="function",
        id=call_id,
        function=ToolCallFunction(
            name=name,
            arguments=json.dumps(parsed_args, ensure_ascii=False),
        ),
    )
    return end, call


def parse_mistral5_content_blocks(
    text: str,
) -> tuple[list[ContentPart], list[ToolCall | UnparsedToolCall]] | None:
    """Parse Mistral 5 decoded assistant text into content parts and tool calls.

    Returns ``None`` when no structural markers (``[THINK]``, ``[/THINK]``,
    ``[TOOL_CALLS]``) appear in ``text``.
    """
    if THINK_OPEN not in text and THINK_CLOSE not in text and TOOL_CALLS not in text:
        return None

    parts: list[ContentPart] = []
    calls: list[ToolCall | UnparsedToolCall] = []
    pos = 0
    in_thinking = False
    n = len(text)

    while pos < n:
        if in_thinking:
            next_close = text.find(THINK_CLOSE, pos)
            next_open = text.find(THINK_OPEN, pos)
            next_tool = text.find(TOOL_CALLS, pos)
            candidates = [
                (idx, marker)
                for idx, marker in (
                    (next_close, THINK_CLOSE),
                    (next_open, THINK_OPEN),
                    (next_tool, TOOL_CALLS),
                )
                if idx != -1
            ]
            if not candidates:
                parts.append(ThinkingPart(type="thinking", thinking=text[pos:]))
                pos = n
                break
            idx, marker = min(candidates, key=lambda pair: pair[0])
            if marker == THINK_OPEN:
                # Absorb duplicate [THINK] inside reasoning.
                chunk = text[pos:idx]
                if chunk:
                    parts.append(ThinkingPart(type="thinking", thinking=chunk))
                pos = idx + len(THINK_OPEN)
                continue
            if marker == THINK_CLOSE:
                parts.append(ThinkingPart(type="thinking", thinking=text[pos:idx]))
                pos = idx + len(THINK_CLOSE)
                in_thinking = False
                continue
            # [TOOL_CALLS] implicitly ends reasoning (matches vllm/parser/mistral.py).
            if idx > pos:
                parts.append(ThinkingPart(type="thinking", thinking=text[pos:idx]))
            in_thinking = False
            pos = idx
            continue

        # CONTENT state
        next_open = text.find(THINK_OPEN, pos)
        next_close = text.find(THINK_CLOSE, pos)
        next_tool = text.find(TOOL_CALLS, pos)
        candidates = [
            (idx, marker)
            for idx, marker in (
                (next_open, THINK_OPEN),
                (next_close, THINK_CLOSE),
                (next_tool, TOOL_CALLS),
            )
            if idx != -1
        ]
        if not candidates:
            append_visible_text(parts, text[pos:])
            break
        idx, marker = min(candidates, key=lambda pair: pair[0])
        if idx > pos:
            append_visible_text(parts, text[pos:idx])
        if marker == THINK_OPEN:
            in_thinking = True
            pos = idx + len(THINK_OPEN)
        elif marker == THINK_CLOSE:
            # Absorb stray [/THINK] outside reasoning.
            pos = idx + len(THINK_CLOSE)
        else:
            # Parse tool calls starting at idx.
            end, parsed_call = _parse_single_tool_call_text(text, idx)
            calls.append(parsed_call)
            pos = end
            # Skip inter-call whitespace only when another tool call follows.
            ws_end = pos
            while ws_end < n and text[ws_end].isspace():
                ws_end += 1
            if ws_end < n and text.startswith(TOOL_CALLS, ws_end):
                pos = ws_end

    # Merge adjacent ThinkingParts produced by duplicate [THINK] absorption.
    merged: list[ContentPart] = []
    for part in parts:
        if merged and merged[-1]["type"] == "thinking" and part["type"] == "thinking":
            merged[-1] = ThinkingPart(
                type="thinking",
                thinking=merged[-1]["thinking"] + part["thinking"],
            )
        else:
            merged.append(part)
    return merged, calls


# ─── Mistral5Renderer ────────────────────────────────────────────────────


def order_mistral5_tool_results(
    prev_assistant: Message | None,
    tool_run: Sequence[Message],
) -> list[Message]:
    """Order consecutive tool results to match the preceding assistant's calls.

    Mistral 5 / InstructTokenizerV15 omits call IDs on the wire: each
    ``[TOOL_RESULTS]...[/TOOL_RESULTS]`` block is associated positionally with
    the preceding assistant's ``[TOOL_CALLS]`` sequence. Reorder results by
    ``tool_call_id`` when present, and reject ambiguous or mismatched histories
    instead of silently reversing call-to-result associations.
    """
    run = list(tool_run)
    if not run:
        return run

    raw_result_ids = [m.get("tool_call_id") for m in run]
    has_any_id = any(isinstance(cid, str) and bool(cid) for cid in raw_result_ids)
    has_missing_id = any(
        not (isinstance(cid, str) and bool(cid)) for cid in raw_result_ids
    )

    calls: list[Any] = []
    if prev_assistant is not None and prev_assistant.get("role") == "assistant":
        if prev_assistant.get("unparsed_tool_calls"):
            raise ValueError(
                "Cannot positionally align Mistral 5 tool results after an "
                "assistant turn containing unparsed_tool_calls; malformed "
                "calls occupy wire slots in the preserved token prefix."
            )
        calls = list(prev_assistant.get("tool_calls") or [])

    if has_any_id:
        if has_missing_id:
            raise ValueError(
                "Mistral 5 parallel tool results cannot mix tool_call_id and "
                "missing tool_call_id within the same turn."
            )
        result_ids = [str(cid) for cid in raw_result_ids]
        if len(set(result_ids)) != len(result_ids):
            raise ValueError(
                f"Duplicate tool_call_id in Mistral 5 tool results: {result_ids!r}"
            )
        if not calls:
            raise ValueError(
                "Mistral 5 tool results carry tool_call_id without a preceding "
                "assistant message containing tool_calls."
            )
        call_ids = [c.get("id") if isinstance(c, Mapping) else None for c in calls]
        if any(not (isinstance(cid, str) and bool(cid)) for cid in call_ids):
            raise ValueError(
                "Preceding assistant tool_calls must all carry non-empty 'id' "
                "when tool results carry tool_call_id."
            )
        call_id_strs = [str(cid) for cid in call_ids]
        if len(set(call_id_strs)) != len(call_id_strs):
            raise ValueError(
                f"Duplicate id in preceding assistant tool_calls: {call_id_strs!r}"
            )
        if len(run) != len(calls):
            raise ValueError(
                f"Mistral 5 tool result count ({len(run)}) does not match "
                f"preceding assistant tool_calls count ({len(calls)}); positional "
                "wire encoding requires every call in the turn to have a result."
            )
        call_pos = {cid: idx for idx, cid in enumerate(call_id_strs)}
        unknown = [cid for cid in result_ids if cid not in call_pos]
        if unknown:
            raise ValueError(
                f"Mistral 5 tool result references unknown tool_call_id {unknown!r}; "
                f"expected one of {call_id_strs!r}."
            )
        return [
            msg
            for _, msg in sorted(
                zip(result_ids, run, strict=True),
                key=lambda item: call_pos[item[0]],
            )
        ]

    if calls:
        if len(run) != len(calls):
            raise ValueError(
                f"Mistral 5 tool result count ({len(run)}) does not match "
                f"preceding assistant tool_calls count ({len(calls)})."
            )
        raw_names = [m.get("name") for m in run]
        if any(isinstance(name, str) and bool(name) for name in raw_names):
            if any(not (isinstance(name, str) and bool(name)) for name in raw_names):
                raise ValueError(
                    "Mistral 5 parallel tool results cannot mix named and "
                    "unnamed entries without tool_call_id."
                )
            call_names = [
                str((c.get("function") or {}).get("name", ""))
                if isinstance(c, Mapping)
                else ""
                for c in calls
            ]
            result_names = [str(name) for name in raw_names]
            if result_names != call_names:
                if len(set(call_names)) == len(call_names) and set(result_names) == set(
                    call_names
                ):
                    pos = {name: idx for idx, name in enumerate(call_names)}
                    return [
                        msg
                        for _, msg in sorted(
                            zip(result_names, run, strict=True),
                            key=lambda item: pos[item[0]],
                        )
                    ]
                raise ValueError(
                    f"Ambiguous Mistral 5 tool result names {result_names!r} "
                    f"for assistant calls {call_names!r}; supply tool_call_id."
                )
    return run


def _normalize_tool_result_order(messages: Sequence[Message]) -> list[Message]:
    """Align every consecutive tool-result run to its preceding assistant calls."""
    normalized: list[Message] = []
    idx = 0
    n = len(messages)
    while idx < n:
        if messages[idx].get("role") in ("tool", "function"):
            end = idx
            while end < n and messages[end].get("role") in ("tool", "function"):
                end += 1
            prev = normalized[-1] if normalized else None
            normalized.extend(order_mistral5_tool_results(prev, messages[idx:end]))
            idx = end
        else:
            normalized.append(messages[idx])
            idx += 1
    return normalized


class Mistral5Renderer(Renderer):
    """Chat, reasoning, tool, and Pixtral vision renderer for Mistral 5 / NemoChonk.

    Args:
        tokenizer: A :class:`TekkenTokenizer` (or compatible tokenizer exposing
            ``encode`` / ``decode`` / ``convert_tokens_to_ids``).
        reasoning_effort: One of ``"low"``, ``"high"`` (default), or ``"max"``.
            Rendered in ``[MODEL_SETTINGS]{"reasoning_effort": ...}[/MODEL_SETTINGS]``
            immediately before the first user message.
        strip_thinking_from_history: Drop reasoning from assistant turns before
            the last user message. Defaults to ``False`` to match
            ``InstructTokenizerV15``.
        patch_size: Pixtral vision patch size (default from tokenizer or ``14``).
        spatial_merge_size: Pixtral spatial merge factor (default from tokenizer
            or ``2``).
        max_image_size: Pixtral max side length in pixels (default from tokenizer
            or ``1540``).
    """

    def __init__(
        self,
        tokenizer: Tokenizer,
        *,
        reasoning_effort: str = DEFAULT_REASONING_EFFORT,
        strip_thinking_from_history: bool = False,
        patch_size: int | None = None,
        spatial_merge_size: int | None = None,
        max_image_size: int | None = None,
    ) -> None:
        super().__init__(tokenizer)
        if reasoning_effort not in SUPPORTED_REASONING_EFFORTS:
            raise ValueError(
                f"Unsupported reasoning_effort: {reasoning_effort!r}. "
                f"Expected one of {SUPPORTED_REASONING_EFFORTS}."
            )
        self.reasoning_effort = reasoning_effort
        self.strip_thinking_from_history = strip_thinking_from_history

        img_cfg = getattr(tokenizer, "image_config", None)
        self.patch_size = (
            patch_size
            if patch_size is not None
            else getattr(img_cfg, "image_patch_size", PIXTRAL_PATCH_SIZE)
        )
        self.spatial_merge_size = (
            spatial_merge_size
            if spatial_merge_size is not None
            else getattr(img_cfg, "spatial_merge_size", PIXTRAL_SPATIAL_MERGE_SIZE)
        )
        self.max_image_size = (
            max_image_size
            if max_image_size is not None
            else getattr(img_cfg, "max_image_size", PIXTRAL_MAX_IMAGE_SIZE)
        )

        self._special_ids: dict[str, int] = {
            tok: self._resolve_special_id(tok, default_id)
            for tok, default_id in DEFAULT_SPECIAL_TOKEN_IDS.items()
        }

    def _resolve_special_id(self, token: str, default_id: int) -> int:
        converter = getattr(self.tokenizer, "convert_tokens_to_ids", None)
        if callable(converter):
            resolved = converter(token)
            if isinstance(resolved, int) and resolved >= 0:
                return resolved
        return default_id

    @property
    def image_token_id(self) -> int:
        return self._special_ids[IMG]

    @property
    def image_break_token_id(self) -> int:
        return self._special_ids[IMG_BREAK]

    @property
    def image_end_token_id(self) -> int:
        return self._special_ids[IMG_END]

    def image_token_count(self, height: int, width: int) -> int:
        """Total expanded Pixtral tokens for an image of ``(height, width)``."""
        return pixtral_image_token_count(
            height,
            width,
            patch_size=self.patch_size,
            spatial_merge_size=self.spatial_merge_size,
            max_image_size=self.max_image_size,
        )

    def image_token_ids(self, height: int, width: int) -> list[int]:
        """Exact expanded Pixtral token-ID sequence for an image of ``(height, width)``."""
        return pixtral_image_token_ids(
            height,
            width,
            patch_size=self.patch_size,
            spatial_merge_size=self.spatial_merge_size,
            max_image_size=self.max_image_size,
            image_token_id=self.image_token_id,
            image_break_token_id=self.image_break_token_id,
            image_end_token_id=self.image_end_token_id,
        )

    def _encode_ordinary(self, text: str) -> list[int]:
        if not text:
            return []
        return list(self.tokenizer.encode(text, add_special_tokens=False))

    def _encode_pieces_for_sample(
        self,
        pieces: Sequence[_Piece],
    ) -> tuple[str, list[int], list[Image], list[str]]:
        """Encode pieces for sampling: one unexpanded ``[IMG]`` placeholder per image."""
        text_parts: list[str] = []
        ids: list[int] = []
        images: list[Image] = []
        formats: list[str] = []
        img_id = self.image_token_id
        for piece in pieces:
            if piece.kind == "control":
                text_parts.append(piece.text)
                ids.append(self._special_ids[piece.text])
            elif piece.kind == "text":
                text_parts.append(piece.text)
                ids.extend(self._encode_ordinary(piece.text))
            else:
                assert piece.image_part is not None
                part = piece.image_part
                text_parts.append(IMG)
                ids.append(img_id)
                images.append(part["image"])
                formats.append(part["format"])
        return "".join(text_parts), ids, images, formats

    def _model_settings_pieces(self) -> list[_Piece]:
        settings_json = json.dumps(
            {"reasoning_effort": self.reasoning_effort},
            ensure_ascii=False,
        )
        return [
            _Piece("control", text=MODEL_SETTINGS_OPEN),
            _Piece("text", text=settings_json),
            _Piece("control", text=MODEL_SETTINGS_CLOSE),
        ]

    def _tools_pieces(self, tools: Sequence[Any]) -> list[_Piece]:
        tools_json = json.dumps(_normalize_tools(tools), ensure_ascii=False)
        return [
            _Piece("control", text=TOOLS_OPEN),
            _Piece("text", text=tools_json),
            _Piece("control", text=TOOLS_CLOSE),
        ]

    def _turn_pieces(
        self,
        message: Message,
        *,
        strip_thinking: bool,
    ) -> tuple[list[_Piece], list[_Piece], list[_Piece]]:
        """Render one message as ``(prefix_pieces, body_pieces, eos_pieces)``."""
        role = message.get("role")
        if role in ("system", "developer"):
            content_pieces, _ = _content_pieces(
                message.get("content"),
                allow_images=False,
                allow_thinking=False,
                role=str(role),
            )
            return (
                [
                    _Piece("control", text=SYSTEM_OPEN),
                    *content_pieces,
                    _Piece("control", text=SYSTEM_CLOSE),
                ],
                [],
                [],
            )

        if role == "user":
            content_pieces, _ = _content_pieces(
                message.get("content"),
                allow_images=True,
                allow_thinking=False,
                role="user",
            )
            return (
                [
                    _Piece("control", text=INST_OPEN),
                    *content_pieces,
                    _Piece("control", text=INST_CLOSE),
                ],
                [],
                [],
            )

        if role in ("tool", "function"):
            content_pieces, _ = _content_pieces(
                message.get("content"),
                allow_images=True,
                allow_thinking=False,
                role=str(role),
            )
            return (
                [
                    _Piece("control", text=TOOL_RESULTS_OPEN),
                    *content_pieces,
                    _Piece("control", text=TOOL_RESULTS_CLOSE),
                ],
                [],
                [],
            )

        if role == "assistant":
            content_pieces, inline_thoughts = _content_pieces(
                message.get("content"),
                allow_images=False,
                allow_thinking=True,
                role="assistant",
            )
            raw_reasoning = message.get("reasoning_content")
            if raw_reasoning is not None:
                if not isinstance(raw_reasoning, str):
                    raise ValueError(
                        "reasoning_content must be a string, "
                        f"got {type(raw_reasoning).__name__}"
                    )
                reasoning_text = raw_reasoning
            else:
                reasoning_text = "".join(inline_thoughts)

            body: list[_Piece] = []
            if reasoning_text and not strip_thinking:
                body.append(_Piece("control", text=THINK_OPEN))
                body.append(_Piece("text", text=reasoning_text))
                body.append(_Piece("control", text=THINK_CLOSE))

            body.extend(content_pieces)

            for call in message.get("tool_calls") or []:
                fn = call["function"]
                args = _parse_json_content(fn.get("arguments", "{}"))
                args_str = json.dumps(args, ensure_ascii=False)
                body.append(_Piece("control", text=TOOL_CALLS))
                body.append(_Piece("text", text=str(fn["name"])))
                body.append(_Piece("control", text=ARGS))
                body.append(_Piece("text", text=args_str))

            rejected = rejected_call_text(message)
            if rejected:
                body.append(_Piece("text", text=rejected))

            return [], body, [_Piece("control", text=EOS)]

        raise ValueError(f"Unsupported Mistral 5 chat role: {role!r}")

    def _preamble_pieces(self, tools: Sequence[Any] | None = None) -> list[_Piece]:
        preamble: list[_Piece] = []
        if tools:
            preamble.extend(self._tools_pieces(tools))
        preamble.extend(self._model_settings_pieces())
        return preamble

    def _preamble_insert_index(self, messages: Sequence[Message]) -> int:
        """Index before which ``[AVAILABLE_TOOLS]`` and ``[MODEL_SETTINGS]`` belong.

        Always places the preamble immediately before the first non-system
        message (whether ``user`` or ``assistant``) so ``[system]``,
        ``[system, assistant]``, and ``[system, assistant, user, ...]`` share
        the exact same prefix across sampling, continuation, and training.
        Returns ``-1`` when every message is ``system``/``developer`` (append
        at the end).
        """
        for idx, msg in enumerate(messages):
            if msg.get("role") not in ("system", "developer"):
                return idx
        return -1

    def _conversation_pieces(
        self,
        messages: Sequence[Message],
        *,
        tools: Sequence[Any] | None = None,
    ) -> list[_Piece]:
        messages = _normalize_tool_result_order(messages)
        preamble_idx = self._preamble_insert_index(messages)
        last_user = max(
            (idx for idx, msg in enumerate(messages) if msg.get("role") == "user"),
            default=-1,
        )
        pieces: list[_Piece] = [_Piece("control", text=BOS)]
        for idx, message in enumerate(messages):
            if idx == preamble_idx:
                pieces.extend(self._preamble_pieces(tools))
            strip = (
                self.strip_thinking_from_history
                and message.get("role") == "assistant"
                and idx < last_user
            )
            prefix, body, eos = self._turn_pieces(
                message,
                strip_thinking=strip,
            )
            pieces.extend(prefix)
            pieces.extend(body)
            pieces.extend(eos)
        if preamble_idx == -1:
            pieces.extend(self._preamble_pieces(tools))
        return pieces

    # ─── Public Renderer API ────────────────────────────────────────────

    def build_prompt_str(
        self,
        messages: list[Message],
        *,
        tools: list[ToolSpec] | None = None,
    ) -> str:
        pieces = self._conversation_pieces(messages, tools=tools)
        prompt, _, _, _ = self._encode_pieces_for_sample(pieces)
        return prompt

    def build_sample_prompt(
        self,
        messages: list[Message],
        *,
        tools: list[ToolSpec] | None = None,
    ) -> SamplePrompt:
        pieces = self._conversation_pieces(messages, tools=tools)
        prompt, token_ids, images, formats = self._encode_pieces_for_sample(pieces)
        return SamplePrompt(
            prompt=prompt,
            images=images,
            image_formats=formats,
            prompt_token_ids=token_ids,
        )

    def build_continuation_prompt(
        self,
        messages: list[Message],
        *,
        last_stop: str | None,
    ) -> SamplePrompt:
        if any(m.get("role") not in ("user", "tool", "function") for m in messages):
            raise ValueError(
                "Mistral 5 continuations require user, tool, or function observations"
            )
        if last_stop is not None and last_stop not in self.get_stop_strings():
            raise ValueError(f"Cannot continue Mistral 5 after stop {last_stop!r}")
        pieces: list[_Piece] = []
        if last_stop is None:
            pieces.append(_Piece("control", text=EOS))
        for message in messages:
            prefix, _, _ = self._turn_pieces(
                message,
                strip_thinking=False,
            )
            pieces.extend(prefix)
        prompt, token_ids, images, formats = self._encode_pieces_for_sample(pieces)
        return SamplePrompt(
            prompt=prompt,
            images=images,
            image_formats=formats,
            prompt_token_ids=token_ids,
        )

    def image_chunk(
        self,
        data: Image,
        *,
        format: str = "png",
        height: int | None = None,
        width: int | None = None,
    ) -> ImageChunk:
        """Build a Pixtral image chunk aligned to server ``[IMG]/[IMG_BREAK]/[IMG_END]`` expansion."""
        resolved_height, resolved_width = image_part_size(
            image_part(
                data,
                format=cast("ImageFormat", format),
                height=height,
                width=width,
            )
        )
        return ImageChunk(
            type="image",
            data=data,
            format=cast("ImageFormat", format),
            expected_tokens=self.image_token_count(resolved_height, resolved_width),
        )

    def get_stop_strings(self) -> list[str]:
        return [EOS]

    def get_stop_token_ids(self) -> dict[str, list[int]]:
        """Control-token IDs for each stop string (Tekken encodes ``</s>`` as text)."""
        return {EOS: [self._special_ids[EOS]]}

    def get_sampler_stop_strings(self) -> list[str]:
        # EOS (id=2) stops generation at the token-ID level; literal "</s>"
        # written by the model as ordinary text must not terminate generation.
        return []

    def parse_response(
        self,
        text: str,
        *,
        tools: list[ToolSpec] | None = None,
    ) -> ParsedResponse:
        """Refuse text-only parsing because Tekken control tokens share spellings with text.

        Ordinary BPE tokens can spell ``[TOOL_CALLS]``, ``[ARGS]``, ``[THINK]``,
        or ``</s>`` without carrying control-token IDs. Call
        :meth:`parse_response_tokens` with the sampled token IDs instead.
        """
        del text, tools
        raise ValueError(
            "Mistral5Renderer cannot safely parse structural Tekken control "
            "markers from decoded text alone; call parse_response_tokens(token_ids)."
        )

    def parse_response_tokens(
        self,
        token_ids: Sequence[int],
        *,
        tools: list[ToolSpec] | None = None,
    ) -> ParsedResponse:
        """Parse assistant output strictly by Tekken control-token IDs.

        Literal spellings of ``[THINK]``, ``[/THINK]``, ``[TOOL_CALLS]``,
        ``[ARGS]``, ``[CALL_ID]``, or ``</s>`` encoded as ordinary BPE tokens
        never forge reasoning or tool-call boundaries.
        """
        del tools
        ids = list(token_ids)
        eos_id = self._special_ids[EOS]
        think_open_id = self._special_ids[THINK_OPEN]
        think_close_id = self._special_ids[THINK_CLOSE]
        tool_calls_id = self._special_ids[TOOL_CALLS]
        args_id = self._special_ids[ARGS]
        call_id_tok = self._special_ids[CALL_ID]

        stop_found = False
        if ids and ids[-1] == eos_id:
            ids.pop()
            stop_found = True

        structural = {think_open_id, think_close_id, tool_calls_id}
        if not any(tid in structural for tid in ids):
            return ParsedResponse(
                {"role": "assistant", "content": self.tokenizer.decode(ids)},
                stop_found,
            )

        def decode_plain(chunk_ids: list[int]) -> str:
            if not chunk_ids:
                return ""
            return str(self.tokenizer.decode(chunk_ids))

        parts: list[ContentPart] = []
        calls: list[ToolCall | UnparsedToolCall] = []
        buf: list[int] = []
        in_thinking = False
        idx = 0
        n = len(ids)

        def flush_buf() -> None:
            nonlocal buf
            if not buf:
                return
            decoded = decode_plain(buf)
            buf = []
            if in_thinking:
                if parts and parts[-1]["type"] == "thinking":
                    parts[-1] = ThinkingPart(
                        type="thinking",
                        thinking=parts[-1]["thinking"] + decoded,
                    )
                else:
                    parts.append(ThinkingPart(type="thinking", thinking=decoded))
            else:
                append_visible_text(parts, decoded)

        while idx < n:
            tid = ids[idx]
            if tid == think_open_id:
                if not in_thinking:
                    flush_buf()
                    in_thinking = True
                idx += 1
                continue
            if tid == think_close_id:
                if in_thinking:
                    flush_buf()
                    in_thinking = False
                idx += 1
                continue
            if tid == tool_calls_id:
                flush_buf()
                in_thinking = False
                call_start = idx
                idx += 1
                # Collect tokens belonging to this tool call until next [TOOL_CALLS] or EOF.
                call_tokens: list[int] = []
                while idx < n and ids[idx] != tool_calls_id:
                    call_tokens.append(ids[idx])
                    idx += 1
                calls.append(
                    self._parse_tool_call_tokens(
                        call_tokens,
                        args_id=args_id,
                        call_id_tok=call_id_tok,
                        raw_with_prefix=ids[call_start:idx],
                    )
                )
                continue
            buf.append(tid)
            idx += 1

        flush_buf()
        return _build_parsed_response(parts, calls, stop_found)

    def _parse_tool_call_tokens(
        self,
        call_tokens: list[int],
        *,
        args_id: int,
        call_id_tok: int,
        raw_with_prefix: list[int],
    ) -> ToolCall | UnparsedToolCall:
        def decode_ids(seq: list[int]) -> str:
            return str(self.tokenizer.decode(seq)) if seq else ""

        if args_id not in call_tokens:
            return UnparsedToolCall(
                raw_text=decode_ids(raw_with_prefix),
                error="Mistral tool call missing [ARGS] marker",
            )
        args_pos = call_tokens.index(args_id)
        header_ids = call_tokens[:args_pos]
        args_ids = call_tokens[args_pos + 1 :]

        if call_id_tok in header_ids:
            cid_pos = header_ids.index(call_id_tok)
            name = decode_ids(header_ids[:cid_pos])
            call_id: str | None = decode_ids(header_ids[cid_pos + 1 :])
        else:
            name = decode_ids(header_ids)
            call_id = None

        raw_args = decode_ids(args_ids).strip()
        if not name.strip():
            return UnparsedToolCall(
                raw_text=decode_ids(raw_with_prefix),
                error="Mistral tool call has empty function name",
            )
        if not raw_args:
            return UnparsedToolCall(
                raw_text=decode_ids(raw_with_prefix),
                error="Mistral tool call has empty arguments",
            )
        try:
            parsed_args = standard_json(raw_args)
        except ValueError as exc:
            return UnparsedToolCall(
                raw_text=decode_ids(raw_with_prefix),
                error=f"Mistral tool call arguments are not valid JSON: {exc}",
            )
        if not isinstance(parsed_args, dict):
            return UnparsedToolCall(
                raw_text=decode_ids(raw_with_prefix),
                error="Mistral tool call arguments must be a JSON object",
            )
        return ToolCall(
            type="function",
            id=call_id,
            function=ToolCallFunction(
                name=name,
                arguments=json.dumps(parsed_args, ensure_ascii=False),
            ),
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
        if train_on not in (TrainOnWhat.LAST_ASSISTANT, TrainOnWhat.ALL_ASSISTANT):
            raise ValueError(f"Unsupported train_on={train_on!r}")
        if max_length is not None and max_length < 1:
            raise ValueError("max_length must be positive")

        messages = _normalize_tool_result_order(messages)

        preamble_idx = self._preamble_insert_index(messages)
        last_user = max(
            (idx for idx, msg in enumerate(messages) if msg.get("role") == "user"),
            default=-1,
        )
        assistant_positions = [
            idx for idx, msg in enumerate(messages) if msg.get("role") == "assistant"
        ]
        if train_on == TrainOnWhat.LAST_ASSISTANT:
            trained = set(assistant_positions[-1:])
        else:
            trained = set(assistant_positions)

        builder = _PixtralChunkBuilder()
        has_images = False

        def emit_pieces(pieces: Iterable[_Piece], weight: float) -> None:
            nonlocal has_images
            for piece in pieces:
                if piece.kind == "control":
                    builder.add_text([self._special_ids[piece.text]], weight)
                elif piece.kind == "text":
                    builder.add_text(self._encode_ordinary(piece.text), weight)
                else:
                    assert piece.image_part is not None
                    has_images = True
                    part = piece.image_part
                    height, width = image_part_size(part)
                    expanded_ids = self.image_token_ids(height, width)
                    builder.add_image(
                        data=part["image"],
                        format=part["format"],
                        expanded_ids=expanded_ids,
                    )

        emit_pieces([_Piece("control", text=BOS)], 0.0)
        for idx, message in enumerate(messages):
            if idx == preamble_idx:
                emit_pieces(self._preamble_pieces(tools), 0.0)
            strip = (
                self.strip_thinking_from_history
                and message.get("role") == "assistant"
                and idx < last_user
            )
            prefix, body, eos = self._turn_pieces(
                message,
                strip_thinking=strip,
            )
            is_trained = idx in trained
            emit_pieces(prefix, 0.0)
            emit_pieces(body, 1.0 if is_trained else 0.0)
            emit_pieces(eos, 1.0 if (is_trained and train_on_eos) else 0.0)

        if preamble_idx == -1:
            emit_pieces(self._preamble_pieces(tools), 0.0)

        builder.finish()
        input_ids = builder.flat_ids
        weights = builder.weights
        model_input: list[ModelInputChunk] | None = (
            builder.chunks if has_images else None
        )

        if max_length is not None and len(input_ids) > max_length:
            if model_input is not None:
                model_input, expanded = _truncate_chunks_to_length(
                    model_input, max_length
                )
                input_ids = input_ids[:expanded]
                weights = weights[:expanded]
            else:
                input_ids = input_ids[:max_length]
                weights = weights[:max_length]

        return TrainingExample(
            input_ids=input_ids,
            weights=weights,
            model_input=model_input,
        )


def _build_parsed_response(
    parts: list[ContentPart],
    calls: list[ToolCall | UnparsedToolCall],
    stop_found: bool,
) -> ParsedResponse:
    message: Message = {"role": "assistant", "content": parts}
    valid = [cast("ToolCall", c) for c in calls if "function" in c]
    invalid = [cast("UnparsedToolCall", c) for c in calls if "error" in c]
    if valid:
        message["tool_calls"] = valid
    if invalid:
        message["unparsed_tool_calls"] = invalid
    return ParsedResponse(message, stop_found)
