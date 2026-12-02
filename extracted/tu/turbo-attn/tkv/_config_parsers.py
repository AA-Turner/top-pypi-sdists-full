# SPDX-License-Identifier: Apache-2.0
"Typed parsers and metadata for TKV environment flags."

from __future__ import annotations

import math
import re
from collections.abc import Callable
from dataclasses import dataclass

from tkv.errors import TkvConfigError

# ── Typed parsers ────────────────────────────────────────────────────

_TRUTHY = frozenset({"1", "true", "yes", "on"})
_FALSY = frozenset({"0", "false", "no", "off"})


def _parse_bool(raw, default):
    "Parse a boolean token; use the default when unset or empty."
    if raw is None:
        return default
    s = raw.strip().lower()
    if s == "":
        return default
    if s in _TRUTHY:
        return True
    if s in _FALSY:
        return False
    raise ValueError("not a boolean; use one of 1/true/yes/on or 0/false/no/off")


# One grammar for every boolean flag. The names stay because the registry
# and external imports reference them; the default (on or off) is what
# distinguishes the flags, not the token set.
_parse_bool_permissive = _parse_bool
_parse_bool_truthy = _parse_bool
_parse_not_zero = _parse_bool
_parse_o_proj_fold = _parse_bool


LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR")


def _parse_log_level(raw, default):
    """A standard logging level name, case-insensitive; empty / unset → ``default``."""
    if raw is None or raw.strip() == "":
        return default
    level = raw.strip().upper()
    if level not in LOG_LEVELS:
        raise ValueError(f"not a log level; use one of {', '.join(LOG_LEVELS)}")
    return level


def _parse_int(raw, default):
    """Parse an int; empty / unset → ``default``."""
    if raw is None or raw.strip() == "":
        return default
    return int(raw)


def _parse_int_safe(raw, default):
    "Parse an integer, returning the default for unset, empty, or invalid input."
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw.strip())
    except ValueError:
        return default


def _parse_float(raw, default):
    """Parse a float; empty / unset → ``default``."""
    if raw is None or raw.strip() == "":
        return default
    return float(raw)


def _parse_str(raw, default):
    """Return the raw string unchanged; unset → ``default``."""
    return default if raw is None else raw


def _parse_str_stripped(raw, default):
    """Return the stripped string; unset → ``default``."""
    return default if raw is None else raw.strip()


def _parse_calibration_mode(raw, default):
    'Parse the calibration mode, accepting empty or "none".'
    if raw is None:
        return default
    value = raw.strip().lower()
    if value not in ("", "none"):
        raise TkvConfigError(
            f"TKV_CALIBRATION={raw!r}: the only value is 'none' (serve the uncalibrated codec); "
            "leave it unset to serve calibrated."
        )
    return value


# ── TKV_BITS grammar ─────────────────────────────────────────────────

#: Lowest / highest per-side bit width the codec + kernels support.
TKV_MIN_BITS = 2
TKV_MAX_BITS = 8

_ASYMMETRIC_BITS_RE = re.compile(r"k(\d+)v(\d+)", re.IGNORECASE)


def parse_asymmetric_bits(raw: str) -> tuple[int, int] | None:
    "Parse a per-side TKV_BITS spelling into K and V widths, or return None."
    m = _ASYMMETRIC_BITS_RE.fullmatch(raw.strip())
    if m is None:
        return None
    return int(m.group(1)), int(m.group(2))


@dataclass(frozen=True)
class TkvBits:
    "A parsed TKV_BITS declaration."

    kind: str
    k_bits: int | None = None
    v_bits: int | None = None
    bpe: float | None = None


_BITS_GRAMMAR = (
    f"an integer {TKV_MIN_BITS}..{TKV_MAX_BITS} (uniform K=V), k<K>v<V> such as k4v5 "
    "(uniform asymmetric), or a float bits per element such as 4.5 (smart-mix)"
)


def _check_width(side: str, bits: int, raw: str) -> None:
    if not TKV_MIN_BITS <= bits <= TKV_MAX_BITS:
        raise TkvConfigError(
            f"{side} width {bits} in {raw!r} is outside the supported "
            f"[{TKV_MIN_BITS}, {TKV_MAX_BITS}]; use {_BITS_GRAMMAR}."
        )


def parse_tkv_bits(raw: str) -> TkvBits:
    "Parse and validate a TKV_BITS value, raising TkvConfigError if invalid."
    text = raw.strip()
    pair = parse_asymmetric_bits(text)
    if pair is not None:
        _check_width("K", pair[0], text)
        _check_width("V", pair[1], text)
        return TkvBits("asymmetric", pair[0], pair[1])
    try:
        value = float(text)
    except ValueError:
        raise TkvConfigError(f"must be {_BITS_GRAMMAR}; got {raw!r}.") from None
    if not math.isfinite(value):
        raise TkvConfigError(f"must be {_BITS_GRAMMAR}; got {raw!r}.")
    if "." in text or "e" in text.lower():
        return TkvBits("smart_mix", bpe=value)
    _check_width("uniform", int(value), text)
    return TkvBits("uniform", int(value), int(value))


def _parse_bits_declaration(raw, default):
    """``TKV_BITS``: stripped string, validated when set; empty / unset → ``default``."""
    if raw is None or raw.strip() == "":
        return default
    parse_tkv_bits(raw)
    return raw.strip()


STABILITY_LEVELS = ("stable", "experimental", "deprecated", "removal-pending")

# ── Flag spec ─────────────────────────────────────────────────────────


@dataclass(frozen=True)
class FlagSpec:
    "Metadata describing a TKV environment flag and its parser."

    env: str
    default: object
    type: str
    doc: str
    parse: Callable[[str | None, object], object]
    choices: tuple[str, ...] | None = None
    #: One of :data:`STABILITY_LEVELS`. Data only: it labels the flag in
    #: ``--doc`` and changes no behaviour. Assigned from
    #: ``tkv/_config_stability.py`` when the registry is assembled.
    stability: str = "stable"


def _spec(env, default, type, doc, parse, choices=None) -> FlagSpec:
    return FlagSpec(env=env, default=default, type=type, doc=doc, parse=parse, choices=choices)
