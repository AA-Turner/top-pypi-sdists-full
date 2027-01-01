# @scry.entry
# id: code.dashboard-core-includes~85fd42c4
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:includes", "includes", "topic:dashboard", "dashboard",
#        "topic:tracks-view", "tracks-view", "scope:dashboard-core",
#        "dashboard-core", "U18", "include-rows"]
# summary: >
#   The include rows of the merged Tracks view (tracks-view U18,
#   design.tracks-unified-view~9c2567fa 2.6), composed from the one
#   reader agent/lib/includes.py: rows(root, dirs, selected, q) gives one
#   row per include file in file name order — name, first heading,
#   include/exclude as written, all (applies to every track that has
#   wakes), applies_count, tracks_count, the selected tracks it applies
#   to, the matcher's reason for one selected track, the skip reason.
#   No selection lists every file; a selection lists the union. one()
#   looks a name up among the reader's files (never a path join) and
#   adds every track it applies to and the loader text. wake_tracks
#   drops human.flag dirs. The tabs endpoint counts rows() for its
#   Includes count. Also: include rows, includes tab data, all tracks
#   mark, N of M tracks, include reach, selected tracks, skip reason,
#   no pattern matches a track.
# rationale: >
#   The tab and the wake prompt must never disagree about which includes
#   a track gets; both read through agent/lib/includes.py, and this module
#   is the one place the row shape is built.
# applies: >
#   building the Includes tab, changing the includes API rows, changing
#   the tabs Includes count, showing which includes reach a selection
# seeded_questions:
#   - "How are the Includes tab rows built?"
#   - "Which tracks count toward the all-tracks mark?"
#   - "includes rows U18"
# implements:
#   - "design.tracks-unified-view~9c2567fa#2.6"
# @scry.entry.end
"""Include rows for a selection of tracks (tracks-view U18, design 2.6)."""
from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from agent.dashboard.core.reports import scry_id
from agent.lib import includes as reader


def wake_tracks(dirs: dict[str, Path]) -> list[str]:
    """The tracks that have wakes: the dashboard's list minus human.flag
    dirs (the originator is already out of the list), in name order."""
    return sorted(n for n, d in dirs.items() if not (d / "human.flag").exists())


def _heading(body: str) -> str | None:
    for line in body.splitlines():
        if line.startswith("#"):
            return line.lstrip("#").strip() or None
    return None


def _base(inc: reader.Include, tracks: list[str], applies: list[str]) -> dict:
    return {
        "name": inc.name,
        "heading": _heading(inc.body),
        "include": list(inc.include),
        "exclude": list(inc.exclude),
        "all": bool(tracks) and len(applies) == len(tracks),
        "applies_count": len(applies),
        "tracks_count": len(tracks),
        "selected": [],
        "reason": None,
        "skipped": inc.skipped or None,
    }


def rows(root: Path, dirs: dict[str, Path], selected: list[str], q: str = "") -> list[dict]:
    """The 2.6 rows for a selection (empty = every file), in file name
    order. ``q`` narrows by name and heading, case-insensitive."""
    tracks = wake_tracks(dirs)
    needle = q.strip().lower()
    out: list[dict] = []
    for inc in reader.read_all(root):
        applies = [] if inc.skipped else [t for t in tracks if inc.applies(t)[0]]
        sel_applies = [t for t in selected if t in applies]
        if selected and not sel_applies:
            continue
        row = _base(inc, tracks, applies)
        row["selected"] = sel_applies
        if inc.skipped:
            row["reason"] = inc.skipped
        elif len(selected) == 1:
            row["reason"] = inc.applies(selected[0])[1]
        elif not selected and not applies:
            row["reason"] = "no pattern matches a track"
        if needle and needle not in row["name"].lower() and needle not in (row["heading"] or "").lower():
            continue
        out.append(row)
    return out


def one(root: Path, dirs: dict[str, Path], name: str) -> dict | None:
    """One include by name: the row plus every track it applies to and
    the text the loader puts in the prompt. The name is looked up among
    the reader's files (the stem without .md also resolves, the design's
    inc key); it is never joined to a path."""
    if "/" in name or "\\" in name or ".." in name:
        return None
    listed = reader.read_all(root)
    inc = next((i for i in listed if i.name == name), None)
    if inc is None:
        inc = next((i for i in listed if i.name == name + ".md"), None)
    if inc is None:
        return None
    tracks = wake_tracks(dirs)
    applies = [] if inc.skipped else [t for t in tracks if inc.applies(t)[0]]
    row = _base(inc, tracks, applies)
    if inc.skipped:
        row["reason"] = inc.skipped
    row["tracks"] = applies
    row["text"] = inc.body.rstrip()
    path = reader.includes_dir(root) / inc.name
    sid = scry_id(path)
    row["href"] = f"/scry/{sid}" if sid else f"/fs/{quote(path.relative_to(root).as_posix())}"
    return row
