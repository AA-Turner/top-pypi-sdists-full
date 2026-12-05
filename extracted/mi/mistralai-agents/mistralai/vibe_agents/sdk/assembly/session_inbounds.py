"""A session's own inbounds, as the served Session Workflow and the in-process runtime both hold them.

Two parts, shared so a session refuses an inbound with the same code on either: the compile of a worker form into
the entry the controller stores (``compile_session_inbound``, which the Workflow runs in a local activity), and the
set's rules (``OwnSessionInbounds``): which inbound a change adds, keeps or removes, and which it refuses. The Workflow
wraps the set with its lock and its puts to the controller, the in-process runtime with its tombstones. Here, not in
``app.worker``, so the in-process runtime does not import the worker.
"""

from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass, field
from typing import Final, Literal, TypeAlias

import pydantic
from pydantic import BaseModel

from mistralai.vibe_agents.sdk.authoring.channels.errors import ChannelError, ChannelErrorCode, InboundError
from mistralai.vibe_agents.sdk.authoring.channels.inbound import rebuild
from mistralai.vibe_agents.sdk.authoring.channels.rules import ThisSession
from mistralai.vibe_agents.session_workflow.session_inbounds import (
    SESSION_INBOUND_FORM_MAX_BYTES,
    ChannelRefusal,
    ClassInbound,
    SessionInboundInput,
    StoredSessionInbound,
)

# The most inbounds a Session holds of its own. The controller caps them lower (``session_cap``); this bounds the
# Continue-As-New state whichever controller answers, each inbound's form and compiled entry being up to 8 KiB.
MAX_SESSION_INBOUNDS: Final = 100


def refusal(code: str, *, inbound_id: str | None = None, message: str | None = None) -> ChannelRefusal:
    """A refusal with ``message``, or the code's fixed text, which names nothing but the code."""

    return ChannelRefusal(code=code, message=message or str(InboundError(code)), inbound_id=inbound_id)


def _build_failed(error: Exception) -> str:
    # The class is the author's: say what failed in it, as the fixed text would send them to move it.
    return (
        f"The inbound's class raised {type(error).__name__} while it was built from its fields: fix its validators. "
        "The inbound was not added."
    )


class CompiledEntry(BaseModel):
    """The entry a worker form compiles to."""

    kind: Literal["entry"] = "entry"
    entry: SessionInboundInput


class CompileRefused(BaseModel):
    """Why a worker form compiles to no entry."""

    kind: Literal["refused"] = "refused"
    refusal: ChannelRefusal


# The compile's result. A worker records it in the Session's history (a local activity's marker): each case has its
# own ``kind``.
CompiledSessionInbound: TypeAlias = CompiledEntry | CompileRefused


def compile_session_inbound(
    form: ClassInbound,
    declared: Collection[str],
    *,
    agent_name: str,
    on_author_failure: Callable[[str, Exception], None] | None = None,
) -> CompiledSessionInbound:
    """Build the inbound ``form`` describes, from the frozen registry only, and compile its entry, or say why not.

    The worker's activity and the in-process runtime both call it, so a session refuses an inbound with the same
    code on either. ``declared`` is the ids of the inbounds the agent declares, and ``agent_name`` its name, which the
    inbound is built as. ``on_author_failure`` gets the event name and the error when the inbound's own code raised,
    in a validator or its ``subscription()``.
    """

    def author_failed(event: str, error: Exception) -> None:
        if on_author_failure is not None:
            on_author_failure(event, error)

    try:
        inbound = rebuild(form, agent_name=agent_name)
    except ChannelError as error:
        # Its message says what to do, such as which class path the worker does not have.
        return CompileRefused(refusal=refusal(error.code, message=str(error)))
    except pydantic.ValidationError:
        # The class's fields do not build it.
        return CompileRefused(refusal=refusal(ChannelErrorCode.UNKNOWN_CLASS))
    except Exception as error:  # noqa: BLE001 - an author's validator may raise anything pydantic does not wrap
        author_failed("session_inbound_build_failed", error)
        return CompileRefused(refusal=refusal(ChannelErrorCode.UNKNOWN_CLASS, message=_build_failed(error)))
    if not isinstance(inbound.session, ThisSession):
        return CompileRefused(refusal=refusal(ChannelErrorCode.RULE_NOT_SESSION))
    try:
        inbound_id = inbound.inbound_id
    except (TypeError, ValueError):
        # No type, or a set in its fields: worker_form refuses both, so only a forged form gets here.
        return CompileRefused(refusal=refusal(ChannelErrorCode.UNKNOWN_CLASS))
    try:
        entry = inbound._to_session_input(inbound_id)
    except pydantic.ValidationError as error:
        problems = {str(problem["loc"][0]) for problem in error.errors() if problem["loc"]}
        code = ChannelErrorCode.INVALID_MATCH if problems == {"match"} else ChannelErrorCode.UNKNOWN_CLASS
        return CompileRefused(refusal=refusal(code, inbound_id=inbound_id))
    except ChannelError as error:
        return CompileRefused(refusal=refusal(error.code, inbound_id=inbound_id, message=str(error)))
    except Exception as error:  # noqa: BLE001 - the author's subscription(): any failure refuses the inbound
        author_failed("session_inbound_subscription_failed", error)
        message = (
            f"The inbound's subscription() raised {type(error).__name__}: fix it in the inbound's class. "
            "The inbound was not added."
        )
        return CompileRefused(refusal=refusal(ChannelErrorCode.UNKNOWN_CLASS, inbound_id=inbound_id, message=message))
    if entry.id in declared:
        return CompileRefused(refusal=refusal(ChannelErrorCode.DECLARED_ID, inbound_id=entry.id))
    if len(entry.model_dump_json().encode()) > SESSION_INBOUND_FORM_MAX_BYTES:
        # The controller refuses it too, but only once a worker's history recorded it, in this result and each put's
        # input.
        return CompileRefused(refusal=refusal(ChannelErrorCode.TOO_LARGE, inbound_id=entry.id))
    return CompiledEntry(entry=entry)


def _naming_start_inbound(refused: ChannelRefusal, index: int, form: ClassInbound) -> ChannelRefusal:
    # With several starting inbounds, say which one: its place in the list and its class.
    return refused.model_copy(update={"message": f"Starting inbound {index} ({form.class_path}): {refused.message}"})


def start_cap_refusal(count: int, *, cap: int) -> ChannelRefusal | None:
    """Why a session that holds at most ``cap`` inbounds cannot start with ``count``, checked before any compiles."""

    return refusal(ChannelErrorCode.SESSION_CAP) if count > cap else None


def start_entry(
    index: int, form: ClassInbound, result: CompiledSessionInbound, compiled: Collection[str]
) -> SessionInboundInput | ChannelRefusal:
    """The entry of the starting inbound ``index``, compiled to ``result`` after the inbounds ``compiled``, or why
    the start refuses it.

    The session workflow and the in-process runtime check each starting inbound with it, in order, so either refuses
    a start with the same code.
    """

    if isinstance(result, CompileRefused):
        return _naming_start_inbound(result.refusal, index, form)
    if result.entry.id in compiled:
        return refusal(ChannelErrorCode.ID_CONFLICT, inbound_id=result.entry.id)
    return result.entry


@dataclass(frozen=True)
class InboundAdded:
    """The add makes a change: ``inbounds`` is the set with the inbound added."""

    inbounds: "OwnSessionInbounds"


@dataclass(frozen=True)
class InboundAlreadyHeld:
    """The session holds this same inbound, such as on a retried tool call: no change."""


@dataclass(frozen=True)
class InboundRemoved:
    """The remove makes a change: ``inbounds`` is the set without it.

    ``removed`` is the session's own inbound it removed, or None when it released its origin instead.
    """

    inbounds: "OwnSessionInbounds"
    removed: StoredSessionInbound | None


@dataclass(frozen=True)
class OwnSessionInbounds:
    """The inbounds a session holds of its own, in the order it added them, and whether it released its origin.

    The origin is the declared inbound whose event started the session: the session may remove it, which releases
    its key, but never holds it as its own. Each change returns the set it makes and changes nothing itself, so the
    Workflow keeps it only once the controller accepted it, and the in-process runtime at once.
    """

    inbounds: Mapping[str, StoredSessionInbound] = field(default_factory=dict)
    origin_released: bool = False

    @classmethod
    def of(cls, inbounds: Collection[StoredSessionInbound], *, origin_released: bool = False) -> "OwnSessionInbounds":
        return cls({stored.entry.id: stored for stored in inbounds}, origin_released)

    def ids(self, origin: str | None) -> list[str]:
        """The origin first, unless released, then the session's own in the order it added them."""

        own = list(self.inbounds)
        return [origin, *own] if origin is not None and not self.origin_released else own

    def get(self, inbound_id: str) -> StoredSessionInbound | None:
        return self.inbounds.get(inbound_id)

    def add(self, stored: StoredSessionInbound, *, cap: int) -> InboundAdded | InboundAlreadyHeld | ChannelRefusal:
        """Add ``stored`` to a set of at most ``cap``, or why not: ``id_conflict`` for another inbound with its id,
        ``session_cap`` for a full set."""

        current = self.inbounds.get(stored.entry.id)
        if current is not None:
            if current.inbound == stored.inbound:
                return InboundAlreadyHeld()
            return refusal(ChannelErrorCode.ID_CONFLICT, inbound_id=stored.entry.id)
        if len(self.inbounds) >= cap:
            return refusal(ChannelErrorCode.SESSION_CAP, inbound_id=stored.entry.id)
        return InboundAdded(OwnSessionInbounds({**self.inbounds, stored.entry.id: stored}, self.origin_released))

    def remove(self, inbound_id: str, *, origin: str | None) -> InboundRemoved | None:
        """Remove the session's own inbound ``inbound_id``, else release its origin when that is its id; None when the
        session holds neither."""

        removed = self.inbounds.get(inbound_id)
        if removed is not None:
            kept = {key: value for key, value in self.inbounds.items() if key != inbound_id}
            return InboundRemoved(OwnSessionInbounds(kept, self.origin_released), removed)
        if inbound_id == origin and not self.origin_released:
            return InboundRemoved(OwnSessionInbounds(self.inbounds, origin_released=True), None)
        return None


__all__ = [
    "MAX_SESSION_INBOUNDS",
    "CompileRefused",
    "CompiledEntry",
    "CompiledSessionInbound",
    "InboundAdded",
    "InboundAlreadyHeld",
    "InboundRemoved",
    "OwnSessionInbounds",
    "compile_session_inbound",
    "refusal",
    "start_cap_refusal",
    "start_entry",
]
