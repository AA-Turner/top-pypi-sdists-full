# @scry.entry
# id: code.shared-acts~4e3686dd
# kind: code
# status: active
# weight: 0.6
# tags: ["scope:lib", "lib", "topic:action-items", "action-items",
#        "topic:question-registry", "question-registry", "shared-acts",
#        "dashboard-restart"]
# summary: >
#   The loader of agent/runtime/shared-acts.yaml: the short list of things
#   in the world (today only dashboard-restart) that every track asking for
#   them joins as waiters on one open request. An unknown act is refused; a
#   hint only suggests. Also: shared act, act key, --act, join an existing
#   action item, duplicate restart requests, open request of an act.
# rationale: >
#   63 of 131 action items on file asked for a dashboard restart, each its
#   own card; words cannot join them safely, a key can.
# applies: >
#   adding a shared act, changing what --act accepts or when a create is
#   told to join one
# seeded_questions:
#   - "What shared acts are there?"
#   - "How do duplicate restart requests join into one?"
# implements:
#   - "design.action-items-into-question-registry~9a50d987#7"
# @scry.entry.end
"""Shared acts: one open request that everyone who needs the act waits on."""
from __future__ import annotations

import re
from pathlib import Path

import yaml
from agent.lib.roots import policy_file

PATH: Path | None = None  # set by a test; else the instance's or the packaged copy
_FIELDS = {"request", "hint"}


class UnknownAct(ValueError):
    pass


def load() -> dict[str, dict]:
    """{key: {request, hint}}. A broken entry is an error, not a skip."""
    path = PATH or policy_file("shared-acts.yaml")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    out: dict[str, dict] = {}
    for key, entry in data.items():
        if not isinstance(entry, dict) or set(entry) - _FIELDS or not str(
                entry.get("request") or "").strip():
            raise ValueError(f"{path.name}: {key} takes `request` and `hint` only")
        out[str(key)] = {"request": str(entry["request"]).strip(),
                         "hint": str(entry.get("hint") or "")}
    return out


def get(key: str) -> dict:
    """The act ``key``. A key that is not in the file is refused, so a
    misspelt one cannot start a second request."""
    acts = load()
    if key not in acts:
        raise UnknownAct(f"unknown act {key!r}: the shared acts are "
                         f"{', '.join(sorted(acts)) or 'none'} (agent/runtime/shared-acts.yaml)")
    return acts[key]


def hinted(text: str) -> list[str]:
    """The acts whose hint matches ``text``."""
    return [k for k, a in load().items()
            if a["hint"] and re.search(a["hint"], text or "", re.I)]
