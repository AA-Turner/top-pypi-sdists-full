"""Whether a folder a known family recognises holds the peer's own model instead.

A family tells a model by its weights' key names or its ``config.json``. The
peer's own class can save the same keys and compute something else: a
torchvision ``ResNet`` subclass with its own ``forward``, a ResNet written by
hand, a wrapper. So a family asks :func:`holds_own_model` before it takes a
folder, and leaves one that does to the own-code converter. A class the weights
cannot belong to (a loss, a layer) leaves the folder to the family.

The peer's files are read, never run.
"""

from __future__ import annotations

import ast
import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from tracebloc.convert.interfaces import ConversionRefusedError, RefusalCause
from tracebloc.convert.owncode.checkpoint import first_segments, load
from tracebloc.convert.owncode.model_class import ClassIndex, is_library_model
from tracebloc.convert.owncode.source_tree import SourceTree, dotted

#: Calls that name a submodule or tensor by their argument, not by an assignment.
_NAMING_CALLS = ("setattr", "__setattr__", "add_module", "register_module")


def holds_own_model(folder: Path, weights: Path | None) -> bool:
    """Whether a model class in ``folder``'s Python files may be what ``weights``
    were saved from.

    ``weights`` is the file the family found, or a sharded one's index; without
    one nothing rules a class out, so any model class counts.
    """
    return bool(_own_models(ClassIndex(SourceTree(folder)), weights))


def leaves_to_own_code(folder: Path, weights: Path | None) -> bool:
    """:func:`holds_own_model` for a Hugging Face folder whose ``config.json``
    names no code. A class built from that config is refused here: only
    transformers can hand it one, through the ``auto_map`` the config lacks."""
    index = ClassIndex(SourceTree(folder))
    own = _own_models(index, weights)
    for key in own:
        init = index.method(key, "__init__")
        takes_config = init is None or any(a.arg == "config" for a in init.args.args)
        if takes_config and _on_library_model(index, key, "transformers."):
            cls = index.classes[key]
            raise ConversionRefusedError(
                RefusalCause.MISSING_PART,
                f"{cls.module.relative} defines your own model, {cls.name}, but "
                "config.json does not name it, so the stock transformers model would "
                f"be uploaded instead: call {cls.name}.register_for_auto_class("
                "<the Auto class of its task>) and save_pretrained again, or take "
                f"{cls.module.relative} out of the folder to upload the stock model",
            )
    return bool(own)


def _own_models(index: ClassIndex, weights: Path | None) -> list[str]:
    if not index.models:
        return []
    keys = _keys(weights) if weights is not None else None
    return sorted(k for k in index.models if keys is None or _may_hold(index, k, keys))


def _lineage(index: ClassIndex, key: str) -> list[str]:
    """``key`` and every class of the folder it derives from."""
    found = [key]
    for current in found:
        found += [base for base in index.local_bases(current) if base not in found]
    return found


def _on_library_model(index: ClassIndex, key: str, library: str = "") -> bool:
    """Whether ``key`` builds on a model class of ``library`` (any, by default)."""
    names = [n for current in _lineage(index, key) for n in index.base_names(current) if n]
    return any(n.startswith(library) and is_library_model(n) for n in names)


def _keys(path: Path) -> list[str] | None:
    """The weights' key names as saved, a wrapper's prefix included; ``None``
    when they cannot be read."""
    try:
        if path.suffix == ".json":
            return list(json.loads(path.read_text(encoding="utf-8"))["weight_map"])
        if path.suffix.lower() == ".safetensors":
            from safetensors import SafetensorError, safe_open

            try:
                opened: Any = safe_open(str(path), framework="pt")
            except SafetensorError:
                return None
            with opened as file:
                return list(file.keys())
        return list(load(path, path.name).weights)
    except (ConversionRefusedError, OSError, ValueError, KeyError, TypeError):
        return None


def _may_hold(index: ClassIndex, key: str, keys: Iterable[str]) -> bool:
    """Whether the class ``key`` can have the submodules ``keys`` name.

    Yes when it builds on a library's model, whose submodules its source does not
    show, or names one in a way the source does not show either; otherwise when
    the names it and its local bases give cover every key.
    """
    if _on_library_model(index, key):
        return True
    names: set[str] = set()
    for current in _lineage(index, key):
        named = _names(index.classes[current].node)
        if named is None:
            return True
        names |= named
    return _cover(names, list(keys))


def _names(node: ast.ClassDef) -> set[str] | None:
    """The names a class can give its submodules: the attributes it assigns and
    the strings it writes (``add_module("fc", ...)``, ``OrderedDict(fc=...)``);
    ``None`` when it computes one (``setattr(self, f"layer{i}", ...)``)."""
    names: set[str] = set()
    for child in ast.walk(node):
        if isinstance(child, ast.Attribute) and isinstance(child.ctx, ast.Store):
            names.add(child.attr)
        elif isinstance(child, ast.Constant) and isinstance(child.value, str):
            names.add(child.value)
        elif isinstance(child, ast.keyword) and child.arg:
            names.add(child.arg)
        elif isinstance(child, ast.Call) and (dotted(child.func) or [""])[-1] in _NAMING_CALLS:
            named = child.args[:2]
            if not any(isinstance(arg, ast.Constant) for arg in named):
                return None
    return names


def _cover(names: set[str], keys: list[str]) -> bool:
    """Whether ``names`` cover every key, once a prefix all keys share is off."""
    while keys:
        first = first_segments(keys)
        if first <= names:
            return True
        if len(first) != 1 or any("." not in key for key in keys):
            return False
        keys = [key.split(".", 1)[1] for key in keys]
    return False
