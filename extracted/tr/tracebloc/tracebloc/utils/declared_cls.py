"""The classification token a tokenizer names for itself. Stdlib only."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Sequence, cast

#: Configs beside a ``tokenizer.json`` that may declare its ``cls_token``, in order.
CONFIG_FILES = ("tokenizer_config.json", "special_tokens_map.json")


def _token_text(value: Any) -> str | None:
    """A special token as a config or post-processor writes it: a string, or a
    ``{"content": ...}`` mapping."""
    if isinstance(value, dict):
        value = cast("dict[str, Any]", value).get("content")
    return value if isinstance(value, str) and value else None


def declared_in_config(tokenizer_path: str) -> str | None:
    """The ``cls_token`` a config beside ``tokenizer_path`` declares, if any."""
    folder = Path(tokenizer_path).parent
    for name in CONFIG_FILES:
        try:
            config: Any = json.loads((folder / name).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(config, dict):
            token = _token_text(cast("dict[str, Any]", config).get("cls_token"))
            if token:
                return token
    return None


def leading_special(processor: Any) -> str | None:
    """The special token a post-processor puts first in a single sequence, if any."""
    if not isinstance(processor, dict):
        return None
    fields = cast("dict[str, Any]", processor)
    kind = fields.get("type")
    if kind == "TemplateProcessing":
        single: Any = fields.get("single") or [None]
        first: Any = single[0] if isinstance(single[0], dict) else {}
        special: Any = first.get("SpecialToken") or {}
        return _token_text(special.get("id"))
    if kind in ("BertProcessing", "RobertaProcessing"):
        cls: Any = fields.get("cls")
        return _token_text(cast("list[Any]", cls)[0]) if isinstance(cls, list) and cls else None
    if kind == "Sequence":
        processors: Any = fields.get("processors") or ()
        found = (leading_special(p) for p in processors)
        return next((token for token in found if token is not None), None)
    return None


def cls_token_forms(tokenizer_path: str, fallback: Sequence[str]) -> tuple[str, ...]:
    """The forms the CLS role of the ``tokenizer.json`` at ``tokenizer_path`` accepts:
    the ``cls_token`` a config beside it declares, else its post-processor's
    leading special token, else ``fallback``."""
    declared = declared_in_config(tokenizer_path)
    if declared is None:
        try:
            document: Any = json.loads(Path(tokenizer_path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            document = None
        if isinstance(document, dict):
            declared = leading_special(cast("dict[str, Any]", document).get("post_processor"))
    return (declared,) if declared is not None else tuple(fallback)
