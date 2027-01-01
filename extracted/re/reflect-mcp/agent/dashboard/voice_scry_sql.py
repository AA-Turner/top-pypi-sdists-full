# @scry.entry
# id: code.voice-scry-sql~e18fdb5b
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:overseer", "overseer",
#        "topic:scry", "scry", "topic:weblab", "weblab", "scry_sql",
#        "voice-scry-sql", "scope:dashboard", "dashboard"]
# summary: >
#   The /voice Overseer's scry_sql tool, offered only to users on the
#   weblab voice-scry-sql T1 (originator request 4964bcda, 2026-12-19).
#   TOOL is its registry entry, PROMPT the one prompt section that goes
#   with it, enabled(email) reads the user's treatment, and run(query)
#   answers it: one SELECT or WITH statement against scry's index
#   (.scry/data/project.db) opened read-only (mode=ro, query_only), at
#   most 20 rows and 1,500 characters back, stopped after 3 seconds. A
#   cut or a timeout is said in the result; a SQLite error comes back
#   as {error} for the Overseer to act on. Scry itself is not changed.
#   mode(root, email) gives the user's treatment: C, T1, or T2 (the
#   query tool of voice_query.py). Also: Overseer scry search, scry SQL in voice, voice scry tool,
#   read-only SQL, row cap, character cap, query timeout, progress
#   handler, find a doc by voice, where is the mock.
# rationale: >
#   The originator asked that the voice Overseer be able to find things
#   in scry on its own, tried as a weblab first rather than for every
#   call. The caps keep one answer short enough for a voice turn.
# applies: >
#   changing the Overseer's scry_sql tool, debugging a scry_sql answer,
#   changing the voice-scry-sql weblab, adding a voice tool behind a
#   weblab
# seeded_questions:
#   - "How does the voice Overseer search scry?"
#   - "voice scry_sql tool weblab T1"
#   - "What caps does the Overseer's scry_sql tool have?"
#   - "Why does the Overseer not have scry_sql on my call?"
# @scry.entry.end
"""The Overseer's read-only scry SQL tool, behind weblab voice-scry-sql."""
from __future__ import annotations

import json
import re
import sqlite3
import time
from pathlib import Path
from typing import Optional

FLAG = "voice-scry-sql"
ON = "T1"

MAX_ROWS = 20
MAX_CHARS = 1500
CELL_CHARS = 300
TIMEOUT_S = 3.0

TOOL: dict = {
    "name": "scry_sql",
    "description": (
        "Search scry, reflect's index of its documents, with one "
        "read-only SQLite SELECT. Use it to find a doc, mock, design, "
        "report or lesson by name or meaning (see the Scry search "
        "rule). At most 20 rows and 1,500 characters come back. "
        "Returns {rows, shown, more_rows, truncated, note}, or {error}."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": (
                    "One SELECT or WITH statement, with a LIMIT of 10 or "
                    "less. No other statement is run."
                ),
            }
        },
        "required": ["query"],
    },
    "runs_on": "server",
}

PROMPT = """\
Scry search rule: scry is reflect's index of its documents. To find a \
doc, mock, design, report or lesson by name or meaning ("where is the \
voice picker mock"), call scry_sql(query) with one read-only SELECT. \
Tables: scry__doc (id, kind, summary, current_path, weight); \
scry__doc_fts, full text over id, summary, applies and current_path; \
scry__doc_tag (doc_id, tag). kind is design, report, lesson, code, \
spec, pattern and so on. Example: SELECT d.id, d.summary FROM scry__doc \
d JOIN scry__doc_fts f ON f.id = d.id WHERE scry__doc_fts MATCH 'voice \
picker' ORDER BY d.weight DESC LIMIT 5. Use plain words in MATCH, no \
hyphens or punctuation. Say the scry ID of what you found and what it \
is, from the rows only. If a query returns an error, fix it once from \
the error. If it still fails, or the request needs judgement or more \
than finding a document, hand it to reflect with ask_reflect.\
"""

_FIRST_WORD = re.compile(r"^\s*(?:(?:--[^\n]*\n)|(?:/\*.*?\*/)|\s)*(\w+)",
                         re.DOTALL)


def mode(root: Path, email: Optional[str]) -> str:
    """This user's treatment of weblab voice-scry-sql: C (no scry tool),
    T1 (scry_sql, this module) or T2 (query, voice_query.py). The three
    are exclusive: a call gets one tool or none."""
    from agent.dashboard import weblab  # noqa: PLC0415
    try:
        t = weblab.treatment(root, email, FLAG)
    except Exception:  # noqa: BLE001 — a broken overrides file means off
        return "C"
    return t if t in (ON, "T2") else "C"


def norm_mode(value) -> str:
    """A treatment from a mode or the old bool: True is T1, T1 and T2
    are themselves, anything else is C."""
    if value is True:
        return ON
    return value if value in (ON, "T2") else "C"


def enabled(root: Path, email: Optional[str]) -> bool:
    """Whether this user gets the tool: weblab voice-scry-sql is T1."""
    return mode(root, email) == ON


def db_path(root: Path) -> Path:
    from agent.lib.scry_path import resolve_project_db  # noqa: PLC0415
    return resolve_project_db(root)


def connect_ro(path: Path) -> sqlite3.Connection:
    """The index, opened read-only: mode=ro, and query_only on top."""
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=1.0,
                           check_same_thread=False)
    conn.execute("PRAGMA query_only = ON")
    return conn


def refusal(query: str) -> Optional[str]:
    """Why a query is not run, or None when it may be."""
    if not isinstance(query, str) or not query.strip():
        return "No query was given. Pass one SELECT statement."
    m = _FIRST_WORD.match(query)
    word = (m.group(1) if m else "").upper()
    if word not in ("SELECT", "WITH"):
        return ("Only a single read-only SELECT or WITH statement is run; "
                f"this one starts with {word or 'nothing'}.")
    if ";" in query.strip().rstrip(";"):
        # sqlite3 runs one statement per execute and refuses a second;
        # this says so before trying.
        return "Only one statement is run. Remove everything after the first ';'."
    return None


def _cell(v):
    if isinstance(v, bytes):
        return f"<{len(v)} bytes>"
    if isinstance(v, str) and len(v) > CELL_CHARS:
        return v[:CELL_CHARS] + "..."
    return v


def run(query: str, path: Path, timeout_s: float = TIMEOUT_S) -> dict:
    """Answer one scry_sql call. Never raises."""
    why = refusal(query)
    if why:
        return {"error": why}
    if not path.exists():
        return {"error": "The scry index was not found on this box."}
    try:
        conn = connect_ro(path)
    except sqlite3.Error as exc:
        return {"error": f"The scry index could not be opened: {exc}"}
    deadline = time.monotonic() + timeout_s
    conn.set_progress_handler(lambda: int(time.monotonic() > deadline), 1000)
    try:
        cur = conn.execute(query.strip().rstrip(";"))
        cols = [d[0] for d in (cur.description or ())]
        fetched = cur.fetchmany(MAX_ROWS + 1)
    except sqlite3.OperationalError as exc:
        if time.monotonic() > deadline or "interrupt" in str(exc).lower():
            return {"error": f"The query took longer than {timeout_s:g} "
                             "seconds and was stopped. Narrow it, add a "
                             "LIMIT, or use scry__doc_fts MATCH."}
        return {"error": f"SQLite error: {exc}"}
    except sqlite3.Error as exc:
        return {"error": f"SQLite error: {exc}"}
    finally:
        conn.close()
    more_rows = len(fetched) > MAX_ROWS
    rows: list[dict] = []
    truncated = False
    size = 2
    for r in fetched[:MAX_ROWS]:
        row = {c: _cell(v) for c, v in zip(cols, r)}
        if any(isinstance(v, str) and v.endswith("...") and len(v) == CELL_CHARS + 3
               for v in row.values()):
            truncated = True
        add = len(json.dumps(row, ensure_ascii=False)) + 1
        if size + add > MAX_CHARS:
            truncated = True
            break
        rows.append(row)
        size += add
    notes = []
    if not fetched:
        notes.append("No rows matched.")
    if more_rows:
        notes.append(f"More than {MAX_ROWS} rows matched; only the first are shown.")
    if truncated:
        notes.append(f"The answer was cut to fit {MAX_CHARS} characters; "
                     f"{len(rows)} rows are shown. Select fewer columns or rows.")
    return {"rows": rows, "shown": len(rows), "more_rows": more_rows,
            "truncated": truncated, "note": " ".join(notes)}
