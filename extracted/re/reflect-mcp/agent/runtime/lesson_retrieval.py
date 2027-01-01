# <!-- @scry.entry
# id: code.lesson-retrieval~4744ca4a
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "topic:lesson-retrieval"
#   - "lesson-retrieval"
#   - "topic:briefing"
#   - "briefing"
#   - "topic:runtime"
#   - "runtime"
#   - "scope:substrate"
#   - "substrate"
# summary: >
#   Wake briefing lesson/pattern retrieval module. Queries scry's SQLite
#   FTS5 index for lessons and patterns matching subjects extracted from
#   active inbox and followup files; injects the top 5 matches into the
#   briefing footer before agent reasoning begins. Public API:
#   retrieve_for_messages(messages, project_root, track, planning_on):
#   planning pass on -> one search per stored planner phrase; off (or no
#   phrases) -> one search from the message's subject and summary with
#   digits, dates, IDs, hashes and UUIDs removed (clean_tokens). Every
#   query's all-word matches are merged before any two-word match; a
#   lesson matching one word only is never injected. Logs to
#   tracks/{track}/lessons-retrieval.log and lessons-retrieval.jsonl.
#   Fail-open: any exception returns "". Implements
#   design.automatic-lesson-retrieval~1bc34dea. Also: lesson_retrieval.py,
#   automatic lesson surfacing, wake briefing injection, scry FTS query,
#   knowledge retrieval, pattern surfacing, briefing footer lessons block,
#   query cleaner, lesson phrases, lesson-phrases.json, 2026 in query,
#   all-word match first, two-word pair query, no single-word fill, tiers.
# rationale: >
#   Two confirmed misses (week of 2026-11-29): a track created an account
#   under the originator's username in a live test; a modal system grew six
#   divergent implementations. Relevant lessons existed but were not
#   retrieved. This module closes that gap by wiring the knowledge graph
#   into every wake before reasoning starts.
# applies: >
#   modifying lesson retrieval logic, debugging briefing footer lessons,
#   reviewing lesson surfacing hit quality, changing scry FTS query,
#   understanding how lessons reach tracks at wake start
# seeded_questions:
#   - "How are lessons automatically surfaced at wake start?"
#   - "lesson_retrieval.py implementation"
#   - "How does briefing footer get relevant lessons?"
#   - "automatic lesson retrieval scry FTS"
#   - "retrieve() function lesson_retrieval"
# @scry.entry.end -->

"""Automatic lesson/pattern retrieval for wake briefings.

Queries the scry SQLite DB for lessons and patterns relevant to the
wake's current work context (derived from inbox and followup subjects),
returns a rendered text block or "" if nothing matches.

Design: design.automatic-lesson-retrieval~1bc34dea

INV-LR-FAIL-OPEN: Any exception → returns "". Never raises.
"""

import json
import re
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path

from agent.lib.scry_path import resolve_project_db

STOP_WORDS = frozenset({
    "the", "and", "for", "with", "that", "this", "from", "into",
    "your", "have", "been", "will", "when", "then", "also", "than",
    "its", "are", "was", "not", "but", "can", "how", "what", "which",
    "where", "their", "them", "they",
})

_MAX_RESULTS = 5
_MAX_TOKENS = 25
_SUMMARY_CHARS = 280
_BUDGET_CHARS = 2000


def _build_query(subjects: list[str]) -> str:
    """Extract tokens from subjects; return FTS5 OR query or ''."""
    tokens: list[str] = []
    seen: set[str] = set()
    for s in subjects:
        for tok in re.split(r"[\W_]+", s.lower()):
            if len(tok) >= 4 and tok not in STOP_WORDS and tok not in seen:
                tokens.append(tok)
                seen.add(tok)
            if len(tokens) >= _MAX_TOKENS:
                break
        if len(tokens) >= _MAX_TOKENS:
            break
    return " OR ".join(tokens)


def _query_scry(db_path: Path, fts_query: str) -> list[dict]:
    """Return up to 5 (id, kind, summary, current_path) dicts."""
    sql = """
        SELECT d.id, d.kind, d.summary, d.current_path
        FROM scry__doc_fts f
        JOIN scry__doc d ON d.id = f.id
        WHERE scry__doc_fts MATCH ?
          AND d.kind IN ('lesson', 'pattern')
        ORDER BY f.rank
        LIMIT 5
    """
    with sqlite3.connect(str(db_path), timeout=5.0) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(sql, (fts_query,)).fetchall()]


def _render(rows: list[dict]) -> str:
    """Format rows as a briefing section. Returns '' if nothing to show."""
    lines = ["## Relevant Lessons & Patterns"]
    total_chars = 0
    seen_ids: set[str] = set()
    for row in rows:
        rid = row["id"]
        if rid in seen_ids:
            continue
        seen_ids.add(rid)
        summary_head = (row["summary"] or "")[:_SUMMARY_CHARS].rstrip()
        path = row["current_path"] or ""
        entry = f"\n- **{rid}** ({row['kind']})\n  {path}\n  {summary_head}"
        if total_chars + len(entry) > _BUDGET_CHARS:
            break
        lines.append(entry)
        total_chars += len(entry)
    if len(lines) == 1:
        return ""  # only header; skip entirely
    return "\n".join(lines)


def _log(track: str, project_root: Path, n: int, query: str, ids: list[str]) -> None:
    """Append one tab-separated line to the per-track retrieval log."""
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    line = f"{ts}\t{n}\t{query}\t{' '.join(ids)}\n"
    log_path = (
        project_root / "agent" / "runtime" / "tracks" / track / "lessons-retrieval.log"
    )
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a") as f:
            f.write(line)
    except Exception:
        pass


def _log_health_error(project_root: Path, exc: Exception) -> None:
    """Append error to agent/runtime/health.log."""
    health_log = project_root / "agent" / "runtime" / "health.log"
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        health_log.parent.mkdir(parents=True, exist_ok=True)
        with health_log.open("a") as f:
            f.write(f"{ts} [lesson_retrieval] ERROR: {exc}\n")
    except Exception:
        pass


def retrieve(subjects: list[str], project_root: Path, track: str) -> str:
    """Main entry point. Returns rendered section or ''.

    INV-LR-FAIL-OPEN: Never raises; any exception returns "".
    Side effect: appends one line to the per-track retrieval log.
    """
    db_path = resolve_project_db(project_root)
    try:
        query = _build_query(subjects)
        if not query:
            _log(track, project_root, 0, "", [])
            return ""
        if not db_path.exists():
            return ""
        rows = _query_scry(db_path, query)
        rendered = _render(rows)
        ids = [r["id"] for r in rows]
        _log(track, project_root, len(rows), query, ids)
        return rendered
    except Exception as exc:
        _log_health_error(project_root, exc)
        return ""


# ---------------------------------------------------------------------------
# Per-message retrieval (originator request 603d7fb9, 2026-12-18)
# ---------------------------------------------------------------------------
#
# The query built by _build_query from inbox and followup subjects took
# every token of the filename stems, so 98% of queries contained "2026"
# and the top 5 were whatever mentioned dates most.  The originator's
# decision: "if planning pass on: planning owns finding lessons; if
# planning off: build the query only from the message's subject and
# summary. Drop digits and date fragments."
#
# - Planning on: the planning pass returns 3-5 lesson search phrases per
#   message; the dispatcher stores them by message stem in the holder's
#   state/lesson-phrases.json; one search per phrase.
# - Planning off, or a message with no stored phrases: one search built
#   from the message's subject and summary, cleaned by clean_tokens.
#
# Each retrieval appends one JSON line to
# tracks/<track>/lessons-retrieval.jsonl (wake id, path per message, the
# phrases or query, the injected ids).  lesson_retrieval_measure joins it
# to each wake's transcript to count injected lessons named later.

PATH_PLANNING = "planning"
PATH_CLEAN = "clean"

PHRASES_FILENAME = "lesson-phrases.json"
_PHRASES_LOCK_FILENAME = ".lesson-phrases.lock"
_PHRASES_KEEP = 300
_MIN_TOKEN_LEN = 3
_MAX_QUERY_TOKENS = 16
_PER_QUERY_LIMIT = 5

# Date fragments that carry no topic: month and weekday names and their
# short forms, and time-zone words.
DATE_WORDS = frozenset({
    "jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "sept",
    "oct", "nov", "dec", "january", "february", "march", "april", "june",
    "july", "august", "september", "october", "november", "december",
    "mon", "tue", "tues", "wed", "thu", "thur", "thurs", "fri", "sat",
    "sun", "monday", "tuesday", "wednesday", "thursday", "friday",
    "saturday", "sunday", "utc", "gmt", "today", "yesterday", "tomorrow",
})

# Words common in directives that match nearly every lesson.
CLEAN_STOP_WORDS = STOP_WORDS | frozenset({
    "a", "an", "of", "to", "in", "on", "at", "by", "or", "as", "is", "be",
    "it", "do", "if", "so", "no", "all", "any", "one", "two", "out", "per",
    "use", "via", "new", "now", "get", "set", "add", "make", "only", "each",
    "every", "should", "would", "could", "must", "need", "needs", "there",
    "these", "those", "some", "more", "most", "other", "after", "before",
    "about", "over", "under", "again", "still", "just", "like", "same",
    "does", "done", "doing", "were", "has", "had", "who", "why", "our",
    "you", "his", "her", "him", "she", "per", "etc", "amend", "request",
    "followup", "originator", "please",
    # Every candidate is a lesson or a pattern: these words rank nothing.
    "lesson", "lessons", "pattern", "patterns",
})

_UUID_RE = re.compile(
    r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I
)
# A scry id: kind.slug~hash.  The slug is dropped with it: it is an
# identifier, and the topic words it carries are elsewhere in the text.
_SCRY_ID_RE = re.compile(r"\b[a-z][\w-]*\.[\w.-]+~[0-9a-z]{4,}\b", re.I)
_HASH_SUFFIX_RE = re.compile(r"~[0-9a-z]+", re.I)
_HEX_RE = re.compile(r"^[0-9a-f]{7,}$")


def clean_tokens(text: str) -> list[str]:
    """Return the topic words of ``text``, in order, without repeats.

    Removed: UUIDs, scry ids, ``~hash`` suffixes, every token that holds
    a digit (dates, times, versions, counts, hashes like b7fb899f),
    hex-only tokens of 7+ characters, month and weekday names, time-zone
    words, stop words and tokens shorter than 3 characters.
    """
    if not text:
        return []
    s = _UUID_RE.sub(" ", text)
    s = _SCRY_ID_RE.sub(" ", s)
    s = _HASH_SUFFIX_RE.sub(" ", s)
    out: list[str] = []
    seen: set[str] = set()
    for tok in re.split(r"[\W_]+", s.lower()):
        if (
            len(tok) < _MIN_TOKEN_LEN
            or any(c.isdigit() for c in tok)
            or _HEX_RE.match(tok)
            or tok in DATE_WORDS
            or tok in CLEAN_STOP_WORDS
            or tok in seen
        ):
            continue
        seen.add(tok)
        out.append(tok)
    return out


def _fts_term(tok: str) -> str:
    """One FTS5 term: a prefix of the word's stem for longer words.

    The index has no stemmer, so "docking" would not find "docked".
    A plural or -ing/-ed ending is cut and the rest matched as a prefix.
    """
    stem = tok
    for suffix in ("ing", "ed", "es", "s"):
        if stem.endswith(suffix) and len(stem) - len(suffix) >= 4:
            if suffix == "s" and stem.endswith("ss"):
                break
            stem = stem[: -len(suffix)]
            break
    if len(stem) >= 4:
        return f'"{stem}"*'
    return f'"{tok}"'


def fts_or_query(tokens: list[str]) -> str:
    """FTS5 query matching any of ``tokens``."""
    toks = tokens[:_MAX_QUERY_TOKENS]
    return " OR ".join(_fts_term(t) for t in toks)


def clean_query(subject: str, summary: str) -> str:
    """The planning-off query: the message's subject and summary only."""
    return fts_or_query(clean_tokens(f"{subject or ''} {summary or ''}"))


def phrase_query(phrase: str) -> str:
    """The query for one planning-pass phrase (cleaned the same way)."""
    return fts_or_query(clean_tokens(phrase))


def normalize_phrases(raw: object) -> list[str]:
    """Return up to 5 non-empty phrase strings from a planner answer."""
    if not isinstance(raw, list):
        return []
    out: list[str] = []
    for p in raw:
        if isinstance(p, str):
            p = " ".join(p.split())[:120]
            if p and clean_tokens(p) and p not in out:
                out.append(p)
        if len(out) >= 5:
            break
    return out


# --- phrase store (written by the dispatcher, read by the briefing) -------

class _PhrasesLock:
    def __init__(self, state_dir: Path) -> None:
        self._path = state_dir / _PHRASES_LOCK_FILENAME
        self._fh = None

    def __enter__(self) -> "_PhrasesLock":
        import fcntl
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._fh = open(self._path, "a")
        fcntl.flock(self._fh.fileno(), fcntl.LOCK_EX)
        return self

    def __exit__(self, *exc: object) -> None:
        import fcntl
        try:
            fcntl.flock(self._fh.fileno(), fcntl.LOCK_UN)
        finally:
            self._fh.close()


def _read_phrases_file(path: Path) -> dict[str, list[str]]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {
        str(k): normalize_phrases(v) for k, v in data.items()
        if normalize_phrases(v)
    }


def store_phrases(state_dir: Path, phrases_by_stem: dict[str, list[str]]) -> None:
    """Merge ``{message stem: phrases}`` into the holder's phrase file.

    Unlike the plan file, the phrases are kept after a wake reads them:
    a followup can run for several wakes, and each one searches with the
    same phrases.  The file keeps the newest 300 stems.
    """
    clean = {
        str(k): normalize_phrases(v) for k, v in (phrases_by_stem or {}).items()
    }
    clean = {k: v for k, v in clean.items() if v}
    if not clean:
        return
    path = state_dir / PHRASES_FILENAME
    with _PhrasesLock(state_dir):
        data = _read_phrases_file(path)
        for k, v in clean.items():
            data.pop(k, None)
            data[k] = v
        if len(data) > _PHRASES_KEEP:
            data = dict(list(data.items())[-_PHRASES_KEEP:])
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
        tmp.replace(path)


def load_phrases(state_dir: Path) -> dict[str, list[str]]:
    """Return ``{message stem: phrases}`` for the holder, or {}."""
    return _read_phrases_file(state_dir / PHRASES_FILENAME)


# --- retrieval per message ---------------------------------------------------

@dataclass
class MessageContext:
    """One inbox message or followup the wake works on."""

    stem: str                      # the inbox message stem (msg_id)
    subject: str = ""
    summary: str = ""
    phrases: list[str] = field(default_factory=list)


def plan_queries(
    messages: list[MessageContext], planning_on: bool
) -> list[dict]:
    """Return one entry per message: its path and the queries it runs.

    ``path`` is "planning" when the planning pass is on and stored
    phrases exist for the message, otherwise "clean".
    """
    plans: list[dict] = []
    for m in messages:
        if planning_on and m.phrases:
            queries = [q for q in (phrase_query(p) for p in m.phrases) if q]
            if queries:
                plans.append({
                    "msg": m.stem, "path": PATH_PLANNING,
                    "phrases": list(m.phrases), "queries": queries,
                })
                continue
        q = clean_query(m.subject, m.summary)
        plans.append({
            "msg": m.stem, "path": PATH_CLEAN,
            "subject": m.subject, "summary": m.summary,
            "queries": [q] if q else [],
        })
    return plans


def _query_scry_n(db_path: Path, fts_query: str, limit: int) -> list[dict]:
    sql = """
        SELECT d.id, d.kind, d.summary, d.current_path
        FROM scry__doc_fts f
        JOIN scry__doc d ON d.id = f.id
        WHERE scry__doc_fts MATCH ?
          AND d.kind IN ('lesson', 'pattern')
        ORDER BY f.rank
        LIMIT ?
    """
    with sqlite3.connect(str(db_path), timeout=5.0) as conn:
        conn.row_factory = sqlite3.Row
        return [
            dict(r) for r in conn.execute(sql, (fts_query, limit)).fetchall()
        ]


TIER_ALL = "all"     # the lesson matches every word of the query
TIER_PAIR = "pair"   # it matches at least two of the query's words
_PAIR_MAX_TOKENS = 10


def and_query(or_query: str) -> str:
    """The FTS5 query matching every term of an OR query."""
    return or_query.replace(" OR ", " AND ")


def pair_query(or_query: str) -> str:
    """FTS5 query matching any two terms of an OR query, or "".

    "" when the query has fewer than three terms: with two, a pair is
    the all-word query; with one there is no pair. Only the first
    _PAIR_MAX_TOKENS terms are paired (45 pairs at most).
    """
    terms = [t for t in or_query.split(" OR ") if t][:_PAIR_MAX_TOKENS]
    if len(terms) < 3:
        return ""
    return " OR ".join(f"({a} AND {b})" for a, b in combinations(terms, 2))


def _query_tiers(db_path: Path, or_query: str) -> tuple[list[dict], list[dict]]:
    """(all-word rows, two-word rows) for one query, five rows at most.

    Request 603d7fb9: an injected lesson that matched every word was
    named later 10.3% of the time, one that matched any single word
    3.1%. So a lesson matching only one word of the query is never
    returned; fewer than five rows is the right answer then.
    """
    all_rows = _query_scry_n(db_path, and_query(or_query), _PER_QUERY_LIMIT)
    pairs: list[dict] = []
    pq = pair_query(or_query)
    room = _PER_QUERY_LIMIT - len(all_rows)
    if pq and room > 0:
        have = {r["id"] for r in all_rows}
        for r in _query_scry_n(db_path, pq, _PER_QUERY_LIMIT + len(all_rows)):
            if r["id"] not in have and len(pairs) < room:
                pairs.append(r)
                have.add(r["id"])
    return all_rows, pairs


def _query_phrase(db_path: Path, or_query: str) -> list[dict]:
    """Lessons matching every word of a phrase, then any two of its words.

    A phrase is a few words that belong together ("git worktree land");
    with OR alone one rare word decides the rank ("injection" finds an
    SSH injection pattern for "lesson injection audit").
    """
    all_rows, pairs = _query_tiers(db_path, or_query)
    return all_rows + pairs


def _merge_tiers(
    tiers: list[tuple[list[dict], list[dict]]], labels: list[str]
) -> list[dict]:
    """Every query's all-word rows (in turn) before any two-word row.

    Each taken row gets ``_source`` (its query's path label) and
    ``_tier`` (TIER_ALL or TIER_PAIR).
    """
    merged: list[dict] = []
    seen: set[str] = set()
    for tier_index, tier in ((0, TIER_ALL), (1, TIER_PAIR)):
        lists = [t[tier_index] for t in tiers]
        depth = max((len(r) for r in lists), default=0)
        for i in range(depth):
            for j, rows in enumerate(lists):
                if i < len(rows) and rows[i]["id"] not in seen:
                    seen.add(rows[i]["id"])
                    row = dict(rows[i])
                    row["_source"] = labels[j]
                    row["_tier"] = tier
                    merged.append(row)
                    if len(merged) >= _MAX_RESULTS:
                        return merged
    return merged


def _log_jsonl(project_root: Path, track: str, record: dict) -> None:
    path = (
        project_root / "agent" / "runtime" / "tracks" / track
        / "lessons-retrieval.jsonl"
    )
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception:
        pass


def retrieve_for_messages(
    messages: list[MessageContext],
    project_root: Path,
    track: str,
    planning_on: bool,
    wake_id: str = "",
    instance: int = 0,
) -> str:
    """Return the briefing's lessons section for ``messages``, or "".

    Runs every query of every message (see plan_queries). Every query's
    all-word matches come first, taken in turn (round robin) so each
    message and phrase gets a share of the top 5; then two-word matches
    the same way. A lesson matching one word only is never injected,
    so fewer than 5 may be shown. Logs one line to the tab-separated log and
    one to lessons-retrieval.jsonl.

    INV-LR-FAIL-OPEN: never raises; any exception returns "".
    """
    try:
        plans = plan_queries(messages, planning_on)
        all_queries = [q for p in plans for q in p["queries"]]
        db_path = resolve_project_db(project_root)
        tiers: list[tuple[list[dict], list[dict]]] = []
        labels: list[str] = []
        if all_queries and db_path.exists():
            for p in plans:
                for q in p["queries"]:
                    try:
                        # Both paths: all-word rows, then two-word rows;
                        # never a row matching one word only.
                        tiers.append(_query_tiers(db_path, q))
                        labels.append(p["path"])
                    except sqlite3.OperationalError as exc:
                        _log_health_error(project_root, exc)
        rows = _merge_tiers(tiers, labels)
        rendered = _render(rows)
        # Only what the briefing shows: _render stops at its size budget.
        ids = [r["id"] for r in rows if f"**{r['id']}**" in rendered]
        _log(track, project_root, len(ids), " | ".join(all_queries), ids)
        _log_jsonl(project_root, track, {
            "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "wake_id": wake_id,
            "track": track,
            "instance": instance,
            "planning_on": bool(planning_on),
            "messages": plans,
            "injected": ids,
            # Which path's query found each injected lesson.
            "sources": {
                r["id"]: r.get("_source", "") for r in rows if r["id"] in ids
            },
            # Whether each injected lesson matched every word of its
            # query ("all") or two of them ("pair").
            "tiers": {
                r["id"]: r.get("_tier", "") for r in rows if r["id"] in ids
            },
        })
        return rendered
    except Exception as exc:
        _log_health_error(project_root, exc)
        return ""
