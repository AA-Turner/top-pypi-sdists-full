# SPDX-License-Identifier: Apache-2.0
"Set ``TKV_*`` flags through Python configuration overrides."

from __future__ import annotations

import difflib
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from typing import Any

from tkv import config
from tkv.errors import TkvConfigError


def _resolve_field(key: object) -> str:
    "Resolve a field name or environment name to its flag field."
    if not isinstance(key, str):
        raise TkvConfigError(f"flag names are strings, got {key!r} ({type(key).__name__})")
    registry = config._REGISTRY
    if key in registry:
        return key
    by_env = {spec.env: name for name, spec in registry.items()}
    if key in by_env:
        return by_env[key]
    known = sorted({*registry, *by_env})
    close = difflib.get_close_matches(key, known, n=3, cutoff=0.7)
    hint = f" (did you mean {' or '.join(close)}?)" if close else " (`tkv config --doc` lists them)"
    raise TkvConfigError(f"unknown tkv flag {key!r}{hint}")


def _raw(env: str, value: object) -> str | None:
    "Convert a flag value to its environment string representation."
    if value is None or isinstance(value, str):
        return value
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float)):
        return str(value)
    raise TkvConfigError(
        f"{env}: a flag takes a str, bool, int, float or None; got {type(value).__name__}"
    )


def parse_flag_mapping(mapping: Mapping[str, Any]) -> dict[str, object]:
    "Parse flag names and values into typed field values."
    parsed: dict[str, object] = {}
    for key, value in mapping.items():
        name = _resolve_field(key)
        spec = config._REGISTRY[name]
        if name in parsed:
            raise TkvConfigError(f"{spec.env} is given twice (as a field name and as an env name)")
        raw = _raw(spec.env, value)
        try:
            parsed[name] = spec.parse(raw, spec.default)
        except ValueError as exc:
            raise TkvConfigError(f"{spec.env}={raw!r}: {exc}") from None
    return parsed


def _merge(mapping: Mapping[str, Any] | None, flags: Mapping[str, Any]) -> dict[str, Any]:
    both = {**(mapping or {}), **flags}
    if len(both) != len(mapping or {}) + len(flags):
        raise TkvConfigError(
            f"flag(s) given twice: {sorted((mapping or {}).keys() & flags.keys())}"
        )
    return both


def _apply(entries: Mapping[str, Any]) -> None:
    "Validate and apply flag overrides atomically."
    new = dict(config._OVERRIDES)
    for key, value in entries.items():
        name = _resolve_field(key)
        if value is None:
            new.pop(name, None)
        else:
            new.update(parse_flag_mapping({name: value}))
    config._OVERRIDES.clear()
    config._OVERRIDES.update(new)
    config.refresh_tkv_flags()


def configure(mapping: Mapping[str, Any] | None = None, /, **flags: Any) -> None:
    """Set flags for this process without writing ``os.environ``.

    ``configure(bits=4, recent_ring=False)`` or
    ``configure({"TKV_BITS": "k4v5"})``. A flag set here wins over the
    environment; ``configure(bits=None)`` clears it, so the environment (or the
    default) applies again. Nothing is applied if any entry is refused.
    """
    _apply(_merge(mapping, flags))


@contextmanager
def override(mapping: Mapping[str, Any] | None = None, /, **flags: Any) -> Iterator[None]:
    "Temporarily override flags, restoring previous overrides on exit."
    entries = _merge(mapping, flags)
    saved = dict(config._OVERRIDES)
    _apply(entries)
    try:
        yield
    finally:
        config._OVERRIDES.clear()
        config._OVERRIDES.update(saved)
        config.refresh_tkv_flags()
