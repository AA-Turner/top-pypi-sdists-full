# @scry.entry
# id: code.dashboard-core-fs~842dbcd9
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:dashboard", "dashboard", "topic:file-explorer",
#        "file-explorer", "topic:react-migration", "react-migration",
#        "topic:path-guard", "path-guard", "scope:reflect-mcp",
#        "reflect-mcp", "dashboard-core", "fs"]
# summary: >
#   The file explorer's read model, moved out of app.py for React
#   migration unit P7 (spec.reflect-dashboard-file-explorer~5b95e282).
#   allowed(p, root) is the path guard (no agent/secrets, no .env files,
#   inside the root, a linked project or an ACP project's agent/ folder);
#   list_folder gives one level of entries, folders first, files by
#   name, or newest first in a folder of timestamp-named files
#   (ordered_entries, is_timestamp_named, name_stamp); read_text
#   reads up to 512 KB and tells binary from text; code_lines tokenises
#   a file with Pygments into (class, text) pairs per line, the first
#   192 KB only; marker_fields parses the @scry.entry block; banner gives
#   the followup, report or inbox-message banner facts with the track
#   read from anywhere in the path; split_frontmatter takes a leading
#   YAML block off a Markdown file; mock_live_preview_url maps a mocks
#   path to its /preview URL. The legacy /fs page calls the same guard,
#   kind detection, tokeniser and preview mapping. Also: fs read model,
#   _fs_allowed, _doc_allowed, path traversal guard, folder listing,
#   tk- token classes, highlight limit, kind banner, View Live Preview
#   url, frontmatter split, core fs. find_names searches file and folder
#   names under the root from an index kept 60 s (_walk_names: hidden
#   names, agent/secrets and .env left out; node_modules, __pycache__
#   and symlinked folders not entered), for the tree's search field.
#   Also: name index, file name search, find_names.
# rationale: >
#   The React file explorer reads through /api/v1/fs and the legacy page
#   still renders HTML; both need one guard and one tokeniser, outside
#   app.py, so the API module never imports app.py.
# applies: >
#   changing which files the dashboard serves, adding a language to the
#   code view, changing a kind banner, debugging an /fs 404, moving more
#   file explorer helpers out of app.py
# seeded_questions:
#   - "Where is the file explorer path guard?"
#   - "Which files does /fs refuse to serve?"
#   - "How does the dashboard tokenise code for the file view?"
#   - "core fs allowed list_folder code_lines"
#   - "Why does the explorer list a reports folder newest first?"
#   - "explorer folder order timestamp-named newest first"
# @scry.entry.end
# @scry.bind p7 spec.reflect-dashboard-file-explorer~5b95e282#FR2,FR3,FR4,FR6,FR10,FR12
"""File explorer read model (spec.reflect-dashboard-file-explorer)."""
from __future__ import annotations

import functools
import os
import re
import threading
import time
from collections import deque
from pathlib import Path
from urllib.parse import quote

import yaml

from agent.lib import doc_locate
from agent.lib.inbox_protocol import read_kind

ACP_PROJECTS = Path(os.path.expanduser("~/.acp/projects"))

BINARY_EXTS = frozenset({
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".heic", ".heif",
    ".mp4", ".mov", ".m4v", ".webm", ".avi", ".mkv", ".mp3", ".m4a", ".wav", ".ogg", ".flac",
    ".pdf", ".zip", ".tar", ".gz", ".bz2", ".xz", ".7z", ".dmg", ".exe",
    ".bin", ".pyc", ".pyo", ".whl", ".so", ".dylib", ".dll",
})
# The image types the explorer draws, each with the content type its
# bytes are answered under (GET /api/v1/fs/raw). The type comes from the
# file's suffix, never from its content.
IMAGE_TYPES = {
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".gif": "image/gif", ".webp": "image/webp", ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
}
IMAGE_EXTS = frozenset(IMAGE_TYPES)
# Headers on an image's bytes. An svg opened at its own address is a
# document: `sandbox` and `default-src 'none'` stop any script in it,
# and nosniff stops a browser reading the bytes as another type.
IMAGE_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; img-src data:; sandbox",
    "Cache-Control": "private, no-cache",
}
# The video and audio types the explorer plays, each with the content
# type its bytes are answered under (GET /api/v1/fs/stream). As with
# images, the type comes from the suffix, never from the content.
VIDEO_TYPES = {
    ".mp4": "video/mp4", ".m4v": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm",
}
AUDIO_TYPES = {
    ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".wav": "audio/wav", ".ogg": "audio/ogg",
}
MEDIA_TYPES = {**VIDEO_TYPES, **AUDIO_TYPES}
# Headers on streamed bytes (media played in place, or any file sent as
# a download): the same nosniff and sandbox policy as an image.
STREAM_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": "default-src 'none'; sandbox",
    "Cache-Control": "private, no-cache",
}
CODE_LANG = {
    ".py": "python", ".ts": "typescript", ".tsx": "tsx",
    ".js": "javascript", ".jsx": "jsx", ".sh": "bash", ".bash": "bash",
    ".yaml": "yaml", ".yml": "yaml", ".toml": "toml", ".json": "json",
    ".html": "html", ".htm": "html", ".css": "css", ".sql": "sql",
    ".rs": "rust", ".go": "go", ".rb": "ruby", ".java": "java",
    ".c": "c", ".cpp": "cpp", ".h": "c", ".md": "markdown",
    ".txt": "text", ".lock": "text", ".cfg": "ini", ".ini": "ini",
}
MAX_BYTES = 512 * 1024          # a file is cut here
PLAIN_LANGS = frozenset({"text", "markdown"})
HL_MAX_CHARS = 192 * 1024       # only the head of a big file is tokenised
SHOWN_DOT_NAMES = (".consumed", ".completed")

MARKER_RE = re.compile(r"<!--\s*@scry\.entry\s*(.*?)@scry\.entry\.end\s*-->", re.S)
MARKER_STRIP_RE = re.compile(r"<!-- @scry\.entry.*?@scry\.entry\.end -->\s*", re.S)
MARKER_ID_RE = re.compile(r"id:\s*([\w.-]+~[0-9a-f]{6,12})")
SCRY_ID_RE = re.compile(r"^[\w.-]+~[0-9a-f]{6,12}$")
FM_RE = re.compile(r"^---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)", re.S)


# ── path guard (FR2) ─────────────────────────────────────────────────────

def doc_allowed(p: Path, root: Path, acp: Path | None = None) -> bool:
    """True if the resolved path is inside root or a known linked project."""
    try:
        rp = p.resolve()
    except OSError:
        return False
    if rp.is_relative_to(root.resolve()):
        return True
    # agent/projects/<name> entries are often symlinks to sibling repos;
    # scry indexes them under that path, so their docs must open too.
    projects = root / "agent" / "projects"
    if projects.is_dir():
        for proj in projects.iterdir():
            try:
                if proj.is_symlink() and rp.is_relative_to(proj.resolve()):
                    return True
            except (ValueError, OSError):
                pass
    acp = ACP_PROJECTS if acp is None else acp
    if acp.exists():
        for proj in acp.iterdir():
            try:
                if rp.is_relative_to((proj / "agent").resolve()):
                    return True
            except (ValueError, OSError):
                pass
    return False


def allowed(p: Path, root: Path, acp: Path | None = None) -> bool:
    """True if the path is safe to serve: not secrets, not a .env file."""
    try:
        rp = p.resolve()
    except OSError:
        return False
    if secret_path(str(rp), p.name):
        return False
    return doc_allowed(p, root, acp)


def secret_path(resolved: str, name: str) -> bool:
    """True for the secrets folder and .env files, which are never served."""
    return ("/agent/secrets" in resolved or resolved.endswith("/.env")
            or "/.env." in resolved or name.startswith(".env"))


def image_url(rel_path: str) -> str:
    """Where the bytes of an image file are served."""
    return "/api/v1/fs/raw?path=" + quote(rel_path, safe="/")


# The page types the Rendered view of an HTML file serves, and the files that
# page may load from beside it. Each answer carries HTML_VIEW_HEADERS.
HTML_EXTS = frozenset({".html", ".htm"})
HTML_ASSET_TYPES = {
    ".html": "text/html; charset=utf-8", ".htm": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8", ".json": "application/json",
    ".woff": "font/woff", ".woff2": "font/woff2", ".ttf": "font/ttf", ".otf": "font/otf",
    **IMAGE_TYPES,
}
# `sandbox allow-scripts` without allow-same-origin gives the page an opaque
# origin: its scripts run, but cannot read the dashboard's cookie, call
# /api/v1 as the originator, or navigate the top window. connect-src and
# form-action close the writes a cookie-carrying request could still make.
HTML_VIEW_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": ("sandbox allow-scripts; connect-src 'none'; form-action 'none'; "
                                "frame-ancestors 'self'"),
    "Cache-Control": "private, no-cache",
    "Referrer-Policy": "no-referrer",
}


def html_url(rel_path: str) -> str:
    """Where an HTML file is served for the Rendered view; the files beside it resolve under it."""
    return "/api/v1/fs/html/" + quote(rel_path, safe="/")


def stream_url(rel_path: str, download: bool = False) -> str:
    """Where a file's bytes are streamed (Range requests answered with 206).

    Without `download` only a video or audio file is answered, inline, for
    the player; with it any file the page can show is sent as an attachment.
    """
    url = "/api/v1/fs/stream?path=" + quote(rel_path, safe="/")
    return url + "&download=1" if download else url


def resolve(root: Path, path: str) -> tuple[Path, str] | None:
    """The served path and its root-relative form, or None (not found).

    A refused path and a missing one are the same answer (FR1). A path the
    root does not hold may have moved (resolve_elsewhere).
    """
    clean = (path or "").strip("/")
    if "\x00" in clean:
        return None
    p = (root / clean) if clean else root
    if clean and not p.exists():
        return resolve_elsewhere(root, clean)
    if not allowed(p, root) or not p.exists():
        return None
    try:
        rel = str(p.resolve().relative_to(root.resolve()))
    except ValueError:
        rel = clean
    return p, ("" if rel == "." else rel)


def resolve_elsewhere(root: Path, path: str) -> tuple[Path, str] | None:
    """resolve() for a path the root does not hold: the same path under the
    code root or the linked code repo, or the new path the moved-docs map
    gives (agent/lib/doc_locate.py). The same guard applies."""
    found = doc_locate.locate(root, path)
    if found is None or not allowed(found.path, found.root):
        return None
    return found.path, found.rel


# ── folder listing (FR3) ─────────────────────────────────────────────────

# A file name that starts with a date, with or without a time after it:
# 2026-12-17T10-20-00Z-wake.md, 2026-12-17T10:20Z.md, 2026-12-17-notes.md,
# 2026-12-17.md. Group 0 is the stamp.
STAMP_RE = re.compile(r"^\d{4}-\d{2}-\d{2}(?:T\d{2}[-:]?\d{2}(?:[-:]?\d{2})?Z?)?(?!\d)")


def name_stamp(name: str) -> str:
    """The digits of the date and time a file name starts with, or ""."""
    m = STAMP_RE.match(name)
    return re.sub(r"\D", "", m.group(0)) if m else ""


def is_timestamp_named(file_names: list[str]) -> bool:
    """True for a folder of timestamp-named files: it shows at least two
    files and more than half of them have a name that starts with a date.
    `file_names` is the folder's shown files (no folders, no hidden names)."""
    stamped = sum(1 for n in file_names if name_stamp(n))
    return len(file_names) >= 2 and stamped * 2 > len(file_names)


def ordered_entries(p: Path) -> list[Path]:
    """The shown entries of folder `p` in listing order (raises OSError when
    the folder cannot be read). Folders come first, by name. Files follow by
    name, except in a folder of timestamp-named files (is_timestamp_named):
    there the files whose name starts with a date come newest first, and the
    other files follow by name (originator's answer q, 2026-12-17: "Newest
    first in folders of timestamp-named files; other folders stay A to Z").
    Names compare without case. Hidden names are left out, as in the listing."""
    shown = [e for e in p.iterdir()
             if not e.name.startswith(".") or e.name in SHOWN_DOT_NAMES]
    by_name = sorted(shown, key=lambda e: e.name.lower())
    folders = [e for e in by_name if e.is_dir()]
    files = [e for e in by_name if not e.is_dir()]
    if is_timestamp_named([e.name for e in files]):
        # A stable sort: files with the same stamp keep their name order.
        stamped = sorted((e for e in files if name_stamp(e.name)),
                         key=lambda e: name_stamp(e.name), reverse=True)
        files = stamped + [e for e in files if not name_stamp(e.name)]
    return folders + files


def _entry_row(entry: Path, root: Path) -> dict:
    try:
        rel = str(entry.relative_to(root))
    except ValueError:
        rel = entry.name
    is_dir = entry.is_dir() or entry.is_symlink()
    size = None
    if not is_dir:
        try:
            size = entry.stat().st_size
        except OSError:
            size = None
    return {"name": entry.name, "path": rel, "is_dir": is_dir, "size": size}


def page_folder(p: Path, root: Path, limit: int | None = None, offset: int = 0,
                keep: str | None = None) -> dict | None:
    """One page of folder `p` in listing order (ordered_entries); None if
    unreadable. The folder is ordered first; rows (and file sizes) are
    built for the page alone (LR4, design 7.11.6: "The folder listing is
    paged"). `limit` None means every row from `offset`. `keep` names an
    entry of the folder: when it falls outside the page, its row is
    returned as `kept` with its place in the order as `kept_index`, so the
    tree can show a file wherever it sorts."""
    try:
        entries = ordered_entries(p)
    except OSError:
        return None
    total = len(entries)
    offset = max(0, offset)
    end = total if limit is None else min(total, offset + max(0, limit))
    rows = [_entry_row(e, root) for e in entries[offset:end]]
    kept = kept_index = None
    if keep:
        for i, e in enumerate(entries):
            if e.name == keep:
                if not offset <= i < end:
                    kept, kept_index = _entry_row(e, root), i
                break
    return {"entries": rows, "total": total, "offset": offset,
            "kept": kept, "kept_index": kept_index}


def list_folder(p: Path, root: Path) -> list[dict] | None:
    """One level of entries in listing order (ordered_entries); None if
    unreadable."""
    page = page_folder(p, root)
    return None if page is None else page["entries"]


# ── name search (the tree's search field, 2026-12-18) ────────────────────

# Folders the name index does not enter: their rows are many and never
# what a reader looks for by name. Their own row is still found.
FIND_SKIP_DIRS = frozenset({"node_modules", "__pycache__"})
# How long a built index answers before the tree is walked again.
FIND_INDEX_TTL = 60.0
# The most entries one index holds, so a runaway tree cannot stall a walk.
FIND_INDEX_MAX = 500_000
_find_lock = threading.Lock()
_find_cache: dict[str, tuple[float, list[tuple[str, str, bool]]]] = {}


def _walk_names(root: Path) -> list[tuple[str, str, bool]]:
    """Every shown name under `root` as (lowered name, relative path, is
    folder), breadth first. Hidden names are left out as in the listing
    (SHOWN_DOT_NAMES excepted), and so are agent/secrets and .env files
    (the guard, `allowed`). FIND_SKIP_DIRS and symlinked folders (the
    linked projects under agent/projects) are listed but not entered."""
    out: list[tuple[str, str, bool]] = []
    queue: deque[tuple[str, str]] = deque([(str(root), "")])
    while queue and len(out) < FIND_INDEX_MAX:
        folder, rel = queue.popleft()
        try:
            with os.scandir(folder) as it:
                entries = list(it)
        except OSError:
            continue
        for e in entries:
            name = e.name
            if name.startswith(".") and name not in SHOWN_DOT_NAMES:
                continue
            path = f"{rel}/{name}" if rel else name
            if path == "agent/secrets":
                continue
            try:
                link = e.is_symlink()
                is_dir = link or e.is_dir()
            except OSError:
                continue
            out.append((name.lower(), path, is_dir))
            if is_dir and not link and name not in FIND_SKIP_DIRS:
                queue.append((e.path, path))
    return out


def find_names(root: Path, query: str, limit: int = 200) -> dict:
    """File and folder names under `root` that hold `query` (case is
    ignored), from an index of the tree kept FIND_INDEX_TTL seconds.
    Matches come in walk order (shallow first), at most `limit`; `total`
    counts them all and `indexed` is the size of the index."""
    q = query.strip().lower()
    key = str(root.resolve())
    now = time.monotonic()
    with _find_lock:
        hit = _find_cache.get(key)
        if hit is None or now - hit[0] > FIND_INDEX_TTL:
            hit = (now, _walk_names(root))
            _find_cache[key] = hit
    index = hit[1]
    rows: list[dict] = []
    total = 0
    if q:
        for low, path, is_dir in index:
            if q in low:
                total += 1
                if len(rows) < limit:
                    rows.append({"name": path.rsplit("/", 1)[-1], "path": path,
                                 "is_dir": is_dir, "size": None})
    return {"matches": rows, "total": total, "truncated": total > len(rows),
            "indexed": len(index)}


# ── file text ────────────────────────────────────────────────────────────

def read_text(p: Path) -> tuple[str, bool] | None:
    """(text, truncated) for a text file; None for a binary or unreadable one."""
    if p.suffix.lower() in BINARY_EXTS:
        return None
    try:
        # Read no more than the page shows: a large file with an unknown
        # suffix is never loaded whole.
        with p.open("rb") as f:
            raw = f.read(MAX_BYTES + 1)
    except OSError:
        return None
    if b"\x00" in raw[:512]:
        return None
    if len(raw) > MAX_BYTES:
        return raw[:MAX_BYTES].decode("utf-8", "replace"), True
    return raw.decode("utf-8", "replace"), False


def opens_as_text(p: Path) -> bool:
    """True for a file the explorer shows as text: not an image or a known
    binary type, and no NUL byte in its head."""
    suffix = p.suffix.lower()
    if suffix in BINARY_EXTS or suffix in IMAGE_EXTS:
        return False
    try:
        with p.open("rb") as f:
            return b"\x00" not in f.read(512)
    except OSError:
        return False


def marker_fields(text: str) -> dict:
    """The file's @scry.entry block parsed as YAML, or {}."""
    m = MARKER_RE.search(text)
    if not m:
        return {}
    try:
        got = yaml.safe_load(m.group(1))
    except Exception:  # noqa: BLE001
        return {}
    return got if isinstance(got, dict) else {}


def parse_frontmatter(text: str) -> dict:
    """Leading YAML frontmatter (between --- lines) as a dict, or {}."""
    stripped = text.lstrip()
    if not stripped.startswith("---"):
        return {}
    end = stripped.find("\n---", 3)
    if end < 0:
        return {}
    try:
        result = yaml.safe_load(stripped[3:end].strip())
    except Exception:  # noqa: BLE001
        return {}
    return result if isinstance(result, dict) else {}


def split_frontmatter(body: str) -> tuple[dict, str]:
    """(frontmatter, rest) when the body starts with a YAML mapping block."""
    m = FM_RE.match(body)
    if not m:
        return {}, body
    try:
        got = yaml.safe_load(m.group(1))
    except Exception:  # noqa: BLE001
        return {}, body
    if not isinstance(got, dict) or not got:
        return {}, body
    return got, body[m.end():]


def markdown_parts(text: str) -> tuple[dict, str, int]:
    """(frontmatter, body, the body's first line in the file) of a Markdown
    file: the scry marker and the frontmatter are left out of the body, and
    the marker's lines are kept blank so the body's lines stay the file's."""
    blanked = MARKER_STRIP_RE.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    lead = blanked[:len(blanked) - len(blanked.lstrip())].count("\n")
    stripped = blanked.strip()
    fm, body = split_frontmatter(stripped)
    return fm, body, 1 + lead + stripped.count("\n") - body.count("\n")


# ── kind banners (FR10) ──────────────────────────────────────────────────

_INST = r"(?:/\.instances/\d+)?"
_RX_FOLLOWUP = re.compile(rf"tracks/[^/]+{_INST}/followup/[^/]+\.md$")
_RX_BLOCKEDFU = re.compile(rf"tracks/[^/]+{_INST}/followup/blocked-on-trigger/[^/]+\.md$")
_RX_COMPLETFU = re.compile(rf"tracks/[^/]+{_INST}/followup/\.completed/[^/]+\.md$")
_RX_INBOX_MSG = re.compile(rf"tracks/[^/]+{_INST}/inbox/[^/]+\.md$")
RX_REPORT = re.compile(r"tracks/([^/]+)/reports/[^/]+\.md$")
_RX_TRACK = re.compile(r"(?:^|/)tracks/([^/]+)/")
FOLLOWUP_KINDS = ("followup", "blocked-followup", "completed-followup")
BANNER_KINDS = (*FOLLOWUP_KINDS, "inbox-message", "report")


def detect_kind(rel_path: str) -> str:
    """Kind from the path alone: a followup form, inbox-message, report or ""."""
    p = rel_path.lstrip("/")
    if _RX_COMPLETFU.search(p):
        return "completed-followup"
    if _RX_BLOCKEDFU.search(p):
        return "blocked-followup"
    if _RX_FOLLOWUP.search(p):
        return "followup"
    if _RX_INBOX_MSG.search(p):
        return "inbox-message"
    if RX_REPORT.search(p):
        return "report"
    return ""


def track_of(rel_path: str) -> str:
    """The track a path belongs to: the segment after any tracks/ folder."""
    m = _RX_TRACK.search(rel_path.lstrip("/"))
    return m.group(1) if m else ""


def _s(v) -> str | None:
    return None if v in (None, "") else str(v)


def banner(rel_path: str, text: str, scry_kind: str = "") -> dict | None:
    """Banner facts for a followup, report or inbox message, else None.

    The path decides first; a scry kind is used when the path says
    nothing, so a followup that carries a marker keeps its banner.
    """
    kind = detect_kind(rel_path) or (scry_kind if scry_kind in BANNER_KINDS else "")
    if not kind:
        return None
    fm = parse_frontmatter(text) if text else {}
    track = _s(track_of(rel_path))
    if kind in FOLLOWUP_KINDS:
        status = str(fm.get("status") or "open")
        if kind == "blocked-followup":
            status = "blocked"
        elif kind == "completed-followup":
            status = "completed"
        trigger = _s(fm.get("trigger"))
        return {"kind": "followup", "status": status, "subject": _s(fm.get("subject")),
                "track": track, "trigger": trigger[:300] if trigger else None,
                "sender": None, "message_kind": None}
    if kind == "report":
        if not track:
            return None
        return {"kind": "report", "status": None, "subject": None, "track": track,
                "trigger": None, "sender": None, "message_kind": None}
    return {"kind": "inbox-message", "status": None, "subject": _s(fm.get("subject")),
            "track": track, "trigger": None, "sender": _s(fm.get("from")),
            "message_kind": read_kind(fm.get("kind")) or None}


# ── code view (FR6) ──────────────────────────────────────────────────────

def token_class(ttype) -> str:
    """A Pygments token type as a short role class (tk-*), "" for plain."""
    from pygments import token as T

    # Order matters: the most specific types come first.
    if ttype in T.Comment.Preproc:
        return "tk-k"
    if ttype in T.Comment:
        return "tk-c"
    if ttype in T.Name.Tag:
        return "tk-t"
    if ttype in T.Name.Attribute:
        return "tk-a"
    if ttype in T.Name.Function or ttype in T.Name.Class:
        return "tk-f"
    if ttype in T.Name.Decorator or ttype in T.Name.Variable:
        return "tk-v"
    if (ttype in T.Name.Builtin or ttype in T.Keyword.Type
            or ttype in T.Keyword.Constant or ttype in T.Name.Constant):
        return "tk-b"
    if ttype in T.Keyword or ttype in T.Name.Namespace:
        return "tk-k"
    if ttype in T.String.Escape or ttype in T.String.Interpol:
        return "tk-e"
    if ttype in T.String:
        return "tk-s"
    if ttype in T.Number:
        return "tk-n"
    if ttype in T.Operator or ttype in T.Punctuation:
        return "tk-p"
    if ttype in T.Generic.Deleted:
        return "tk-del"
    if ttype in T.Generic.Inserted:
        return "tk-ins"
    if ttype in T.Generic.Heading or ttype in T.Generic.Subheading:
        return "tk-k"
    return ""


def tokenize_lines(text: str, lang: str) -> list[list[tuple[str, str]]] | None:
    """One list of (class, text) pairs per line; None when no lexer exists.

    A token that spans lines is closed at each line end and reopened on
    the next, so every line stands alone and line numbers match the file.
    """
    try:
        from pygments.lexers import get_lexer_by_name
        from pygments.util import ClassNotFound
    except ImportError:  # pragma: no cover - pygments ships via rich
        return None
    try:
        # stripnl/ensurenl off: line numbers must match the file exactly.
        lexer = get_lexer_by_name(lang, stripnl=False, ensurenl=False)
    except ClassNotFound:
        return None
    cls_cache: dict = {}
    lines: list[list[tuple[str, str]]] = []
    cur: list[tuple[str, str]] = []
    for ttype, value in lexer.get_tokens(text):
        if not value:
            continue
        cls = cls_cache.get(ttype)
        if cls is None:
            cls = cls_cache[ttype] = token_class(ttype)
        for j, part in enumerate(value.split("\n")):
            if j:
                lines.append(cur)
                cur = []
            if part:
                cur.append((cls, part))
    lines.append(cur)
    # Match str.splitlines(): a trailing newline does not start a new line.
    if len(lines) > 1 and text.endswith(("\n", "\r")):
        lines.pop()
    return lines


@functools.lru_cache(maxsize=24)
def tokenize_cached(text: str, lang: str) -> tuple[tuple[tuple[str, str], ...], ...] | None:
    """Cached tokenize_lines: reopening an unchanged file costs nothing."""
    lines = tokenize_lines(text, lang)
    return None if lines is None else tuple(tuple(line) for line in lines)


def split_for_highlight(text: str) -> tuple[str, str]:
    """(head to tokenise, tail shown plain): the cut falls on a line end."""
    if len(text) <= HL_MAX_CHARS:
        return text, ""
    cut = text.rfind("\n", 0, HL_MAX_CHARS)
    cut = HL_MAX_CHARS if cut == -1 else cut + 1
    return text[:cut], text[cut:]


def code_lines(text: str, suffix: str) -> dict:
    """The code view of a text file.

    {"language", "label", "highlighted", "lines"}: lines is one list of
    [class, text] pairs per line, adjacent pairs of one class merged.
    """
    lang = CODE_LANG.get(suffix.lower(), "text")
    label = lang
    toks = None
    tail = ""
    if lang not in PLAIN_LANGS:
        head, tail = split_for_highlight(text)
        toks = tokenize_cached(head, lang)
    if toks is None:
        return {"language": lang, "label": label, "highlighted": False,
                "lines": [[["", line]] if line else [] for line in text.splitlines()]}
    lines = [_merge(line) for line in toks]
    if tail:
        label = f"{lang}, highlighted to line {len(lines)}"
        lines.extend([["", line]] if line else [] for line in tail.splitlines())
    return {"language": lang, "label": label, "highlighted": True, "lines": lines}


def _merge(line) -> list[list[str]]:
    out: list[list[str]] = []
    for cls, part in line:
        if out and out[-1][0] == cls:
            out[-1][1] += part
        else:
            out.append([cls, part])
    return out


# ── View Live Preview (FR12) ─────────────────────────────────────────────

MOCKS_PATH_RE = re.compile(
    r'^(?:agent/projects/(?P<project>[^/]+)/'
    r'|(?:.*/)?\.acp/projects/(?P<acp>[^/]+)/)?'
    r'agent/design/mocks/(?P<folder>[^/]+)(?:/(?P<rest>.*))?$'
)


def mock_live_preview_url(rel_path: str) -> str | None:
    """The /preview URL for a file or folder inside a mock, or None.

    agent/design/mocks/<name>/           -> /preview/reflection/<name>/
    agent/design/mocks/<name>/index.html -> /preview/reflection/<name>/
    agent/design/mocks/<name>/a/b.html   -> /preview/reflection/<name>/a/b.html
    agent/design/mocks/README.md         -> /preview/reflection/README.md
    agent/projects/<p>/agent/design/mocks/<name>/... -> /preview/<p>/<name>/...
    Callers mark a folder with a trailing slash (its index is served).
    """
    m = MOCKS_PATH_RE.match((rel_path or "").lstrip("/"))
    if m is None:
        return None
    project = m.group("project") or m.group("acp") or "reflection"
    if m.group("rest") is None:
        # A file sitting directly in the mocks root, not inside a mock.
        return "/preview/" + quote(f"{project}/{m.group('folder')}")
    rest = m.group("rest")
    if rest == "index.html" or rest.strip("/") == "":
        rest = ""
    elif rest.endswith("/index.html"):
        rest = rest[: -len("index.html")]
    return "/preview/" + quote(f"{project}/{m.group('folder')}/{rest}")


def preview_url(rel_path: str, is_dir: bool) -> str | None:
    return mock_live_preview_url(rel_path.rstrip("/") + ("/" if is_dir else ""))
