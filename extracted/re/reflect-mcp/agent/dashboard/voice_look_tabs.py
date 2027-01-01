# @scry.entry
# id: code.voice-look-tabs~7998c228
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:voice", "voice", "topic:overseer", "overseer", "look-at-page",
#        "topic:screenshot", "screenshot", "cross-tab", "scope:dashboard", "dashboard"]
# summary: >
#   The server side of look_at_page across tabs and devices (originator
#   answer 1093 ue): each dashboard tab says when it is used (POST
#   /voice/look/used); during a live call the tab used last holds a long
#   poll (GET /voice/look/wait); the calling tab asks POST
#   /voice/look/other, which has that tab send its own capture (POST
#   /voice/look/shot) and describes it. When that tab is the caller, is not
#   listening or does not answer in SHOT_WAIT_S, the answer is {use: self}
#   and the calling tab captures itself. State is in memory, per user.
#   Weblab voice-look-at-page T1 only. A request carries kind: "look"
#   paints the screen; "read" (read_page, question 1125) asks for the
#   page's text and answers with look.read_result, no model call.
#   Also: last used tab, another device,
#   cross-tab capture, long poll, data-look-tabs, look-tab.ts, kind read,
#   cross-tab read_page.
# rationale: >
#   look_at_page painted only the tab that held the call, so a call on the
#   phone could not see the page read on the computer.
# applies: >
#   changing which tab look_at_page looks at, a look that shows the wrong
#   window, changing the long poll or its waits
# seeded_questions:
#   - "Which tab does look_at_page capture?"
#   - "look_at_page other device"
#   - "How does a dashboard tab get a capture request?"
# depends_on: ["code.voice-look-at-page~2ba5a92c"]
# @scry.entry.end
"""look_at_page: ask the tab the user last used for its capture."""
from __future__ import annotations

import asyncio
import logging
import secrets
import time
from dataclasses import dataclass, field
from typing import Callable, Optional

from fastapi import Request

_log = logging.getLogger(__name__)

# One long poll is held this long, then the tab asks again.
WAIT_S = 25.0
# A held poll looks again this often whether the call is still on.
RECHECK_S = 2.0
# How long the calling tab's request waits for the other tab's capture.
SHOT_WAIT_S = 5.0
# A tab between two polls still counts as listening for this long.
GAP_S = 3.0


@dataclass
class _Request:
    user: str
    tab: str
    shot: asyncio.Future
    delivered: bool = False
    # "look": paint the screen; "read": the page's text (read_page).
    kind: str = "look"


@dataclass
class Tabs:
    """Which tab each user used last, and the requests waiting for a shot."""

    last: dict = field(default_factory=dict)      # user -> tab
    waiting: dict = field(default_factory=dict)   # (user, tab) -> Event
    seen: dict = field(default_factory=dict)      # (user, tab) -> poll end
    requests: dict = field(default_factory=dict)  # id -> _Request

    def wake(self, user: str, tab: str) -> None:
        ev = self.waiting.get((user, tab))
        if ev is not None:
            ev.set()

    def used(self, user: str, tab: str) -> None:
        before = self.last.get(user)
        self.last[user] = tab
        if before and before != tab:
            self.wake(user, before)   # it can stop listening

    def listening(self, user: str, tab: str) -> bool:
        key = (user, tab)
        return key in self.waiting or time.monotonic() - self.seen.get(key, -GAP_S) < GAP_S

    def pending(self, user: str, tab: str) -> Optional[str]:
        for rid, req in self.requests.items():
            if req.user == user and req.tab == tab and not req.delivered:
                req.delivered = True
                return rid
        return None

    async def wait(self, user: str, tab: str, live: Callable[[str], bool]) -> dict:
        """One long poll: {listen, request?}."""
        key = (user, tab)
        ev = asyncio.Event()
        old = self.waiting.get(key)
        self.waiting[key] = ev
        if old is not None:
            old.set()
        deadline = time.monotonic() + WAIT_S
        try:
            while True:
                ev.clear()
                rid = self.pending(user, tab)
                if rid:
                    req = self.requests.get(rid)
                    return {"listen": True, "request": rid,
                            "kind": req.kind if req else "look"}
                if self.last.get(user) != tab or not live(user):
                    return {"listen": False}
                left = deadline - time.monotonic()
                if left <= 0 or self.waiting.get(key) is not ev:
                    return {"listen": True}
                try:
                    await asyncio.wait_for(ev.wait(), timeout=min(RECHECK_S, left))
                except asyncio.TimeoutError:
                    pass
        finally:
            if self.waiting.get(key) is ev:
                del self.waiting[key]
                self.seen[key] = time.monotonic()

    async def ask(self, user: str, caller: str,
                  kind: str = "look") -> tuple[str, Optional[dict]]:
        """Ask the last used tab for its capture (kind "look") or its
        text (kind "read"). ("self", None): the caller is that tab or
        none is listening. ("silent", None): it was asked and sent
        nothing. ("shot", body): what it sent."""
        tab = self.last.get(user)
        if not tab or tab == caller or not self.listening(user, tab):
            return "self", None
        rid = secrets.token_urlsafe(9)
        shot = asyncio.get_running_loop().create_future()
        self.requests[rid] = _Request(user, tab, shot, kind=kind)
        self.wake(user, tab)
        try:
            body = await asyncio.wait_for(shot, timeout=SHOT_WAIT_S)
        except asyncio.TimeoutError:
            return "silent", None
        finally:
            self.requests.pop(rid, None)
        return "shot", body

    def deliver(self, user: str, body: dict) -> bool:
        """A tab's capture for a request made of it; False when none waits."""
        req = self.requests.get(str(body.get("request") or ""))
        if not req or req.user != user or req.tab != str(body.get("tab") or "") \
                or req.shot.done():
            return False
        req.shot.set_result(body)
        return True


def register_routes(app, authed_fn, denied_fn, *, user_of: Callable,
                    root_fn: Callable, live_fn: Callable[[str], bool],
                    call: Callable[..., dict] = None) -> Tabs:
    """The four /voice/look routes for tabs. ``live_fn(user)`` says a call
    of theirs is on; ``call`` replaces the model call (tests)."""
    from fastapi.responses import JSONResponse  # noqa: PLC0415

    from agent.dashboard import voice_look as look  # noqa: PLC0415

    tabs = Tabs()

    def gate(request: Request):
        """(user, None), or (None, the response that refuses)."""
        if not authed_fn(request):
            return None, denied_fn(request)
        user = user_of(request)
        if look.mode(root_fn(), None if user == "local" else user) != "T1":
            return None, JSONResponse(
                {"error": "look_at_page is off for this user "
                          "(weblab voice-look-at-page)."}, status_code=403)
        return user, None

    async def json_of(request: Request) -> dict:
        try:
            body = await request.json()
        except ValueError:
            return {}
        return body if isinstance(body, dict) else {}

    @app.post("/voice/look/used")
    async def voice_look_used(request: Request):
        user, refused = gate(request)
        if refused:
            return refused
        body = await json_of(request)
        tab = str(body.get("tab") or "")[:64]
        if not tab:
            return JSONResponse({"error": "tab required"}, status_code=400)
        tabs.used(user, tab)
        return JSONResponse({"listen": bool(live_fn(user))})

    @app.get("/voice/look/wait")
    async def voice_look_wait(request: Request):
        user, refused = gate(request)
        if refused:
            return refused
        tab = str(request.query_params.get("tab") or "")[:64]
        return JSONResponse(await tabs.wait(user, tab, live_fn))

    @app.post("/voice/look/shot")
    async def voice_look_shot(request: Request):
        user, refused = gate(request)
        if refused:
            return refused
        if not tabs.deliver(user, await json_of(request)):
            return JSONResponse({"error": "no request waits for this"}, status_code=404)
        return JSONResponse({"ok": True})

    @app.post("/voice/look/other")
    async def voice_look_other(request: Request):
        user, refused = gate(request)
        if refused:
            return refused
        asked = await json_of(request)
        kind = "read" if asked.get("kind") == "read" else "look"
        got, shot = await tabs.ask(user, str(asked.get("tab") or "")[:64], kind)
        if got == "self":
            return JSONResponse({"use": "self"})
        if kind == "read":
            out = look.read_result(shot, "the tab you used last") if shot else None
            if out is None:
                _log.info("voice_look: the last used tab sent no text")
                return JSONResponse({"use": "self", "silent": True})
            return JSONResponse(out)
        blocks = look.image_blocks(shot.get("images")) if shot else None
        if blocks is None:
            _log.info("voice_look: the last used tab sent no capture")
            return JSONResponse({"use": "self", "silent": True})
        missing, page, screen = look.shot_facts(shot, "the tab you used last")
        if call is None:
            from agent.dashboard.voice_text import call_claude  # noqa: PLC0415
        out = await asyncio.to_thread(
            look.describe, blocks, str(asked.get("question") or "")[:500],
            missing, page, root=root_fn(), call=call or call_claude, screen=screen)
        return JSONResponse(out)

    return tabs
