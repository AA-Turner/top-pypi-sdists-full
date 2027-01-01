# <!-- @scry.entry
# id: code.benchmark-derived-wake-backfill~c1ff0bea
# kind: code
# status: active
# weight: 0.6
# tags:
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:cost-attribution"
#   - "cost-attribution"
#   - "topic:threads"
#   - "threads"
#   - "backfill"
#   - "scope:reflect-runtime"
#   - "reflect-runtime"
# summary: >
#   Writes derived wake entries into deliverable records. Input is a
#   JSON-lines file with one deliverable per line, each naming the
#   wakes found for it from files and the report files each wake wrote
#   (the format of derived-links-2026-12-15-to-17.jsonl from the Threads
#   backfill). For each deliverable row that exists it adds one
#   extras.wakes entry per derived wake, with `reports` in the shape
#   attribution writes and `derived: true`, and no cost or share. An
#   entry attribution already wrote for the same wake id keeps its
#   fields and only gains `reports` when it has none. A second run
#   changes nothing. A deliverable with no row is counted and skipped,
#   unless --create-from names a file of saved rows: then the row is
#   put back from its line in that file with `recreated: true`, and an
#   existing row is never overwritten. --create-from also puts back the
#   saved deliverable rows the links file does not name and the saved
#   task rows whose deliverable has a row. A saved deliverable is left
#   out (`replaced`) when a row in the ledger already links one of its
#   inbox messages. Run by hand:
#   python -m agent.runtime.benchmark.bmk5_backfill FILE [--create-from ROWS].
#   Also: bmk5_backfill, threads backfill writer, derived wakes,
#   extras.wakes reports, derived true, idempotent backfill, re-apply
#   after scry restore, deliverable four links, recreate lost
#   deliverable rows, recreated true, create mode, recovered rows file,
#   put back task rows, created_saved, tasks_created, replaced,
#   tasks_of_replaced, tasks_no_deliverable, message linked twice.
# rationale: >
#   Deliverables accepted before attribution wrote wake entries have no
#   wake or report link, so the Threads view would show them empty.
#   The links can be derived once from wake transcripts; this applies
#   them to the ledger, and can apply them again after a database
#   restore removes them.
# applies: >
#   backfilling deliverable wake and report links, re-applying derived
#   links after a scry restore, reading an extras.wakes entry marked
#   derived, changing the extras.wakes entry shape
# seeded_questions:
#   - "How do I write derived wake and report links into the deliverable ledger?"
#   - "What does derived true mean on an extras.wakes entry?"
#   - "How do I re-apply the Threads backfill after a scry restore?"
#   - "How do I put back deliverable rows a scry restore removed?"
#   - "What does recreated true mean on a deliverable record?"
#   - "How do I put back task rows a scry restore removed?"
#   - "Why was a saved deliverable row not put back (replaced)?"
#   - "bmk5_backfill derived wakes reports idempotent"
# @scry.entry.end -->
"""Backfill of derived wake entries on deliverable records.

Attribution (``bmk5_attribution``) writes an ``extras.wakes`` entry at
the end of each wake. Wakes that ended before attribution existed have
no entry. This module writes entries for them from a file of links
that were derived from the wake directories and transcripts.

A derived entry::

    {"wake_id": "...", "instance": 1, "model": null, "share": null,
     "cost_usd": null, "turns": null, "wall_clock_min": null,
     "ended_at": "...", "reports": ["agent/runtime/tracks/t/reports/x.md"],
     "derived": true, "derived_from": "<source tag>"}

- ``reports`` is the list attribution writes: paths relative to the
  repository root of the report files the wake itself wrote. It is
  ``[]`` when the wake wrote none and ``null`` when its transcript was
  not there to read.
- Cost, turns, minutes and share are ``null``: which followups the wake
  held is not known, so its share of the wake's cost is not known.
- The ``actual_*`` sums are not touched. If attribution later adds an
  entry to the same record it recomputes them from all entries, and the
  null cost of a derived entry makes ``actual_cost_usd`` null (unknown).

Rules:

- A record with no row is skipped and counted (``no_row``).
- An entry already there for the same wake id keeps every field it
  has. It gains ``reports`` only when it has no list for it.
- Entries stay sorted by wake id, which starts with the wake's start
  time, so a derived first wake comes before later attributed wakes.
- Only the ``wakes`` key of extras changes. Each row is read and
  written inside one BEGIN IMMEDIATE transaction (rule L9).
- A row is written only when its entries changed, so a second run
  writes nothing.

Create mode (``create_rows`` / ``--create-from ROWS``). A planner-
declared deliverable is one database row with no file, so a restore of
the database to an older copy removes it and nothing rebuilds it
(lesson.pathless-deliverable-rows-lost-on-scry-db-restore~b1f486cf).
ROWS is a JSON-lines file of saved rows, one per line, with the
scry__doc columns as keys (the format of
recovered-rows-2026-12-17T02-47Z.jsonl). For a record whose
deliverable has no row:

- with a line for it in ROWS, the row is inserted with that line's
  summary, status, weight, created_at and extras, the derived wake
  entries are merged in, and extras gains::

      "recreated": true, "recreated_at": "<now>",
      "recreated_from": "<source tag>",
      "recreated_kind": "recovered" | "rebuilt",
      "recreated_row_as_of": "<the saved row's updated_at, or null>"

  ``recovered`` means every column is the row as it was stored;
  ``rebuilt`` means the line was put together from other files
  (its ``rebuilt`` key is true) and says how in ``rebuilt_how``.
- with no line for it, it is counted (``no_row_source``) and nothing
  is inserted. No value is made up.

A row that exists is never replaced or changed by create mode; it
takes the ordinary path above. So a second run creates nothing.

Create mode also puts back saved rows the links file does not name:

- A saved deliverable row that has no row and is not named in the
  links file is inserted the same way, with the same marks and no
  derived wake entries (``created_saved``).
- A saved deliverable is left out when a deliverable row in the ledger
  already links one of its inbox messages: the planner has replaced
  it, and putting it back would link that message twice. It is listed
  under ``replaced`` with the rows that hold the message. This test
  also applies to a deliverable the links file names. A message is
  matched by the track in its path and its file name, so a message
  moved to ``.consumed/`` or to another instance's inbox still matches.
- A saved task row that has no row is inserted when the deliverable
  named in its ``extras.deliverable_id`` has a row after the
  deliverable step, with the same marks (``tasks_created``). The task
  of a replaced deliverable (``tasks_of_replaced``) and a task whose
  deliverable has no row (``tasks_no_deliverable``) stay in the file.
- A task row that exists is never changed (``tasks_existing`` counts
  them).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from contextlib import nullcontext
from pathlib import Path
from typing import Any

from agent.lib.root import resolve_project_root
from agent.runtime.benchmark.records import Records
from agent.runtime.benchmark.record_ledger import tracks_root_for

DEFAULT_SOURCE = "threads-backfill"


def load_records(path: Path) -> list[dict[str, Any]]:
    """One JSON object per non-empty line; a line that is not an object is an error."""
    out: list[dict[str, Any]] = []
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if not line.strip():
                continue
            obj = json.loads(line)
            if not isinstance(obj, dict) or not obj.get("deliverable_id"):
                raise ValueError(f"{path}:{n}: not a record with deliverable_id")
            out.append(obj)
    return out


def _reports(wake: dict[str, Any]) -> list[str] | None:
    """Report paths of one derived wake: files that existed when derived."""
    if not wake.get("transcript_present", True):
        return None
    out: list[str] = []
    for r in wake.get("reports") or []:
        path = r.get("path") if isinstance(r, dict) else r
        exists = r.get("exists", True) if isinstance(r, dict) else True
        if isinstance(path, str) and path and exists and path not in out:
            out.append(path)
    return out


def derived_entries(record: dict[str, Any], source: str = DEFAULT_SOURCE) -> list[dict[str, Any]]:
    """The extras.wakes entries one record asks for, one per wake id."""
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for w in record.get("wakes") or []:
        wid = w.get("wake_id") if isinstance(w, dict) else None
        if not wid or wid in seen:
            continue
        seen.add(wid)
        out.append({
            "wake_id": wid,
            "instance": int(w.get("instance") or 0),
            "model": None,
            "share": None,
            "cost_usd": None,
            "turns": None,
            "wall_clock_min": None,
            "ended_at": w.get("ended_at"),
            "reports": _reports(w),
            "derived": True,
            "derived_from": source,
        })
    return out


def apply_backfill(
    extras: dict[str, Any], entries: list[dict[str, Any]]
) -> dict[str, Any] | None:
    """Copy of extras with the derived entries merged in, or None if nothing changes."""
    current = extras.get("wakes")
    wakes = [dict(w) for w in current if isinstance(w, dict)] if isinstance(current, list) else []
    by_id = {w.get("wake_id"): w for w in wakes}
    changed = False
    for e in entries:
        have = by_id.get(e["wake_id"])
        if have is None:
            new = dict(e)
            wakes.append(new)
            by_id[e["wake_id"]] = new
            changed = True
        elif not isinstance(have.get("reports"), list) and isinstance(e["reports"], list):
            have["reports"] = list(e["reports"])
            changed = True
    if not changed:
        return None
    wakes.sort(key=lambda w: str(w.get("wake_id") or ""))
    out = dict(extras)
    out["wakes"] = wakes
    return out


def load_rows(path: Path) -> dict[str, dict[str, Any]]:
    """Saved deliverable rows by id, from a JSON-lines file of scry__doc rows.

    Lines of another kind (the file may hold task rows too) are left
    out. A deliverable line whose extras is not an object is an error.
    """
    out: dict[str, dict[str, Any]] = {}
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if not line.strip():
                continue
            obj = json.loads(line)
            if not isinstance(obj, dict) or obj.get("kind") != "deliverable":
                continue
            if not obj.get("id") or not isinstance(obj.get("extras"), dict):
                raise ValueError(f"{path}:{n}: deliverable row without id or extras object")
            out[obj["id"]] = obj
    return out


def load_task_rows(path: Path) -> dict[str, dict[str, Any]]:
    """Saved task rows by id, from the same JSON-lines file as ``load_rows``.

    A task line whose extras is not an object is an error.
    """
    out: dict[str, dict[str, Any]] = {}
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if not line.strip():
                continue
            obj = json.loads(line)
            if not isinstance(obj, dict) or obj.get("kind") != "task":
                continue
            if not obj.get("id") or not isinstance(obj.get("extras"), dict):
                raise ValueError(f"{path}:{n}: task row without id or extras object")
            out[obj["id"]] = obj
    return out


def message_keys(extras: dict[str, Any]) -> list[str]:
    """One key per inbox message a deliverable links: ``<track>/<file name>``.

    The track is the directory after ``tracks/`` in the message's path.
    The key leaves out ``.instances/<n>/`` and ``.consumed/``, so the
    same message is the same key wherever its file is now. The same
    file name in two tracks (a broadcast) is two keys.
    """
    out: list[str] = []
    for m in extras.get("inbox_messages") or []:
        path = m.get("msg_path") if isinstance(m, dict) else None
        if not isinstance(path, str) or not path:
            continue
        parts = path.split("/")
        track = parts[parts.index("tracks") + 1] if "tracks" in parts[:-2] else ""
        key = f"{track}/{parts[-1]}"
        if key not in out:
            out.append(key)
    return out


def _sorted_saved(rows: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Saved rows oldest first, so a run inserts in the order they were made."""
    return sorted(rows.values(), key=lambda r: (str(r.get("created_at") or ""), r["id"]))


def recreated_extras(line: dict[str, Any], source: str, now: str) -> dict[str, Any]:
    """The saved row's extras with the marks that say it was put back."""
    out = dict(line["extras"])
    out["recreated"] = True
    out["recreated_at"] = now
    out["recreated_from"] = source
    out["recreated_kind"] = "rebuilt" if line.get("rebuilt") else "recovered"
    out["recreated_row_as_of"] = line.get("updated_at")
    return out


def _insert_saved(w: Any, kind: str, line: dict[str, Any],
                  extras: dict[str, Any], now: str) -> None:
    """Put one saved record back with the extras given; every other column
    as saved, as a "recreate" line in its ledger."""
    w.insert({
        "id": line["id"], "kind": kind, "summary": line.get("summary") or "",
        "status": line.get("status") or "active",
        "weight": line.get("weight") if line.get("weight") is not None else 0.7,
        "extras": extras, "created_at": line.get("created_at") or now,
        "updated_at": now,
    }, "recreate", "backfill")


def write_backfill(
    db_path: Path,
    records: list[dict[str, Any]],
    *,
    source: str = DEFAULT_SOURCE,
    dry_run: bool = False,
    create_rows: dict[str, dict[str, Any]] | None = None,
    create_tasks: dict[str, dict[str, Any]] | None = None,
    tracks_root: Path | None = None,
) -> dict[str, Any]:
    """Apply every record to its deliverable row. Returns counts and ids.

    Unit C: each row written gets a line in its track's
    benchmark-ledger.jsonl first ("backfill" for a changed row,
    "recreate" for a row put back). ``tracks_root`` is where the ledgers
    are; by default the tracks directory of the database's project.

    ``written``: rows whose entries changed. ``unchanged``: rows that
    already held everything. ``no_row``: records whose deliverable has
    no row. ``no_wakes``: records that name no wake. ``unreadable``:
    rows whose extras is not a JSON object. With ``dry_run`` the same
    counts are returned and nothing is written.

    With ``create_rows`` (saved rows by id, see ``load_rows``) a record
    with no row is not counted under ``no_row``: it is ``created`` when
    ``create_rows`` holds its row, and ``no_row_source`` when it does
    not. A created row gets its derived wake entries in the same insert.
    A saved row no record names is put back too (``created_saved``).
    Either is left out and listed under ``replaced`` when a deliverable
    row already links one of its inbox messages.

    With ``create_tasks`` (saved task rows by id, see
    ``load_task_rows``) a task with no row is put back when its
    deliverable has a row after the deliverable step
    (``tasks_created``); otherwise it is listed under
    ``tasks_of_replaced`` or ``tasks_no_deliverable``.
    """
    res: dict[str, Any] = {"records": len(records), "written": [], "unchanged": [],
                           "no_row": [], "no_wakes": [], "unreadable": [],
                           "created": [], "no_row_source": [],
                           "created_saved": [], "replaced": [],
                           "tasks_created": [], "tasks_of_replaced": [],
                           "tasks_no_deliverable": [], "tasks_existing": 0,
                           "dry_run": dry_run}
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    ledger_root = tracks_root or tracks_root_for(db_path)
    held = Records.at(ledger_root)
    with nullcontext() if dry_run else held.write() as w:
        # Deliverable ids that have a record, and which rows link each message.
        # Both follow the inserts of this run, so a dry run counts the same.
        have: set[str] = set()
        linked: dict[str, list[str]] = {}
        if create_rows is not None or create_tasks is not None:
            for record in held.deliverables():
                have.add(record["id"])
                for key in message_keys(record["extras"] or {}):
                    linked.setdefault(key, []).append(record["id"])

        def put_back(line: dict[str, Any], entries: list[dict[str, Any]]) -> bool:
            """Insert one saved deliverable, unless a row holds its message."""
            did = line["id"]
            keys = message_keys(line["extras"])
            holders = sorted({h for k in keys for h in linked.get(k, [])})
            if holders:
                res["replaced"].append({
                    "id": did, "by": holders,
                    "messages": [k for k in keys if k in linked],
                })
                return False
            fresh = recreated_extras(line, source, now)
            fresh = apply_backfill(fresh, entries) or fresh
            if not dry_run:
                _insert_saved(w, "deliverable", line, fresh, now)
            have.add(did)
            for k in keys:
                linked.setdefault(k, []).append(did)
            return True

        named: set[str] = set()
        for rec in records:
            did = rec["deliverable_id"]
            named.add(did)
            row = held.get(did)
            if row is None or row["kind"] != "deliverable":
                if create_rows is None:
                    res["no_row"].append(did)
                    continue
                line = create_rows.get(did)
                if line is None:
                    res["no_row_source"].append(did)
                    continue
                if put_back(line, derived_entries(rec, source)):
                    res["created"].append(did)
                continue
            entries = derived_entries(rec, source)
            if not entries:
                res["no_wakes"].append(did)
                continue
            current = row["extras"]
            if current is None:
                res["unreadable"].append(did)
                continue
            new = apply_backfill(current, entries)
            if new is None:
                res["unchanged"].append(did)
                continue
            if not dry_run:
                w.update(did, new, "backfill", "backfill")
            res["written"].append(did)

        # Saved deliverable rows no record names.
        for line in _sorted_saved(create_rows or {}):
            if line["id"] in named or line["id"] in have:
                continue
            if put_back(line, []):
                res["created_saved"].append(line["id"])

        # Saved task rows, after every deliverable that goes back is back.
        replaced = {r["id"] for r in res["replaced"]}
        if create_tasks:
            existing = {r["id"] for r in held.tasks()}
            for line in _sorted_saved(create_tasks):
                tid = line["id"]
                if tid in existing:
                    res["tasks_existing"] += 1
                    continue
                did = line["extras"].get("deliverable_id")
                if did in replaced and did not in have:
                    res["tasks_of_replaced"].append({"id": tid, "deliverable_id": did})
                elif did not in have:
                    res["tasks_no_deliverable"].append({"id": tid, "deliverable_id": did})
                else:
                    if not dry_run:
                        _insert_saved(w, "task", line,
                                      recreated_extras(line, source, now), now)
                    res["tasks_created"].append(tid)
    return res


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="python -m agent.runtime.benchmark.bmk5_backfill",
        description="Write derived wake entries (with their reports) into deliverable records.",
    )
    ap.add_argument("file", type=Path, help="JSON-lines file of derived links")
    ap.add_argument("--db", type=Path, default=None,
                    help="scry project.db (default: <project root>/.scry/data/project.db)")
    ap.add_argument("--source", default=DEFAULT_SOURCE,
                    help="value of derived_from on each entry written")
    ap.add_argument("--dry-run", action="store_true", help="count, write nothing")
    ap.add_argument("--create-from", type=Path, default=None, metavar="ROWS",
                    help="JSON-lines file of saved scry__doc rows; a deliverable with no row "
                         "is put back from its line there, named in FILE or not, unless a row "
                         "already links one of its inbox messages; a task with no row is put "
                         "back when its deliverable has a row (an existing row is never changed)")
    a = ap.parse_args(argv)
    db = a.db or resolve_project_root() / ".scry" / "data" / "project.db"
    if not db.exists():
        print(f"no database at {db}", file=sys.stderr)
        return 2
    rows = load_rows(a.create_from) if a.create_from else None
    tasks = load_task_rows(a.create_from) if a.create_from else None
    res = write_backfill(db, load_records(a.file), source=a.source, dry_run=a.dry_run,
                         create_rows=rows, create_tasks=tasks)
    summary = {k: (len(v) if isinstance(v, list) else v) for k, v in res.items()}
    print(json.dumps({"summary": summary, **{k: v for k, v in res.items() if isinstance(v, list)}},
                     indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
