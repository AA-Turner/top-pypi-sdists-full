# @scry.entry
# id: code.land-state~6b71d93a
# kind: code
# status: active
# weight: 0.5
# tags:
#   - "topic:reflect-land"
#   - "reflect-land"
#   - "topic:land-lock"
#   - "land-lock"
#   - "topic:briefing"
#   - "briefing"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   Reads the land state records that bin/reflect-land writes to
#   .git/reflect-land/<slug>.state (key=value lines) and builds the
#   "Land state left by an earlier wake" section of the wake briefing:
#   the records of this track and instance that did not land and whose
#   worktree still exists. Also: land_state, read_records, unfinished,
#   briefing_section, reflect-land state record, resume a dead wake,
#   land state sidecar, paused rebase aborted, conflicted files.
# rationale: >
#   A wake that ends during a land leaves its state in a record outside
#   the followup. The next wake of the same instance is only told to
#   read its followup and reports, so the briefing puts the record in
#   front of it (design.reflect-land-survives-wake-end~cc5497ef).
# applies: >
#   changing the land state record format, changing the wake briefing,
#   resuming a land an earlier wake left unfinished
# seeded_questions:
#   - "Where does the briefing get the land state from?"
#   - "How does the next wake learn that a land was left unfinished?"
#   - "reflect-land state record reader"
#   - "land state briefing section"
# @scry.entry.end
"""Read bin/reflect-land's state records; build the briefing section."""
from __future__ import annotations

from pathlib import Path

#: Records shown to the next wake: at most this many, newest first.
MAX_SHOWN = 5


def state_dir(root: Path) -> Path:
    return Path(root) / ".git" / "reflect-land"


def read_records(root: Path) -> list[dict]:
    """Every state record under ``root``, newest ``updated_at`` first.

    A record is a file of ``key=value`` lines.  Unreadable files are
    skipped.
    """
    records: list[dict] = []
    directory = state_dir(root)
    if not directory.is_dir():
        return records
    for path in sorted(directory.glob("*.state")):
        try:
            lines = path.read_text().splitlines()
        except OSError:
            continue
        record = dict(line.split("=", 1) for line in lines if "=" in line)
        if record.get("slug"):
            records.append(record)
    records.sort(key=lambda r: r.get("updated_at", ""), reverse=True)
    return records


def unfinished(root: Path, track: str, instance: int = 0) -> list[dict]:
    """Records of this track and instance that did not land and whose
    worktree is still there.

    A record with no ``outcome`` holds only a note written before work
    done by hand; it is shown too.  A removed worktree means the work
    item is finished or dropped, so its record is not shown.
    """
    out: list[dict] = []
    for record in read_records(root):
        if record.get("track") != track:
            continue
        if str(record.get("instance") or "0") != str(instance):
            continue
        if record.get("outcome") == "landed":
            continue
        worktree = record.get("worktree", "")
        if not worktree or not Path(worktree).is_dir():
            continue
        out.append(record)
    return out[:MAX_SHOWN]


def _describe(record: dict) -> str:
    slug = record["slug"]
    outcome = record.get("outcome") or "note only"
    head = f"- **{slug}**: {outcome}"
    if record.get("step"):
        head += f" at step {record['step']}"
    head += f" ({record.get('updated_at', 'time unknown')}"
    if record.get("wake_id"):
        head += f", wake {record['wake_id']}"
    head += ")."
    lines = [head]
    if record.get("detail"):
        lines.append(f"  {record['detail']}")
    if record.get("conflicts"):
        lines.append(f"  Conflicted files: {record['conflicts']}")
    if record.get("note"):
        lines.append(f"  Note: {record['note']}")
    where = f"  Worktree {record.get('worktree', '?')}, branch {record.get('branch', '?')}"
    if record.get("tip_before"):
        where += f", tip before the land {record['tip_before'][:9]}"
    if record.get("main_at_rebase"):
        where += f", main then {record['main_at_rebase'][:9]}"
    lines.append(where + ".")
    lines.append(f"  Read it in full: `bin/reflect-land status {slug}`")
    return "\n".join(lines)


def briefing_section(root: Path, track: str, instance: int = 0) -> str | None:
    """The briefing's land state section, or None when there is nothing
    to show.  Holds no current time, so the briefing body stays stable."""
    records = unfinished(root, track, instance)
    if not records:
        return None
    intro = (
        "## Land state left by an earlier wake\n\n"
        "`bin/reflect-land` wrote these records for this instance, and "
        "the lands did not finish. No rebase was left paused by the "
        "script. To resume: read the record, then run "
        "`bin/reflect-land <slug>` again, or take `bin/reflect-land "
        "hold <slug>` when the rebase needs hands."
    )
    return intro + "\n\n" + "\n".join(_describe(r) for r in records)
