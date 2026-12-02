"""HandoffBroker — the screen goes to the user when a page asks for
something only the user may give (bots B3, 2026-09-05).

Login forms, CAPTCHAs, one-time codes, payment pages and passkey prompts
are the moments an agent must NOT drive: it may not know the password (and
must never type one), it cannot solve a CAPTCHA honestly, and a purchase is
the user's own act. Shaped after the MCP elicitation broker: a page probe
runs after every navigation and every act; when a YAML marker matches, the
broker opens a handoff — the screen pauses for the agent (reads, acts and
screenshots refuse ``handoff_pending``), the dock shows why and hands the
user the controls, and the agent is told only that a handoff is pending.
When the user presses Done the agent learns ``completed`` and nothing else;
Cancel or the YAML timeout returns the screen to the agent with
``cancelled`` / ``timed_out`` (decline on timeout — never a silent resume).

What the user types during a handoff is forwarded to the page exactly like
a take-over and is never logged, never captured into a frame the agent can
read, never part of any tool result.

Records are mirrored to a small JSON file in the vault
(``agntspace/system/browser/handoffs.json``) because the routine runner
lives in the scheduler process and must be able to ask "is this thread
waiting on a handoff?" without owning the browser — the same reason the
confirmation store exists. Only the owner process writes the file.

Markers (which selectors, hosts and multilingual phrases mean "login",
"captcha", ...) are strategy and live in
``_meta/browser-computer/config/computer.yaml`` under ``handoff:`` (Rule 12);
this module is the engine over them.
"""

from __future__ import annotations

import json
import logging
import os
import re
import tempfile
import time
import uuid
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

__all__ = ["HANDOFF_KINDS", "HANDOFF_STATUSES", "Handoff", "HandoffBroker", "HandoffMarker", "detect_marker", "load_handoff_config"]

HANDOFF_KINDS = ("login", "captcha", "two_factor", "payment", "webauthn")  # arch:deterministic — closed vocabulary; the YAML maps signals onto it
HANDOFF_STATUSES = ("pending", "completed", "cancelled", "timed_out")  # arch:deterministic — lifecycle, not policy

HANDOFFS_FILENAME = "handoffs.json"
_MAX_RECORDS = 200


@dataclass
class HandoffMarker:
    kind: str
    selectors: list[str] = field(default_factory=list)
    iframe_hosts: list[str] = field(default_factory=list)
    text_patterns: list[re.Pattern[str]] = field(default_factory=list)
    label: str = ""


@dataclass
class Handoff:
    id: str
    screen_id: str
    agent_key: str
    kind: str
    host: str
    url: str
    conversation_id: str = ""
    correlation_id: str = ""
    status: str = "pending"
    reason: str = ""
    created_at: str = ""
    created_mono: float = 0.0
    finished_at: str = ""
    message: str = ""

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d.pop("created_mono", None)
        return d


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _compile_patterns(raw: Any) -> list[re.Pattern[str]]:
    items: list[str] = []
    if isinstance(raw, dict):  # {lang: [phrases]}
        for words in raw.values():
            if isinstance(words, list):
                items.extend(str(w) for w in words)
    elif isinstance(raw, list):
        items.extend(str(w) for w in raw)
    out: list[re.Pattern[str]] = []
    for text in items:
        text = text.strip()
        if not text:
            continue
        try:
            out.append(re.compile(text, re.IGNORECASE))
        except re.error:
            out.append(re.compile(re.escape(text), re.IGNORECASE))
    return out


def load_handoff_config(config: dict | None) -> dict[str, Any]:
    """``computer.yaml`` → ``{markers: [HandoffMarker], timeout_seconds,
    text_probe_chars}``. Unknown kinds are dropped with a warning — a marker
    the vocabulary cannot name would open a handoff nobody can explain."""
    cfg = dict((config or {}).get("handoff") or {})
    markers: list[HandoffMarker] = []
    for raw in cfg.get("markers") or []:
        if not isinstance(raw, dict):
            continue
        kind = str(raw.get("kind") or "").strip()
        if kind not in HANDOFF_KINDS:
            log.warning("handoff marker with unknown kind %r dropped (known: %s)", kind, ", ".join(HANDOFF_KINDS))
            continue
        markers.append(HandoffMarker(
            kind=kind,
            selectors=[str(s) for s in (raw.get("selectors") or []) if str(s).strip()],
            iframe_hosts=[str(h).lower() for h in (raw.get("iframe_hosts") or []) if str(h).strip()],
            text_patterns=_compile_patterns(raw.get("text_patterns")),
            label=str(raw.get("label") or kind),
        ))
    return {
        "markers": markers,
        "timeout_seconds": max(30, int(cfg.get("timeout_seconds", 600) or 600)),
        "text_probe_chars": max(200, min(int(cfg.get("text_probe_chars", 4000) or 4000), 20000)),
        "enabled": bool(cfg.get("enabled", True)),
    }


def detect_marker(markers: list[HandoffMarker], probe: dict[str, Any]) -> HandoffMarker | None:
    """Pure: the first marker (YAML order) whose signal is present in the
    page probe. ``probe`` is what the pool's JS returned —
    ``selector_hits: {selector: count}``, ``iframe_hosts: [host...]``,
    ``text: str``. Order in the YAML is semantic: ``payment`` before
    ``login`` means a checkout with a password box is a payment handoff."""
    hits = dict(probe.get("selector_hits") or {})
    frames = [str(h).lower() for h in (probe.get("iframe_hosts") or [])]
    text = str(probe.get("text") or "")
    for m in markers:
        if any(int(hits.get(sel, 0) or 0) > 0 for sel in m.selectors):
            return m
        if m.iframe_hosts and any(any(fh == h or fh.endswith("." + h) or h in fh for h in m.iframe_hosts) for fh in frames):
            return m
        if text and any(p.search(text) for p in m.text_patterns):
            return m
    return None


class HandoffBroker:
    """Pending handoffs for one vault. ``owner=True`` in the process that
    owns the browser (it opens/closes handoffs and writes the mirror);
    ``owner=False`` elsewhere (the scheduler asks ``awaiting`` and reads the
    mirror). Every transition emits a Rule-13 event through ``activity``."""

    def __init__(self, path: Path, config: dict | None = None, *, activity: Any = None, owner: bool = True) -> None:
        self._path = Path(path)
        self._cfg = load_handoff_config(config)
        self._activity = activity
        self._owner = bool(owner)
        self._records: dict[str, Handoff] = {}
        self._on_change: list[Callable[[Handoff], None]] = []
        if not self._owner:
            self._load_mirror()

    # ── config views ──────────────────────────────────────────────────
    @property
    def enabled(self) -> bool:
        return bool(self._cfg["enabled"]) and bool(self._cfg["markers"])

    @property
    def markers(self) -> list[HandoffMarker]:
        return list(self._cfg["markers"])

    @property
    def timeout_seconds(self) -> int:
        return int(self._cfg["timeout_seconds"])

    @property
    def text_probe_chars(self) -> int:
        return int(self._cfg["text_probe_chars"])

    def on_change(self, fn: Callable[[Handoff], None]) -> None:
        """Subscribe to every status transition (the WS pump uses this to
        push the banner without polling)."""
        self._on_change.append(fn)

    # ── lifecycle (owner only) ────────────────────────────────────────
    def open(self, *, screen_id: str, agent_key: str, kind: str, url: str, host: str,
             conversation_id: str = "", correlation_id: str = "", reason: str = "") -> Handoff:
        self._expire()
        for h in self._records.values():
            if h.screen_id == screen_id and h.status == "pending":
                return h  # one pending handoff per screen; the probe re-firing is not a second ask
        marker_label = next((m.label for m in self.markers if m.kind == kind), kind)
        rec = Handoff(
            id=f"ho-{uuid.uuid4().hex[:8]}", screen_id=screen_id, agent_key=agent_key, kind=kind, host=host, url=url,
            conversation_id=conversation_id, correlation_id=correlation_id, reason=reason or marker_label,
            created_at=_now_iso(), created_mono=time.monotonic(),
            message=self._message_for(kind, host),
        )
        self._records[rec.id] = rec
        self._trim()
        self._save_mirror()
        self._emit("browser_handoff_requested", f"{agent_key} needs you on {host}: {marker_label} — the agent is paused", rec.to_dict(), "high")
        self._notify(rec)
        return rec

    def complete(self, handoff_id: str) -> Handoff:
        rec = self._require(handoff_id)
        if rec.status == "pending":
            rec.status = "completed"
            rec.finished_at = _now_iso()
            self._save_mirror()
            self._emit("browser_handoff_completed", f"You finished the {rec.kind} step on {rec.host}; {rec.agent_key} resumes", rec.to_dict(), "medium")
            self._notify(rec)
        return rec

    def cancel(self, handoff_id: str, *, reason: str = "cancelled") -> Handoff:
        rec = self._require(handoff_id)
        if rec.status == "pending":
            rec.status = "cancelled"
            rec.finished_at = _now_iso()
            rec.reason = reason or rec.reason
            self._save_mirror()
            self._emit("browser_handoff_cancelled", f"You cancelled the {rec.kind} step on {rec.host}; {rec.agent_key} gets the screen back", rec.to_dict(), "medium")
            self._notify(rec)
        return rec

    def expire(self) -> list[Handoff]:
        """Decline-on-timeout: every pending handoff older than the YAML
        budget becomes ``timed_out``. Called by the pool's poll and lazily
        by every read."""
        return self._expire()

    # ── reads (every process) ─────────────────────────────────────────
    def get(self, handoff_id: str) -> Handoff | None:
        self._refresh()
        return self._records.get(handoff_id)

    def pending_for_screen(self, screen_id: str) -> Handoff | None:
        self._refresh()
        for h in self._records.values():
            if h.screen_id == screen_id and h.status == "pending":
                return h
        return None

    def awaiting(self, conversation_id: str) -> list[Handoff]:
        """Pending handoffs bound to a conversation — what parks a routine
        run as ``awaiting_user`` (beside the confirmation gate's asks)."""
        self._refresh()
        if not conversation_id:
            return []
        return [h for h in self._records.values() if h.status == "pending" and h.conversation_id == conversation_id]

    def list(self, *, pending_only: bool = False) -> list[dict[str, Any]]:
        self._refresh()
        rows = [h for h in self._records.values() if not pending_only or h.status == "pending"]
        return [h.to_dict() for h in sorted(rows, key=lambda h: h.created_at, reverse=True)]

    # ── internals ─────────────────────────────────────────────────────
    def _require(self, handoff_id: str) -> Handoff:
        self._expire()
        rec = self._records.get(handoff_id)
        if rec is None:
            raise KeyError(handoff_id)
        return rec

    def _expire(self) -> list[Handoff]:
        if not self._owner:
            return []
        now = time.monotonic()
        gone: list[Handoff] = []
        for rec in self._records.values():
            if rec.status == "pending" and rec.created_mono and now - rec.created_mono > self.timeout_seconds:
                rec.status = "timed_out"
                rec.finished_at = _now_iso()
                rec.reason = "timed out — no Done within the handoff budget"
                gone.append(rec)
        if gone:
            self._save_mirror()
            for rec in gone:
                self._emit("browser_handoff_timed_out", f"The {rec.kind} step on {rec.host} timed out; {rec.agent_key} gets the screen back", rec.to_dict(), "medium")
                self._notify(rec)
        return gone

    def _refresh(self) -> None:
        if self._owner:
            self._expire()
        else:
            self._load_mirror()

    def _trim(self) -> None:
        if len(self._records) <= _MAX_RECORDS:
            return
        finished = sorted((h for h in self._records.values() if h.status != "pending"), key=lambda h: h.finished_at or h.created_at)
        for rec in finished[: len(self._records) - _MAX_RECORDS]:
            self._records.pop(rec.id, None)

    @staticmethod
    def _message_for(kind: str, host: str) -> str:
        # English on purpose: this reaches the MODEL as the tool result's
        # detail and the model relays it in the user's language; the dock
        # banner uses its own locale strings keyed by ``kind``.
        return {
            "login": f"{host} is asking for a sign-in. The user must enter their credentials themselves; the agent never types a password.",
            "captcha": f"{host} is showing a CAPTCHA. Only the user may solve it.",
            "two_factor": f"{host} is asking for a one-time code. Only the user may enter it.",
            "payment": f"{host} is asking for payment details. Only the user may enter them; the agent never handles a card.",
            "webauthn": f"{host} is asking for a passkey / security key. Only the user can complete that ceremony, and it may not work in the agent's browser at all — sign in headed from Settings → Computer instead.",
        }.get(kind, f"{host} needs the user's own input.")

    def _emit(self, action: str, summary: str, details: dict[str, Any], importance: str) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(category="security", action=action, summary=summary, details=details, importance=importance)
        except Exception:
            log.debug("handoff activity row failed", exc_info=True)

    def _notify(self, rec: Handoff) -> None:
        for fn in list(self._on_change):
            try:
                fn(rec)
            except Exception:
                log.debug("handoff on_change hook failed", exc_info=True)

    def _save_mirror(self) -> None:
        if not self._owner:
            return
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            payload = {"version": 1, "updated_at": _now_iso(), "handoffs": [h.to_dict() for h in self._records.values()]}
            fd, tmp = tempfile.mkstemp(prefix=".handoffs-", suffix=".json", dir=str(self._path.parent))
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False, indent=1)
            os.replace(tmp, self._path)
        except Exception:
            log.debug("handoff mirror write failed", exc_info=True)

    def _load_mirror(self) -> None:
        try:
            if not self._path.exists():
                self._records = {}
                return
            data = json.loads(self._path.read_text(encoding="utf-8"))
            rows = data.get("handoffs") if isinstance(data, dict) else None
            records: dict[str, Handoff] = {}
            for raw in rows or []:
                if not isinstance(raw, dict) or not raw.get("id"):
                    continue
                known = {k: raw.get(k, "") for k in ("id", "screen_id", "agent_key", "kind", "host", "url", "conversation_id",
                                                     "correlation_id", "status", "reason", "created_at", "finished_at", "message")}
                records[str(known["id"])] = Handoff(**{k: str(v or "") for k, v in known.items()})
            self._records = records
        except Exception:
            log.debug("handoff mirror read failed", exc_info=True)
            self._records = {}
