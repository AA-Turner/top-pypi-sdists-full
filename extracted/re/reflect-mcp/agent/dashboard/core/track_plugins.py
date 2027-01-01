# @scry.entry
# id: code.dashboard-track-plugins~5f5e4335
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:plugins", "plugins", "topic:dashboard", "dashboard",
#        "topic:skills", "skills", "scope:reflect-mcp", "reflect-mcp",
#        "plugins-tab", "agent-plugins-u5"]
# summary: >
#   Read model of the track page's Plugins tab (agent plugins unit U5,
#   design.agent-plugins~9d22c61e section 7). granted(track, root) lists
#   only the plugins that grant the track at least one skill, and in each
#   only the grants that select it, from agent_plugins.select with
#   make_trees=False (so loading the page never fetches a repo) and the
#   same groups a wake passes (none). It adds the plugin file's link
#   target (/scry/<id> when the file has a marker, else
#   /fs/agent/plugins/<file>) and what the track's newest plugins.json
#   says: when that wake ran, what it loaded, a problem line for a
#   granted plugin it skipped, and a ref change since. Also: plugins
#   tab, track plugins, granted skills, grant reason, plugins.json last
#   wake, plugin file link, changed since the last wake.
# rationale: >
#   The originator answered question 245 with "plugins tab, except we
#   dont need to show what was not granted, just what was granted and
#   why along with a link to the plugin file that grants it". The
#   filtering is done here, on the server, so the client never has
#   ungranted items to hide.
# applies: >
#   changing what the Plugins tab shows, debugging why a track's Plugins
#   tab lists a skill, reading a track's last plugins.json
# seeded_questions:
#   - "How does the dashboard know which plugins a track is granted?"
#   - "Where does the Plugins tab get its last-wake line?"
#   - "track plugins tab read model granted only"
# implements:
#   - "design.agent-plugins~9d22c61e"
# depends_on:
#   - "code.agent-plugins~06d35350"
# @scry.entry.end
"""Plugins granted to one track, and what its last wake did with them."""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

from agent.lib import agent_plugins
from agent.lib.track_select import selects
from agent.dashboard.core import reports as core_reports

RECORD = "plugins.json"
_WAKE_TS = re.compile(r"^(\d{4}-\d{2}-\d{2})T(\d{2})-(\d{2})-(\d{2})Z")


def newest_record(wake_roots: list[Path], track: str) -> Path | None:
    """The newest ``<wake root>/<track>/<wake_id>/plugins.json``, across
    every instance (instances share the track's wake folder). Wake IDs
    start with their UTC time, so the greatest folder name is newest."""
    best: tuple[str, Path] | None = None
    for root in wake_roots:
        base = Path(root) / track
        if not base.is_dir():
            continue
        for p in base.glob(f"*/{RECORD}"):
            key = p.parent.name
            if best is None or key > best[0]:
                best = (key, p)
    return best[1] if best else None


def wake_time(wake_id: str) -> dt.datetime | None:
    m = _WAKE_TS.match(wake_id)
    if not m:
        return None
    try:
        return dt.datetime.fromisoformat(f"{m[1]}T{m[2]}:{m[3]}:{m[4]}+00:00")
    except ValueError:
        return None


def _read_record(p: Path | None) -> list[dict] | None:
    if p is None:
        return None
    try:
        data = json.loads(p.read_text())
    except (OSError, ValueError):
        return None
    return [r for r in data if isinstance(r, dict)] if isinstance(data, list) else None


def file_link(root: Path, rel: str) -> tuple[str | None, str]:
    """(scry id or None, in-app href) for a plugin file."""
    sid = core_reports.scry_id(Path(root) / rel)
    return sid, (f"/scry/{sid}" if sid else f"/fs/{rel}")


def granted(track: str, root: Path, wake_roots: list[Path], *, select=None) -> dict:
    """The Plugins tab's data for ``track``; granted items only.

    Returns ``{"last_wake": {...} | None, "plugins": [...]}``. Each plugin:
    name, version, ref, file, file_name, scry_id, href, grants (only the
    selected ones: grant, skills, reason), problem (briefing line when the
    last wake skipped it, else None), last_ref (its ref in the last wake's
    record when that differs from the file's, else None).
    """
    root = Path(root)
    select = select or agent_plugins.select
    # groups=None, as wake_plugins.resolve passes: the tab shows what a
    # wake gets, not more. make_trees=False: never fetch on a page load.
    sel = select(track, root, groups=None, make_trees=False)
    rec_path = newest_record(wake_roots, track)
    last = _read_record(rec_path)
    by_name = {r.get("name"): r for r in (last or [])}

    plugins = []
    for rec in sel.record:
        if not rec.get("skills"):
            continue  # grants this track nothing, or the file is invalid
        grants = [{"grant": g["grant"], "skills": list(g["skills"]), "reason": g["reason"]}
                  for g in rec.get("grants", []) if g.get("selected")]
        if not grants:
            continue
        file_rel = rec["file"]
        sid, href = file_link(root, file_rel)
        prev = by_name.get(rec["name"])
        problem = None
        if prev and prev.get("status") == "skipped":
            problem = agent_plugins.briefing_line({
                "plugin": rec["name"], "reason": prev.get("problem") or "skipped",
                "skills": prev.get("skills") or []})
        last_ref = None
        if prev and prev.get("ref") and rec.get("ref") and prev["ref"] != rec["ref"]:
            last_ref = prev["ref"]
        plugins.append({
            "name": rec["name"], "version": rec.get("version"), "ref": rec.get("ref"),
            "file": file_rel, "file_name": Path(file_rel).name, "scry_id": sid, "href": href,
            "grants": grants, "problem": problem, "last_ref": last_ref,
        })

    last_wake = None
    if last is not None and rec_path is not None:
        wake_id = rec_path.parent.name
        last_wake = {
            "wake_id": wake_id,
            "at": wake_time(wake_id),
            "loaded": [r["name"] for r in last if r.get("status") == "loaded" and r.get("name")],
        }
    return {"last_wake": last_wake, "plugins": plugins}


def granted_names(root: Path, tracks: list[str]) -> dict[str, list[str]]:
    """The names of the plugins each track is granted, as granted() lists
    them, reading the plugin files once for all the tracks."""
    files, _invalid = agent_plugins.load_all(Path(root))
    return {t: [pf.name for pf in files
                if any(g.skills and selects(t, g.include, g.exclude, None)[0]
                       for g in pf.grants)]
            for t in tracks}


def fingerprint(root: Path, wake_roots: list[Path], track: str) -> list[str]:
    """Cheap ETag parts: the plugin files and the newest record."""
    parts = []
    for p in agent_plugins.plugin_files(Path(root)):
        try:
            st = p.stat()
            parts.append(f"{p.name}:{st.st_mtime_ns}:{st.st_size}")
        except OSError:
            parts.append(f"{p.name}:-")
    rec = newest_record(wake_roots, track)
    if rec is not None:
        try:
            st = rec.stat()
            parts.append(f"{rec}:{st.st_mtime_ns}:{st.st_size}")
        except OSError:
            parts.append(f"{rec}:-")
    return parts
