"""Agent roster engine — origin + roster group for every agent definition.

Strategy lives in ``defaults/skills/_meta/agent-roster/config/roster.yaml``
(Rule 12): which SHIPPED agents count as teammates a person hands work to,
and what a user-created bot starts with. This module is the pure engine:
it reads the YAML through the skill loader, resolves each agent's
``origin`` (``user`` | ``shipped``) and ``roster_group`` (``user`` |
``teammate`` | ``system``), and fails OPEN when the YAML is absent — every
shipped agent becomes a teammate and nothing is hidden.

Origin resolution, in priority order:

1. The file's own ``origin:`` frontmatter — written by the create route,
   the ``create_agent`` tool and the CLI (``user``). Authoritative even
   when the key collides with a shipped name the user deleted earlier.
2. The key matches a shipped default (``defaults/vault/agents/*.md``) →
   ``shipped``.
3. Anything else → ``user`` (a hand-written vault agent is the user's).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

log = logging.getLogger(__name__)

_SKILL = "agent-roster"
_CONFIG = "roster.yaml"

ORIGIN_USER = "user"
ORIGIN_SHIPPED = "shipped"
GROUP_USER = "user"
GROUP_TEAMMATE = "teammate"
GROUP_SYSTEM = "system"

_VALID_ORIGINS = frozenset({ORIGIN_USER, ORIGIN_SHIPPED})


@dataclass(frozen=True)
class RosterConfig:
    """Parsed roster strategy. ``loaded`` is False on the fail-open path."""

    teammates: frozenset[str] = field(default_factory=frozenset)
    user_bot_defaults: dict[str, str] = field(default_factory=dict)
    loaded: bool = False

    def default_for(self, key: str) -> str:
        """A user-bot default for ``key`` (``access`` / ``model_tier`` /
        ``status``), or ``""`` when the roster does not define one — the
        caller then falls back to the request schema's own default."""
        value = self.user_bot_defaults.get(key, "")
        return value if isinstance(value, str) else ""


def load_roster(skill_loader: object | None) -> RosterConfig:
    """Read ``roster.yaml`` through the skill loader. Never raises.

    ``skill_loader`` may be None (tests, embedded use) or may lack
    ``load_skill_config_file`` — both yield the fail-open config.
    """
    loader_fn = getattr(skill_loader, "load_skill_config_file", None)
    if loader_fn is None:
        return RosterConfig()
    try:
        raw = loader_fn(_SKILL, _CONFIG)
    except Exception:
        log.warning("agent-roster: roster.yaml unreadable — failing open (all shipped agents are teammates)")
        return RosterConfig()
    if not isinstance(raw, dict):
        log.warning("agent-roster: roster.yaml missing or not a mapping — failing open (all shipped agents are teammates)")
        return RosterConfig()

    teammates_raw = raw.get("teammates")
    teammates: set[str] = set()
    if isinstance(teammates_raw, list):
        teammates = {t.strip() for t in teammates_raw if isinstance(t, str) and t.strip()}

    defaults_raw = raw.get("user_bot_defaults")
    defaults: dict[str, str] = {}
    if isinstance(defaults_raw, dict):
        for k, v in defaults_raw.items():
            if isinstance(k, str) and isinstance(v, str) and v.strip():
                defaults[k.strip()] = v.strip()

    return RosterConfig(teammates=frozenset(teammates), user_bot_defaults=defaults, loaded=True)


@lru_cache(maxsize=1)
def shipped_agent_keys() -> frozenset[str]:
    """Keys (file stems) of the agent definitions this build ships.

    Cached for the process lifetime — the shipped set only changes with a
    release. Empty when the defaults dir cannot be resolved (a broken
    install), in which case every agent resolves to ``user`` rather than
    guessing.
    """
    try:
        from agntspace.setup.init import _find_defaults_dir

        agents_dir: Path = _find_defaults_dir() / "vault" / "agents"
    except Exception:
        return frozenset()
    if not agents_dir.is_dir():
        return frozenset()
    return frozenset(p.stem for p in agents_dir.glob("*.md"))


def resolve_origin(key: str, meta_origin: object, shipped: frozenset[str] | None = None) -> str:
    """``user`` or ``shipped`` for one agent (see module docstring)."""
    if isinstance(meta_origin, str) and meta_origin.strip().lower() in _VALID_ORIGINS:
        return meta_origin.strip().lower()
    shipped_set = shipped if shipped is not None else shipped_agent_keys()
    return ORIGIN_SHIPPED if key in shipped_set else ORIGIN_USER


def resolve_group(key: str, origin: str, roster: RosterConfig) -> str:
    """``user`` | ``teammate`` | ``system``.

    Fail-open: with no loaded roster every shipped agent is a teammate, so
    a missing YAML can never make an agent disappear behind a collapsed
    group.
    """
    if origin == ORIGIN_USER:
        return GROUP_USER
    if not roster.loaded:
        return GROUP_TEAMMATE
    return GROUP_TEAMMATE if key in roster.teammates else GROUP_SYSTEM
