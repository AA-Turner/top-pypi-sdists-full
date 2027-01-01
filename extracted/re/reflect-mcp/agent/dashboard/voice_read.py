# @scry.entry
# id: code.voice-read~abd7a06e
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:overseer"
#   - "overseer"
#   - "topic:scry"
#   - "scry"
#   - "topic:security"
#   - "security"
#   - "scope:dashboard"
#   - "dashboard"
#   - "read-tool"
# summary: >
#   The Overseer's read(ids[]) tool (originator request e2bc58f5): each
#   id is a scry ID or a path, and each is answered on its own. A scry
#   ID is looked up in scry's database first; when it is not indexed the
#   marker line "id: <the id>" is searched for under scry's own scan
#   rules: .gitignore at every depth (git does the matching), a
#   .scryignore, scry's built-in skips and scan_exclude_dirs, and each
#   child of agent/projects as its own root with its own .gitignore. A
#   path is resolved, symlinks included, and opened only inside the
#   project or a linked project. Anything under a secrets folder, .env
#   files and key files are refused. A file comes back cut at 8,000
#   characters with truncated and its full length. Also: read tool,
#   read_files, find_marked, refusal, agent/secrets, symlink into
#   secrets, key files, .dev.vars, linked project, agent/projects,
#   scan_exclude_subdir_names, git grep --untracked, duplicate matches,
#   not found, truncated, MAX_CHARS.
# rationale: >
#   The Overseer is driven by speech, and a path can be spoken or
#   injected through text it read. The refusals and the inside-the-
#   project rule are the only guard between a voice call and the
#   credentials on the box, so they live in one tested module.
# applies: changing what the Overseer may read, changing the refusals, changing how a scry ID is found on disk, debugging "not found" for a marked file, adding a secret file pattern
# seeded_questions:
#   - "What does the Overseer's read tool refuse?"
#   - "How is a scry ID found when scry has not indexed it?"
#   - "Why is a marked file in a build folder not found by read?"
#   - "read ids scry id path linked project gitignore scryignore"
# @scry.entry.end
"""read(ids[]): the files behind scry IDs and paths, for the Overseer."""

from __future__ import annotations

import fnmatch
import os
import re
import sqlite3
import subprocess
import tomllib
from pathlib import Path

from agent.dashboard import user_zone, voice_closed_questions

MAX_IDS = 10
MAX_CHARS = 8000
_GIT_TIMEOUT_S = 8
_MARKER_BYTES = 65536
_SEARCH_THREADS = 8
SCRY_ID_RE = re.compile(r"^[^/\s]+~[0-9a-f]{8}$")

# scry's built-in skips; dot-directories are skipped as well.
_SKIP_DIRS = frozenset({"node_modules", "dist", ".git", ".venv", "__pycache__"})
_SECRET_DIRS = frozenset({"secrets", ".secrets", ".ssh", ".aws", ".gnupg"})
_SECRET_NAMES = frozenset({".netrc", ".npmrc", ".pypirc", ".dev.vars",
                           ".envrc", "credentials.json"})
_KEY_SUFFIXES = (".pem", ".key", ".p12", ".pfx", ".jks", ".keystore",
                 ".token", ".secret", ".pk", ".session_secret")
_KEY_NAME_RE = re.compile(r"^id_(rsa|dsa|ecdsa|ed25519)")
_PRIVATE_KEY_RE = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")

REFUSED = "refused: secrets, .env files and key files are not read"
OUTSIDE = "refused: the path is outside the project and its linked projects"
NOT_FOUND = "not found"


def refusal(path: Path) -> str:
    """Why this path is never read, or ''. Called on the path as given
    and on the path it resolves to."""
    name = path.name.lower()
    if _SECRET_DIRS.intersection(p.lower() for p in path.parts[:-1]):
        return REFUSED
    if name == ".env" or name.startswith(".env.") or name.endswith(".env"):
        return REFUSED
    if (name in _SECRET_NAMES or name.endswith(_KEY_SUFFIXES)
            or _KEY_NAME_RE.match(name)):
        return REFUSED
    return ""


def _scan_config(root: Path) -> dict:
    try:
        with open(root / "agent/drivers/@local/scry/config.toml", "rb") as fh:
            data = tomllib.load(fh)
    except (OSError, tomllib.TOMLDecodeError):
        data = {}
    return {
        "exclude_dirs": [str(d).strip("/") for d in
                         data.get("scan_exclude_dirs") or []],
        "project_dirs": [str(d).strip("/") for d in
                         data.get("scan_project_dirs") or ["agent/projects"]],
        "subdir_names": set(data.get("scan_exclude_subdir_names") or []),
    }


def search_roots(root: Path, cfg: dict | None = None) -> list[tuple[Path, str]]:
    """(folder, prefix) for the project and for each child of
    agent/projects. A child is its own root, with its own .gitignore:
    the project's .gitignore lists agent/projects/, which would hide
    every linked project. prefix is the child's path from the project."""
    cfg = cfg or _scan_config(root)
    out = [(root, "")]
    for rel in cfg["project_dirs"]:
        try:
            children = sorted((root / rel).iterdir())
        except OSError:
            continue
        out += [(c, f"{rel}/{c.name}") for c in children if c.is_dir()]
    return out


def allowed_roots(root: Path) -> list[Path]:
    return [base.resolve() for base, _ in search_roots(root)]


def _scryignore(base: Path) -> list[str]:
    try:
        lines = (base / ".scryignore").read_text().splitlines()
    except OSError:
        return []
    return [ln.strip() for ln in lines
            if ln.strip() and not ln.lstrip().startswith(("#", "!"))]


def _scry_skips(rel: str, cfg: dict, ignore: list[str]) -> bool:
    """True when scry's scan would not open this file (path from its
    search root)."""
    parts = rel.split("/")
    for d in parts[:-1]:
        if d in _SKIP_DIRS or d in cfg["subdir_names"] or d.startswith("."):
            return True
    for pat in ignore:
        p = pat.strip("/")
        if "/" in p:
            if rel == p or rel.startswith(p + "/") or fnmatch.fnmatch(rel, p):
                return True
        elif any(fnmatch.fnmatch(x, p) for x in
                 (parts[:-1] if pat.endswith("/") else parts)):
            return True
    return False


def _git(base: Path, *args: str, alone: bool = False) -> list[str]:
    """Run git in base and return its NUL-separated output. alone keeps
    git from finding a repository above base, whose .gitignore would
    otherwise apply to a folder that is not part of it."""
    cmd = ["git", "-C", str(base), *args]
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(base.parent)) \
        if alone else None
    try:
        out = subprocess.run(cmd, capture_output=True, timeout=_GIT_TIMEOUT_S,
                             check=False, env=env).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return [p for p in out.decode("utf-8", "replace").split("\0") if p]


def _holds(path: Path, needle: bytes) -> bool:
    """True when the start of the file holds needle. A marker is at the
    top of its file, so the first part is enough."""
    try:
        with open(path, "rb") as fh:
            return needle in fh.read(_MARKER_BYTES)
    except OSError:
        return False


def _git_grep(base: Path, needle: str, skip) -> list[str]:
    """Files under base that hold needle and that git does not ignore,
    with .gitignore read at every depth. In a repository: the tracked
    files (git grep), then the untracked ones git does not ignore
    (listed by git, read here; git grep --untracked took ten seconds on
    this project). A folder that is not a repository of its own is
    searched with --no-index, so its own .gitignore files still apply.
    skip(rel) drops a file before it is opened."""
    if not (base / ".git").exists():
        return _git(base, "grep", "-l", "-z", "-I", "-F", "--no-index",
                    "--exclude-standard", "-e", needle, "--", ".", alone=True)
    hits = _git(base, "grep", "-l", "-z", "-I", "-F", "-e", needle, "--", ".")
    raw = needle.encode()
    for rel in _git(base, "ls-files", "-z", "--others", "--exclude-standard"):
        if not skip(rel) and _holds(base / rel, raw):
            hits.append(rel)
    return hits


def _has_marker_id(path: Path, scry_id: str) -> bool:
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return False
    line = re.compile(r"^\W*id:\s*" + re.escape(scry_id) + r"\s*$", re.M)
    return any(line.search(block.split("@scry.entry.end")[0])
               for block in text.split("@scry.entry")[1:])


def find_marked(root: Path, scry_id: str) -> list[Path]:
    """Every file whose @scry.entry marker has the line "id: <scry_id>",
    found under the rules of scry's own scan."""
    cfg = _scan_config(root)
    outside = cfg["exclude_dirs"] + cfg["project_dirs"]

    def search(item: tuple[Path, str]) -> list[Path]:
        base, prefix = item
        ignore = _scryignore(base)

        def skip(rel: str) -> bool:
            if not prefix and any(rel == d or rel.startswith(d + "/")
                                  for d in outside):
                return True
            return _scry_skips(rel, cfg, ignore)

        return [base / rel for rel in _git_grep(base, f"id: {scry_id}", skip)
                if not skip(rel) and _has_marker_id(base / rel, scry_id)]

    from concurrent.futures import ThreadPoolExecutor  # noqa: PLC0415
    found: list[Path] = []
    with ThreadPoolExecutor(max_workers=_SEARCH_THREADS) as pool:
        for paths in pool.map(search, search_roots(root, cfg)):
            found += [p for p in paths if p not in found]
    return found


def _db_path(root: Path, scry_id: str, db: Path | None) -> Path | None:
    if db is None:
        from agent.lib.scry_path import resolve_project_db  # noqa: PLC0415
        db = resolve_project_db(root)
    if not db or not Path(db).exists():
        return None
    try:
        with sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=1.0) as con:
            row = con.execute("SELECT current_path FROM scry__doc WHERE id = ?"
                              " LIMIT 1", (scry_id,)).fetchone()
    except sqlite3.Error:
        return None
    if not row or not row[0]:
        return None
    path = root / row[0]
    return path if path.is_file() else None


def _open(root: Path, path: Path, zone: str) -> dict:
    """One file as the tool returns it, or {"error": why}."""
    why = refusal(path)
    try:
        real = path.resolve()
    except OSError:
        return {"error": NOT_FOUND}
    if not why and not any(real.is_relative_to(r) for r in allowed_roots(root)):
        why = OUTSIDE
    why = why or refusal(real)
    if why:
        return {"error": why}
    if not real.is_file():
        return {"error": NOT_FOUND}
    try:
        raw = real.read_bytes()
    except OSError:
        return {"error": NOT_FOUND}
    if b"\0" in raw[:2048]:
        return {"error": "not a text file"}
    text = raw.decode("utf-8", "replace")
    if _PRIVATE_KEY_RE.search(text):
        return {"error": REFUSED}
    try:
        shown = path.relative_to(root).as_posix()
    except ValueError:
        shown = str(path)
    out = {"path": shown,
           "changed": user_zone.local_iso(real.stat().st_mtime, zone),
           "text": voice_closed_questions.mark(text[:MAX_CHARS], root)}
    if len(text) > MAX_CHARS:
        out.update(truncated=True, length=len(text))
    return out


def read_one(root: Path, ident: str, *, zone: str = user_zone.UTC,
             db: Path | None = None) -> dict:
    if SCRY_ID_RE.match(ident):
        hit = _db_path(root, ident, db)
        paths = [hit] if hit else find_marked(root, ident)
        if not paths:
            return {"id": ident, "error": NOT_FOUND}
        if len(paths) == 1:
            return {"id": ident, **_open(root, paths[0], zone)}
        return {"id": ident,
                "note": f"{len(paths)} files carry this id; all are returned.",
                "matches": [_open(root, p, zone) for p in paths]}
    path = Path(ident)
    if not path.is_absolute():
        path = root / path
    return {"id": ident, **_open(root, path, zone)}


def read(root: Path, ids, *, zone: str = user_zone.UTC,
         db: Path | None = None) -> dict:
    """What read answers: {files: [...]}, one entry for each id, in
    order. A refusal or a miss is that entry's "error"; the others are
    still read."""
    from agent.dashboard.voice_activity import as_list  # noqa: PLC0415
    wanted = as_list(ids, MAX_IDS)
    if not wanted:
        return {"files": [], "error": "ids required: scry IDs or paths"}
    return {"files": [read_one(root, i, zone=zone, db=db) for i in wanted]}
