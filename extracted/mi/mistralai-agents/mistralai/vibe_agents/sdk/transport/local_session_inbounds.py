"""``ctx.session.channels.inbounds`` in-process: the inbounds an in-process session holds of its own.

A served session's workflow holds its set (``app.worker.session_inbounds``). An in-process session has no workflow,
so its local runtime keeps the set, per session (``LocalSessionInbounds``), from the first change until the session is
disposed, or for as long as the runtime runs when the test hub routes its events. The sender
(``LocalSessionInboundSender``) makes the SDK's checks of each change as the workflow does, with the same compile
(``compile_session_inbound``), so an inbound they refuse served is refused in-process with the same code. The
control plane's checks, such as ``rate_limited``, ``webhook_unusable`` or ``agent_cap``, apply only to a served session.

No controller routes the events of an in-process session's inbounds. The test hub (``channels_testing``) does: it
reads the set of each of its sessions, which it marks ``routed`` as soon as the session started, so that
adding one warns nothing.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, MutableMapping, Sequence
from typing import Final

from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe_agents.sdk.assembly.session_inbounds import (
    MAX_SESSION_INBOUNDS,
    CompileRefused,
    InboundAlreadyHeld,
    OwnSessionInbounds,
    compile_session_inbound,
    start_cap_refusal,
    start_entry,
)
from mistralai.vibe_agents.sdk.authoring.channels.errors import (
    ChannelError,
    ChannelErrorCode,
    InboundError,
    _channel_error,
)
from mistralai.vibe_agents.sdk.authoring.experimental import warn_experimental_once
from mistralai.vibe_agents.session_workflow.session_inbounds import (
    ChannelRefusal,
    ClassInbound,
    StoredSessionInbound,
)

logger = get_logger(__name__)

# The control plane's default cap on a session's own inbounds, lower than the workflow's: a test that adds more
# in-process gets ``session_cap``, as it would once served.
LOCAL_SESSION_INBOUNDS_CAP: Final = 50

_NO_EVENTS_WARNING_KEY: Final = "in-process session inbounds"
_NO_EVENTS_WARNING: Final = (
    "An in-process session's own inbounds receive no event: only a session that channels.testing.hub(agent) "
    "starts gets their events, from hub.deliver(...). Run the agent with agents serve or agents deploy to receive "
    "real events."
)


def warn_no_events(*, stacklevel: int) -> None:
    """Warn, once per process, that no event reaches an in-process session's own inbounds outside the test hub.

    ``stacklevel`` counts from the caller of this function.
    """
    warn_experimental_once(_NO_EVENTS_WARNING_KEY, _NO_EVENTS_WARNING, stacklevel=stacklevel + 1)


class LocalSessionInbounds:
    """The inbounds an in-process session holds of its own, and its origin: the declared inbound that started it.

    Kept by the local runtime until the session is disposed, or, when the test hub routes its events, for the
    runtime's lifetime, with a tombstone per inbound the session removed, the last ``MAX_SESSION_INBOUNDS``, so that
    a later event for one can be told apart from an event no inbound matches. Adding the id again clears its
    tombstone.
    """

    def __init__(self) -> None:
        self.origin: str | None = None
        """The id of the declared inbound that started the session, or None."""
        self.routed = False
        """Whether the test hub routes the events of the session's inbounds: then adding one warns nothing."""
        self._held = OwnSessionInbounds()
        self._removed: dict[str, StoredSessionInbound] = {}

    def ids(self) -> list[str]:
        """The origin first, unless released, then the session's own in the order it added them."""
        return self._held.ids(self.origin)

    @property
    def origin_released(self) -> bool:
        """Whether the session removed its origin: the key's next event is routed as for a key no session holds."""
        return self._held.origin_released

    def own(self) -> list[StoredSessionInbound]:
        """The session's own inbounds, in the order it added them."""
        return list(self._held.inbounds.values())

    def removed(self) -> list[StoredSessionInbound]:
        """The inbounds the session removed and has not added again, the last one removed under each id."""
        return list(self._removed.values())

    def start(self, inbounds: Sequence[StoredSessionInbound]) -> None:
        """Hold the inbounds a session starts with, compiled by ``compile_start``."""
        self._held = OwnSessionInbounds.of(inbounds)

    def add(self, stored: StoredSessionInbound) -> None:
        """Hold one more inbound; nothing when the session holds the same one.

        Raises:
            ChannelError: ``id_conflict`` when the session holds another inbound with this id, ``session_cap`` when
                it holds as many as it may.
        """
        added = self._held.add(stored, cap=LOCAL_SESSION_INBOUNDS_CAP)
        if isinstance(added, ChannelRefusal):
            raise _channel_error(added, InboundError)
        if isinstance(added, InboundAlreadyHeld):
            return
        self._removed.pop(stored.entry.id, None)
        self._held = added.inbounds

    def remove(self, inbound_id: str) -> bool:
        """Remove one of the session's own inbounds, or release its origin; False when it has neither."""
        removed = self._held.remove(inbound_id, origin=self.origin)
        if removed is None:
            return False
        self._held = removed.inbounds
        if removed.removed is not None:
            self._removed[inbound_id] = removed.removed
            if len(self._removed) > MAX_SESSION_INBOUNDS:
                # A session that adds and removes inbounds for as long as it runs keeps the last ones it removed.
                del self._removed[next(iter(self._removed))]
        return True


def compile_inbound(
    form: ClassInbound, declared: Collection[str], *, agent_name: str, session_id: str
) -> StoredSessionInbound:
    """Build and compile one inbound from its worker form, as the session workflow does.

    Raises:
        ChannelError: with the code the session workflow refuses it with.
    """
    compiled = compile_session_inbound(
        form, declared, agent_name=agent_name, on_author_failure=_author_failure_logger(form, session_id)
    )
    if isinstance(compiled, CompileRefused):
        raise _channel_error(compiled.refusal, InboundError)
    return StoredSessionInbound(inbound=form, entry=compiled.entry)


def compile_start(
    forms: Sequence[ClassInbound], declared: Collection[str], *, agent_name: str, session_id: str | None
) -> list[StoredSessionInbound]:
    """Build and compile the inbounds a session starts with, all or none, as the session workflow does.

    Raises:
        ChannelError: with the code the session workflow refuses the start with, naming the inbound refused.
    """
    too_many = start_cap_refusal(len(forms), cap=LOCAL_SESSION_INBOUNDS_CAP)
    if too_many is not None:
        raise _channel_error(too_many, InboundError)
    compiled: dict[str, StoredSessionInbound] = {}
    for index, form in enumerate(forms):
        result = compile_session_inbound(
            form, declared, agent_name=agent_name, on_author_failure=_author_failure_logger(form, session_id)
        )
        entry = start_entry(index, form, result, compiled)
        if isinstance(entry, ChannelRefusal):
            raise _channel_error(entry, InboundError)
        compiled[entry.id] = StoredSessionInbound(inbound=form, entry=entry)
    return list(compiled.values())


class LocalSessionInboundSender:
    """Sends the inbound calls of an in-process session's tools and hooks to the session's set, in this process.

    ``held`` is the local runtime's sets, by session id, where the first add creates the session's set; None for a
    subagent's session, which holds none. ``refused`` is why the session takes no change, such as an agent that
    acts as its user, checked first as the session workflow does.
    """

    def __init__(
        self,
        held: MutableMapping[str, LocalSessionInbounds] | None,
        *,
        session_id: str,
        agent_name: str,
        declared: Collection[str],
        refused: ChannelError | None,
    ) -> None:
        self._held = held
        self._agent_name = agent_name
        self._session_id = session_id
        self._declared = declared
        self._refused = refused

    def _changeable(self) -> MutableMapping[str, LocalSessionInbounds]:
        if self._refused is not None:
            # A new error each time: the same one raised again would grow its traceback.
            raise InboundError(self._refused.code, str(self._refused), inbound_id=self._refused.inbound_id)
        if self._held is None:
            raise InboundError(ChannelErrorCode.CHILD_SESSION)
        return self._held

    async def add_inbound(self, *, inbound: ClassInbound) -> str:
        held = self._changeable()
        stored = compile_inbound(inbound, self._declared, agent_name=self._agent_name, session_id=self._session_id)
        inbounds = held.get(self._session_id)
        if inbounds is None:
            inbounds = held[self._session_id] = LocalSessionInbounds()
        inbounds.add(stored)
        if not inbounds.routed:
            # From the tool or hook: this method, then SessionInbounds.add.
            warn_no_events(stacklevel=3)
        return stored.entry.id

    async def list_inbounds(self) -> list[str]:
        inbounds = self._held.get(self._session_id) if self._held is not None else None
        return inbounds.ids() if inbounds is not None else []

    async def remove_inbound(self, *, inbound_id: str) -> bool:
        inbounds = self._changeable().get(self._session_id)
        return inbounds is not None and inbounds.remove(inbound_id)


def _author_failure_logger(form: ClassInbound, session_id: str | None) -> Callable[[str, Exception], None]:
    """Log a failure of the author's code while compiling ``form``, bound to it now rather than to a loop variable."""

    def log(event: str, error: Exception) -> None:
        logger.warning(
            event,
            session_id=session_id,
            class_path=form.class_path,
            error_type=type(error).__name__,
            error_message=str(error),
        )

    return log


__all__ = [
    "LocalSessionInboundSender",
    "LocalSessionInbounds",
    "compile_inbound",
    "compile_start",
    "warn_no_events",
]
