from __future__ import annotations

import asyncio
import json
from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import timedelta
from typing import Any, ClassVar, NamedTuple, TypeVar, overload

import temporalio.workflow

from mistralai.workflows.core._registration.search_key_ingestion import (
    discard_search_keys_strict,
    ingest_search_keys_strict,
)
from mistralai.workflows.core._registration.search_keys import SearchKeyValue
from mistralai.workflows.core.workflow import workflow
from mistralai.workflows.core.workflow_hooks import (
    CARRIED_STATE_HOOK,
    ENTRYPOINT_RETURNED_HOOK,
    RESTORE_CARRIED_STATE_HOOK,
)
from mistralai.workflows.plugins.triggers.models._provider_event import ProviderEvent
from mistralai.workflows.plugins.triggers.models.trigger_event import TriggerEvent

EVENT_SIGNAL = "__trigger_event"
_CARRIED_KEY = "trigger_subscriber"
_STATE = "_trigger_subscriber_state"
_EARLY_ARRIVALS = "_trigger_subscriber_early_arrivals"
MAX_QUEUED_EVENTS = 100
MAX_QUEUED_BYTES = 1_000_000
MAX_SEEN_EVENT_IDS = 1_000

E = TypeVar("E", bound=TriggerEvent)

_logger = temporalio.workflow.logger


class _Queued(NamedTuple):
    event: TriggerEvent
    payload: dict[str, Any]
    size: int


class _State:
    def __init__(self) -> None:
        self.queue: list[_Queued] = []
        self.queued_bytes = 0
        # A dict keeps insertion order, so the oldest ids are evicted first.
        self.seen: dict[str, None] = {}

    def remember(self, event_id: str) -> None:
        self.seen[event_id] = None
        while len(self.seen) > MAX_SEEN_EVENT_IDS:
            del self.seen[next(iter(self.seen))]

    def push(self, queued: _Queued) -> None:
        self.queue.append(queued)
        self.queued_bytes += queued.size
        while self.queue and (len(self.queue) > MAX_QUEUED_EVENTS or self.queued_bytes > MAX_QUEUED_BYTES):
            dropped = self.pop(0)
            _logger.warning(
                f"Trigger event queue is full ({MAX_QUEUED_EVENTS} events or {MAX_QUEUED_BYTES} bytes), "
                f"dropped the oldest: {_describe(dropped)}"
            )

    def is_queued(self, event_id: str) -> bool:
        return any(queued.event.trigger and queued.event.trigger.event_id == event_id for queued in self.queue)

    def find(self, types: tuple[type[TriggerEvent], ...]) -> int | None:
        return next((index for index, queued in enumerate(self.queue) if isinstance(queued.event, types)), None)

    def pop(self, index: int) -> TriggerEvent:
        queued = self.queue.pop(index)
        self.queued_bytes -= queued.size
        return queued.event

    def snapshot(self) -> dict[str, Any]:
        return {
            "events": [queued.payload for queued in self.queue],
            "seen": list(self.seen),
        }


def _describe(event: TriggerEvent) -> str:
    event_id = event.trigger.event_id if event.trigger else None
    return f"{type(event).__name__} (event id {event_id})"


def _payload_size(payload: dict[str, Any]) -> int:
    return len(json.dumps(payload, separators=(",", ":"), default=str).encode())


def _provider_name(root: type[ProviderEvent]) -> str:
    # Each provider's models live in a module named after it, as the triggers service names the provider.
    return root.__module__.rsplit(".", 1)[-1]


class Subscriber:
    """Base class for workflows that wait for trigger events of the conversations they subscribe to.

    Declare the event types the workflow listens to, subscribe to a conversation with the routing key of its
    provider, then wait for its events with `next_event`:

        @workflows.workflow.define(name="slack-thread-agent")
        class SlackThreadAgent(Subscriber, events=[slack.MessagePosted]):
            @workflows.workflow.entrypoint
            async def run(self, event: slack.MessagePosted) -> str:
                await self.subscribe(slack.thread_key(event))
                reply = await self.next_event(slack.MessagePosted)
                return reply.body.event.text or ""

    Events arrive on one internal signal whose payload is the event itself, as a router sends it. On arrival:

    - Events that are invalid, or of a type the class doesn't declare, are dropped with a warning. An event
      without `trigger.provider` only matches declared types that aren't provider models, like `TriggerEvent`.
    - Duplicates are dropped by trigger event id, over the last 1000 ids.
    - Events are queued until a `next_event` call matching them. The queue holds at most 100 events and 1 MB:
      beyond that the oldest event is dropped with a warning.

    There is no ordering guarantee between events: the queue keeps them in arrival order.

    Continuing as new carries the queue and the deduplication ids into the next run's input. Events still queued
    when the workflow returns are lost, with a warning: check `pending_events()` first.
    """

    _subscriber_events: ClassVar[tuple[type[TriggerEvent], ...]] = ()

    def __init_subclass__(cls, events: Sequence[type[TriggerEvent]] | None = None, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        if events is None:
            if not cls._subscriber_events:
                raise TypeError(
                    f"{cls.__name__} must declare the events it listens to: "
                    f"class {cls.__name__}(Subscriber, events=[...])"
                )
            return
        declared = tuple(events)
        if not declared:
            raise TypeError(f"{cls.__name__} must declare at least one event type")
        invalid = [event for event in declared if not (isinstance(event, type) and issubclass(event, TriggerEvent))]
        if invalid:
            raise TypeError(f"{cls.__name__} events must be TriggerEvent classes, got {invalid!r}")
        cls._subscriber_events = declared

    async def subscribe(self, keys: Mapping[str, SearchKeyValue]) -> None:
        """Tag the execution with routing keys, so routers deliver the matching events to it.

        Raises:
            ApplicationError: Non-retryable, if the keys are not saved. It fails the execution unless caught.
        """
        await ingest_search_keys_strict(keys)

    async def unsubscribe(self, keys: Sequence[str]) -> None:
        """Remove routing keys from the execution.

        Events already queued stay queued.

        Raises:
            ApplicationError: Non-retryable, if the keys are not removed. It fails the execution unless caught.
        """
        await discard_search_keys_strict(keys)

    @overload
    async def next_event(self, *, timeout: timedelta | float | None = None) -> TriggerEvent: ...

    @overload
    async def next_event(self, *types: type[E], timeout: timedelta | float | None = None) -> E: ...

    async def next_event(self, *types: type[TriggerEvent], timeout: timedelta | float | None = None) -> TriggerEvent:
        """Return the oldest queued event of one of `types`, waiting for one if none is queued.

        Without `types`, any declared event matches. Queued events of other types stay queued, in arrival order.

        Raises:
            TypeError: If a type is not one of the declared events or a subclass of one.
            asyncio.TimeoutError: If no matching event arrives within `timeout`.
        """
        wanted = self._wanted(types)
        if isinstance(timeout, (int, float)):
            timeout = timedelta(seconds=timeout)
        deadline = None if timeout is None else workflow.now() + timeout
        # One event wakes every concurrent wait matching it: the ones that lose it keep waiting. The state is read
        # each time, since restoring the carried state replaces it.
        while (index := self._subscriber_state.find(wanted)) is None:
            remaining = None if deadline is None else (deadline - workflow.now()).total_seconds()
            if remaining is not None and remaining <= 0:
                raise asyncio.TimeoutError()
            await workflow.wait_condition(lambda: self._subscriber_state.find(wanted) is not None, timeout=remaining)
        return self._subscriber_state.pop(index)

    def pending_events(self) -> list[TriggerEvent]:
        """Return the queued events, oldest first.

        Check it before returning: events still queued when the workflow returns are lost.
        """
        return [queued.event for queued in self._subscriber_state.queue]

    @workflow.signal(name=EVENT_SIGNAL, description="Delivers a trigger event to a subscribed workflow.")
    def _on_trigger_event(self, /, **payload: Any) -> None:
        # Validated here rather than by a typed parameter: the SDK would reject an invalid payload before the
        # handler runs, failing the workflow task on every retry and blocking the events after it.
        if _STATE in vars(self):
            self._enqueue(self._subscriber_state, payload, "trigger event")
        else:
            # Signals of the first workflow task run before the carried state is restored.
            vars(self).setdefault(_EARLY_ARRIVALS, []).append(payload)

    def _warn_on_queued_events(self) -> None:
        queue = self._subscriber_state.queue
        if queue:
            counts = Counter(type(queued.event).__name__ for queued in queue)
            _logger.warning(
                f"Workflow returned with {len(queue)} queued trigger events, which are lost: {dict(counts)}. "
                "Check pending_events() before returning."
            )

    def _enqueue(self, state: _State, payload: dict[str, Any], source: str, dedup: bool = True) -> None:
        try:
            event = self._validate(payload)
        except Exception as exc:
            _logger.warning(f"Dropped {source}: {exc}")
            return
        size = _payload_size(payload)
        if size > MAX_QUEUED_BYTES:
            _logger.warning(f"Dropped {source} {_describe(event)}: larger than the 1 MB queue")
            return
        event_id = event.trigger.event_id if event.trigger else None
        if dedup and event_id is not None:
            # The queue check covers ids that left the window while their event waits unconsumed.
            if event_id in state.seen or state.is_queued(event_id):
                _logger.info(f"Dropped duplicate {source} {_describe(event)}")
                return
            state.remember(event_id)
        state.push(_Queued(event, payload, size))

    @classmethod
    def _validate(cls, payload: dict[str, Any]) -> TriggerEvent:
        declared = cls._subscriber_events
        trigger = payload.get("trigger")
        provider = trigger.get("provider") if isinstance(trigger, dict) else None
        roots = dict.fromkeys(root for event in declared if issubclass(event, ProviderEvent) if (root := event._root()))
        # Without a provider no provider model is tried: each has a catch-all that would accept any payload.
        # Provider models go first, since a plain TriggerEvent class would accept their payloads untyped.
        validators = [
            *(root for root in roots if provider is not None and _provider_name(root) == provider),
            *dict.fromkeys(event for event in declared if not issubclass(event, ProviderEvent)),
        ]
        for validator in validators:
            try:
                event = validator.model_validate(payload)
            except ValueError:
                continue
            if isinstance(event, declared):
                return event
        raise ValueError(f"not a valid event of the declared types (provider {provider!r})")

    def _wanted(self, types: tuple[type[TriggerEvent], ...]) -> tuple[type[TriggerEvent], ...]:
        declared = self._subscriber_events
        if not types:
            return declared
        unknown = [event for event in types if not (isinstance(event, type) and issubclass(event, declared))]
        if unknown:
            raise TypeError(f"{type(self).__name__} doesn't declare {unknown!r}")
        return types

    @property
    def _subscriber_state(self) -> _State:
        # The worker restores it before the entrypoint runs; without its context interceptor nothing is carried.
        if _STATE not in vars(self):
            self._restore_carried_state({})
        state: _State = vars(self)[_STATE]
        return state

    def _carried_state(self) -> dict[str, Any]:
        return {_CARRIED_KEY: self._subscriber_state.snapshot()}

    def _restore_carried_state(self, carried: dict[str, Any]) -> None:
        state = _State()
        snapshot = carried.get(_CARRIED_KEY, {})
        for event_id in snapshot.get("seen", []):
            state.remember(event_id)
        for payload in snapshot.get("events", []):
            # Carried events were deduplicated on arrival and their ids restored above.
            self._enqueue(state, payload, "carried trigger event", dedup=False)
        # Code of the first workflow task (e.g. a handler reading pending_events()) may have queued events already.
        earlier: _State | None = vars(self).get(_STATE)
        vars(self)[_STATE] = state
        for queued in earlier.queue if earlier else []:
            self._enqueue(state, queued.payload, "trigger event")
        for event_id in earlier.seen if earlier else []:
            state.remember(event_id)
        for payload in vars(self).pop(_EARLY_ARRIVALS, []):
            self._enqueue(state, payload, "trigger event")


setattr(Subscriber, ENTRYPOINT_RETURNED_HOOK, Subscriber._warn_on_queued_events)
setattr(Subscriber, CARRIED_STATE_HOOK, Subscriber._carried_state)
setattr(Subscriber, RESTORE_CARRIED_STATE_HOOK, Subscriber._restore_carried_state)
