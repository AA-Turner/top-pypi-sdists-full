# @scry.entry
# id: code.voice-feed~e5b2a318
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:events"
#   - "events"
#   - "topic:wake-monitoring"
#   - "wake-monitoring"
#   - "scope:dashboard"
#   - "dashboard"
#   - "inbox.delivered"
#   - "landed-reports"
#   - "LandedFeed"
# summary: >
#   Voice feed backend: tails inbox.delivered events and serves them as a
#   landed-reports ring buffer. LandedFeed class: byte-offset tail, fast
#   skip on non-inbox.delivered lines, 500-item ring, seed (6h window, 10
#   items), items_after cursor. GET /voice/feed endpoint registered via
#   register_feed_route(). Implements D4 delivery path from
#   design.overseer-wake-monitoring~c7cb7964. The Overseer's own
#   questions about reports are answered by list_activity
#   (voice_activity.py), which reads the folders, not this feed.
#   Also: voice_feed.py, LandedFeed, get_feed, is_landed_report,
#   event_to_item, /voice/feed, cursor polling, 6-hour seed.
# rationale: >
#   Implements U2 of design.overseer-wake-monitoring~c7cb7964: server
#   reader and endpoint for the voice page landed-reports feed.
# applies: >
#   building the /voice landed-reports feed, debugging what the Overseer
#   sees, changing the event filter rule, testing voice_feed
# seeded_questions:
#   - "How does LandedFeed tail inbox.delivered events?"
#   - "What is the /voice/feed endpoint contract?"
#   - "voice_feed.py LandedFeed"
#   - "How does the voice feed filter no-signal wakes?"
#   - "cursor polling GET /voice/feed"
# implements:
#   - "design.overseer-wake-monitoring~c7cb7964"
# @scry.entry.end
"""Voice feed: tail inbox.delivered events and serve as a landed-reports feed.

Implements design.overseer-wake-monitoring~c7cb7964 — D4 delivery path.

The feed is the reports tracks send to the originator inbox, read from
inbox.delivered events. No-signal wakes send nothing, so they are filtered
at the source (D1 filter rule). See is_landed_report() for the full
predicate.
"""
from __future__ import annotations

import json
import logging
import re
import threading
import time
from collections import deque
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from agent.lib.root import resolve_project_root

_log = logging.getLogger(__name__)

ROOT = resolve_project_root()
_EVENTS_DIR = ROOT / "agent" / "runtime" / "events"

# Max items kept in the ring buffer (D4)
_RING_SIZE = 500

# Feed item kinds that signal the originator needs to act
_NEEDS_ORIGINATOR_KINDS = frozenset({"request", "decision", "deploy-request"})

# Max summary length (server-side truncation, D6)
_SUMMARY_MAX = 200


def is_landed_report(event: dict) -> bool:
    """Pure predicate: does this event count as a landed report?

    Implements design.overseer-wake-monitoring~c7cb7964 — D1 filter rule.

    Passes when:
      event.type == "inbox.delivered"
      AND payload.to_track == "originator"
      AND payload.kind in {report, request, decision, deploy-request}
      AND payload.from != "originator"
    """
    if event.get("type") != "inbox.delivered":
        return False
    payload = event.get("payload", {})
    if payload.get("to_track") != "originator":
        return False
    kind = payload.get("kind", "")
    if kind not in {"report", "request", "decision", "deploy-request"}:
        return False
    if payload.get("from") == "originator":
        return False
    return True


# `reflect action-item create` names its message "Action item item:<n>: ..."
# or "<k> action items: item:<n>, item:<m>", and with the question registry
# as the store "Action item question <n>: ..." or "<k> action items:
# question <n>, question <m>"; those numbers are the items the message
# announces (_message_for in action_item.py and action_request_file.py).
_ACTION_NAME = r"(?:item:|question )\d+"
_ACTION_SUBJECT_RE = re.compile(
    rf"^(?:Action item|\d+ action items:) ?({_ACTION_NAME}(?:, {_ACTION_NAME})*)")


def action_item_numbers(subject: str) -> list[int]:
    """The action item numbers a report's subject announces; [] for any other report."""
    m = _ACTION_SUBJECT_RE.match(subject or "")
    return [int(n) for n in re.findall(r"\d+", m.group(1))] if m else []


def event_to_item(event: dict) -> dict:
    """Convert a qualifying event to a feed item.

    Item fields: id, at, track, kind, needs_originator, subject, summary, path,
    action_items (the numbers of the action items the report announces)
    """
    payload = event.get("payload", {})
    raw_summary = payload.get("summary", "") or ""
    # Server-side: cut summary to _SUMMARY_MAX chars (D6)
    if len(raw_summary) > _SUMMARY_MAX:
        raw_summary = raw_summary[:_SUMMARY_MAX - 3] + "..."
    kind = payload.get("kind", "")
    return {
        "id": event.get("id", ""),
        "at": event.get("at", ""),
        "track": payload.get("from", ""),
        "kind": kind,
        "needs_originator": kind in _NEEDS_ORIGINATOR_KINDS,
        "subject": payload.get("subject", ""),
        "summary": raw_summary,
        "path": payload.get("path", ""),
        "action_items": action_item_numbers(payload.get("subject", "")),
    }


def is_read(item: dict, read: frozenset[str] | set[str]) -> bool:
    """Has the user marked this item's inbox message read?

    ``read`` is the user's read set from inbox-reads.json: inbox file
    names. An item names its message by its full path; the file name is
    what the read set holds. Read is per user; it is not the same as
    consumed (moved to inbox/.consumed/ for the whole box).
    """
    if not read:
        return False
    name = Path(str(item.get("path") or "")).name
    return bool(name) and name in read


def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def _events_file(date_str: str) -> Path:
    """Return the event file path for a given YYYY-MM-DD date string."""
    return _EVENTS_DIR / f"{date_str}.jsonl"


def _today_str() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _yesterday_str() -> str:
    return (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")


def _make_cursor_id() -> str:
    """Make a time-based cursor id when no items are available."""
    ms = int(time.time() * 1000)
    return f"evt_{ms}_00000000"


class LandedFeed:
    """Tail inbox.delivered events, filter, and serve as a ring buffer.

    Thread-safe. refresh() runs inside each GET /voice/feed call under a
    per-instance lock. No background tasks.

    On first use: scans today's (and optionally yesterday's) file from the
    start in a background thread. If midnight UTC was under 6 hours ago,
    yesterday's file is scanned first.

    At midnight UTC: drains the old file, then starts the new day's file.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._items: deque[dict] = deque(maxlen=_RING_SIZE)
        self._offset: int = 0
        self._partial: bytes = b""
        self._current_date: str = _today_str()
        # Where the records start: 00:00 UTC of the first day scanned.
        self._covers_from_ts: Optional[float] = None
        self._ready = threading.Event()
        self._init_thread = threading.Thread(
            target=self._init_scan, daemon=True, name="voice-feed-init"
        )
        self._init_thread.start()

    # ------------------------------------------------------------------
    # Init scan (background thread)

    def _init_scan(self) -> None:
        """Scan event files from the start; called once in a background thread."""
        now_utc = datetime.now(timezone.utc)
        today = now_utc.strftime("%Y-%m-%d")
        yesterday = (now_utc - timedelta(days=1)).strftime("%Y-%m-%d")

        # If midnight UTC was under 6 hours ago, include yesterday
        files_to_scan: list[str] = []
        if now_utc.hour < 6:
            files_to_scan.append(yesterday)
        files_to_scan.append(today)
        covers_from = datetime.strptime(
            files_to_scan[0], "%Y-%m-%d").replace(
                tzinfo=timezone.utc).timestamp()

        new_items: list[dict] = []
        last_offset = 0
        last_partial = b""

        for date_str in files_to_scan:
            fpath = _events_file(date_str)
            if not fpath.exists():
                continue
            try:
                with open(fpath, "rb") as fh:
                    data = fh.read()
                items, _offset, _partial = self._parse_chunk(data, b"")
                new_items.extend(items)
                if date_str == today:
                    last_offset = len(data)
                    last_partial = _partial
            except OSError as exc:
                _log.debug("voice_feed: init scan read error on %s: %s", fpath, exc)

        with self._lock:
            for item in new_items[-_RING_SIZE:]:
                self._items.append(item)
            self._offset = last_offset
            self._partial = last_partial
            self._current_date = today
            self._covers_from_ts = covers_from

        _log.debug(
            "voice_feed: init scan done — %d items in %s",
            len(new_items),
            today,
        )
        self._ready.set()

    # ------------------------------------------------------------------
    # Parsing helpers (stateless)

    @staticmethod
    def _parse_chunk(
        data: bytes, partial: bytes
    ) -> tuple[list[dict], int, bytes]:
        """Parse a chunk of bytes, returning (items, bytes_consumed, new_partial).

        Skips any line not containing b"inbox.delivered" before JSON parsing.
        Returns the new trailing partial line.
        """
        combined = partial + data
        lines = combined.split(b"\n")
        new_partial = lines[-1]  # last segment may be incomplete
        items: list[dict] = []
        for line in lines[:-1]:
            if not line:
                continue
            # Fast skip: 97%+ of lines are wake.log_line, not inbox events
            if b"inbox.delivered" not in line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if is_landed_report(event):
                items.append(event_to_item(event))
        return items, len(data), new_partial

    # ------------------------------------------------------------------
    # Public interface

    def _wait_ready(self, timeout: float = 5.0) -> None:
        """Block until the background init scan completes (or timeout)."""
        if not self._ready.is_set():
            self._ready.wait(timeout=timeout)

    def refresh(self) -> None:
        """Read new bytes from the current event file; thread-safe.

        Called under the GET /voice/feed handler on each request.
        """
        self._wait_ready()

        today = _today_str()
        with self._lock:
            # Date rolled over: drain old file, switch to new one
            if self._current_date != today:
                old_path = _events_file(self._current_date)
                if old_path.exists():
                    try:
                        with open(old_path, "rb") as fh:
                            fh.seek(self._offset)
                            tail = fh.read()
                        if tail:
                            items, _, _ = self._parse_chunk(tail, self._partial)
                            for item in items:
                                self._items.append(item)
                    except OSError:
                        pass
                self._current_date = today
                self._offset = 0
                self._partial = b""

            # Read from offset to end of today's file
            fpath = _events_file(self._current_date)
            if not fpath.exists():
                return
            try:
                with open(fpath, "rb") as fh:
                    fh.seek(self._offset)
                    chunk = fh.read()
            except OSError:
                return
            if not chunk:
                return
            items, consumed, self._partial = self._parse_chunk(chunk, self._partial)
            self._offset += consumed
            for item in items:
                self._items.append(item)

    def get_all(self) -> list[dict]:
        """Return a snapshot of all items in the ring, oldest first."""
        with self._lock:
            return list(self._items)

    def items_after(
        self, after_id: str, limit: int = 50,
        exclude: frozenset[str] | set[str] = frozenset(),
    ) -> tuple[list[dict], str]:
        """Return items newer than after_id, oldest first, capped at limit.

        Event IDs have the form evt_<ms>_<hex> so string ordering is
        chronological. Returns (items, cursor). cursor is the id of the
        newest item looked at, or after_id when there is none.

        ``exclude`` holds inbox file names the caller has marked read;
        their items are left out, but the cursor still moves past them so
        the next poll does not look at them again.
        """
        with self._lock:
            snapshot = list(self._items)
        newer = [item for item in snapshot if item["id"] > after_id][:limit]
        cursor = newer[-1]["id"] if newer else after_id
        return [i for i in newer if not is_read(i, exclude)], cursor

    def seed(
        self, window_hours: int = 6, limit: int = 10,
        exclude: frozenset[str] | set[str] = frozenset(),
    ) -> tuple[list[dict], str, int]:
        """Return seed items: newest `limit` from the last `window_hours`.

        Returns (items, cursor, earlier_count).
        items are oldest-first (the N newest items reversed to oldest-first).
        cursor is the newest window item's id, read or not (or a time-based
        placeholder if the window is empty).
        earlier_count is how many unread items in the window the seed left
        out. ``exclude`` holds inbox file names the caller has marked read;
        their items are not offered and do not take a seed slot.
        """
        now_ts = time.time()
        cutoff = now_ts - window_hours * 3600

        with self._lock:
            snapshot = list(self._items)

        in_window: list[dict] = []
        for item in snapshot:
            at_str = item.get("at", "")
            try:
                at_ts = datetime.fromisoformat(
                    at_str.replace("Z", "+00:00")
                ).timestamp()
                if at_ts >= cutoff:
                    in_window.append(item)
            except (ValueError, AttributeError):
                pass

        # snapshot is oldest-first; in_window preserves that order
        # We want the newest `limit` unread items, then return them oldest-first
        cursor = in_window[-1]["id"] if in_window else _make_cursor_id()
        unread = [item for item in in_window if not is_read(item, exclude)]
        earlier_count = max(0, len(unread) - limit)
        selected = unread[-limit:]  # newest `limit`, oldest-first
        return selected, cursor, earlier_count


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

_feed: Optional[LandedFeed] = None
_feed_lock = threading.Lock()


def get_feed() -> LandedFeed:
    """Return the module-level LandedFeed singleton (created once)."""
    global _feed
    if _feed is None:
        with _feed_lock:
            if _feed is None:
                _feed = LandedFeed()
    return _feed
