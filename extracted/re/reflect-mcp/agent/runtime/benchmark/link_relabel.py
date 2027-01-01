# <!-- @scry.entry
# id: code.benchmark-link-relabel~b54a7c10
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:substrate", "substrate", "topic:benchmarks", "benchmarks", "topic:benchmark-ledger", "benchmark-ledger", "unit-k2"]
# summary: >
#   Rule L23 of the benchmark lifecycle design, section 21, run as
#   `reflect benchmark relabel-links [--dry-run]`. Every link after a
#   deliverable's first that is a correction, not foreign and has no
#   relation gets `relation: continuation` when its message is a notice
#   and `relation: run` when it is a recurring-task or audit-request
#   from the scheduler, with `relation_by: kind` and
#   `is_correction: false`. The counter the link raised (reopen_count or rework_count) is taken back and named in
#   `undone`; which one is read from the ledger's correction event, or
#   from times (L13) for a link with no ledger line. One ledger line per
#   changed row, event relabel-links. A second run changes nothing. Also:
#   relabel links, notice counted as rework, reopen_count too high,
#   rework_count 149, continuation, unit K2.
# rationale: >
#   Reports and scheduled runs attached to a deliverable were counted as
#   rework of it. The record is corrected through the ledger, with no
#   model call.
# applies: >
#   relabelling links on record, reading a relabel-links ledger line,
#   checking why a reopen or rework counter went down
# seeded_questions:
#   - "How are old notice links relabelled?"
#   - "What does a relabel-links ledger line mean?"
#   - "reflect benchmark relabel-links"
# implements:
#   - "design.benchmark-lifecycle-loop~4ff27575"
# @scry.entry.end -->
"""Relabel the notice and run links on record (unit K2, rule L23)."""
# @scry.bind link-relabel-impl~b54a7c10 design.benchmark-lifecycle-loop~4ff27575#L23
from __future__ import annotations

from contextlib import nullcontext
from pathlib import Path
from typing import Any

from agent.runtime.benchmark import ledger_months
from agent.runtime.benchmark.records import Records
from agent.runtime.benchmark.bmk2_lifecycle import ConformanceError, apply_correction
from agent.runtime.benchmark.bmk2_reconcile import (
    UNDONE_NONE,
    Derived,
    TrackFacts,
    counter_raised_by,
    gather_track_facts,
    is_foreign_link,
    message_stem,
    notice,
    run,
)
from agent.runtime.benchmark.msg_at_repair import find_message
from agent.runtime.benchmark.record_ledger import (
    apply_patch,
    ledger_file,
)
from agent.runtime.holders import first_frontmatter, normalize_ts

EVENT = "relabel-links"
COUNTERS = ("reopen_count", "rework_count")
NOTICE, RUN, LEFT, UNREADABLE = "notice", "run", "left", "unreadable"
_RELATION = {NOTICE: "continuation", RUN: "run"}
_TIME_FLOOR = "2020-01-01"  # as benchmarks._received_at


def _rows(records: Records) -> list[tuple[str, dict[str, Any]]]:
    return sorted(
        (r["id"], r["extras"]) for r in records.deliverables()
        if r["extras"] is not None
    )


def _candidate(m: Any, track: str | None, facts: TrackFacts) -> bool:
    return bool(
        isinstance(m, dict) and m.get("msg_path") and m.get("is_correction")
        and not m.get("relation") and not is_foreign_link(m, track, facts)
    )


def _message_header(
    msg_path: str, facts: TrackFacts, root: Path,
) -> tuple[str | None, str | None]:
    """(from, kind) of a linked message; (None, None) when unreadable."""
    sender, kind = facts.header_of(message_stem(msg_path))
    if kind:
        return sender, kind
    path = Path(msg_path)
    found = find_message(str(path if path.is_absolute() else root / path))
    if found is None:
        return None, None
    try:
        with open(found, encoding="utf-8", errors="replace") as fh:
            fm = first_frontmatter(fh.read(4096))
    except OSError:
        return None, None
    return (
        (fm.get("from") or "").strip("'\"") or None,
        (fm.get("kind") or "").strip("'\"").lower() or None,
    )


def _classify(sender: str | None, kind: str | None) -> str:
    if not kind:
        return UNREADABLE
    if notice(sender, kind):
        return NOTICE
    return RUN if run(sender, kind) else LEFT


def _counter_from_set(before: dict[str, Any] | None, sets: dict[str, Any]) -> str:
    named = [c for c in COUNTERS if c in sets]
    if before is not None:
        named = [c for c in named if int(sets[c] or 0) > int(before.get(c) or 0)]
    return named[0] if named else UNDONE_NONE


def ledger_counters(lines: list[dict[str, Any]]) -> dict[tuple[str, str], str]:
    """(deliverable id, msg_path) -> the counter the link raised.

    Read from the ``correction`` event that appended the link. When one
    event appended several, each link gets the counter apply_correction
    raises for the state the row was in when that link was applied; with
    no replayable state before the event those links are left out, and
    the caller reads them from times.
    """
    state: dict[str, dict[str, Any]] = {}
    out: dict[tuple[str, str], str] = {}
    for line in lines:
        doc = line.get("doc")
        if not doc:
            rows = line.get("rows")
            if line.get("event") == "attribute" and isinstance(rows, dict):
                for rdoc, patch in rows.items():
                    if rdoc in state and isinstance(patch, dict):
                        state[rdoc] = apply_patch(state[rdoc], patch)
            continue
        op = line.get("op")
        before = state.get(doc)
        if op == "snapshot" or (op == "insert" and before is None):
            extras = (line.get("row") or {}).get("extras")
            if isinstance(extras, dict):
                state[doc] = extras
            continue
        if op != "patch":
            continue
        if line.get("event") == "correction":
            sets = line.get("set") or {}
            have = {
                m.get("msg_path")
                for m in (before or {}).get("inbox_messages") or []
                if isinstance(m, dict)
            }
            added = (line.get("append") or {}).get("inbox_messages")
            if added is None:
                added = [] if before is None else sets.get("inbox_messages") or []
            links = [
                m for m in added
                if isinstance(m, dict) and m.get("is_correction")
                and m.get("msg_path") not in have
            ]
            if len(links) == 1:
                out[(doc, links[0]["msg_path"])] = _counter_from_set(before, sets)
            elif links and before is not None:
                row = dict(before)
                for m in links:
                    was = row
                    try:
                        row = apply_correction(row)
                    except ConformanceError:
                        pass
                    out[(doc, m["msg_path"])] = next(
                        (c for c in COUNTERS
                         if int(row.get(c) or 0) > int(was.get(c) or 0)),
                        UNDONE_NONE,
                    )
        if before is not None:
            state[doc] = apply_patch(before, line)
    return out


def _time(v: Any) -> str | None:
    t = normalize_ts(v) if isinstance(v, str) else None
    return t if t and t[:10] >= _TIME_FLOOR else None


def relabelled(
    did: str,
    extras: dict[str, Any],
    plan: dict[str, str],
    tally: dict[str, Any],
) -> dict[str, Any] | None:
    """The row after the relabel, or None when no link of it changes.

    ``plan`` maps msg_path to its class; ``tally`` holds the counters the
    ledger names (``from_ledger``) and collects the counts.
    """
    msgs = extras.get("inbox_messages") or []
    firsts = [
        t for t in (
            _time(m.get("msg_at")) for m in msgs
            if isinstance(m, dict) and not m.get("is_correction")
        ) if t
    ]
    first = min(firsts) if firsts else None
    out = dict(extras)
    new_msgs = list(msgs)
    closed = Derived(
        lifecycle_status=extras.get("lifecycle_status") or "",
        started_at=extras.get("started_at"), closed_at=extras.get("closed_at"),
    )
    changed = False
    for i, m in enumerate(msgs):
        if i == 0 or not isinstance(m, dict) or not m.get("is_correction"):
            continue
        cls = plan.get(m.get("msg_path"))
        if m.get("relation") or m.get("foreign") or cls not in _RELATION:
            continue
        new = {**m, "relation": _RELATION[cls], "relation_by": "kind",
               "is_correction": False}
        if "undone" not in m:
            counter = tally["from_ledger"].get((did, m["msg_path"]))
            source = "ledger"
            if counter is None:
                counter, source = counter_raised_by(m, closed), "times"
            if counter != UNDONE_NONE:
                value = int(out.get(counter) or 0)
                if value > 0:
                    out[counter] = value - 1
                    tally["counters"][counter][source] += 1
                else:
                    tally["at_zero"] += 1
            new["undone"] = counter
        at = _time(m.get("msg_at"))
        if at and (first is None or at < first):
            tally["msg_at_earlier"] += 1
        new_msgs[i] = new
        changed = True
    if not changed:
        return None
    out["inbox_messages"] = new_msgs
    return out


def relabel(
    tracks_root: Path, db_path: Path, *, dry_run: bool = False, by: str = "cli",
) -> dict[str, Any]:
    """L23. Returns what was done (or, with ``dry_run``, would be)."""
    tracks_root, db_path = Path(tracks_root), Path(db_path)
    res: dict[str, Any] = {
        "dry_run": bool(dry_run),
        "links": {NOTICE: 0, RUN: 0, LEFT: 0, UNREADABLE: 0},
        "counters_taken_back": {c: {"ledger": 0, "times": 0} for c in COUNTERS},
        "counters_already_zero": 0,
        "deliverables_changed": 0,
        "reopen_count": {"before": 0, "after": 0},
        "rework_count": {"before": 0, "after": 0},
        "msg_at_earlier": 0,
        "unreadable": [],
    }
    if not db_path.exists():
        return res

    # Everything slow (rows, message files, ledgers) is read before the
    # write lock is taken. A link made after this read is left for a
    # later run.
    records = Records.at(tracks_root)
    rows = _rows(records)
    root = tracks_root.parent.parent.parent
    facts_of: dict[str, TrackFacts] = {}
    plans: dict[str, dict[str, str]] = {}
    ledgers: set[Path] = set()
    for did, extras in rows:
        msgs = extras.get("inbox_messages") or []
        track = extras.get("owning_track")
        if len(msgs) < 2:
            continue
        key = str(track or "")
        if key not in facts_of:
            facts_of[key] = (
                gather_track_facts(tracks_root / key)
                if key and (tracks_root / key).is_dir() else TrackFacts()
            )
        facts = facts_of[key]
        for m in msgs[1:]:
            if not _candidate(m, track, facts):
                continue
            cls = _classify(*_message_header(m["msg_path"], facts, root))
            plans.setdefault(did, {})[m["msg_path"]] = cls
            res["links"][cls] += 1
            if cls == UNREADABLE:
                res["unreadable"].append({"id": did, "msg_path": m["msg_path"]})
            elif cls in _RELATION:
                ledgers.add(ledger_file(tracks_root, track))
    from_ledger: dict[tuple[str, str], str] = {}
    for path in sorted(ledgers):
        from_ledger.update(ledger_counters(ledger_months.history(path)))
    tally = {
        "from_ledger": from_ledger, "counters": res["counters_taken_back"],
        "at_zero": 0, "msg_at_earlier": 0,
    }

    # A dry run takes no lock.
    with nullcontext() if dry_run else records.write() as w:
        for did, current in _rows(records):
            new = relabelled(did, current, plans[did], tally) if did in plans else None
            for c in COUNTERS:
                res[c]["before"] += int(current.get(c) or 0)
                res[c]["after"] += int((new or current).get(c) or 0)
            if new is None:
                continue
            res["deliverables_changed"] += 1
            if not dry_run:
                w.update(did, new, EVENT, by, note={"rule": "L23"})
    res["counters_already_zero"] = tally["at_zero"]
    res["msg_at_earlier"] = tally["msg_at_earlier"]
    return res
