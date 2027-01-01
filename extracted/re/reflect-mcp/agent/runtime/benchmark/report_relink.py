# <!-- @scry.entry
# id: code.benchmark-report-relink~fc4b744a
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:benchmark-ledger"
#   - "benchmark-ledger"
#   - "topic:threads"
#   - "threads"
#   - "report-link"
#   - "rule-a8"
# summary: >
#   Adds report links to wake entries that are already on deliverable
#   rows, run as `reflect benchmark relink-reports [--dry-run] [--since
#   ISO]`. Rule A8 reads the reports a wake wrote from its transcript at
#   wake end. When the reader learns a new way a wake can write a report
#   (a shell heredoc, then a path spelled with a shell variable, both
#   on 2026-12-17), the entries written before that release still hold
#   the shorter list. This reads each entry's transcript again with the
#   reader as it is now (reports_from_transcript) and adds the paths the
#   entry lacks. It only adds: no path is taken out, an entry with
#   derived true is not read, and an entry with no list gains one only
#   when the reader finds a report. Each changed record gets one ledger
#   line (event relink-reports, rule A8, relinked: wake id to the paths
#   added). A second run writes nothing. Also: relink-reports, report
#   link repair, re-read transcript reports, extras.wakes reports
#   backfill of attributed entries, Threads gate unlinked rows,
#   G-threads-links, report exists but unlinked.
# rationale: >
#   The Threads link gate counts a deliverable as failing while a report
#   one of its wakes wrote is not on the record. Fixing the reader
#   repairs only wakes that end after the release, so the rows already
#   written stayed wrong; this corrects them through the ledger, which
#   is the record, and not by hand.
# applies: >
#   repairing report links after a change to reports_from_transcript,
#   reading a relink-reports ledger line, deciding the Threads gate,
#   checking why a wake entry gained a report path
# seeded_questions:
#   - "How do I add missing report links to deliverables already recorded?"
#   - "What does a relink-reports ledger line mean?"
#   - "reflect benchmark relink-reports"
#   - "report unlinked after reader fix existing rows"
# @scry.entry.end -->
"""Add the report links the A8 reader finds now to entries already written.

``relink`` reads every transcript first, then writes through the ledger.
It tells what a wake wrote with ``bmk5_attribution.reports_from_transcript``,
the same reader the wake-end hook uses.
"""
# @scry.bind report-relink-impl~43b7d5b1 design.benchmark-lifecycle-loop~4ff27575#A8 relink of entries already written
from __future__ import annotations

from contextlib import nullcontext
from pathlib import Path
from typing import Any, Callable

from agent.runtime.benchmark.records import Records
from agent.runtime.benchmark.bmk5_attribution import reports_from_transcript
from agent.runtime.benchmark.unanswered_repair import transcript_of

EVENT = "relink-reports"
RULE = "A8"
RELINKED_KEY = "relinked"


def reports_reader(wakes_root: Path, project_root: Path) -> Callable[[str], list[str] | None]:
    """``found(wake_id)``: the reports the reader finds now, or None. Cached.

    None means the wake has no transcript or it cannot be read. The
    track is the name of the folder that holds the wake's folder
    (``<wakes_root>/<track>/<wake_id>/transcript.jsonl``).
    """
    cache: dict[str, list[str] | None] = {}

    def found(wake_id: str) -> list[str] | None:
        if wake_id not in cache:
            p = transcript_of(wakes_root, wake_id)
            cache[wake_id] = (
                None if p is None
                else reports_from_transcript(p, p.parent.parent.name, project_root)
            )
        return cache[wake_id]

    return found


def _in_scope(entry: Any, since: str | None) -> str | None:
    """The wake id of an entry a relink may read, or None."""
    if not isinstance(entry, dict) or entry.get("derived"):
        return None
    wid = entry.get("wake_id")
    if not isinstance(wid, str) or not wid:
        return None
    # A wake id starts with the time the wake started, so text order is time order.
    if since and wid < since:
        return None
    return wid


def relinked_wakes(
    extras: dict[str, Any], found: Callable[[str], list[str] | None],
    since: str | None = None,
) -> tuple[list[Any], dict[str, list[str]]]:
    """(the wakes list with the missing paths added, wake id to the paths added).

    A path the entry already holds stays where it is and the new ones
    follow in the reader's order. Nothing is taken out.
    """
    out: list[Any] = []
    added: dict[str, list[str]] = {}
    for w in extras.get("wakes") or []:
        wid = _in_scope(w, since)
        now = found(wid) if wid else None
        have = w.get("reports") if isinstance(w, dict) else None
        have_list = have if isinstance(have, list) else []
        new = [p for p in (now or []) if p not in have_list]
        if not new:
            out.append(w)
            continue
        entry = dict(w)
        entry["reports"] = [*have_list, *new]
        out.append(entry)
        added[wid] = new
    return out, added


def _deliverables(records: Records) -> list[tuple[str, dict[str, Any]]]:
    return sorted(
        (r["id"], r["extras"])
        for r in records.deliverables(where=lambda ex: ex.get("wakes"))
    )


def relink(
    tracks_root: Path, db_path: Path, wakes_root: Path, project_root: Path, *,
    since: str | None = None, dry_run: bool = False, by: str = "cli",
) -> dict[str, Any]:
    """Add the missing report paths. Returns what was done (or would be).

    ``rows``: one item per changed row, ``{"id", "relinked"}``, where
    ``relinked`` maps a wake id to the paths added to its entry.
    ``paths_added`` counts them over all rows. ``since`` is the start of
    a wake id (``2026-12-17T13-05-00Z``): entries of wakes that started
    before it are not read.
    """
    res: dict[str, Any] = {"dry_run": bool(dry_run), "since": since, "rows": [], "paths_added": 0}
    if not Path(db_path).exists():
        return res
    found = reports_reader(Path(wakes_root), Path(project_root))
    # Read every transcript before the write lock is taken.
    records = Records.at(tracks_root)
    for _did, extras in _deliverables(records):
        relinked_wakes(extras, found, since)

    # A dry run takes no lock.
    with nullcontext() if dry_run else records.write() as w:
        for did, current in _deliverables(records):
            wakes, added = relinked_wakes(current, found, since)
            if not added:
                continue
            res["rows"].append({"id": did, RELINKED_KEY: added})
            res["paths_added"] += sum(len(v) for v in added.values())
            if not dry_run:
                w.update(did, {**current, "wakes": wakes}, EVENT, by,
                         note={"rule": RULE, RELINKED_KEY: added})
    return res
