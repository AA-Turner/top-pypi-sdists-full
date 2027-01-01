# @scry.entry
# id: code.voice-call-state-store~ad43b1b4
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:multi-pane", "multi-pane",
#        "topic:call-state", "call-state", "scope:dashboard", "dashboard",
#        "weblab", "voice-multi-pane", "stale-detection"]
# summary: >
#   The call state the calling pane reports, held in memory for the mirror
#   panes of weblab voice-multi-pane (design
#   design.overseer-multi-pane-call-sync~383d0d27, sections 5.1 to 5.3,
#   unit M3). The calling pane posts what its pill shows (shown, phase,
#   speaking, muted, held, can, label) to POST /voice/session/state on
#   every change (two a second at most) and with every heartbeat. rev
#   counts changes only, so a heartbeat that repeats the state leaves the
#   ETag of GET /voice/live alone. call_object() joins this report with the
#   session record into the ``call`` object of GET /voice/live: state
#   (connecting, live, ending, ended), holder, mine, the reported fields,
#   lost (a live call whose page sent no heartbeat for LOST_S seconds) and
#   a short ended hold-over so a mirror pane can say "Call ended". Nothing
#   is written to disk: a restart empties it and the next heartbeat's
#   report restores it. Also: call state report, voice call state, lost
#   flag, 25 seconds no heartbeat, call object, rev counter, ended
#   hold-over, mirror pane call state, POST /voice/session/state.
# rationale: >
#   The pill state changes several times a second (speaking flips often),
#   so it cannot be written to voice-sessions.json, which rewrites a whole
#   file on each save. Memory with a periodic resend is cheap, recovers
#   from a dashboard restart within one heartbeat, and keeps idle polls at
#   304 because rev moves only when a field does.
# applies: >
#   changing what a mirror pane shows of the call, tuning the lost
#   threshold or the ended hold-over, debugging a mirror pane that shows
#   the wrong pill or "Call page not responding"
# seeded_questions:
#   - "How does a second tab know the call is muted?"
#   - "When does GET /voice/live say the call is lost?"
#   - "voice call state rev"
#   - "How long does a mirror pane show Call ended?"
# @scry.entry.end
"""In-memory call state reported by the calling pane, for the mirror panes."""
from __future__ import annotations

import threading
import time
from typing import Optional

# A live call whose page sent no heartbeat for this long is "lost" (2.5
# heartbeats of HEARTBEAT_S = 10). The sweep asks the provider at 35 s.
LOST_S = 25.0
# An ended call stays in GET /voice/live this long so a pane that polls
# every 5 s (hidden) still sees "ended" once.
ENDED_HOLD_S = 10.0
# Reports of sessions nobody has updated for this long are dropped.
FORGET_S = 3600.0
# A command the calling pane never took is dropped after this long (the
# pane is gone; the lost flag covers that case).
COMMAND_TTL_S = 20.0
# Commands a mirror pane may send: mute (the mic), hold and sound (the
# Overseer's audio on the calling device) set a value on an axis;
# hangup ends the call (the route does it, no pane applies it).
AXES = ("mute", "hold", "sound")
COMMANDS = AXES + ("hangup",)

SHOWN = frozenset({
    "off", "connecting", "listening", "interrupted", "busy",
    "muted", "hold", "text",
})
PHASES = frozenset({"token", "waiting", "mic", "rtc"})
CAN_KEYS = ("mute", "hold", "sound", "hangup")
LABEL_MAX = 40

_lock = threading.Lock()
# session id -> {fields, rev, reported_ts}
_state: dict[str, dict] = {}
# session id -> {seq, cmds: [{seq, cmd, value, by_page, at, acked}]}
# (design section 6.2: at most one command per axis, last arrival wins)
_commands: dict[str, dict] = {}


def _clean(body: dict) -> Optional[dict]:
    """The fields of a report, normalised; None when ``shown`` is not one
    the pill knows."""
    shown = str(body.get("shown") or "")
    speaking = bool(body.get("speaking"))
    if shown == "speaking":          # the pill reads Listening while she speaks
        shown, speaking = "listening", True
    if shown == "waiting":           # a page from before reflect's work left the pill
        shown = "listening"
    if shown not in SHOWN:
        return None
    phase = str(body.get("phase") or "")
    can_in = body.get("can") if isinstance(body.get("can"), dict) else {}
    return {
        "shown": shown,
        "phase": phase if shown == "connecting" and phase in PHASES else "",
        "speaking": speaking and shown != "off",
        "muted": bool(body.get("muted")),
        "held": bool(body.get("held")),
        "held_reason": " ".join(str(body.get("held_reason") or "").split())[:80],
        "sound_muted": bool(body.get("sound_muted")),
        "can": {k: bool(can_in.get(k)) for k in CAN_KEYS},
        "label": " ".join(str(body.get("label") or "").split())[:LABEL_MAX],
    }


def report(session_id: str, body: dict,
           now: Optional[float] = None) -> Optional[dict]:
    """The calling pane's state. Returns {rev, changed}, or None when the
    body is not a state. ``rev`` rises by one when a field changed and
    stays when the report repeats the last one."""
    fields = _clean(body if isinstance(body, dict) else {})
    if fields is None:
        return None
    now = time.time() if now is None else now
    with _lock:
        for sid in [s for s, e in _state.items()
                    if now - e["reported_ts"] > FORGET_S]:
            del _state[sid]
            _commands.pop(sid, None)
        # A report after the calling pane acknowledged a command is the
        # state that command produced: the axis stops being pending.
        # The report also names the last command the pane applied (``cmd``),
        # so a report that came before the poll's acknowledgement clears
        # the axis too.
        ce = _commands.get(session_id)
        if ce:
            applied = body.get("cmd") if isinstance(body, dict) else None
            applied = applied if isinstance(applied, int) and not isinstance(applied, bool) else 0
            ce["cmds"] = [c for c in ce["cmds"] if not c["acked"] and c["seq"] > applied]
        e = _state.get(session_id)
        if e is None:
            # rev starts from the clock so a restart never repeats a rev
            # a pane still holds.
            e = _state[session_id] = {"fields": fields, "rev": int(now),
                                      "reported_ts": now}
            return {"rev": e["rev"], "changed": True}
        e["reported_ts"] = now
        if e["fields"] != fields:
            e["fields"], e["rev"] = fields, e["rev"] + 1
            return {"rev": e["rev"], "changed": True}
        return {"rev": e["rev"], "changed": False}


def get(session_id: str) -> Optional[dict]:
    with _lock:
        e = _state.get(session_id)
        return {"fields": dict(e["fields"]), "rev": e["rev"]} if e else None


def forget(session_id: str) -> None:
    with _lock:
        _state.pop(session_id, None)
        _commands.pop(session_id, None)


def reset_all() -> None:
    """Tests, and what a restart does."""
    with _lock:
        _state.clear()
        _commands.clear()


def _expire(entry: dict, now: float) -> None:
    """Drop commands the calling pane never took (caller holds the lock)."""
    entry["cmds"] = [c for c in entry["cmds"]
                     if c["acked"] or now - c["at"] <= COMMAND_TTL_S]


def post_command(session_id: str, cmd: str, value, by_page: str,
                 now: Optional[float] = None) -> dict:
    """A mirror pane's mute or hold: kept for the calling pane, replacing
    an older command of the same axis. Returns {seq, rev, pending}. The
    caller (the route) has checked the session, ``can`` and the call's
    state; this only stores. The calling pane takes it from GET
    /voice/live and acknowledges it with ``cmd=<seq>``."""
    now = time.time() if now is None else now
    with _lock:
        e = _commands.setdefault(session_id, {"seq": int(now), "cmds": []})
        _expire(e, now)
        e["seq"] += 1
        e["cmds"] = [c for c in e["cmds"] if c["cmd"] != cmd]
        e["cmds"].append({"seq": e["seq"], "cmd": cmd, "value": bool(value),
                          "by_page": by_page, "at": now, "acked": False})
        got = _state.get(session_id)
        return {"seq": e["seq"], "rev": got["rev"] if got else 0,
                "pending": _pending_locked(session_id)}


def drop_commands(session_id: str) -> None:
    """Hang up beats everything: nothing waits after it."""
    with _lock:
        _commands.pop(session_id, None)


def take_commands(session_id: str, applied: int,
                  now: Optional[float] = None) -> list[dict]:
    """The commands the calling pane has not applied. ``applied`` is the
    last seq it reports; every command up to it is acknowledged (it stays
    in ``pending`` until the next state report, so a mirror pane keeps its
    pending look until the new state arrives)."""
    now = time.time() if now is None else now
    with _lock:
        e = _commands.get(session_id)
        if not e:
            return []
        for c in e["cmds"]:
            if c["seq"] <= applied:
                c["acked"] = True
        _expire(e, now)
        return [{"seq": c["seq"], "cmd": c["cmd"], "value": c["value"]}
                for c in e["cmds"] if not c["acked"]]


def _pending_locked(session_id: str) -> dict:
    e = _commands.get(session_id)
    out = {a: False for a in AXES}
    if e:
        for c in e["cmds"]:
            out[c["cmd"]] = True
    return out


def pending(session_id: str, now: Optional[float] = None) -> dict:
    """Axes with a command not yet reflected in a state report:
    {mute: bool, hold: bool, sound: bool}."""
    now = time.time() if now is None else now
    with _lock:
        e = _commands.get(session_id)
        if e:
            _expire(e, now)
        return _pending_locked(session_id)


def command_seq(session_id: str) -> int:
    with _lock:
        e = _commands.get(session_id)
        return e["seq"] if e else 0


def _idle_fields(shown: str) -> dict:
    return {"shown": shown, "phase": "", "speaking": False, "muted": False,
            "held": False, "held_reason": "", "sound_muted": False,
            "can": {k: False for k in CAN_KEYS}, "label": ""}


def call_object(rec: Optional[dict], page: str, now: float) -> Optional[dict]:
    """The ``call`` of GET /voice/live for a session record (the user's
    newest), or None when there is no open call and no recent end.

    ``page`` is the asking pane's id: ``mine`` is true when it is the
    page that began the call. ``shown`` is None until the calling pane's
    first report arrives (a call that began just now, or a dashboard that
    restarted): the pane's next heartbeat fills it."""
    if not rec:
        return None
    state = rec.get("state") or ""
    ended = state == "ended"
    if ended and now - (rec.get("ended_ts") or 0) > ENDED_HOLD_S:
        return None
    sid = rec.get("id") or ""
    got = get(sid)
    if ended:
        fields, rev = _idle_fields("off"), (got["rev"] if got else 0)
    elif got:
        fields, rev = got["fields"], got["rev"]
    else:
        fields, rev = dict(_idle_fields("off"), shown=None), 0
    lost = False
    if state in ("live", "ending"):
        seen = rec.get("last_seen_ts") or 0
        lost = bool(rec.get("heartbeats")) and now - seen > LOST_S
    holder = rec.get("page") or ""
    return {
        "session_id": sid, "state": state, "holder": holder,
        "mine": bool(page) and page == holder,
        **fields, "lost": lost, "rev": rev,
        "pending": ({a: False for a in AXES} if ended or not sid
                    else pending(sid, now)),
    }


def fingerprint(call: Optional[dict]) -> str:
    """What changes whenever the ``call`` object does, for the ETag."""
    if not call:
        return "c0"
    pend = call.get("pending") or {}
    return "c%s.%s.%s%s%s%s%s.%s" % (
        call["session_id"][-6:], call["state"], call["rev"],
        "L" if call["lost"] else "",
        "M" if pend.get("mute") else "", "H" if pend.get("hold") else "",
        "S" if pend.get("sound") else "",
        command_seq(call["session_id"]))
