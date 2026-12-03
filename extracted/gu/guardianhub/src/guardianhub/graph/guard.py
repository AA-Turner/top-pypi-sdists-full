"""
Read-only Cypher for agents (graph harness): an agent may ask the graph its own questions, but never change it and
never pull the whole graph back. readonly_cypher() returns the query to run, with a row limit, or raises.

Refused: any clause that writes (CREATE, MERGE, SET, DELETE, REMOVE, DROP, LOAD CSV, FOREACH ... ), procedure calls
other than a short read-only allow-list, multiple statements, and administration commands. Comments and string
literals are blanked before checking, so a keyword inside a string is not mistaken for a clause, and a clause hidden
in a comment is not missed.
"""
from __future__ import annotations

import re

MAX_ROWS = 200
_WRITE = re.compile(r"\b(CREATE|MERGE|SET|DELETE|DETACH|REMOVE|DROP|FOREACH|LOAD\s+CSV|ALTER|GRANT|DENY|REVOKE|"
                    r"START|STOP|TERMINATE|USE)\b", re.I)
_CALL = re.compile(r"\bCALL\s+([A-Za-z_][\w.]*)", re.I)
_SUBQUERY_CALL = re.compile(r"\bCALL\s*\{", re.I)
_ALLOWED_PROCS = {"db.labels", "db.relationshiptypes", "db.propertykeys", "db.schema.visualization",
                  "apoc.meta.schema", "apoc.path.subgraphnodes", "apoc.path.expandconfig"}
_ADMIN = re.compile(r"^\s*(SHOW|EXPLAIN\s+SHOW|:)", re.I)
_LIMIT = re.compile(r"\bLIMIT\s+(\d+)\s*$", re.I)


class ReadOnlyViolation(ValueError):
    pass


def _blank(query: str) -> str:
    """Strings and comments replaced by spaces (same length), so keywords inside them do not count."""
    out = re.sub(r"//[^\n]*", lambda m: " " * len(m.group()), query)
    out = re.sub(r"/\*.*?\*/", lambda m: " " * len(m.group()), out, flags=re.S)
    return re.sub(r"'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\"|`[^`]*`", lambda m: " " * len(m.group()), out)


def readonly_cypher(query: str, max_rows: int = MAX_ROWS) -> str:
    """The query to run (with LIMIT <= max_rows), or ReadOnlyViolation saying why not."""
    text = (query or "").strip().rstrip(";").strip()
    if not text:
        raise ReadOnlyViolation("empty query")
    code = _blank(text)
    if ";" in code:
        raise ReadOnlyViolation("one statement at a time")
    if _ADMIN.match(code):
        raise ReadOnlyViolation("administration commands are not allowed")
    m = _WRITE.search(code)
    if m:
        raise ReadOnlyViolation(f"'{m.group(1).upper()}' changes the graph; only reads are allowed")
    if _SUBQUERY_CALL.search(code):
        raise ReadOnlyViolation("CALL { } subqueries are not allowed")
    for proc in _CALL.findall(code):
        if proc.lower() not in _ALLOWED_PROCS:
            raise ReadOnlyViolation(f"procedure {proc} is not allowed")
    if not re.search(r"\bRETURN\b", code, re.I):
        raise ReadOnlyViolation("a read must RETURN something")
    lim = _LIMIT.search(code)
    if lim:
        if int(lim.group(1)) > max_rows:
            text = text[:lim.start(1)] + str(max_rows) + text[lim.end(1):]
        return text
    return f"{text} LIMIT {max_rows}"
