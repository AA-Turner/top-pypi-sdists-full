"""Group threads (bots B5, 2026-09-06) — the engine pieces every layer shares.

A group thread is an ordinary conversation with PARTICIPANTS: a JSON list of
agent keys on the row (`conversations.participants`). The thread's bound
`agent_key` stays the default responder; participants are the roster the
`@Name` router accepts for that thread and the set an in-thread dispatch may
address. `@Name` of an active non-participant joins it (Grok's "@mention
brings one in").

Agent→agent talk is a DISPATCH, not a channel: `delegate_to_subagent` to a
participant runs the same gate, trust and contract as today, and its reply
is persisted as an assistant message stamped
``provenance={"kind": "agent_dispatch", "agent_key": B, "from": A}`` and pushed
to the open socket, so the user sees B answer in the thread with B's chip.
B's text is assistant text: it never reaches the confirmation classifier
(only the live principal message is classified, at turn start).

The bounds are strategy and live in `_meta/group-threads/config/threads.yaml`
(Rule 12): how deep a dispatch chain may nest and how many dispatches one
turn may make. Exceeding either is a Rule-26 refusal with the bound named,
recorded as a blocked decision row — a loop A→B→A is allowed within the
bound; the bound is what stops it, not a name check (design note
`tasks/plan-b5-group-threads.md`, D7).
"""

from __future__ import annotations

import contextlib
import contextvars
import json
import logging
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

log = logging.getLogger(__name__)

SKILL = "group-threads"
CONFIG = "threads.yaml"

# How deep the CURRENT dispatch chain is (0 = the turn itself). Incremented
# around every `_dispatch_with_tools` frame; a ContextVar, so a background
# spawn inherits the value at spawn time and a nested sync dispatch sees its
# parent's.
_DEPTH: contextvars.ContextVar[int] = contextvars.ContextVar("agntspace_dispatch_depth", default=0)
# Dispatches made so far in THIS turn (reset at every chat-turn start).
_TURN_DISPATCHES: contextvars.ContextVar[int] = contextvars.ContextVar("agntspace_turn_dispatches", default=0)
# Whether a turn's budget is open in this context. A chat turn opens one at its
# start; outside a turn, every top-level dispatch is its own unit of work and
# opens (then closes) its own — see `dispatch_unit`.
_TURN_OPEN: contextvars.ContextVar[bool] = contextvars.ContextVar("agntspace_turn_open", default=False)

PROVENANCE_KIND = "agent_dispatch"


@dataclass(frozen=True)
class GroupThreadPolicy:
    max_dispatch_depth: int = 3
    max_dispatches_per_turn: int = 8
    render_dispatch_replies: bool = True
    loaded: bool = False


def load_policy(skill_loader: Any) -> GroupThreadPolicy:
    """The YAML policy, or the shipped defaults when it cannot be read (the
    defaults ARE the shipped file's values — a missing file changes nothing,
    and `loaded` says which it was)."""
    if skill_loader is None:
        return GroupThreadPolicy()
    try:
        raw = skill_loader.load_skill_config_file(SKILL, CONFIG)
    except Exception:  # noqa: BLE001
        return GroupThreadPolicy()
    if not isinstance(raw, dict):
        return GroupThreadPolicy()
    try:
        return GroupThreadPolicy(
            max_dispatch_depth=max(1, int(raw.get("max_dispatch_depth", 3))),
            max_dispatches_per_turn=max(1, int(raw.get("max_dispatches_per_turn", 8))),
            render_dispatch_replies=bool(raw.get("render_dispatch_replies", True)),
            loaded=True,
        )
    except (TypeError, ValueError):
        return GroupThreadPolicy()


# ── depth + budget ──────────────────────────────────────────────────────
def current_depth() -> int:
    return _DEPTH.get()


@contextlib.contextmanager
def dispatch_level() -> Iterator[int]:
    """One nesting level deeper for the duration of a dispatch frame."""
    token = _DEPTH.set(_DEPTH.get() + 1)
    try:
        yield _DEPTH.get()
    finally:
        _DEPTH.reset(token)


def reset_turn_budget() -> None:
    """A chat turn starts: a fresh budget that every dispatch in the turn shares.

    Deliberately not restored at turn end: the next turn in the same task resets
    it again. The task that hosts chat turns (a socket, a request, a channel
    handler) makes no dispatch outside them.
    """
    _TURN_DISPATCHES.set(0)
    _TURN_OPEN.set(True)


@contextlib.contextmanager
def dispatch_unit() -> Iterator[None]:
    """The budget scope of one top-level dispatch made outside any turn.

    Inside an open turn this changes nothing — the dispatch counts against the
    turn. Outside one (the work queue, cron, the watcher, a workflow step), the
    dispatch is its own unit of work: it opens a fresh budget that its nested
    dispatches share, and on exit the caller's context is restored exactly.

    Without this the counter lived in the long-lived loop task that ran the
    job, so it climbed across unrelated jobs until every later dispatch in that
    process was refused (measured 2026-10-02: news ingest refused at 9, 10 …
    13 of 8, one more per retry).
    """
    if _TURN_OPEN.get():
        yield
        return
    open_token = _TURN_OPEN.set(True)
    count_token = _TURN_DISPATCHES.set(0)
    try:
        yield
    finally:
        _TURN_DISPATCHES.reset(count_token)
        _TURN_OPEN.reset(open_token)


def note_dispatch() -> int:
    n = _TURN_DISPATCHES.get() + 1
    _TURN_DISPATCHES.set(n)
    return n


class DispatchBoundExceeded(ValueError):
    """A dispatch refused by the group-thread bounds. Carries what a Rule-26
    refusal needs: WHICH bound, its value, what was asked."""

    def __init__(self, reason: str, *, bound: int, value: int, agent_name: str) -> None:
        self.reason = reason
        self.bound = bound
        self.value = value
        self.agent_name = agent_name
        super().__init__(self.rationale)

    @property
    def rationale(self) -> str:
        if self.reason == "dispatch_depth_exceeded":
            return (f"Dispatch to {self.agent_name!r} refused: the chain is already {self.value - 1} deep and the "
                    f"limit is {self.bound} (group-threads max_dispatch_depth).")
        return (f"Dispatch to {self.agent_name!r} refused: this turn has already made {self.value - 1} dispatches "
                f"and the limit is {self.bound} (group-threads max_dispatches_per_turn).")

    def as_tool_result(self) -> dict:
        return {
            "ok": False,
            "error": self.rationale + " Nothing was dispatched. Answer with what you have, or ask the user "
                     "to raise the bound in the group-threads skill config.",
            "reason": self.reason,
            "bound": self.bound,
            "value": self.value,
            "agent_name": self.agent_name,
        }


def check_bounds(policy: GroupThreadPolicy, agent_name: str, *, depth: int, count: int) -> None:
    if depth > policy.max_dispatch_depth:
        raise DispatchBoundExceeded("dispatch_depth_exceeded", bound=policy.max_dispatch_depth, value=depth, agent_name=agent_name)
    if count > policy.max_dispatches_per_turn:
        raise DispatchBoundExceeded("dispatch_budget_exceeded", bound=policy.max_dispatches_per_turn, value=count, agent_name=agent_name)


# ── participants ────────────────────────────────────────────────────────
def not_a_participant(agent_name: str, participants: list[str]) -> dict:
    return {
        "ok": False,
        "error": (f"{agent_name!r} is not a participant of this thread (participants: "
                  f"{', '.join(participants) or 'none'}). Nothing was dispatched. Ask the user to add them "
                  f"(@mention brings an agent in), or delegate outside the thread."),
        "reason": "not_a_participant",
        "agent_name": agent_name,
        "participants": list(participants),
    }


async def thread_participants(memory: Any, conversation_id: str) -> list[str]:
    """The thread's participants, ``[]`` for an ordinary conversation or when
    the store cannot answer (never raises — a read failure must not turn a
    plain delegation into a refusal)."""
    if memory is None or not conversation_id:
        return []
    try:
        rows = await memory.get_participants(conversation_id)
    except Exception:  # noqa: BLE001
        return []
    return [str(k) for k in (rows or []) if k]


async def ensure_participant(memory: Any, conversation_id: str, agent_key: str, *, activity: Any = None, source: str = "mention") -> bool:
    """Add ``agent_key`` to the thread when it is not yet a participant
    (True when it joined). `@Name` brings an agent in; a plain turn does not
    touch the roster."""
    if memory is None or not conversation_id or not agent_key:
        return False
    try:
        added = bool(await memory.add_participant(conversation_id, agent_key))
    except Exception:  # noqa: BLE001
        log.debug("participant join failed for %s in %s", agent_key, conversation_id, exc_info=True)
        return False
    if added and activity is not None:
        with contextlib.suppress(Exception):
            activity.log(
                category="user" if source == "mention" else "system",
                action="conversation_participant_added",
                summary=f"Agent {agent_key} joined the thread ({source})",
                details={"conversation_id": conversation_id, "agent_key": agent_key, "source": source},
                importance="low",
            )
    return added


def participants_note(participants: list[str], names: dict[str, str], bound: str) -> str:
    """The ambient line the responding agent sees: who is in the thread and
    how to bring one in — so routing is a lookup, never a guess."""
    if not participants:
        return ""
    parts = []
    for key in participants:
        label = names.get(key) or key
        parts.append(f"{label} (`{key}`)" + (" — the thread's default responder" if key == bound else ""))
    return (
        "# Thread participants\n"
        + "\n".join(f"- {p}" for p in parts)
        + "\nTo have one of them act, delegate_to_subagent to their key — the reply is shown in this thread "
          "under their name. A participant may be handed a task with hand_over_task. Anyone else must be "
          "@mentioned by the user first."
    )


# ── in-thread rendering ─────────────────────────────────────────────────
def dispatch_reply_provenance(agent_key: str, from_agent: str, correlation_id: str = "") -> dict:
    return {"kind": PROVENANCE_KIND, "agent_key": agent_key, "from": from_agent, "correlation_id": correlation_id}


async def render_dispatch_reply(
    memory: Any,
    chat_sockets: Any,
    conversation_id: str,
    *,
    agent_key: str,
    from_agent: str,
    content: str,
    correlation_id: str = "",
) -> str | None:
    """Persist B's reply as an assistant message in the thread (stamped as an
    agent dispatch) and push it to any open socket. Returns the message id, or
    None when nothing could be written (never raises — the dispatch itself
    succeeded and its result reaches the caller regardless)."""
    if memory is None or not conversation_id or not (content or "").strip():
        return None
    provenance = dispatch_reply_provenance(agent_key, from_agent, correlation_id)
    try:
        message_id = await memory.add_message(conversation_id, "assistant", content, provenance=provenance)
    except Exception:  # noqa: BLE001
        log.debug("in-thread dispatch reply not persisted for %s", conversation_id, exc_info=True)
        return None
    if chat_sockets is not None:
        with contextlib.suppress(Exception):
            await chat_sockets.push(conversation_id, {
                "type": "agent_message",
                "conversation_id": conversation_id,
                "message_id": str(message_id or uuid.uuid4().hex),
                "agent_key": agent_key,
                "from_agent": from_agent,
                "content": content,
                "provenance": provenance,
            })
    return str(message_id) if message_id else None


def parse_participants(raw: Any) -> list[str]:
    """The stored column → a clean list (a corrupt value reads as empty)."""
    if not raw:
        return []
    if isinstance(raw, list):
        items = raw
    else:
        try:
            items = json.loads(str(raw))
        except (TypeError, ValueError):
            return []
    if not isinstance(items, list):
        return []
    out: list[str] = []
    for item in items:
        key = str(item or "").strip()
        if key and key not in out:
            out.append(key)
    return out
