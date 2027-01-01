# <!-- @scry.entry
# id: code.benchmark-records-render~38b67087
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:event-log"
#   - "event-log"
#   - "topic:deliverable-records"
#   - "deliverable-records"
#   - "topic:rendered-files"
#   - "rendered-files"
# summary: >
#   Renders one marked Markdown file per deliverable from the benchmark
#   ledgers, at <dir>/<YYYY-MM>/<DD>/<deliverable id>.md by the day it was
#   declared, with its tasks, directives and last events in the body and flat
#   scalars in extras. Only files whose text changed are written, each built
#   outside agent/ and renamed into place. The dispatcher starts a detached
#   render when a ledger changed, only when REFLECT_RECORDS_RENDER is on
#   (off by default until unit U4 turns it on). Also: agent/records,
#   generated files, projection, reflect benchmark render-records,
#   records-render.json, /tmp/reflect-records-render.log, unit U3 of
#   design.event-log-in-scry.
# rationale: >
#   Scry holds the records only through files once the direct row writes are
#   gone; this is what writes them.
# applies: >
#   changing what a rendered deliverable file holds, turning the records
#   renderer on or off, debugging a missing or stale file under
#   agent/records, rendering the records into a scratch directory
# seeded_questions:
#   - "What writes the files under agent/records?"
#   - "How do I render the deliverable records into a directory?"
#   - "Why is agent/records empty or stale?"
#   - "REFLECT_RECORDS_RENDER setting"
# implements:
#   - "design.event-log-in-scry~171ba0ab"
# @scry.entry.end -->
"""One marked file per deliverable, rendered from the benchmark ledgers.

The files are generated: the same ledgers give the same bytes, a render
with nothing changed writes nothing, and nobody edits them by hand.

``render(project_root, out_dir)`` renders into any directory.
``start_if_due(project_root)`` is the dispatcher's call: it does nothing
unless the setting ``REFLECT_RECORDS_RENDER`` is on and a ledger changed
since the last render, and then starts ``python -m`` this module detached.
"""
# @scry.bind records-render-impl~68ad78f6 design.event-log-in-scry~171ba0ab#4
from __future__ import annotations

import argparse
import fcntl
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from agent.runtime.benchmark import ledger_months
from agent.runtime.benchmark.record_ledger import all_ledgers, ledger_file
from agent.runtime.benchmark.records import CARRY_EVENT, Records, files_stamp

OUT_REL = "agent/records"
SETTING = "REFLECT_RECORDS_RENDER"
STATE_REL = "agent/runtime/state/records-render.json"
LOCK_REL = "agent/runtime/state/records-render.lock"
# Where a file is built before it is renamed into place: outside agent/, so
# neither scry nor the record commit step ever sees a half-written file.
TMP_REL = ".records-render-tmp"
DISPATCH_LOG = "/tmp/reflect-records-render.log"
EVENTS_SHOWN = 5
_TRUTHY = frozenset(("1", "true", "yes", "on"))
_ID = re.compile(r"deliverable\.[a-z0-9_.-]+~[0-9a-f]+\Z")
_DAY = re.compile(r"(\d{4}-\d{2})-(\d{2})")


# ---------------------------------------------------------------------------
# Text that is safe in a marker and in the body
# ---------------------------------------------------------------------------

def clean(value: Any) -> str:
    """One printable line that holds no marker token and no comment end."""
    text = " ".join(str(value).split())
    text = "".join(c for c in text if c.isprintable())
    return text.replace("@scry", "scry").replace("-->", "->").replace("<!--", "<!")


def _scalar(value: Any) -> str | None:
    """A YAML scalar for an extras value; None when it has none."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            return None
        text = repr(value)
        # YAML reads 1e-05 as a string: it wants a dot.
        return f"{value:.10f}" if "e" in text else text
    if isinstance(value, str):
        return json.dumps(clean(value), ensure_ascii=False)
    return None


def _quote(text: str) -> str:
    return json.dumps(clean(text), ensure_ascii=False)


# ---------------------------------------------------------------------------
# One file
# ---------------------------------------------------------------------------

def day_of(row: dict[str, Any]) -> tuple[str, str]:
    """("YYYY-MM", "DD") of the day a record was declared."""
    for value in (row.get("created_at"),
                  (row.get("extras") or {}).get("estimate_declared_at")):
        m = _DAY.match(str(value or ""))
        if m:
            return m.group(1), m.group(2)
    return "0000-00", "00"


def rel_path(row: dict[str, Any]) -> str:
    month, day = day_of(row)
    return f"{month}/{day}/{row['id']}.md"


def authored(row: dict[str, Any]) -> bool:
    """An authored file holds this id, so no file is rendered for it."""
    path = row.get("current_path")
    return bool(path) and not str(path).startswith(OUT_REL + "/")


def _state(row: dict[str, Any]) -> str:
    extras = row.get("extras") or {}
    return str(extras.get("lifecycle_status")
               or extras.get("task_lifecycle_status") or "unknown")


def _log_of(project_root: Path, records: Records, row: dict[str, Any]) -> str:
    track = (row.get("extras") or {}).get("owning_track")
    path = ledger_file(records.tracks_root, track if isinstance(track, str) else None)
    try:
        return path.relative_to(Path(project_root).absolute()).as_posix()
    except ValueError:
        return path.as_posix()


def _extras(row: dict[str, Any], tasks: list, log: str, as_of: str) -> list[str]:
    ex = row.get("extras") or {}
    pairs = [
        ("track", ex.get("owning_track")),
        ("category", ex.get("category")),
        ("lifecycle_status", ex.get("lifecycle_status")),
        ("verified_done", ex.get("verified_done")),
        ("estimate_turns", ex.get("estimate_turns")),
        ("actual_turns", ex.get("actual_turns")),
        ("estimate_cost_usd", ex.get("estimate_cost_usd")),
        ("actual_cost_usd", ex.get("actual_cost_usd")),
        ("wakes", ex.get("actual_wakes")),
        ("reopen_count", ex.get("reopen_count")),
        ("rework_count", ex.get("rework_count")),
        ("tasks", len(tasks)),
        ("declared_at", row.get("created_at")),
        ("closed_at", ex.get("closed_at")),
        ("plan", ex.get("plan")),
        ("plan_unit", ex.get("plan_unit")),
        ("log", log),
        ("as_of", as_of),
    ]
    out = []
    for key, value in pairs:
        text = None if value is None else _scalar(value)
        if text is not None:
            out.append(f"  {key}: {text}")
    return out


def _body(row: dict[str, Any], tasks: list, events: list, log: str) -> list[str]:
    ex = row.get("extras") or {}
    title = clean(row.get("summary") or row["id"])
    out = [f"# {title}", "", f"Generated from `{log}`. Do not edit.", ""]
    facts = [
        ("Track", ex.get("owning_track")),
        ("State", _state(row)),
        ("Category", ex.get("category")),
        ("Declared", row.get("created_at")),
        ("Closed", ex.get("closed_at")),
        ("Plan", f"{ex['plan']} {ex.get('plan_unit') or ''}" if ex.get("plan") else None),
        ("Model", ex.get("actual_model") or ex.get("estimate_work_model")),
        ("Turns", _pair(ex, "turns")),
        ("Cost (USD)", _pair(ex, "cost_usd")),
        ("Wall clock (min)", _pair(ex, "wall_clock_min")),
    ]
    out += [f"- {name}: {clean(value)}" for name, value in facts if value]
    if tasks:
        out += ["", "## Tasks", ""]
        out += [f"- `{clean(t['id'])}` ({clean(_state(t))}): {clean(t.get('summary') or '')}"
                for t in tasks]
    messages = [m for m in ex.get("inbox_messages") or []
                if isinstance(m, dict) and m.get("msg_path")]
    if messages:
        out += ["", "## Directives", ""]
        out += [f"- {clean(Path(str(m['msg_path'])).name)}" for m in messages]
    if events:
        out += ["", "## Last events", "",
                "Older events are in the log.", ""]
        out += [f"- {clean(at)} {clean(event)}" + (f" by {clean(by)}" if by else "")
                for at, event, by in events]
    return out


def _pair(extras: dict[str, Any], what: str) -> str | None:
    parts = []
    for name, key in (("estimate", f"estimate_{what}"), ("actual", f"actual_{what}")):
        value = extras.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            parts.append(f"{name} {round(value, 2):g}")
    return ", ".join(parts) or None


def render_text(project_root: Path, records: Records, row: dict[str, Any],
                tasks: list, events: list, as_of: str) -> str:
    """The whole file of one deliverable. Reads no clock and no file."""
    ex = row.get("extras") or {}
    title = clean(row.get("summary") or row["id"])
    track = clean(ex.get("owning_track") or "unowned")
    log = _log_of(project_root, records, row)
    summary = f"{title.rstrip('.')}. Deliverable of {track}: {_state(row)}."
    also: list[str] = []
    for task in tasks:
        also.append(clean(task["id"]))
        name = clean(task.get("summary") or "")
        if name and name != title and name not in also:
            also.append(name)
    if also:
        summary += " Also: " + ", ".join(also)
    tags = ["topic:deliverable-record", "deliverable-record", f"track:{track}", track]
    status = clean(row.get("status") or "active") or "active"
    lines = [
        "<!-- @scry.entry",
        f"id: {row['id']}",
        "kind: deliverable",
        f"status: {status}",
        "weight: 0.2",
        "extras:",
        *_extras(row, tasks, log, as_of),
        "tags: " + json.dumps(tags, ensure_ascii=False),
        f"summary: {_quote(summary)}",
        "rationale: " + _quote(f"Generated from {log}. Do not edit."),
        "applies: " + _quote(
            f"looking up this deliverable, checking what {track} was asked "
            "and whether it is done"),
        "seeded_questions:",
        f"  - {_quote(title)}",
        "@scry.entry.end -->",
        "",
        *_body(row, tasks, events, log),
    ]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# All of them
# ---------------------------------------------------------------------------

def events_of(tracks_root: Path) -> dict[str, list[tuple[str, str, str]]]:
    """(at, event, by) of every ledger line, per record, oldest first."""
    found: dict[str, list[tuple[str, str, str]]] = {}
    for path in all_ledgers(tracks_root):
        for line in ledger_months.history(path):
            event = str(line.get("event") or line.get("op") or "")
            if event == CARRY_EVENT:  # a copy of the row, not an event
                continue
            doc = line.get("doc")
            if isinstance(doc, str) and doc:
                found.setdefault(doc, []).append(
                    (str(line.get("at") or ""), event, str(line.get("by") or "")))
                continue
            rows = line.get("rows")
            if event != "attribute" or not isinstance(rows, dict):
                continue
            for rdoc, patch in rows.items():
                if not isinstance(patch, dict):
                    continue
                at = line.get("at") or patch.get("updated_at") or line.get("ended_at")
                found.setdefault(rdoc, []).append(
                    (str(at or ""), event, str(line.get("wake_id") or "")))
    for events in found.values():
        events.sort()
    return found


def _existing(out_dir: Path) -> dict[str, list[Path]]:
    """Rendered files by name, from the <YYYY-MM>/<DD> directories."""
    found: dict[str, list[Path]] = {}
    for path in out_dir.glob("*/*/deliverable.*.md"):
        found.setdefault(path.name, []).append(path)
    return found


def _write(path: Path, data: bytes, tmp_dir: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=tmp_dir, suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def render(project_root: Path, out_dir: Path) -> dict[str, Any]:
    """Render every deliverable into ``out_dir``. Writes changed files only.

    A file is removed only when its record now belongs at another path or
    an authored file holds its id. A record the fold does not hold keeps
    its file.
    """
    project_root, out_dir = Path(project_root).absolute(), Path(out_dir).absolute()
    agent_dir = project_root / "agent"
    tmp_dir = (project_root / TMP_REL if out_dir.is_relative_to(agent_dir)
               else out_dir.parent / TMP_REL)
    records = Records.open(project_root)
    stamp = records.stamp()
    deliverables = records.deliverables()
    tasks: dict[str, list] = {}
    for task in records.tasks():
        parent = (task.get("extras") or {}).get("deliverable_id")
        if isinstance(parent, str):
            tasks.setdefault(parent, []).append(task)
    events = events_of(records.tracks_root)
    existing = _existing(out_dir)
    result: dict[str, Any] = {"stamp": stamp, "written": 0, "unchanged": 0,
                              "removed": 0, "skipped": [], "errors": []}
    for row in deliverables:
        doc = row["id"]
        if not _ID.match(doc) or len(doc) > 200:
            result["skipped"].append(doc)
            continue
        stale = existing.get(f"{doc}.md", [])
        target = None
        try:
            if authored(row):
                result["skipped"].append(doc)
            else:
                target = out_dir / rel_path(row)
                own = tasks.get(doc, [])
                seen = [e for d in (doc, *(t["id"] for t in own)) for e in events.get(d, [])]
                as_of = max((e[0] for e in seen), default="") or str(row.get("updated_at") or "")
                data = render_text(
                    project_root, records, row, own,
                    events.get(doc, [])[-EVENTS_SHOWN:], as_of,
                ).encode("utf-8", "replace")
                if target.is_file() and target.read_bytes() == data:
                    result["unchanged"] += 1
                else:
                    _write(target, data, tmp_dir)
                    result["written"] += 1
            for path in stale:
                if path != target:
                    path.unlink(missing_ok=True)
                    result["removed"] += 1
        except Exception as exc:  # noqa: BLE001 - one record never stops the rest
            result["errors"].append(f"{doc}: {type(exc).__name__}: {exc}")
    try:
        tmp_dir.rmdir()
    except OSError:
        pass
    return result


def describe(result: dict[str, Any]) -> str:
    line = (f"records render: {result['written']} written, "
            f"{result['unchanged']} unchanged, {result['removed']} removed, "
            f"{len(result['skipped'])} skipped")
    if result["errors"]:
        line += f", {len(result['errors'])} failed (first: {result['errors'][0]})"
    return line


# ---------------------------------------------------------------------------
# The dispatcher's render into agent/records
# ---------------------------------------------------------------------------

def enabled(project_root: Path) -> bool:
    """True when the setting is on. Unset or anything else is off."""
    from agent.lib import reflect_env  # noqa: PLC0415

    raw = reflect_env.get(SETTING, project_root, reflect_env.global_file(project_root))
    return (raw or "").strip().lower() in _TRUTHY


def _last_stamp(project_root: Path) -> str | None:
    try:
        return json.loads((project_root / STATE_REL).read_text(encoding="utf-8"))["stamp"]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def due(project_root: Path) -> bool:
    """True when a ledger's size or time differs from the last render."""
    tracks = Path(project_root).absolute() / "agent" / "runtime" / "tracks"
    return files_stamp(tracks) != _last_stamp(Path(project_root))


def run_due(project_root: Path) -> dict[str, Any] | None:
    """Render into agent/records and remember the ledger stamp. None when
    another render holds the lock."""
    project_root = Path(project_root)
    lock = project_root / LOCK_REL
    lock.parent.mkdir(parents=True, exist_ok=True)
    with open(lock, "ab") as fh:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return None
        result = render(project_root, project_root / OUT_REL)
        state = project_root / STATE_REL
        _write(state, (json.dumps({"stamp": result["stamp"]}) + "\n").encode(),
               state.parent)
        return result


def start_if_due(project_root: Path) -> bool:
    """Start a detached render when the setting is on and a ledger changed.
    Returns at once and never raises."""
    try:
        root = Path(project_root)
        if not enabled(root) or not due(root):
            return False
        with open(DISPATCH_LOG, "a") as log_fd:
            subprocess.Popen(
                [sys.executable, "-m", "agent.runtime.benchmark.render_records",
                 "--root", str(root)],
                cwd=str(root), start_new_session=True,
                stdin=subprocess.DEVNULL, stdout=log_fd, stderr=log_fd)
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"[records-render] start error: {exc}", file=sys.stderr)
        return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="render the records into agent/records")
    parser.add_argument("--root", required=True, type=Path)
    result = run_due(parser.parse_args(argv).root)
    if result is None:
        return 0
    if result["written"] or result["removed"] or result["errors"]:
        print(describe(result), flush=True)
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
