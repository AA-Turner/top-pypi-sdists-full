# @scry.entry
# id: code.voice-sessions-registry~fe879f86
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:voice-sessions"
#   - "voice-sessions"
#   - "session-registry"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   The server's record of /voice sessions. Each session the dashboard
#   starts is one record: id, provider, provider_session_id (the
#   ElevenLabs conversation id), user, state (connecting, live, ending,
#   ended), started_at, ended_at and the reason it ended. Records are
#   saved to agent/runtime/state/voice-sessions.json on every change, so
#   they survive a dashboard restart, and every change of state is
#   appended to voice-sessions.jsonl. A user has at most one session that
#   is not ended, enforced as a take-over (take_over; originator, question
#   287, 2026-12-19): a start ends the user's other session, at once when
#   it is still connecting or its page is quiet, else by asking its page
#   to end (ending, by takeover) and making the start wait for it, at
#   most TAKEOVER_WAIT_S; the old page says the call moved. The
#   page that holds a call sends a heartbeat every 10 s and reads its
#   state back; "ending" tells it to end the call. A session whose page
#   has gone quiet is checked against the provider and closed when the
#   provider says the call is over. A record that is still connecting
#   after 60 s is ended as never_connected, except while its page sends
#   heartbeats: that is a call whose "connected" report was lost, and
#   the page sends the report again when a heartbeat answers
#   "connecting". A record also says where the
#   Overseer's server tools run for the call (tools: server or page)
#   and counts the asks a server tool started (asks); a server tool call
#   finds its session by the provider's conversation id
#   (for_provider_session). Also: voice session registry, one
#   live session per user, take over, takeover, superseded, moved,
#   already_active, heartbeat, request_end,
#   ending state, provider_closed, never_connected, end_unconfirmed,
#   forced, duplicate voice sessions, REFLECT_VOICE_SESSIONS_FILE.
# rationale: >
#   Before this the server kept one in-memory dict that any tab could
#   clear, so a second tab could start a second call and a restart forgot
#   the live call. The originator asked for sessions to be tracked in
#   Python with handles that outlive the browser (2026-12-15).
# applies: >
#   changing how /voice starts or ends a call, debugging "Session
#   active" on /voice, ending a voice session from the dashboard,
#   adding a field to the voice session record, adding a voice provider
# seeded_questions:
#   - "Where are /voice sessions tracked?"
#   - "What happens when a user starts a second voice call?"
#   - "voice session take over superseded"
#   - "How does the dashboard end a voice session from the server?"
#   - "voice-sessions.json state file"
#   - "voice session heartbeat ending state"
# implements: ["design.voice-provider-adapter-layer~0d5ac8c5#2"]
# @scry.entry.end
"""Registry of /voice sessions (see the marker above for the rules)."""
from __future__ import annotations

import json
import logging
import os
import threading
import time
import uuid
from pathlib import Path
from typing import Callable, Optional

from agent.dashboard import voice_state as _voice_state

_log = logging.getLogger(__name__)

STATE_NAME = "voice-sessions.json"

CONNECTING, LIVE, ENDING, ENDED = "connecting", "live", "ending", "ended"
OPEN = (CONNECTING, LIVE, ENDING)

# How often the page that holds a call reports in.
HEARTBEAT_S = 10
# A token was handed out and no call was registered within this time:
# the record is ended as never_connected, unless its page still sends
# heartbeats (see sweep).
CONNECT_TTL_S = 60.0
# How long the page lets a call start run before it gives it up and says
# so (voice-session.js). Under CONNECT_TTL_S, so the page gives up before
# its record ends under it; over the 20 s a start may wait for another
# session of the user to end, plus the connect itself.
START_TIMEOUT_S = 45
# No heartbeat for this long: the page may be gone; ask the provider.
STALE_S = 35.0
# At most one provider status check per session in this time.
CHECK_EVERY_S = 20.0
# An end was asked for, the page did not answer, and the provider could
# not say whether the call is over: stop counting the session after this.
END_CAP_S = 90.0
# A start took the user's call over (take_over): the old page has this
# long to end its call after it was asked to; then its record is ended
# as superseded and the new call connects. Over one HEARTBEAT_S, so a
# live page answers first; under the page's ENDING_WAIT_MS (20 s) of
# polling (voice-session.js).
TAKEOVER_WAIT_S = 15.0
TAKEOVER = "takeover"
SUPERSEDED = "superseded"
# Ended records stay in the state file this long (the .jsonl log keeps
# every change for good).
KEEP_ENDED_S = 24 * 3600.0


def state_file() -> Path:
    """The state file for this process. REFLECT_VOICE_SESSIONS_FILE
    overrides it (tests); otherwise voice_state decides between the live
    file and this process's own."""
    override = os.environ.get("REFLECT_VOICE_SESSIONS_FILE")
    if override:
        return Path(override)
    return _voice_state.path(_voice_state.LIVE_DIR / STATE_NAME)


def _iso(ts: Optional[float]) -> Optional[str]:
    if not ts:
        return None
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts))


# What the page may say about why its call ended (voice-turn-log.js
# endDetail), and how long each value may be.
DETAIL_KEYS = ("reason", "close_code", "close_reason", "http_status",
               "error_name", "error_text", "reconnection_requested",
               "terminal_event", "connection_state", "connected_ms",
               "reconnects", "gave_up", "planned", "message")
DETAIL_MAX = 300


def clean_detail(detail) -> dict:
    """The page's end detail, cut to known keys and short scalars; a
    list of recent provider events and of failed reconnects is kept
    short. {} for anything that is not a dict."""
    if not isinstance(detail, dict):
        return {}
    out: dict = {}
    for k in DETAIL_KEYS:
        v = detail.get(k)
        if v is None:
            continue
        if isinstance(v, bool) or isinstance(v, (int, float)):
            out[k] = v
        else:
            out[k] = str(v)[:DETAIL_MAX]
    recent = detail.get("recent")
    if isinstance(recent, list):
        out["recent"] = [[r[0], str(r[1])[:60]] for r in recent[-12:]
                         if isinstance(r, list) and len(r) == 2
                         and isinstance(r[0], (int, float))]
    fails = detail.get("reconnect_failures")
    if isinstance(fails, list):
        out["reconnect_failures"] = [clean_detail(f) for f in fails[-6:]]
    return out


class Registry:
    """Session records, keyed by session id. Safe to call from threads."""

    def __init__(self, path: Optional[Path] = None,
                 now: Callable[[], float] = time.time) -> None:
        self._path = path
        self._now = now
        self._lock = threading.RLock()
        self._sessions: dict[str, dict] = {}
        self.load()

    # ── storage ──────────────────────────────────────────────────────
    def _file(self) -> Path:
        return self._path or state_file()

    def load(self) -> None:
        with self._lock:
            try:
                data = json.loads(self._file().read_text())
            except (OSError, ValueError):
                return
            rows = data.get("sessions") if isinstance(data, dict) else None
            if not isinstance(rows, dict):
                return
            for sid, rec in rows.items():
                if isinstance(rec, dict) and rec.get("id") == sid:
                    self._sessions.setdefault(sid, rec)

    def _save(self) -> None:
        """Write the state file (atomic). Never raises."""
        try:
            path = self._file()
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps({"sessions": self._sessions}, indent=1))
            tmp.replace(path)
        except Exception as exc:  # noqa: BLE001
            _log.warning("voice_sessions: could not save: %s", exc)

    def _record_change(self, event: str, rec: dict) -> None:
        """Save, and append one line to the change log. Never raises."""
        self._save()
        try:
            line = {
                "at": _iso(self._now()), "event": event, "id": rec["id"],
                "user": rec.get("user"), "provider": rec.get("provider"),
                "provider_session_id": rec.get("provider_session_id"),
                "state": rec.get("state"), "reason": rec.get("end_reason"),
                "by": rec.get("end_requested_by"),
            }
            if event == "ended" and rec.get("end_detail"):
                line["detail"] = rec["end_detail"]
            with open(self._file().with_suffix(".jsonl"), "a") as fh:
                fh.write(json.dumps(line) + "\n")
        except Exception as exc:  # noqa: BLE001
            _log.warning("voice_sessions: could not log %s: %s", event, exc)
        _log.info("voice_sessions: %s %s user=%s conv=%s reason=%s",
                  event, rec["id"], rec.get("user"),
                  rec.get("provider_session_id"), rec.get("end_reason"))

    # ── reads ────────────────────────────────────────────────────────
    def get(self, session_id: str) -> Optional[dict]:
        with self._lock:
            return self._sessions.get(session_id or "")

    def open_for(self, user: str) -> Optional[dict]:
        """The user's session that is not ended, if any (newest)."""
        with self._lock:
            rows = [r for r in self._sessions.values()
                    if r.get("user") == user and r.get("state") in OPEN]
            rows.sort(key=lambda r: r.get("started_ts") or 0)
            return rows[-1] if rows else None

    def latest_for(self, user: str) -> Optional[dict]:
        """The user's newest session, open or ended (the live mirror
        shows an end for a few seconds)."""
        with self._lock:
            rows = [r for r in self._sessions.values()
                    if r.get("user") == user]
            rows.sort(key=lambda r: r.get("started_ts") or 0)
            return rows[-1] if rows else None

    def in_call(self, user: str) -> bool:
        """The user's newest session is a call that is starting or on."""
        rec = self.latest_for(user)
        return bool(rec) and rec.get("state") in (CONNECTING, LIVE)

    def for_provider_session(self, provider_session_id: str) -> Optional[dict]:
        """The open session whose call has this provider id (the
        ElevenLabs conversation id), for a server tool call.

        When no record carries the id, the one open session that has no
        provider id yet is returned: its call is up and its page's
        report of the id has not arrived. With two or more such sessions
        the call cannot be placed, and None is returned.
        """
        with self._lock:
            open_rows = [r for r in self._sessions.values()
                         if r.get("state") in OPEN]
            if provider_session_id:
                for rec in open_rows:
                    if rec.get("provider_session_id") == provider_session_id:
                        return rec
            unnamed = [r for r in open_rows if not r.get("provider_session_id")]
            return unnamed[0] if len(unnamed) == 1 else None

    def control_session_for(self, provider_session_id: str) -> str:
        """The control session of the call with this provider id, open or
        ended, or "" when no record carries the id (voice_context)."""
        if not provider_session_id:
            return ""
        with self._lock:
            for rec in self._sessions.values():
                if rec.get("provider_session_id") == provider_session_id:
                    return rec.get("control_session_id") or ""
        return ""

    def rows(self) -> list[dict]:
        """Every record: open ones first (oldest first), then ended ones
        (newest first)."""
        with self._lock:
            recs = list(self._sessions.values())
        open_rows = sorted((r for r in recs if r.get("state") in OPEN),
                           key=lambda r: r.get("started_ts") or 0)
        ended = sorted((r for r in recs if r.get("state") == ENDED),
                       key=lambda r: r.get("ended_ts") or 0, reverse=True)
        return open_rows + ended

    def public(self, rec: dict) -> dict:
        """The fields a page may see."""
        now = self._now()
        seen = rec.get("last_seen_ts")
        return {
            "id": rec["id"],
            "provider": rec.get("provider"),
            "provider_session_id": rec.get("provider_session_id") or "",
            "user": rec.get("user") or "",
            "state": rec.get("state"),
            "started_at": _iso(rec.get("started_ts")),
            "connected_at": _iso(rec.get("connected_ts")),
            "ended_at": _iso(rec.get("ended_ts")),
            "end_reason": rec.get("end_reason") or "",
            "end_requested_at": _iso(rec.get("end_requested_ts")),
            "end_requested_by": rec.get("end_requested_by") or "",
            "control_session_id": rec.get("control_session_id") or "",
            "heartbeats": bool(rec.get("heartbeats")),
            "last_seen_s": (int(now - seen) if seen else None),
            "quiet": bool(rec.get("state") in (LIVE, ENDING)
                          and self._page_quiet(rec, now)),
            "provider_live": rec.get("provider_live"),
            "tools": rec.get("tools") or "page",
            "asks": int(rec.get("asks") or 0),
        }

    # ── changes ──────────────────────────────────────────────────────
    def _new(self, user: str, provider: str, control_session_id: str,
             state: str, heartbeats: bool) -> dict:
        now = self._now()
        rec = {
            "id": "vs_" + uuid.uuid4().hex[:16],
            "provider": provider, "provider_session_id": "",
            "user": user, "state": state,
            "started_ts": now, "connected_ts": None, "ended_ts": None,
            "end_reason": "", "end_requested_ts": None, "end_requested_by": "",
            "control_session_id": control_session_id or "",
            "heartbeats": heartbeats, "last_seen_ts": now,
            "last_check_ts": None, "provider_live": None,
        }
        self._sessions[rec["id"]] = rec
        return rec

    def _end(self, rec: dict, reason: str) -> None:
        if rec.get("state") == ENDED:
            return
        rec["state"] = ENDED
        rec["ended_ts"] = self._now()
        rec["end_reason"] = reason
        self._record_change("ended", rec)

    def begin(self, user: str, provider: str, control_session_id: str,
              tools: str = "page", page: str = "") -> dict:
        """A token is about to be handed out: record the session as
        connecting. The caller has checked open_for(user). ``tools``
        says where the Overseer's server tools run for this call:
        "server" (the provider calls the dashboard) or "page". ``page``
        is the id the page that asked sends with every start."""
        with self._lock:
            rec = self._new(user, provider, control_session_id, CONNECTING, True)
            rec["tools"] = tools
            rec["page"] = page or ""
            self._record_change("begin", rec)
            return rec

    def end_abandoned(self, user: str, page: str) -> int:
        """A page is starting a call: end every session of the user that
        this same page began and that is still connecting. A page runs
        one start at a time, so such a session is a start the page gave
        up (cancelled or timed out) before the token request answered,
        whose id it never learned. Returns how many were ended."""
        if not page:
            return 0
        with self._lock:
            n = 0
            for rec in list(self._sessions.values()):
                if (rec.get("user") == user and rec.get("page") == page
                        and rec.get("state") == CONNECTING):
                    self._end(rec, "start_abandoned")
                    n += 1
            return n

    def take_over(self, user: str) -> Optional[dict]:
        """A page of ``user`` is starting a call: end the user's other
        open sessions, so one user never has two (originator, question
        287, 2026-12-19: "a server guard that prevents a duplicate voice
        session from ever happening"). The caller has already ended the
        page's own earlier session (mine=) and its abandoned starts.

        - A connecting session (a start on another page that has no call
          yet) is ended at once as superseded; its page is told when it
          registers.
        - A live session whose page sends heartbeats is asked to end
          (ending, end_requested_by "takeover"); its page hangs up at
          its next heartbeat and says the call moved. The new start
          waits for that, so two Overseers never talk at once.
        - A session whose page is quiet (no heartbeat for STALE_S, or
          none ever) cannot be reached, so waiting gains nothing: it is
          ended at once as superseded. Its page, if it comes back, reads
          "ended" at its next heartbeat and hangs up.
        - A session asked to end (by a take-over or anyone) that is
          still open TAKEOVER_WAIT_S after the ask is ended as
          superseded.

        Returns the session the start must still wait for (ending, page
        live, within the bound), or None when the start may go ahead.
        Another user's sessions are never touched.
        """
        with self._lock:
            now = self._now()
            waiting: Optional[dict] = None
            for rec in list(self._sessions.values()):
                if rec.get("user") != user or rec.get("state") not in OPEN:
                    continue
                if rec["state"] == CONNECTING or self._page_quiet(rec, now):
                    rec["end_requested_by"] = rec.get("end_requested_by") or TAKEOVER
                    rec["end_requested_ts"] = rec.get("end_requested_ts") or now
                    self._end(rec, SUPERSEDED)
                    continue
                if rec["state"] == LIVE:
                    rec["state"] = ENDING
                    rec["end_requested_by"] = TAKEOVER
                    rec["end_requested_ts"] = now
                    self._record_change("end_requested", rec)
                asked = rec.get("end_requested_ts") or now
                if now - asked >= TAKEOVER_WAIT_S:
                    self._end(rec, SUPERSEDED)
                    continue
                waiting = rec
            return waiting

    def register(self, user: str, provider: str, provider_session_id: str,
                 control_session_id: str = "",
                 session_id: str = "") -> dict:
        """The page reports that its call is connected.

        With the session_id that begin() gave it, that record becomes
        live. A page that sends none (script loaded before the registry
        existed) or one the server does not know gets a new live record,
        and any other open session of the user is ended as replaced.
        Returns the record; a record that is no longer open (an end was
        asked for while it connected) is returned as it is, and the page
        must end the call.
        """
        with self._lock:
            now = self._now()
            rec = self._sessions.get(session_id or "")
            if rec is not None and rec.get("user") != user:
                rec = None
            if rec is not None and rec.get("state") not in OPEN:
                return rec
            if rec is None:
                for other in list(self._sessions.values()):
                    if other.get("user") == user and other.get("state") in OPEN:
                        self._end(other, "replaced")
                rec = self._new(user, provider, control_session_id, LIVE,
                                heartbeats=bool(session_id))
            if rec["state"] == CONNECTING:
                rec["state"] = LIVE
            rec["provider_session_id"] = provider_session_id
            rec["control_session_id"] = (control_session_id
                                         or rec.get("control_session_id") or "")
            rec["connected_ts"] = rec.get("connected_ts") or now
            rec["last_seen_ts"] = now
            self._record_change("connected", rec)
            return rec

    def heartbeat(self, session_id: str, user: str) -> str:
        """The page that holds the call reports in. Returns the session's
        state, or "unknown" when the server has no such record."""
        with self._lock:
            rec = self._sessions.get(session_id or "")
            if rec is None or rec.get("user") != user:
                return "unknown"
            if rec.get("state") in OPEN:
                rec["last_seen_ts"] = self._now()
                rec["heartbeats"] = True
            return rec["state"]

    def note_ask(self, session_id: str) -> int:
        """A server tool started an ask for this session. Returns the
        session's count of such asks; the page reads it at its next
        heartbeat and picks the ask up."""
        with self._lock:
            rec = self._sessions.get(session_id or "")
            if rec is None:
                return 0
            rec["asks"] = int(rec.get("asks") or 0) + 1
            self._save()
            return rec["asks"]

    def asks(self, session_id: str) -> int:
        """How many asks server tools have started for this session."""
        with self._lock:
            rec = self._sessions.get(session_id or "")
            return int(rec.get("asks") or 0) if rec else 0

    def request_end(self, session_id: str, by: str, force: bool = False) -> Optional[dict]:
        """Ask for a session to end. A live session becomes ending and its
        page ends the call at its next heartbeat. A connecting session is
        ended at once (its page is told when it registers). force ends the
        record now, whatever the page or the provider say."""
        with self._lock:
            rec = self._sessions.get(session_id or "")
            if rec is None:
                return None
            if rec.get("state") not in OPEN:
                return rec
            rec["end_requested_by"] = by
            rec["end_requested_ts"] = rec.get("end_requested_ts") or self._now()
            if force:
                self._end(rec, "forced")
            elif rec["state"] == CONNECTING:
                self._end(rec, "ended_by_request")
            elif rec["state"] == LIVE:
                rec["state"] = ENDING
                self._record_change("end_requested", rec)
            return rec

    @staticmethod
    def _asked_reason(rec: dict) -> str:
        """Why a session that was asked to end has ended: superseded when
        a take-over asked, ended_by_request otherwise."""
        return (SUPERSEDED if rec.get("end_requested_by") == TAKEOVER
                else "ended_by_request")

    def moved(self, rec: Optional[dict]) -> bool:
        """True when the record ended, or is ending, because the user
        started a call elsewhere (take_over): its page says the call
        moved instead of showing an error."""
        return bool(rec and rec.get("end_requested_by") == TAKEOVER
                    and rec.get("state") in (ENDING, ENDED))

    def ended(self, session_id: str, user: str, reason: str = "page_ended",
              detail: Optional[dict] = None) -> Optional[dict]:
        """The page that held the call says it is over. ``detail`` is
        the page's account of why, when it did not end the call itself
        (close code, close reason, error text; clean_detail)."""
        with self._lock:
            rec = self._sessions.get(session_id or "")
            if rec is None or rec.get("user") != user:
                return None
            cleaned = clean_detail(detail)
            if cleaned:
                rec["end_detail"] = cleaned
            if rec.get("state") == ENDING:
                reason = self._asked_reason(rec)
            self._end(rec, reason)
            return rec

    def clear_user(self, user: str, reason: str = "cleared") -> int:
        """End every open session of a user (the old DELETE /voice/session,
        sent by pages whose script predates the registry)."""
        with self._lock:
            n = 0
            for rec in list(self._sessions.values()):
                if rec.get("user") == user and rec.get("state") in OPEN:
                    self._end(rec, reason)
                    n += 1
            return n

    # ── upkeep ───────────────────────────────────────────────────────
    def _page_quiet(self, rec: dict, now: float) -> bool:
        """True when the page that holds the call cannot be relied on to
        answer: it sends no heartbeats, or has sent none for STALE_S."""
        if not rec.get("heartbeats"):
            return True
        return now - (rec.get("last_seen_ts") or 0) > STALE_S

    def sweep(self) -> list[dict]:
        """Apply the rules that need only the clock, and return the open
        records whose provider status should be checked now (a copy of
        each; pass the answer to apply_check)."""
        with self._lock:
            now = self._now()
            due: list[dict] = []
            changed = False
            for sid, rec in list(self._sessions.items()):
                state = rec.get("state")
                if state == ENDED:
                    if now - (rec.get("ended_ts") or now) > KEEP_ENDED_S:
                        del self._sessions[sid]
                        changed = True
                    continue
                if state == CONNECTING:
                    # A page sends heartbeats only while it holds a
                    # connected call. A connecting record that still gets
                    # them is a call whose "connected" report was lost
                    # (it was sent while the dashboard restarted): it
                    # stays open, and the page's next report makes it
                    # live. begin() sets last_seen_ts too; by the time
                    # the record is CONNECT_TTL_S old that is more than
                    # STALE_S back, so a start nobody finished still ends.
                    if (now - (rec.get("started_ts") or now) > CONNECT_TTL_S
                            and now - (rec.get("last_seen_ts") or 0) > STALE_S):
                        self._end(rec, "never_connected")
                    continue
                if not self._page_quiet(rec, now):
                    continue
                if not rec.get("provider_session_id"):
                    continue
                if now - (rec.get("last_check_ts") or 0) >= CHECK_EVERY_S:
                    due.append(dict(rec))
            if changed:
                self._save()
            return due

    def apply_check(self, session_id: str, live: Optional[bool]) -> None:
        """Record what the provider said about a quiet session's call:
        True (still live), False (over) or None (could not tell)."""
        with self._lock:
            rec = self._sessions.get(session_id or "")
            if rec is None or rec.get("state") not in (LIVE, ENDING):
                return
            now = self._now()
            rec["last_check_ts"] = now
            rec["provider_live"] = live
            if live is False:
                self._end(rec, self._asked_reason(rec) if rec["state"] == ENDING
                          else "provider_closed")
                return
            if (live is None and rec["state"] == ENDING
                    and now - (rec.get("end_requested_ts") or now) > END_CAP_S):
                self._end(rec, "end_unconfirmed")
                return
            self._save()
