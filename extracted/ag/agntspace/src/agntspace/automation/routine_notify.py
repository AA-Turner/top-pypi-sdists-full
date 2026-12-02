"""Passive routines: a routine posts only when its run found something.

The strategy (the modes, the default, the instruction asking for a verdict)
lives in ``_meta/routine-notify/config/notify.yaml``. This module only reads
the verdict the routine's agent gave: the LAST line of the reply that is a
JSON object with a boolean ``finding``. It is never a keyword match, so it
works in any language the agent replies in.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

ALWAYS = "always"
ON_FINDING = "on_finding"


@dataclass(frozen=True)
class NotifyPolicy:
    modes: tuple[str, ...]
    default_mode: str
    on_finding_instruction: str

    def mode(self, value: str | None) -> str:
        """The routine's mode: its own when it is a known one, else the default."""
        text = (value or "").strip()
        return text if text in self.modes else self.default_mode


def load_policy(config: dict[str, Any] | None) -> NotifyPolicy | None:
    """The policy from notify.yaml, or None when the file is missing or incomplete.

    None makes a passive routine post every run (the runner says so in the
    run's history) instead of guessing an instruction the YAML did not give.
    """
    if not isinstance(config, dict):
        return None
    modes = config.get("modes")
    default = config.get("default_mode")
    instruction = config.get("on_finding_instruction")
    if not isinstance(modes, list) or not all(isinstance(m, str) for m in modes):
        return None
    if not isinstance(default, str) or default not in modes:
        return None
    if not isinstance(instruction, str) or not instruction.strip():
        return None
    return NotifyPolicy(tuple(modes), default, instruction.strip())


def read_verdict(content: str) -> tuple[bool | None, str]:
    """``(finding, reply without the verdict line)``.

    ``finding`` is None when no line of the reply is a JSON object with a
    boolean ``finding``; the reply is then returned unchanged.
    """
    lines = (content or "").splitlines()
    for index in range(len(lines) - 1, -1, -1):
        line = lines[index].strip().strip("`").strip()
        if not (line.startswith("{") and line.endswith("}")):
            continue
        try:
            parsed = json.loads(line)
        except ValueError:
            continue
        if isinstance(parsed, dict) and isinstance(parsed.get("finding"), bool):
            body = "\n".join(lines[:index] + lines[index + 1:]).strip()
            return parsed["finding"], body
    return None, content


def choose_mode(policy: NotifyPolicy | None, value: str | None) -> str:
    """The mode to store for a new or edited routine. A blank value is the
    policy's default; an unknown one raises ValueError naming the known modes.
    Shared by the routes and the agent's routine tools."""
    modes = policy.modes if policy is not None else (ALWAYS, ON_FINDING)
    text = (value or "").strip()
    if not text:
        return policy.default_mode if policy is not None else ALWAYS
    if text not in modes:
        raise ValueError(f"notify must be one of {', '.join(modes)}, not {text!r}")
    return text
