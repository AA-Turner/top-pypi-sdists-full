# @scry.entry
# id: code.voice-activity~7ae0dadc
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:overseer"
#   - "overseer"
#   - "topic:inbox"
#   - "inbox"
#   - "topic:followup"
#   - "followup"
#   - "scope:dashboard"
#   - "dashboard"
#   - "list_activity"
#   - "mark_read"
# summary: >
#   The Overseer's list_activity and mark_read tools (originator request
#   e2bc58f5). list_activity reads the folders themselves: the
#   originator's unconsumed inbox messages by kind, every track's open
#   and blocked followups (track folders and .instances), and every
#   track's wake reports, over a time span that defaults to three hours
#   or starts at last_call, last_read or overnight for the user on the
#   call; rows are grouped by track, newest first. mark_read moves inbox
#   messages to .consumed/ and records when and by which user in
#   agent/runtime/state/inbox-read-log.jsonl. Also: list_activity kinds,
#   inbox/report, inbox/request, inbox/decision, inbox/deploy-request,
#   followup/open, followup/blocked-on-trigger, reports, since_minutes,
#   since last_call last_read overnight, 6 pm, waiting_on originator,
#   needs_user, three-hour fallback, replaces list_landed_reports,
#   consume from voice, inbox-read-log.jsonl, catch me up, what needs me,
#   what shipped.
#   A request whose action items are all completed is left out, read
#   or not.
# rationale: >
#   list_landed_reports read only inbox.delivered events, so it could
#   not see followups or wake reports and showed answered requests as
#   waiting. This module is the one place that says what each activity
#   kind reads and how a start time is found.
# applies: changing what list_activity returns, adding an activity kind, changing how last_call or overnight is worked out, changing mark_read or the inbox read log, debugging what the Overseer said for catch me up
# seeded_questions:
#   - "What does list_activity return?"
#   - "How does the Overseer find the start of since=last_call?"
#   - "Where is it recorded who marked an inbox message read?"
#   - "Which blocked followups are listed whatever their age?"
#   - "list_activity kinds since overnight last_read last_call"
# @scry.entry.end
"""list_activity: what the substrate did over a time span, read from the
inbox, followup and reports folders. The start-time rules and the read
log are in voice_activity_since.py; mark_read is at the end of this
file.

An answer holds the newest PER_TRACK rows of each track and MAX_ROWS in
all; each track's counts cover every row of the span, and more says how
many were left out. Pass track to see one track's rows."""

from __future__ import annotations

import os
import re
import time
from pathlib import Path

from agent.cli.ops import followup as _fu
from agent.dashboard import voice_item_ref
from agent.dashboard import user_zone
from agent.dashboard import voice_activity_since as _since
from agent.lib.inbox_protocol import read_kind

INBOX_KINDS = ("inbox/report", "inbox/request", "inbox/decision",
               "inbox/deploy-request")
FOLLOWUP_OPEN = "followup/open"
FOLLOWUP_BLOCKED = "followup/blocked-on-trigger"
REPORTS = "reports"
KINDS = INBOX_KINDS + (FOLLOWUP_OPEN, FOLLOWUP_BLOCKED, REPORTS)
# Short names the Overseer may pass for a whole group.
GROUPS = {"inbox": INBOX_KINDS,
          "followup": (FOLLOWUP_OPEN, FOLLOWUP_BLOCKED)}

DEFAULT_MINUTES = 180
MAX_MINUTES = 60 * 24 * 14
# Rows of the span one answer holds: the newest of each track, and no
# more than MAX_ROWS in all. A followup blocked on the user is outside
# both limits, up to MAX_NEEDS_USER.
PER_TRACK = 5
MAX_ROWS = 40
MAX_NEEDS_USER = 50
SUMMARY_MAX = 200
_HEAD_BYTES = 6000
# Added to the note when rows were left out (originator bug ce57e466,
# 2026-12-19): on a live call the Overseer read a list with 219 of 308
# rows left out, did not see the release asked about, and said it had
# not come out. A rule in the tool's answer reaches Gemini Live, which
# did not follow the same rule in the prompt alone
# (lesson.overseer-unsure-rule-prompt-works-on-deepseek-not-gemini~59422b75).
PARTIAL_NOTE = ("This list is partial: it shows {shown} of {count} items. "
                "If what the originator asked about is not among the items "
                "shown, do not say it does not exist or has not happened, "
                "and do not answer from the closest item. Call "
                "ask_reflect at once with the originator's question in their "
                "words, and say you are asking reflect. Do not ask them "
                "first.")

_TS_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})[T ](\d{2})[-:](\d{2})[-:](\d{2})")
_TRACK_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
_MARKER_ID_RE = re.compile(r"^\W*id:\s*(\S+~[0-9a-f]{8})\s*$", re.MULTILINE)
_INSTANCE_RE = re.compile(r"(?:^|[-_ ])n(\d{1,2})(?:[-_ .]|$)")


def ts_of(text) -> float:
    """The UTC time in a file name or a frontmatter value
    (2026-12-18T00-17-19Z, 2026-12-17T22:23:10Z, or the date YAML makes
    of the second), or 0.0."""
    m = _TS_RE.search(str(text or ""))
    if not m:
        return 0.0
    try:
        import calendar  # noqa: PLC0415
        return float(calendar.timegm(tuple(int(g) for g in m.groups())
                                     + (0, 0, 0)))
    except (ValueError, OverflowError):
        return 0.0


def marker_summary(head: str) -> str:
    """The summary field of a file's @scry.entry marker: the text on
    the summary line, or the indented lines under "summary: >"."""
    if "@scry.entry" not in head:
        return ""
    lines = head.split("@scry.entry.end")[0].splitlines()
    for i, raw in enumerate(lines):
        line = raw.lstrip("#/* \t")
        if not line.startswith("summary:"):
            continue
        first = line[len("summary:"):].strip()
        if first not in ("", ">", ">-", "|", "|-"):
            return first.strip("\"'")
        out = []
        for nxt in lines[i + 1:]:
            body = nxt.lstrip("#/*")
            if body.strip() and not body.startswith((" ", "\t")):
                break
            if re.match(r"\s{0,2}[a-z_]+:(\s|$)", body) and out:
                break
            out.append(body.strip())
        return " ".join(x for x in out if x)
    return ""


def _cut(text, n: int = SUMMARY_MAX) -> str:
    s = " ".join(str(text or "").split())
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def parse_args(kinds=None, since_minutes=None, since=None, track=None) -> dict:
    """Check the arguments of list_activity. Raises ValueError with a
    message the Overseer can act on."""
    if isinstance(kinds, str):
        kinds = [k for k in re.split(r"[,\s]+", kinds) if k]
    wanted: list[str] = []
    for k in kinds or KINDS:
        k = str(k).strip().lower()
        for one in GROUPS.get(k, (k,)):
            if one not in KINDS:
                raise ValueError(
                    f"unknown kind {k!r}; the kinds are {', '.join(KINDS)}")
            if one not in wanted:
                wanted.append(one)
    minutes = DEFAULT_MINUTES
    if since_minutes not in (None, ""):
        try:
            minutes = int(since_minutes)
        except (TypeError, ValueError):
            raise ValueError("since_minutes must be a whole number") from None
        if not 1 <= minutes <= MAX_MINUTES:
            raise ValueError(
                f"since_minutes must be between 1 and {MAX_MINUTES}")
    since = str(since or "").strip().lower().replace(" ", "_") or None
    if since in ("none", "null"):
        since = None
    if since and since not in _since.NAMED:
        raise ValueError(
            f"unknown since {since!r}; use one of "
            f"{', '.join(_since.NAMED)}, or leave it out and pass "
            "since_minutes")
    track = str(track or "").strip().lower() or None
    if track and not _TRACK_RE.match(track):
        raise ValueError("track must be a track name such as reflect-worker")
    return {"kinds": wanted, "since_minutes": minutes, "since": since,
            "track": track}


def _head(path: Path) -> str:
    try:
        with open(path, "rb") as fh:
            return fh.read(_HEAD_BYTES).decode("utf-8", "replace")
    except OSError:
        return ""


def _md_files(folder: Path) -> list[Path]:
    try:
        with os.scandir(folder) as it:
            return [Path(e.path) for e in it
                    if e.name.endswith(".md") and not e.name.startswith(".")
                    and e.is_file()]
    except OSError:
        return []


def _rel(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def _file_id(root: Path, path: Path, head: str) -> str:
    """The scry ID when the file has a marker, else its path from the
    project root."""
    if "@scry.entry" in head:
        m = _MARKER_ID_RE.search(head.split("@scry.entry.end")[0])
        if m:
            return m.group(1)
    return _rel(root, path)


def _inbox_rows(root: Path, kinds: list[str], start: float) -> list[dict]:
    want = {k.split("/", 1)[1] for k in kinds if k in INBOX_KINDS}
    if not want:
        return []
    folder = root / "agent/runtime/tracks/originator/inbox"
    rows = []
    for p in _md_files(folder):
        named = ts_of(p.name)
        if named and named < start:
            continue  # the name carries the send time: no need to open it
        head = _head(p)
        fm, body = _fu._parse_yaml_fm(head)
        kind = read_kind(fm.get("kind"))
        at = ts_of(fm.get("at")) or named
        if kind not in want or not at or at < start:
            continue
        # A request for action items that are all completed waits on
        # nobody, however it was answered and whether or not it is read.
        if kind == "request" and voice_item_ref.all_items_closed(
                root, fm.get("action_items")):
            continue
        rows.append({
            "kind": f"inbox/{kind}",
            "track": str(fm.get("from") or "unknown").strip().lower(),
            "instance": None, "ts": at,
            "subject": _cut(fm.get("subject") or p.stem, 160),
            "summary": _cut(fm.get("summary") or body),
            "id": _file_id(root, p, head),
        })
    return rows


def _followup_folders(root: Path):
    """(track, instance, followup folder) for every track and instance.
    Instance 0 uses the track's own folder."""
    tracks = root / "agent/runtime/tracks"
    try:
        names = sorted(e.name for e in os.scandir(tracks)
                       if e.is_dir(follow_symlinks=False))
    except OSError:
        return
    for name in names:
        yield name, 0, tracks / name / "followup"
        try:
            inst = sorted(e.name for e in os.scandir(tracks / name / ".instances")
                          if e.is_dir() and e.name.isdigit())
        except OSError:
            inst = []
        for n in inst:
            yield name, int(n), tracks / name / ".instances" / n / "followup"


def _followup_rows(root: Path, kinds: list[str], start: float) -> list[dict]:
    rows = []
    for track, n, folder in _followup_folders(root):
        for kind, d in ((FOLLOWUP_OPEN, folder),
                        (FOLLOWUP_BLOCKED, folder / _fu.BLOCKED_SUBDIR_NAME)):
            if kind not in kinds:
                continue
            for p in _md_files(d):
                at = ts_of(p.name)
                row = {"kind": kind, "track": track, "instance": n}
                if kind == FOLLOWUP_BLOCKED:
                    info = _fu._extract_followup_info(p)
                    fm, _ = _fu._parse_yaml_fm(_head(p))
                    at = ts_of(fm.get("blocked_at")) or at
                    waiting = [w.lower() for w in info["waiting_on"]]
                    known = not info["waiting_on_heuristic"]
                    on_user = known and "originator" in waiting
                    # A followup still blocked on the user is listed
                    # whatever its age (originator, 2026-12-17).
                    if not on_user and (not at or at < start):
                        continue
                    row.update(waiting_on=waiting if known else ["not recorded"],
                               needs_user=on_user,
                               summary=_cut(info["blocked_on"]))
                else:
                    if not at or at < start:
                        continue
                    info = _fu._extract_followup_info(p)
                    row["summary"] = _cut(info["blocked_on"])
                row.update(ts=at or 0.0, subject=_cut(info["subject"], 160),
                           id=_rel(root, p))
                rows.append(row)
    return rows


def _report_rows(root: Path, start: float) -> list[dict]:
    rows = []
    tracks = root / "agent/runtime/tracks"
    try:
        names = sorted(e.name for e in os.scandir(tracks)
                       if e.is_dir(follow_symlinks=False))
    except OSError:
        return rows
    for track in names:
        for p in _md_files(tracks / track / "reports"):
            at = ts_of(p.name)
            if not at or at < start:
                continue
            head = _head(p)
            after = head.split("@scry.entry.end", 1)[-1]
            title = next((ln[2:].strip() for ln in after.splitlines()
                          if ln.startswith("# ")), "")
            inst = _INSTANCE_RE.search(p.stem)
            rows.append({
                "kind": REPORTS, "track": track,
                "instance": int(inst.group(1)) if inst else None, "ts": at,
                "subject": _cut(title or p.stem, 160),
                "summary": _cut(marker_summary(head)),
                "id": _file_id(root, p, head),
            })
    return rows


def list_activity(root: Path, args: dict, *, user: str = "",
                  conversation_id: str = "", now: float | None = None,
                  state_dir: Path | None = None) -> dict:
    """What list_activity answers. args comes from parse_args; user is
    the user on the call, conversation_id the provider's id of the call
    in progress (left out of since=last_call)."""
    now = time.time() if now is None else now
    state = state_dir or root / "agent/runtime/state"
    zone, zone_source = user_zone.zone_for_user(state / user_zone.STATE_FILE, user)
    span = _since.resolve(root, args, user=user, zone=zone, now=now,
                          conversation_id=conversation_id, state_dir=state)
    start, kinds = span["start"], args["kinds"]
    rows = (_inbox_rows(root, kinds, start)
            + _followup_rows(root, kinds, start)
            + (_report_rows(root, start) if REPORTS in kinds else []))
    if args["track"]:
        rows = [r for r in rows if r["track"] == args["track"]]
    rows.sort(key=lambda r: -r["ts"])
    groups: dict[str, dict] = {}
    kept = held = 0
    for r in rows:
        g = groups.setdefault(r["track"], {
            "track": r.pop("track"), "counts": {}, "more": 0, "rows": []})
        r.pop("track", None)
        g["counts"][r["kind"]] = g["counts"].get(r["kind"], 0) + 1
        if r.get("needs_user"):
            fits = held < MAX_NEEDS_USER
            held += fits
        else:
            in_track = sum(1 for x in g["rows"] if not x.get("needs_user"))
            fits = in_track < PER_TRACK and kept < MAX_ROWS
            kept += fits
        if not fits:
            g["more"] += 1
            continue
        ts = r.pop("ts")
        r["at"] = user_zone.local_iso(ts, zone) if ts else None
        r["minutes_ago"] = int((now - ts) // 60) if ts else None
        g["rows"].append(r)
    out = {
        "window": span["window"],
        "from": user_zone.local_iso(start, zone),
        "time_zone": zone,
        "count": len(rows),
        "more": sum(g["more"] for g in groups.values()),
        "tracks": list(groups.values()),
    }
    partial = (PARTIAL_NOTE.format(shown=len(rows) - out["more"],
                                   count=len(rows)) if out["more"] else "")
    notes = [n for n in (span.get("note"),
                         user_zone.UTC_NOTE if zone_source == "utc" else "",
                         partial) if n]
    if notes:
        out["note"] = " ".join(notes)
    return out


# -- mark_read ----------------------------------------------------------

FOLLOWUP_REFUSAL = ("A followup can't be marked read. It closes when its "
                    "track finishes the work.")
NOT_INBOX = ("Only an inbox message of the originator can be marked read; "
             "this id is not one.")
MAX_MARK = 50
_INBOX_REL = "agent/runtime/tracks/originator/inbox"
_SCRY_ID_RE = re.compile(r"^[^/\s]+~[0-9a-f]{8}$")
_NAME_OK = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._~-]*\.md$")


def as_list(value, limit: int) -> list[str]:
    """ids as the provider sent them: a list, or one string with the
    ids separated by commas or new lines."""
    if isinstance(value, str):
        value = re.split(r"[,\n]+", value)
    out = []
    for v in value or []:
        s = str(v or "").strip().strip("\"'")
        if s and s not in out:
            out.append(s)
    return out[:limit]


def _inbox_name(root: Path, ident: str) -> tuple[str, str]:
    """(file name, '') for an id of a message in the originator's inbox,
    else ('', why not)."""
    inbox = root / _INBOX_REL
    if _SCRY_ID_RE.match(ident):
        for p in _md_files(inbox):
            head = _head(p)
            if ident in head and _file_id(root, p, head) == ident:
                return p.name, ""
        return "", "not found in the inbox"
    path = Path(ident)
    if "followup" in path.parts:
        return "", FOLLOWUP_REFUSAL
    if len(path.parts) > 1:
        full = path if path.is_absolute() else root / path
        if full.parent not in (inbox, inbox / ".consumed"):
            return "", NOT_INBOX
    name = path.name if path.name.endswith(".md") else path.name + ".md"
    if not _NAME_OK.match(name):
        return "", NOT_INBOX
    return name, ""


def mark_read(root: Path, ids, *, user: str, via: str = "voice",
              now: float | None = None, state_dir: Path | None = None,
              receipts_path: Path | None = None) -> dict:
    """Move the originator's inbox messages named by ids to .consumed/
    and record when, and by which user, each one was moved. Each id is
    answered on its own. receipts_path is the dashboard's per-user read
    file; a moved message is also marked read there."""
    from agent.cli.ops.inbox import consume_inbox  # noqa: PLC0415
    now = time.time() if now is None else now
    state = state_dir or root / "agent/runtime/state"
    results, moved = [], []
    for ident in as_list(ids, MAX_MARK):
        name, why = _inbox_name(root, ident)
        if not name:
            results.append({"id": ident, "marked": False, "reason": why})
            continue
        fm, _ = _fu._parse_yaml_fm(_head(root / _INBOX_REL / name))
        out = consume_inbox("originator", file=name, source=via,
                            tracks_dir=root / "agent/runtime/tracks")
        if name in (out.get("consumed") or []):
            moved.append(name)
            results.append({"id": ident, "marked": True,
                            "subject": _cut(fm.get("subject") or name, 160)})
            continue
        reason = next((s.get("reason") for s in out.get("skipped") or []),
                      out.get("error") or "not-found")
        if (root / _INBOX_REL / ".consumed" / name).is_file():
            reason = "already marked read"
        elif reason == "not-found":
            reason = "not found in the inbox"
        results.append({"id": ident, "marked": False, "reason": reason})
    if moved:
        _since.record_read(state, user, moved, via, now)
        if receipts_path is not None and user:
            from agent.dashboard.core import inbox as _inbox  # noqa: PLC0415
            _inbox.mark_read(receipts_path, user, moved)
    return {"marked": len(moved), "results": results}


# -- the three tools as one call -----------------------------------------

TOOLS = ("list_activity", "read", "mark_read")


def run_tool(root: Path, name: str, params: dict, *, user: str,
             conversation_id: str = "", receipts_path: Path | None = None,
             via: str = "voice") -> tuple[int, dict]:
    """Run list_activity, read or mark_read for the user on a call.
    Returns (HTTP status, body): 400 with {"error"} when an argument is
    wrong, so the Overseer can correct the call; 200 otherwise. Used by
    the provider's webhook route and by the page's route, so both give
    the same answer."""
    params = params if isinstance(params, dict) else {}
    if name == "list_activity":
        try:
            args = parse_args(params.get("kinds"), params.get("since_minutes"),
                              params.get("since"), params.get("track"))
        except ValueError as exc:
            return 400, {"error": str(exc)}
        return 200, list_activity(root, args, user=user,
                                  conversation_id=conversation_id)
    if name == "read":
        from agent.dashboard import voice_read  # noqa: PLC0415
        zone, _ = user_zone.zone_for_user(user_zone.state_path(root), user)
        return 200, voice_read.read(root, params.get("ids"), zone=zone)
    if name == "mark_read":
        if not as_list(params.get("ids"), MAX_MARK):
            return 400, {"error": "ids required: the ids of inbox messages"}
        return 200, mark_read(root, params.get("ids"), user=user, via=via,
                              receipts_path=receipts_path)
    return 404, {"error": f"no such tool: {name}"}
