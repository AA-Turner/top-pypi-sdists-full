# <!-- @scry.entry
# id: code.model-ladder~d5688d5e
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:model-ladder"
#   - "model-ladder"
#   - "topic:wake-model"
#   - "wake-model"
#   - "topic:planner"
#   - "planner"
#   - "scope:lib"
#   - "lib"
# summary: >
#   Parses the model ladder a wake's model is picked from: the box
#   default in agent/runtime/model-ladder.yaml and an optional
#   model_ladder: block in a track's config.yaml (rungs, floor, ceiling,
#   start). Gives the ordered rungs with their use_when notes, the floor
#   and ceiling as indexes, and clamp(), which holds a pick to one rung
#   from the previous model and inside the floor and ceiling. A rung may
#   name a non-Claude provider; the default ladder has none. Haiku 5.5
#   is refused. Also: model ladder, rungs, floor, ceiling, start rung,
#   one-step limit, clamp rung, load_ladder, Rung, Ladder, use_when,
#   claude-haiku-5-5 refused, non-Claude rung, planner-wake-model.
# rationale: >
#   The planner needs one place that says which models a track may be
#   moved between and how far one wake may move, so the pick and the
#   tests share one reading of the config.
# applies: >
#   changing the model ladder format, adding a rung rule, reading a
#   track's allowed models, writing a model_ladder override
# seeded_questions:
#   - "How is the model ladder parsed?"
#   - "What stops the planner jumping two rungs?"
#   - "load_ladder floor ceiling"
#   - "Can a track add a non-Claude model to its ladder?"
# depends_on:
#   - "internal.model-ladder-default~451c4024"
# @scry.entry.end -->
"""The model ladder: which models a wake may run on, in which order.

Box default: ``agent/runtime/model-ladder.yaml``. A track overrides it
with a ``model_ladder:`` mapping in its ``config.yaml``::

    model_ladder:
      rungs:                  # optional; replaces the whole ladder
        - model: claude-haiku-4-5
          use_when: lookups and status checks
        - {model: claude-sonnet-5-5, use_when: ordinary build work}
        - claude-fable-5-2     # a bare string is a rung with no note
      floor: claude-sonnet-5-5    # never pick below this
      ceiling: claude-opus-5-5    # never pick above this
      start: claude-sonnet-5-5    # the rung a track begins on

A rung's ``provider`` is ``anthropic`` unless it says otherwise; a rung
with another provider is a non-Claude rung. The format holds one, and
the default ladder has none. Nothing here raises on bad config: a
problem is dropped and named in ``Ladder.problems``.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from agent.lib.roots import policy_file

CLAUDE_PROVIDER = "anthropic"

# Refused on every ladder: it answers HTTP 429 on every call through the
# box's Claude login (lesson.claude-haiku-5-5-429-on-oauth-proxy~e549441a).
# Haiku 4.5 is the only Haiku.
_REFUSED_PREFIXES = ("claude-haiku-5",)

# What the code falls back to when model-ladder.yaml is missing or has no
# usable rung. tests/test_model_ladder.py keeps it equal to the yaml.
BUILTIN_RUNGS: tuple[tuple[str, str], ...] = (
    ("claude-haiku-4-5", "Informational or mechanical work."),
    ("claude-sonnet-5-5", "Ordinary build and fix work."),
    ("claude-opus-5-5", "Hard or wide work."),
)
BUILTIN_START = "claude-sonnet-5-5"


@dataclass(frozen=True)
class Rung:
    model: str
    use_when: str = ""
    provider: str = CLAUDE_PROVIDER

    @property
    def is_claude(self) -> bool:
        return self.provider == CLAUDE_PROVIDER


@dataclass
class Ladder:
    rungs: list[Rung]
    floor: int = 0
    ceiling: int = 0
    start: int = 0
    problems: list[str] = field(default_factory=list)
    source: str = "default"  # "default" or "track"

    def __post_init__(self) -> None:
        if not self.ceiling:
            self.ceiling = len(self.rungs) - 1

    @property
    def models(self) -> list[str]:
        return [r.model for r in self.rungs]

    def index(self, model: str | None) -> int | None:
        """Index of ``model`` on the ladder, or None when it is not on it."""
        for i, r in enumerate(self.rungs):
            if r.model == model:
                return i
        return None

    def allowed(self, prev: int) -> list[int]:
        """The rungs one wake may pick, given the previous rung: at most
        one step either way, inside the floor and ceiling."""
        lo, hi = clamp_index(prev - 1, self), clamp_index(prev + 1, self)
        return list(range(lo, hi + 1))


def clamp_index(want: int, ladder: Ladder) -> int:
    """Hold an index inside the track's floor and ceiling."""
    return max(ladder.floor, min(ladder.ceiling, want))


def clamp(want: int, prev: int, ladder: Ladder) -> int:
    """The index a pick ends on: one step from ``prev`` at most, and
    inside the floor and ceiling. The floor and ceiling win when
    ``prev`` itself lies outside them (a changed config)."""
    stepped = max(prev - 1, min(prev + 1, want))
    return clamp_index(stepped, ladder)


def _is_refused(model: str) -> bool:
    return any(model.startswith(p) for p in _REFUSED_PREFIXES)


def parse_rungs(raw: Any, problems: list[str]) -> list[Rung]:
    """Rungs from a YAML list; a bad entry is dropped and named."""
    rungs: list[Rung] = []
    if not isinstance(raw, list):
        if raw is not None:
            problems.append("rungs is not a list")
        return rungs
    seen: set[str] = set()
    for i, item in enumerate(raw):
        if isinstance(item, str):
            item = {"model": item}
        if not isinstance(item, dict):
            problems.append(f"rung {i} is not a string or mapping")
            continue
        model = str(item.get("model") or "").strip()
        provider = str(item.get("provider") or CLAUDE_PROVIDER).strip().lower()
        if not model:
            problems.append(f"rung {i} has no model")
        elif provider == CLAUDE_PROVIDER and not model.startswith("claude-"):
            problems.append(f"rung {model!r}: an anthropic rung is a claude- id")
        elif provider == CLAUDE_PROVIDER and _is_refused(model):
            problems.append(f"rung {model!r} refused: Haiku 5.5 returns 429 here")
        elif model in seen:
            problems.append(f"rung {model!r} listed twice")
        else:
            seen.add(model)
            rungs.append(Rung(model, str(item.get("use_when") or "").strip(),
                              provider))
    return rungs


def _load_yaml(path: Path) -> dict:
    try:
        data = yaml.safe_load(path.read_text())
    except Exception:  # noqa: BLE001 - missing or unreadable counts as none
        return {}
    return data if isinstance(data, dict) else {}


def box_ladder_path(project_root: Path | None = None) -> Path:
    root = project_root
    if root is None:
        env = os.environ.get("REFLECT_PROJECT_ROOT", "").strip()
        root = Path(env) if env else None
    return policy_file("model-ladder.yaml", root)


def _bound(raw: Any, name: str, rungs: list[Rung], problems: list[str],
           default: int) -> int:
    if raw in (None, ""):
        return default
    model = str(raw).strip()
    for i, r in enumerate(rungs):
        if r.model == model:
            return i
    problems.append(f"{name} {model!r} is not a rung of the ladder")
    return default


def _build(spec: dict, rungs: list[Rung], problems: list[str],
           source: str, default_start: str) -> Ladder:
    floor = _bound(spec.get("floor"), "floor", rungs, problems, 0)
    ceiling = _bound(spec.get("ceiling"), "ceiling", rungs, problems,
                     len(rungs) - 1)
    if floor > ceiling:
        problems.append("floor is above ceiling; both ignored")
        floor, ceiling = 0, len(rungs) - 1
    names = [r.model for r in rungs]
    start_model = str(spec.get("start") or default_start).strip()
    if spec.get("start") and start_model not in names:
        problems.append(f"start {start_model!r} is not a rung of the ladder")
    start = names.index(start_model) if start_model in names else min(
        len(rungs) - 1, max(0, len(rungs) // 2))
    ladder = Ladder(rungs, floor, ceiling, 0, problems, source)
    ladder.start = clamp_index(start, ladder)
    return ladder


def load_ladder(
    track_dir: Path | None = None, project_root: Path | None = None
) -> Ladder:
    """The ladder for a track: its own ``model_ladder:`` over the box
    default. Never raises."""
    problems: list[str] = []
    box = _load_yaml(box_ladder_path(project_root))
    box_rungs = parse_rungs(box.get("rungs"), problems)
    if not box_rungs:
        problems.append("model-ladder.yaml has no usable rung; built-in used")
        box_rungs = [Rung(m, u) for m, u in BUILTIN_RUNGS]
    box_start = str(box.get("start") or BUILTIN_START)

    override: dict = {}
    if track_dir is not None:
        cfg = _load_yaml(Path(track_dir) / "config.yaml")
        raw = cfg.get("model_ladder")
        override = raw if isinstance(raw, dict) else {}
    if not override:
        return _build({}, box_rungs, problems, "default", box_start)

    rungs = box_rungs
    if "rungs" in override:
        own = parse_rungs(override.get("rungs"), problems)
        if own:
            rungs = own
        else:
            problems.append("track rungs unusable; box ladder used")
    return _build(override, rungs, problems, "track", box_start)
