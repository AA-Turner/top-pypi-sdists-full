"""Rewind a Session in place, for every host that serves `app_server/branching/rewind`.

A rewind removes one user message and everything after it, from the model context and from the
public history, and keeps the Session ID. A host reads its public history with `plan_rewind()`
and hands the plan to `SessionRuntime.rewind()`, which places the cut in Core's conversation
with `locate_cut()`, has Core cut its own conversation in place, and publishes the rewind in the
same commit. Core keeps everything else it holds: imported system messages, instructions notes
and their keys, and its counters. The host keeps only identity, idempotency and error reporting.

Core keeps no history entry IDs, so the cut is found by position: the user messages the public
history shows since the latest compaction are lined up with the last ones Core holds. A message
whose Turn was skipped, cancelled or failed may be missing from Core, as when a `pre_agent_turn`
Hook skipped it; any other is there, perhaps rewritten by a Hook. A rewind to a message Core
never held cuts just before the next one it holds. When the messages can line up in more than
one way that places the cut differently, the rewind is rejected rather than cutting in a guessed
place. A compaction rebuilds Core's conversation, so a rewind cannot go back past one.
"""

import json
from collections.abc import Sequence
from dataclasses import dataclass

from ...app_server.session.models.content import ContentBlock, TextContentBlock
from ...app_server.session.models.history import (
    AgentContextMessageHistoryEntry,
    AgentResultContextMessageHistoryEntry,
    CapabilityContextMessageHistoryEntry,
    CheckpointHistoryEntry,
    HistoryEntry,
    InputContextMessageHistoryEntry,
    MessageHistoryEntry,
    ToolCallHistoryEntry,
    ToolResultHistoryEntry,
)
from ...app_server.session.models.state import (
    CancelledTermination,
    CompletedTermination,
    FailedTermination,
    TurnState,
)
from ...app_server.session.transport import SessionRewindRejectedCode
from ...core import protocol as core_protocol
from ..content import to_session_content
from ..processes import background_process_id
from .preview import first_prompt_preview


class RewindRefusedError(ValueError):
    """The rewind cannot cut at this entry; nothing was changed."""

    def __init__(self, code: SessionRewindRejectedCode, message: str) -> None:
        super().__init__(message)
        self.code: SessionRewindRejectedCode = code


@dataclass(frozen=True)
class RewindPlan:
    """Where a rewind cuts, read from the public history before it changes."""

    anchor: MessageHistoryEntry
    # Lowest history index removed (may precede `anchor.index` for pre-turn hook notices).
    from_index: int
    # The Turns left with no entry, in history order.
    removed_turn_ids: tuple[str, ...]
    # The messages Core may hold as user messages since the latest compaction, or since the
    # start, in history order, the anchor among them.
    core_user_messages: tuple["CoreUserMessage", ...]
    # Whether the Session compacted before the anchor. Core then also holds the user messages
    # its summary carries, before the ones above.
    compacted: bool
    # Whether a `pre_agent_turn` Hook may have rewritten a user message, so that Core holds it
    # with other content.
    rewrites_possible: bool
    # The capability sources whose message the rewind removes from the model, each with its
    # last message the rewind keeps, or None: the next Turn tells the model what it no longer
    # holds about them.
    removed_capability_sources: dict[str, str | None]
    # The Session's preview once rewound: its first prompt that the rewind keeps, or empty when
    # it keeps none.
    kept_preview: str
    # Background processes whose `process.start` tool result lies in the removed history.
    removed_process_ids: frozenset[str] = frozenset()
    # `(action_id, call_id)` pairs from removed `process.start` entries, so starts abandoned before
    # returning a `processId` still resolve to their deterministic process IDs.
    removed_process_start_calls: tuple[tuple[str, str], ...] = ()
    post_compaction_turn_ids: frozenset[str] = frozenset()

    def removed_process_ids_for(self, session_id: str) -> frozenset[str]:
        if not self.removed_process_start_calls:
            return self.removed_process_ids
        return self.removed_process_ids | frozenset(
            background_process_id(session_id, action_id, call_id)
            for action_id, call_id in self.removed_process_start_calls
        )


@dataclass(frozen=True)
class CoreUserMessage:
    """A public history entry Core may hold as a user message."""

    entry_id: str
    # The user's content; None for an agent message, whose content Core renders differently.
    content: list[ContentBlock] | None
    # Whether its Turn was skipped, cancelled or failed, which may have happened before Core took
    # the message. Core holds any other, perhaps rewritten by a Hook.
    may_be_missing: bool
    # How many context messages were sent with it: Core holds them just before it.
    context_messages: int
    # For an agent's message or a child's result, what Core's rendering of it holds: the
    # sender's agent path, and its text when it has one. Empty for a user message.
    agent_marks: tuple[str, ...] = ()
    turn_id: str | None = None


@dataclass(frozen=True)
class ConversationCut:
    """Where Core cuts its conversation, counted from its end, as Core's rewind takes it."""

    # The user messages Core holds from the anchor on. Zero when Core never held the anchor
    # nor any later one: the cut is then at the end.
    user_messages: int
    context_messages: int


def plan_rewind(
    history: Sequence[HistoryEntry],
    turns: Sequence[TurnState],
    before_message_entry_id: str,
    *,
    rewrites_possible: bool = True,
) -> RewindPlan:
    """Plan a rewind to just before the user message `before_message_entry_id`.

    `rewrites_possible` says whether the Session has a `pre_agent_turn` Hook, which may have
    given Core other content for a user message than the history shows.

    Raises `RewindRefusedError` when the entry is unknown, is not a user message, or comes
    before the latest compaction.
    """

    entries = sorted(history, key=lambda entry: entry.index)
    position = next(
        (index for index, entry in enumerate(entries) if entry.id == before_message_entry_id),
        None,
    )
    if position is None:
        raise RewindRefusedError(
            "unknown_entry", f"The Session has no history entry {before_message_entry_id!r}"
        )
    anchor = entries[position]
    if not _is_user_message(anchor):
        raise RewindRefusedError(
            "not_a_user_message",
            f"History entry {before_message_entry_id!r} is not a user message",
        )
    assert isinstance(anchor, MessageHistoryEntry)
    anchor_turn = next((turn for turn in turns if turn.id == anchor.turn_id), None)
    cut_position = position
    if (
        anchor.turn_id is not None
        and anchor_turn is not None
        and anchor_turn.history_entry_ids
        and anchor_turn.history_entry_ids[0] == anchor.id
    ):
        anchor_turn_ids = set(anchor_turn.history_entry_ids)
        cut_position = min(
            (idx for idx, entry in enumerate(entries[:position]) if entry.id in anchor_turn_ids),
            default=position,
        )
    removed = entries[cut_position:]
    if any(_is_compaction(entry) for entry in removed):
        raise RewindRefusedError(
            "before_compaction",
            "A rewind cannot go back before the Session's latest compaction",
        )
    kept_ids = {entry.id for entry in entries[:cut_position]}
    removed_turn_ids = tuple(
        turn.id
        for turn in turns
        if turn.history_entry_ids and not kept_ids.intersection(turn.history_entry_ids)
    )
    unfinished_turn_ids = {turn.id for turn in turns if _ended_early(turn)}
    compactions = [index for index, entry in enumerate(entries) if _is_compaction(entry)]
    since = compactions[-1] + 1 if compactions else 0
    pre_compaction_turn_ids = {
        entry.turn_id for entry in entries[:since] if entry.turn_id is not None
    }
    post_compaction_turn_ids = (
        frozenset(
            entry.turn_id
            for entry in entries[since:]
            if entry.turn_id is not None and entry.turn_id not in pre_compaction_turn_ids
        )
        if compactions
        else frozenset()
    )
    removed_process_ids, removed_process_start_calls = _removed_process_starts(entries, removed)
    return RewindPlan(
        anchor=anchor,
        from_index=entries[cut_position].index,
        removed_turn_ids=removed_turn_ids,
        core_user_messages=tuple(
            CoreUserMessage(
                entry_id=entry.id,
                content=entry.content if isinstance(entry, MessageHistoryEntry) else None,
                # An agent's message that arrives while the Session works reaches Core as a
                # notification, which Core holds apart from user messages.
                may_be_missing=not isinstance(entry, MessageHistoryEntry)
                or entry.turn_id in unfinished_turn_ids,
                agent_marks=_agent_marks(entry),
                context_messages=_context_messages_after(entries, since + offset),
                turn_id=entry.turn_id,
            )
            for offset, entry in enumerate(entries[since:])
            if _is_core_user_message(entry)
        ),
        compacted=bool(compactions),
        rewrites_possible=rewrites_possible,
        removed_capability_sources=_kept_capability_texts(entries[:cut_position], removed),
        kept_preview=first_prompt_preview(entries[:cut_position]),
        removed_process_ids=removed_process_ids,
        removed_process_start_calls=removed_process_start_calls,
        post_compaction_turn_ids=post_compaction_turn_ids,
    )


def _tool_entry_action_id(entry_id: str, suffix: str) -> str | None:
    if not entry_id.startswith("history:") or not entry_id.endswith(suffix):
        return None
    action_id = entry_id[len("history:") : -len(suffix)]
    if not action_id or ":tool:" in action_id or action_id.endswith(":settled"):
        return None
    return action_id


def _removed_process_starts(
    entries: Sequence[HistoryEntry], removed: Sequence[HistoryEntry]
) -> tuple[frozenset[str], tuple[tuple[str, str], ...]]:
    start_call_ids = {
        entry.tool_call_id
        for entry in entries
        if isinstance(entry, ToolCallHistoryEntry) and entry.name == "process.start"
    }
    process_ids: set[str] = set()
    start_calls: set[tuple[str, str]] = set()
    for entry in removed:
        if isinstance(entry, ToolCallHistoryEntry) and entry.name == "process.start":
            action_id = _tool_entry_action_id(entry.id, ":call")
            if action_id is not None:
                start_calls.add((action_id, entry.tool_call_id))
            continue
        if not isinstance(entry, ToolResultHistoryEntry):
            continue
        is_start = entry.name == "process.start" or (
            entry.name is None and entry.tool_call_id in start_call_ids
        )
        if not is_start:
            continue
        if isinstance(entry.result, dict):
            process_id = entry.result.get("processId")
            if isinstance(process_id, str) and process_id:
                process_ids.add(process_id)
        action_id = _tool_entry_action_id(entry.id, ":result")
        if action_id is not None:
            start_calls.add((action_id, entry.tool_call_id))
    return frozenset(process_ids), tuple(sorted(start_calls))


def locate_cut(seed: core_protocol.ConversationSeed, plan: RewindPlan) -> ConversationCut:
    """Place the plan's cut in Core's conversation, exported as `seed`.

    Every way the public user messages can line up with the last ones Core holds is tried; a
    message whose Turn was skipped, cancelled or failed may also be missing. A held message has
    Core's content, unless a Hook may have rewritten it: when the Session has a
    `pre_agent_turn` Hook, or when no line-up has the same content everywhere, as after a
    rewriting Hook was removed. Without a compaction, every message Core holds must line up. A
    rewind to a message Core never held cuts at the next one it holds; the context messages
    sent with each of them go too, since Core keeps the context of a message a Hook skipped.
    Raises `RewindRefusedError` when no line-up exists, or when the first ones found place the
    cut differently: guessing could cut a message the history keeps.
    """

    held = [
        (item.message, item.turn_id)
        for item in seed.messages
        if item.source == "history"
        and isinstance(item.message, core_protocol.UserMessage)
        and not item.message.context
    ]
    messages = plan.core_user_messages
    anchor = next(
        (index for index, message in enumerate(messages) if message.entry_id == plan.anchor.id),
        None,
    )
    if anchor is None:
        raise not_in_model_context(plan)
    contents = [to_session_content(message.content) for message, _ in held]
    texts = [
        "".join(
            block.text
            for block in message.content
            if isinstance(block, core_protocol.TextContentBlock)
        )
        for message, _ in held
    ]
    held_turn_ids = [turn_id for _, turn_id in held]
    cuts = (
        set()
        if plan.rewrites_possible
        else _cuts(
            contents,
            texts,
            held_turn_ids,
            messages,
            anchor,
            compacted=plan.compacted,
            post_compaction_turn_ids=plan.post_compaction_turn_ids,
            exact=True,
        )
    ) or _cuts(
        contents,
        texts,
        held_turn_ids,
        messages,
        anchor,
        compacted=plan.compacted,
        post_compaction_turn_ids=plan.post_compaction_turn_ids,
        exact=False,
    )
    if len(cuts) != 1:
        raise not_in_model_context(plan)
    return cuts.pop()


def _cuts(
    held: Sequence[list[ContentBlock]],
    held_texts: Sequence[str],
    held_turn_ids: Sequence[str | None],
    messages: Sequence[CoreUserMessage],
    anchor: int,
    *,
    compacted: bool,
    post_compaction_turn_ids: frozenset[str],
    exact: bool,
) -> set[ConversationCut]:
    """The cuts the line-ups place: one is the answer, more are ambiguous, none is no line-up.

    Two tables of how many Core messages can remain, one built forward over the messages
    before the anchor and one backward over the rest, keep the work at messages times Core
    messages however many messages may be missing. That still grows with the square of a long
    conversation, so the Runtime runs the walk off the event loop.
    """

    def options(index: int, remaining: int) -> list[tuple[int, bool]]:
        """How message `index` lines up with Core's first `remaining` messages: the messages
        left before it, and whether it is held."""
        message = messages[index]
        found: list[tuple[int, bool]] = []
        if message.may_be_missing:
            found.append((remaining, False))
        slot = remaining - 1
        held_turn_id = held_turn_ids[slot] if remaining else None
        turn_matches = (
            message.turn_id is None or held_turn_id is None or message.turn_id == held_turn_id
        )
        if (
            remaining
            and turn_matches
            and (
                _holds(held_texts[slot], message.agent_marks)
                if message.content is None
                else held[slot] == message.content
                # A Hook rewrites a user's input, never into an agent's message.
                or (not exact and slot not in agent_slots)
            )
        ):
            found.append((slot, True))
        return found

    # Core messages that render one of the agents' entries.
    agent_slots = {
        slot
        for slot, text in enumerate(held_texts)
        if any(
            message.content is None and _holds(text, message.agent_marks) for message in messages
        )
    }

    # before[count]: each number of Core messages the first `count` messages can line up
    # with. Each message takes at most one, so without a compaction the first `count` take at
    # most `count`.
    max_carried = next(
        (slot for slot, turn_id in enumerate(held_turn_ids) if turn_id in post_compaction_turn_ids),
        len(held),
    )
    before = [set(range(max_carried + 1)) if compacted else {0}]
    for count in range(1, anchor + 1):
        previous = before[count - 1]
        before.append(
            {
                remaining
                for remaining in range(min(len(held), max(previous) + 1) + 1)
                if any(left in previous for left, _ in options(count - 1, remaining))
            }
            if previous
            else set()
        )
    # after[count]: each number of Core messages left once the messages from `count` on, to
    # the end, have lined up with Core's last ones.
    after: dict[int, set[int]] = {len(messages): {len(held)}}
    for count in range(len(messages), anchor, -1):
        after[count - 1] = {
            left for remaining in after[count] for left, _ in options(count - 1, remaining)
        }
    boundaries = after[anchor] & before[anchor]
    if len(boundaries) != 1:
        return {
            ConversationCut(user_messages=len(held) - remaining, context_messages=0)
            for remaining in boundaries
        }
    (remaining,) = boundaries
    # The cut takes the context messages of the first message it removes that Core holds, and
    # of the messages before it that Core never held: Core keeps the context a skipped Turn
    # came with. Those messages are a run that may be missing, from the anchor on.
    context_counts: set[int] = set()
    skipped_context = 0
    for index in range(anchor, len(messages)):
        if (remaining + 1) in after[index + 1] and (remaining, True) in options(
            index, remaining + 1
        ):
            context_counts.add(skipped_context + messages[index].context_messages)
        if not messages[index].may_be_missing:
            break
        skipped_context += messages[index].context_messages
    else:
        if remaining == len(held):
            context_counts.add(skipped_context)
    return {
        ConversationCut(user_messages=len(held) - remaining, context_messages=count)
        for count in context_counts
    }


def _agent_marks(entry: HistoryEntry) -> tuple[str, ...]:
    """What Core's rendering of an agent's message or of a child's result holds: its header
    names the sender's agent path followed by a colon, so a path does not match a longer one
    that starts with it, then comes the text. Empty for any other entry.

    A message's text is kept as it is, and so is a result's first text; a result without text
    has only the path.
    """
    if isinstance(entry, AgentContextMessageHistoryEntry):
        return (f"{entry.source.agent_path}:", "".join(block.text for block in entry.content))
    if isinstance(entry, AgentResultContextMessageHistoryEntry):
        output = getattr(entry.termination, "output", None)
        for block in output if isinstance(output, list) else []:
            text = block.get("text") if isinstance(block, dict) else None
            if isinstance(text, str) and text:
                return (f"{entry.source.agent_path}:", text)
        return (f"{entry.source.agent_path}:",)
    return ()


def _holds(held_text: str, marks: tuple[str, ...]) -> bool:
    """Whether a message Core holds has every mark, as written or JSON-escaped: Core renders a
    result's text as written, but an older Core rendered the whole output as JSON, and a
    conversation saved then keeps that text."""
    return all(
        mark in held_text or json.dumps(mark, ensure_ascii=False)[1:-1] in held_text
        for mark in marks
    )


def _kept_capability_texts(
    kept: Sequence[HistoryEntry], removed: Sequence[HistoryEntry]
) -> dict[str, str | None]:
    """For each source whose message the rewind removes, the text of its last kept message."""
    last_kept: dict[str, str] = {}
    for entry in kept:
        if isinstance(entry, CapabilityContextMessageHistoryEntry):
            last_kept[entry.source_id] = " ".join(
                block.text for block in entry.content if isinstance(block, TextContentBlock)
            )
    return {
        entry.source_id: last_kept.get(entry.source_id)
        for entry in removed
        if isinstance(entry, CapabilityContextMessageHistoryEntry)
    }


def _context_messages_after(entries: Sequence[HistoryEntry], position: int) -> int:
    """How many context messages directly follow the user message at `position`, in its Turn."""
    message = entries[position]
    count = 0
    for entry in entries[position + 1 :]:
        if not (
            isinstance(
                entry, InputContextMessageHistoryEntry | CapabilityContextMessageHistoryEntry
            )
            and entry.turn_id == message.turn_id
        ):
            break
        count += 1
    return count


def _is_user_message(entry: HistoryEntry) -> bool:
    return isinstance(entry, MessageHistoryEntry) and entry.role == "user"


def _is_core_user_message(entry: HistoryEntry) -> bool:
    """Whether Core holds the entry as a user message that is not context."""
    return _is_user_message(entry) or isinstance(
        entry, AgentContextMessageHistoryEntry | AgentResultContextMessageHistoryEntry
    )


def _ended_early(turn: TurnState) -> bool:
    """Whether the Turn was skipped, cancelled or failed: a `pre_agent_turn` Hook may have
    stopped it before Core took its message, as can a cancel or a failure of that Hook. A
    `pre_llm_call` Hook skips a Turn whose message Core holds, the same way."""
    termination = turn.termination
    if isinstance(termination, CompletedTermination):
        return termination.stop_reason == "skipped"
    return isinstance(termination, CancelledTermination | FailedTermination)


def _is_compaction(entry: HistoryEntry) -> bool:
    """Whether the entry is a compaction that rebuilt Core's conversation.

    A failed or cancelled compaction leaves the conversation as it was, so it is no wall; an
    entry without an outcome counts as one.
    """
    if not (isinstance(entry, CheckpointHistoryEntry) and entry.checkpoint_kind == "compaction"):
        return False
    details = entry.details if isinstance(entry.details, dict) else {}
    return details.get("outcome") not in ("failed", "cancelled")


def not_in_model_context(plan: RewindPlan, *, reason: str | None = None) -> RewindRefusedError:
    """The refusal of a cut the model context does not place, with Core's `reason` if any."""
    return RewindRefusedError(
        "not_in_model_context",
        f"User message {plan.anchor.id!r} cannot be rewound: the model context does not hold it "
        "where the conversation shows it, as after a Hook rewrote or skipped it, or a compaction "
        "kept messages with the same text. Send a new message or fork the Session instead."
        + (f" Core: {reason}" if reason else ""),
    )


__all__ = [
    "ConversationCut",
    "CoreUserMessage",
    "RewindPlan",
    "RewindRefusedError",
    "locate_cut",
    "not_in_model_context",
    "plan_rewind",
]
