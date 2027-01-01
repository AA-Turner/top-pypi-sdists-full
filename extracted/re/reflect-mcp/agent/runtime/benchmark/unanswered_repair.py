# <!-- @scry.entry
# id: code.benchmark-unanswered-wake-repair~1e67b606
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:cost-attribution"
#   - "cost-attribution"
#   - "topic:benchmark-ledger"
#   - "benchmark-ledger"
#   - "unit-m"
# summary: >
#   The repair of benchmark unit M (rules M1 to M5 of
#   design.benchmark-lifecycle-loop~4ff27575 section 14), run as
#   `reflect benchmark repair-unanswered [--dry-run]`. It takes the
#   entries of unanswered wakes out of every deliverable row's
#   extras.wakes and recomputes the fields derived from the list. A
#   wake is unanswered when its transcript.jsonl holds no assistant
#   message from a model (rule A9). Each repaired record gets one ledger
#   line (event repair-unanswered, rule A9, unanswered_wake_ids). A record with
#   no entry left has wakes and the derived fields unset. An entry with
#   derived true, or whose wake has no transcript, stays; the second
#   kind is listed. A second run writes nothing. Also: repair-unanswered,
#   unanswered wake entries, rate_limit wakes counted, actual_wakes too
#   high, 38 rows 1,494 entries, 429 refused wakes, synthetic assistant
#   message, unanswered_wake_ids, A10 repair line.
# rationale: >
#   On 2026-12-17 the model API refused every request for 100 minutes
#   and each refused wake added an entry to the deliverable its followup
#   names, so actual_wakes, actual_turns and actual_wall_clock_min were
#   too high on 38 rows. The ledger is the record, so the rows are
#   corrected through it and not by hand.
# applies: >
#   repairing deliverable rows after a period of refused wakes, reading
#   a repair-unanswered ledger line, checking why an entry was taken out
#   of extras.wakes, changing how an unanswered wake is told
# seeded_questions:
#   - "How do I take refused wakes out of a deliverable's actuals?"
#   - "What does a repair-unanswered ledger line mean?"
#   - "reflect benchmark repair-unanswered"
#   - "unanswered wake entries repair M1 M5"
# @scry.entry.end -->
"""Take the entries of unanswered wakes off deliverable rows (unit M).

``plan`` reads; ``repair`` writes through the ledger. Both tell an
unanswered wake with ``bmk5_attribution.transcript_answered``, the same
test rule A9 uses at wake end.

M6: the entry of a wake that ran rule A9 at its end is left, whatever
its transcript holds. Such a wake judged itself with every attempt in
view, and under A9 an unanswered wake leaves no entry, so the entry
exists because a model answered. Its ``transcript.jsonl`` holds the
last attempt only, which may be one the model API refused. ``ran_a9``
tells such an entry by its ``reflect_version``.
"""
# @scry.bind unanswered-repair-impl~1e67b606 design.benchmark-lifecycle-loop~4ff27575#A9 and A10, as sent (unit M)
from __future__ import annotations

import re
from contextlib import nullcontext
from pathlib import Path
from typing import Any, Callable

from agent.runtime.benchmark.records import Records
from agent.runtime.benchmark.bmk5_attribution import (
    REPAIR_EVENT,
    REPAIR_WAKES_KEY,
    transcript_answered,
    with_wakes,
)

RULE = "A9"

# M6: the first reflect-mcp version whose wake.py runs rule A9 at wake end.
A9_SINCE = (0, 10, 212)
_VERSION = re.compile(r"[vV]?(\d+)\.(\d+)\.(\d+)")


def ran_a9(entry: dict[str, Any]) -> bool:
    """M6: whether the wake of this entry ran rule A9 at its end.

    Read from the entry's ``reflect_version``, which the wake process
    takes from ``pyproject.toml`` of the code tree it runs from, once,
    just after it has loaded ``wake.py``. The count of model responses
    that A9 reads is kept by ``wake.py``, so a version of 0.10.212 or
    later means the wake ran A9. False for anything that is not three
    numbers (no version, ``unknown``, a commit hash): the repair cannot
    tell, and the transcript decides.
    """
    m = _VERSION.fullmatch(str(entry.get("reflect_version") or "").strip())
    return bool(m) and tuple(int(x) for x in m.groups()) >= A9_SINCE


def transcript_of(wakes_root: Path, wake_id: str) -> Path | None:
    """The transcript of a wake, or None when no wake directory holds one.

    A wake id is ``<time>_<track>`` or ``<time>_<track>_n<NNN>`` and its
    directory is ``<wakes_root>/<track>/<wake_id>``. The track is read
    from the id; when that finds nothing, every track directory is
    looked in.
    """
    wakes_root = Path(wakes_root)
    parts = str(wake_id).split("_")
    guesses = []
    if len(parts) >= 2:
        guesses.append("_".join(parts[1:]))
        if len(parts) >= 3:
            guesses.append("_".join(parts[1:-1]))
    for track in guesses:
        p = wakes_root / track / wake_id / "transcript.jsonl"
        if p.is_file():
            return p
    try:
        dirs = sorted(d for d in wakes_root.iterdir() if d.is_dir())
    except OSError:
        return None
    for d in dirs:
        p = d / wake_id / "transcript.jsonl"
        if p.is_file():
            return p
    return None


def answered_reader(wakes_root: Path) -> Callable[[str], bool | None]:
    """``answered(wake_id)``: True, False, or None with no transcript. Cached."""
    cache: dict[str, bool | None] = {}

    def answered(wake_id: str) -> bool | None:
        if wake_id not in cache:
            p = transcript_of(wakes_root, wake_id)
            cache[wake_id] = None if p is None else transcript_answered(p)
        return cache[wake_id]

    return answered


def split_entries(
    extras: dict[str, Any], answered: Callable[[str], bool | None]
) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    """M1: (entries that stay, wake ids taken out, wake ids with no transcript).

    An entry with ``derived`` true (the Threads backfill) stays and its
    transcript is not read. An entry whose wake has no transcript stays
    and is named in the third list. M6: an entry of a wake that ran rule
    A9 at its end (``ran_a9``) stays, its transcript is not read and it
    is named in no list.
    """
    keep: list[dict[str, Any]] = []
    gone: list[str] = []
    unknown: list[str] = []
    for w in extras.get("wakes") or []:
        if not isinstance(w, dict):
            keep.append(w)
            continue
        wid = w.get("wake_id")
        if w.get("derived") or not isinstance(wid, str) or not wid or ran_a9(w):
            keep.append(w)
            continue
        state = answered(wid)
        if state is False:
            gone.append(wid)
            continue
        if state is None:
            unknown.append(wid)
        keep.append(w)
    return keep, gone, unknown


def _deliverables(records: Records) -> list[tuple[str, dict[str, Any]]]:
    return sorted(
        (r["id"], r["extras"])
        for r in records.deliverables(where=lambda ex: ex.get("wakes"))
    )


def repair(
    tracks_root: Path, db_path: Path, wakes_root: Path, *,
    dry_run: bool = False, by: str = "cli",
) -> dict[str, Any]:
    """M1 to M5. Returns what was done (or, with ``dry_run``, would be).

    ``rows``: one item per repaired row with its id, the wake ids taken
    out, how many entries stay and whether the derived fields were
    unset. ``no_transcript``: entries left because their wake has no
    transcript, as ``{"id", "wake_id"}``. ``entries_removed`` counts the
    entries taken out over all rows.
    """
    res: dict[str, Any] = {
        "dry_run": bool(dry_run), "rows": [], "no_transcript": [],
        "entries_removed": 0,
    }
    if not Path(db_path).exists():
        return res
    answered = answered_reader(Path(wakes_root))
    # Read every transcript before the write lock is taken.
    records = Records.at(tracks_root)
    for _did, extras in _deliverables(records):
        split_entries(extras, answered)

    # A dry run takes no lock.
    with nullcontext() if dry_run else records.write() as w:
        for did, current in _deliverables(records):
            keep, gone, unknown = split_entries(current, answered)
            res["no_transcript"].extend({"id": did, "wake_id": x} for x in unknown)
            if not gone:
                continue
            new = with_wakes(current, [x for x in keep if isinstance(x, dict)])
            res["rows"].append({
                "id": did, "removed": gone, "entries_left": len(new.get("wakes") or []),
                "unset": "wakes" not in new,
            })
            res["entries_removed"] += len(gone)
            if not dry_run:
                w.update(did, new, REPAIR_EVENT, by,
                         note={"rule": RULE, REPAIR_WAKES_KEY: gone})
    return res
