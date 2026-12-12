"""Plan a fork, for every host that serves `app_server/session/fork`.

A fork copies whole Turns of a Session, through one that ended, into a new Session; the source
never changes. A host exports the source's conversation from Core (`turns: "all"`) together with
its public history and Turns, and `plan_fork()` cuts all three at the same Turn. The other rules
every host applies are here too. `fork()` takes the steps in order over the host's
`ForkPorts`: what a repeat of a key gets from its receipt (`ForkReceipt`, `repeat_answer()`),
the source it refuses (`check_fork_source()`), the cut, the configuration a patch gives
(`fork_config()`), the receipt it reserves before the start, what the fork copies
(`ForkStart`), and the start failures that refuse the fork (`fork_start_refusal()`).
`fork_continuation()` gives how the new Session continues the copied Turns. The host keeps
identity, the receipts' storage, the folder check, locking, the new Session's creation and
error reporting.

Core labels each Turn group of its conversation with the Turn's ID, and the export carries the
label on each message, so the cut needs no position: it keeps every message up to the last one
labelled with the Turn, and drops what follows, such as a running Turn, the results Core writes
to close its calls, and context waiting for the next Turn, except instructions notes, which
follow the cut (`_with_later_notes`). A Turn no label carries is explained
by the public history:

- An ended Turn after the latest compaction committed no message, so the cut stops at the label
  before it. A Session restored from a save made before Core kept labels, then run on, starts
  with unlabelled Turns: a fork after one of them is refused with `not_in_model_context` when an
  unlabelled Turn follows it, as the cut could not leave that Turn's messages out. Imported
  history also leads unlabelled, but holds no Turn: it alone refuses nothing. A message Core
  injected there, such as a compaction's summary, may belong to a Turn, so it refuses.
- A compaction before every Turn opens the conversation with its opener and its summary, the
  two messages Core always injects for it. A fork whose kept Turns recorded nothing in history
  keeps the history the lead's inputs after the summary reach, so any other injected message
  there, such as a notification or Core's shortened view of the messages it kept, could be taken
  for the summary: such a fork is refused with `not_in_model_context`. So is one whose
  conversation keeps a reply and an input after it past the summary: the compaction kept the
  last reply and what follows it, whose inputs history recorded before the compaction.
- A Turn at or before the latest compaction was merged into the compacted context, labelled with
  the Turn running or last ended when the compaction ran: a fork after such a Turn is refused
  with `before_compaction`. A fork that names no Turn, while the compaction ran during the
  running Turn, has nothing to cut until that Turn ends, so it is busy (`ForkTurnActiveError`).
- A conversation that carries no label at all was saved before Core kept labels: only the
  default cut is possible, and it copies everything while no Turn runs. A named ended Turn is
  refused with `not_in_model_context`, and a fork that names no Turn while a Turn runs after
  ended ones is busy.

Before any Turn has ended, a fork that names no Turn copies only the source's live
instructions.
"""

import itertools
from collections.abc import Awaitable, Callable, Sequence
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass, replace
from typing import Literal, Protocol, Self, assert_never

from pydantic import ConfigDict, Field, JsonValue, model_validator

from ...app_server.session.models.base import SessionModel
from ...app_server.session.models.configuration import AgentConfig, PartialAgentConfig
from ...app_server.session.models.history import (
    AgentContextMessageHistoryEntry,
    AgentResultContextMessageHistoryEntry,
    CheckpointHistoryEntry,
    HistoryEntry,
    InputContextMessageHistoryEntry,
    MessageHistoryEntry,
)
from ...app_server.session.models.state import TurnState
from ...app_server.session.procedures.session import (
    SessionForkParams,
    SessionForkResponse,
    SessionStartParams,
)
from ...app_server.session.transport import (
    ChildSessionProcedureRefusedError,
    SessionConfigRejectedCode,
    SessionForkRejectedCode,
)
from ...core import protocol as core_protocol
from ...core._native import ContextDoesNotFitError, InvalidConfigurationError
from ..agents.control_plane import SESSION_NOT_FOUND, SessionControlPlaneError
from ..completion.config import parse_completion_config
from ..completion.profile.types import ProfileError
from ..model import keep_unknown_fields
from .configuration import (
    MOVE_WRITABLE_CONFIG_FIELDS,
    WRITABLE_CONFIG_FIELDS,
    immutable_config_message,
    merge_config_patch,
    refused_config_fields,
)
from .continuation import SessionContinuation


class ForkRefusedError(ValueError):
    """The Session cannot be forked there; nothing was created."""

    def __init__(self, code: SessionForkRejectedCode, message: str) -> None:
        super().__init__(message)
        self.code: SessionForkRejectedCode = code


class ForkTurnActiveError(ValueError):
    """The Session cannot be cut until its running Turn ends; nothing was created, and the same
    request can be repeated once that Turn has ended."""

    def __init__(self, turn_id: str, message: str) -> None:
        super().__init__(message)
        self.turn_id = turn_id


@dataclass(frozen=True, slots=True)
class ForkCut:
    """What the new Session starts from: Core's conversation and the public record of the
    copied Turns. History entries and Turns keep their IDs; the event IDs of the source's log
    are dropped, as the fork has its own."""

    conversation: core_protocol.ConversationSeed
    history: tuple[HistoryEntry, ...]
    turns: tuple[TurnState, ...]


def plan_fork(
    conversation: core_protocol.ConversationSeed,
    history: Sequence[HistoryEntry],
    turns: Sequence[TurnState],
    *,
    after_turn_id: str | None,
    instruction_keys: Sequence[str],
) -> ForkCut:
    """Cut the source at `after_turn_id`, inclusive, or at its last ended Turn.

    `conversation` is Core's export of every Turn, `history` and `turns` the source's public
    record, and `instruction_keys` the keyed instructions Core holds. Raises `ForkRefusedError`
    when the source cannot be forked there, and `ForkTurnActiveError` when it can be once its
    running Turn ends. Without an ended Turn, a fork that names no Turn copies nothing but the
    source's live instructions (`_with_later_notes`).
    """
    positions = {turn.id: position for position, turn in enumerate(turns)}
    running = {turn.id for turn in turns if turn.termination is None}
    if after_turn_id is not None:
        if after_turn_id not in positions:
            raise ForkRefusedError(
                "unknown_turn", f"The Session has no Turn {after_turn_id!r} to fork after"
            )
        if after_turn_id in running:
            raise ForkRefusedError(
                "turn_not_ended", f"Turn {after_turn_id!r} has not ended, so it cannot be copied"
            )
        target = after_turn_id
    else:
        ended = [turn.id for turn in turns if turn.id not in running]
        if not ended:
            return _with_later_notes(_empty_fork(), conversation, turns, instruction_keys)
        target = ended[-1]
    labels = [message.turn_id for message in conversation.messages if message.turn_id is not None]
    if not labels:
        return _cut_unlabelled(conversation, history, turns, explicit=after_turn_id is not None)
    lead = _lead_inputs(conversation)
    cut_label = _cut_label(
        target,
        set(labels),
        history,
        turns,
        positions,
        running,
        explicit=after_turn_id is not None,
        lead_holds_turns=_lead_holds_turns(conversation, history),
    )
    kept_turns = tuple(turns[: positions[target] + 1])
    kept_ids = {turn.id for turn in kept_turns}
    if (
        not any(entry.turn_id in kept_ids for entry in history)
        and _lead_compaction(sorted(history, key=lambda entry: entry.index)) is not None
        and (_injected(lead) > _COMPACTION_INJECTIONS or _keeps_a_reply(conversation))
    ):
        # The history kept ends where the lead's inputs after the summary do.
        raise ForkRefusedError(
            "not_in_model_context",
            "The Session's conversation was compacted before its first Turn in a way its history "
            "cannot be matched with, so it can be forked only after a Turn that recorded history",
        )
    return _with_later_notes(
        ForkCut(
            conversation=_cut_conversation(conversation, cut_label),
            history=_cut_history(history, kept_turns, turns, lead),
            turns=tuple(_copied_turn(turn) for turn in kept_turns),
        ),
        conversation,
        turns,
        instruction_keys,
    )


def _with_later_notes(
    cut: ForkCut,
    conversation: core_protocol.ConversationSeed,
    turns: Sequence[TurnState],
    instruction_keys: Sequence[str],
) -> ForkCut:
    """`cut` with the instructions notes `conversation` holds after it, so the fork starts with
    the source's live instructions under their keys, as the source's next Turn reads them. The
    cut is a prefix of `conversation`; the notes after it lose their Turn labels and wait for
    the fork's first Turn.

    A change made while a Turn runs waits for that Turn's next model call and is not in the
    export yet: when the keys the notes leave live are not `instruction_keys`, the fork waits
    for the running Turn to end (`ForkTurnActiveError`).
    """
    later = [
        message.model_copy(update={"turn_index": None, "turn_id": None})
        for message in conversation.messages[len(cut.conversation.messages) :]
        if message.instructions is not None
    ]
    running = next((turn.id for turn in turns if turn.termination is None), None)
    if running is not None and _live_keys(conversation) != set(instruction_keys):
        raise ForkTurnActiveError(
            running,
            "An instructions change waits for the running Turn: fork once that Turn ends",
        )
    if not later:
        return cut
    return replace(
        cut,
        conversation=core_protocol.ConversationSeed(messages=[*cut.conversation.messages, *later]),
    )


def _cut_label(
    target: str,
    labels: set[str],
    history: Sequence[HistoryEntry],
    turns: Sequence[TurnState],
    positions: dict[str, int],
    running: set[str],
    *,
    explicit: bool,
    lead_holds_turns: bool,
) -> str | None:
    """The label the conversation is cut after, for an ended `target` Turn, or None to keep
    only what precedes every labelled group."""
    if target in labels:
        return target
    compaction = _latest_compaction(history)
    if compaction is not None and positions[target] <= _last_merged_position(
        compaction, history, positions
    ):
        if not explicit and compaction.turn_id is not None and compaction.turn_id in running:
            raise ForkTurnActiveError(
                compaction.turn_id,
                "A compaction during the running Turn merged the ended Turns into it: fork once "
                "that Turn ends",
            )
        raise ForkRefusedError(
            "before_compaction",
            f"Turn {target!r} comes before the Session's latest compaction, which merged every "
            "earlier Turn into one",
        )
    cut_label = next(
        (
            turn.id
            for turn in reversed(turns[: positions[target]])
            if turn.id in labels and turn.id not in running
        ),
        None,
    )
    if (
        cut_label is None
        and lead_holds_turns
        and _unlabelled_turn_after(target, labels, turns, positions)
    ):
        # Turns saved before Core kept labels come first: their messages lead the conversation
        # unlabelled, so a cut before the first labelled group would keep a later Turn's too.
        raise ForkRefusedError(
            "not_in_model_context",
            f"The Session's conversation holds Turns saved without Turn IDs after Turn "
            f"{target!r}, so it cannot be cut there",
        )
    return cut_label


def _lead_holds_turns(
    conversation: core_protocol.ConversationSeed, history: Sequence[HistoryEntry]
) -> bool:
    """Whether the messages before the first labelled one may belong to Turns: they hold a
    message Core injected, such as a compaction's summary or a notification, or more user or
    context messages than history recorded outside any Turn before the first one. Imported
    history alone leads with exactly its own user and context messages; Core puts context
    recorded once a Turn began in the group of the Turn that follows it, labelled or not."""
    lead = _lead_inputs(conversation)
    if any(source == "injection" and not message.context for message, source in lead):
        return True
    until = min((entry.index for entry in history if entry.turn_id is not None), default=None)
    outside_turns = sum(
        1
        for entry in history
        if entry.turn_id is None
        and (until is None or entry.index < until)
        and _is_turn_input(entry)
    )
    return len(lead) > outside_turns


def _lead_inputs(
    conversation: core_protocol.ConversationSeed,
) -> list[tuple[core_protocol.UserMessage, str]]:
    """The user and context messages before the first labelled one, with their source. Core
    injects context messages, so they count with the entries that recorded them."""
    lead: list[tuple[core_protocol.UserMessage, str]] = []
    for message in conversation.messages:
        if message.turn_id is not None:
            break
        if isinstance(message.message, core_protocol.UserMessage):
            lead.append((message.message, message.source))
    return lead


def _is_turn_input(entry: HistoryEntry) -> bool:
    """Whether the entry records an input: a user message, or context sent alone, from an
    agent, or as an agent's result."""
    return isinstance(entry, _TURN_INPUT_ENTRIES) and (
        not isinstance(entry, MessageHistoryEntry) or entry.role == "user"
    )


def _unlabelled_turn_after(
    target: str,
    labels: set[str],
    turns: Sequence[TurnState],
    positions: dict[str, int],
) -> bool:
    """Whether an unlabelled Turn follows `target`, so the conversation's unlabelled lead may
    hold its messages, even when history recorded none with its ID, as for held input."""
    following = positions[target] + 1
    return following < len(turns) and turns[following].id not in labels


# The entries a Turn's input leaves in history: a user message, or context sent alone, from an
# agent, or as an agent's result; a message entry is one only with the user role.
_TURN_INPUT_ENTRIES = (
    MessageHistoryEntry,
    InputContextMessageHistoryEntry,
    AgentContextMessageHistoryEntry,
    AgentResultContextMessageHistoryEntry,
)


def _cut_unlabelled(
    conversation: core_protocol.ConversationSeed,
    history: Sequence[HistoryEntry],
    turns: Sequence[TurnState],
    *,
    explicit: bool,
) -> ForkCut:
    """The cut of a conversation saved before Core labelled Turn groups: everything, while no
    Turn runs and none is named."""
    if explicit and turns:
        raise ForkRefusedError(
            "not_in_model_context",
            "The Session's conversation was saved without Turn IDs, so it can be forked only "
            "after its last Turn, without naming one",
        )
    running = next((turn.id for turn in turns if turn.termination is None), None)
    if running is not None:
        raise ForkTurnActiveError(
            running,
            "The Session's conversation was saved without Turn IDs, so a running Turn cannot be "
            "told apart from the ended ones: fork once it ends",
        )
    return ForkCut(
        conversation=conversation,
        history=_renumbered(list(history)),
        turns=tuple(_copied_turn(turn) for turn in turns),
    )


def _latest_compaction(history: Sequence[HistoryEntry]) -> CheckpointHistoryEntry | None:
    """The latest compaction that rebuilt Core's conversation; a failed or cancelled one left it
    as it was."""
    for entry in sorted(history, key=lambda entry: entry.index, reverse=True):
        if isinstance(entry, CheckpointHistoryEntry) and _is_compaction(entry):
            return entry
    return None


def _is_compaction(entry: HistoryEntry) -> bool:
    """Whether the entry is a compaction that rebuilt Core's conversation; a failed or cancelled
    one left it as it was."""
    if not (isinstance(entry, CheckpointHistoryEntry) and entry.checkpoint_kind == "compaction"):
        return False
    details = entry.details if isinstance(entry.details, dict) else {}
    return details.get("outcome") not in ("failed", "cancelled")


def _last_merged_position(
    compaction: CheckpointHistoryEntry,
    history: Sequence[HistoryEntry],
    positions: dict[str, int],
) -> int:
    """The position of the last Turn the compaction merged: the Turn it ran in, or the last one
    with an entry before it."""
    if compaction.turn_id is not None and compaction.turn_id in positions:
        return positions[compaction.turn_id]
    return max(
        (
            positions[entry.turn_id]
            for entry in history
            if entry.index < compaction.index
            and entry.turn_id is not None
            and entry.turn_id in positions
        ),
        default=-1,
    )


def _cut_conversation(
    conversation: core_protocol.ConversationSeed, cut_label: str | None
) -> core_protocol.ConversationSeed:
    messages = conversation.messages
    if cut_label is None:
        end = next(
            (index for index, message in enumerate(messages) if message.turn_id is not None),
            len(messages),
        )
    else:
        end = max(
            index + 1 for index, message in enumerate(messages) if message.turn_id == cut_label
        )
    return core_protocol.ConversationSeed(messages=list(messages[:end]))


def _live_keys(conversation: core_protocol.ConversationSeed) -> set[str]:
    """The keys whose newest note in `conversation` sets text."""
    newest: dict[str, bool] = {}
    for message in conversation.messages:
        if message.instructions is not None:
            newest[message.instructions.key] = message.instructions.kind != "delete"
    return {key for key, live in newest.items() if live}


def _cut_history(
    history: Sequence[HistoryEntry],
    kept_turns: Sequence[TurnState],
    turns: Sequence[TurnState],
    lead: Sequence[tuple[core_protocol.UserMessage, str]],
) -> tuple[HistoryEntry, ...]:
    """The entries of the kept Turns and those between them.

    The first entries of no Turn, as far as the conversation's unlabelled `lead` holds them,
    lead the conversation, which every cut keeps. Other entries of no Turn after the last kept
    Turn's are dropped: context waiting for the next Turn, which the conversation drops too, and
    checkpoints that changed no message it keeps, such as a compaction that failed or a model
    change. A compaction the copied context holds is kept.
    """
    kept_ids = {turn.id for turn in kept_turns}
    later_ids = {turn.id for turn in turns} - kept_ids
    entries = sorted(history, key=lambda entry: entry.index)
    boundary = min(
        (entry.index for entry in entries if entry.turn_id in later_ids),
        default=None,
    )
    last_kept = max(
        (entry.index for entry in entries if entry.turn_id in kept_ids),
        default=-1,
    )
    last_kept = max(last_kept, _lead_end(entries, lead))
    kept: list[HistoryEntry] = []
    for entry in entries:
        if boundary is not None and entry.index >= boundary:
            break
        if entry.turn_id in later_ids:
            continue
        if entry.turn_id is None and entry.index > last_kept and not _is_compaction(entry):
            continue
        kept.append(entry)
    return _renumbered(kept)


def _lead_end(
    entries: Sequence[HistoryEntry], lead: Sequence[tuple[core_protocol.UserMessage, str]]
) -> int:
    """The index of the last entry of no Turn that the conversation's unlabelled `lead` holds.

    Those are the entries before any Turn's, up to, but not including, the first input entry
    past the lead's inputs: a user message or context entry; any other message Core injected has
    no input entry of its own. A compaction before them all replaced what came before it with its
    summary, so the lead holds everything up to it, and only the inputs after the summary count
    from there.
    """
    before_turns = list(itertools.takewhile(lambda entry: entry.turn_id is None, entries))
    compaction = _lead_compaction(entries)
    end = compaction.index if compaction is not None else -1
    if compaction is not None:
        # The summary is the last message Core injected: when this decides the cut, `plan_fork`
        # refused a lead holding any other after the compaction's opener and summary.
        summary = max(
            (
                position
                for position, (message, source) in enumerate(lead)
                if _is_injected(message, source)
            ),
            default=-1,
        )
        lead = lead[summary + 1 :]
    inputs = sum(1 for message, source in lead if source != "injection" or message.context)
    seen = 0
    for entry in before_turns:
        if entry.index <= end:
            continue
        if _is_turn_input(entry):
            if seen == inputs:
                break
            seen += 1
        end = entry.index
    return end


def _lead_compaction(entries: Sequence[HistoryEntry]) -> HistoryEntry | None:
    """The latest compaction before every Turn's entry, in `entries` sorted by index."""
    before_turns = itertools.takewhile(lambda entry: entry.turn_id is None, entries)
    return next((entry for entry in reversed(list(before_turns)) if _is_compaction(entry)), None)


def _keeps_a_reply(conversation: core_protocol.ConversationSeed) -> bool:
    """Whether an input follows a reply after the last message Core injected before the first
    labelled one: a compaction kept the last reply and what follows it after its summary, and
    history recorded those inputs before the compaction, not after it. A kept reply with no
    input after it shifts nothing."""
    lead = list(itertools.takewhile(lambda message: message.turn_id is None, conversation.messages))
    summary = max(
        (
            position
            for position, message in enumerate(lead)
            if isinstance(message.message, core_protocol.UserMessage)
            and _is_injected(message.message, message.source)
        ),
        default=-1,
    )
    replied = False
    for message in lead[summary + 1 :]:
        if not isinstance(message.message, core_protocol.UserMessage):
            replied = True
        elif replied:
            return True
    return False


def _is_injected(message: core_protocol.UserMessage, source: str) -> bool:
    """Whether Core injected the message itself, outside context: no input entry records it."""
    return source == "injection" and not message.context


def _injected(lead: Sequence[tuple[core_protocol.UserMessage, str]]) -> int:
    return sum(1 for message, source in lead if _is_injected(message, source))


# The messages Core always injects when it compacts: an opener before the user messages it
# carries, and the summary after them. A lead holding more, such as a notification or Core's
# shortened view of the messages it kept, is refused, as the summary cannot be told among them.
_COMPACTION_INJECTIONS = 2


def _renumbered(entries: list[HistoryEntry]) -> tuple[HistoryEntry, ...]:
    return tuple(
        entry.model_copy(deep=True, update={"index": index}) for index, entry in enumerate(entries)
    )


def _empty_fork() -> ForkCut:
    """A new Session that copies nothing, built for each call so that no two forks share
    a mutable conversation."""
    return ForkCut(conversation=core_protocol.ConversationSeed(messages=[]), history=(), turns=())


def _copied_turn(turn: TurnState) -> TurnState:
    return turn.model_copy(
        deep=True, update={"started_after_event_id": None, "terminated_event_id": None}
    )


class ForkConfigRejectedError(ValueError):
    """The fork's configuration is refused; nothing was created."""

    def __init__(
        self,
        message: str,
        *,
        code: SessionConfigRejectedCode | str,
        fields: tuple[str, ...] = (),
    ) -> None:
        super().__init__(message)
        self.code: SessionConfigRejectedCode | str = code
        self.fields = fields


def check_fork_source(parent_session_id: str | None, *, backend: str) -> None:
    """Refuse a subagent's Session as a fork's source, with `ChildSessionProcedureRefusedError`:
    a fork is a new root Session, and a subagent's conversation belongs to its parent's tree."""
    if parent_session_id is not None:
        raise ChildSessionProcedureRefusedError(method="app_server/session/fork", backend=backend)


async def fork_config(
    current: AgentConfig,
    patch: PartialAgentConfig | None,
    *,
    move: Callable[[str, str], Awaitable[str | None]] | None,
) -> AgentConfig:
    """`current` with the fork's `patch` merged over it, refused as a `config/write` of it is.

    `move` is the host's check of a changed `workdir`, as a move checks it: it returns the
    folder the fork runs in, or None for the source's, under any path. A host that does not bind
    each root Session to the folder its configuration names passes None, and a changed
    `workdir` is then refused as immutable. A move also lets the fork take what the new folder
    holds. Raises `ForkConfigRejectedError` (`invalid_config`, `immutable_field`); a folder
    `move` refuses raises the host's own `invalid_workdir` refusal, unchanged.
    """
    if patch is None:
        return current.model_copy(deep=True)
    try:
        # A client cannot send a newer build's fields it does not know: keep them (ADR 0050).
        written = keep_unknown_fields(merge_config_patch(current, patch), current, nested=True)
        # A merged model may keep a key only the old provider takes, which the new one refuses.
        if patch.completion is not None:
            parse_completion_config(written.completion)
        if patch.compaction_completion is not None and written.compaction_completion is not None:
            parse_completion_config(written.compaction_completion)
    except ValueError as error:
        raise ForkConfigRejectedError(
            f"The fork's agentConfig patch does not give a valid configuration: {error}",
            code="invalid_config",
        ) from error
    moves = False
    if (
        move is not None
        and current.workdir is not None
        and written.workdir is not None
        and written.workdir != current.workdir
    ):
        moved = await move(current.workdir, written.workdir)
        written = written.model_copy(update={"workdir": moved or current.workdir})
        moves = moved is not None
    writable = WRITABLE_CONFIG_FIELDS
    if moves:
        writable = WRITABLE_CONFIG_FIELDS | MOVE_WRITABLE_CONFIG_FIELDS
    refused = refused_config_fields(current, written, writable=writable)
    if refused:
        raise ForkConfigRejectedError(
            immutable_config_message(refused),
            code="immutable_field",
            fields=refused,
        )
    return written


def fork_start_refusal(error: Exception) -> ForkConfigRejectedError | None:
    """The refusal a fork's failed start answers with, or None for a failure that is not one."""
    if isinstance(error, ContextDoesNotFitError):
        return ForkConfigRejectedError(
            f"The fork's model cannot hold the copied context: {error}",
            code="context_does_not_fit",
        )
    # A model setting the profile refuses, or a Core configuration error, which names the Core
    # setting it concerns: the fork's configuration cannot run.
    if isinstance(error, ProfileError | InvalidConfigurationError):
        return ForkConfigRejectedError(
            f"The fork's configuration cannot run: {error}", code="invalid_config"
        )
    return None


class ForkRefusal(SessionModel):
    """The `SessionConfigRejectedError` a fork's start ended with, returned to every repeat."""

    model_config = ConfigDict(frozen=True)

    message: str
    code: str
    fields: tuple[str, ...] = ()


class ForkReceipt(SessionModel):
    """How far the fork a key names got: its Session ID was reserved, the fork was created, or
    its start was refused. A repeat of the key gets that fork or that refusal, whatever its own
    request says (ADR 0049). A host keeps it, before it creates the fork, where a repeat finds
    it."""

    model_config = ConfigDict(frozen=True)

    session_id: str
    step: Literal["reserved", "created", "refused"]
    refusal: ForkRefusal | None = Field(default=None, exclude_if=lambda value: value is None)

    @model_validator(mode="after")
    def _refused_has_its_refusal(self) -> Self:
        if (self.step == "refused") != (self.refusal is not None):
            raise ValueError("only a refused fork receipt holds a refusal, and it must hold one")
        return self


type RepeatAnswer = Literal["refusal", "fork", "deleted", "create"]
"""What a repeat of a fork's key gets from its receipt:

- `refusal`: the `SessionConfigRejectedError` the fork's start ended with;
- `fork`: the fork. A `reserved` receipt then becomes `created`, so a later deletion of the
  fork answers `deleted`;
- `deleted`: `SESSION_NOT_FOUND`, as the fork this key created no longer exists; it is never
  created again;
- `create`: the fork is created under the reserved ID, cut and configured by the repeat's own
  request: a stop came before the fork was created, or before its state was saved. A fork
  deleted while its receipt still said `reserved` cannot be told from one never created.
"""


def repeat_answer(receipt: ForkReceipt, *, fork_exists: bool) -> RepeatAnswer:
    """What a repeat of the key that kept `receipt` gets, as `RepeatAnswer` describes."""
    if receipt.refusal is not None:
        return "refusal"
    if fork_exists:
        return "fork"
    if receipt.step == "created":
        return "deleted"
    return "create"


@dataclass(frozen=True)
class ForkStart:
    """The new Session a fork starts: `session_id`, from `params`, seeded with `seed`.

    `params` runs the fork's configuration with the source's Session inputs; the fork keeps
    neither the source's start keyed instructions nor its parent: its live ones come in
    `seed`. A host starts it from the source's definition, as the application assembled it,
    under that configuration.
    `retries_unsaved` is set for a fork its key reserved before, whose earlier start may have
    stopped before it saved what a read of it needs.
    """

    session_id: str
    params: SessionStartParams
    seed: ForkCut
    retries_unsaved: bool


def fork_continuation(seed: ForkCut, *, session_id: str) -> SessionContinuation:
    """How the fork `session_id` continues the Turns `seed` copies: under its own ID epoch, so
    the IDs it counts never repeat the copied entries' IDs, and with the notices the copied
    history already shows. The fork opens from `seed`'s conversation, with no Core history of
    its own, and its public record starts with `seed`'s history and Turns."""
    return SessionContinuation.from_history(seed.history, execution_id=f"seed:{session_id}")


@dataclass(frozen=True)
class ForkResult:
    """A fork's answer, under its Session ID. `moved` holds the source's folder and the fork's
    when a newly created fork runs in another folder; a repeat answered by its key's receipt
    has none."""

    session_id: str
    response: SessionForkResponse
    moved: tuple[str | None, str | None] | None = None


class ForkReceipts(Protocol):
    """The source's fork receipts, as its host keeps them."""

    def receipt(self, key: str) -> ForkReceipt | None:
        """The receipt `key` kept, if the source still keeps it."""
        ...

    async def keep_receipt(
        self, key: str, receipt: ForkReceipt, *, saved_later: bool = False
    ) -> None:
        """Record and save `receipt` for `key`. A reservation that cannot be saved is undone
        and raises, so no fork is created without it; with `saved_later`, a step that cannot be
        saved now is saved with the source's next save."""
        ...


class ForkSource(ForkReceipts, Protocol):
    """The source a fork copies, running."""

    @property
    def parent_session_id(self) -> str | None: ...

    def agent_config(self) -> AgentConfig:
        """The source's configuration; raises the host's error when it has none yet."""
        ...

    def session_inputs(self) -> dict[str, JsonValue]:
        """The Session inputs the source started with; raises the host's error when it has not
        started."""
        ...

    async def cut(self, after_turn_id: str | None) -> ForkCut:
        """`plan_fork()` over the source as it is now, its refusals raised as the host's."""
        ...


class ForkPorts(Protocol):
    """What a host gives `fork()`: its source, the fork's Session, and the host's checks."""

    @property
    def backend(self) -> str:
        """The host's name, in a refusal that names it."""
        ...

    @property
    def move(self) -> Callable[[str, str], Awaitable[str | None]] | None:
        """The host's folder check, as `fork_config()` takes it, or None."""
        ...

    def reading_source(self) -> AbstractAsyncContextManager[ForkReceipts]:
        """The source's receipts, held without running the source, so a repeat gets its
        answer also once the source ended."""
        ...

    def running_source(self) -> AbstractAsyncContextManager[ForkSource]:
        """The source, running, for as long as the fork is created."""
        ...

    async def fork_exists(self, session_id: str) -> bool:
        """Whether the host knows a Session `session_id`: loaded, or saved where the host serves
        saved Sessions. A fork's start under such an ID fails."""
        ...

    async def read_fork(self, session_id: str) -> SessionForkResponse:
        """The answer for the fork `session_id`, read as it is now."""
        ...

    async def start_fork(self, start: ForkStart) -> SessionForkResponse:
        """Create and start the fork `start` describes, as `ForkStart` says. Raises when
        `start.session_id` names a Session the host already has, before Core is created, so a
        key keeps no `refused` receipt from Core for an ID its fork never used."""
        ...

    def new_session_id(self) -> str: ...


async def fork(request: SessionForkParams, ports: ForkPorts) -> ForkResult:
    """Answer `request` from its key's receipt, or fork the source it names.

    A key names one fork (ADR 0049): its receipt, kept before the fork is created, records how
    far the fork got, and a repeat gets that answer whatever the rest of its request says, as
    `RepeatAnswer` describes. Otherwise the source is checked, cut and configured; a refusal
    there creates nothing and keeps no receipt. Then the fork's Session ID is reserved, the
    fork is started, and its receipt records whether it was created or refused. An ID that
    names an existing Session is not reserved: its start fails, keeps no receipt, and a repeat
    of the key starts over. The caller keeps one fork of a source at a time.

    Raises `ForkConfigRejectedError` for a configuration the fork cannot take, a refused start
    or the refusal a key's receipt replays; `SessionControlPlaneError` (`SESSION_NOT_FOUND`)
    when the fork a key created was deleted; `ChildSessionProcedureRefusedError` for a
    subagent's Session; and what the ports raise.
    """
    key = request.idempotency_key
    if key is not None:
        async with ports.reading_source() as receipts:
            answered = await _answered_repeat(key, receipts, ports)
        if answered is not None:
            return answered
    async with ports.running_source() as source:
        return await _create_fork(request, source, ports)


async def _answered_repeat(key: str, receipts: ForkReceipts, ports: ForkPorts) -> ForkResult | None:
    receipt = receipts.receipt(key)
    if receipt is None:
        return None
    fork_id = receipt.session_id
    # A refused key never created its fork: no read of it.
    fork_exists = receipt.refusal is None and await ports.fork_exists(fork_id)
    answer = repeat_answer(receipt, fork_exists=fork_exists)
    match answer:
        case "refusal":
            refusal = receipt.refusal
            assert refusal is not None
            raise ForkConfigRejectedError(refusal.message, code=refusal.code, fields=refusal.fields)
        case "deleted":
            raise SessionControlPlaneError(
                SESSION_NOT_FOUND, f"The fork {fork_id!r} this key created no longer exists"
            )
        case "create":
            return None
        case "fork":
            response = await ports.read_fork(fork_id)
            if receipt.step == "reserved":
                await receipts.keep_receipt(
                    key, ForkReceipt(session_id=fork_id, step="created"), saved_later=True
                )
            return ForkResult(session_id=fork_id, response=response)
        case _:
            assert_never(answer)


async def _create_fork(
    request: SessionForkParams, source: ForkSource, ports: ForkPorts
) -> ForkResult:
    key = request.idempotency_key
    check_fork_source(source.parent_session_id, backend=ports.backend)
    receipt = source.receipt(key) if key is not None else None
    seed = await source.cut(request.after_turn_id)
    current = source.agent_config()
    config = await fork_config(current, request.agent_config, move=ports.move)
    fork_id = receipt.session_id if receipt is not None else ports.new_session_id()
    # An ID that names an existing Session keeps no receipt: its start fails, and a repeat of
    # the key would otherwise take that Session for the fork.
    if key is not None and receipt is None and not await ports.fork_exists(fork_id):
        await source.keep_receipt(key, ForkReceipt(session_id=fork_id, step="reserved"))
    try:
        params = SessionStartParams(agent_config=config, session_inputs=source.session_inputs())
        response = await ports.start_fork(
            ForkStart(
                session_id=fork_id, params=params, seed=seed, retries_unsaved=receipt is not None
            )
        )
    except Exception as error:
        refusal = fork_start_refusal(error)
        if refusal is None:
            raise
        if key is not None:
            await source.keep_receipt(
                key,
                ForkReceipt(
                    session_id=fork_id,
                    step="refused",
                    refusal=ForkRefusal(
                        message=str(refusal), code=refusal.code, fields=refusal.fields
                    ),
                ),
                saved_later=True,
            )
        raise refusal from error
    if key is not None:
        await source.keep_receipt(
            key, ForkReceipt(session_id=fork_id, step="created"), saved_later=True
        )
    moved = (current.workdir, config.workdir) if config.workdir != current.workdir else None
    return ForkResult(session_id=fork_id, response=response, moved=moved)


__all__ = [
    "ForkConfigRejectedError",
    "ForkCut",
    "ForkPorts",
    "ForkReceipt",
    "ForkReceipts",
    "ForkRefusal",
    "ForkRefusedError",
    "ForkResult",
    "ForkSource",
    "ForkStart",
    "ForkTurnActiveError",
    "RepeatAnswer",
    "check_fork_source",
    "fork",
    "fork_config",
    "fork_continuation",
    "fork_start_refusal",
    "plan_fork",
    "repeat_answer",
]
