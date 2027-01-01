"""Read the metadata of a GGUF file: chat templates and the strings of special tokens.

Runs in the worker. Only the key-value header is read, never the tensors, with limits on
every count and length. A file that breaks a limit or ends early is an error.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import BinaryIO

MAGIC = b"GGUF"
MAX_KV = 100_000
MAX_STRING = 16 * 1024 * 1024
MAX_ARRAY = 10_000_000
TEMPLATE_KEY = "tokenizer.chat_template"
TOKENS_KEY = "tokenizer.ggml.tokens"
TYPES_KEY = "tokenizer.ggml.token_type"
# Token types that are special: control and user-defined.
SPECIAL_TYPES = frozenset({3, 4})
TOKEN_ID_KEYS = {
    "tokenizer.ggml.bos_token_id": "bos_token",
    "tokenizer.ggml.eos_token_id": "eos_token",
    "tokenizer.ggml.unknown_token_id": "unk_token",
    "tokenizer.ggml.padding_token_id": "pad_token",
}
SCALARS = {
    0: "<B",
    1: "<b",
    2: "<H",
    3: "<h",
    4: "<I",
    5: "<i",
    6: "<f",
    7: "<?",
    10: "<Q",
    11: "<q",
    12: "<d",
}
STRING, ARRAY = 8, 9


class GgufError(Exception):
    pass


@dataclass
class GgufMeta:
    templates: dict[str, str] = field(default_factory=dict)
    special: set[str] = field(default_factory=set)
    variables: dict[str, str] = field(default_factory=dict)
    # tokenizer.ggml.tokens: the vocabulary, in id order.
    tokens: list[str] = field(default_factory=list)
    # The special-token ids (bos/eos/unk/pad) as given, resolved against the vocabulary by
    # the token check, not here, so that an id pointing outside it is still seen.
    special_ids: dict[str, int] = field(default_factory=dict)


class _Reader:
    def __init__(self, handle: BinaryIO) -> None:
        self.handle = handle

    def take(self, size: int) -> bytes:
        data = self.handle.read(size)
        if len(data) != size:
            raise GgufError("file ends inside the metadata")
        return data

    def scalar(self, kind: int) -> int | float | bool:
        fmt = SCALARS[kind]
        value: int | float | bool = struct.unpack(fmt, self.take(struct.calcsize(fmt)))[0]
        return value

    def string(self, keep: bool = True) -> str:
        (length,) = struct.unpack("<Q", self.take(8))
        if length > MAX_STRING:
            raise GgufError(f"string of {length} bytes is too long")
        if not keep:
            self.handle.seek(length, 1)
            return ""
        try:
            return self.take(length).decode("utf-8")
        except UnicodeDecodeError:
            raise GgufError("string is not UTF-8") from None

    def value(self, kind: int, keep: bool) -> object:
        if kind == STRING:
            return self.string(keep)
        if kind in SCALARS:
            return self.scalar(kind)
        if kind == ARRAY:
            (item_kind,) = struct.unpack("<I", self.take(4))
            (count,) = struct.unpack("<Q", self.take(8))
            if count > MAX_ARRAY:
                raise GgufError(f"array of {count} items is too long")
            if item_kind == ARRAY:
                raise GgufError("nested arrays are not supported")
            if item_kind in SCALARS and not keep:
                self.handle.seek(count * struct.calcsize(SCALARS[item_kind]), 1)
                return None
            items = [self.value(item_kind, keep) for _ in range(count)]
            return items if keep else None
        raise GgufError(f"unknown value type {kind}")


def read_meta(path: Path) -> GgufMeta:
    meta = GgufMeta()
    tokens: list[str] = []
    types: list[int] = []
    ids: dict[str, int] = {}
    with path.open("rb") as handle:
        reader = _Reader(handle)
        if reader.take(4) != MAGIC:
            raise GgufError("not a GGUF file")
        version, _tensors, kv_count = struct.unpack("<IQQ", reader.take(20))
        if version not in {2, 3}:
            raise GgufError(f"GGUF version {version} is not supported")
        if kv_count > MAX_KV:
            raise GgufError(f"{kv_count} metadata keys is too many")
        for _ in range(kv_count):
            key = reader.string()
            (kind,) = struct.unpack("<I", reader.take(4))
            wanted = (
                key == TEMPLATE_KEY
                or key.startswith(TEMPLATE_KEY + ".")
                or key in {TOKENS_KEY, TYPES_KEY}
                or key in TOKEN_ID_KEYS
            )
            value = reader.value(kind, wanted)
            if not wanted:
                continue
            if key.startswith(TEMPLATE_KEY):
                if not isinstance(value, str):
                    raise GgufError(f"{key} is not a string")
                name = key.removeprefix(TEMPLATE_KEY).removeprefix(".") or "default"
                meta.templates[name] = value
            elif key == TOKENS_KEY and isinstance(value, list):
                tokens = [str(v) for v in value]
            elif key == TYPES_KEY and isinstance(value, list):
                types = [int(v) for v in value if isinstance(v, int)]
            elif key in TOKEN_ID_KEYS and isinstance(value, int):
                ids[TOKEN_ID_KEYS[key]] = value
    meta.tokens = tokens
    meta.special_ids = ids
    for token, kind in zip(tokens, types, strict=False):
        if kind in SPECIAL_TYPES and token:
            meta.special.add(token)
    for name, index in ids.items():
        if 0 <= index < len(tokens):
            meta.variables[name] = tokens[index]
            meta.special.add(tokens[index])
    return meta
