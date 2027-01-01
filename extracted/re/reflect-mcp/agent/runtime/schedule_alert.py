# @scry.entry
# id: code.dispatch-schedule-alert~0ab22cb6
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:dispatcher"
#   - "dispatcher"
#   - "topic:scheduler"
#   - "scheduler"
#   - "topic:schedule-files"
#   - "schedule-files"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   The dispatcher's schedule message (design
#   design.scheduled-recurring-tasks~664ac68f, DR12.1; architect request
#   5c13cf9f). On every live tick the dispatcher reads the findings of
#   agent/lib/schedule_findings.collect for every tracks folder it fires
#   (the orchestrator's and each linked project's) and sends the track
#   that holds a schedule file one message, in that track's own inbox,
#   for each new FAIL finding (rows schedule-files, schedule-recipient,
#   schedule-template, schedule-due-error) on a track the dispatcher
#   evaluates, once the file has been as it is for 10 minutes. One
#   message per track per tick; one message for each version of a file
#   (st_mtime_ns), and again when a finding clears and comes back. WARN
#   findings send nothing. State is agent/runtime/state/schedule-alert.json
#   (gitignored), keyed by the schedule file's real path and the row.
#   A failing schedule check (row schedule-check-error,
#   design.schedule-checks~0a841a52 section 9) is one of those rows: its
#   message carries the exit code and, in an untrusted-data block, the
#   reason and standard error, and is sent again after a run that is not
#   an error. After 24 hours of unbroken errors the same pass raises one
#   alarm (key schedule-check:<track>/<id>, section 9.1), recorded in
#   the schedule-checks folder's <key>.alarm.json, with up to 3 attempts
#   when every push fails.
#   Also: schedule alert, refused schedule file message, scheduler will
#   not fire, dispatch.schedule-check log line, _schedule_alert_step,
#   schedule-alert.json, from supervisor message to a track, check error
#   message, schedule check alarm, alarm.json.
# rationale: >
#   Twenty-two schedule files were refused for five days in December
#   2026 and nothing told anyone; reflect doctor names them only to
#   someone who runs it. A schedule file is repaired by an edit, which
#   the track that owns it can make.
# applies: debugging a missing or repeated schedule message, changing
#   when the dispatcher sends a schedule message, reading
#   schedule-alert.json, adding a dispatcher message to a track
# seeded_questions:
#   - "How does a track learn that one of its schedule files does not fire?"
#   - "Why did the schedule message not repeat?"
#   - "Where is the schedule alert state kept?"
#   - "dispatch.schedule-check schedule-alert.json"
#   - "dispatcher message refused schedule file to track"
# @scry.entry.end
"""The dispatcher's schedule message: the track whose ``schedule/``
folder holds a file the scheduler will not fire gets one message.

``run(root)`` is the whole step.  It is called by
``agent.runtime.dispatch._schedule_alert_step`` on every live tick.
Its findings come from ``agent.lib.schedule_findings.collect``, the
function ``reflect doctor`` builds its schedule rows from.
"""
from __future__ import annotations

import json
import logging
import os
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from agent.lib import alarms, schedule_findings, untrusted
from agent.lib.schedule_check_run import state_file
from agent.lib.secret_redact import redact

logger = logging.getLogger(__name__)

STATE_REL = Path("agent") / "runtime" / "state" / "schedule-alert.json"
TRACKS_REL = Path("agent") / "runtime" / "tracks"
LESSON = (
    "lesson.schedule-file-is-checked-with-the-schedulers-loader-"
    "after-it-is-written~be908b2e"
)
_SUBJECT_MAX = 120
_SUMMARY_MAX = 500
# A check that has been errors this long raises an alarm (design
# design.schedule-checks~0a841a52, section 9.1), pushed at most this
# many times when no push gets through.
ALARM_AFTER_S = 24 * 60 * 60
ALARM_ATTEMPTS = 3

# What the scheduler does with a file, by row.
_WHAT_HAPPENS = {
    "schedule-files": (
        "The scheduler refuses this file on every tick, so it never fires."
    ),
    "schedule-recipient": (
        "The scheduler skips this schedule each time it is due, because "
        "there is no track to deliver it to, so it never fires."
    ),
    "schedule-template": (
        "The scheduler skips this schedule each time it is due, because "
        "the message it would send is not valid mail, so it never fires."
    ),
    "schedule-due-error": (
        "The scheduler skips this schedule on every tick, because it "
        "cannot work out when the schedule is due, so it never fires."
    ),
}


def default_tracks_dirs(root: Path) -> list[Path]:
    """Every tracks folder the dispatcher fires: the orchestrator's and
    each linked project's, in the order ``_fire_tracks`` walks them."""
    from agent.runtime.lib.linked_projects import (  # noqa: PLC0415
        each_linked_project_root,
    )

    out = []
    for proj_root in each_linked_project_root(Path(root)):
        td = Path(proj_root) / TRACKS_REL
        if td.is_dir():
            out.append(td)
    return out


def key_of(finding: schedule_findings.Finding) -> str:
    """The state key: the schedule file's real path and the row.  The
    real path tells apart two tracks folders with a track of the same
    name, and one file reached through a linked project's symlink."""
    return f"{os.path.realpath(finding.path)}|{finding.row}"


def _load(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def _cut(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 3].rstrip() + "..."


def _is_check(f) -> bool:
    return f.row == schedule_findings.CHECK_ERROR_ROW


def subject_of(track: str, findings: list) -> str:
    files = sorted({f.file for f in findings})
    checks = [f for f in findings if _is_check(f)]
    one = len(files) == 1
    name = f"{track}/schedule/{files[0]}"
    if not checks:
        text = (f"Schedule: {name} does not fire" if one else
                f"Schedule: {len(files)} files in {track}/schedule/ do not fire")
    elif len(checks) == len(findings):
        text = (f"Schedule: the check of {name} fails" if one else
                f"Schedule: {len(files)} checks in {track}/schedule/ fail")
    else:
        text = (f"Schedule: {name} needs a fix" if one else
                f"Schedule: {len(files)} files in {track}/schedule/ need a fix")
    return _cut(text, _SUBJECT_MAX)


def summary_of(track: str, findings: list) -> str:
    parts = []
    failing = sorted({f.file for f in findings if _is_check(f)})
    refused = sorted({f.file for f in findings if not _is_check(f)})
    if refused:
        parts.append(
            f"The scheduler will not fire {len(refused)} schedule file(s) of "
            f"track {track}: {', '.join(refused)}. Make each file load, or set "
            f"enabled: false, then check with reflect schedule show or "
            f"reflect doctor."
        )
    if failing:
        parts.append(
            f"The check of {len(failing)} schedule file(s) of track {track} "
            f"ended in an error: {', '.join(failing)}. Nothing fires until it "
            f"works: fix it and try it with reflect schedule check."
        )
    return _cut(" ".join(parts), _SUMMARY_MAX)


def _outside_text(f) -> str:
    """The reason and the standard errors of a failing check, redacted:
    text reflect did not compose."""
    lines = [f"Reason: {f.reason}"]
    for script, _code, stderr in f.check_failure.scripts:
        if stderr.strip():
            lines += [f"Standard error of {script}:", stderr.rstrip("\n")]
    return redact("\n".join(lines))[0]


def _check_text(f, block: str, nonce: str) -> str:
    failure = f.check_failure
    stem = Path(f.file).stem
    exits = "".join(
        f"The script `{script}` ended with exit code {code}. "
        for script, code, _stderr in failure.scripts
    )
    return (
        f"## {f.shown}\n\n"
        f"The file is `{f.path}`. The last run of its check was an error, so "
        f"nothing is sent until the check works. Errors in a row: "
        f"{failure.count}, the first at {failure.since}. {exits}\n\n"
        f"{untrusted.wrap(block, nonce)}\n\n"
        f"Fix the check, or set `enabled: false` in the file. "
        f"`reflect schedule check {f.track} {stem}` runs it now and sends "
        f"nothing. The originator gets one alarm when a check has been "
        f"errors without a break for 24 hours.\n"
    )


def _finding_text(f) -> str:
    stem = Path(f.file).stem
    fired = (
        f"It last fired at {f.last_fired_at}."
        if f.last_fired_at else "It has never fired."
    )
    return (
        f"## {f.shown}\n\n"
        f"The file is `{f.path}`. The check `{f.row}` found this: "
        f"{f.reason.rstrip('.')}.\n\n"
        f"{_WHAT_HAPPENS.get(f.row, 'The scheduler does not fire it.')} "
        f"{fired}\n\n"
        f"To repair it, make the file load, or set `enabled: false` in "
        f"it. Then check it with `reflect schedule show {f.track} {stem}` "
        f"or `reflect doctor`.\n"
    )


def message_of(track: str, findings: list, at: datetime, msg_id: str) -> str:
    """The whole inbox file for one track, frontmatter and body."""
    blocks = {f: _outside_text(f) for f in findings if _is_check(f)}
    # One nonce for all the blocks of a message (section 8.1).
    nonce = untrusted.new_nonce(blocks.values()) if blocks else ""
    refused = len(blocks) < len(findings)
    title = "do not fire" if refused else "have a failing check"
    how = ", with the scheduler's own loader," if refused else ""
    body = (
        f"# Schedule files of {track} that {title}\n\n"
        f"The dispatcher checked the schedule files of track `{track}` "
        f"at {at.strftime('%Y-%m-%dT%H:%M:%SZ')}{how} "
        f"and found what follows.\n\n"
    )
    body += "\n".join(
        _check_text(f, blocks[f], nonce) if _is_check(f) else _finding_text(f)
        for f in findings
    )
    if refused:
        body += (
            "\n## Before you edit a file\n\n"
            "An interval schedule that has never fired fires at the next tick "
            "once its file loads. The lesson "
            f"`{LESSON}` says how to avoid an unwanted fire: write the "
            "file with `enabled: false`, check that it loads, then switch it "
            "on.\n"
        )
    body += (
        "\nIf this track did not write the file and cannot tell what the "
        "schedule should be, send the originator a message that names "
        "the file and the reason, instead of guessing.\n\n"
    )
    if refused:
        body += (
            "The dispatcher sends this message once for each version of a "
            "file. It sends it again only when the file is written again and "
            "still does not fire 10 minutes later, or when the problem clears "
            "and comes back.\n"
        )
    else:
        body += (
            "The dispatcher sends this message once. It sends it again when "
            "the file is written again and its check still ends in an error, "
            "or when a run passes or skips and a later one is an error.\n"
        )
    return (
        f"---\n"
        f"from: supervisor\n"
        f"to: {track}\n"
        f"at: {at.strftime('%Y-%m-%dT%H-%M-%SZ')}\n"
        f"kind: report\n"
        f"schema_version: 1\n"
        f"id: {msg_id}\n"
        f"subject: {json.dumps(subject_of(track, findings))}\n"
        f"summary: {json.dumps(summary_of(track, findings))}\n"
        f"---\n\n"
        f"{body}"
    )


def _ts(stamp: str) -> float | None:
    try:
        found = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except ValueError:
        return None
    if found.tzinfo is None:
        found = found.replace(tzinfo=timezone.utc)
    return found.timestamp()


def _alarm(root: Path, f, at: datetime) -> bool:
    """Raise the alarm of one failing check if it is owed (section 9.1).

    ``<key>.alarm.json`` holds the run of errors already alarmed for, by
    the time it began, and the pushes that failed for it. Only this pass
    writes it.
    """
    since = f.check_failure.since
    began = _ts(since)
    if began is None or at.timestamp() - began < ALARM_AFTER_S:
        return False
    path = state_file(f.path, ".alarm.json")
    data = _load(path)
    if data.get("alarmed_for") == since:
        return False
    ident = Path(f.file).stem
    when = datetime.fromtimestamp(began, timezone.utc).strftime("%Y-%m-%d %H:%M")
    # No reason and no script output: a live call reads an alarm aloud.
    outcome = alarms.raise_alarm(
        root,
        f"Schedule check failing: {f.track}/{ident}. Every check since "
        f"{when} UTC has been an error.",
        key=f"schedule-check:{f.track}/{ident}",
        url=f"/t/{f.track}",
        now=at,
    )
    if outcome.get("outcome") != "raised":
        return False  # raised within the hour: ask again later
    attempts = 0
    if data.get("attempts_for") == since:
        attempts = int(data.get("attempts") or 0)
    pushed = outcome.get("pushed") or {}
    record: dict = {"attempts_for": since, "attempts": attempts}
    if all(result == "failed" for result in pushed.values()):
        record["attempts"] = attempts + 1
        if record["attempts"] >= ALARM_ATTEMPTS:
            record["alarmed_for"] = since
    else:
        record["alarmed_for"] = since
    _write(path, json.dumps(record) + "\n")
    return True


def _slug(track: str) -> str:
    return "".join(c if c.isalnum() or c in "-_" else "-" for c in track)


def run(root: Path, *, tracks_dirs: list[Path] | None = None,
        now: datetime | None = None) -> str:
    """Make the check once: collect, decide, send, save the state.

    ``root`` is the orchestrator root, where the state file lives.
    ``tracks_dirs`` defaults to every tracks folder the dispatcher
    fires.  ``now`` is an aware UTC datetime (default: the clock).
    Returns one line for the dispatcher's log.  A tracks folder whose
    check raises keeps the state it had and is counted in the line.
    """
    root = Path(root)
    at = now or datetime.now(timezone.utc)
    if at.tzinfo is None:
        at = at.replace(tzinfo=timezone.utc)
    naive = at.astimezone(timezone.utc).replace(tzinfo=None)
    now_ts = at.timestamp()
    if tracks_dirs is None:
        tracks_dirs = default_tracks_dirs(root)

    state_path = root / STATE_REL
    state = _load(state_path)
    known = state.get("findings")
    known = known if isinstance(known, dict) else {}

    keep: dict[str, dict] = {}
    pending: dict[tuple[str, str], list] = defaultdict(list)
    failing: list = []
    files = fails = errors = 0
    for tracks_dir in tracks_dirs:
        tracks_dir = Path(tracks_dir)
        try:
            scan = schedule_findings.collect(tracks_dir, now=naive)
        except Exception:  # noqa: BLE001 - one folder must not stop the rest
            errors += 1
            prefix = os.path.realpath(tracks_dir) + os.sep
            keep.update({k: v for k, v in known.items() if k.startswith(prefix)})
            continue
        files += scan.files
        for f in scan.findings:
            if f.status != schedule_findings.FAIL:
                continue
            fails += 1
            if _is_check(f):
                failing.append(f)
            if not f.evaluated or f.row not in schedule_findings.FAIL_ROWS:
                continue
            try:
                mtime_ns = f.path.stat().st_mtime_ns
            except OSError:
                continue
            key = key_of(f)
            before = known.get(key) if isinstance(known.get(key), dict) else None
            if before is not None:
                keep[key] = before  # the finding still stands
            if now_ts - mtime_ns / 1e9 <= schedule_findings.SCHEDULE_OVERDUE_SECS:
                continue  # being written or corrected: wait
            since = None
            if _is_check(f):
                since = f.check_failure.since
                checked = _ts(f.check_failure.checked_at)
                if checked is not None and mtime_ns / 1e9 > checked + 1:
                    continue  # edited since the error: wait for a run
            if (before is not None and before.get("mtime_ns") == mtime_ns
                    and before.get("since") == since):
                continue  # this version, and this run of errors, was sent
            pending[(str(tracks_dir), f.track)].append((key, mtime_ns, f))

    sent: list[str] = []
    for (tracks_dir, track), items in pending.items():
        track_dir = Path(tracks_dir) / track
        findings = [f for _, _, f in items]
        msg_id = str(uuid.uuid4())
        name = (f"{at.strftime('%Y-%m-%dT%H-%M-%SZ')}-schedule-files-"
                f"{_slug(track)}-{msg_id[:8]}.md")
        try:
            if not track_dir.is_dir():
                raise OSError(f"no track folder {track_dir}")
            inbox = track_dir / "inbox"
            inbox.mkdir(exist_ok=True)
            tmp = inbox / f".{name}.tmp"
            tmp.write_text(message_of(track, findings, at, msg_id), encoding="utf-8")
            tmp.replace(inbox / name)
        except OSError:
            continue  # not sent: leave unmarked, so the next tick sends it
        sent.append(f"{track}({len(findings)})")
        for key, mtime_ns, f in items:
            keep[key] = {
                "track": f.track,
                "file": f.file,
                "row": f.row,
                "mtime_ns": mtime_ns,
                "sent_at": at.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "message_id": msg_id,
            }
            if _is_check(f):
                keep[key]["since"] = f.check_failure.since

    _write(state_path, json.dumps({
        "version": 1,
        "checked_at": at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "findings": keep,
    }, indent=2, sort_keys=True) + "\n")
    raised = 0
    for f in failing:
        try:
            raised += _alarm(root, f, at)
        except Exception:  # noqa: BLE001 - the next pass tries again
            logger.warning("[schedule-check] alarm for %s failed", f.shown,
                           exc_info=True)

    line = f"files={files} fail={fails} sent={len(sent)}"
    if sent:
        line += f" ({', '.join(sent)})"
    if raised:
        line += f" alarms={raised}"
    if errors:
        line += f" errors={errors}"
    return line
