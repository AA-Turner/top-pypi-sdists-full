# @scry.entry
# id: code.dashboard-api-events~fe4fb143
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:dashboard", "dashboard", "topic:api", "api", "topic:websocket",
#        "websocket", "topic:live-updates", "live-updates"]
# summary: >
#   GET /api/v1/events, the dashboard's change-notice websocket
#   (design.dashboard-update-path~52dd6bad section 4.2). The client sends
#   {"watch": [topics]}; the server sends {"topic": t, "v": n} when a topic's
#   inputs move and {"ping": true} every 30 s. Signed out is closed 4401, a
#   foreign Origin 4403, the 17th socket 1013. Topics: asks, tracks, threads,
#   wakes, inbox, followups, questions, action-items, reports; each uses the
#   function its list route fingerprints with (asks:
#   voice_asks_index.list_inputs, the job store, track updates, questions,
#   drafts and the mail folders). Also: events socket, change
#   notices, topic registry.
# rationale: >
#   Notices only, never data: the page refetches through its conditional GET,
#   so there is one read path.
# applies: >
#   adding a topic, changing the events socket protocol, debugging why a page
#   did not get a notice
# seeded_questions:
#   - "What topics does /api/v1/events have?"
#   - "events websocket close code 4401"
# @scry.entry.end
"""/api/v1/events: which topics changed, over a websocket."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Callable
from urllib.parse import urlsplit

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from agent.dashboard.api import action_items, followups, inbox, questions, tracks, wakes
from agent.dashboard.core import reports as core_reports
from agent.dashboard.core import thread_pins
from agent.dashboard.core import threads as core_threads
from agent.dashboard.core import tracks as core_tracks
from agent.dashboard.core.paths import PATHS
from agent.dashboard.core.topic_watch import TopicWatch

PING_S = 30.0


def topics(track_dirs: Callable[[], dict[str, Path]]) -> dict[str, Callable[[], list[str]]]:
    """Each topic's inputs: what its list route fingerprints, with no query
    parameters and no clock bucket."""
    def threads() -> list[str]:
        try:
            parts = core_threads.stamp(track_dirs())
        except core_threads.LedgerUnavailable:
            return ["no-ledger"]
        pins = thread_pins.path(PATHS.root)
        try:
            st = pins.stat()
            return [*parts, f"pins:{st.st_mtime_ns}:{st.st_size}"]
        except OSError:
            return [*parts, "pins:-"]

    def asks() -> list[str]:
        # Imported at the first check: voice_page is large and owns the job store's path.
        from agent.dashboard import voice_asks_index, voice_page  # noqa: PLC0415
        return voice_asks_index.list_inputs(PATHS.root, voice_page._jobs_file())

    return {
        "asks": asks,
        "tracks": lambda: tracks.list_inputs(core_tracks.Tracks(PATHS.root)),
        "threads": threads,
        "wakes": lambda: wakes.list_inputs(core_tracks.Tracks(PATHS.root), []),
        "inbox": inbox.list_inputs,
        "followups": lambda: followups.list_inputs(track_dirs())[1],
        "questions": questions.list_inputs,
        "action-items": action_items.badge_etag_parts,
        "reports": lambda: core_reports.fingerprint(PATHS.root),
    }


def _same_origin(ws: WebSocket) -> bool:
    """A browser names the page that opened the socket; another site's page
    must not ride the session cookie. A client that sends no Origin is not a
    browser and needs the cookie anyway."""
    origin = ws.headers.get("origin", "")
    if not origin:
        return True
    try:
        return urlsplit(origin).netloc.lower() == ws.headers.get("host", "").strip().lower()
    except ValueError:
        return False


def build_router(email_fn, track_dirs: Callable[[], dict[str, Path]]) -> APIRouter:
    """Not under the /api/v1 router's dependencies: those take a Request."""
    router = APIRouter()
    watch = TopicWatch(topics(track_dirs))
    router.topic_watch = watch  # for tests

    @router.websocket("/api/v1/events")
    async def events(ws: WebSocket):
        await ws.accept()
        if not email_fn(ws):
            await ws.close(4401)
            return
        if not _same_origin(ws):
            await ws.close(4403)
            return
        sub = watch.join()
        if sub is None:
            await ws.close(1013)
            return

        async def send() -> None:
            while True:
                try:
                    message = await asyncio.wait_for(sub.queue.get(), PING_S)
                except asyncio.TimeoutError:
                    message = {"ping": True}
                await ws.send_json(message)

        sender = asyncio.create_task(send())
        try:
            while True:
                try:
                    message = json.loads(await ws.receive_text())
                except (ValueError, KeyError):
                    continue
                if isinstance(message, dict) and isinstance(message.get("watch"), list):
                    watch.watch(sub, message["watch"])
        except WebSocketDisconnect:
            pass
        finally:
            sender.cancel()
            watch.leave(sub)
            await asyncio.gather(sender, return_exceptions=True)

    return router
