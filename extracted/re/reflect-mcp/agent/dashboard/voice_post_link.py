# @scry.entry
# id: code.voice-post-link~07535a82
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:overseer", "overseer",
#        "topic:links", "links", "topic:transcript", "transcript",
#        "topic:scry", "scry", "post_link", "scope:dashboard", "dashboard"]
# summary: >
#   The Overseer's post_link tool (originator bug, voice call 2026-12-23:
#   "you should still be able to post links somehow"). The Overseer never
#   says or writes a link, so when it finds a document (find_document,
#   read, wake_brief, list_activity) it calls post_link with scry IDs, or
#   with paths for files that have no marker. Each becomes a link row under
#   its turn in the transcript: a scry ID is /scry/<id> exactly as minted,
#   a path with no marker is /fs/<path>, and the link text is the
#   document's short title, never the ID or the path (wake.md Entry 0021).
#   A path the Files page would not serve (a secret, a missing file) gets
#   no link: the same core_fs.resolve check find_document uses. The row is
#   written to the display record as role "links", one Markdown link per
#   line, so a reload redraws it and a second pane (weblab
#   voice-multi-pane) gets it from GET /voice/live. A call whose tools run
#   on the server has the row picked up by its page from a short pending
#   list (take_pending). Also: post link, voice links, link row,
#   TxLinks under Overseer, scry id to link, secret path refused,
#   voice_post_link.py, links role, display record links, Overseer
#   cannot say links.
# rationale: >
#   The Link rule forbids the Overseer to say or write a link, and the
#   transcript drew links only under reflect's replies, so a document the
#   Overseer found by itself had no way to reach the originator's screen
#   without a round trip through an ask to reflect.
# applies: >
#   changing post_link, debugging a link row that does not show or does
#   not survive a reload, adding a kind of link the Overseer may post,
#   changing which files voice may link
# seeded_questions:
#   - "How does the Overseer post a link without saying it?"
#   - "What does post_link refuse?"
#   - "Why is a links row missing after reload?"
#   - "post_link scry id /scry link title"
# depends_on:
#   - "code.voice-find-document~14efecbf"
#   - "code.voice-display-record~5e67fee1"
# @scry.entry.end
"""The Overseer's post_link tool: links under its turn, never said aloud."""
from __future__ import annotations

import re
import sqlite3
import threading
import time
from pathlib import Path
from typing import Optional
from urllib.parse import urlsplit

from agent.lib.dashboard_url import dashboard_host

MAX_LINKS = 8
# Seconds a links row is dated after the call, so a reload draws it under the answer.
LINK_TS_LEAD_S = 6.0
LABEL_CHARS = 110
# The host the dashboard is served on: a link to it is one of our own pages.
# Characters of host plus path a web link shows when it has no label.
WEB_TEXT_CHARS = 60

TOOL: dict = {
    "name": "post_link",
    "description": (
        "Put links to documents under your answer in the transcript, "
        "where the originator can tap them. Use it when you found "
        "something the originator may want to open (a document from "
        "find_document, a report, a design) and when the originator asks "
        "for a link. Pass each document's scry_id exactly as you got it; "
        "for a file with no scry_id pass its path. For a page on the web "
        "(a search result, a music or store page, a repository) pass its "
        "full http or https address, with a short label when you know the "
        "page's name. You never say, spell or write a link yourself: "
        "after the call say that you put the link under your answer. "
        "Returns {status: ok, posted: [{title}], "
        "refused: [{item, reason}], say} with up to eight links, or "
        "{status: none, refused}."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "links": {
                "type": "array",
                "items": {"type": "string",
                          "description": "One scry ID, path or web address."},
                "description": (
                    "Scry IDs (like design.name~1a2b3c4d), file paths, "
                    "or web addresses (https://...), one entry per "
                    "document or page."
                ),
            },
            "labels": {
                "type": "array",
                "items": {"type": "string",
                          "description": "The words one link shows."},
                "description": (
                    "Optional. For a web address, the words its link "
                    "shows (the page's name); same order as links, an "
                    "empty string for an entry that needs none."
                ),
            },
        },
        "required": ["links"],
    },
    "runs_on": "server",
}

_ID = re.compile(r"^[a-z][a-z0-9-]*\.[A-Za-z0-9_.-]+~[0-9a-f]{8}$")
_SAFE_PATH = re.compile(r"^[^\x00-\x1f]+$")


def _title(summary: str, fallback: str) -> str:
    from agent.dashboard.voice_find_doc import _title as first_sentence  # noqa: PLC0415
    t = first_sentence(summary or "")
    t = re.sub(r"[\[\]\n]+", " ", t).strip()
    if not t:
        t = fallback
    return t if len(t) <= LABEL_CHARS else t[:LABEL_CHARS - 3].rstrip() + "..."


def _split_item(raw) -> tuple[str, str]:
    """(text, label) from an item: a string, or {url|id|path, label}."""
    if isinstance(raw, dict):
        text = raw.get("url") or raw.get("link") or raw.get("id") or raw.get("path") or ""
        return str(text or ""), str(raw.get("label") or raw.get("title") or "")
    return str(raw or ""), ""


def _is_dashboard_host(host: str) -> bool:
    return (host or "").lower().rstrip(".") == dashboard_host()


def _item_of(raw: str) -> str:
    """An ID or a path from what the model passed: a dashboard path such
    as /scry/<id> or /fs/<path> (or a full URL on this dashboard's host)
    is reduced to the ID or the path. A URL on any other host is not
    touched here: web_url_of takes it."""
    s = str(raw or "").strip().strip("`'\"")
    m = re.match(r"^https?://([^/?#]+)", s, re.I)
    if m and _is_dashboard_host(m.group(1).split("@")[-1].split(":")[0]):
        s = re.sub(r"^https?://[^/]+", "", s, flags=re.I)
    if s.startswith("/scry/"):
        return s[len("/scry/"):].split("?", 1)[0].split("#", 1)[0]
    if s.startswith("/fs/"):
        return s[len("/fs/"):]
    return s


def web_url_of(raw: str) -> tuple[Optional[str], str]:
    """(url, reason). The URL when raw is an http or https address on a
    host other than the dashboard's; (None, reason) when it is a web
    address that cannot be posted; (None, "") when it is not a web
    address at all (an ID, a path, or a dashboard URL)."""
    s = str(raw or "").strip().strip("`'\"")
    m = re.match(r"^([A-Za-z][A-Za-z0-9+.-]*):", s)
    if m is None or re.match(r"^[A-Za-z]:[\\/]", s):
        return None, ""             # no scheme: an ID or a path
    scheme = m.group(1).lower()
    if scheme not in ("http", "https"):
        # a scry ID has no colon; any other scheme (javascript, data, file) is refused
        return None, "only http and https links can be posted"
    s = scheme + s[len(scheme):]    # http and https are written in lower case
    s = re.sub(r"[\x00-\x20\x7f]", lambda mm: "%%%02X" % ord(mm.group(0)), s)
    try:
        parts = urlsplit(s)
        host = (parts.hostname or "").lower()
        parts.port  # noqa: B018 — raises on a bad port
    except ValueError:
        return None, "that is not a web address"
    if not re.fullmatch(r"[a-z0-9]([a-z0-9.-]*[a-z0-9])?", host) or (
            "." not in host and host != "localhost"):
        return None, "that is not a web address"
    if parts.username or parts.password:
        return None, "web links with a login in them are not posted"
    if _is_dashboard_host(host):
        return None, ""
    # keep the row's [text](url) syntax whole
    url = s.replace("(", "%28").replace(")", "%29").replace("[", "%5B").replace("]", "%5D")
    return url, ""


def web_text(url: str, label: str = "") -> str:
    """The words a web link shows: the label if given, else the host plus
    a short path. Never a bare long URL, never more than WEB_TEXT_CHARS."""
    label = re.sub(r"\s+", " ", re.sub(r"[\[\]]+", " ", label or "")).strip()
    if label:
        return label if len(label) <= LABEL_CHARS else label[:LABEL_CHARS - 3].rstrip() + "..."
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    path = (parts.path or "").rstrip("/")
    text = host + path
    if len(text) > WEB_TEXT_CHARS:
        text = text[:WEB_TEXT_CHARS - 3].rstrip("/.") + "..."
    return text


def _connect(db: Path) -> Optional[sqlite3.Connection]:
    if not db or not Path(db).exists():
        return None
    try:
        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=1.0,
                               check_same_thread=False)
        conn.execute("PRAGMA query_only = ON")
        return conn
    except sqlite3.Error:
        return None


def resolve_one(conn: Optional[sqlite3.Connection], root: Path, raw) -> dict:
    """{href, title} for one item, or {reason}. A web link also carries
    external: True. Never raises."""
    from agent.dashboard.core import fs as core_fs  # noqa: PLC0415
    raw, label = _split_item(raw)
    url, why = web_url_of(raw)
    if why:
        return {"reason": why}
    if url:
        return {"href": url, "title": web_text(url, label), "external": True}
    item = _item_of(raw)
    if not item:
        return {"reason": "empty"}
    row = None
    if _ID.match(item):
        if conn is None:
            return {"reason": "the scry index was not found"}
        try:
            row = conn.execute(
                "SELECT id, summary, current_path FROM scry__doc WHERE id = ? "
                "AND missing_since IS NULL", (item,)).fetchone()
        except sqlite3.Error:
            return {"reason": "the scry index could not be read"}
        if row is None:
            return {"reason": "no document has that scry ID"}
        path = row[2]
        if not path or core_fs.resolve(root, path) is None:
            return {"reason": "the Files page does not serve that document"}
        return {"href": f"/scry/{row[0]}",
                "title": _title(row[1], Path(path).name)}
    if not _SAFE_PATH.match(item):
        return {"reason": "not a scry ID or a path"}
    hit = core_fs.resolve(root, item)
    if hit is None:  # a secret and a missing file get the same answer
        return {"reason": "the Files page does not serve that path"}
    rel = hit[1]
    if conn is not None and rel:
        try:
            row = conn.execute(
                "SELECT id, summary FROM scry__doc WHERE current_path = ? "
                "AND missing_since IS NULL LIMIT 1", (rel,)).fetchone()
        except sqlite3.Error:
            row = None
    if row is not None:
        return {"href": f"/scry/{row[0]}", "title": _title(row[1], Path(rel).name)}
    name = Path(rel).name if rel else "files"
    quoted = "/".join(_quote(p) for p in rel.split("/")) if rel else ""
    return {"href": f"/fs/{quoted}", "title": name}


def _quote(part: str) -> str:
    from urllib.parse import quote  # noqa: PLC0415
    return quote(part, safe="")


def rows_text(links: list[dict]) -> str:
    """The Markdown of a links row: one [title](href) per line."""
    return "\n".join(f"[{l['title']}]({l['href']})" for l in links)


_lock = threading.Lock()
_pending: dict[str, list[dict]] = {}
PENDING_MAX_AGE_S = 120.0


def _push_pending(ctrl: str, text: str, at: float) -> None:
    with _lock:
        rows = [r for r in _pending.get(ctrl, []) if at - r["ts"] < PENDING_MAX_AGE_S]
        rows.append({"text": text, "ts": at})
        _pending[ctrl] = rows


def take_pending(ctrl: str) -> list[dict]:
    """The link rows a server tool posted that the calling page has not
    drawn yet, oldest first; they are handed over once."""
    with _lock:
        rows = _pending.pop(ctrl, [])
    now = time.time()
    return [{"text": r["text"]} for r in rows if now - r["ts"] < PENDING_MAX_AGE_S]


def run(items, db: Path, root: Path, ctrl: str, *, conv: str = "",
        origin: str = "", pending: bool = False,
        folder: Optional[Path] = None, labels=None) -> dict:
    """Answer one post_link call. Writes the links row to ctrl's display
    record. ``pending`` also leaves it for the calling page (a call whose
    tools run on the server). ``origin`` is the page id of a page that
    runs the tool and draws the row itself. Never raises."""
    if isinstance(items, str):
        items = [items]
    if not isinstance(items, list):
        return {"error": "links must be a list of scry IDs, paths or web addresses"}
    labels = labels if isinstance(labels, list) else []
    paired = []
    for n, i in enumerate(items):
        if isinstance(i, str) and n < len(labels) and isinstance(labels[n], str):
            i = {"url": i, "label": labels[n]}
        paired.append(i)
    wanted = [i for i in paired if _split_item(i)[0].strip()][:MAX_LINKS]
    if not wanted:
        return {"status": "none", "refused": [],
                "say": "Pass the scry ID of each document, or the address of each web page, to link."}
    conn = _connect(db)
    posted: list[dict] = []
    refused: list[dict] = []
    try:
        for raw in wanted:
            one = resolve_one(conn, root, raw)
            if "href" not in one:
                refused.append({"item": _split_item(raw)[0][:80], "reason": one["reason"]})
            elif all(p["href"] != one["href"] for p in posted):
                posted.append(one)
    finally:
        if conn is not None:
            conn.close()
    if not posted:
        return {"status": "none", "refused": refused,
                "say": "None of those could be linked."}
    text = rows_text(posted)
    # The row sits under the Overseer's answer, which the record writes a
    # moment after this call: a reload sorts rows by time, so the links
    # carry a time just after that answer.
    at = time.time()
    if ctrl:
        from agent.dashboard import voice_display  # noqa: PLC0415
        voice_display.append(ctrl, [{
            "role": "links", "text": text, "ts": at + LINK_TS_LEAD_S,
            "conv": conv, "origin": origin}], folder)
        if pending:
            _push_pending(ctrl, text, at)
    out = {"status": "ok", "posted": [{"title": p["title"]} for p in posted],
           "refused": refused,
           "say": ("The link is under your answer. Say that you put it "
                   "there; never say the link or its address.")}
    if not pending:
        # A page that runs the tool draws this row itself and removes
        # the field before the Overseer sees the answer.
        out["row_text"] = text
    return out
