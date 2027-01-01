# <!-- @scry.entry
# id: code.wake-model~53d9d888
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:wake-model"
#   - "wake-model"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:estimation"
#   - "estimation"
# summary: >
#   The fleet default wake model (DEFAULT_MODEL) and track_work_model,
#   which says which model a track's wakes run on: `model:` in the
#   track's config.yaml, else the REFLECT_MODEL environment variable,
#   else DEFAULT_MODEL. The wake (agent/runtime/wake.py) takes
#   DEFAULT_MODEL from here, and the planning pass and the benchmark
#   re-estimate ask track_work_model so an estimate is looked up for the
#   model that will do the work, not for the planner's model. A small
#   module with no import of the wake, so the dispatcher can use it.
#   Also: default wake model, claude-sonnet-5-5, per-track model
#   override, which model does a track run, work model, estimate model,
#   REFLECT_MODEL fallback.
# rationale: >
#   The estimator matched analogs on the planner's model
#   (claude-haiku-4-5) because nothing outside wake.py could say which
#   model a track runs on, and importing wake.py into the dispatcher
#   runs its module-level setup.
# applies: >
#   changing the fleet default wake model, resolving which model a track
#   runs on outside a wake, estimating a deliverable for a track
# seeded_questions:
#   - "Which model does a track's wake run on?"
#   - "Where is the fleet default wake model set?"
#   - "track_work_model DEFAULT_MODEL"
# @scry.entry.end -->
"""The fleet default wake model, and which model a track's wakes run on."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Mapping

# The model a wake runs on when neither the track's config.yaml nor
# REFLECT_MODEL names one. agent/runtime/wake.py imports this name.
# 2026-12-24 ~10:00Z: originator moved every track to Fable 5.2 while its
# credits last (about seven hours); revert to "claude-sonnet-5-5" then.
# 2026-12-24 ~18:55Z: originator chose Sonnet 5.6 for the fleet ("Let's try Sonnet 5.6").
DEFAULT_MODEL: str = "claude-sonnet-5-6"


def track_work_model(
    track_dir: Path, env: Mapping[str, str] | None = None
) -> str:
    """The model this track's wakes run on.

    Same precedence as the wake's own resolution: ``model:`` in
    ``<track_dir>/config.yaml``, then the REFLECT_MODEL environment
    variable, then DEFAULT_MODEL. Never raises: a missing or unreadable
    config counts as no override.
    """
    try:
        import yaml

        cfg = yaml.safe_load((Path(track_dir) / "config.yaml").read_text()) or {}
    except Exception:  # noqa: BLE001 - no config, or not readable
        cfg = {}
    model = cfg.get("model") if isinstance(cfg, dict) else None
    if isinstance(model, str) and model.strip():
        return model.strip()
    env = os.environ if env is None else env
    return (env.get("REFLECT_MODEL") or "").strip() or DEFAULT_MODEL
