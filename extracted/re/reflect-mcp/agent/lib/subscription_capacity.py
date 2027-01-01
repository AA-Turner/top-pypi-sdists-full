# @scry.entry
# id: code.subscription-capacity~64e542f2
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:analytics"
#   - "analytics"
#   - "topic:proxy"
#   - "proxy"
#   - "topic:subscription"
#   - "subscription"
#   - "topic:rate-limit"
#   - "rate-limit"
# summary: >
#   Measures how much API-price spend the Claude Max subscription covers.
#   The OAuth proxy (agent/lib/proxy.py) logs one JSONL line to
#   agent/runtime/proxy-ratelimit.jsonl whenever Anthropic's
#   anthropic-ratelimit-unified-* response headers change state, and on
#   every 429, and rewrites proxy-ratelimit-last.json with the newest
#   reading (at most every 10 s) so a quiet log is told from a dead
#   recorder; current_reading() feeds GET /api/v1/claude-limits.
#   detect_weekly_hits() finds the first response per weekly
#   window whose 7d-status is "rejected" (the weekly limit hit); measure()
#   then sums claude-* wake_cost spend from the window start (7d-reset
#   minus 7 days) to that hit, scales it by 30/7 to a monthly figure, and
#   appends the measurement to agent/runtime/subscription-capacity.jsonl
#   once the hit is SETTLE_SECONDS old. Latest measurement drives the
#   dashed line on /analytics?view=cumulative. Also: weekly limit,
#   seven_day, 7d-status rejected, overage-in-use, Max subscription
#   capacity, first 429, unified ratelimit headers, proxy-ratelimit.jsonl,
#   subscription-capacity.jsonl, capacity x 30/7, Claude Ultra $200.
# rationale: >
#   Anthropic publishes no API-dollar value for the subscription, and the
#   proxy did not record response status, so the originator could not see
#   how far monthly spend overshoots what the subscription covers. This
#   records the limit hits and turns them into a measured monthly figure.
# applies: >
#   measuring subscription capacity, reading proxy rate-limit headers,
#   debugging weekly limit hits, changing the cumulative analytics line,
#   re-measuring after a weekly reset
# seeded_questions:
#   - "How much API spend does the $200/mo subscription cover?"
#   - "When did we hit the weekly limit?"
#   - "Where are proxy 429s logged?"
#   - "subscription capacity measurement weekly reset first 429"
#   - "anthropic-ratelimit-unified 7d-status rejected"
# @scry.entry.end
"""Subscription capacity measurement (see marker above)."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sqlite3
import time
from pathlib import Path
from typing import Iterable, Mapping

from agent.lib.root import resolve_project_root

RL_PREFIX = "anthropic-ratelimit-unified-"
WEEK_SECONDS = 7 * 86400
# Wakes write wake_cost rows when they end. Wait this long after a hit
# before measuring so wakes in flight at the hit have been recorded.
SETTLE_SECONDS = 6 * 3600
MONTH_FACTOR = 30 / 7

_MODEL_RE = re.compile(rb'"model"\s*:\s*"([^"\\]{1,100})"')


def ratelimit_log_path(root: Path | None = None) -> Path:
    return (root or resolve_project_root()) / "agent" / "runtime" / "proxy-ratelimit.jsonl"


def ratelimit_last_path(root: Path | None = None) -> Path:
    """The newest reading, rewritten as responses arrive (see RateLimitLog)."""
    return (root or resolve_project_root()) / "agent" / "runtime" / "proxy-ratelimit-last.json"


def measurements_path(root: Path | None = None) -> Path:
    return (root or resolve_project_root()) / "agent" / "runtime" / "subscription-capacity.jsonl"


def iso(ts: float | dt.datetime | None = None) -> str:
    if ts is None:
        d = dt.datetime.now(dt.timezone.utc)
    elif isinstance(ts, dt.datetime):
        d = ts.astimezone(dt.timezone.utc)
    else:
        d = dt.datetime.fromtimestamp(float(ts), dt.timezone.utc)
    return d.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def extract_ratelimit(headers: Mapping[str, str]) -> dict:
    """Return the anthropic-ratelimit-unified-* headers, prefix stripped."""
    out = {}
    for k, v in headers.items():
        kl = k.lower()
        if kl.startswith(RL_PREFIX):
            out[kl[len(RL_PREFIX):]] = v
    return out


def model_from_body(body: bytes | None) -> str | None:
    if not body:
        return None
    m = _MODEL_RE.search(body)
    return m.group(1).decode("utf-8", "replace") if m else None


class RateLimitLog:
    """Records the rate-limit headers the proxy sees.

    Two files, both holding only the anthropic-ratelimit-unified-*
    headers (never a token or an auth header):

    - the append-only JSONL log gets a line when the tracked state
      differs from the last line this process wrote, and on every 429.
      Ordinary 200s with unchanged state write nothing, so the file stays
      small. Its last line is therefore the last CHANGE, not the last
      reading: a weekly limit that stays hit for days leaves the log
      silent for days.
    - the last-reading file (proxy-ratelimit-last.json) is rewritten with
      the newest reading at most once every LAST_EVERY seconds, and at
      once when the state changes, so a reader can tell a quiet log from
      a dead recorder.
    """

    _KEY_FIELDS = (
        "status", "7d-status", "5h-status", "overage-status",
        "overage-in-use", "7d-reset", "representative-claim",
    )
    # Utilisation moves on most requests; log it only when it crosses a
    # step, so the log shows the trend without a line per call.
    _STEPS = (("7d-utilization", 0.05), ("5h-utilization", 0.05),
              ("overage-utilization", 0.01))
    LAST_EVERY = 10.0

    def __init__(self, path: Path, last_path: Path | None = None):
        self.path = path
        self.last_path = last_path if last_path is not None else path.with_name("proxy-ratelimit-last.json")
        self._last_key: tuple | None = None
        self._last_written = 0.0

    def _key(self, rl: Mapping[str, str]) -> tuple:
        key = [rl.get(f) for f in self._KEY_FIELDS]
        for field, step in self._STEPS:
            try:
                key.append(int(float(rl[field]) / step))
            except (KeyError, TypeError, ValueError):
                key.append(None)
        return tuple(key)

    def _write_last(self, rec: dict, changed: bool, mono: float) -> None:
        if not changed and mono - self._last_written < self.LAST_EVERY:
            return
        self._last_written = mono
        tmp = self.last_path.with_name(self.last_path.name + f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(rec, sort_keys=True))
        os.replace(tmp, self.last_path)

    def observe(self, status: int, headers: Mapping[str, str],
                body: bytes | None = None,
                now: float | dt.datetime | None = None) -> dict | None:
        rl = extract_ratelimit(headers)
        if not rl and status != 429:
            return None
        key = self._key(rl)
        changed = key != self._last_key
        rec = {"at": iso(now), "status": int(status),
               "model": model_from_body(body), "ratelimit": rl}
        self.last_path.parent.mkdir(parents=True, exist_ok=True)
        if rl:
            self._write_last(rec, changed, time.monotonic())
        if status != 429 and not changed:
            return None
        self._last_key = key
        with open(self.path, "a") as f:
            f.write(json.dumps(rec, sort_keys=True) + "\n")
        return rec


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def _is_weekly_rejection(rec: dict) -> bool:
    rl = rec.get("ratelimit") or {}
    if rl.get("7d-status") == "rejected":
        return True
    return rec.get("status") == 429 and rl.get("representative-claim") == "seven_day"


def detect_weekly_hits(records: Iterable[dict]) -> list[dict]:
    """First weekly-limit rejection per weekly window, oldest first."""
    hits: dict[int, dict] = {}
    for rec in sorted(records, key=lambda r: r.get("at", "")):
        if not _is_weekly_rejection(rec):
            continue
        reset = (rec.get("ratelimit") or {}).get("7d-reset")
        try:
            reset_i = int(float(reset))
        except (TypeError, ValueError):
            continue
        if reset_i in hits:
            continue
        hits[reset_i] = {
            "week_start": iso(reset_i - WEEK_SECONDS),
            "reset_at": iso(reset_i),
            "hit_at": rec["at"],
            "hit_status": rec.get("status"),
            "hit_model": rec.get("model"),
        }
    return sorted(hits.values(), key=lambda h: h["hit_at"])


def subscription_spend(conn: sqlite3.Connection, start: str, end: str) -> tuple[float, int]:
    """API-price spend of wakes on claude-* models started in [start, end).

    Non-claude models (OpenRouter rows such as openai/gpt-4o) did not go
    through the subscription and are excluded.
    """
    row = conn.execute(
        "SELECT COALESCE(SUM(cost_usd), 0), COUNT(*) FROM wake_cost "
        "WHERE cost_usd IS NOT NULL AND primary_model LIKE 'claude-%' "
        "AND started_at >= ? AND started_at < ?",
        (start, end),
    ).fetchone()
    return float(row[0] or 0.0), int(row[1] or 0)


def build_measurement(conn: sqlite3.Connection, hit: dict, source: str,
                      now: float | dt.datetime | None = None) -> dict:
    cap, n = subscription_spend(conn, hit["week_start"], hit["hit_at"])
    return {
        **hit,
        "capacity_usd": round(cap, 2),
        "monthly_usd": round(cap * MONTH_FACTOR, 2),
        "wakes": n,
        "source": source,
        "measured_at": iso(now),
    }


def append_measurement(m: dict, root: Path | None = None) -> None:
    path = measurements_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(m, sort_keys=True) + "\n")


def measure(root: Path | None = None, db_path: Path | None = None,
            now: float | dt.datetime | None = None) -> dict:
    """Record measurements for settled weekly hits; return current state.

    Returns {"measurements": [...], "latest": dict|None, "pending": [...]}
    where pending holds hits too recent to measure yet.
    """
    root = root or resolve_project_root()
    now_dt = parse_iso(iso(now))
    existing = read_jsonl(measurements_path(root))
    known = {m.get("reset_at") for m in existing}
    hits = detect_weekly_hits(read_jsonl(ratelimit_log_path(root)))
    pending, due = [], []
    for h in hits:
        if h["reset_at"] in known:
            continue
        age = (now_dt - parse_iso(h["hit_at"])).total_seconds()
        (due if age >= SETTLE_SECONDS else pending).append(h)
    if due:
        db = db_path or (root / "agent" / "runtime" / "state.db")
        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        try:
            for h in due:
                m = build_measurement(
                    conn, h, "proxy rate-limit headers (first 7d-status=rejected)",
                    now_dt)
                append_measurement(m, root)
                existing.append(m)
        finally:
            conn.close()
    return {"measurements": existing, "latest": latest(existing),
            "pending": pending}


def latest(measurements: list[dict]) -> dict | None:
    """Most recent week's measurement; a later line for the same week wins."""
    if not measurements:
        return None
    best_reset = max(m.get("reset_at", "") for m in measurements)
    same = [m for m in measurements if m.get("reset_at", "") == best_reset]
    return same[-1]


STALE_AFTER_SECONDS = 30 * 60


def _num(v: object) -> float | None:
    try:
        return float(v)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def _epoch_iso(v: object) -> str | None:
    n = _num(v)
    return iso(n) if n is not None else None


def _flag(v: object) -> bool | None:
    if v is None:
        return None
    return str(v).strip().lower() == "true"


def current_reading(root: Path | None = None, now: float | None = None) -> dict:
    """The newest rate-limit reading, shaped for the dashboard panel.

    Reads the last-reading file the proxy rewrites; when it is missing,
    falls back to the last line of the change log (and says so in
    "source"). "state" is "none" with no reading at all, "stale" when the
    newest is older than STALE_AFTER_SECONDS, else "ok". Times are ISO
    8601 UTC; the page shows them in the reader's zone.
    """
    root = root or resolve_project_root()
    rec: dict | None = None
    source = "none"
    try:
        rec = json.loads(ratelimit_last_path(root).read_text())
        source = "last-reading"
    except (OSError, ValueError):
        rec = None
    if not rec or not isinstance(rec.get("ratelimit"), dict):
        rows = [r for r in read_jsonl(ratelimit_log_path(root)) if r.get("ratelimit")]
        rec = rows[-1] if rows else None
        source = "log" if rec else "none"
    if not rec:
        return {"state": "none", "source": "none", "last_reading_at": None, "age_seconds": None}
    rl: dict = rec["ratelimit"]
    at = rec.get("at")
    age = None
    try:
        age = max(0, int((now if now is not None else time.time()) - parse_iso(at).timestamp()))
    except (TypeError, ValueError):
        pass
    state = "ok" if age is not None and age <= STALE_AFTER_SECONDS else "stale"
    return {
        "state": state, "source": source, "last_reading_at": at, "age_seconds": age,
        "status": rl.get("status"),
        "representative_claim": rl.get("representative-claim"),
        "weekly_status": rl.get("7d-status"),
        "weekly_utilization": _num(rl.get("7d-utilization")),
        "weekly_reset_at": _epoch_iso(rl.get("7d-reset")),
        "five_hour_status": rl.get("5h-status"),
        "five_hour_utilization": _num(rl.get("5h-utilization")),
        "five_hour_reset_at": _epoch_iso(rl.get("5h-reset")),
        "overage_status": rl.get("overage-status"),
        "overage_in_use": _flag(rl.get("overage-in-use")),
        "overage_utilization": _num(rl.get("overage-utilization")),
        "overage_reset_at": _epoch_iso(rl.get("overage-reset")),
        "overage_disabled_reason": rl.get("overage-disabled-reason"),
    }
