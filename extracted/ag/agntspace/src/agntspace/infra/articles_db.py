"""Separate SQLite file for wiki article metadata (SQL-primary storage, Phase 3).

Phase 3 of the SQL-primary storage restructure (see
``tasks/plan-sql-primary-storage.md``). Wiki articles are markdown files under
``agntspace-knowledge/{kb}/wiki/...``; this substrate mirrors their METADATA +
backlinks into queryable tables so the wiki API stops paying the per-click O(N)
file walk (the documented 2.7–4.8 s hotspot on a 1700-article vault) for
backlinks, lists, and taxonomy.

Two tables live here (a third, ``taxonomy_nodes``, lands in the read-flip slice):

    articles       -- one row per wiki article (typed columns + body + lossless data)
    article_links  -- [[wikilink]] edges (backlinks become an index lookup)

Why a separate ``articles.db`` file (per the DB-split convention — same as
``graph.db`` / ``vault_search.db``): sibling SQLite files have INDEPENDENT
writer locks, so a heavy KB compile holding ``agntspace.db`` can't starve
article reads. The DB-placement decision (dedicated file vs agntspace.db vs
vault_search.db) is recorded in ``tasks/decisions.md`` (2026-06-21, Phase 3).

DESIGN — "document + extracted columns" (identical to ``graph_db.py``): each
row carries the FULL frontmatter dict verbatim in a lossless ``data`` TEXT
column (no field ever dropped; a future frontmatter field lands in ``data``
without an ALTER) PLUS typed columns extracted for the query-load-bearing
fields (kb, entity_type, provenance, status, taxonomy_path, languages). The
markdown body lives in its own ``body`` column. Reconstructing the original
article is lossless because ``data`` + ``body`` hold the source.

PHASE STATUS (this module = Phase 3, slice 3.1 — additive, zero behavior change):
  * ``init_articles_schema`` + ``backfill_articles_to_sqlite`` ship here.
  * Backfill is TRUNCATE-then-load: MATERIALIZES the current wiki markdown into
    SQLite. Idempotent, converges to (SQLite == files). Correct while the
    markdown files are still the source of truth (dual-write soak before reads
    flip).
  * NOT in this slice: dual-write from the article write sites
    (create/update/rename/delete — slice 3.2), the read-flip behind
    ``[storage] articles_backend`` + the ``taxonomy_nodes`` table (slice 3.3),
    and ``export_to_markdown`` + retirement (slice 3.4). See the plan doc.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import TYPE_CHECKING

import aiosqlite

from agntspace.infra.database import resilient_connect
from agntspace.text.excerpt import article_excerpt

if TYPE_CHECKING:
    from agntspace.vault.reader import VaultReader

log = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Schema
# ─────────────────────────────────────────────────────────────────────────────

SCHEMA_DDL: tuple[str, ...] = (  # arch:deterministic
    # ``path`` (the logical ``knowledge/{kb}/wiki/...`` path) is the PRIMARY KEY,
    # NOT ``slug`` — slugs are NOT globally unique (a kebab-of-title repeats
    # across KBs / taxonomy nodes: ~7% of a real vault). With slug as PK,
    # ``INSERT OR REPLACE`` silently collapsed every duplicate-slug article to one
    # row, so the read-flip undercounted vs the file path (which lists each file).
    # ``path`` is unique per file → one row per article → counts match. ``slug``
    # stays an indexed non-unique column for the slug-keyed lookups (backlinks).
    """
    CREATE TABLE IF NOT EXISTS articles (
        slug             TEXT NOT NULL DEFAULT '',
        kb               TEXT NOT NULL DEFAULT '',
        title            TEXT NOT NULL DEFAULT '',
        entity_type      TEXT NOT NULL DEFAULT '',
        provenance       TEXT NOT NULL DEFAULT '',
        status           TEXT NOT NULL DEFAULT '',
        category         TEXT NOT NULL DEFAULT '',
        taxonomy_path    TEXT NOT NULL DEFAULT '',
        content_language TEXT NOT NULL DEFAULT '',
        output_language  TEXT NOT NULL DEFAULT '',
        language_policy  TEXT NOT NULL DEFAULT '',
        path             TEXT NOT NULL DEFAULT '',
        created_at       TEXT NOT NULL DEFAULT '',
        updated_at       TEXT NOT NULL DEFAULT '',
        mtime            REAL NOT NULL DEFAULT 0.0,
        body             TEXT NOT NULL DEFAULT '',
        data             TEXT NOT NULL,
        PRIMARY KEY (path)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_articles_slug ON articles(slug)",
    "CREATE INDEX IF NOT EXISTS idx_articles_kb ON articles(kb)",
    "CREATE INDEX IF NOT EXISTS idx_articles_taxonomy ON articles(taxonomy_path)",
    "CREATE INDEX IF NOT EXISTS idx_articles_entity_type ON articles(entity_type)",
    "CREATE INDEX IF NOT EXISTS idx_articles_status ON articles(status)",
    "CREATE INDEX IF NOT EXISTS idx_articles_provenance ON articles(provenance)",
    # [[wikilink]] edges keyed by SOURCE PATH (not slug — slugs aren't unique, so
    # two same-slug source articles linking the same target would collapse to one
    # edge, undercounting backlinks vs the file path which dedups by source_path).
    # ``target_key`` is the normalized (kebab-lower) link target so a slug-form
    # and a title-form of the same target collide to one key — backlinks(article)
    # = join article_links(target_key IN {normalize(slug), normalize(title)}) to
    # the source article via path, deduped by source_path.
    """
    CREATE TABLE IF NOT EXISTS article_links (
        source_path  TEXT NOT NULL,
        target_key   TEXT NOT NULL,
        snippet      TEXT NOT NULL DEFAULT '',
        PRIMARY KEY (source_path, target_key)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_article_links_target ON article_links(target_key)",
    # Taxonomy tree flattened into rows (slice 3.3). Source = the taxonomy YAML
    # tree (kb/taxonomy.py); validated paths only. Powers the taxonomy endpoints'
    # node list + per-path article counts as a join instead of a YAML re-parse.
    """
    CREATE TABLE IF NOT EXISTS taxonomy_nodes (
        path         TEXT PRIMARY KEY,
        level        INTEGER NOT NULL DEFAULT 0,
        parent_path  TEXT NOT NULL DEFAULT '',
        label        TEXT NOT NULL DEFAULT ''
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_taxonomy_parent ON taxonomy_nodes(parent_path)",
    """
    CREATE TABLE IF NOT EXISTS articles_meta (
        key   TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """,
)


# ─────────────────────────────────────────────────────────────────────────────
# Connection factories (mirror infra/graph_db.py PRAGMA discipline)
# ─────────────────────────────────────────────────────────────────────────────


async def get_articles_db(articles_path: Path) -> aiosqlite.Connection:
    """Open articles.db with the standard PRAGMA discipline (mirrors
    get_graph_db): WAL + busy_timeout=30000 + synchronous=NORMAL +
    wal_autocheckpoint=200, with a one-time TRUNCATE checkpoint at open."""
    articles_path.parent.mkdir(parents=True, exist_ok=True)
    # resilient_connect (2026-07-14): rollback-on-failed-statement guard —
    # see ResilientConnection in infra/database.py (wedge incident).
    db = await resilient_connect(articles_path)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA busy_timeout=30000")
    await db.execute("PRAGMA synchronous=NORMAL")
    await db.execute("PRAGMA wal_autocheckpoint=200")
    try:
        await db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    except Exception:
        log.debug("articles.db wal_checkpoint failed (non-fatal)", exc_info=True)
    await db.commit()
    return db


async def get_articles_db_read(articles_path: Path) -> aiosqlite.Connection:
    """Open a READ-ONLY aiosqlite connection on articles.db (for the wiki read
    paths once reads flip in slice 3.3). Harmless to ship now — no readers yet."""
    articles_path.parent.mkdir(parents=True, exist_ok=True)
    db = await resilient_connect(f"file:{articles_path}?mode=ro", uri=True)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA busy_timeout=30000")
    return db


# Bump when the articles/article_links/taxonomy_nodes shape changes. The
# substrate is a rebuildable projection (boot TRUNCATE-then-load), so a version
# bump just DROPs the stale data tables and recreates them — the next backfill
# repopulates from the markdown source of truth. No data loss.
#   v1: initial (slug PK)
#   v2: articles PK = path (slug was not globally unique → undercount)
#   v3: article_links keyed by source_path (was source_slug → backlink undercount
#       when two same-slug articles link the same target)
SCHEMA_VERSION = 3


async def _read_schema_version(db: aiosqlite.Connection) -> int:
    try:
        cur = await db.execute(
            "SELECT value FROM articles_meta WHERE key = 'schema_version'"
        )
        row = await cur.fetchone()
        await cur.close()
        return int(row[0]) if row and row[0] is not None else 0
    except Exception:
        return 0  # articles_meta absent (fresh db) or unreadable → pre-versioning


async def init_articles_schema(db: aiosqlite.Connection) -> None:
    """Create the articles.db tables + indexes (idempotent). On a stale schema
    version, DROP + recreate the data tables first — safe because the substrate
    is a rebuildable projection of the markdown source."""
    if await _read_schema_version(db) < SCHEMA_VERSION:
        for tbl in ("articles", "article_links", "taxonomy_nodes"):
            await db.execute(f"DROP TABLE IF EXISTS {tbl}")
        await db.commit()
    for stmt in SCHEMA_DDL:
        await db.execute(stmt)
    await db.execute(
        "INSERT OR REPLACE INTO articles_meta(key, value) VALUES ('schema_version', ?)",
        (str(SCHEMA_VERSION),),
    )
    await db.commit()


# ─────────────────────────────────────────────────────────────────────────────
# Pure row builders + the wikilink parser
# ─────────────────────────────────────────────────────────────────────────────

_WIKILINK_RE = re.compile(r"\[\[([^\]]+)\]\]")


def normalize_link_key(text: str) -> str:
    """Kebab-lower normalization shared by link-target storage AND the
    backlinks query. ``"Foo Bar"`` / ``"foo-bar"`` / ``"foo_bar"`` → ``"foo-bar"``.
    ASCII-folded so non-Latin titles still produce a stable key (empty when the
    text has no ASCII alphanumerics — caller skips those)."""
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")


def stem_to_slug(stem: str) -> str:
    """Filename-stem → slug fallback when frontmatter has no ``slug`` (matches
    the kb service's kebab convention)."""
    return normalize_link_key(stem)


def parse_wikilinks(body: str) -> list[tuple[str, str]]:
    """Extract ``[[wikilink]]`` targets from an article body as
    ``(target_key, snippet)`` pairs, deduped by key (first occurrence wins).
    A ``[[slug|Alias]]`` link uses the slug (left of ``|``) as the target."""
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    for m in _WIKILINK_RE.finditer(body or ""):
        target = m.group(1).split("|")[0].strip()
        key = normalize_link_key(target)
        if not key or key in seen:
            continue
        seen.add(key)
        start = max(0, m.start() - 80)
        end = min(len(body), m.end() + 80)
        snippet = " ".join(body[start:end].split())
        out.append((key, snippet))
    return out


def _encodable(text: str) -> str:
    """``text`` with anything SQLite cannot store removed.

    Lone surrogates are the case that matters. A markdown file with malformed
    frontmatter degrades to a read that can carry unpaired surrogate
    codepoints; ``str`` holds them happily and ``.encode("utf-8")`` refuses,
    so the failure surfaces deep inside the driver as
    ``UnicodeEncodeError: surrogates not allowed`` — killing the *executemany*
    batch, not the row.

    Measured on the live vault: ONE article (a malformed-frontmatter page)
    aborted the entire 3391-article backfill. It failed at DEBUG level, so
    articles.db silently froze at whatever the last good run wrote while
    ``/api/wiki/articles`` — read-flipped to sqlite — kept serving it.

    This is the SECOND time one row has taken down the whole backfill: the
    ``default=str`` note below records the first (YAML dates). Hence a
    boundary sanitizer rather than a third per-type patch.
    """
    try:
        text.encode("utf-8")
        return text
    except UnicodeEncodeError:
        # surrogatepass → decode drops them: keeps every legible character and
        # loses only what could never have been stored.
        return text.encode("utf-8", "replace").decode("utf-8", "replace")


def _article_row(art: dict) -> tuple:
    """Extract the indexed columns + body + lossless ``data`` for one article.

    ``art`` is the loader's parsed dict (frontmatter under ``data``, plus the
    extracted fields). Column order matches INSERT_ARTICLE_SQL. Defensive
    ``.get()`` defaults — a sparse frontmatter still produces a valid row.

    Every string cell passes through :func:`_encodable`: a row that cannot be
    stored must degrade to a readable one, never abort its batch.
    """
    data = art.get("data")
    if not isinstance(data, dict):
        data = {}
    try:
        mtime = float(art.get("mtime") or 0.0)
    except (TypeError, ValueError):
        mtime = 0.0
    return (
        _encodable(str(art.get("slug") or "")),
        _encodable(str(art.get("kb") or "")),
        _encodable(str(art.get("title") or "")),
        _encodable(str(art.get("entity_type") or "")),
        _encodable(str(art.get("provenance") or "")),
        _encodable(str(art.get("status") or "")),
        _encodable(str(art.get("category") or "")),
        _encodable(str(art.get("taxonomy_path") or "")),
        _encodable(str(art.get("content_language") or "")),
        _encodable(str(art.get("output_language") or "")),
        _encodable(str(art.get("language_policy") or "")),
        _encodable(str(art.get("path") or "")),
        _encodable(str(art.get("created_at") or "")),
        _encodable(str(art.get("updated_at") or "")),
        mtime,
        _encodable(str(art.get("body") or "")),
        # default=str so YAML date/datetime frontmatter values (every article
        # carries `date:` per Rule 4) serialize as ISO strings instead of
        # raising "Object of type date is not JSON serializable" — which rolled
        # back the WHOLE backfill, leaving articles.db empty and every read-flip
        # silently serving nothing once opted into sqlite. Round-trip faithful:
        # the string re-parses to a date on export via the frontmatter lib.
        _encodable(json.dumps(data, separators=(",", ":"), ensure_ascii=False, default=str)),
    )


INSERT_ARTICLE_SQL = (
    "INSERT OR REPLACE INTO articles ("
    "slug, kb, title, entity_type, provenance, status, category, taxonomy_path, "
    "content_language, output_language, language_policy, path, created_at, "
    "updated_at, mtime, body, data) "
    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
)
INSERT_LINK_SQL = (
    "INSERT OR IGNORE INTO article_links (source_path, target_key, snippet) "
    "VALUES (?, ?, ?)"
)


def build_article_rows(articles: list[dict] | None) -> tuple[list[tuple], list[tuple], int]:
    """Build ``(article_rows, link_rows, skipped)`` for bulk insert.

    Each article dict's ``links`` (a list of ``(target_key, snippet)``) becomes
    ``article_links`` rows. Articles without a non-empty ``slug`` are skipped
    (counted) — a slug is the primary key.
    """
    article_rows: list[tuple] = []
    link_rows: list[tuple] = []
    skipped = 0
    for art in articles or []:
        # ``path`` is the PRIMARY KEY now — skip rows without one (a slug alone
        # can't address a row). parse_article always sets both; this guards the
        # rare malformed/synthetic dict.
        if not isinstance(art, dict) or not str(art.get("path") or "").strip():
            skipped += 1
            continue
        path = str(art["path"])  # link SOURCE = path (the PK), not slug
        article_rows.append(_article_row(art))
        seen: set[str] = set()
        for target_key, snippet in art.get("links") or []:
            if not target_key or target_key in seen:
                continue
            seen.add(target_key)
            link_rows.append((path, target_key, snippet or ""))
    return article_rows, link_rows, skipped


# ─────────────────────────────────────────────────────────────────────────────
# Backfill — materialize the markdown source of truth into SQLite
# ─────────────────────────────────────────────────────────────────────────────


async def backfill_articles_to_sqlite(
    db: aiosqlite.Connection,
    *,
    articles: list[dict] | None,
    batch_size: int = 1000,
) -> dict:
    """Materialize parsed wiki articles into articles.db.

    TRUNCATE-then-load: clears ``articles`` + ``article_links`` then bulk-inserts
    from the parsed list. Idempotent — re-running converges to (SQLite ==
    files), the correct semantic while markdown is still the source of truth
    (slice 3.1 dual-write soak). Atomic: one transaction, so a crash mid-load
    leaves the prior state intact.

    Pure over parsed data — the caller (``load_articles_from_vault``) walks the
    wiki files and passes the parsed structures. Returns
    ``{articles_loaded, links_loaded, articles_skipped}``.
    """
    report = {"articles_loaded": 0, "links_loaded": 0, "articles_skipped": 0}

    article_rows, link_rows, report["articles_skipped"] = build_article_rows(articles)

    await db.execute("BEGIN")
    try:
        await db.execute("DELETE FROM article_links")
        await db.execute("DELETE FROM articles")
        for i in range(0, len(article_rows), batch_size):
            await db.executemany(INSERT_ARTICLE_SQL, article_rows[i : i + batch_size])
        report["articles_loaded"] = len(article_rows)
        for i in range(0, len(link_rows), batch_size):
            await db.executemany(INSERT_LINK_SQL, link_rows[i : i + batch_size])
        report["links_loaded"] = len(link_rows)
        await db.commit()
    except Exception:
        await db.rollback()
        log.exception("articles backfill failed; rolled back, prior state intact")
        raise

    return report


# ─────────────────────────────────────────────────────────────────────────────
# Taxonomy nodes (slice 3.3) + the SQL read path
# ─────────────────────────────────────────────────────────────────────────────


def _taxonomy_node_row(node: dict) -> tuple:
    path = str(node.get("path") or "")
    parent = path.rsplit("/", 1)[0] if "/" in path else ""
    return (path, int(node.get("depth") or path.count("/") + 1), parent,
            str(node.get("name") or node.get("label") or ""))


async def backfill_taxonomy_nodes(
    db: aiosqlite.Connection, nodes: list[dict] | None,
) -> int:
    """TRUNCATE-then-load the flattened taxonomy tree into ``taxonomy_nodes``.
    ``nodes`` come from ``kb.taxonomy.flatten_taxonomy`` (path/depth/name).
    Idempotent, atomic, fail-soft. Returns the row count loaded."""
    rows = [
        _taxonomy_node_row(n)
        for n in (nodes or [])
        if isinstance(n, dict) and n.get("path")
    ]
    await db.execute("BEGIN")
    try:
        await db.execute("DELETE FROM taxonomy_nodes")
        if rows:
            await db.executemany(
                "INSERT OR REPLACE INTO taxonomy_nodes(path, level, parent_path, label) "
                "VALUES (?, ?, ?, ?)",
                rows,
            )
        await db.commit()
    except Exception:
        await db.rollback()
        log.exception("taxonomy_nodes backfill failed; rolled back")
        raise
    return len(rows)


async def sql_backlinks(
    db: aiosqlite.Connection | None, slug: str, *,
    target_path: str = "", aliases: list[str] | None = None,
) -> list[dict] | None:
    """Backlinks for an article from articles.db (slice 3.3 read path).

    Returns ``[{slug, title, kb, snippet}]`` deduped by source (self-links
    excluded), shape-identical to the file-based ``/backlinks`` endpoint. Matches
    BOTH ``[[slug]]`` and ``[[Title]]`` link forms via the normalized
    ``target_key`` (same kebab-lower normalization the dual-write stored). Returns
    ``None`` when articles.db is unusable so the caller falls back to the file path.
    """
    if db is None:
        return None
    try:
        # Resolve the target by slug. Slugs aren't unique, so pick the SAME
        # canonical row the file endpoint does — the first in title order (its
        # cache is title-sorted, `next(a for a in articles if a.slug==slug)`).
        # Its path is the self-link to exclude; its title seeds the second key.
        cur = await db.execute(
            "SELECT path, title FROM articles WHERE path = ?" if target_path else
            "SELECT path, title FROM articles WHERE slug = ? ORDER BY title, slug LIMIT 1",
            (target_path or slug,),
        )
        row = await cur.fetchone()
        await cur.close()
        target_path = (row["path"] if row else "") or ""
        title = (row["title"] if row else "") or slug.replace("-", " ")
        keys = {normalize_link_key(slug), normalize_link_key(title)}
        keys.update(normalize_link_key(alias) for alias in aliases or ())
        keys.discard("")
        if not keys:
            return []
        placeholders = ",".join("?" * len(keys))
        # Source identity = source_path (matches the file endpoint's source_path
        # dedup). Join back to the source article via path for its slug/title/kb.
        cur = await db.execute(
            f"SELECT a.slug AS s, a.title AS t, a.kb AS k, al.snippet AS sn, "
            f"al.source_path AS sp "
            f"FROM article_links al LEFT JOIN articles a ON a.path = al.source_path "
            f"WHERE al.target_key IN ({placeholders})",
            tuple(keys),
        )
        rows = await cur.fetchall()
        await cur.close()
    except Exception:
        log.debug("sql_backlinks failed (non-fatal; caller falls back)", exc_info=True)
        return None
    seen: set[str] = set()
    out: list[dict] = []
    for r in rows:
        sp = r["sp"]
        src = r["s"]
        # Dedup by source_path (one source article = one backlink even if it
        # links via both [[slug]] and [[Title]]); drop self-links + orphan edges
        # whose source article row is gone (src is NULL).
        if not sp or sp == target_path or sp in seen or not src:
            continue
        seen.add(sp)
        out.append({
            "slug": src,
            "title": (r["t"] or src.replace("-", " ").title()),
            "kb": (r["k"] or ""),
            "snippet": (r["sn"] or ""),
        })
    return out


def _derive_list_fields(body: str, data_json: str) -> tuple[str, list[str], list]:
    """``excerpt`` + ``links`` from the stored ``body`` with the SAME logic the
    file path uses (so they match byte-for-byte); ``sources`` from ``data``."""
    body = body or ""
    excerpt = article_excerpt(body)
    links = [lnk.split("|")[0].strip() for lnk in _WIKILINK_RE.findall(body)][:10]
    try:
        data = json.loads(data_json) if data_json else {}
    except (ValueError, TypeError):
        data = {}
    sources = data.get("sources", []) if isinstance(data, dict) else []
    return excerpt, links, sources


# The list's derived fields per article, kept between requests (2026-11-23).
# Measured on a 7,296-article wiki: every page of the list selected each row's
# full body, sorted with it, and re-derived the excerpt and links from it, so
# paging the list cost 16 s of server time and the second visit cost the same.
#
# The fields are kept on the connection and are valid for one state of the
# database: SQLite's ``data_version`` moves when any OTHER connection commits
# (another process of the stack included) and ``total_changes`` moves when
# THIS connection writes. When either has moved, everything kept is dropped
# and derived again, which costs one pass over the bodies and no sort.
_LIST_FIELDS_ATTR = "_agnt_list_fields"
_LIST_FIELDS_MAX = 50_000


async def _list_fields_for(db: aiosqlite.Connection, rows: list[aiosqlite.Row]) -> dict[str, tuple[str, list[str], list]]:
    """Derived fields for ``rows`` (which carry ``path`` but no body). Bodies
    are read only for the rows not derived since the database last changed."""
    cur = await db.execute("PRAGMA data_version")
    version = (await cur.fetchone())[0]
    await cur.close()
    stamp = (version, db.total_changes)
    held = getattr(db, _LIST_FIELDS_ATTR, None)
    if held is None or held[0] != stamp:
        held = (stamp, {})
        setattr(db, _LIST_FIELDS_ATTR, held)
    kept: dict[str, tuple[str, list[str], list]] = held[1]

    missing = [r["path"] for r in rows if r["path"] not in kept]
    if len(kept) + len(missing) > _LIST_FIELDS_MAX:
        kept.clear()
        missing = [r["path"] for r in rows]
    # SQLite's default limit is 999 bound parameters per statement.
    for start in range(0, len(missing), 500):
        chunk = missing[start:start + 500]
        marks = ",".join("?" * len(chunk))
        cur = await db.execute(f"SELECT path, body, data FROM articles WHERE path IN ({marks})", tuple(chunk))
        fetched = await cur.fetchall()
        await cur.close()
        for b in fetched:
            kept[b["path"]] = _derive_list_fields(b["body"], b["data"])
    return {r["path"]: kept[r["path"]] for r in rows if r["path"] in kept}


def _row_to_list_item(r: aiosqlite.Row, fields: tuple[str, list[str], list]) -> dict:
    """Build the file-endpoint list-item shape from an articles row and its
    derived fields."""
    excerpt, links, sources = fields
    return {
        "slug": r["slug"], "title": r["title"], "category": r["category"],
        "taxonomy_path": r["taxonomy_path"], "entity_type": r["entity_type"],
        "provenance": r["provenance"], "status": r["status"],
        # Copies: the caller owns the response, the cache keeps its lists.
        "excerpt": excerpt, "links": list(links), "sources": list(sources),
        "path": r["path"], "kb": r["kb"], "mtime": r["mtime"],
    }


async def sql_list_articles(
    db: aiosqlite.Connection | None, *,
    category: str = "", taxonomy_path: str = "", sort: str = "title",
    limit: int = 500, offset: int = 0,
) -> dict | None:
    """Article list from articles.db. Returns the file endpoint's
    ``{articles, total, has_more}`` shape; category filter + taxonomy_path prefix
    filter on the (effective, slice-3.3c-enriched) columns; excerpt/links/sources
    derived from the stored body+data. Returns ``None`` — caller falls back to the
    file path — only for ``sort == "links"`` (the file path sorts by a capped
    link count, which SQL can't reproduce faithfully)."""
    if db is None or sort == "links":
        return None
    safe_limit, safe_offset = max(1, limit), max(0, offset)
    try:
        where, params = "WHERE 1=1", []
        if category:
            where += " AND category = ?"
            params.append(category)
        if taxonomy_path:
            # Prefix match: exact node OR any descendant (file path:
            # tp == taxonomy_path or tp.startswith(taxonomy_path + "/")).
            where += " AND (taxonomy_path = ? OR taxonomy_path LIKE ?)"
            params.extend([taxonomy_path, taxonomy_path + "/%"])
        cur = await db.execute(f"SELECT count(*) FROM articles {where}", tuple(params))
        total = (await cur.fetchone())[0]
        await cur.close()
        order = "mtime DESC, slug" if sort == "recent" else "title, slug"
        # No body here: the sort and the page carry the small columns only.
        cur = await db.execute(
            f"SELECT slug, title, category, taxonomy_path, entity_type, provenance, "
            f"status, kb, path, mtime FROM articles {where} "
            f"ORDER BY {order} LIMIT ? OFFSET ?",
            (*params, safe_limit, safe_offset),
        )
        rows = await cur.fetchall()
        await cur.close()
        fields = await _list_fields_for(db, rows)
    except Exception:
        log.debug("sql_list_articles failed (non-fatal; caller falls back)", exc_info=True)
        return None
    # A row deleted between the two reads has no fields; it is left out, and
    # the next page read sees the table without it.
    items = [_row_to_list_item(r, fields[r["path"]]) for r in rows if r["path"] in fields]
    return {"articles": items, "total": total, "has_more": safe_offset + len(items) < total}


async def sql_slug_titles(db: aiosqlite.Connection | None) -> list[tuple[str, str]] | None:
    """Every article's ``(slug, title)``, two short columns ordered by slug.
    ``None`` (caller falls back) when there is no db or the read fails."""
    if db is None:
        return None
    try:
        cur = await db.execute("SELECT slug, title FROM articles ORDER BY slug, path")
        rows = await cur.fetchall()
        await cur.close()
    except Exception:
        log.debug("sql_slug_titles failed (non-fatal; caller falls back)", exc_info=True)
        return None
    return [(str(r[0] or ""), str(r[1] or "")) for r in rows]


async def sql_category_counts(db: aiosqlite.Connection | None) -> dict[str, int] | None:
    """Article count per frontmatter ``category``, one ``GROUP BY`` over
    articles.db. ``None`` (caller falls back) when there is no db or the
    read fails. An empty category is returned under ``""``; the caller names it.
    """
    if db is None:
        return None
    try:
        cur = await db.execute("SELECT category, count(*) FROM articles GROUP BY category")
        rows = await cur.fetchall()
        await cur.close()
    except Exception:
        log.debug("sql_category_counts failed (non-fatal; caller falls back)", exc_info=True)
        return None
    return {str(r[0] or ""): int(r[1]) for r in rows}


async def sql_recent(
    db: aiosqlite.Connection | None, *, limit: int = 20, offset: int = 0,
) -> dict | None:
    """Recently-modified articles from articles.db (slice 3.3b). File endpoint's
    ``{items, total, has_more}`` shape: ``{slug, title, modified(ISO), kb}``,
    mtime>0 + entity_type != 'source_summary', newest first. ``None`` on miss."""
    if db is None:
        return None
    from datetime import UTC, datetime
    safe_limit, safe_offset = max(1, limit), max(0, offset)
    flt = "WHERE mtime > 0 AND entity_type != 'source_summary'"
    try:
        cur = await db.execute(f"SELECT count(*) FROM articles {flt}")
        total = (await cur.fetchone())[0]
        await cur.close()
        cur = await db.execute(
            f"SELECT slug, title, kb, mtime FROM articles {flt} "
            f"ORDER BY mtime DESC, slug LIMIT ? OFFSET ?",
            (safe_limit, safe_offset),
        )
        rows = await cur.fetchall()
        await cur.close()
    except Exception:
        log.debug("sql_recent failed (non-fatal; caller falls back)", exc_info=True)
        return None
    items = [{
        "slug": r["slug"], "title": r["title"],
        "modified": datetime.fromtimestamp(r["mtime"], tz=UTC).isoformat(),
        "kb": r["kb"] or "",
    } for r in rows]
    return {"items": items, "total": total, "has_more": safe_offset + len(items) < total}


async def sql_article_slug_at(db: aiosqlite.Connection | None, path: str) -> str | None:
    """The slug of the article AT ``path`` (the table's key), or ``None`` when
    no article is recorded there. The exact-file half of
    ``GET /article/{slug}?path=``: a slug can be held by several articles, a
    path by one."""
    if db is None or not path:
        return None
    try:
        cur = await db.execute("SELECT slug FROM articles WHERE path = ?", (path,))
        row = await cur.fetchone()
        await cur.close()
    except Exception:
        log.debug("sql_article_slug_at failed (non-fatal)", exc_info=True)
        return None
    return str(row["slug"]) if row else None


async def sql_article_path(
    db: aiosqlite.Connection | None, slug: str,
) -> str | None:
    """Logical vault path of the article *slug* names, from articles.db.

    The INDEX half of ``GET /article/{slug}``. That endpoint resolves a slug
    through the in-process article cache and then reads the markdown off disk,
    so only the lookup needs a cross-process answer — the body still comes from
    the file, which is still the substrate for article content.

    Why it exists: ``/articles``, ``/recent`` and ``/popular`` read-flipped onto
    articles.db (slice 3.3b) while the detail endpoint stayed on the in-process
    cache, and that cache is invalidated only by writes made IN THAT PROCESS.
    An article the worker ingests therefore appears in every list and 404s on
    the click, for as long as the web process lives. Measured on the owner's
    vault 2026-09-20: 5,777 rows in articles.db, 5,776 in the web process's
    cache — the one missing article was the top row of "Latest Articles".

    Slugs are not unique (``path`` is the PK — see the DDL note), so the tie is
    broken ``ORDER BY title, path`` to match the file path, whose article list
    is title-sorted. ``None`` when the db is unusable or the slug is unknown —
    the caller then 404s exactly as before.
    """
    if db is None:
        return None
    try:
        cur = await db.execute(
            "SELECT path FROM articles WHERE slug = ? ORDER BY title, path LIMIT 1",
            (slug,),
        )
        row = await cur.fetchone()
        await cur.close()
    except Exception:
        log.debug("sql_article_path failed (non-fatal; caller falls back)", exc_info=True)
        return None
    return (row["path"] or None) if row else None


# Effective taxonomy path used by /taxonomy/slugs: the (3.3c-enriched)
# taxonomy_path, else the category (the file endpoint's ``tp or category``).
_EFFECTIVE_TP = "(CASE WHEN taxonomy_path != '' THEN taxonomy_path ELSE category END)"


async def sql_taxonomy_slugs(
    db: aiosqlite.Connection | None, path: str,
) -> dict | None:
    """Every article slug under a taxonomy path — node + descendants (slice
    3.3d). Effective path = the enriched ``taxonomy_path`` else ``category``
    (matching the file endpoint's ``tp or category`` fallback). ``path`` in
    ``("", "unclassified")`` → articles with an empty effective path. File
    endpoint shape ``{slugs, count}``. ``None`` on miss → caller falls back."""
    if db is None:
        return None
    p = (path or "").strip()
    try:
        if p in ("", "unclassified"):
            cur = await db.execute(
                f"SELECT slug FROM articles WHERE {_EFFECTIVE_TP} = '' ORDER BY slug"
            )
        else:
            cur = await db.execute(
                f"SELECT slug FROM articles "
                f"WHERE {_EFFECTIVE_TP} = ? OR {_EFFECTIVE_TP} LIKE ? ORDER BY slug",
                (p, p + "/%"),
            )
        rows = await cur.fetchall()
        await cur.close()
    except Exception:
        log.debug("sql_taxonomy_slugs failed (non-fatal; caller falls back)", exc_info=True)
        return None
    slugs = [r["slug"] for r in rows if r["slug"]]
    return {"slugs": slugs, "count": len(slugs)}


async def sql_article_projection(
    db: aiosqlite.Connection | None, *, with_links: bool = False,
) -> list[dict] | None:
    """Project every article into the enriched dict shape the taxonomy-tree,
    ``/taxonomy/articles`` and ``popular`` endpoints consume (slice 3.3-tail
    read-flips).

    Mirrors the file path's ``_classify_and_enrich_articles`` output EXACTLY —
    ``{slug, title, taxonomy_path, category, entity_type, provenance, kb}`` — so
    feeding it to the SAME pure ``build_taxonomy_tree_with_counts`` /
    ``articles_for_path`` is byte-identical to the file path. The stored
    ``taxonomy_path`` is the 3.3c effective-enriched column (classified at
    backfill the same way the file path classifies at read), so no per-read
    classification is needed.

    ``ORDER BY title, slug`` matches the file path's title-sorted article list
    (``_build_article_list`` sorts by title) — load-bearing for the non-lite
    tree's per-node ``articles`` ordering AND the ``popular`` ranker's tie
    ordering, so equal-count / same-node items appear in the same order.

    With ``with_links=True`` each item also carries ``links`` — the raw
    ``[[wikilink]]`` display forms parsed from the body, capped at 10 (the SAME
    cap the file ``_build_article_list`` applies). That's the ``popular`` ranker's
    input. Returns ``None`` when articles.db is unusable so the caller falls back
    to the file path.
    """
    if db is None:
        return None
    cols = "slug, title, taxonomy_path, category, entity_type, provenance, kb"
    if with_links:
        cols += ", path"
    try:
        cur = await db.execute(f"SELECT {cols} FROM articles ORDER BY title, slug")
        rows = await cur.fetchall()
        await cur.close()
        # The links come from the fields kept for the article list (the same
        # parse, the same cap of 10), so "most linked" reads the bodies once
        # per database state instead of once per request (2.4 s, measured).
        fields = await _list_fields_for(db, rows) if with_links else {}
    except Exception:
        log.debug("sql_article_projection failed (non-fatal; caller falls back)", exc_info=True)
        return None
    out: list[dict] = []
    for r in rows:
        item = {
            "slug": r["slug"], "title": r["title"],
            "taxonomy_path": r["taxonomy_path"], "category": r["category"],
            "entity_type": r["entity_type"], "provenance": r["provenance"],
            "kb": r["kb"],
        }
        if with_links:
            kept = fields.get(r["path"])
            item["links"] = list(kept[1]) if kept is not None else []
        out.append(item)
    return out


# ─────────────────────────────────────────────────────────────────────────────
# Export — regenerate the markdown source from articles.db (no-lock-in escape hatch)
# ─────────────────────────────────────────────────────────────────────────────


async def export_articles_to_markdown(
    db: aiosqlite.Connection | None, dest_dir: Path,
) -> dict:
    """Regenerate the wiki markdown from articles.db (Requirement #1's "you own
    your data" escape hatch + the Phase-4 prerequisite — the plan ships the
    file-source RETIRE only after export round-trips).

    Writes each article to ``dest_dir/<logical path>`` with frontmatter (from the
    lossless ``data`` column) + body, via the SAME ``frontmatter`` library the
    vault writer uses — so a re-ingest of the export reconstructs identical
    metadata + body (round-trip faithful). Read-only on articles.db; never
    raises (a bad row is skipped). Returns ``{exported, skipped}``."""
    report = {"exported": 0, "skipped": 0}
    if db is None:
        return report
    import frontmatter  # vault/writer.py uses the same lib → faithful round-trip
    try:
        cur = await db.execute("SELECT path, body, data FROM articles")
        rows = await cur.fetchall()
        await cur.close()
    except Exception:
        log.debug("export_articles_to_markdown: read failed (non-fatal)", exc_info=True)
        return report
    for r in rows:
        rel = (r["path"] or "").strip()
        if not rel:
            report["skipped"] += 1
            continue
        try:
            data = json.loads(r["data"]) if r["data"] else {}
            if not isinstance(data, dict):
                data = {}
            out = dest_dir / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            post = frontmatter.Post(r["body"] or "", **data)
            out.write_text(frontmatter.dumps(post), encoding="utf-8")
            report["exported"] += 1
        except Exception:
            log.debug("export skipped one article (%s)", rel, exc_info=True)
            report["skipped"] += 1
    return report


# ─────────────────────────────────────────────────────────────────────────────
# Loader — walk the wiki markdown files into parsed article dicts
# ─────────────────────────────────────────────────────────────────────────────


def parse_article(
    vault: VaultReader, logical_path: str, *,
    flat_nodes: list | None = None, classify_fn=None,
) -> dict | None:
    """Parse a SINGLE wiki article (logical path ``knowledge/{kb}/wiki/...``)
    into the backfill/mirror dict shape. SHARED by ``load_articles_from_vault``
    (boot backfill) AND the dual-write sink so both produce identical rows.
    Returns ``None`` when the file is unreadable, off-path, or has no derivable
    slug. Never raises.

    **Effective taxonomy (slice 3.3c)**: when the frontmatter has NO
    ``taxonomy_path`` and a ``classify_fn`` + ``flat_nodes`` are supplied, the
    article's effective path is computed ONCE here (same ``classify_article``
    the file list endpoint runs per-read) and stored in the column — so the SQL
    taxonomy filter matches the file path without per-read classification."""
    paths = getattr(vault, "paths", None)
    if paths is None:
        return None
    parts = logical_path.split("/")
    # Both trees a base can live in (kb/bases.py). Project bases became
    # ingestible on 2026-08-10 and their wiki articles were invisible
    # everywhere — this gate is why: it is the shared parser for the boot
    # backfill AND the dual-write sink, so a path it rejects never reaches
    # articles.db at all, and `/api/wiki/articles` reads articles.db when
    # `articles_backend = "sqlite"`.
    if len(parts) < 3 or parts[0] not in ("knowledge", "projects"):
        return None
    # Wiki ARTICLE paths only — mirror the read-path filter (_list_wiki_files._ok)
    # so this is SAFE to call on any vault write (the dual-write hook fires on
    # every VaultWriter.write). Reject non-/wiki/ paths (library/inbox/output),
    # `_`/`.`-prefixed filenames (_index.md, .gitkeep), and any dot-prefixed
    # segment (.history/.archives/.obsidian/…). Without this guard the write hook
    # would mirror index files + library sources as bogus "articles".
    norm = logical_path.replace("\\", "/")
    if "/wiki/" not in norm:
        return None
    base = norm.rsplit("/", 1)[-1]
    if Path(base).suffix.lower() != ".md":
        return None
    if base.startswith(("_", ".")):
        return None
    if any(seg.startswith(".") for seg in norm.split("/") if seg):
        return None
    # The stored kb value is the typed BASE ID, so a row knows which tree it
    # came from and can be handed straight back to the service. Knowledge
    # bases keep the bare slug — every existing row, filter and URL is
    # unchanged.
    kb = parts[1] if parts[0] == "knowledge" else f"project:{parts[1]}"
    try:
        doc = vault.read(logical_path)
    except Exception:
        return None
    fm = doc.metadata if isinstance(doc.metadata, dict) else {}
    body = doc.content or ""
    stem = parts[-1].removesuffix(".md")
    mtime = 0.0
    try:
        physical = paths.resolve(logical_path)
        stem = physical.stem
        mtime = physical.stat().st_mtime
    except Exception:
        pass
    slug = str(fm.get("slug") or stem_to_slug(stem))
    if not slug:
        return None
    title = str(fm.get("title") or stem)
    entity_type = str(fm.get("entity_type") or "")
    category = str(fm.get("category") or "")
    taxonomy_path = str(fm.get("taxonomy_path") or "")
    if not taxonomy_path and classify_fn is not None and flat_nodes:
        try:
            taxonomy_path = classify_fn(
                entity_type=entity_type, category=category,
                title=title, flat_nodes=flat_nodes,
            ) or ""
        except Exception:
            taxonomy_path = ""
    return {
        "slug": slug,
        "kb": kb,
        "title": title,
        "entity_type": entity_type,
        "provenance": str(fm.get("provenance") or ""),
        "status": str(fm.get("status") or ""),
        "category": category,
        "taxonomy_path": taxonomy_path,
        "content_language": str(fm.get("content_language") or ""),
        "output_language": str(fm.get("output_language") or ""),
        "language_policy": str(fm.get("language_policy") or ""),
        "path": logical_path,
        "created_at": str(fm.get("date_created") or fm.get("date") or ""),
        "updated_at": str(fm.get("date_updated") or ""),
        "mtime": mtime,
        "body": body,
        "data": fm,
        "links": parse_wikilinks(body),
    }


def load_articles_from_vault(
    vault: VaultReader, *, flat_nodes: list | None = None, classify_fn=None,
) -> list[dict]:
    """Walk ``knowledge/**/wiki/**/*.md`` into parsed article dicts ready for
    ``backfill_articles_to_sqlite`` (via the shared ``parse_article``). Excludes
    index/dotfiles + archive/history trees. Fail-soft: a file that won't parse is
    skipped, never raised. Requires ``vault.paths`` — returns ``[]`` when absent.
    ``flat_nodes`` + ``classify_fn`` enable effective-taxonomy enrichment (3.3c)."""
    paths = getattr(vault, "paths", None)
    if paths is None:
        return []
    # (root, files) for BOTH trees a base can live in. A project base's wiki
    # is built by the same pipeline and must land in the same substrate, or
    # the articles exist on disk and nowhere a reader looks.
    roots: list[tuple[str, object, list]] = []
    for root_name in ("knowledge", "projects"):
        try:
            roots.append((
                root_name,
                paths.resolve(root_name),
                list(vault.list_files(root_name, "**/wiki/**/*.md")),
            ))
        except Exception:
            log.debug(
                "articles loader: list_files failed for %s (non-fatal)",
                root_name, exc_info=True,
            )
    if not roots:
        return []

    articles: list[dict] = []
    for root_name, root_path, files in roots:
        for f in files:
            # Exclusion MUST mirror the read path's _list_wiki_files._ok EXACTLY, or
            # the SQL substrate ingests files the wiki endpoints skip and every
            # read-flip count diverges from the file path. Reject `_`/`.`-prefixed
            # names AND any dot-prefixed path segment (.archives / .history /
            # .obsidian / .git / .trash / …) — not just the three archive dirs the
            # old `_SKIP_SEGMENTS` list covered.
            if f.name.startswith(("_", ".")):
                continue
            norm = str(f).replace("\\", "/")
            if any(part.startswith(".") for part in norm.split("/") if part):
                continue
            try:
                rel = f.relative_to(root_path).as_posix()
            except Exception:
                continue
            art = parse_article(
                vault, f"{root_name}/{rel}", flat_nodes=flat_nodes, classify_fn=classify_fn,
            )
            if art is not None:
                articles.append(art)
    return articles


# ─────────────────────────────────────────────────────────────────────────────
# Reconcile — detect + repair markdown↔articles.db divergence (import-sync)
# ─────────────────────────────────────────────────────────────────────────────


def scan_divergences(parsed: list[dict] | None, db_rows: list[dict] | None) -> dict:
    """Compare parsed on-disk wiki articles to articles.db rows BY PATH. Pure.

    Returns ``{in_sync, diverged, file_only, db_only}`` — the three lists are
    sorted logical paths:
      * ``file_only`` — on disk, absent from articles.db (a write-mirror miss or
        a file created out-of-band).
      * ``db_only`` — a row whose file is gone (a delete-mirror miss / manual
        Obsidian or file-explorer delete).
      * ``diverged`` — both present but the body OR the frontmatter differs (a
        manual edit to the markdown, or a stale mirror).

    Comparison is on the USER-EDITABLE surface only — the raw ``body`` + the
    lossless frontmatter ``data`` (normalized through ``default=str`` so YAML
    dates match the stored ISO form). Derived columns (the 3.3c-enriched
    taxonomy_path, mtime) are NOT compared — reclassification isn't a user edit.
    """
    by_file = {a["path"]: a for a in (parsed or []) if isinstance(a, dict) and a.get("path")}
    by_db = {r["path"]: r for r in (db_rows or []) if isinstance(r, dict) and r.get("path")}
    file_paths, db_paths = set(by_file), set(by_db)
    diverged: list[str] = []
    in_sync = 0
    for path in file_paths & db_paths:
        a, r = by_file[path], by_db[path]
        file_body = a.get("body") or ""
        db_body = r.get("body") or ""
        # default=str → round-trip so a date object compares equal to its stored
        # ISO string; dict ==, so frontmatter key order doesn't matter.
        file_data = json.loads(json.dumps(a.get("data") or {}, default=str))
        try:
            db_data = json.loads(r.get("data") or "{}")
        except Exception:
            db_data = {}
        if file_body == db_body and file_data == db_data:
            in_sync += 1
        else:
            diverged.append(path)
    return {
        "in_sync": in_sync,
        "diverged": sorted(diverged),
        "file_only": sorted(file_paths - db_paths),
        "db_only": sorted(db_paths - file_paths),
    }


async def reconcile_articles(
    db: aiosqlite.Connection | None, vault, *,
    apply: bool = False, flat_nodes: list | None = None, classify_fn=None,
) -> dict:
    """Detect (and optionally repair) markdown↔articles.db divergence.

    Returns the ``scan_divergences`` report plus ``applied``. With ``apply=True``
    it brings articles.db into line with the on-disk markdown — the CURRENT
    source of truth pre-retire, so file-wins: ``file_only`` + ``diverged`` paths
    are re-parsed and upserted; ``db_only`` rows (+ their links) are dropped.
    (Post-retire this flips to SQL-wins + a reviewed diff; for now it's a
    maintenance/repair tool AND a soak-health audit — a clean dry-run proves the
    incremental dual-write is keeping articles.db == the markdown.) No-op-safe.
    """
    empty = {"in_sync": 0, "diverged": [], "file_only": [], "db_only": [], "applied": 0}
    if db is None:
        return empty
    parsed = load_articles_from_vault(vault, flat_nodes=flat_nodes, classify_fn=classify_fn)
    try:
        cur = await db.execute("SELECT path, body, data FROM articles")
        db_rows = [dict(r) for r in await cur.fetchall()]
        await cur.close()
    except Exception:
        log.debug("reconcile: db read failed (non-fatal)", exc_info=True)
        return empty
    report = scan_divergences(parsed, db_rows)
    report["applied"] = 0
    if not apply:
        return report

    by_file = {a["path"]: a for a in parsed if a.get("path")}
    to_upsert = [by_file[p] for p in (report["file_only"] + report["diverged"]) if p in by_file]
    art_rows, link_rows, _ = build_article_rows(to_upsert)
    await db.execute("BEGIN")
    try:
        for art in to_upsert:
            await db.execute("DELETE FROM article_links WHERE source_path = ?", (art["path"],))
        if art_rows:
            await db.executemany(INSERT_ARTICLE_SQL, art_rows)
        if link_rows:
            await db.executemany(INSERT_LINK_SQL, link_rows)
        for p in report["db_only"]:
            await db.execute("DELETE FROM articles WHERE path = ?", (p,))
            await db.execute("DELETE FROM article_links WHERE source_path = ?", (p,))
        await db.commit()
        report["applied"] = len(to_upsert) + len(report["db_only"])
    except Exception:
        await db.rollback()
        log.exception("reconcile apply failed; rolled back")
        raise
    return report
