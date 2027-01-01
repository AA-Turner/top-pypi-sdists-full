# <!-- @scry.entry
# id: code.wake-budget-resolver~1cd7c40c
# kind: code
# status: active
# weight: 0.6
# tags:
#   - "topic:wake-budget"
#   - "wake-budget"
#   - "topic:runtime"
#   - "runtime"
#   - "scope:substrate"
#   - "substrate"
#   - "topic:config"
#   - "config"
# summary: >
#   Three-tier budget resolver for per-wake caps (max_turns, max_usd).
#   Resolves hardcoded default → reflect.env env var → per-track
#   config.yaml wake_budget. Per-key independence: env-set max_turns
#   is not overridden by a per-track YAML that only sets max_usd.
#   Returns (value, source) per key so the wake-startup header can
#   honestly report which tier each cap came from. Also: wake budget,
#   budget caps, max_turns, max_usd, REFLECT_WAKE_MAX_TURNS,
#   REFLECT_WAKE_MAX_USD_BUDGET, three-tier resolution, per-track
#   config.yaml, wake_budget section, source annotation,
#   design.wake-budget-configurability~457b4173.
# rationale: >
#   Without this, the only way to change per-wake caps is to edit the
#   hardcoded MAX_TURNS / MAX_BUDGET_USD constants in wake.py and ship
#   a new release. The four p95>$4 outlier tracks (crimes-migrator,
#   bark-worker, patrick-script-worker, scry-worker) need per-track
#   raises without raising the global default.
# applies: tuning per-track wake budgets, debugging which cap a wake actually got, adding new budget-cap dimensions, reading wake-startup header source annotation
# seeded_questions:
#   - "How do I raise the wake-budget cap for one track?"
#   - "What is the precedence order for max_turns / max_usd?"
#   - "Which env vars override the hardcoded budget defaults?"
#   - "wake_budget YAML schema in per-track config.yaml"
#   - "REFLECT_WAKE_MAX_TURNS env var"
#   - "where does the wake-budget source annotation come from"
# @scry.entry.end -->
"""Three-tier budget resolution for per-wake caps.

Resolves max_turns and max_budget_usd independently. Per-key
independence: an env-set max_turns is not overridden by a per-track
YAML that only sets max_usd, etc.

Precedence (last writer wins, per key):
  1. hardcoded default
  2. env var (REFLECT_WAKE_MAX_TURNS / REFLECT_WAKE_MAX_USD_BUDGET)
  3. per-track config.yaml wake_budget.{max_turns, max_usd}

Implements design.wake-budget-configurability~457b4173.
"""
from __future__ import annotations

import os
import sys
from typing import Mapping, Tuple


DEFAULT_MAX_TURNS: int = 500
DEFAULT_MAX_BUDGET_USD: float = 10.00

ENV_VAR_MAX_TURNS = "REFLECT_WAKE_MAX_TURNS"
ENV_VAR_MAX_USD = "REFLECT_WAKE_MAX_USD_BUDGET"

# Source labels returned alongside each resolved cap. Stable; surfaced
# in the wake-startup header so a wake can see why it has the cap it
# has.
SOURCE_DEFAULT = "default"
SOURCE_ENV = "env"
SOURCE_TRACK = "track"


def _read_positive_int(env: Mapping[str, str], key: str) -> int | None:
    """Read a positive integer from env. Returns None on missing/invalid/<=0."""
    val = env.get(key)
    if val is None or val == "":
        return None
    try:
        n = int(val)
    except (ValueError, TypeError):
        print(
            f"⚠️  wake_budget: invalid {key}={val!r} (not an int); ignoring",
            file=sys.stderr,
        )
        return None
    if n <= 0:
        print(
            f"⚠️  wake_budget: invalid {key}={val!r} (must be > 0); ignoring",
            file=sys.stderr,
        )
        return None
    return n


def _read_positive_float(env: Mapping[str, str], key: str) -> float | None:
    """Read a positive float from env. Returns None on missing/invalid/<=0."""
    val = env.get(key)
    if val is None or val == "":
        return None
    try:
        f = float(val)
    except (ValueError, TypeError):
        print(
            f"⚠️  wake_budget: invalid {key}={val!r} (not a number); ignoring",
            file=sys.stderr,
        )
        return None
    if f <= 0:
        print(
            f"⚠️  wake_budget: invalid {key}={val!r} (must be > 0); ignoring",
            file=sys.stderr,
        )
        return None
    return f


def resolve_budget_caps(
    track_config: dict | None = None,
    env: Mapping[str, str] | None = None,
    default_max_turns: int = DEFAULT_MAX_TURNS,
    default_max_budget_usd: float = DEFAULT_MAX_BUDGET_USD,
) -> Tuple[int, str, float, str]:
    """Resolve (max_turns, turns_source, max_budget_usd, usd_source).

    Args:
        track_config: parsed per-track config.yaml (or {} if absent). Looks
            for a top-level ``wake_budget`` mapping with optional
            ``max_turns`` (int) and ``max_usd`` (number) keys.
        env: process environment mapping (defaults to ``os.environ``).
        default_max_turns: hardcoded default turn cap.
        default_max_budget_usd: hardcoded default USD cap.

    Returns:
        Four-tuple ``(max_turns, turns_source, max_budget_usd, usd_source)``.
        Source labels are one of ``"default"``, ``"env"``, ``"track"``.

    Behavior on malformed input:
        Invalid env values log a warning to stderr and fall through to the
        prior tier. Invalid track values are silently ignored (the watcher
        re-reads config.yaml on every wake; a noisy track-level warning
        would re-fire every wake).
    """
    env = env if env is not None else os.environ
    track_config = track_config or {}

    max_turns = default_max_turns
    turns_source = SOURCE_DEFAULT
    max_usd = default_max_budget_usd
    usd_source = SOURCE_DEFAULT

    # Tier 2: env vars
    env_turns = _read_positive_int(env, ENV_VAR_MAX_TURNS)
    if env_turns is not None:
        max_turns = env_turns
        turns_source = SOURCE_ENV

    env_usd = _read_positive_float(env, ENV_VAR_MAX_USD)
    if env_usd is not None:
        max_usd = env_usd
        usd_source = SOURCE_ENV

    # Tier 3: per-track config.yaml wake_budget.*
    wb = track_config.get("wake_budget") if isinstance(track_config, dict) else None
    if isinstance(wb, dict):
        track_turns = wb.get("max_turns")
        if isinstance(track_turns, bool):
            track_turns = None  # bool is a subclass of int — reject
        if isinstance(track_turns, (int, float)) and int(track_turns) > 0:
            max_turns = int(track_turns)
            turns_source = SOURCE_TRACK

        track_usd = wb.get("max_usd")
        if isinstance(track_usd, bool):
            track_usd = None
        if isinstance(track_usd, (int, float)) and float(track_usd) > 0:
            max_usd = float(track_usd)
            usd_source = SOURCE_TRACK

    return max_turns, turns_source, max_usd, usd_source
