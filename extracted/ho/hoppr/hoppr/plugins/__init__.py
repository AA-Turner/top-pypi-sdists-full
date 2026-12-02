"""Hoppr core plugins package."""

from __future__ import annotations

import importlib

__all__ = [
    "CollectRpmPlugin",
]

_MODULE_MAP = {
    "CollectRpmPlugin": "hoppr.plugins.collect.rpm",
}


def __getattr__(name: str) -> object:
    if name in _MODULE_MAP:
        module = importlib.import_module(_MODULE_MAP[name])
        return getattr(module, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
