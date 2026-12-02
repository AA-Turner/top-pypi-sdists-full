"""Synchronous dual-write sink for articles.db (SQL-primary storage Phase 3, slice 3.2).

The boot backfill (``infra/articles_db.py``) materializes the wiki markdown into
articles.db once at startup. Slice 3.2 keeps articles.db CURRENT during the
session: every wiki article create / update / rename / delete TARGETED-mirrors
the affected row(s) here, so a later read-flip (slice 3.3) reads live data.

Why TARGETED (per-slug upsert/delete) rather than the graph sink's full
re-materialize: article writes are per-article (one file at a time), so a single
INSERT OR REPLACE + a small link rewrite is O(1) — re-walking every wiki file on
each edit would reintroduce the exact O(N) hotspot this substrate removes.
``sync_all`` (full TRUNCATE-then-load) is still provided for the rare bulk paths.

Why a SYNC sqlite3 connection (not aiosqlite): ``KnowledgeBaseService``'s article
methods are sync. A fresh connection is opened per call (cheap with WAL) so there
is no thread-affinity issue. Shares the schema DDL + INSERT statements + row
builder with ``infra/articles_db.py`` (one source of truth for the table shape).

Fail-soft: every method swallows errors (rolls back, logs) and returns a falsey /
zero result. articles.db is a projection — a momentarily stale row is recovered by
the next edit or the next boot backfill, and nothing reads it during the soak.
"""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

from agntspace.infra.articles_db import (
    INSERT_ARTICLE_SQL,
    INSERT_LINK_SQL,
    SCHEMA_DDL,
    build_article_rows,
)

log = logging.getLogger(__name__)


class SqliteArticleSink:
    """Sync targeted dual-write sink for articles.db. Connect-per-call, fail-soft."""

    def __init__(self, articles_path: Path) -> None:
        self._path = articles_path
        self._path.parent.mkdir(parents=True, exist_ok=True)
        conn = self._connect()
        try:
            for stmt in SCHEMA_DDL:
                conn.execute(stmt)
            conn.commit()
        finally:
            conn.close()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self._path))
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=30000")
        conn.execute("PRAGMA synchronous=NORMAL")
        return conn

    def upsert(self, article: dict) -> bool:
        """INSERT OR REPLACE one article + replace its outgoing ``article_links``.
        ``article`` is the ``infra.articles_db.parse_article`` dict shape. Keyed
        by ``path`` (the PK) so a same-slug sibling's row + links are untouched."""
        article_rows, link_rows, _ = build_article_rows([article])
        if not article_rows:
            return False
        path = str(article.get("path") or "")
        conn: sqlite3.Connection | None = None
        try:
            conn = self._connect()
            conn.execute("BEGIN")
            conn.execute("DELETE FROM article_links WHERE source_path = ?", (path,))
            conn.executemany(INSERT_ARTICLE_SQL, article_rows)
            conn.executemany(INSERT_LINK_SQL, link_rows)
            conn.commit()
            return True
        except Exception:
            _rollback(conn)
            log.debug("articles.db upsert failed (non-fatal)", exc_info=True)
            return False
        finally:
            _close(conn)

    def delete(self, slug: str, path: str | None = None) -> bool:
        """Remove an article + its outgoing links. The article ROW is removed by
        ``path`` (the PK) when known, so same-slug siblings in other KBs / nodes
        survive — slugs are NOT unique. Callers without the path fall back to
        slug (legacy; can over-delete on a slug collision, self-healed by the next
        boot backfill). Outgoing links are slug-keyed (pre-existing collision
        limitation of ``article_links``); inbound links from OTHER articles are
        left — a backlink to a now-missing target is a real state, as in markdown."""
        conn: sqlite3.Connection | None = None
        try:
            conn = self._connect()
            conn.execute("BEGIN")
            if path:
                conn.execute("DELETE FROM article_links WHERE source_path = ?", (path,))
                conn.execute("DELETE FROM articles WHERE path = ?", (path,))
            else:
                # Legacy slug-only: resolve the paths FIRST (the subquery needs
                # the article rows), then drop the rows. Over-deletes a same-slug
                # sibling's links — callers should pass path; self-heals on boot.
                conn.execute(
                    "DELETE FROM article_links WHERE source_path IN "
                    "(SELECT path FROM articles WHERE slug = ?)",
                    (slug,),
                )
                conn.execute("DELETE FROM articles WHERE slug = ?", (slug,))
            conn.commit()
            return True
        except Exception:
            _rollback(conn)
            log.debug("articles.db delete failed (non-fatal)", exc_info=True)
            return False
        finally:
            _close(conn)

    def delete_by_kb(self, kb: str) -> int:
        """Bulk-remove every article (+ its links) in a KB. Used by reset_wiki.
        Returns the number of article rows deleted (0 on failure)."""
        conn: sqlite3.Connection | None = None
        try:
            conn = self._connect()
            conn.execute("BEGIN")
            cur = conn.execute("SELECT path FROM articles WHERE kb = ?", (kb,))
            paths = [r[0] for r in cur.fetchall()]
            conn.executemany(
                "DELETE FROM article_links WHERE source_path = ?",
                [(p,) for p in paths],
            )
            conn.execute("DELETE FROM articles WHERE kb = ?", (kb,))
            conn.commit()
            return len(paths)
        except Exception:
            _rollback(conn)
            log.debug("articles.db delete_by_kb failed (non-fatal)", exc_info=True)
            return 0
        finally:
            _close(conn)

    def sync_all(self, articles: list[dict] | None) -> dict:
        """Full TRUNCATE-then-load (sync mirror of ``backfill_articles_to_sqlite``)
        for the rare bulk paths (a full re-materialize). Atomic, fail-soft."""
        report = {"articles_loaded": 0, "links_loaded": 0, "articles_skipped": 0}
        article_rows, link_rows, report["articles_skipped"] = build_article_rows(articles)
        conn: sqlite3.Connection | None = None
        try:
            conn = self._connect()
            conn.execute("BEGIN")
            conn.execute("DELETE FROM article_links")
            conn.execute("DELETE FROM articles")
            conn.executemany(INSERT_ARTICLE_SQL, article_rows)
            conn.executemany(INSERT_LINK_SQL, link_rows)
            conn.commit()
            report["articles_loaded"] = len(article_rows)
            report["links_loaded"] = len(link_rows)
        except Exception:
            _rollback(conn)
            log.debug("articles.db sync_all failed (non-fatal)", exc_info=True)
        finally:
            _close(conn)
        return report


def _rollback(conn: sqlite3.Connection | None) -> None:
    if conn is not None:
        try:
            conn.rollback()
        except Exception:
            pass


def _close(conn: sqlite3.Connection | None) -> None:
    if conn is not None:
        try:
            conn.close()
        except Exception:
            pass
