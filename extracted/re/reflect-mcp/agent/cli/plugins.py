# @scry.entry
# id: code.cli-plugins~80392e46
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:cli", "cli", "topic:plugins", "plugins", "reflect-plugins",
#        "topic:plugin-cache", "plugin-cache"]
# summary: >
#   CLI handlers for the wake plugin files in agent/plugins/: `reflect
#   plugins bump <name> [<ref>]` (point a file at a new commit, print the
#   log and the skill folders added or removed; does not commit), `reflect
#   plugins sync` (make every tree the current files need, so the first
#   wake after a land does not fetch) and `reflect plugins why <track>`
#   (what select gives the track: each plugin, its skills, the pattern
#   that matched, or the problem). Thin wrappers over
#   agent/lib/agent_plugins.py. Also: cmd_plugins_bump, cmd_plugins_sync,
#   cmd_plugins_why, reflect plugins, plugin bump, plugin sync, why does a
#   track have a skill.
# rationale: >
#   A plugin ref bump has to show its diff to the reviewer, the trees have
#   to be made before wakes need them, and anyone debugging a wake needs
#   to see which grant gave or withheld a skill (design.agent-plugins~9d22c61e
#   sections 2 and 3).
# applies: >
#   bumping a plugin version, syncing the plugin cache after a land,
#   checking which skills a track gets, debugging a plugin that does not load
# seeded_questions:
#   - "How do I bump a plugin's pinned commit?"
#   - "reflect plugins why track skills"
#   - "reflect plugins sync after land"
# implements:
#   - "design.agent-plugins~9d22c61e"
# @scry.entry.end
"""`reflect plugins bump`, `reflect plugins sync` and `reflect plugins why`."""
from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path


def _root(root: str | None) -> Path:
    if root:
        return Path(root)
    from agent.lib.root import resolve_project_root
    return resolve_project_root()


def cmd_plugins_bump(*, name: str, ref: str | None = None,
                     root: str | None = None) -> int:
    from agent.lib import agent_plugins as ap
    try:
        res = ap.bump(_root(root), name, ref)
    except ap.PluginError as exc:
        print(f"bump {name}: {exc}", file=sys.stderr)
        return 1
    if res["old"] == res["new"]:
        print(f"{name}: already at {res['new']}")
        return 0
    print(f"{name}: {res['old'][:7]} -> {res['new'][:7]}"
          + (f" (version {res['version']})" if res["version"] else ""))
    print(f"\ngit log --oneline {res['old'][:7]}..{res['new'][:7]}:")
    print(res["log"] or "(no commits: the new commit is not a descendant)")
    print(f"\nskill folders added: {', '.join(res['skills_added']) or '(none)'}")
    print(f"skill folders removed: {', '.join(res['skills_removed']) or '(none)'}")
    print(f"\nRewrote {res['file']}. Not committed. Review the diff of the "
          "plugin (new hooks, .mcp.json, skills), land with "
          "tests/test_agent_plugins.py named, and carry a "
          "Plugins-Grant: <message id> trailer unless you are the "
          "originator or the control session.")
    return 0


def cmd_plugins_sync(*, root: str | None = None) -> int:
    from agent.lib import agent_plugins as ap
    r = _root(root)
    cache = ap.cache_dir(r)
    files, invalid = ap.load_all(r)
    bad = 0
    for prob in invalid:
        print(f"{prob['plugin']}: invalid file: {prob['reason']}")
        bad += 1
    for pf in files:
        existed = ap.tree_path(cache, pf).is_dir()
        try:
            tree = ap.ensure_tree(pf, cache)
        except Exception as exc:  # noqa: BLE001
            print(f"{pf.name}: problem: {exc}")
            bad += 1
            continue
        ap.problem_marker(cache, pf).unlink(missing_ok=True)
        print(f"{pf.name} {pf.ref[:7]}: {'present' if existed else 'made'} {tree}")
    if not files and not invalid:
        print(f"no plugin files in {r / ap.PLUGINS_DIR}")
    return 1 if bad else 0


def cmd_plugins_why(*, track: str, root: str | None = None,
                    fetch: bool = True, as_json: bool = False) -> int:
    from agent.lib import agent_plugins as ap
    sel = ap.select(track, _root(root), make_trees=fetch)
    if as_json:
        print(json.dumps(dataclasses.asdict(sel), indent=2, sort_keys=True))
        return 0
    print(f"track {track}")
    if not sel.record:
        print("  no plugin files")
    for rec in sel.record:
        head = f"{rec['name']}"
        if rec.get("version"):
            head += f" {rec['version']}"
        if rec.get("ref"):
            head += f" {rec['ref'][:7]}"
        print(f"\n{head}: {rec['status']}")
        if rec.get("problem"):
            print(f"  problem: {rec['problem']}")
        if rec.get("skills"):
            print(f"  skills: {', '.join(rec['skills'])}")
        if rec.get("tree"):
            print(f"  tree: {rec['tree']}")
        for g in rec.get("grants", []):
            state = "selected by" if g["selected"] else "not selected:"
            print(f"  grant {g['grant']} ({', '.join(g['skills'])}): {state} {g['reason']}")
    print(f"\nskills= {json.dumps(sel.skills)}")
    return 1 if sel.problems else 0
