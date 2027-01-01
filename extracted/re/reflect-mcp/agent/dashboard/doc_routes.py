# @scry.entry
# id: code.doc-routes~ca1fbdf2
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:dashboard"
#   - "dashboard"
#   - "topic:doc-routes"
#   - "doc-routes"
#   - "scope:control-layer"
# summary: >
#   Path resolver + HTML enrichment for the reflect dashboard.
#   Style B: code spans and markdown link hrefs that contain resolvable file paths
#   become tappable inline links with a type icon and short title. Bare scry IDs
#   (kind.name~hash, optionally .md) in plain text, table cells, and <code> spans
#   are also linked to /scry/<id> via a third text-node pass. A reference into
#   an instance's history (agent/lib/histref.py: wake:, track:, question:,
#   commit:, scry id, track or report path) is drawn as a pill, muted when
#   this install does not have the thing, never a link that 404s. A link to
#   a qualified wake page (/w/<install-id>/<wake id>) is rewritten to the
#   bare page, or muted for another install.
#   Style C: a "Files mentioned" tile is appended to the body listing every resolved
#   path once (icon, title, type, muted path). /doc/<scry-id> reader uses
#   _scry_lookup_id and _scry_relations. Also: doc-routes, path resolver,
#   file link, inline link, files mentioned, enrich_md_html, files_mentioned_tile,
#   resolve_path, _resolve_bare_id, _BARE_SCRY_ID_RE, bare scry id link,
#   style B style C, dashboard enrichment, text-node pass, table cell scry link,
#   history pill, dr-hist, broken link, muted reference.
# rationale: >
#   Keeps all path-to-route mapping logic out of the 4000-line reflect_dashboard.py.
#   Also owns scry sqlite access for the /doc reader so the dashboard does not need
#   a direct sqlite dependency of its own.
# applies: >
#   adding path enrichment to dashboard routes, mapping a file path to a dashboard
#   URL, building the /doc/<scry-id> reader, extending doc-route type coverage
# seeded_questions:
#   - "How does the dashboard resolve file paths to routes?"
#   - "What is style B style C doc routes?"
#   - "doc_routes.py path resolver enrich_md_html"
#   - "How do I add a new path pattern to the dashboard link enricher?"
#   - "Why is a path or wake id drawn as a history pill?"
# @scry.entry.end
"""doc_routes.py — path resolver + HTML enrichment for the reflect dashboard.

Style B: code spans and markdown link hrefs that contain resolvable file paths
         become tappable inline links with a Lucide type icon and short title.
Style C: a "Files mentioned" tile is appended to the body listing each resolved
         path once (icon, title, type pill, muted path).

Imported by reflect_dashboard.py. Does NOT import reflect_dashboard to avoid
circular dependencies; has its own icon helper for the icons it uses.
"""
from __future__ import annotations

import html
import os
import re
import sqlite3
import threading
import time
from urllib.parse import unquote
from pathlib import Path

from agent.lib import doc_locate, histref, wake_ref
from agent.lib.scry_path import resolve_project_db as _resolve_project_db

# ---------------------------------------------------------------------------
# Common directories scanned when looking up a doc by ID on disk.
# Ordered from most-common to least-common for fast hits.
# ---------------------------------------------------------------------------
_SCAN_DIRS: tuple[str, ...] = (
    "agent/design",
    "agent/docs",
    "agent/specs",
    "agent/patterns",
    "agent/lessons",
    "agent/reports",
    "agent/runtime",
    "agent/dashboard",
)

# ---------------------------------------------------------------------------
# Lucide icon SVG paths (subset needed for doc-route links only).
# ---------------------------------------------------------------------------
_DR_ICON_PATHS: dict[str, str] = {
    # One icon per concept (agent/includes/dashboard-concept-icons.md).
    # Lucide "list": a track.
    "list": (
        '<path d="M3 12h.01"/><path d="M3 18h.01"/><path d="M3 6h.01"/>'
        '<path d="M8 12h13"/><path d="M8 18h13"/><path d="M8 6h13"/>'
    ),
    # Lucide "circle-help": a question.
    "circle-help": (
        '<circle cx="12" cy="12" r="10"/>'
        '<path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><path d="M12 17h.01"/>'
    ),
    # Lucide "git-commit-horizontal": a commit.
    "git-commit": (
        '<circle cx="12" cy="12" r="3"/><line x1="3" x2="9" y1="12" y2="12"/>'
        '<line x1="15" x2="21" y1="12" y2="12"/>'
    ),
    # Lucide "code": a link to a code file (see _link_icon).
    "code": (
        '<polyline points="16 18 22 12 16 6"/>'
        '<polyline points="8 6 2 12 8 18"/>'
    ),
    "file-text": (
        '<path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/>'
        '<polyline points="14 2 14 8 20 8"/>'
        '<line x1="16" y1="13" x2="8" y2="13"/>'
        '<line x1="16" y1="17" x2="8" y2="17"/>'
        '<line x1="10" y1="9" x2="8" y2="9"/>'
    ),
    "list-todo": (
        '<path d="M13 5h8"/><path d="M13 12h8"/><path d="M13 19h8"/>'
        '<path d="m3 17 2 2 4-4"/><rect x="3" y="4" width="6" height="6" rx="1"/>'
    ),
    "inbox": (
        '<polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/>'
        '<path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6'
        'l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>'
    ),
    "history": (
        '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/>'
        '<path d="M3 3v5h5"/><path d="M12 7v5l4 2"/>'
    ),
}


def _dr_icon(name: str, size: int = 13) -> str:
    path = _DR_ICON_PATHS.get(name, _DR_ICON_PATHS["file-text"])
    return (
        f'<svg class="i" width="{size}" height="{size}" viewBox="0 0 24 24" '
        f'fill="none" stroke="currentColor" stroke-width="2" '
        f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        f'{path}</svg>'
    )


# A file whose name ends in one of these is a code file, whatever its marker
# says.  Markdown, HTML mocks, JSON, YAML and TOML are not on the list.
_SOURCE_EXTS = frozenset({
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".sh", ".bash",
    ".zsh", ".rs", ".go", ".css", ".scss", ".sql", ".swift", ".kt", ".java",
    ".c", ".h", ".cpp", ".rb", ".php", ".cs", ".vue", ".svelte",
})


def _link_icon(kind: str, path: str) -> str:
    """The icon of a link to a file: "code" for a code file, else "file-text".

    A code file is one whose scry kind is code, or whose name has a source
    extension.
    """
    if kind == "code" or Path(path).suffix.lower() in _SOURCE_EXTS:
        return "code"
    return "file-text"


# ---------------------------------------------------------------------------
# Scry database access
# ---------------------------------------------------------------------------

def _scry_db(root: Path) -> Path:
    return _resolve_project_db(root)


# ---------------------------------------------------------------------------
# Marker reader — extracts simple scalar fields from a @scry.entry HTML
# comment block without requiring a full YAML parser.
# ---------------------------------------------------------------------------

# Matches the HTML-comment marker block in .md and .html files.
# Does NOT require @scry.entry.end so it works even when the read window is
# truncated before the closing tag (large markers with big summaries exceed 2 KB).
_MARKER_BLOCK_RE = re.compile(
    r'<!--\s*@scry\.entry\s*\n(.*?)(?:@scry\.entry\.end|$)',
    re.S,
)
# Matches the Python/shell `#` comment marker block (each line prefixed "# ").
# Used by .py and similar source files that carry @scry.entry.
_PY_MARKER_BLOCK_RE = re.compile(
    r'#\s*@scry\.entry\s*\n(.*?)(?:#\s*@scry\.entry\.end|$)',
    re.S,
)
# Matches simple scalar YAML fields: `key: value` (single-line, no block prefix).
_SCALAR_FIELD_RE = re.compile(r'^([a-zA-Z_]+):\s*([^\n>|{[]+)$', re.M)
# Strips leading `# ` or `#` from each line (for Python-style marker blocks).
_PY_COMMENT_STRIP_RE = re.compile(r'^#\s?', re.M)


def _read_marker_fields(text: str) -> dict[str, str]:
    """Extract simple scalar fields from a @scry.entry marker.

    Handles both HTML-comment format (<!--) used in .md/.html files and
    Python `#` comment format used in .py files.

    Returns a dict with keys like 'id', 'kind', 'status'.  Multi-line block
    scalars (summary with '>') are excluded — only single-line values captured.
    Returns {} when no marker is present.
    """
    m = _MARKER_BLOCK_RE.search(text)
    if m:
        block = m.group(1)
    else:
        m2 = _PY_MARKER_BLOCK_RE.search(text)
        if not m2:
            return {}
        # Strip leading `# ` from each line so the YAML field regex works.
        block = _PY_COMMENT_STRIP_RE.sub("", m2.group(1))
    result: dict[str, str] = {}
    for fm in _SCALAR_FIELD_RE.finditer(block):
        key = fm.group(1).strip()
        val = fm.group(2).strip()
        if key and val:
            result[key] = val
    return result


# ---------------------------------------------------------------------------
# Finding a doc's file by ID when the scry index does not have it.
#
# The index can lag behind the disk, so an ID it lacks may still name a real
# file ({scry_id}.md).  Looking for that file means walking agent/ (tens of
# thousands of folders).  One walk records every ID-named file, and its result
# is trusted for _ID_FILE_TTL seconds, so an ID that names no file costs a walk
# at most once in that time, however many pages name it and however often they
# are rendered.
# ---------------------------------------------------------------------------

# Seconds one walk's result is trusted.  A file created outside _SCAN_DIRS
# after a walk is found once this has passed.
_ID_FILE_TTL = 60.0
# Folders the walk does not enter: none of them holds docs, and node_modules
# under the linked projects is about half of the tree.
_ID_WALK_PRUNE = frozenset({"node_modules", ".git", ".venv", "__pycache__"})
_id_file_lock = threading.Lock()
# str(root) -> (time of the walk, {file name: path}).
_id_file_index: dict[str, tuple[float, dict[str, str]]] = {}
_clock = time.monotonic


def _walk_id_files(root: Path) -> dict[str, str]:
    """Walk root/agent, the doc folders of the code repo and
    ~/.acp/projects/*/agent once.

    Returns {file name: path} for every .md file with "~" in its name, which
    is every file that can be named after a scry ID.  A name found under root
    wins over the same name in the code repo, and that over an ACP project.
    """
    bases = [root / "agent"]
    bases.extend(other / "agent" / d for other in doc_locate.other_roots(root)
                 for d in doc_locate.DOC_DIRS)
    acp = Path.home() / ".acp" / "projects"
    try:
        if acp.is_dir():
            bases.extend(sorted(proj / "agent" for proj in acp.iterdir()))
    except OSError:
        pass
    found: dict[str, str] = {}
    for base in bases:
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if d not in _ID_WALK_PRUNE]
            for name in filenames:
                if "~" in name and name.endswith(".md") and name not in found:
                    path = os.path.join(dirpath, name)
                    if os.path.isfile(path):  # not a folder's broken link
                        found[name] = path
    return found


def _find_file_for_id(root: Path, scry_id: str) -> Path | None:
    """Find the .md file named {scry_id}.md under root or acp projects.

    Checks the common directories first: that is a handful of stat calls, so
    a file created there is found at once.  Then it asks the map built by
    _walk_id_files, walking the tree only when the map is older than
    _ID_FILE_TTL or names a file that has since gone.  Returns None when no
    such file is found, and for a string that cannot be a scry ID file name
    (a path, or a name with no "~").
    """
    if "/" in scry_id or os.sep in scry_id:
        return None
    fname = scry_id + ".md"
    # The root first, then the code root and the linked code repo, where
    # reflect's own docs live after the code split.
    for base in (root, *doc_locate.other_roots(root)):
        for rel in _SCAN_DIRS:
            p = base / rel / fname
            if p.is_file():
                return p
    if "~" not in scry_id:
        return None
    key = str(root)
    with _id_file_lock:
        entry = _id_file_index.get(key)
        if entry is not None:
            built_at, names = entry
            hit = names.get(fname)
            if hit is not None and os.path.isfile(hit):
                return Path(hit)
            # A miss in a fresh map is remembered.  A recorded file that has
            # gone means the map is wrong, so walk again whatever its age.
            if hit is None and _clock() - built_at < _ID_FILE_TTL:
                return None
        names = _walk_id_files(root)
        _id_file_index[key] = (_clock(), names)
        hit = names.get(fname)
        return Path(hit) if hit is not None else None


def _scry_lookup_path(root: Path, rel_path: str) -> dict | None:
    db = _scry_db(root)
    if not db.exists():
        return None
    try:
        with sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=1.0) as con:
            con.row_factory = sqlite3.Row
            row = con.execute(
                "SELECT id, kind, status, summary FROM scry__doc"
                " WHERE current_path = ? LIMIT 1",
                (rel_path,),
            ).fetchone()
            return dict(row) if row else None
    except Exception:
        return None


def _scry_lookup_id(root: Path, scry_id: str) -> dict | None:
    db = _scry_db(root)
    if db.exists():
        try:
            with sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=1.0) as con:
                con.row_factory = sqlite3.Row
                row = con.execute(
                    "SELECT id, kind, status, summary, current_path FROM scry__doc"
                    " WHERE id = ? LIMIT 1",
                    (scry_id,),
                ).fetchone()
                if row:
                    return dict(row)
        except Exception:
            pass
    # DB miss or stale — find the file on disk by its filename pattern.
    p = _find_file_for_id(root, scry_id)
    if p is None:
        return None
    try:
        rel = str(p.resolve().relative_to(root.resolve()))
    except ValueError:
        rel = doc_locate.rel_for(root, p) or str(p.resolve())
    fields = _read_marker_fields(p.read_text(errors="replace")[:8192])
    return {
        "id": scry_id,
        "kind": fields.get("kind", ""),
        "status": fields.get("status", ""),
        "summary": fields.get("summary", ""),
        "current_path": rel,
    }


def _scry_relations(root: Path, scry_id: str) -> list[dict]:
    db = _scry_db(root)
    if not db.exists():
        return []
    try:
        with sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=1.0) as con:
            con.row_factory = sqlite3.Row
            rows = con.execute(
                """SELECT r.predicate, r.from_id, r.to_id,
                          COALESCE(d1.kind,'') AS from_kind,
                          COALESCE(d2.kind,'') AS to_kind
                   FROM scry__rel r
                   LEFT JOIN scry__doc d1 ON d1.id = r.from_id
                   LEFT JOIN scry__doc d2 ON d2.id = r.to_id
                   WHERE r.from_id = ? OR r.to_id = ?
                   LIMIT 20""",
                (scry_id, scry_id),
            ).fetchall()
            return [dict(r) for r in rows]
    except Exception:
        return []


# ---------------------------------------------------------------------------
# Path resolver
# ---------------------------------------------------------------------------

_OPT_PROJ = r"(?:agent/projects/[^/]+/)?"
FOLLOWUP_PAT = re.compile(
    _OPT_PROJ
    + r"agent/runtime/tracks/([^/]+)/followup/"
    r"(?:blocked-on-trigger/|\.completed/)?([^/]+\.md)$"
)
INBOX_PAT = re.compile(
    _OPT_PROJ
    + r"agent/runtime/tracks/([^/]+)/inbox/(?:\.consumed/|\.read/)?([^/]+\.md)$"
)
REPORT_PAT = re.compile(
    _OPT_PROJ + r"agent/reports/([^/]+\.md)$"
)
# Per-track canonical report path (track-local-reports migration).
TRACK_REPORT_PAT = re.compile(
    _OPT_PROJ + r"agent/runtime/tracks/([^/]+)/reports/([^/]+\.md)$"
)
WAKE_PAT = re.compile(
    _OPT_PROJ + r"agent/runtime/wakes/([^/]+)/([^/]+)/"
)
CHARTER_PAT = re.compile(
    _OPT_PROJ + r"agent/runtime/tracks/([^/]+)/wake\.md$"
)
# A path written as an example, not as a file: <id>, *, ?, {slug}, [name],
# $VAR, or a segment that is only an ellipsis.
_PLACEHOLDER_RE = re.compile(r"[<>*?{}\[\]$\u2026]|(?:^|/)\.\.\.(?:/|$)")
_SCRY_DOC_KINDS = frozenset(
    {"design", "spec", "lesson", "research", "pattern", "code", "internal", "audit", "milestone"}
)


def _slug_title(s: str) -> str:
    s = re.sub(r"^\d{4}-\d\d-\d\dT\d\d-\d\d-\d\dZ-?", "", s)
    s = re.sub(r"~[0-9a-f]{6,12}$", "", s)
    s = s.replace("-", " ").replace("_", " ").strip()
    return (s[0].upper() + s[1:]) if s else s


def _scry_slug(scry_id: str) -> str:
    name = scry_id.split(".")[-1] if "." in scry_id else scry_id
    return _slug_title(name)


def _qe(s: str) -> str:
    return html.escape(s, quote=True)


def _normalize(raw: str, root: Path) -> str | None:
    s = raw.strip()
    if not s or len(s) > 400:
        return None
    root_str = str(root.resolve())
    if s.startswith("/mnt/ext/reflection/"):
        s = s[len("/mnt/ext/reflection/"):]
    elif s.startswith(root_str + "/"):
        s = s[len(root_str) + 1:]
    elif s.startswith("/agent/"):
        s = s[1:]
    elif s.startswith("/"):
        return None
    if ".." in s.split("/"):
        return None
    return s or None


def resolve_path(path_str: str, root: Path) -> dict | None:
    """Map a path string to a {url, icon, label, type, path} dict, or None.

    Takes plain text, not HTML, and returns plain text: whoever draws the
    url, label or path escapes it, once. A path with a placeholder or a
    wildcard names no file and resolves to nothing.
    """
    rel = _normalize(path_str, root)
    if rel is None:
        return None
    if "agent/secrets/" in rel:
        return None
    if _PLACEHOLDER_RE.search(rel):
        return None

    m = FOLLOWUP_PAT.match(rel)
    if m:
        track, name = m.group(1), m.group(2)
        return {"url": f"/f/{track}/{name}", "icon": "list-todo",
                "label": _slug_title(Path(name).stem), "type": "followup", "path": rel}

    m = INBOX_PAT.match(rel)
    if m and m.group(1) == "originator":
        name = m.group(2)
        return {"url": f"/m/{name}", "icon": "inbox",
                "label": _slug_title(Path(name).stem), "type": "message", "path": rel}

    m = REPORT_PAT.match(rel)
    if m:
        name = m.group(1)
        return {"url": f"/r/{name}", "icon": "file-text",
                "label": _slug_title(Path(name).stem), "type": "report", "path": rel}

    # Per-track canonical report path (track-local-reports migration).
    # Resolve using the filename only so old /r/<name> links continue to
    # work for files migrated from agent/reports/ to track-local paths.
    m = TRACK_REPORT_PAT.match(rel)
    if m:
        name = m.group(2)
        return {"url": f"/r/{name}", "icon": "file-text",
                "label": _slug_title(Path(name).stem), "type": "report", "path": rel}

    m = WAKE_PAT.match(rel)
    if m:
        track, wake = m.group(1), m.group(2)
        return {"url": f"/w/{track}/{wake}", "icon": "history",
                "label": wake, "type": "wake", "path": rel}

    m = CHARTER_PAT.match(rel)
    if m:
        track = m.group(1)
        return {"url": f"/t/{track}?tab=charter", "icon": "file-text",
                "label": f"{track} charter", "type": "charter", "path": rel}

    # A file the root no longer holds is looked up where it is now.
    base = root
    if not (root / rel).exists():
        found = doc_locate.locate(root, rel)
        if found is not None:
            base, rel = found.root, found.rel

    if not rel.endswith(".md"):
        # Non-markdown source files (.py, .ts, etc.) may have scry entries.
        # Check the DB; if found, resolve to /doc/<id>.  Otherwise skip.
        doc = _scry_lookup_path(root, rel)
        if doc and doc.get("kind") in _SCRY_DOC_KINDS:
            sid = doc["id"]
            return {"url": f"/doc/{sid}",
                    "icon": _link_icon(doc.get("kind", ""), rel),
                    "label": _scry_slug(sid), "type": doc.get("kind", "doc"), "path": rel}
        return None

    doc = _scry_lookup_path(root, rel)
    if doc and doc.get("kind") in _SCRY_DOC_KINDS:
        sid = doc["id"]
        return {"url": f"/doc/{sid}",
                "icon": _link_icon(doc.get("kind", ""), rel),
                "label": _scry_slug(sid), "type": doc.get("kind", "doc"), "path": rel}

    # DB miss or stale — read the @scry.entry marker from the file on disk.
    return _resolve_from_file(base, rel)


def _resolve_from_file(root: Path, rel: str) -> dict | None:
    """Resolve a .md path to a /doc/<id> route by reading its @scry.entry marker.

    Used when the scry DB is absent or stale.  Reads only the first 2 KB of
    the file so hot paths stay cheap.  Returns None if the file is missing, has
    no marker, or its kind is not in _SCRY_DOC_KINDS.
    """
    p = root / rel
    if not p.is_file():
        return None
    try:
        snippet = p.read_text(errors="replace")[:8192]
    except OSError:
        return None
    fields = _read_marker_fields(snippet)
    sid = fields.get("id", "").strip()
    if not sid:
        return None
    kind = fields.get("kind", "")
    if kind not in _SCRY_DOC_KINDS:
        return None
    return {
        "url": f"/doc/{sid}",
        "icon": _link_icon(kind, rel),
        "label": _scry_slug(sid),
        "type": kind,
        "path": rel,
    }


# ---------------------------------------------------------------------------
# HTML enrichment (style B + C)
# ---------------------------------------------------------------------------

_CODE_SPAN_RE = re.compile(r"<code>([^<]{5,300})</code>")
_ANCHOR_RE = re.compile(r"(<a\b[^>]*>.*?</a>)", re.S)
_LINK_HREF_RE = re.compile(
    r'(<a\b[^>]*?\bhref=")([^"#?][^"]*)("[^>]*>)(.*?)(</a>)', re.S
)
_HAS_SLASH = re.compile(r"^[^\s<>\"\']+/[^\s<>\"\']+$")
_IS_EXT = re.compile(r"^(?:https?://|//|mailto:|javascript:|data:)", re.I)
_IS_DASH = re.compile(r"^/(?!agent/)[a-z]")
# Bare scry ID: kind.name~hash (optional .md suffix).
# kind  = one or more lowercase letters  (design, spec, lesson, …)
# name  = starts with a letter or digit, may contain hyphens
# hash  = 6–12 lowercase hex characters  (standard mint produces 8)
_BARE_SCRY_ID_RE = re.compile(
    r"\b([a-z]+\.[a-z0-9][a-z0-9-]*~[0-9a-f]{6,12})(?:\.md)?\b"
)
# Splits rendered HTML into alternating text-node (even) and tag/block (odd)
# chunks so the bare-ID substitution never touches text inside <a>, <pre>,
# or any HTML tag.
_HTML_SPLIT_RE = re.compile(
    r'(<a\b[^>]*>.*?</a>|<pre\b[^>]*>.*?</pre>|<span class="dr-hist[^>]*>.*?</span>'
    r"|<[^>]+>)",
    re.S,
)


# A link to a file's own dashboard page, relative or on a dashboard host:
# /fs/<path>, /scry/<id> or /doc/<id>.
_FILE_PAGE_RE = re.compile(
    r"^(?:https?://[a-z0-9.-]+\.reflecttech\.ai)?/(fs|scry|doc)/([^?#]+)"
)


def _file_page_is_code(href: str, root: Path, cache: dict) -> bool:
    """True when href opens the dashboard page of a code file."""
    m = _FILE_PAGE_RE.match(href)
    if m is None:
        return False
    area, target = m.group(1), unquote(m.group(2))
    if area == "fs":
        return _link_icon("", target) == "code"
    if not _BARE_SCRY_ID_RE.fullmatch(target):
        return False
    if target.startswith("code."):  # the prefix is the kind: no lookup
        return True
    r = _resolve_bare_id(target, root, cache)
    return r is not None and r["icon"] == "code"


def _looks_like_path(s: str) -> bool:
    if not s or len(s) < 5 or len(s) > 300:
        return False
    if _IS_EXT.match(s) or _IS_DASH.match(s):
        return False
    return bool(_HAS_SLASH.match(s))


def _inline_link(r: dict) -> str:
    return (
        f'<a class="dr-link" href="{_qe(r["url"])}" title="{_qe(r["path"])}">'
        f'{_dr_icon(r["icon"])} {_qe(r["label"])}</a>'
    )


_HIST_ICONS = {"wake": "history", "track": "list", "question": "circle-help",
               "commit": "git-commit", "scry": "file-text"}
# A link to a doc by its scry id: /scry/<id> or /doc/<id>, relative or on a
# dashboard host.
_ID_PAGE_RE = re.compile(
    r"^(?:https?://[a-z0-9.-]+\.reflecttech\.ai)?/(?:scry|doc)/([^?#/]+)"
)


def _history_off(text: str, icon: str) -> str:
    """The muted pill of a thing this install does not have. ``text`` is HTML."""
    return (
        f'<span class="dr-hist dr-hist-off" title="{_qe(histref.TOOLTIP)}">'
        f'{_dr_icon(icon)} history: {text}</span>'
    )


def _path_icon(rel: str, root: Path) -> str:
    """The concept icon a path's link has, whether or not the file is here."""
    return (resolve_path(rel, root) or {}).get("icon", "file-text")


def _history_pill(
    ref: histref.Ref, resolver: histref.Resolver, root: Path, cache: dict
) -> tuple[str, dict | None]:
    """(pill HTML, entry for "Files mentioned" or None) for one reference."""
    name = histref.label(ref)
    icon = _path_icon(ref.value, root) if ref.kind == "path" else _HIST_ICONS[ref.kind]
    listed = None
    if ref.kind == "scry":
        listed = _resolve_bare_id(ref.value, root, cache)
        if listed is None and ref.value in histref.fresh_ids(root):
            # Written a moment ago: /scry/<id> finds it before the index does.
            return (
                f'<a class="dr-link dr-hist" href="/scry/{_qe(ref.value)}">'
                f'{_dr_icon(icon)} {_qe(_scry_slug(ref.value))}</a>'
            ), None
    else:
        found = resolver.look(ref)
        if found is None:
            return _history_off(_qe(name), icon), None
        if found.href is None:
            return (
                f'<span class="dr-hist" title="{_qe(found.note)}">'
                f'{_dr_icon(icon)} {_qe(name)}</span>'
            ), None
        if ref.kind == "path":
            listed = resolve_path(found.path, root) or {
                "url": found.href, "icon": icon, "label": found.path,
                "type": "file", "path": found.path,
            }
        else:
            return (
                f'<a class="dr-link dr-hist" href="{_qe(found.href)}">'
                f'{_dr_icon(icon)} {_qe(name)}</a>'
            ), None
    if listed is None:
        return _history_off(_qe(name), icon), None
    return (
        f'<a class="dr-link dr-hist" href="{_qe(listed["url"])}" '
        f'title="{_qe(listed["path"])}">'
        f'{_dr_icon(listed["icon"])} {_qe(listed["label"])}</a>'
    ), listed


# A wake page written with a qualified id: /w/<install>/<wake> or
# /w/<track>/<install>/<wake>.
_QUALIFIED_WAKE_RE = re.compile(
    rf"^/w/(?:[\w.-]+/)??(?P<ref>{wake_ref.INSTALL_PATTERN}/[\w.-]+)/?(?P<tail>[?#].*)?$")


def _history_link_is_gone(
    href: str, resolver: histref.Resolver, root: Path, cache: dict
) -> str | None:
    """The icon of a link into history this install does not have, else None."""
    m = _ID_PAGE_RE.match(href)
    if m:
        sid = unquote(m.group(1)).removesuffix(".md")
        if (_BARE_SCRY_ID_RE.fullmatch(sid)
                and sid.split(".")[0] in histref.DOC_KINDS
                and _resolve_bare_id(sid, root, cache) is None
                and sid not in histref.fresh_ids(root)):
            return "file-text"
        return None
    target = unquote(html.unescape(href)).split("#")[0].split("?")[0]
    rel = histref.normalize_path(target.removeprefix("/fs/"))
    if rel and resolver.look(histref.Ref("path", rel)) is None:
        return _path_icon(rel, root)
    return None


def _resolve_bare_id(
    scry_id: str, root: Path, cache: dict
) -> dict | None:
    """Resolve a bare scry ID to a {url, icon, label, type, path} dict.

    Uses *cache* (mutated in place) to avoid repeated DB hits for the same
    ID within a single page render.  Returns None when the ID does not
    resolve in either the scry DB or the on-disk filename fallback.
    """
    if scry_id in cache:
        return cache[scry_id]
    doc = _scry_lookup_id(root, scry_id)
    if doc is None:
        cache[scry_id] = None
        return None
    sid = doc.get("id") or scry_id
    kind = doc.get("kind", "")
    rel = doc.get("current_path") or sid  # use ID as path key when path unknown
    r: dict = {
        "url": f"/scry/{sid}",
        "icon": _link_icon(kind, rel),
        "label": _scry_slug(sid),
        "type": kind,
        "path": rel,
    }
    cache[scry_id] = r
    return r


def enrich_md_html(rendered_html: str, root: Path) -> tuple[str, list[dict]]:
    """Post-process MD-rendered HTML: add style-B inline links.

    Three passes:
      1. <code> spans: existing path-based logic (links paths with '/').
         A span that is already a link's text stays text: a link inside
         a link makes the browser close the author's link early.
      2. Existing <a href> enrichment for local paths.
      3. Plain-text + code-span-content pass: bare scry IDs in table
         cells, paragraphs, and <code> span contents (e.g.
         ``design.foo~abcd1234`` or ``spec.x~ab12cd34.md``).  Splits
         the HTML into text nodes and tag/block chunks so the
         substitution skips <a>…</a>, <pre>…</pre>, and all HTML tags,
         preventing double-linking and leaving pre-formatted blocks
         untouched.

    Returns (enriched_html, resolved_list) for use in the files-mentioned tile.
    """
    seen: dict[str, dict] = {}  # path → resolved dict, insertion order
    id_cache: dict[str, dict | None] = {}  # bare scry ID → route (one DB hit per ID)
    resolver = histref.Resolver(root)

    def _pill(ref: histref.Ref) -> str:
        out, listed = _history_pill(ref, resolver, root, id_cache)
        if listed is not None:
            seen.setdefault(listed["path"], listed)
        return out

    def _sub_code(m: re.Match) -> str:
        text = html.unescape(m.group(1))
        # A span that is one reference into history becomes its pill. A
        # fenced block is left to be copied, with no link that would 404.
        ref = histref.parse(m.group(1))
        if m.string.endswith("<pre>", 0, m.start()):
            if ref is not None and ref.kind == "path" and resolver.look(ref) is None:
                return m.group(0)
        elif ref is not None and (
                ref.kind != "scry" or ref.value.split(".")[0] in histref.DOC_KINDS):
            return _pill(ref)
        # Pass 1: existing path-based logic (requires '/' in text).
        # Bare scry IDs inside <code> spans are handled by Pass 3 (the
        # text-node pass), which correctly skips <pre> blocks and links
        # the content of <code> spans as text nodes.
        if not _looks_like_path(text):
            return m.group(0)
        r = resolve_path(text, root)
        if r is None:
            return m.group(0)
        if r["path"] not in seen:
            seen[r["path"]] = r
        return _inline_link(r)

    def _note_code(text: str) -> None:
        """List a path named in a link's text under 'Files mentioned'."""
        text = html.unescape(text)
        r = resolve_path(text, root) if _looks_like_path(text) else None
        if r is not None:
            seen.setdefault(r["path"], r)

    def _sub_link(m: re.Match) -> str:
        prefix, href, suffix, inner, close = m.groups()
        if 'class="dr-link' not in prefix + suffix:
            qualified = _QUALIFIED_WAKE_RE.match(href)
            if qualified:
                # This install's wake is linked by its bare page, which the
                # app can open in place; another's is history.
                found = resolver.look(histref.Ref("wake", qualified["ref"]))
                if found is None:
                    return _history_off(inner, "history")
                return f'{prefix}{found.href}{qualified["tail"] or ""}{suffix}{inner}{close}'
            gone = _history_link_is_gone(href, resolver, root, id_cache)
            if gone:
                return _history_off(inner, gone)
        else:
            return m.group(0)  # a link made above
        if not _looks_like_path(href):
            # A link to a code file's page keeps its href and text and gets
            # the code icon.  Skipped for a link pass 1 made, which carries
            # its own icon.
            if _file_page_is_code(href, root, id_cache):
                return f'{prefix}{href}{suffix}{_dr_icon("code")}&nbsp;{inner}{close}'
            return m.group(0)
        # The renderer percent-encodes <, {, [ and non-ASCII in an href.
        r = resolve_path(unquote(html.unescape(href)), root)
        if r is None:
            # Unresolvable local path — strip the anchor so no raw /agent/...
            # href survives into the rendered page.  External URLs that reached
            # this branch are unlikely (filtered by _IS_EXT earlier), but guard
            # by only stripping clearly-local hrefs.
            norm = href.lstrip("/")
            if norm.startswith("agent/") or norm.startswith("mnt/"):
                return inner  # visible text only, no anchor
            return m.group(0)
        if r["path"] not in seen:
            seen[r["path"]] = r
        return (
            f'{prefix}{_qe(r["url"])}{suffix}'
            f'<span class="dr-link-inner" title="{_qe(r["path"])}">'
            f'{_dr_icon(r["icon"])} {_qe(r["label"])}</span>{close}'
        )

    def _sub_text(text: str, in_code: bool) -> str:
        """Pills for the references in one text node.

        Inside a longer code span only a scry id this install has is
        linked: the rest is a command or an example, to be copied.
        """
        out: list[str] = []
        done = pos = 0
        while (m := histref.TOKEN_RE.search(text, pos)) is not None:
            got = histref.from_match(m)
            if got is None:
                pos = m.end()
                continue
            ref, end = got
            pos = end
            part_of_more = in_code or text[:m.start()].endswith("/")
            if ref.kind == "scry":
                r = _resolve_bare_id(ref.value, root, id_cache)
                if part_of_more:  # the doc link, when there is a doc
                    if r is None:
                        continue
                    seen.setdefault(r["path"], r)
                    new = _inline_link(r)
                elif r is None and ref.value.split(".")[0] not in histref.DOC_KINDS:
                    continue
                else:
                    new = _pill(ref)
            elif in_code:
                continue
            else:
                new = _pill(ref)
            out += [text[done:m.start()], new]
            done = end
        out.append(text[done:])
        return "".join(out)

    chunks = _ANCHOR_RE.split(rendered_html)
    for i, chunk in enumerate(chunks):
        if i % 2:  # the author's link
            for text in _CODE_SPAN_RE.findall(chunk):
                _note_code(text)
        else:
            chunks[i] = _CODE_SPAN_RE.sub(_sub_code, chunk)
    out = "".join(chunks)
    out = _LINK_HREF_RE.sub(_sub_link, out)

    # Pass 3: bare scry IDs in plain-text nodes.
    # Split the HTML into text nodes (even indices) and tag/block chunks
    # (odd indices) so the substitution never touches text inside <a>,
    # <pre>, or any HTML tag.
    parts = _HTML_SPLIT_RE.split(out)
    in_code = False
    for i, part in enumerate(parts):
        if i % 2:
            in_code = part.startswith("<code") or (in_code and part != "</code>")
        else:
            parts[i] = _sub_text(part, in_code)
    out = "".join(parts)

    return out, list(seen.values())


def files_mentioned_tile(resolved: list[dict]) -> str:
    """Style-C 'Files mentioned' tile HTML."""
    if not resolved:
        return ""
    items = ""
    for r in resolved:
        items += (
            f'<a class="dr-file plain" href="{_qe(r["url"])}">'
            f'<span class="dr-file-icon">{_dr_icon(r["icon"])}</span>'
            f'<span class="dr-file-body">'
            f'<span class="dr-file-title">{_qe(r["label"])}</span>'
            f'<span class="dr-file-meta">'
            f'<span class="pill" style="font-size:.7rem">{_qe(r.get("type",""))}</span>'
            f'<span class="muted" style="font-size:.75rem;overflow:hidden;'
            f'text-overflow:ellipsis;white-space:nowrap">{_qe(r["path"])}</span>'
            f'</span></span></a>'
        )
    return (
        f'<div class="card dr-files" style="margin-top:16px">'
        f'<div class="dr-files-hdr">Files mentioned</div>'
        f'{items}</div>'
    )
