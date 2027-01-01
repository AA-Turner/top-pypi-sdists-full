# @scry.entry
# id: code.dashboard-core-topic-watch~54d4756e
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:dashboard", "dashboard", "topic:websocket", "websocket",
#        "topic:live-updates", "live-updates", "topic:performance", "performance"]
# summary: >
#   The dashboard's change watch (design.dashboard-update-path~52dd6bad
#   section 4.2): it checks the inputs of the topics some socket watches and
#   tells each watcher which topic moved. It never builds a page body. No
#   socket means no checking; a topic is checked every max(2 s, 40 x its last
#   check); at most one notice per topic per 5 s, and a change inside that
#   time is sent when it ends. Also: TopicWatch, Subscriber, change notices,
#   topic inputs, /api/v1/events.
# rationale: >
#   Lets a page refetch when its data moved instead of polling on a timer,
#   for at most 2.5 percent of a core per watched topic.
# applies: >
#   adding a change-notice topic, debugging a missing or late notice,
#   changing how often topics are checked
# seeded_questions:
#   - "How often does the dashboard check a topic for changes?"
#   - "change watch notices per topic 5 seconds"
# @scry.entry.end
# @scry.bind impl~9d9ce767 design.dashboard-update-path~52dd6bad section 4.2
"""Tells each subscriber which of its topics moved."""
from __future__ import annotations

import asyncio
import hashlib
import logging
import time
from typing import Callable

_log = logging.getLogger(__name__)

# The next check of a topic is in max(MIN_GAP_S, COST_FACTOR x its last
# check), so one topic costs at most 2.5 percent of a core.
MIN_GAP_S = 2.0
COST_FACTOR = 40.0
NOTICE_GAP_S = 5.0
MAX_SUBSCRIBERS = 16


class Subscriber:
    def __init__(self) -> None:
        self.topics: set[str] = set()
        self.queue: asyncio.Queue = asyncio.Queue()


class _Topic:
    def __init__(self, inputs: Callable[[], list[str]]) -> None:
        self.inputs = inputs
        self.reset()
        self.version = 0
        self.check_s = 0.0

    def reset(self) -> None:
        """Forget what was seen: the next check is a new baseline."""
        self.seen: str | None = None
        self.next_check = 0.0
        self.pending = False
        self.noticed_at = float("-inf")


class TopicWatch:
    """``topics`` maps a name to the function its list route fingerprints
    with. Everything but those functions runs on the event loop."""

    def __init__(self, topics: dict[str, Callable[[], list[str]]]) -> None:
        self.topics = {name: _Topic(fn) for name, fn in topics.items()}
        self.subscribers: set[Subscriber] = set()
        self._task: asyncio.Task | None = None
        self._wake: asyncio.Event | None = None

    def join(self) -> Subscriber | None:
        """A new subscriber, or None when the most are connected."""
        if len(self.subscribers) >= MAX_SUBSCRIBERS:
            return None
        sub = Subscriber()
        self.subscribers.add(sub)
        if self._task is None or self._task.done():
            self._wake = asyncio.Event()
            self._task = asyncio.create_task(self._run())
        return sub

    def watch(self, sub: Subscriber, names) -> None:
        """Replace ``sub``'s topics. A name that is no topic is ignored."""
        watched = self._watched()
        sub.topics = {n for n in names if isinstance(n, str) and n in self.topics}
        for name in sub.topics - watched:
            self.topics[name].reset()
        if self._wake is not None:
            self._wake.set()

    def leave(self, sub: Subscriber) -> None:
        self.subscribers.discard(sub)
        if not self.subscribers and self._task is not None:
            self._task.cancel()
            self._task = None

    @property
    def running(self) -> bool:
        return self._task is not None and not self._task.done()

    def _watched(self) -> set[str]:
        return set().union(*(s.topics for s in self.subscribers)) if self.subscribers else set()

    async def _check(self, name: str, topic: _Topic) -> None:
        start = time.monotonic()
        try:
            parts = await asyncio.to_thread(topic.inputs)
        except Exception:  # noqa: BLE001 - one broken topic must not stop the rest
            _log.warning("topic %s: check failed", name, exc_info=True)
            parts = None
        now = time.monotonic()
        topic.check_s = now - start
        topic.next_check = now + max(MIN_GAP_S, COST_FACTOR * topic.check_s)
        if parts is None:
            return
        digest = hashlib.sha256("\x1f".join(parts).encode()).hexdigest()
        if topic.seen is not None and digest != topic.seen:
            topic.pending = True
        topic.seen = digest

    def _release(self, name: str, topic: _Topic) -> None:
        now = time.monotonic()
        if not topic.pending or now - topic.noticed_at < NOTICE_GAP_S:
            return
        topic.pending = False
        topic.noticed_at = now
        topic.version += 1
        for sub in self.subscribers:
            if name in sub.topics:
                sub.queue.put_nowait({"topic": name, "v": topic.version})

    async def _run(self) -> None:
        wake = self._wake
        while True:
            wake.clear()
            watched = self._watched()
            for name in sorted(watched):
                topic = self.topics[name]
                if time.monotonic() >= topic.next_check:
                    await self._check(name, topic)
                self._release(name, topic)
            due = [self.topics[n].next_check for n in watched]
            due += [t.noticed_at + NOTICE_GAP_S for n, t in self.topics.items() if n in watched and t.pending]
            delay = max(0.05, min(due) - time.monotonic()) if due else None
            try:
                await asyncio.wait_for(wake.wait(), delay)
            except asyncio.TimeoutError:
                pass
