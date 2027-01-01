# <!-- @scry.entry
# id: code.agent-plugins~06d35350
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:plugins"
#   - "plugins"
#   - "topic:skills"
#   - "skills"
#   - "topic:plugin-cache"
#   - "plugin-cache"
#   - "scope:substrate"
#   - "substrate"
# summary: >
#   The loader for agent/plugins/<name>.yaml (design.agent-plugins~9d22c61e,
#   unit U2). load_file parses and checks one plugin file; ensure_tree
#   mirrors the plugin's repo and exports the pinned commit once, under a
#   flock, to agent/runtime/plugin-cache/trees/<name>/<sha>-<policy>/ with
#   hook files and unlisted MCP servers removed; select(track, root)
#   returns a Selection with plugins (SDK plugin dicts), skills (sorted
#   "plugin:skill" names), record (per plugin, what matched or the
#   problem) and problems (plugins skipped and why). select never raises
#   for one bad plugin. Also: agent_plugins, select, Selection, plugin
#   file check, plugin cache, plugin mirror, git archive export, hooks
#   false strips hooks.json, policy hash, immutable tree, plugin problems,
#   track_select grants, setting_sources U4 input.
# rationale: >
#   Wakes load every user plugin because wake.py leaves setting_sources
#   unset. This module gives wake.py (unit U4) a per-track list of pinned
#   plugin trees and granted skills, so every wake of a track loads the
#   same reviewed bytes and only the skills granted to it.
# applies: >
#   resolving which plugins and skills a track gets, adding a plugin file,
#   bumping a plugin ref, debugging a plugin that does not load, wiring
#   plugins into wake.py
# seeded_questions:
#   - "How does a wake get its plugins and skills?"
#   - "Why is a plugin skipped for a track?"
#   - "agent_plugins select Selection fields"
#   - "plugin cache tree export hooks removed"
# implements:
#   - "design.agent-plugins~9d22c61e"
# depends_on:
#   - "code.track-select~3c099a77"
# @scry.entry.end -->
"""Plugin files in ``agent/plugins/``: parse, check, cache and select.

See ``agent/design/agent-plugins.md``. Public interface:

- ``load_file(path) -> PluginFile`` raises ``PluginError`` on a bad file.
- ``load_all(root) -> (files, problems)``.
- ``ensure_tree(pf, cache) -> Path`` makes (once) and returns the tree.
- ``select(track, root) -> Selection``.
"""
from __future__ import annotations

import contextlib
import fcntl
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from agent.lib.track_select import selects

PLUGINS_DIR = Path("agent") / "plugins"
CACHE_DIR = Path("agent") / "runtime" / "plugin-cache"

NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
TOP_KEYS = {"purpose", "repo", "ref", "version", "path", "hooks",
            "mcp_servers", "grants"}
REQUIRED_KEYS = ("purpose", "repo", "ref", "grants")
GRANT_KEYS = {"skills", "include", "exclude"}
GIT_TIMEOUT = 300


class PluginError(Exception):
    """A plugin file is invalid, or its tree cannot be made."""


@dataclass(frozen=True)
class Grant:
    skills: tuple[str, ...]
    include: tuple[str, ...]
    exclude: tuple[str, ...] = ()


@dataclass(frozen=True)
class PluginFile:
    name: str
    path: Path
    purpose: str
    repo: str
    ref: str
    version: str | None
    subpath: str
    hooks: bool
    mcp_servers: tuple[str, ...]
    grants: tuple[Grant, ...]

    @property
    def all_skills(self) -> list[str]:
        return sorted({s for g in self.grants for s in g.skills})

    @property
    def policy(self) -> str:
        blob = json.dumps({"path": self.subpath, "hooks": self.hooks,
                           "mcp_servers": sorted(self.mcp_servers)},
                          sort_keys=True)
        return hashlib.sha256(blob.encode()).hexdigest()[:8]


@dataclass
class Selection:
    """What ``select`` gives a track.

    plugins  -- ``[{"type": "local", "path": "<tree>"}]``, for the SDK.
    skills   -- sorted ``"plugin:skill"`` names, for the SDK's ``skills=``.
    record   -- one dict per plugin file (see ``select``).
    problems -- one dict per plugin skipped: plugin, reason, skills.
    """
    plugins: list[dict] = field(default_factory=list)
    skills: list[str] = field(default_factory=list)
    record: list[dict] = field(default_factory=list)
    problems: list[dict] = field(default_factory=list)


# ── parse and check ──────────────────────────────────────────────────

def _str_list(value, where: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not value:
        raise PluginError(f"{where} must be a non-empty list")
    out = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise PluginError(f"{where} holds a non-string or empty item")
        out.append(item.strip())
    return tuple(out)


def parse(name: str, data, path: Path | None = None) -> PluginFile:
    """Check a parsed plugin file. Raises PluginError with the reason."""
    if not NAME_RE.match(name):
        raise PluginError(f'file name "{name}" is not a valid plugin name')
    if not isinstance(data, dict):
        raise PluginError("file is not a YAML mapping")
    unknown = sorted(set(data) - TOP_KEYS)
    if unknown:
        raise PluginError(f"unknown keys: {', '.join(unknown)}")
    missing = [k for k in REQUIRED_KEYS if k not in data]
    if missing:
        raise PluginError(f"missing keys: {', '.join(missing)}")
    for key in ("purpose", "repo"):
        if not isinstance(data[key], str) or not data[key].strip():
            raise PluginError(f"{key} must be a non-empty string")
    ref = data["ref"]
    if not isinstance(ref, str) or not SHA_RE.match(ref):
        raise PluginError(
            f"ref must be a full 40-character commit SHA, got {ref!r}")
    version = data.get("version")
    if version is not None:
        version = str(version)
    subpath = data.get("path", ".")
    if not isinstance(subpath, str) or not subpath.strip():
        raise PluginError("path must be a non-empty string")
    subpath = subpath.strip().strip("/") or "."
    if subpath.startswith("..") or "/../" in f"/{subpath}/":
        raise PluginError("path may not leave the repo")
    hooks = data.get("hooks", False)
    if not isinstance(hooks, bool):
        raise PluginError("hooks must be true or false")
    mcp = data.get("mcp_servers", [])
    if mcp in (None, []):
        mcp_t: tuple[str, ...] = ()
    else:
        mcp_t = _str_list(mcp, "mcp_servers")
    grants_raw = data["grants"]
    if not isinstance(grants_raw, list) or not grants_raw:
        raise PluginError("grants must be a non-empty list")
    grants = []
    for i, g in enumerate(grants_raw, 1):
        if not isinstance(g, dict):
            raise PluginError(f"grant {i} is not a mapping")
        bad = sorted(set(g) - GRANT_KEYS)
        if bad:
            raise PluginError(f"grant {i} has unknown keys: {', '.join(bad)}")
        for key in ("skills", "include"):
            if key not in g:
                raise PluginError(f"grant {i} has no {key}")
        skills = _str_list(g["skills"], f"grant {i} skills")
        for s in skills:
            if not NAME_RE.match(s):
                raise PluginError(f'grant {i} skill "{s}" is not a valid name')
        include = _str_list(g["include"], f"grant {i} include")
        exclude = (() if g.get("exclude") in (None, [])
                   else _str_list(g["exclude"], f"grant {i} exclude"))
        grants.append(Grant(skills, include, exclude))
    return PluginFile(
        name=name, path=path or Path(f"{name}.yaml"),
        purpose=data["purpose"].strip(), repo=data["repo"].strip(), ref=ref,
        version=version, subpath=subpath, hooks=hooks, mcp_servers=mcp_t,
        grants=tuple(grants))


def load_file(path: Path) -> PluginFile:
    path = Path(path)
    try:
        data = yaml.safe_load(path.read_text())
    except (OSError, yaml.YAMLError) as exc:
        raise PluginError(f"cannot read {path.name}: {exc}") from exc
    return parse(path.stem, data, path)


def plugin_files(root: Path) -> list[Path]:
    d = Path(root) / PLUGINS_DIR
    if not d.is_dir():
        return []
    return sorted(p for p in d.glob("*.yaml") if p.is_file())


def load_all(root: Path) -> tuple[list[PluginFile], list[dict]]:
    """Every valid plugin file, and a problem dict for each invalid one."""
    files, problems = [], []
    for p in plugin_files(root):
        try:
            files.append(load_file(p))
        except PluginError as exc:
            problems.append({"plugin": p.stem, "reason": str(exc),
                             "skills": []})
    return files, problems


# ── git and the cache ────────────────────────────────────────────────

def cache_dir(root: Path) -> Path:
    """The plugin cache of the shared checkout, also from a worktree.

    ``REFLECT_PLUGIN_CACHE`` overrides. Otherwise, when ``root`` is a git
    worktree, the cache is under the main checkout (the parent of the
    common git dir), so worktrees never make their own trees.
    """
    env = os.environ.get("REFLECT_PLUGIN_CACHE", "").strip()
    if env:
        return Path(env)
    root = Path(root)
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--path-format=absolute",
             "--git-common-dir"], capture_output=True, text=True, timeout=30)
        common = Path(out.stdout.strip()) if out.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        common = None
    base = common.parent if common is not None and common.name == ".git" else root
    return base / CACHE_DIR


def _git(args: list[str], *, cwd: Path | None = None,
         binary: bool = False) -> subprocess.CompletedProcess:
    cmd = ["git"] + (["-C", str(cwd)] if cwd else []) + args
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    try:
        return subprocess.run(cmd, capture_output=True, text=not binary,
                              timeout=GIT_TIMEOUT, env=env)
    except subprocess.TimeoutExpired as exc:
        raise PluginError(f"git {args[0]} timed out after {GIT_TIMEOUT}s") from exc


def _err(cp: subprocess.CompletedProcess) -> str:
    err = cp.stderr if isinstance(cp.stderr, str) else cp.stderr.decode("utf-8", "replace")
    lines = [ln for ln in err.strip().splitlines() if ln.strip()]
    return lines[-1] if lines else f"exit {cp.returncode}"


def repo_slug(repo: str) -> str:
    return re.sub(r"[^a-z0-9-]", "-", repo)


def mirror_path(cache: Path, repo: str) -> Path:
    return Path(cache) / "mirrors" / f"{repo_slug(repo)}.git"


def tree_path(cache: Path, pf: PluginFile) -> Path:
    return Path(cache) / "trees" / pf.name / f"{pf.ref}-{pf.policy}"


def problem_marker(cache: Path, pf: PluginFile) -> Path:
    t = tree_path(cache, pf)
    return t.with_name(t.name + ".problem")


def invalid_problem_marker(cache: Path, name: str, data: bytes) -> Path:
    """Marker for a plugin file that does not load (status ``invalid``).

    ``trees/<name>/invalid-<first 8 hex of sha256 of the file bytes>.problem``,
    ``trees/_all/...`` for the plugin ``"*"`` (agent/plugins unreadable).
    Keyed on the bytes, so a fixed file whose new content is also bad
    alerts again (agent plugins U4).
    """
    folder = "_all" if name == "*" else name
    digest = hashlib.sha256(data).hexdigest()[:8]
    return Path(cache) / "trees" / folder / f"invalid-{digest}.problem"


@contextlib.contextmanager
def _locked(cache: Path):
    Path(cache).mkdir(parents=True, exist_ok=True)
    with open(Path(cache) / ".lock", "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def _ensure_mirror(cache: Path, repo: str) -> Path:
    m = mirror_path(cache, repo)
    if not (m / "HEAD").exists():
        m.parent.mkdir(parents=True, exist_ok=True)
        cp = _git(["init", "--bare", "-q", str(m)])
        if cp.returncode:
            raise PluginError(f"cannot make mirror for {repo}: {_err(cp)}")
    cp = _git(["remote", "add", "origin", repo], cwd=m)
    if cp.returncode:
        _git(["remote", "set-url", "origin", repo], cwd=m)
    return m


def _has_commit(mirror: Path, sha: str) -> bool:
    return _git(["cat-file", "-e", f"{sha}^{{commit}}"], cwd=mirror).returncode == 0


def _fetch_all(mirror: Path, repo: str) -> None:
    cp = _git(["fetch", "-q", "origin", "+refs/heads/*:refs/heads/*",
               "+refs/tags/*:refs/tags/*"], cwd=mirror)
    if cp.returncode:
        raise PluginError(f"cannot fetch {repo}: {_err(cp)}")


def _fetch_commit(mirror: Path, repo: str, sha: str) -> None:
    """Make ``sha`` present in the mirror, pinned by refs/pins/<sha>."""
    if _has_commit(mirror, sha):
        return
    _git(["fetch", "-q", "origin", f"{sha}:refs/pins/{sha}"], cwd=mirror)
    if _has_commit(mirror, sha):
        return
    _fetch_all(mirror, repo)
    if not _has_commit(mirror, sha):
        raise PluginError(f"commit {sha[:7]} not found in {repo}")


def _frontmatter(text: str) -> dict:
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end < 0:
        return {}
    try:
        data = yaml.safe_load(text[3:end])
    except yaml.YAMLError:
        return {}
    return data if isinstance(data, dict) else {}


def _mcp_map(data) -> dict:
    if not isinstance(data, dict):
        return {}
    inner = data.get("mcpServers", data)
    return inner if isinstance(inner, dict) else {}


def _export(pf: PluginFile, mirror: Path, tmp: Path) -> dict:
    """Export the commit into ``tmp`` and apply the policy. Returns notes."""
    treeish = pf.ref if pf.subpath == "." else f"{pf.ref}:{pf.subpath}"
    cp = _git(["archive", "--format=tar", treeish], cwd=mirror, binary=True)
    if cp.returncode:
        raise PluginError(f"cannot export {pf.subpath} at {pf.ref[:7]}: {_err(cp)}")
    with tarfile.open(fileobj=io.BytesIO(cp.stdout)) as tar:
        tar.extractall(tmp, filter="data")

    pj_path = tmp / ".claude-plugin" / "plugin.json"
    if not pj_path.is_file():
        raise PluginError(f"no .claude-plugin/plugin.json in {pf.subpath} at {pf.ref[:7]}")
    try:
        pj = json.loads(pj_path.read_text())
    except ValueError as exc:
        raise PluginError(f"plugin.json is not JSON: {exc}") from exc
    if pj.get("name") != pf.name:
        raise PluginError(f'plugin.json name is "{pj.get("name")}", not "{pf.name}"')
    for skill in pf.all_skills:
        if not (tmp / "skills" / skill / "SKILL.md").is_file():
            raise PluginError(f"granted skill {skill} has no skills/{skill}/SKILL.md at {pf.ref[:7]}")

    removed: list[str] = []
    pj_changed = False
    if not pf.hooks:
        for f in sorted(tmp.rglob("hooks.json")):
            removed.append(str(f.relative_to(tmp)))
            f.unlink()
        if "hooks" in pj:
            del pj["hooks"]
            pj_changed = True
            removed.append(".claude-plugin/plugin.json:hooks")
        for skill in pf.all_skills:
            fm = _frontmatter((tmp / "skills" / skill / "SKILL.md").read_text())
            if "hooks" in fm:
                raise PluginError(f"skill {skill} declares hooks in its SKILL.md frontmatter and hooks is false")

    mcp_file = tmp / ".mcp.json"
    mcp_data = None
    if mcp_file.is_file():
        try:
            mcp_data = json.loads(mcp_file.read_text())
        except ValueError as exc:
            raise PluginError(f".mcp.json is not JSON: {exc}") from exc
    available = set(_mcp_map(mcp_data)) | set(_mcp_map(pj.get("mcpServers")))
    for name in pf.mcp_servers:
        if name not in available:
            raise PluginError(f"mcp server {name} is not in the plugin's .mcp.json")
    keep = set(pf.mcp_servers)
    if mcp_data is not None:
        servers = {k: v for k, v in _mcp_map(mcp_data).items() if k in keep}
        dropped = sorted(set(_mcp_map(mcp_data)) - keep)
        if not servers:
            mcp_file.unlink()
            removed.append(".mcp.json")
        elif dropped:
            mcp_file.write_text(json.dumps({"mcpServers": servers}, indent=2) + "\n")
            removed.extend(f".mcp.json:{d}" for d in dropped)
    if "mcpServers" in pj:
        inner = pj["mcpServers"]
        if isinstance(inner, dict):
            kept = {k: v for k, v in inner.items() if k in keep}
            if kept != inner:
                removed.extend(f"plugin.json:mcpServers:{k}" for k in sorted(set(inner) - keep))
                if kept:
                    pj["mcpServers"] = kept
                else:
                    del pj["mcpServers"]
                pj_changed = True
        elif not keep:
            del pj["mcpServers"]
            pj_changed = True
            removed.append("plugin.json:mcpServers")
        else:
            raise PluginError("plugin.json mcpServers as a path is not supported with mcp_servers listed")
    if pj_changed:
        pj_path.write_text(json.dumps(pj, indent=2) + "\n")

    skills_dir = tmp / "skills"
    in_tree = sorted(p.parent.name for p in skills_dir.glob("*/SKILL.md")) if skills_dir.is_dir() else []
    return {"plugin_version": pj.get("version"), "skills_in_tree": in_tree,
            "removed": removed}


def ensure_tree(pf: PluginFile, cache: Path) -> Path:
    """Return the plugin's tree, making it once under the cache lock.

    A made tree is never changed. Raises PluginError when the repo cannot
    be fetched, the commit is missing or the export check fails.
    """
    cache = Path(cache)
    tree = tree_path(cache, pf)
    if tree.is_dir():
        return tree
    with _locked(cache):
        if tree.is_dir():
            return tree
        mirror = _ensure_mirror(cache, pf.repo)
        _fetch_commit(mirror, pf.repo, pf.ref)
        tree.parent.mkdir(parents=True, exist_ok=True)
        tmp = Path(tempfile.mkdtemp(prefix=f".tmp-{pf.ref[:7]}-", dir=tree.parent))
        try:
            notes = _export(pf, mirror, tmp)
            record = {
                "name": pf.name, "repo": pf.repo, "ref": pf.ref,
                "version": pf.version, "path": pf.subpath, "hooks": pf.hooks,
                "mcp_servers": list(pf.mcp_servers), "policy": pf.policy,
                "tree": str(tree), "made_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                **notes,
            }
            rec_path = tree.with_name(tree.name + ".json")
            rec_tmp = rec_path.with_name(rec_path.name + ".tmp")
            rec_tmp.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
            os.replace(rec_tmp, rec_path)
            os.rename(tmp, tree)
        except BaseException:
            shutil.rmtree(tmp, ignore_errors=True)
            raise
        problem_marker(cache, pf).unlink(missing_ok=True)
    return tree


# ── select ───────────────────────────────────────────────────────────

def select(track: str, root: Path, *, groups=None,
           make_trees: bool = True) -> Selection:
    """Resolve the plugins and skills ``track`` gets from agent/plugins/.

    Grants are matched with ``track_select.selects``; groups=None skips
    ``group:`` patterns, and the skip is named in the grant's reason.
    A plugin whose file is invalid, or whose tree cannot be made, is left
    out and listed in ``problems``; ``select`` never raises for it.

    Each ``record`` entry: name, file, ref, version, status
    (``loaded`` | ``not-selected`` | ``skipped`` | ``invalid``), skills
    (``plugin:skill`` names granted to the track), grants (per grant:
    grant, skills, selected, reason), tree (path or None), problem.
    With make_trees=False a missing tree is a problem instead of made.
    """
    root = Path(root)
    sel = Selection()
    try:
        cache = cache_dir(root)
        files, invalid = load_all(root)
    except Exception as exc:  # noqa: BLE001 - never fail the wake
        sel.problems.append({"plugin": "*", "reason": f"cannot read agent/plugins: {exc}",
                             "skills": []})
        return sel
    for prob in invalid:
        sel.problems.append(prob)
        sel.record.append({"name": prob["plugin"], "file": f"agent/plugins/{prob['plugin']}.yaml",
                           "ref": None, "version": None, "status": "invalid", "skills": [],
                           "grants": [], "tree": None, "problem": prob["reason"]})
    for pf in files:
        grants, granted = [], set()
        for i, g in enumerate(pf.grants, 1):
            ok, reason = selects(track, g.include, g.exclude, groups)
            grants.append({"grant": i, "skills": list(g.skills), "selected": ok, "reason": reason})
            if ok:
                granted.update(g.skills)
        names = [f"{pf.name}:{s}" for s in sorted(granted)]
        rec = {"name": pf.name, "file": f"agent/plugins/{pf.name}.yaml", "ref": pf.ref,
               "version": pf.version, "status": "not-selected", "skills": names,
               "grants": grants, "tree": None, "problem": None}
        sel.record.append(rec)
        if not granted:
            continue
        try:
            if make_trees:
                tree = ensure_tree(pf, cache)
            else:
                tree = tree_path(cache, pf)
                if not tree.is_dir():
                    raise PluginError(f"tree for {pf.ref[:7]} is not made (run reflect plugins sync)")
        except Exception as exc:  # noqa: BLE001 - one bad plugin never fails the wake
            reason = str(exc) if isinstance(exc, PluginError) else f"{type(exc).__name__}: {exc}"
            rec.update(status="skipped", problem=reason)
            sel.problems.append({"plugin": pf.name, "reason": reason, "skills": names})
            continue
        rec.update(status="loaded", tree=str(tree))
        sel.plugins.append({"type": "local", "path": str(tree)})
        sel.skills.extend(names)
    sel.skills.sort()
    return sel


def briefing_line(problem: dict) -> str:
    """One briefing line for a skipped plugin (design section 4)."""
    line = f"Plugin {problem['plugin']} not loaded: {problem['reason']}."
    if problem.get("skills"):
        line += f" Skills missing this wake: {', '.join(problem['skills'])}."
    return line


# ── bump ─────────────────────────────────────────────────────────────

def _show_json(mirror: Path, sha: str, subpath: str, rel: str):
    spec = f"{sha}:{rel}" if subpath == "." else f"{sha}:{subpath}/{rel}"
    cp = _git(["show", spec], cwd=mirror)
    if cp.returncode:
        return None
    try:
        return json.loads(cp.stdout)
    except ValueError:
        return None


def _skill_dirs(mirror: Path, sha: str, subpath: str) -> set[str]:
    spec = f"{sha}:skills" if subpath == "." else f"{sha}:{subpath}/skills"
    cp = _git(["ls-tree", "-d", "--name-only", spec], cwd=mirror)
    return set(cp.stdout.split()) if cp.returncode == 0 else set()


def bump(root: Path, name: str, ref: str | None = None) -> dict:
    """Point agent/plugins/<name>.yaml at a new commit. Does not commit.

    ``ref`` is a SHA, branch or tag; default the remote's default branch.
    Returns old, new, log (oneline), skills_added, skills_removed,
    version and file. Raises PluginError.
    """
    path = Path(root) / PLUGINS_DIR / f"{name}.yaml"
    if not path.is_file():
        raise PluginError(f"no plugin file {path}")
    pf = load_file(path)
    cache = cache_dir(root)
    with _locked(cache):
        mirror = _ensure_mirror(cache, pf.repo)
        _fetch_all(mirror, pf.repo)
        _fetch_commit(mirror, pf.repo, pf.ref)
        if ref is None:
            cp = _git(["ls-remote", "--symref", "origin", "HEAD"], cwd=mirror)
            m = re.search(r"^ref: (refs/heads/\S+)\s+HEAD", cp.stdout or "", re.M)
            if cp.returncode or not m:
                raise PluginError(f"cannot find the default branch of {pf.repo}: {_err(cp)}")
            ref = m.group(1)
        if SHA_RE.match(ref):
            _fetch_commit(mirror, pf.repo, ref)
            new = ref
        else:
            new = None
            for cand in (ref, f"refs/heads/{ref}", f"refs/tags/{ref}"):
                cp = _git(["rev-parse", "--verify", "-q", f"{cand}^{{commit}}"], cwd=mirror)
                if cp.returncode == 0:
                    new = cp.stdout.strip()
                    break
            if new is None:
                raise PluginError(f"ref {ref} not found in {pf.repo}")
        log = _git(["log", "--oneline", f"{pf.ref}..{new}"], cwd=mirror).stdout.strip()
        old_sk, new_sk = _skill_dirs(mirror, pf.ref, pf.subpath), _skill_dirs(mirror, new, pf.subpath)
        pj = _show_json(mirror, new, pf.subpath, ".claude-plugin/plugin.json") or {}
    version = pj.get("version")
    text = path.read_text()
    text = re.sub(r"^ref:.*$", f"ref: {new}", text, count=1, flags=re.M)
    if version:
        if re.search(r"^version:.*$", text, flags=re.M):
            text = re.sub(r"^version:.*$", f"version: {version}", text, count=1, flags=re.M)
        else:
            text = re.sub(r"^(ref:.*)$", rf"\1\nversion: {version}", text, count=1, flags=re.M)
    parse(name, yaml.safe_load(text), path)  # never write a file that fails the check
    path.write_text(text)
    return {"file": str(path), "old": pf.ref, "new": new, "log": log,
            "skills_added": sorted(new_sk - old_sk), "skills_removed": sorted(old_sk - new_sk),
            "version": version}
