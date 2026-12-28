"""Vector embeddings for semantic vault search — Ollama-native.

Embeddings run locally via Ollama's ``POST /api/embed`` endpoint. No fastembed,
no Hugging Face Hub, no tokenizers — only ``httpx`` (BSD-3) and the Python
standard library. Vectors are stored in SQLite alongside the FTS5 index.

The default model is ``bge-m3`` (multilingual, 1024-dim). The user pulls it
via ``ollama pull bge-m3`` (one-time, ~1.2 GB on disk) — the server never
downloads model weights autonomously.

Hybrid search: 70% vector similarity + 30% FTS5 keyword. Both flavors
fall back to FTS5-only when Ollama isn't reachable, surfaced as
``EmbeddingsUnavailable`` so callers can render a clear capability state.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import math
import struct
from collections.abc import Iterable, Sequence
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import aiosqlite
import httpx

from agntspace.llm.ollama_discovery import OLLAMA_BASE
from agntspace.security.vault_privacy import private_result
from agntspace.vault.message_docs import (
    MESSAGE_DOC_PREFIX,
    chunked,
    message_doc_id,
    orphan_message_docs,
)
from agntspace.vault.reader import VaultReader

log = logging.getLogger(__name__)

# ── Defaults ──────────────────────────────────────────────────────────────
# Ollama's default listen address. Matches llm/ollama_discovery.OLLAMA_BASE
# but we avoid the cross-module import to keep embeddings independent of
# the LLM provider layer.
DEFAULT_OLLAMA_BASE = OLLAMA_BASE

# bge-m3 is the multilingual SOTA embedding model available from Ollama
# via `ollama pull bge-m3`. 1024-dim, supports 100+ languages, handles
# cross-language queries natively. Users can override via
# AGNT_EMBED_MODEL env var or by passing model= to VaultEmbeddings.
DEFAULT_EMBED_MODEL = "bge-m3"

# Stable identifier stored in search_meta.embed_model so a model switch
# (e.g. bge-m3 → nomic-embed-text) wipes old vectors on next boot.
def _model_identity(model_name: str) -> str:
    return f"ollama:{model_name}"


def _same_model(stored: str, current_identity: str) -> bool:
    """Does a stored ``search_meta.embed_model`` value describe the same model?

    Tolerates the two forms that have been written to this key: the bare name
    (``"bge-m3"``, stamped by ``infra.search_db.init_search_schema``) and the
    provider-qualified identity (``"ollama:bge-m3"``, stamped here). A bare
    value is folded UP to the identity form — never the reverse, so a genuine
    provider change would still register as a swap.

    Getting this wrong is expensive in one direction only: a false "changed"
    wipes every vector and costs a full background re-embed, while a false
    "same" leaves vectors that the next real swap will clear anyway.
    """
    if stored == current_identity:
        return True
    return ":" not in stored and _model_identity(stored) == current_identity


CHUNK_SIZE = 500  # arch:deterministic -- bge-m3 has a 512-token sequence ceiling and tokenization expands ~1.3x; 500 chars is the structurally safe upper bound for text that fits in one embedding pass without truncation, not a user-tunable preference
CHUNK_OVERLAP = 50  # arch:deterministic -- 10% overlap is the empirically standard value for sliding-window text embedding to preserve cross-chunk context, fixed by the embedder's input window not by user choice

# ── Activity counters (read by the /api/llm/local-stack UI) ──
# Lightweight per-process telemetry so the Local Stack panel can show the
# "⚡ Active" pulse on bge-m3 when embeddings are flowing. Not persisted —
# these reset on every server restart, which is fine because the UI refreshes
# live while the server is up. Writes are single-assignment + int increment,
# both atomic under the GIL, so no lock is needed.
_total_embed_calls: int = 0
_last_embed_call_iso: str = ""
_last_embed_model: str = ""
_last_embed_batch_size: int = 0

# index_vault() commits every N embedded files so a long re-embed is durable +
# resumable and never holds a multi-hour write lock on the shared DB.
_EMBED_COMMIT_EVERY = 20

# Recall Floor GAP 3 (on-write tier) — how long ``schedule_message_embed``
# waits before draining its pending set. arch:deterministic — this is a
# coalescing window sized by the shape of a chat turn (a user message and its
# assistant reply finalize seconds apart), not a user preference: it exists so
# one turn costs ONE serialized drain instead of N concurrent Ollama calls.
_MESSAGE_EMBED_DEBOUNCE_S = 2.0

# Frontmatter keys that are structural/technical, not user-meaningful text.
# Excluded when textualizing a property-only record (Collections items) so the
# embedding reflects the item's CONTENT (title + properties), not its plumbing.
_FM_SKIP_KEYS = frozenset({  # arch:deterministic — structural frontmatter field NAMES (stable technical identifiers), not content strategy
    "created_at", "updated_at", "date", "slug", "id", "uuid", "author", "agent",
    "properties", "language", "language_policy", "language_policy_source",
    "content_language", "output_language", "secondary_output_language",
})


def _textualize_frontmatter(fm: object) -> str:
    """Build an embeddable text blob from a record's frontmatter.

    Collections items (and any property-only ``.md``) have no prose body but
    carry typed frontmatter — a ``title`` + a ``properties`` dict. Flatten the
    meaningful fields into ``"title\\nkey: value"`` lines so the record can be
    semantically embedded instead of skipped for having an empty body. Returns
    "" when there is nothing meaningful (a file with only structural
    frontmatter stays skipped).
    """
    if not isinstance(fm, dict):
        return ""
    parts: list[str] = []
    title = fm.get("title") or fm.get("name")
    if title:
        parts.append(str(title).strip())
    props = fm.get("properties")
    if isinstance(props, dict):
        for k, v in props.items():
            if v is None or v == "" or isinstance(v, dict | list):
                continue
            parts.append(f"{k}: {v}")
    for k, v in fm.items():
        if k in _FM_SKIP_KEYS or k in ("title", "name"):
            continue
        if v is None or v == "" or isinstance(v, dict | list):
            continue
        parts.append(f"{k}: {v}")
    return "\n".join(parts)


class EmbeddingsUnavailable(RuntimeError):
    """Raised when Ollama isn't reachable OR the embedding model isn't pulled.

    Distinct from generic network errors so API routes can degrade cleanly
    to FTS5 instead of emitting 5xx responses. The message carries the
    exact remediation (``ollama pull bge-m3`` / ``ollama serve``) so the
    capability-indicator UI surface can render an actionable hint.
    """


# ── HTTP adapter ──────────────────────────────────────────────────────────


class OllamaEmbedModel:
    """Thin HTTP adapter matching the ``model.embed(texts)`` contract that
    ``VaultEmbeddings``, ``KnowledgeGraph``, ``EntityRegistry``, and the
    skill loader all rely on.

    The adapter is synchronous because every caller already either runs
    in a sync executor OR uses list(model.embed(...)) eagerly. Switching
    to async would ripple into three layers of calling code for no real
    benefit (embeddings are CPU-bound on the Ollama side; we're just
    doing a blocking HTTP wait).
    """

    def __init__(
        self,
        model: str = DEFAULT_EMBED_MODEL,
        base_url: str = DEFAULT_OLLAMA_BASE,
        *,
        # 60s was a cold-start allowance when the embedding pipeline was a
        # background warm-up task. Now it runs inline on entity resolution
        # (hot path, called from ingest/chat/graph-populate) — a 40s block
        # on bge-m3 cold-start freezes the event loop and makes health
        # probes time out. 8s is still generous for a warm call (~50ms) and
        # short enough that one cold-start trips the EntityRegistry circuit
        # breaker before the server looks hung. Re-tune in config if a
        # heavier model legitimately needs longer warm-up.
        timeout: float = 8.0,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self._timeout = timeout
        # Lazy-built client so tests that never touch the network never
        # open a real socket. Recreated on each call is cheap enough but
        # we cache per-instance for connection reuse on the batch path.
        self._client: httpx.Client | None = None

    def _http(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(timeout=self._timeout)
        return self._client

    def close(self) -> None:
        if self._client is not None:
            try:
                self._client.close()
            except Exception:
                pass
            self._client = None

    def __del__(self) -> None:  # noqa: D105
        self.close()

    def embed(self, texts: Iterable[str]) -> list[list[float]]:
        """Embed a batch of texts. Returns one ``list[float]`` per input.

        Raises:
            EmbeddingsUnavailable: if Ollama isn't reachable or the model
                isn't pulled. Caller should degrade to FTS5-only.
        """
        # Normalize to list so we can len() + iterate deterministically.
        batch = [t if t else " " for t in texts]
        if not batch:
            return []
        # Record per-process activity so the Local Stack UI can show
        # "⚡ Active" on the model that's doing work. Bumped before the
        # network call so a long-running or failing call is visible to
        # the UI (helps diagnose slow Ollama — the exact problem we hit
        # earlier today with bge-m3 cold-start).
        global _total_embed_calls, _last_embed_call_iso, _last_embed_model, _last_embed_batch_size
        _total_embed_calls += 1
        _last_embed_model = self.model
        _last_embed_batch_size = len(batch)
        try:
            from datetime import UTC, datetime
            _last_embed_call_iso = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        except Exception:
            pass
        try:
            resp = self._http().post(
                f"{self.base_url}/api/embed",
                # keep_alive pins the embedding model in memory for 15 min after
                # each call so a full-vault re-embed (thousands of rapid calls)
                # doesn't get its model evicted every time a background job loads
                # a DIFFERENT Ollama model (qwen/gemma/llama) — the eviction +
                # reload window is exactly when the runner refuses connections
                # (HTTP 400 "tokenize dial refused") and the embed fails. Also
                # keeps follow-up search queries warm. (Ollama can still evict
                # under hard memory pressure; then reduce concurrent model use.)
                json={"model": self.model, "input": batch, "keep_alive": "15m"},
            )
        except httpx.ConnectError as exc:
            raise EmbeddingsUnavailable(
                f"Ollama is not reachable at {self.base_url}. "
                f"Start it with `ollama serve`."
            ) from exc
        except httpx.HTTPError as exc:
            raise EmbeddingsUnavailable(
                f"Ollama request failed: {exc}"
            ) from exc

        if resp.status_code == 404:
            # Ollama returns 404 when the model isn't pulled locally.
            raise EmbeddingsUnavailable(
                f"Embedding model `{self.model}` not installed in Ollama. "
                f"Pull it with `ollama pull {self.model}`."
            )
        if resp.status_code >= 400:
            raise EmbeddingsUnavailable(
                f"Ollama /api/embed returned {resp.status_code}: "
                f"{resp.text[:200]}"
            )

        try:
            data = resp.json()
        except ValueError as exc:
            raise EmbeddingsUnavailable(
                f"Ollama /api/embed returned non-JSON: {resp.text[:200]}"
            ) from exc

        vectors = data.get("embeddings")
        if vectors is None:
            # Single-input API may return "embedding" (singular)
            single = data.get("embedding")
            if single is not None:
                vectors = [single]
        if not isinstance(vectors, list) or len(vectors) != len(batch):
            raise EmbeddingsUnavailable(
                f"Ollama /api/embed returned unexpected shape: "
                f"expected {len(batch)} vectors, got {type(vectors).__name__}"
            )
        # Force float — Ollama returns JSON numbers which may be int 0
        # on degenerate inputs.
        return [[float(x) for x in vec] for vec in vectors]

    def health(self) -> dict:
        """Quick probe: is Ollama up AND is the model installed.

        Returns ``{"ready": bool, "reason": str, "model": str, "base_url": str}``.
        Never raises. Used by the capability-indicator surface so the UI
        can render "semantic search enabled / falling back to keyword".
        """
        base = {"ready": False, "model": self.model, "base_url": self.base_url}
        try:
            resp = self._http().get(f"{self.base_url}/api/tags", timeout=2.0)
        except httpx.HTTPError as exc:
            return {**base, "reason": f"ollama_unreachable:{type(exc).__name__}"}
        if resp.status_code != 200:
            return {**base, "reason": f"tags_http_{resp.status_code}"}
        try:
            installed = {
                (m.get("name") or m.get("model") or "").lower()
                for m in resp.json().get("models", [])
            }
        except ValueError:
            return {**base, "reason": "tags_invalid_json"}
        # Match by bare model name OR the :latest tag Ollama often appends.
        wanted = self.model.lower()
        if wanted in installed or f"{wanted}:latest" in installed or any(
            n.startswith(f"{wanted}:") for n in installed
        ):
            return {**base, "ready": True, "reason": "ok"}
        return {**base, "reason": f"model_not_pulled:{self.model}"}


# ── Pure-Python vector math (no numpy) ────────────────────────────────────


def _cosine(u: list[float], v: list[float]) -> float:
    """Cosine similarity for two equal-length vectors.

    Returns 0.0 when either norm is zero. Pure Python so we don't pull
    numpy (BSD but avoided to keep the embeddings layer MIT-only).
    For 1024-dim vectors over a few thousand entities this runs in well
    under a second on CPython; switch to numpy only if profiling says so.
    """
    if not u or not v or len(u) != len(v):
        return 0.0
    dot = 0.0
    nu = 0.0
    nv = 0.0
    for a, b in zip(u, v):
        dot += a * b
        nu += a * a
        nv += b * b
    if nu <= 0.0 or nv <= 0.0:
        return 0.0
    return dot / (math.sqrt(nu) * math.sqrt(nv))


def _vec_to_bytes(vec: list[float]) -> bytes:
    """Pack vector as little-endian float32. Matches numpy's .tobytes()
    layout so previously-stored vectors (if any) decode identically."""
    return struct.pack(f"<{len(vec)}f", *vec)


def _bytes_to_vec(data: bytes) -> list[float]:
    """Unpack float32 LE bytes into a list[float]. Silently returns [] on
    a corrupt row rather than crashing a search."""
    n, rem = divmod(len(data), 4)
    if rem != 0 or n == 0:
        return []
    return list(struct.unpack(f"<{n}f", data))


# ── Public service ────────────────────────────────────────────────────────


class VaultEmbeddings:
    """Semantic search over vault using Ollama-hosted embeddings."""

    def __init__(
        self,
        db: aiosqlite.Connection,
        vault: VaultReader,
        exclude_dirs: list[str] | None = None,
        *,
        model: str = DEFAULT_EMBED_MODEL,
        base_url: str = DEFAULT_OLLAMA_BASE,
        query_cache: Any = None,
        search_db: aiosqlite.Connection | None = None,
    ) -> None:
        # agntspace.db — retained ONLY as the source of the ``messages`` table
        # (index_messages / embed_one_message read it; orphan detection joins
        # against it). Since the retire it holds no vector substrate:
        # ``vault_embeddings`` is neither read nor written here.
        self._db = db
        self._vault = vault
        self._exclude_dirs = set(exclude_dirs or [])
        self._model_name = model
        self._base_url = base_url
        self._model: OllamaEmbedModel | None = None  # lazy
        # Optional shared EmbeddingQueryCache (P1.4). When wired, query
        # embeddings short-circuit to the cache before hitting Ollama.
        self._query_cache = query_cache
        # vault_search.db — the SOLE vector store. ``vec_chunks`` is the vec0
        # corpus semantic/hybrid search reads; ``vec_index`` is this pipeline's
        # skip-state. A path stale or missing in ``vec_index`` is re-embedded,
        # so an EMPTY store repopulates itself from this pipeline alone — the
        # self-healing property that replaced the backfill the retire deleted.
        # None → this instance cannot index or search (see _store_available).
        self._search_db: aiosqlite.Connection | None = search_db
        # Recall Floor GAP 3 (on-write tier) — pending message ids awaiting a
        # background embed, plus the single drain task that serializes them.
        # A set (not a queue) so a message finalized twice coalesces to one
        # embed, and so one chat turn's user+assistant pair drains together.
        # Only ever touched from the event loop, so no lock is needed.
        self._embed_pending: set[str] = set()
        self._embed_task: asyncio.Task | None = None
        self._embed_debounce_s: float = _MESSAGE_EMBED_DEBOUNCE_S
        # Ephemeral store access for worker/scheduler (no persistent connection
        # allowed: an idle read-mark blocks the web checkpoint TRUNCATE). Reads
        # open a short-lived ro connection per query; index write-throughs open
        # a short-lived rw connection per pass. Boot index passes are web-only;
        # path-mode processes write through only their own runtime mutations.
        self._search_db_path: Path | None = None

    def attach_search_db(self, conn: aiosqlite.Connection | None) -> None:
        """Wire (or clear) the persistent vault_search.db connection after
        construction. Used at boot once the search DB is open + staged.
        Idempotent + safe to call with None."""
        self._search_db = conn

    def attach_search_db_path(self, path: Path | None) -> None:
        """Enable EPHEMERAL store access for worker/scheduler: short-lived
        per-query ro reads + per-pass rw write-throughs against ``path``.
        Ignored while a persistent connection is attached (web). Idempotent +
        safe to call with None."""
        self._search_db_path = path

    def _store_available(self) -> bool:
        return self._search_db is not None or self._search_db_path is not None

    @asynccontextmanager
    async def _store_conn(self, *, readonly: bool = True):
        """Yield the persistent vault_search.db connection (web) or a
        short-lived ephemeral one (worker/scheduler path mode — closed on
        exit). Caller gates on ``_store_available()``; open failures (file not
        yet staged by web) propagate to the caller."""
        if self._search_db is not None:
            yield self._search_db
            return
        from agntspace.infra.search_db import open_search_db_ephemeral
        conn = await open_search_db_ephemeral(self._search_db_path, readonly=readonly)
        try:
            yield conn
        finally:
            await conn.close()

    async def _snapshot_vec_index(self) -> dict[str, str]:
        """Snapshot the per-path skip-state (``vec_index``) once per index
        pass. A failed read degrades to an EMPTY dict — everything counts as
        stale and gets re-embedded (a full repair pass), never a silent skip.
        Callers gate on ``_store_available()`` first."""
        try:
            async with self._store_conn(readonly=True) as conn:
                cur = await conn.execute("SELECT path, content_hash FROM vec_index")
                rows = await cur.fetchall()
                await cur.close()
            return {r[0]: r[1] or "" for r in rows}
        except Exception:
            log.warning(
                "vec_index: failed to snapshot index state — treating every "
                "path as stale (full repair pass)", exc_info=True,
            )
            return {}

    def _get_model(self) -> OllamaEmbedModel:
        """Return (and cache) the Ollama adapter. Does NOT probe the
        network — the first ``.embed(...)`` call will surface
        ``EmbeddingsUnavailable`` if Ollama is down or the model isn't
        pulled. Keeping this method total and cheap preserves the
        shape SkillLoader / KnowledgeGraph / EntityRegistry rely on
        (``embedder._get_model()`` returning an object with ``.embed()``).
        """
        if self._model is None:
            self._model = OllamaEmbedModel(
                model=self._model_name, base_url=self._base_url,
            )
        return self._model

    def health(self) -> dict:
        """Expose the Ollama probe for the capability-indicator surface.

        Returns the same shape as ``OllamaEmbedModel.health()`` plus an
        ``identity`` field the UI can use to distinguish runtime backends
        (stable across model swaps within the same provider family).
        """
        h = self._get_model().health()
        return {**h, "identity": _model_identity(self._model_name)}

    async def init_schema(self) -> None:
        """Wipe vectors when the backing model changes so stale (wrong-dim or
        wrong-space) vectors don't pollute search results.

        The tables themselves are staged by ``infra.search_db`` — this method
        no longer creates any schema of its own (the retire dropped
        ``vault_embeddings`` + ``vault_embedding_meta``). The model identity
        lives in ``search_meta.embed_model``, next to the vectors it describes,
        so a store copied to another machine carries its own provenance.

        **The comparison is normalization-tolerant, and that is load-bearing.**
        Two writers have stamped this key over its life: ``init_search_schema``
        records the BARE model name (``"bge-m3"``) while this method records the
        provider-qualified identity (``"ollama:bge-m3"``). Comparing them raw
        would read as a model swap on the first boot after the retire and wipe
        every vector on every existing vault — 18,311 paths and a ~2.5 h
        background re-embed on the measured live vault, for a model that never
        changed. ``_same_model`` folds a bare name into the identity form before
        comparing, so only a REAL swap wipes.
        """
        if not self._store_available():
            return
        current = _model_identity(self._model_name)
        try:
            async with self._store_conn(readonly=False) as conn:
                cursor = await conn.execute(
                    "SELECT value FROM search_meta WHERE key = 'embed_model'"
                )
                row = await cursor.fetchone()
                stored = row[0] if row else None
                if stored and not _same_model(stored, current):
                    log.warning(
                        "Embedding model changed %s → %s — clearing stale vectors (will re-index)",
                        stored, current,
                    )
                    # Both halves, or the skip-state would claim paths are
                    # embedded while their vectors are gone.
                    try:
                        await conn.execute("DELETE FROM vec_chunks")
                    except Exception:
                        # No vec0 extension on this install — keyword-only mode,
                        # nothing vector-shaped to wipe.
                        log.debug("vec_chunks wipe skipped (vec0 unavailable)", exc_info=True)
                    await conn.execute("DELETE FROM vec_index")
                await conn.execute(
                    "INSERT INTO search_meta(key, value) VALUES('embed_model', ?) "
                    "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                    (current,),
                )
                await conn.commit()
        except Exception:
            log.warning(
                "embeddings.init_schema: model-identity check failed — a model "
                "swap may leave stale vectors until the next successful boot",
                exc_info=True,
            )

    async def index_vault(self) -> int:
        """Index all vault markdown files with embeddings. Returns count.

        Raises ``EmbeddingsUnavailable`` when Ollama is off so callers
        (e.g. /api/search/reindex) can return a clear error instead of
        silently writing no rows.
        """
        if not self._store_available():
            log.warning(
                "embeddings.index_vault: no vault_search.db attached — nothing "
                "embedded. Vectors live exclusively in that store since the "
                "legacy-substrate retire.",
            )
            return 0
        model = self._get_model()
        files = self._vault.list_files(pattern="**/*.md")
        indexed = 0   # files whose batch COMMITTED — the returned count
        pending = 0   # embedded but not yet flushed
        failed = 0    # embedded, flushed, and lost to a failed write
        skipped = 0
        # Mutations for vec_chunks + vec_index, flushed in batches.
        vec_ops: list[tuple] = []
        # The store's own skip-state. A path stale or missing here is
        # re-embedded, so an EMPTY store repopulates from this pass alone and a
        # failed write self-heals on the next one.
        vec_state = await self._snapshot_vec_index()

        for file_path in files:
            if self._vault.paths:
                relative = self._vault.paths.to_logical(file_path)
            else:
                relative = str(file_path.relative_to(self._vault.vault_dir)).replace("\\", "/")

            if relative.casefold().endswith("contract.md"):
                continue  # policy paths must never be embedded or indexed
            if any(relative.startswith(f"{d}/") for d in self._exclude_dirs):
                continue

            try:
                doc = self._vault.read(relative)
            except Exception:
                continue

            content_hash = hashlib.md5(doc.raw.encode()).hexdigest()

            if vec_state.get(relative) == content_hash:
                continue

            # Per-path delete so changed/removed chunks don't linger in vec0
            # (recorded BEFORE the empty-chunk check so a file that now has no
            # chunks still has its stale vec rows cleared).
            vec_ops.append(("delete", relative, None, None))

            chunks = self._chunk_text(doc.content)
            if not chunks:
                # Property-only records (Collections items) have no prose body
                # but do carry meaningful typed frontmatter (title + a
                # ``properties`` dict). Textualize it so they become
                # semantically searchable instead of silently skipped.
                fm = getattr(doc, "frontmatter", None) or getattr(doc, "metadata", None)
                prop_text = _textualize_frontmatter(fm)
                if prop_text:
                    chunks = self._chunk_text(prop_text)
            if not chunks:
                continue

            # Run the embedding OFF the event loop. ``model.embed`` is a
            # synchronous HTTP round-trip to Ollama; calling it inline would
            # block every other request (chat, health, UI) for the whole
            # multi-thousand-file run. ``to_thread`` keeps the loop free.
            #
            # Resilience: a single transient embed failure (e.g. Ollama unloads
            # the model mid-run and its tokenizer subprocess refuses a
            # connection → HTTP 400) must NOT abort a multi-thousand-file
            # re-embed. Retry with backoff to ride out a hiccup, then SKIP this
            # file and continue. Its vec_index row is dropped by the queued
            # delete, so the next run re-embeds it — combined with batched
            # flushes the run always makes durable forward progress.
            embeddings = None
            for attempt in range(3):
                try:
                    embeddings = await asyncio.to_thread(model.embed, chunks)
                    break
                except Exception:
                    if attempt == 2:
                        skipped += 1
                        log.warning(
                            "index_vault: embed failed for %s after retries — skipping",
                            relative, exc_info=True,
                        )
                    else:
                        await asyncio.sleep(2 * (attempt + 1))  # 2s, 4s
            if embeddings is None:
                continue

            for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                vec_ops.append((
                    "insert", relative, i,
                    (_vec_to_bytes(embedding), content_hash, chunk),
                ))

            pending += 1

            # Durable, resumable progress: flush in small batches instead of
            # one transaction at the very end. Otherwise a long run (a) holds a
            # write lock for hours and (b) loses EVERYTHING on interrupt. The
            # per-file vec_index check above makes a re-run skip already-
            # committed files, so batched flushes are fully resumable.
            if pending >= _EMBED_COMMIT_EVERY:
                # Rule 20: only count files whose batch actually committed.
                # Each batch is one transaction, so a failure loses exactly the
                # files in it — those keep their stale vec_index rows and the
                # next pass re-embeds them.
                if await self._write_vec(vec_ops):
                    indexed += pending
                else:
                    failed += pending
                vec_ops.clear()
                pending = 0

        if pending:
            if await self._write_vec(vec_ops):
                indexed += pending
            else:
                failed += pending
        if failed:
            log.warning(
                "Vault embeddings: %d file(s) did not commit — they stay stale "
                "and are retried on the next pass", failed,
            )
        log.info("Vault embeddings indexed: %d files (%d skipped after retries)", indexed, skipped)
        return indexed

    async def index_messages(self, *, limit: int | None = None) -> int:
        """Embed chat + channel messages — the Recall Floor's semantic tier.

        Companion to VaultSearch.index_messages (the keyword tier). Reads the
        ``messages`` table in agntspace.db
        and embeds user/assistant turns so SEMANTIC recall reaches past
        conversation — e.g. "what do I need to buy" matches "to buy at Bauhaus"
        with no keyword overlap. doc-id ``messages:{id}``; idempotent via
        content_hash (immutable messages skip re-embedding).

        Raises ``EmbeddingsUnavailable`` when the embedder (Ollama) is offline,
        so the caller degrades to the FTS tier (fail-open by design). ``limit``
        caps a single pass; future windowing (recency/salience) hooks here.
        Returns the count of newly-embedded messages.
        """
        if private_result(self._vault, "messages:"):
            return 0
        if not self._store_available():
            log.warning(
                "embeddings.index_messages: no vault_search.db attached — "
                "nothing embedded.",
            )
            return 0
        model = self._get_model()  # raises EmbeddingsUnavailable when offline
        try:
            cursor = await self._db.execute(
                "SELECT id, content FROM messages "
                "WHERE role IN ('user', 'assistant') "
                "AND content IS NOT NULL AND TRIM(content) != '' "
                "ORDER BY id"
            )
            rows = await cursor.fetchall()
        except Exception:
            log.exception("embeddings.index_messages: failed to read messages table")
            return 0

        indexed = 0
        vec_ops: list[tuple] = []
        vec_state = await self._snapshot_vec_index()
        for mid, content in rows:
            path = message_doc_id(mid)
            content_hash = hashlib.md5((content or "").encode()).hexdigest()
            if vec_state.get(path) == content_hash:
                continue
            vec_ops.append(("delete", path, None, None))
            chunks = self._chunk_text(content or "")
            if not chunks:
                continue
            # J1: same off-loop rule as the file indexer above — this async
            # path used to run the blocking embed on the event loop.
            embeddings = await asyncio.to_thread(model.embed, chunks)
            for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                vec_ops.append((
                    "insert", path, i,
                    (_vec_to_bytes(embedding), content_hash, chunk),
                ))
            indexed += 1
            if limit is not None and indexed >= limit:
                break

        if indexed:
            if not await self._write_vec(vec_ops):
                log.warning(
                    "Recall floor: %d message embedding(s) did not commit — "
                    "they stay unembedded and are retried on the next pass",
                    indexed,
                )
                return 0
            log.info("Recall floor: embedded %d new messages", indexed)
        return indexed

    def schedule_message_embed(self, message_id: str) -> None:
        """Queue ONE message for background embedding. Returns immediately.

        The scheduling half of the on-write semantic tier (Recall Floor GAP 3).
        ConversationMemory calls this right after a message row commits, so a
        just-sent turn is semantically searchable in seconds rather than only at
        the next boot — the gap that left every message written since the last
        restart invisible to semantic recall while FTS indexed it in under a
        second.

        Backpressure lives HERE, not at the call site, because this class owns
        the embedder: ids land in a set and a SINGLE drain task embeds them one
        at a time after a short debounce. That bounds this path to one in-flight
        Ollama call however fast messages arrive — a turn's user+assistant pair
        coalesces into one drain, and a burst cannot stampede an embedder that
        is already the boot storm's bottleneck.

        Zero hot-path cost: a set insert plus at most one task creation. With no
        running loop (sync construction in tests) this is a no-op and the boot
        backfill catches the message instead.
        """
        if not message_id:
            return
        self._embed_pending.add(message_id)
        if self._embed_task is not None and not self._embed_task.done():
            return  # a drain is already running; it will pick this id up
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return  # no running loop — the boot backfill remains the safety net
        self._embed_task = loop.create_task(self._drain_message_embeds())

    async def _drain_message_embeds(self) -> None:
        """Serialize + debounce the on-write message embeds. Never raises.

        Sleeps FIRST so ids arriving inside the debounce window coalesce into
        one pass, then drains the pending set one message at a time, looping
        until empty so ids queued *during* a drain aren't stranded.

        A message that fails to embed (embedder offline, transient error) is
        dropped rather than retried here — retrying in a chat-adjacent task is
        how a 503 storm becomes a hot loop. It simply stays absent from
        ``vec_index``, so the idempotent boot backfill re-embeds it on
        the next start. That is the whole reason this hook is allowed to be
        lossy: it is an optimization over a backfill that already guarantees
        eventual coverage.
        """
        try:
            while self._embed_pending:
                await asyncio.sleep(self._embed_debounce_s)
                batch = sorted(self._embed_pending)
                self._embed_pending.clear()
                for mid in batch:
                    try:
                        await self.embed_one_message(mid)
                    except Exception:  # noqa: BLE001 — belt-and-braces; callee is already fail-soft
                        log.debug("on-write embed: failed for %s", mid, exc_info=True)
        except asyncio.CancelledError:
            raise  # shutdown — die quietly
        except Exception:
            log.debug("on-write embed: drain loop failed", exc_info=True)
        finally:
            self._embed_task = None

    async def embed_one_message(self, message_id: str) -> bool:
        """Embed a SINGLE message into the semantic tier (Recall Floor GAP 3).

        The semantic counterpart to ``VaultSearch.index_one_message``, and the
        single-row form of ``index_messages`` — it reads just this row by id
        instead of scanning the whole messages table.

        Idempotent via content_hash: a message already embedded at this content
        is skipped. The check is a single indexed lookup in ``vec_index``, not
        the full-table ``_snapshot_vec_index`` scan ``index_messages`` does —
        that would cost more than the embed it guards.

        Fail-soft: returns False on any problem and never raises, because the
        drain task that calls it sits one step off a live chat turn. The
        blocking ``model.embed`` HTTP call is offloaded to a worker thread — it
        is synchronous with an 8s timeout, so running it inline would stall the
        event loop, and every concurrent chat stream with it, for that long.
        """
        if not message_id or not self._store_available() or private_result(self._vault, "messages:"):
            return False
        try:
            cur = await self._db.execute(
                "SELECT role, content FROM messages WHERE id = ? LIMIT 1",
                (message_id,),
            )
            row = await cur.fetchone()
        except Exception:
            log.debug("embed_one_message: read failed for %s", message_id, exc_info=True)
            return False
        if row is None:
            return False
        role, content = row
        if role not in ("user", "assistant") or not (content or "").strip():
            return False

        path = message_doc_id(message_id)
        content_hash = hashlib.md5((content or "").encode()).hexdigest()
        try:
            async with self._store_conn(readonly=True) as conn:
                cur = await conn.execute(
                    "SELECT content_hash FROM vec_index WHERE path = ? LIMIT 1",
                    (path,),
                )
                existing = await cur.fetchone()
        except Exception:
            log.debug("embed_one_message: state read failed for %s", message_id, exc_info=True)
            return False
        if existing and existing[0] == content_hash:
            return False  # already embedded at this content — nothing to do

        chunks = self._chunk_text(content or "")
        if not chunks:
            return False
        try:
            model = self._get_model()
            embeddings = await asyncio.to_thread(model.embed, chunks)
        except EmbeddingsUnavailable:
            # Ollama offline / model not pulled — expected during the boot storm.
            # Debug, not warning: the backfill re-embeds it, so nothing is lost.
            log.debug("embed_one_message: embedder unavailable for %s", message_id)
            return False
        except Exception:
            log.debug("embed_one_message: embed failed for %s", message_id, exc_info=True)
            return False

        vec_ops: list[tuple] = [("delete", path, None, None)]
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            vec_ops.append((
                "insert", path, i,
                (_vec_to_bytes(embedding), content_hash, chunk),
            ))
        # Report what the STORE did. A failed write leaves vec_index without
        # this path, so the next backfill pass re-embeds it.
        return await self._write_vec(vec_ops)

    async def remove_paths(self, paths: Sequence[str]) -> int:
        """Remove doc-ids from ``vec_chunks`` + ``vec_index``. Returns the
        count purged.

        The semantic counterpart to ``VaultSearch.remove_paths``, and the tier
        a delete is most likely to forget: there is no ``remove_file`` here,
        because until now nothing ever deleted an embedding — vault files are
        re-embedded in place by content_hash, so a stale row self-heals. A
        deleted MESSAGE has no file to re-embed against, so its row is
        immortal unless purged explicitly.

        This matters more than the keyword tier, not less: ``chunk_text``
        holds the message body in plaintext AND semantic recall matches on
        meaning, so a deleted conversation resurfaces on a paraphrase that
        shares no keywords with it. A failed write therefore returns 0 rather
        than reporting a purge that did not happen.
        """
        unique = [p for p in dict.fromkeys(paths) if p]
        if not unique:
            return 0
        ok = True
        for chunk in chunked(unique):
            if not await self._write_vec([("delete", p, None, None) for p in chunk]):
                ok = False
        if not ok:
            log.warning(
                "embeddings.remove_paths: purge of %d doc-id(s) did not commit "
                "— their text is still reachable by semantic recall", len(unique),
            )
            return 0
        return len(unique)

    async def purge_orphan_message_docs(self) -> int:
        """Drop embedded ``messages:{id}`` docs whose ``messages`` row is gone.
        Returns the count purged. Idempotent.

        Semantic-tier twin of ``VaultSearch.purge_orphan_message_docs`` — same
        union rationale across the store's two halves (a doc present in only
        one of them is invisible to a scan of the other and would serve
        deleted text forever). 89 orphans measured on the live vault
        2026-07-15. The ``messages`` table in agntspace.db remains the
        authority on which candidates are actually orphans.

        Deliberately does NOT call ``_get_model()``: purging is pure
        bookkeeping over rows that already exist, so it must work with Ollama
        offline. Gating it on the embedder would mean a privacy sweep that
        silently no-ops on every boot where the model happens to be down.
        """
        if not self._store_available():
            return 0
        candidates: set[str] = set()
        try:
            async with self._store_conn(readonly=True) as conn:
                cursor = await conn.execute(
                    f"SELECT path FROM vec_index WHERE path LIKE '{MESSAGE_DOC_PREFIX}%'",
                )
                candidates.update(row[0] for row in await cursor.fetchall())
                try:
                    cursor = await conn.execute(
                        f"SELECT DISTINCT path FROM vec_chunks "
                        f"WHERE path LIKE '{MESSAGE_DOC_PREFIX}%'",
                    )
                    candidates.update(row[0] for row in await cursor.fetchall())
                except Exception:
                    # Keyword-only install (no vec0) — vec_index alone is the
                    # complete picture there.
                    log.debug("purge_orphan_message_docs: vec_chunks scan skipped", exc_info=True)
        except Exception:
            log.exception("purge_orphan_message_docs: store scan failed")
            return 0
        orphans = await orphan_message_docs(self._db, candidates)
        if not orphans:
            return 0
        purged = await self.remove_paths(orphans)
        log.warning(
            "Recall floor: purged %d orphaned message doc(s) from the semantic "
            "index (deleted conversations whose embeddings survived)", purged,
        )
        return purged

    async def _write_vec(self, vec_ops: list[tuple]) -> bool:
        """Apply index mutations to vault_search.db — the SOLE vector store:
        ``vec_chunks`` (the vec0 corpus semantic/hybrid search reads) +
        ``vec_index`` (this pipeline's skip-state).

        Transactional: the whole batch lands or none of it does. A failure is
        VISIBLE (warning — search reads this store) and SELF-HEALING: the
        failed paths keep their old ``vec_index`` rows, so the next index pass
        sees them as stale and re-embeds them. Since the retire that self-heal
        is the ONLY recovery path, which is why this returns its outcome
        instead of swallowing it.

        ``vec_ops`` items: ``("delete", path, None, None)`` (drop a path's vec
        rows) or ``("insert", path, chunk_index, (blob, content_hash, chunk_text))``.
        Insert BLOBs whose length != the vec0 column width (e.g. a fallback model
        at a different dim) are skipped rather than aborting the batch — and
        deliberately do NOT stamp ``vec_index``, so the path stays stale.

        Runs on the persistent connection (web) or a short-lived ephemeral rw
        connection (worker/scheduler path mode — closing the connection
        discards any partial transaction).

        Returns True when the batch committed (or there was nothing to do),
        False when it failed.
        """
        if not vec_ops:
            return True
        if not self._store_available():
            return False
        from agntspace.infra.search_db import EMBED_DIM
        expected = EMBED_DIM * 4
        try:
            async with self._store_conn(readonly=False) as conn:
                deleted: set[str] = set()
                inserts: list[tuple] = []
                stamped: dict[str, str] = {}  # path → content_hash (vec_index upserts)
                for op, path, chunk_index, payload in vec_ops:
                    if op == "delete":
                        if path not in deleted:
                            await conn.execute(
                                "DELETE FROM vec_chunks WHERE path = ?", (path,),
                            )
                            deleted.add(path)
                    elif op == "insert":
                        blob, content_hash, chunk_text = payload
                        if blob and len(blob) == expected:
                            inserts.append(
                                (bytes(blob), path, chunk_index, content_hash, chunk_text or "")
                            )
                            stamped[path] = content_hash or ""
                if inserts:
                    await conn.executemany(
                        "INSERT INTO vec_chunks(embedding, path, chunk_index, content_hash, chunk_text) "
                        "VALUES (?, ?, ?, ?, ?)",
                        inserts,
                    )
                # vec_index bookkeeping: stamp re-embedded paths with their new
                # hash; drop rows for paths that were deleted without re-insert
                # (file removed / all chunks dim-skipped).
                if stamped:
                    now = datetime.now(UTC).isoformat()
                    await conn.executemany(
                        "INSERT OR REPLACE INTO vec_index(path, content_hash, indexed_at) "
                        "VALUES (?, ?, ?)",
                        [(p, h, now) for p, h in stamped.items()],
                    )
                gone = deleted - set(stamped)
                if gone:
                    await conn.executemany(
                        "DELETE FROM vec_index WHERE path = ?",
                        [(p,) for p in gone],
                    )
                await conn.commit()
            return True
        except Exception:
            log.warning(
                "vault_search.db vec write failed for %d op(s) — semantic "
                "search may serve stale results for those paths until the "
                "next index pass re-embeds them",
                len(vec_ops), exc_info=True,
            )
            # A dangling open transaction on the PERSISTENT connection would
            # otherwise be committed by an unrelated later commit; ephemeral
            # connections are already closed (close discards the transaction).
            if self._search_db is not None:
                try:
                    await self._search_db.rollback()
                except Exception:
                    log.debug("vec store rollback failed", exc_info=True)
            return False

    def _embed_query(self, query: str) -> list[float] | None:
        """Embed a query string, short-circuiting through the shared query
        cache (P1.4) when wired. Returns ``None`` when the model produced no
        vector. Raises ``EmbeddingsUnavailable`` when Ollama is unreachable —
        callers (semantic + hybrid search) propagate that so the API can
        degrade to FTS-only. Shared by ``search`` + ``_hybrid_search_sqlite``."""
        model = self._get_model()
        identity = _model_identity(self._model_name)
        q: list[float] | None = None
        if self._query_cache is not None:
            try:
                q = self._query_cache.get_or_embed(
                    model, query, model_identity=identity,
                )
            except Exception:
                log.debug("VaultEmbeddings: query cache failed", exc_info=True)
                q = None
        if q is None:
            vectors = model.embed([query])
            if not vectors:
                return None
            q = vectors[0]
        return q

    async def search(self, query: str, limit: int = 10) -> list[dict]:
        """Semantic search over the vec0 store (``vec_chunks``).

        Raises ``EmbeddingsUnavailable`` when Ollama is off (the caller
        in /api/search/semantic catches this and degrades to FTS5).

        Runs on the persistent connection (web) or ephemeral path mode
        (worker/scheduler). There is no second vector store to fall back to
        since the retire, so a store-level failure returns no results loudly
        rather than a silently-degraded answer.
        """
        if not query.strip():
            return []
        if not self._store_available():
            log.warning(
                "embeddings.search: no vault_search.db attached — returning no "
                "results rather than a partial answer",
            )
            return []
        try:
            return await self._search_store(query, limit)
        except EmbeddingsUnavailable:
            raise
        except Exception:
            log.warning(
                "vault_search.db semantic query failed: query=%r", query, exc_info=True,
            )
            return []

    async def _search_store(self, query: str, limit: int) -> list[dict]:
        """Semantic search over the vault_search.db vec0 store (``vec_chunks``).

        Returns ``{path, chunk_index, text, score}`` rows. ``score`` = cosine
        SIMILARITY = ``1 - vec0 cosine distance`` (the table is declared
        ``distance_metric=cosine``). ``text`` is the stored chunk text, with
        ``_enrich_hybrid_text`` backfilling doc-level content only for rows
        written before chunk_text was carried here. Raises
        ``EmbeddingsUnavailable`` when Ollama is off (caller degrades to FTS).
        """
        # J1: off-loop — a blocking Ollama HTTP call must never stall the loop.
        q = await asyncio.to_thread(self._embed_query, query)  # raises EmbeddingsUnavailable when Ollama is off
        if not q:
            return []
        qbytes = _vec_to_bytes(q)
        async with self._store_conn(readonly=True) as conn:
            cur = await conn.execute(
                "SELECT path, chunk_index, distance, chunk_text FROM vec_chunks "
                "WHERE embedding MATCH ? AND k = ?",
                (qbytes, max(1, limit)),
            )
            rows = await cur.fetchall()
            await cur.close()
            results = [
                {"path": r[0], "chunk_index": r[1], "text": r[3] or "", "score": 1.0 - r[2]}
                for r in rows if not private_result(self._vault, r[0])
            ]
            # chunk_text rides in vec_chunks (CHUNK-level).
            # _enrich_hybrid_text only backfills doc-level text for rows written
            # before that column existed (empty text) — a no-op today.
            await self._enrich_hybrid_text(results, conn)
        return results[:limit]

    async def hybrid_search(
        self, query: str, limit: int = 10, vector_weight: float = 0.7,
    ) -> list[dict]:
        """Hybrid: 70% semantic + 30% keyword FTS5, as ONE query over
        vault_search.db (``vec_chunks`` ⋈ ``fts_docs``) — no Python blend
        across two round-trips.

        ``EmbeddingsUnavailable`` propagates (the /search/hybrid endpoint
        degrades to FTS-only). Any other failure returns no results with a
        warning: since the retire there is no second store to blend from, so a
        quiet partial answer would misrepresent the vault.
        """
        if not self._store_available():
            log.warning(
                "hybrid_search: no vault_search.db attached — returning no results",
            )
            return []
        try:
            return await self._hybrid_search_sqlite(query, limit, vector_weight)
        except EmbeddingsUnavailable:
            raise
        except Exception:
            log.warning(
                "vault_search.db hybrid query failed: query=%r", query, exc_info=True,
            )
            return []

    async def _hybrid_search_sqlite(
        self, query: str, limit: int, vector_weight: float = 0.7,
    ) -> list[dict]:
        """Unified hybrid over vault_search.db.

        ONE SQL query UNION-s the vec0 KNN (``vec_chunks``) and the FTS5 MATCH
        (``fts_docs``); the 70/30 max-normalized blend then runs in Python
        (vec key ``path:chunk_index``, fts key ``path:0``,
        ``vec_sim = 1 - cosine_distance``, ``kw = abs(fts_rank)``). That math is
        carried verbatim from the two-round-trip Python blend this replaced, so
        the recall gate in tests/unit/vault/test_hybrid_sqlite.py still pins the
        same ranking. ``text`` comes entirely from ``fts_docs`` (snippet for fts
        hits; a single batched ``substr(content)`` lookup for the rest).
        """
        from agntspace.vault.search import VaultSearch

        if not query.strip():
            return []  # same as self.search: a blank query has no results
        # J1: off-loop — a blocking Ollama HTTP call must never stall the loop.
        q = await asyncio.to_thread(self._embed_query, query)  # raises EmbeddingsUnavailable when Ollama is off
        if not q:
            return []
        qbytes = _vec_to_bytes(q)
        qtext = VaultSearch._escape_fts_query(query)
        k = max(1, limit * 2)

        async with self._store_conn(readonly=True) as conn:
            if qtext == '""':
                # Query reduced to FTS-meaningless punctuation → vec-only.
                cur = await conn.execute(
                    "SELECT 'vec' AS src, path, chunk_index, distance AS score "
                    "FROM vec_chunks WHERE embedding MATCH ? AND k = ?",
                    (qbytes, k),
                )
                rows = [(r[0], r[1], r[2], r[3], "") for r in await cur.fetchall()]
            else:
                cur = await conn.execute(
                    "WITH vec AS ("
                    "  SELECT path, chunk_index, distance FROM vec_chunks "
                    "  WHERE embedding MATCH ? AND k = ?"
                    "), fts AS ("
                    "  SELECT path, rank, snippet(fts_docs, 2, '', '', '…', 24) AS snip "
                    "  FROM fts_docs WHERE fts_docs MATCH ? LIMIT ?"
                    ") "
                    "SELECT 'vec' AS src, path, chunk_index, distance AS score, '' AS snip FROM vec "
                    "UNION ALL "
                    "SELECT 'fts' AS src, path, 0 AS chunk_index, rank AS score, snip FROM fts",
                    (qbytes, k, qtext, k),
                )
                rows = list(await cur.fetchall())

            # Recheck both the FTS and vector halves before merging stale rows.
            rows = [r for r in rows if not private_result(self._vault, r[1])]
            # ── Blend ──
            vec_rows = [r for r in rows if r[0] == "vec"]
            fts_rows = [r for r in rows if r[0] == "fts"]
            # vec0 returns COSINE DISTANCE (lower = nearer); convert to
            # similarity so "higher = better" before norming.
            max_vec = 0.0
            vec_by_key: dict[str, tuple] = {}
            for _src, path, ci, dist, _snip in vec_rows:
                sim = 1.0 - float(dist)
                max_vec = max(max_vec, sim)
                vec_by_key[f"{path}:{ci}"] = (path, ci, sim)
            max_vec = max_vec or 1.0
            max_kw = max((abs(float(r[3])) for r in fts_rows), default=1.0) or 1.0

            merged: dict[str, dict] = {}
            for key, (path, ci, sim) in vec_by_key.items():
                merged[key] = {
                    "path": path, "text": "", "chunk_index": ci,
                    "vector_score": sim / max_vec, "keyword_score": 0.0,
                }
            for _src, path, _ci, rank, snip in fts_rows:
                key = f"{path}:0"
                kw = abs(float(rank)) / max_kw
                if key in merged:
                    merged[key]["keyword_score"] = kw
                    if snip:
                        merged[key]["text"] = snip
                else:
                    merged[key] = {
                        "path": path, "text": snip or "", "chunk_index": 0,
                        "vector_score": 0.0, "keyword_score": kw,
                    }

            results: list[dict] = []
            for item in merged.values():
                hybrid = (
                    vector_weight * item["vector_score"]
                    + (1 - vector_weight) * item["keyword_score"]
                )
                results.append({
                    "path": item["path"],
                    "text": item["text"],
                    "score": hybrid,
                    "vector_score": item["vector_score"],
                    "keyword_score": item["keyword_score"],
                })
            results.sort(key=lambda x: x["score"], reverse=True)
            results = results[:limit]
            await self._enrich_hybrid_text(results, conn)
        return results

    async def _enrich_hybrid_text(
        self, results: list[dict], conn: aiosqlite.Connection,
    ) -> None:
        """Fill empty ``text`` (vec-only hits) from ``fts_docs.content`` in a
        single batched query on the given vault_search.db connection (the
        caller's persistent or ephemeral one). Best-effort: a failure leaves
        the snippet-less entries with empty text rather than raising."""
        missing = [r["path"] for r in results if not r.get("text")]
        if not missing:
            return
        try:
            placeholders = ",".join("?" * len(missing))
            cur = await conn.execute(
                f"SELECT path, substr(content, 1, 240) FROM fts_docs "
                f"WHERE path IN ({placeholders})",
                missing,
            )
            preview = {row[0]: row[1] for row in await cur.fetchall()}
            for r in results:
                if not r.get("text"):
                    r["text"] = preview.get(r["path"], "")
        except Exception:
            log.debug("hybrid text enrichment failed (non-fatal)", exc_info=True)

    @staticmethod
    def _chunk_text(text: str) -> list[str]:
        """Split text into overlapping chunks."""
        if len(text) <= CHUNK_SIZE:
            return [text] if text.strip() else []
        chunks = []
        start = 0
        while start < len(text):
            end = start + CHUNK_SIZE
            chunk = text[start:end]
            if chunk.strip():
                chunks.append(chunk.strip())
            start = end - CHUNK_OVERLAP
        return chunks
