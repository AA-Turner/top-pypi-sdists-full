# @scry.entry
# id: code.tour-full~770c3869
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:tour-mode", "tour-mode", "topic:diff", "diff",
#        "topic:redaction", "redaction", "scope:runtime", "runtime"]
# summary: >
#   The whole-file diff of a tour mode edit, for the signed-in /tour page
#   only. The air feed cuts an edit to 120 lines and 4,000 characters and
#   carries no surrounding text; the exporter keeps the whole change here,
#   one file per air event under agent/runtime/state/tour/full/<day>/
#   <wake>/<seq>.json. It is never part of the air log, so nothing here
#   leaves the box. The file is read from a worktree the wake has claimed,
#   else the call's own two texts are kept uncut. Also: tour_full, full
#   diff, context lines, whole file, no cut note, GET /tour/full,
#   owner only, not the stream.
# rationale: >
#   The originator wants the whole file around a change on /tour, and
#   the air feed may not be loosened without asking, so the longer text
#   needs a store of its own that no publisher reads.
# applies: >
#   changing what the /tour code view shows of an edit, building the
#   stream publisher (it must not read this store), debugging an edit
#   shown without its file around it
# seeded_questions:
#   - "Where does /tour get the whole file around an edit?"
#   - "Is the full diff of a tour edit part of the public stream?"
#   - "Why does a /tour edit show only the changed lines?"
# depends_on:
#   - "design.tour-mode-stream~125687f0"
# @scry.entry.end
"""Whole-file diffs of air events, kept on the box for the signed-in page.

The air log stays as it is: this store is read only by the owner's API,
never by ``tour_air.read_events``, so nothing in it can reach a stream.
"""
from __future__ import annotations

import datetime as dt
import difflib
import json
import os
import shutil
from pathlib import Path

from agent.lib.tour_worktree import MAX_FILE, claimed_worktrees, file_text

FULL_REL = Path("agent") / "runtime" / "state" / "tour" / "full"


def from_call(repos: list[str], wake_id: str, path: str, name: str, inp: dict) -> dict:
    """{before, after} of one Edit or Write call (``path`` absolute).

    For an Edit, the whole file of the wake's claimed worktree with the
    change in place. When the file cannot be read, or the new text is not
    in it exactly once, the two texts the call carries.
    """
    if name == "Write":
        return {"before": "", "after": str(inp.get("content", ""))}
    old, new = str(inp.get("old_string", "")), str(inp.get("new_string", ""))
    only_call = {"before": old, "after": new}
    if not new:
        return only_call       # a removal: nothing to find it by
    real = os.path.realpath(path)
    try:
        inside = any(real.startswith(tree + os.sep)
                     for _, tree, _ in claimed_worktrees(repos, wake_id))
        text = file_text(real) if inside else None
    except (RuntimeError, OSError, ValueError):
        return only_call
    if text is None:
        return only_call
    if inp.get("replace_all"):
        if new not in text:
            return only_call
        return {"before": text.replace(new, old), "after": text}
    if text.count(new) != 1:
        return only_call
    return {"before": text.replace(new, old, 1), "after": text}


def rows(before: str, after: str) -> list[list[str]]:
    """[mark, line] for every line of the change and its file."""
    b = after[:MAX_FILE].splitlines()
    if not before:
        return [["w", line] for line in b]
    a = before[:MAX_FILE].splitlines()
    out: list[list[str]] = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, False).get_opcodes():
        if tag == "equal":
            out += [[" ", line] for line in a[i1:i2]]
        else:
            out += [["-", line] for line in a[i1:i2]]
            out += [["+", line] for line in b[j1:j2]]
    return out


def _day_dir(root: Path, day: str) -> Path:
    return Path(root) / FULL_REL / day


def _file(root: Path, event: dict) -> Path:
    wake = os.path.basename(str(event["wake"]))
    return _day_dir(root, str(event["at"])[:10]) / wake / f"{int(event['seq'])}.json"


def keep(root: Path, event: dict, full: dict) -> None:
    """Store the change of one air event that has ``seq`` and ``at``."""
    target = _file(root, event)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".tmp")
    tmp.write_text(json.dumps({"rows": rows(full["before"], full["after"])}),
                   encoding="utf-8")
    os.replace(tmp, target)


def read(root: Path, event: dict) -> list[list[str]] | None:
    try:
        return json.loads(_file(root, event).read_text(encoding="utf-8"))["rows"]
    except (OSError, ValueError, KeyError):
        return None


def forget(root: Path, wake: str) -> None:
    """A dropped wake keeps nothing."""
    for folder in (Path(root) / FULL_REL).glob(f"*/{os.path.basename(wake)}"):
        shutil.rmtree(folder, ignore_errors=True)


def prune(root: Path, today: str) -> None:
    """The page reads today and yesterday; older days are removed."""
    oldest = (dt.date.fromisoformat(today) - dt.timedelta(days=1)).isoformat()
    for folder in (Path(root) / FULL_REL).glob("*"):
        if folder.name < oldest:
            shutil.rmtree(folder, ignore_errors=True)
