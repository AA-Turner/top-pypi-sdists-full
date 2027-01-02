"""Knowledge store on Postgres + pgvector: one database for documents, chunks, dense vectors, sparse vectors and
keyword search, so the knowledge base adds no new system to run.

Layout (schema `kb` by default):
  corpus          name, profile, live and previous version
  index_version   one row per build; status building | live | retired | failed
  document        latest extracted content per document (blocks as JSON), change and withdrawal tracking
  chunk           PARTITION BY LIST (index_key = '<corpus>:<version>'): each index version is its own partition
                  with its own HNSW (dense, and sparse when enabled), GIN full-text and GIN facet indexes.
                  Promote and rollback flip a pointer; dropping a version drops one table.

Needs pgvector >= 0.7 (sparsevec); 0.8 adds iterative index scans, which keep filtered dense search complete.
Postgres image: pgvector/pgvector:pg15 (same Postgres 15 data directory as postgres:15).
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from guardianhub.documents.labels import BY_HAND
from guardianhub.documents.models import (
    Block, Chunk, BlockKind, DocumentRecord, DocumentStatus, Embedding, Hit, IndexStatus, IndexVersion, SearchQuery,
)
from guardianhub.documents.text import words

_IDENT = re.compile(r"^[a-z][a-z0-9_]{0,62}$")
_TS_CONFIG = re.compile(r"^[a-z_]{1,40}$")

# Words that carry no meaning in a keyword query ("what is the eligibility for ..."); content words stay.
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for", "from", "how", "i", "in", "is", "it",
    "me", "my", "of", "on", "or", "please", "tell", "the", "this", "to", "was", "what", "when", "where", "which",
    "who", "why", "with", "you", "your", "about", "under", "there", "any", "get",
    "का", "की", "के", "है", "हैं", "में", "और", "को", "से", "पर", "यह", "वह", "क्या", "कैसे", "कब", "कहाँ", "कौन",
    "लिए", "भी", "तो", "ही", "एक", "था", "थी", "थे", "हो", "कि", "जो", "इस", "उस", "मुझे", "बताइए", "बताओ",
    "hai", "ka", "ki", "ke", "ko", "se", "mein", "me", "aur", "kya", "kaise", "liye",
}


def vector_literal(values: Sequence[float]) -> str:
    return "[" + ",".join(f"{float(v):.7g}" for v in values) + "]"


def sparse_literal(weights: Dict[int, float], dim: int) -> str:
    """pgvector sparsevec text form '{i:v,...}/dim' with 1-based indices (token ids are 0-based)."""
    items = ",".join(f"{int(i) + 1}:{float(v):.6g}" for i, v in sorted(weights.items()) if v and 0 <= int(i) < dim)
    return "{" + items + "}/" + str(dim)


def keyword_terms(text: str, limit: int = 24) -> List[str]:
    out: List[str] = []
    for w in words(text):
        lw = w.lower()
        if lw in STOP_WORDS or (len(lw) < 2 and not lw.isdigit()) or lw in out:
            continue
        out.append(lw)
        if len(out) >= limit:
            break
    return out


def _partition(corpus: str, version: int) -> str:
    name = f"chunk_{corpus.replace('-', '_')}_v{int(version)}"
    if not _IDENT.match(name):
        raise ValueError(f"unsafe partition name {name!r}")
    return name


def _index_key(corpus: str, version: int) -> str:
    return f"{corpus}:{int(version)}"


class PgVectorStore:
    """KnowledgeStore on an asyncpg pool. Create with `await PgVectorStore.connect(dsn)` or pass a pool."""

    def __init__(self, pool, schema: str = "kb"):
        if not _IDENT.match(schema):
            raise ValueError("schema must be a plain lowercase identifier")
        self.pool = pool
        self.s = schema

    @classmethod
    async def connect(cls, dsn: str, *, schema: str = "kb", min_size: int = 1, max_size: int = 10) -> "PgVectorStore":
        import asyncpg
        pool = await asyncpg.create_pool(dsn, min_size=min_size, max_size=max_size, command_timeout=120)
        return cls(pool, schema=schema)

    async def close(self) -> None:
        await self.pool.close()

    # ------------------------------------------------------------------------- schema
    async def ensure_schema(self) -> None:
        s = self.s
        async with self.pool.acquire() as c:
            await c.execute("CREATE EXTENSION IF NOT EXISTS vector")
            await c.execute(f"CREATE SCHEMA IF NOT EXISTS {s}")
            await c.execute(f"""
                CREATE TABLE IF NOT EXISTS {s}.corpus (
                  name text PRIMARY KEY,
                  profile jsonb NOT NULL DEFAULT '{{}}',
                  live_version int,
                  previous_version int,
                  updated_at timestamptz NOT NULL DEFAULT now())""")
            await c.execute(f"""
                CREATE TABLE IF NOT EXISTS {s}.index_version (
                  corpus text NOT NULL REFERENCES {s}.corpus(name) ON DELETE CASCADE,
                  version int NOT NULL,
                  status text NOT NULL,
                  embed_model text NOT NULL,
                  dim int NOT NULL,
                  sparse_dim int NOT NULL DEFAULT 0,
                  chunk_count int NOT NULL DEFAULT 0,
                  created_at timestamptz NOT NULL DEFAULT now(),
                  promoted_at timestamptz,
                  notes text NOT NULL DEFAULT '',
                  PRIMARY KEY (corpus, version))""")
            await c.execute(f"""
                CREATE TABLE IF NOT EXISTS {s}.document (
                  corpus text NOT NULL,
                  doc_id text NOT NULL,
                  source_id text NOT NULL,
                  url text NOT NULL,
                  title text NOT NULL DEFAULT '',
                  language text NOT NULL DEFAULT 'und',
                  content_type text NOT NULL DEFAULT '',
                  content_hash text NOT NULL DEFAULT '',
                  simhash bigint NOT NULL DEFAULT 0,
                  published_at timestamptz,
                  modified_at timestamptz,
                  ocr boolean NOT NULL DEFAULT false,
                  authority real NOT NULL DEFAULT 1,
                  facets jsonb NOT NULL DEFAULT '{{}}',
                  attributes jsonb NOT NULL DEFAULT '{{}}',
                  status text NOT NULL DEFAULT 'active',
                  superseded_by text,
                  etag text NOT NULL DEFAULT '',
                  last_modified text NOT NULL DEFAULT '',
                  blocks jsonb NOT NULL DEFAULT '[]',
                  first_seen timestamptz NOT NULL DEFAULT now(),
                  last_seen timestamptz NOT NULL DEFAULT now(),
                  last_changed timestamptz NOT NULL DEFAULT now(),
                  last_run text NOT NULL DEFAULT '',
                  missed_runs int NOT NULL DEFAULT 0,
                  PRIMARY KEY (corpus, doc_id))""")
            await c.execute(f"CREATE INDEX IF NOT EXISTS document_source_idx ON {s}.document (corpus, source_id)")
            # Which content of each document an index version holds: the index step works from this (documents
            # missing here, or indexed at another content hash), not from a crawl's in-memory list, so a crawl that
            # dies part-way loses nothing.
            await c.execute(f"""
                CREATE TABLE IF NOT EXISTS {s}.indexed_document (
                  corpus text NOT NULL,
                  version int NOT NULL,
                  doc_id text NOT NULL,
                  content_hash text NOT NULL,
                  chunks int NOT NULL DEFAULT 0,
                  indexed_at timestamptz NOT NULL DEFAULT now(),
                  PRIMARY KEY (corpus, version, doc_id))""")
            await c.execute(f"""
                CREATE TABLE IF NOT EXISTS {s}.chunk (
                  index_key text NOT NULL,
                  chunk_id text NOT NULL,
                  doc_id text NOT NULL,
                  ordinal int NOT NULL,
                  text text NOT NULL,
                  embed_text text NOT NULL,
                  heading_path text[] NOT NULL DEFAULT '{{}}',
                  kind text NOT NULL DEFAULT 'paragraph',
                  page_start int,
                  page_end int,
                  tokens int NOT NULL DEFAULT 0,
                  language text NOT NULL DEFAULT 'und',
                  url text NOT NULL DEFAULT '',
                  title text NOT NULL DEFAULT '',
                  published_at timestamptz,
                  authority real NOT NULL DEFAULT 1,
                  facets jsonb NOT NULL DEFAULT '{{}}',
                  superseded boolean NOT NULL DEFAULT false,
                  embedding vector NOT NULL,
                  sparse sparsevec,
                  tsv tsvector NOT NULL,
                  PRIMARY KEY (index_key, chunk_id)
                ) PARTITION BY LIST (index_key)""")

    async def ensure_corpus(self, corpus: str, profile: dict) -> None:
        async with self.pool.acquire() as c:
            await c.execute(
                f"""INSERT INTO {self.s}.corpus (name, profile) VALUES ($1, $2::jsonb)
                    ON CONFLICT (name) DO UPDATE SET profile = EXCLUDED.profile, updated_at = now()""",
                corpus, json.dumps(profile, default=str))

    # ------------------------------------------------------------------------- documents
    async def known_documents(self, corpus: str, source_id: str) -> Dict[str, dict]:
        async with self.pool.acquire() as c:
            rows = await c.fetch(
                f"""SELECT url, doc_id, content_hash, etag, last_modified, status, missed_runs,
                           coalesce(attributes ->> 'raw_hash', '') AS raw_hash,
                           (attributes ->> 'duplicate_of') IS NOT NULL AS duplicate,
                           attributes ->> '{BY_HAND}' AS by_hand
                    FROM {self.s}.document WHERE corpus = $1 AND source_id = $2""", corpus, source_id)
        return {r["url"]: {**dict(r), "by_hand": json.loads(r["by_hand"] or "{}")} for r in rows}

    async def save_document(self, doc: DocumentRecord, *, etag: str = "", last_modified: str = "",
                            run_id: str = "") -> None:
        blocks = json.dumps([b.model_dump(mode="json", exclude_none=True) for b in doc.blocks], ensure_ascii=False)
        async with self.pool.acquire() as c:
            await c.execute(
                f"""INSERT INTO {self.s}.document AS d (corpus, doc_id, source_id, url, title, language, content_type,
                        content_hash, simhash, published_at, modified_at, ocr, authority, facets, attributes, status,
                        superseded_by, etag, last_modified, blocks, last_run, missed_runs)
                    VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14::jsonb,$15::jsonb,$16,$17,$18,$19,
                            $20::jsonb,$21,0)
                    ON CONFLICT (corpus, doc_id) DO UPDATE SET
                        url = EXCLUDED.url, title = EXCLUDED.title, language = EXCLUDED.language,
                        content_type = EXCLUDED.content_type, simhash = EXCLUDED.simhash,
                        published_at = EXCLUDED.published_at, modified_at = EXCLUDED.modified_at, ocr = EXCLUDED.ocr,
                        authority = EXCLUDED.authority, facets = EXCLUDED.facets, attributes = EXCLUDED.attributes,
                        status = EXCLUDED.status, superseded_by = EXCLUDED.superseded_by, etag = EXCLUDED.etag,
                        last_modified = EXCLUDED.last_modified, blocks = EXCLUDED.blocks,
                        last_changed = CASE WHEN d.content_hash IS DISTINCT FROM EXCLUDED.content_hash
                                            THEN now() ELSE d.last_changed END,
                        content_hash = EXCLUDED.content_hash,
                        last_seen = now(), last_run = EXCLUDED.last_run, missed_runs = 0""",
                doc.corpus, doc.doc_id, doc.source_id, doc.url, doc.title, doc.language, doc.content_type,
                doc.content_hash, doc.simhash, doc.published_at, doc.modified_at, doc.ocr, doc.authority,
                json.dumps(doc.facets, ensure_ascii=False), json.dumps(doc.attributes, ensure_ascii=False, default=str),
                doc.status.value, doc.superseded_by, etag, last_modified, blocks, run_id)

    async def touch_documents(self, corpus: str, doc_ids: Iterable[str], run_id: str) -> None:
        ids = list(doc_ids)
        if not ids:
            return
        async with self.pool.acquire() as c:
            await c.execute(
                f"""UPDATE {self.s}.document SET last_seen = now(), last_run = $3, missed_runs = 0
                    WHERE corpus = $1 AND doc_id = ANY($2::text[])""", corpus, ids, run_id)

    async def load_document(self, corpus: str, doc_id: str) -> Optional[DocumentRecord]:
        async with self.pool.acquire() as c:
            r = await c.fetchrow(f"SELECT * FROM {self.s}.document WHERE corpus = $1 AND doc_id = $2", corpus, doc_id)
        if not r:
            return None
        return DocumentRecord(
            corpus=r["corpus"], doc_id=r["doc_id"], source_id=r["source_id"], url=r["url"], title=r["title"],
            language=r["language"], content_type=r["content_type"], published_at=r["published_at"],
            modified_at=r["modified_at"], content_hash=r["content_hash"], simhash=r["simhash"], ocr=r["ocr"],
            authority=r["authority"], facets=json.loads(r["facets"]), attributes=json.loads(r["attributes"]),
            status=DocumentStatus(r["status"]), superseded_by=r["superseded_by"],
            blocks=[Block.model_validate(b) for b in json.loads(r["blocks"])])

    async def labelled_documents(self, corpus: str, source_id: Optional[str] = None) -> List[dict]:
        async with self.pool.acquire() as c:
            rows = await c.fetch(
                f"""SELECT doc_id, source_id, url, title, facets, attributes ->> '{BY_HAND}' AS by_hand
                    FROM {self.s}.document WHERE corpus = $1 AND status <> 'withdrawn'
                      AND ($2::text IS NULL OR source_id = $2)""", corpus, source_id)
        return [{**dict(r), "facets": json.loads(r["facets"]), "by_hand": json.loads(r["by_hand"] or "{}")}
                for r in rows]

    async def set_facets(self, corpus: str, facets: Dict[str, Dict[str, List[str]]]) -> None:
        if not facets:
            return
        ids, values = list(facets), [json.dumps(v, ensure_ascii=False) for v in facets.values()]
        new = "unnest($2::text[], $3::text[]) AS n(doc_id, facets)"
        async with self.pool.acquire() as c, c.transaction():
            await c.execute(f"UPDATE {self.s}.document d SET facets = n.facets::jsonb FROM {new} "
                            f"WHERE d.corpus = $1 AND d.doc_id = n.doc_id", corpus, ids, values)
            for v in await c.fetch(f"SELECT version FROM {self.s}.index_version WHERE corpus = $1", corpus):
                await c.execute(f"UPDATE {self.s}.chunk p SET facets = n.facets::jsonb FROM {new} "
                                f"WHERE p.index_key = $1 AND p.doc_id = n.doc_id",
                                _index_key(corpus, v["version"]), ids, values)

    async def set_label_by_hand(self, corpus: str, doc_id: str, name: str, value: Optional[str]) -> bool:
        async with self.pool.acquire() as c, c.transaction():
            r = await c.fetchrow(f"SELECT attributes ->> '{BY_HAND}' AS by_hand FROM {self.s}.document "
                                 f"WHERE corpus = $1 AND doc_id = $2 FOR UPDATE", corpus, doc_id)
            if r is None:
                return False
            kept = {k: v for k, v in json.loads(r["by_hand"] or "{}").items() if k != name}
            await c.execute(f"UPDATE {self.s}.document SET attributes = attributes || "
                            f"jsonb_build_object('{BY_HAND}', $3::jsonb) WHERE corpus = $1 AND doc_id = $2",
                            corpus, doc_id, json.dumps({**kept, name: value} if value else kept, ensure_ascii=False))
        return True

    async def find_near_duplicate(self, corpus: str, simhash: int, *, exclude_doc_id: str,
                                  max_distance: int = 3) -> Optional[str]:
        if not simhash:
            return None
        async with self.pool.acquire() as c:
            r = await c.fetchrow(
                f"""SELECT doc_id, bit_count((simhash # $2)::bit(64)) AS d FROM {self.s}.document
                    WHERE corpus = $1 AND doc_id <> $3 AND status = 'active'
                      AND (attributes ->> 'duplicate_of') IS NULL
                      AND bit_count((simhash # $2)::bit(64)) <= $4
                    ORDER BY d, authority DESC, first_seen LIMIT 1""",
                corpus, simhash, exclude_doc_id, max_distance)
        return r["doc_id"] if r else None

    async def mark_missing(self, corpus: str, source_id: str, run_id: str, *, withdraw_after: int) -> List[str]:
        async with self.pool.acquire() as c, c.transaction():
            await c.execute(
                f"""UPDATE {self.s}.document SET missed_runs = missed_runs + 1
                    WHERE corpus = $1 AND source_id = $2 AND status <> 'withdrawn' AND last_run <> $3""",
                corpus, source_id, run_id)
            rows = await c.fetch(
                f"""UPDATE {self.s}.document SET status = 'withdrawn'
                    WHERE corpus = $1 AND source_id = $2 AND status <> 'withdrawn' AND missed_runs >= $3
                    RETURNING doc_id""", corpus, source_id, withdraw_after)
        return [r["doc_id"] for r in rows]

    async def active_document_ids(self, corpus: str, source_id: Optional[str] = None) -> List[str]:
        async with self.pool.acquire() as c:
            rows = await c.fetch(
                f"""SELECT doc_id FROM {self.s}.document
                    WHERE corpus = $1 AND status <> 'withdrawn' AND ($2::text IS NULL OR source_id = $2)
                      AND (attributes ->> 'duplicate_of') IS NULL
                    ORDER BY doc_id""", corpus, source_id)
        return [r["doc_id"] for r in rows]

    async def unindexed_document_ids(self, corpus: str, version: int, source_id: Optional[str] = None,
                                     limit: Optional[int] = None) -> List[str]:
        async with self.pool.acquire() as c:
            rows = await c.fetch(
                f"""SELECT d.doc_id FROM {self.s}.document d
                    LEFT JOIN {self.s}.indexed_document i
                      ON i.corpus = d.corpus AND i.version = $2 AND i.doc_id = d.doc_id
                    WHERE d.corpus = $1 AND d.status <> 'withdrawn' AND ($3::text IS NULL OR d.source_id = $3)
                      AND (d.attributes ->> 'duplicate_of') IS NULL
                      AND (i.doc_id IS NULL OR i.content_hash <> d.content_hash)
                    ORDER BY d.last_changed, d.doc_id LIMIT $4""", corpus, version, source_id, limit)
        return [r["doc_id"] for r in rows]

    async def _mark_indexed(self, c, corpus: str, version: int, doc_id: str, chunks: int) -> None:
        await c.execute(
            f"""INSERT INTO {self.s}.indexed_document (corpus, version, doc_id, content_hash, chunks)
                SELECT corpus, $2, doc_id, content_hash, $4 FROM {self.s}.document WHERE corpus = $1 AND doc_id = $3
                ON CONFLICT (corpus, version, doc_id) DO UPDATE SET content_hash = EXCLUDED.content_hash,
                    chunks = EXCLUDED.chunks, indexed_at = now()""", corpus, version, doc_id, chunks)

    async def mark_indexed(self, corpus: str, version: int, doc_id: str, chunks: int = 0) -> None:
        async with self.pool.acquire() as c:
            await self._mark_indexed(c, corpus, version, doc_id, chunks)

    # ------------------------------------------------------------------------- index versions
    @staticmethod
    def _version(r) -> IndexVersion:
        return IndexVersion(corpus=r["corpus"], version=r["version"], status=IndexStatus(r["status"]),
                            embed_model=r["embed_model"], dim=r["dim"], sparse_dim=r["sparse_dim"],
                            chunk_count=r["chunk_count"], created_at=r["created_at"], promoted_at=r["promoted_at"],
                            notes=r["notes"])

    async def create_version(self, corpus: str, *, embed_model: str, dim: int, sparse_dim: int = 0,
                             notes: str = "") -> IndexVersion:
        async with self.pool.acquire() as c, c.transaction():
            await c.execute("SELECT pg_advisory_xact_lock(hashtext($1))", f"kb-version:{corpus}")
            return await self._create_version(c, corpus, embed_model=embed_model, dim=dim, sparse_dim=sparse_dim,
                                              notes=notes)

    async def _create_version(self, c, corpus: str, *, embed_model: str, dim: int, sparse_dim: int,
                              notes: str) -> IndexVersion:
        s = self.s
        nxt = await c.fetchval(f"SELECT coalesce(max(version), 0) + 1 FROM {s}.index_version WHERE corpus = $1",
                               corpus)
        part, key = _partition(corpus, nxt), _index_key(corpus, nxt)
        await c.execute(f"CREATE TABLE {s}.{part} PARTITION OF {s}.chunk FOR VALUES IN ('{key}')")
        await c.execute(f"CREATE INDEX {part}_dense ON {s}.{part} "
                        f"USING hnsw ((embedding::vector({int(dim)})) vector_cosine_ops)")
        if sparse_dim:
            await c.execute(f"CREATE INDEX {part}_sparse ON {s}.{part} "
                            f"USING hnsw ((sparse::sparsevec({int(sparse_dim)})) sparsevec_ip_ops)")
        await c.execute(f"CREATE INDEX {part}_tsv ON {s}.{part} USING gin (tsv)")
        await c.execute(f"CREATE INDEX {part}_facets ON {s}.{part} USING gin (facets jsonb_path_ops)")
        await c.execute(f"CREATE INDEX {part}_doc ON {s}.{part} (doc_id)")
        r = await c.fetchrow(
            f"""INSERT INTO {s}.index_version (corpus, version, status, embed_model, dim, sparse_dim, notes)
                VALUES ($1, $2, 'building', $3, $4, $5, $6) RETURNING *""",
            corpus, nxt, embed_model, dim, sparse_dim, notes)
        return self._version(r)

    async def ensure_live_version(self, corpus: str, *, embed_model: str, dim: int, sparse_dim: int = 0,
                                  notes: str = "first build") -> IndexVersion:
        """The live version, or a first one created and promoted under the corpus lock: two crawls of one corpus
        starting together get the same version instead of one each."""
        s = self.s
        async with self.pool.acquire() as c, c.transaction():
            await c.execute("SELECT pg_advisory_xact_lock(hashtext($1))", f"kb-version:{corpus}")
            r = await c.fetchrow(
                f"""SELECT v.* FROM {s}.corpus k JOIN {s}.index_version v
                      ON v.corpus = k.name AND v.version = k.live_version WHERE k.name = $1""", corpus)
            if r:
                return self._version(r)
            v = await self._create_version(c, corpus, embed_model=embed_model, dim=dim, sparse_dim=sparse_dim,
                                           notes=notes)
            return await self._promote(c, corpus, v.version)

    async def live_version(self, corpus: str) -> Optional[IndexVersion]:
        async with self.pool.acquire() as c:
            r = await c.fetchrow(
                f"""SELECT v.* FROM {self.s}.corpus k JOIN {self.s}.index_version v
                      ON v.corpus = k.name AND v.version = k.live_version WHERE k.name = $1""", corpus)
        return self._version(r) if r else None

    async def list_versions(self, corpus: str) -> List[IndexVersion]:
        async with self.pool.acquire() as c:
            rows = await c.fetch(f"SELECT * FROM {self.s}.index_version WHERE corpus = $1 ORDER BY version", corpus)
        return [self._version(r) for r in rows]

    async def promote(self, corpus: str, version: int) -> IndexVersion:
        async with self.pool.acquire() as c, c.transaction():
            await c.execute("SELECT pg_advisory_xact_lock(hashtext($1))", f"kb-version:{corpus}")
            return await self._promote(c, corpus, version)

    async def _promote(self, c, corpus: str, version: int) -> IndexVersion:
        s = self.s
        status = await c.fetchval(f"SELECT status FROM {s}.index_version WHERE corpus = $1 AND version = $2",
                                  corpus, version)
        if status is None:
            raise KeyError(f"{corpus} has no index version {version}")
        if status == IndexStatus.FAILED.value:
            raise ValueError(f"{corpus} v{version} failed to build and cannot go live")
        current = await c.fetchval(f"SELECT live_version FROM {s}.corpus WHERE name = $1", corpus)
        if current == version:
            r = await c.fetchrow(f"SELECT * FROM {s}.index_version WHERE corpus = $1 AND version = $2",
                                 corpus, version)
            return self._version(r)
        await c.execute(f"""UPDATE {s}.index_version SET status = 'retired'
                            WHERE corpus = $1 AND version = $2""", corpus, current)
        r = await c.fetchrow(
            f"""UPDATE {s}.index_version SET status = 'live', promoted_at = now()
                WHERE corpus = $1 AND version = $2 RETURNING *""", corpus, version)
        await c.execute(f"""UPDATE {s}.corpus SET live_version = $2, previous_version = $3, updated_at = now()
                            WHERE name = $1""", corpus, version, current)
        return self._version(r)

    async def rollback(self, corpus: str) -> IndexVersion:
        async with self.pool.acquire() as c:
            prev = await c.fetchval(f"SELECT previous_version FROM {self.s}.corpus WHERE name = $1", corpus)
        if not prev:
            raise ValueError(f"{corpus} has no previous index version to roll back to")
        return await self.promote(corpus, prev)

    async def drop_version(self, corpus: str, version: int) -> None:
        s = self.s
        async with self.pool.acquire() as c, c.transaction():
            await c.execute("SELECT pg_advisory_xact_lock(hashtext($1))", f"kb-version:{corpus}")
            live = await c.fetchval(f"SELECT live_version FROM {s}.corpus WHERE name = $1", corpus)
            if live == version:
                raise ValueError(f"{corpus} v{version} is live; promote another version first")
            await c.execute(f"DROP TABLE IF EXISTS {s}.{_partition(corpus, version)}")
            await c.execute(f"DELETE FROM {s}.index_version WHERE corpus = $1 AND version = $2", corpus, version)
            await c.execute(f"DELETE FROM {s}.indexed_document WHERE corpus = $1 AND version = $2", corpus, version)
            await c.execute(f"""UPDATE {s}.corpus SET previous_version = NULL
                                WHERE name = $1 AND previous_version = $2""", corpus, version)

    async def mark_version(self, corpus: str, version: int, status: IndexStatus) -> None:
        async with self.pool.acquire() as c:
            await c.execute(f"UPDATE {self.s}.index_version SET status = $3 WHERE corpus = $1 AND version = $2",
                            corpus, version, status.value)

    # ------------------------------------------------------------------------- chunks
    async def _text_config(self, c, corpus: str) -> str:
        cfg = await c.fetchval(
            f"SELECT profile -> 'retrieval' ->> 'keyword_language' FROM {self.s}.corpus WHERE name = $1", corpus)
        return cfg if cfg and _TS_CONFIG.match(cfg) else "simple"

    async def replace_document_chunks(self, corpus: str, version: int, doc_id: str,
                                      chunks: Sequence[Chunk], embeddings: Sequence[Embedding]) -> int:
        if len(chunks) != len(embeddings):
            raise ValueError("one embedding per chunk")
        s, key = self.s, _index_key(corpus, version)
        async with self.pool.acquire() as c, c.transaction():
            v = await c.fetchrow(f"SELECT dim, sparse_dim FROM {s}.index_version WHERE corpus = $1 AND version = $2",
                                 corpus, version)
            if not v:
                raise KeyError(f"{corpus} has no index version {version}")
            cfg = await self._text_config(c, corpus)
            removed = await c.fetchval(
                f"WITH d AS (DELETE FROM {s}.chunk WHERE index_key = $1 AND doc_id = $2 RETURNING 1) "
                f"SELECT count(*) FROM d", key, doc_id)
            rows = []
            for ch, emb in zip(chunks, embeddings):
                if len(emb.dense) != v["dim"]:
                    raise ValueError(f"embedding has {len(emb.dense)} dimensions, index v{version} expects {v['dim']}")
                sparse = sparse_literal(emb.sparse, v["sparse_dim"]) if (v["sparse_dim"] and emb.sparse) else None
                rows.append((key, ch.chunk_id, ch.doc_id, ch.ordinal, ch.text, ch.embed_text, ch.heading_path,
                             ch.kind.value, ch.page_start, ch.page_end, ch.tokens, ch.language, ch.url, ch.title,
                             ch.published_at, ch.authority, json.dumps(ch.facets, ensure_ascii=False),
                             vector_literal(emb.dense), sparse,
                             " ".join([ch.title] + ch.heading_path + [ch.text])))
            if rows:
                await c.executemany(
                    f"""INSERT INTO {s}.chunk (index_key, chunk_id, doc_id, ordinal, text, embed_text, heading_path,
                            kind, page_start, page_end, tokens, language, url, title, published_at, authority, facets,
                            embedding, sparse, tsv)
                        VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17::jsonb,
                                $18::text::vector, $19::text::sparsevec, to_tsvector('{cfg}', $20))""", rows)
            await c.execute(
                f"""UPDATE {s}.index_version SET chunk_count = greatest(0, chunk_count - $3 + $4)
                    WHERE corpus = $1 AND version = $2""", corpus, version, removed, len(rows))
            await self._mark_indexed(c, corpus, version, doc_id, len(rows))
        return len(rows)

    async def delete_document_chunks(self, corpus: str, version: int, doc_id: str) -> int:
        s, key = self.s, _index_key(corpus, version)
        async with self.pool.acquire() as c, c.transaction():
            removed = await c.fetchval(
                f"WITH d AS (DELETE FROM {s}.chunk WHERE index_key = $1 AND doc_id = $2 RETURNING 1) "
                f"SELECT count(*) FROM d", key, doc_id)
            await c.execute(f"""UPDATE {s}.index_version SET chunk_count = greatest(0, chunk_count - $3)
                                WHERE corpus = $1 AND version = $2""", corpus, version, removed)
            await c.execute(f"DELETE FROM {s}.indexed_document WHERE corpus = $1 AND version = $2 AND doc_id = $3",
                            corpus, version, doc_id)
        return removed

    async def set_superseded(self, corpus: str, version: int, doc_id: str, superseded: bool) -> None:
        async with self.pool.acquire() as c:
            await c.execute(f"UPDATE {self.s}.chunk SET superseded = $3 WHERE index_key = $1 AND doc_id = $2",
                            _index_key(corpus, version), doc_id, superseded)

    # ------------------------------------------------------------------------- search
    _COLS = ("chunk_id, doc_id, ordinal, text, embed_text, heading_path, kind, page_start, page_end, tokens, language, "
             "url, title, published_at, authority, facets, superseded")

    @staticmethod
    def _filters(q: SearchQuery, params: List[Any]) -> str:
        """SQL conditions for facets (any of the given values), dates and superseded documents."""
        parts = []
        for name, values in (q.filters or {}).items():
            if not values or not _IDENT.match(name):
                continue
            params.append(list(values))
            parts.append(f"(facets -> '{name}') ?| ${len(params)}::text[]")
        if q.published_after:
            params.append(q.published_after)
            parts.append(f"published_at >= ${len(params)}")
        if q.published_before:
            params.append(q.published_before)
            parts.append(f"published_at <= ${len(params)}")
        if not q.include_superseded:
            parts.append("NOT superseded")
        return (" AND " + " AND ".join(parts)) if parts else ""

    @staticmethod
    def _hit(r, corpus: str, metric: str, score: float) -> Hit:
        chunk = Chunk(chunk_id=r["chunk_id"], doc_id=r["doc_id"], corpus=corpus, ordinal=r["ordinal"],
                      text=r["text"], embed_text=r["embed_text"], heading_path=list(r["heading_path"] or []),
                      kind=BlockKind(r["kind"]), page_start=r["page_start"], page_end=r["page_end"],
                      tokens=r["tokens"], language=r["language"], url=r["url"], title=r["title"],
                      published_at=r["published_at"], authority=r["authority"], facets=json.loads(r["facets"]))
        return Hit(chunk=chunk, scores={metric: float(score)}, superseded=r["superseded"])

    async def search_dense(self, query: SearchQuery, version: IndexVersion, vector: List[float], k: int) -> List[Hit]:
        params: List[Any] = [vector_literal(vector), _index_key(query.corpus, version.version)]
        where = self._filters(query, params)
        params.append(int(k))
        dim = int(version.dim)
        sql = (f"SELECT {self._COLS}, embedding::vector({dim}) <=> $1::text::vector({dim}) AS dist "
               f"FROM {self.s}.chunk WHERE index_key = $2{where} ORDER BY dist LIMIT ${len(params)}")
        async with self.pool.acquire() as c, c.transaction():
            await c.execute("SELECT set_config('hnsw.ef_search', $1, true)", str(max(64, 2 * k)))
            await c.execute("SELECT set_config('hnsw.iterative_scan', 'relaxed_order', true)")
            rows = await c.fetch(sql, *params)
        return [self._hit(r, query.corpus, "dense", 1.0 - float(r["dist"])) for r in rows]

    async def search_sparse(self, query: SearchQuery, version: IndexVersion, weights: Dict[int, float],
                            k: int) -> List[Hit]:
        if not version.sparse_dim or not weights:
            return []
        sd = int(version.sparse_dim)
        params: List[Any] = [sparse_literal(weights, sd), _index_key(query.corpus, version.version)]
        where = self._filters(query, params)
        params.append(int(k))
        sql = (f"SELECT {self._COLS}, sparse::sparsevec({sd}) <#> $1::text::sparsevec({sd}) AS neg_ip "
               f"FROM {self.s}.chunk WHERE index_key = $2 AND sparse IS NOT NULL{where} "
               f"ORDER BY neg_ip LIMIT ${len(params)}")
        async with self.pool.acquire() as c, c.transaction():
            await c.execute("SELECT set_config('hnsw.iterative_scan', 'relaxed_order', true)")
            rows = await c.fetch(sql, *params)
        return [self._hit(r, query.corpus, "sparse", -float(r["neg_ip"])) for r in rows]

    async def search_keyword(self, query: SearchQuery, version: IndexVersion, k: int,
                             text_config: str = "simple") -> List[Hit]:
        terms = keyword_terms(query.text)
        if not terms:
            return []
        cfg = text_config if _TS_CONFIG.match(text_config or "") else "simple"
        params: List[Any] = [terms, _index_key(query.corpus, version.version)]
        where = self._filters(query, params)
        params.append(int(k))
        # any of the terms may match; ts_rank_cd rewards passages that contain more of them, closer together
        sql = (f"SELECT {self._COLS}, ts_rank_cd(tsv, q.query, 1) AS rank FROM {self.s}.chunk, "
               f"(SELECT to_tsquery('{cfg}', string_agg(quote_literal(t), ' | ')) AS query "
               f" FROM unnest($1::text[]) AS t) AS q "
               f"WHERE index_key = $2 AND q.query IS NOT NULL AND tsv @@ q.query{where} "
               f"ORDER BY rank DESC LIMIT ${len(params)}")
        async with self.pool.acquire() as c:
            rows = await c.fetch(sql, *params)
        return [self._hit(r, query.corpus, "keyword", float(r["rank"])) for r in rows]
