"""Agent definition writes — ONE create path for the route, the chat tool and the CLI.

A user-created agent ("bot" in the A0 program name) is an agent definition under ``system/agents/<key>.md``: frontmatter
(title, role, status, access, skills, modules, model_tier, origin, …) plus
``## Personality`` / ``## Capabilities`` / ``## Boundaries`` sections. Three
surfaces create one — ``POST /api/orchestrator/agents`` (UI + CLI, Rule 8/24),
the ``create_agent`` agent tool (Rule 25) — and they MUST agree on the key
derivation, the collision check, the roster defaults and the ``origin: user``
stamp, so all of them call :func:`create_agent_definition`.

The write goes through ``VaultWriter.awrite`` with whatever authorization the
caller holds: the route passes ``contract_action="delegate_task"`` (its
contract-middleware classification), the tool passes the same action the
agent loop authorized before running it. A caller outside any correlation
scope (tests, init) needs neither — the guard's "internal" case.
"""

from __future__ import annotations

from typing import Any

from agntspace.agent.roster import ORIGIN_USER, load_roster
from agntspace.text.slug import ascii_slug
from agntspace.vault.reader import dump_frontmatter

AGENT_KEY_MAX_LEN = 60

REASON_UNAVAILABLE = "unavailable"
REASON_INVALID_NAME = "invalid_name"
REASON_INVALID_JOB = "invalid_job"
REASON_DUPLICATE = "duplicate"


def agent_key_from_name(name: str) -> str:
    """Filesystem + registry key for an agent name.

    Shared ASCII slug (accents FOLD, never delete — "Åsa" → "asa", not "sa"),
    capped at :data:`AGENT_KEY_MAX_LEN`. Empty when the name carries no
    letters or digits at all; the caller reports that as ``invalid_name``
    rather than minting a hash key nobody can type in chat.
    """
    return ascii_slug(name or "", max_len=AGENT_KEY_MAX_LEN, empty_fallback="")


def build_agent_md(
    *,
    name: str,
    role: str,
    status: str,
    access: str,
    skills: list[str] | None,
    personality: str = "",
    capabilities: str = "",
    boundaries: str = "",
    modules: list[str] | None = None,
    execution_backend: str = "native",
    existing_meta: dict | None = None,
    extra_meta: dict[str, Any] | None = None,
) -> str:
    """Render the markdown for an agent definition.

    ``existing_meta`` (the current file's frontmatter, on update) is carried
    through for every key the caller does not manage — model_tier, type, team,
    workflows, allowed_tools, origin and anything a user added by hand. The
    managed keys overwrite; ``modules`` is managed only when it is not None
    (None = keep the file's value, [] = clear). ``extra_meta`` sets keys the
    create path owns (``origin``, a roster ``model_tier``) — falsy values are
    skipped so a missing roster default never writes an empty key.
    """
    sections = []
    if personality.strip():
        sections.append(f"## Personality\n\n{personality.strip()}")
    if capabilities.strip():
        sections.append(f"## Capabilities\n\n{capabilities.strip()}")
    if boundaries.strip():
        sections.append(f"## Boundaries\n\n{boundaries.strip()}")
    body_text = "\n\n".join(sections)

    meta: dict = dict(existing_meta or {})
    meta.update(
        {
            "title": name,
            "role": role,
            "status": status,
            "skills": list(skills or []),
            "access": access,
            "execution_backend": execution_backend,
        }
    )
    if modules is not None:
        cleaned = [m.strip() for m in modules if isinstance(m, str) and m.strip()]
        if cleaned:
            meta["modules"] = cleaned
        else:
            meta.pop("modules", None)
    for k, v in (extra_meta or {}).items():
        if v:
            meta[k] = v
    return dump_frontmatter(meta, body_text)


async def create_agent_definition(
    *,
    orchestrator: Any,
    writer: Any,
    name: str,
    role: str,
    personality: str = "",
    capabilities: str = "",
    boundaries: str = "",
    skills: list[str] | None = None,
    access: str = "",
    status: str = "",
    modules: list[str] | None = None,
    execution_backend: str = "native",
    contract_action: str | None = None,
    trust_reason: str | None = None,
) -> dict[str, Any]:
    """Create an agent. Returns ``{ok: True, key, name, role, access, path}`` or
    ``{ok: False, reason, message}`` with a SPECIFIC reason (Rule 16/26):
    ``unavailable`` (no roster in this process), ``invalid_name``,
    ``invalid_job``, ``duplicate`` (carries the colliding ``key``).

    Never raises for a user-shaped mistake; the caller chooses the HTTP code
    or the tool result. Stamps ``origin: user`` and applies the roster's
    ``user_bot_defaults`` for every field the caller left blank.
    """
    if orchestrator is None or writer is None:
        return {
            "ok": False,
            "reason": REASON_UNAVAILABLE,
            "message": "The agent roster is not available in this process.",
        }
    name = (name or "").strip()
    role = (role or "").strip()
    if not name:
        return {"ok": False, "reason": REASON_INVALID_NAME, "message": "An agent needs a name."}
    if not role:
        return {
            "ok": False,
            "reason": REASON_INVALID_JOB,
            "message": "An agent needs a job — one responsibility, e.g. 'Competitive research'.",
        }
    key = agent_key_from_name(name)
    if not key:
        return {
            "ok": False,
            "reason": REASON_INVALID_NAME,
            "message": f"'{name}' has no letters or digits that can form a key.",
        }
    if key in orchestrator.agents:
        return {
            "ok": False,
            "reason": REASON_DUPLICATE,
            "key": key,
            "message": f"An agent with the key '{key}' already exists — pick another name or edit that one.",
        }

    roster = load_roster(getattr(orchestrator, "skill_loader", None))
    access_tier = (access or "").strip() or roster.default_for("access") or "read-only"
    status_value = (status or "").strip() or roster.default_for("status") or "active"
    extra: dict[str, Any] = {
        "origin": ORIGIN_USER,
        "model_tier": roster.default_for("model_tier"),
    }

    content = build_agent_md(
        name=name,
        role=role,
        status=status_value,
        access=access_tier,
        skills=skills,
        personality=personality or "",
        capabilities=capabilities or "",
        boundaries=boundaries or "",
        modules=modules,
        execution_backend=execution_backend,
        extra_meta=extra,
    )
    rel = f"system/agents/{key}.md"
    await writer.awrite(rel, content, contract_action=contract_action, trust_reason=trust_reason)
    orchestrator.load_agents()
    return {"ok": True, "key": key, "name": name, "role": role, "access": access_tier, "path": rel}
