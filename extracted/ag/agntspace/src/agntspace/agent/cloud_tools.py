"""Narrow the tool list a CLOUD model is offered on a main-agent turn.

The main agent used to send every contract-allowed tool on every cloud call:
218 tools, about 53,000 tokens, measured on the owner's vault (2026-12-12),
against about 47,000 tokens of average chat input. Provider prompt caching
does not help: chat turns are hours apart and a cache lasts minutes, so 28 of
31 chat calls in 30 days were cold. Subagents and local models were already
narrowed by namespace; this module does the same for the main agent's cloud
turns, behind ``[agent] narrow_cloud_tools`` (off by default).

What a narrowed turn offers:

- the always-on namespaces and the unlisted ("misc") tools,
- the namespaces the current message and the last few user messages match
  (``NamespaceResolver.select_relevant`` - the scorer subagents use),
- tools the caller names explicitly (the semantic candidates, which work in
  any language),
- the namespace of the module the chat started from,
- ``request_tools``, whose description lists the namespaces left out.

Calling ``request_tools`` records the namespaces for the turn; the loop calls
:func:`widen` before its next round and those tools are offered from then on.
The loop treats a call to a tool it did not offer as a hallucination, so
without this a turn narrowed too far would lose its tools and the agent would
say it cannot do something it can (Rule 16).

The values (how many past user messages count, how many namespaces) live in
``_meta/tool-namespaces/config/namespaces.yaml`` under ``cloud_narrowing``.
"""

from __future__ import annotations

import contextvars
import logging
from collections.abc import Iterable
from typing import Any

log = logging.getLogger(__name__)

REQUEST_TOOL = "request_tools"
SKILL = "tool-namespaces"
CONFIG_FILE = "namespaces.yaml"
CONFIG_BLOCK = "cloud_narrowing"

# The namespaces ``request_tools`` asked for on the current turn. The set is
# created at turn start and mutated in place, so a handler that runs in a
# worker thread (a copied context) still adds to the turn's own set. None =
# no narrowed turn is running, and the tool refuses.
_requested: contextvars.ContextVar[set[str] | None] = contextvars.ContextVar(
    "agntspace_requested_tool_namespaces", default=None,
)


def begin_turn(*, narrowed: bool) -> None:
    """Start a turn: a fresh request set when the turn is narrowed, else None,
    so a request left over from an earlier turn can never widen this one."""
    _requested.set(set() if narrowed else None)


def record_request(namespaces: Iterable[str]) -> bool:
    """Add namespaces to the current turn's request. False when no narrowed
    turn is running (every tool is already offered)."""
    current = _requested.get()
    if current is None:
        return False
    current.update(namespaces)
    return True


def requested_namespaces() -> frozenset[str]:
    current = _requested.get()
    return frozenset(current) if current else frozenset()


def load_config(skill_loader: Any) -> dict[str, Any]:
    """The ``cloud_narrowing`` block; ``{}`` when it cannot be read."""
    if skill_loader is None or not hasattr(skill_loader, "load_skill_config_file"):
        return {}
    try:
        data = skill_loader.load_skill_config_file(SKILL, CONFIG_FILE)
    except Exception:
        log.debug("cloud tool narrowing: namespaces.yaml unreadable", exc_info=True)
        return {}
    block = data.get(CONFIG_BLOCK) if isinstance(data, dict) else None
    return block if isinstance(block, dict) else {}


def int_setting(cfg: dict[str, Any], key: str, default: int) -> int:
    try:
        value = int(cfg.get(key, default))
    except (TypeError, ValueError):
        return default
    return value if value >= 0 else default


def without_request_tool(tool_defs: list[dict] | None) -> list[dict] | None:
    """The list with ``request_tools`` removed: offered only on a narrowed turn."""
    if not tool_defs:
        return tool_defs
    return [d for d in tool_defs if d.get("name") != REQUEST_TOOL]


def _with_menu(request_def: dict, resolver: Any, left_out: Iterable[str]) -> dict:
    """``request_tools`` with the namespaces left out listed in its description."""
    lines = []
    for name in sorted(left_out):
        desc = (getattr(resolver, "namespace_descriptions", {}) or {}).get(name, "")
        lines.append(f"- {name}: {desc}" if desc else f"- {name}")
    out = dict(request_def)
    out["description"] = (
        str(request_def.get("description") or "").rstrip()
        + "\n\nNot offered on this turn:\n" + "\n".join(lines)
    )
    return out


def narrow(
    tool_defs: list[dict] | None,
    *,
    resolver: Any,
    texts: Iterable[str],
    module: str = "",
    extra_names: Iterable[str] = (),
    top_k: int | None = None,
) -> list[dict] | None:
    """The tools a narrowed cloud turn is offered (see the module docstring).
    Returns the input unchanged when there is no resolver or no tools."""
    if not tool_defs or resolver is None:
        return tool_defs
    text = "\n".join(t for t in texts if t)
    selected = set(resolver.select_relevant(text, top_k=top_k))
    if module and module in (getattr(resolver, "namespace_descriptions", {}) or {}):
        selected.add(module)
    keep = set(extra_names)
    out: list[dict] = []
    left_out: set[str] = set()
    request_def: dict | None = None
    for d in tool_defs:
        name = str(d.get("name") or "")
        if name == REQUEST_TOOL:
            request_def = d
            continue
        namespace = resolver.namespace_for(name)
        if namespace in selected or name in keep:
            out.append(d)
        else:
            left_out.add(namespace)
    if request_def is not None and left_out:
        out.append(_with_menu(request_def, resolver, left_out))
    return out


def widen(
    current: list[dict] | None,
    full: list[dict] | None,
    resolver: Any,
) -> list[dict] | None:
    """``current`` plus the tools of every namespace requested this turn, or
    None when nothing new was requested (the caller keeps its list)."""
    names = requested_namespaces()
    if not names or not full or resolver is None:
        return None
    have = {d.get("name") for d in (current or [])}
    added = [
        d for d in full
        if d.get("name") not in have and resolver.namespace_for(str(d.get("name") or "")) in names
    ]
    if not added:
        return None
    return list(current or []) + added
