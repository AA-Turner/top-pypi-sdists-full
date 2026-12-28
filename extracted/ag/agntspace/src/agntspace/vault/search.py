"""Vault full-text search using SQLite FTS5."""

from __future__ import annotations

import asyncio
import hashlib
import logging
import re
import threading
import time
from collections.abc import Sequence
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from urllib.parse import quote, urlencode

import aiosqlite

from agntspace.security.vault_privacy import private_result
from agntspace.vault.message_docs import (
    MESSAGE_DOC_PREFIX,
    chunked,
    message_doc_id,
    orphan_message_docs,
)
from agntspace.vault.reader import VaultReader

log = logging.getLogger(__name__)

# A file whose mtime is this close to an index pass is "racy": its mtime alone
# cannot prove a later rewrite did not happen inside the same clock tick
# (Linux stamps file times from a ~4 ms clock, FAT from a 2 s one). See
# index_vault. Two seconds covers every common file system; the cost is one
# extra hash on the next pass for files written in the last two seconds.
_RACY_WINDOW_NS = 2_000_000_000  # arch:deterministic — file-system clock granularity, not strategy


class IndexPassStopped(Exception):
    """The boot index pass was told to stop (shutdown) before it finished."""


class _ResultMeta:
    """Resolved route, action, and content type for a search result."""

    __slots__ = ("route", "action", "content_type")

    def __init__(self, route: str | None, action: str, content_type: str) -> None:
        self.route = route
        self.action = action          # "navigate" | "open_file"
        self.content_type = content_type

    def to_dict(self) -> dict:
        return {
            "route": self.route,
            "action": self.action,
            "content_type": self.content_type,
        }


# Identity file → route mapping
_IDENTITY_ROUTES: dict[str, str] = {  # arch:deterministic — file-to-route mapping for UI navigation
    "CONTRACT": "/control/contract",
    "SOUL": "/control/agent",
    "USER": "/control/agent",
    "PROFILE": "/control/profile",
    "TRUST": "/control/trust",
    "RELATIONSHIP": "/control/relationship",
}


def _message_title(
    conversation_id: str | None,
    role: str | None,
    created_at: str | None,
    provenance: str | None,
) -> str:
    """Human-readable label for an indexed chat/channel message.

    Shape: ``"<channel> · <who> · <YYYY-MM-DD>"`` — e.g. ``"telegram · You ·
    2026-06-20"`` or ``"chat · Agent · 2026-06-13"``. Channel is read from the
    message's provenance JSON (``source_channel``), defaulting to ``chat``.
    """
    channel = "chat"
    if provenance:
        try:
            import json as _json
            p = _json.loads(provenance) if isinstance(provenance, str) else provenance
            if isinstance(p, dict):
                channel = p.get("source_channel") or channel
        except Exception:
            pass
    who = "You" if role == "user" else "Agent"
    date = (created_at or "")[:10]
    label = f"{channel} · {who}"
    return f"{label} · {date}" if date else label


_DATE_IN_NAME = re.compile(r"(\d{4}-\d{2}-\d{2})")


def _route(path: str, **params: str) -> str:
    """A UI route that names its record (2026-10-02): a hit on a dated journal
    file opened TODAY's journal, a task hit opened the task list, a goal hit
    the most recently edited goal. Empty values are dropped."""
    query = urlencode({k: v for k, v in params.items() if v})
    return f"{path}?{query}" if query else path


def _date_of(path: PurePosixPath) -> str:
    m = _DATE_IN_NAME.search(path.name)
    return m.group(1) if m else ""


def _classify_result(logical_path: str, slug: str | None = None) -> _ResultMeta:
    """Classify a vault path into content type, action, and route.

    *slug* is the frontmatter slug stored at index time (wiki articles only).
    """
    # --- Conversation history (chat + channel) — the Recall Floor (2026-06-24).
    # Indexed by VaultSearch.index_messages() with doc-id "messages:{id}". Not a
    # vault file, so it short-circuits before the path-prefix routing below.
    if logical_path.startswith("messages:"):
        return _ResultMeta("/chat", "navigate", "Conversation")

    parts = PurePosixPath(logical_path)
    pp = parts.parts

    # --- Knowledge base ---
    if logical_path.startswith("knowledge/"):
        # Wiki articles: knowledge/{kb}/wiki/**/{file}.md → /wiki?article={slug}
        if len(pp) >= 4 and "wiki" in pp:
            # Prefer frontmatter slug; fall back to filename-derived
            if not slug:
                slug = re.sub(r"[^a-z0-9]+", "-", parts.stem.lower()).strip("-")
            if slug:
                return _ResultMeta(f"/wiki?article={slug}", "navigate", "Wiki Article")
            return _ResultMeta(None, "open_file", "Wiki Article")

        # Library sources — open with OS handler
        if "/library/" in logical_path:
            return _ResultMeta(None, "open_file", "Library Source")

        # Inbox files
        if "/inbox/" in logical_path:
            return _ResultMeta(None, "open_file", "Inbox File")

        # KB schema, log, index, etc.
        return _ResultMeta(None, "open_file", "KB File")

    # --- Journal --- (the page's tabs: notes / briefing / eod / reflection /
    # weekly_reflection / observations; the day is ?date=)
    if logical_path.startswith("journal/"):
        date = _date_of(parts)
        if "/user/notes/" in logical_path:
            # journal/user/notes/<date>/<slug>.md — the date is the folder.
            note_date = pp[-2] if len(pp) >= 2 and _DATE_IN_NAME.fullmatch(pp[-2]) else date
            return _ResultMeta(
                _route("/journal", date=note_date, tab="notes", note=parts.stem), "navigate", "Note",
            )
        if "/user/" in logical_path:
            return _ResultMeta(_route("/journal", date=date), "navigate", "User Journal")
        for marker, tab, label in (
            ("morning-briefing", "briefing", "Morning Briefing"),
            ("eod-report", "eod", "EOD Report"),
            ("daily-reflection", "reflection", "Daily Reflection"),
            ("weekly-reflection", "weekly_reflection", "Weekly Reflection"),
            ("observations", "observations", "Agent Observations"),
        ):
            if marker in logical_path:
                return _ResultMeta(_route("/journal", date=date, tab=tab), "navigate", label)
        return _ResultMeta(_route("/journal", date=date), "navigate", "Journal")

    # --- Memory ---
    if logical_path.startswith("memory/"):
        if "/summaries/" in logical_path:
            layer = parts.stem.lower()  # week, month, quarter, year, longterm
            return _ResultMeta(_route("/memory", layer=layer), "navigate", f"Memory ({layer.title()})")
        if "/graph/" in logical_path:
            return _ResultMeta("/graph", "navigate", "Knowledge Graph")
        # memory/YYYY/MM/memory_<date>.md — the daily consolidation.
        return _ResultMeta(_route("/memory", date=_date_of(parts)), "navigate", "Memory")

    # --- Projects ---
    if logical_path.startswith("projects/"):
        project = pp[1] if len(pp) >= 2 else ""
        if "/tasks/" in logical_path and project:
            # projects/<project>/tasks/<task>.md — tasks are keyed project/slug.
            return _ResultMeta(_route("/tasks", task=f"{project}/{parts.stem}"), "navigate", "Task")
        return _ResultMeta(_route("/projects", project=project), "navigate", "Project")

    # --- Goals ---
    if logical_path.startswith("goals/"):
        return _ResultMeta(_route("/goals", goal=parts.stem), "navigate", "Goal")

    # --- Finance (audit GAP 6) — finance/ IS a content root (indexed), it just
    # lacked a classifier so records showed as generic "File" + default salience.
    if logical_path.startswith("finance/"):
        if "/transactions/" in logical_path:
            # finance/transactions/YYYY-MM/<txn_id>.md — expanded in the ledger.
            return _ResultMeta(_route("/finance/ledger", focus=parts.stem), "navigate", "Transaction")
        if "/merchants/" in logical_path:
            return _ResultMeta(f"/finance/merchants/{quote(parts.stem)}", "navigate", "Merchant")
        if "/pending/" in logical_path:
            return _ResultMeta("/finance", "navigate", "Receipt Draft")
        if "/rejected/" in logical_path:
            return _ResultMeta("/finance", "navigate", "Rejected Draft")
        if "/archived/" in logical_path:
            return _ResultMeta("/finance", "navigate", "Archived Transaction")
        if "/library/" in logical_path:
            return _ResultMeta(None, "open_file", "Receipt File")
        return _ResultMeta("/finance", "navigate", "Finance")

    # --- Collections (audit GAP 5) — user-defined typed DBs. collections/ IS a
    # content root (indexed); it only lacked a classifier. {slug}/items/*.md.
    if logical_path.startswith("collections/"):
        if len(pp) >= 2 and pp[1]:
            item = parts.stem if "items" in pp else ""
            return _ResultMeta(_route(f"/collections/{quote(pp[1])}", item=item), "navigate", "Collection Item")
        return _ResultMeta("/collections", "navigate", "Collection")

    # --- System ---
    # Extracted-text shadows of non-KB binaries (GAP 7) — open the shadow .md
    # (its frontmatter links back to the original via extracted_from).
    if logical_path.startswith("system/extracted/"):
        return _ResultMeta(None, "open_file", "Extracted Text")

    if logical_path.startswith("system/agents/"):
        return _ResultMeta(_route("/agents", view="editor", agent=parts.stem), "navigate", "Agent")

    if logical_path.startswith("system/skills/"):
        # system/skills/<category>/<skill>/... — the skill is the 4th segment.
        skill = pp[3] if len(pp) >= 4 else ""
        return _ResultMeta(_route("/skills", skill=skill), "navigate", "Skill")

    if logical_path.startswith("system/identity/"):
        name = parts.stem.upper()
        route = _IDENTITY_ROUTES.get(name, "/control/agent")
        return _ResultMeta(route, "navigate", "Identity")

    # Fallback — open with OS handler
    return _ResultMeta(None, "open_file", "File")


class VaultSearch:
    """Full-text search over vault markdown files using FTS5."""

    def __init__(
        self,
        db: aiosqlite.Connection,
        vault: VaultReader,
        exclude_dirs: list[str] | None = None,
        search_db: aiosqlite.Connection | None = None,
    ) -> None:
        # agntspace.db — retained ONLY as the source of the ``messages`` table
        # (index_messages reads it; orphan detection joins against it). Since
        # the retire it holds no search substrate of its own: ``vault_fts`` /
        # ``vault_index`` are no longer read or written here.
        self._db = db
        self._vault = vault
        self._exclude_dirs = set(exclude_dirs or [])
        # vault_search.db — the SOLE search store. ``fts_docs`` is the FTS5
        # corpus ``search()`` matches; ``fts_index`` is the pipeline's own
        # skip-state. A path stale (or missing) in ``fts_index`` is reprocessed
        # and repaired, so an EMPTY store is fully repopulated by this pipeline
        # alone — that self-healing property is what replaced the boot backfill
        # the retire deleted. A failed store write is a REAL indexing failure
        # for those paths: their ``fts_index`` rows stay stale and the next
        # pass retries them.
        self._search_db: aiosqlite.Connection | None = search_db
        # Ephemeral store access for processes that must NOT hold a persistent
        # vault_search.db connection (worker/scheduler: an idle read-mark
        # blocks the web checkpoint TRUNCATE). When set (and no persistent
        # conn), reads open a short-lived ro connection per query and index
        # write-throughs open a short-lived rw connection per pass. Boot index
        # passes are web-only; path-mode processes write through only their own
        # runtime mutations.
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

    def _plan_index_pass(
        self, existing: dict[str, tuple[str, int]], stop: threading.Event | None = None,
    ) -> tuple[list[tuple], list[tuple[int, str]], int, int, int]:
        """The synchronous half of :meth:`index_vault`: walk the vault, skip
        unchanged files, read and hash the rest, and return the store writes
        to apply. Runs in a worker thread. Raises :class:`IndexPassStopped`
        when ``stop`` is set, so shutdown never waits for a full walk.
        """
        # 2026-05-14 perf — list_files_with_stat (os.scandir) replaces
        # the legacy list_files + per-file Path.stat() pattern. The
        # DirEntry already carries mtime/size from the scandir walk,
        # so the per-file stat() is ZERO additional syscalls on Windows.
        # This removes the ~28s residual on post-migration first boot
        # documented in CLAUDE.md (vault_search.index_vault notes).
        files_with_stat = self._vault.list_files_with_stat(pattern="**/*.md")
        indexed = 0
        mtime_skipped = 0
        hash_matched_mtime_updated = 0
        # Batch mtime_ns refreshes — pre-fix this fired one UPDATE per
        # hash-matched file (~5ms × 1100 = 5.5s on first boot post-migration).
        # Collecting into a list + one executemany at the end is ~50× faster.
        mtime_refresh_batch: list[tuple[int, str]] = []
        # Store mutations for fts_docs + fts_index, applied in one pass at the
        # end. Op shapes: ("upsert", path, payload_dict) / ("delete", path,
        # None) — see _write_fts.
        fts_ops: list[tuple] = []
        # Racy-clean guard (the rule git uses for its index). File systems
        # stamp mtimes from a coarse clock, so a file rewritten within one
        # tick of being indexed keeps the mtime this pass is about to store,
        # and the Tier 1 fast path would skip the new content for good. A
        # file whose mtime is that recent is stored with mtime_ns = 0, which
        # Tier 1 never trusts: the next pass compares its hash instead.
        racy_after_ns = time.time_ns() - _RACY_WINDOW_NS

        def _trusted_mtime_ns(mtime_ns: int) -> int:
            return 0 if mtime_ns >= racy_after_ns else mtime_ns

        for file_path, current_mtime_ns, _size in files_with_stat:
            if stop is not None and stop.is_set():
                raise IndexPassStopped
            if self._vault.paths:
                relative = self._vault.paths.to_logical(file_path)
            else:
                relative = str(file_path.relative_to(self._vault.vault_dir)).replace("\\", "/")

            # Skip excluded directories
            if relative.casefold().endswith("contract.md"):
                continue  # policy paths must never be embedded or indexed
            if any(relative.startswith(f"{d}/") for d in self._exclude_dirs):
                continue
            # Skip memory summary archives (only index current summaries, not dated copies)
            if "memory/summaries/" in relative and relative.count("/") > 2:
                continue

            stored = existing.get(relative)
            stored_mtime_ns = stored[1] if stored else 0

            # Tier 1 fast path: compare current mtime_ns (from the
            # scandir DirEntry above, no syscall here) against the
            # value stored in fts_index. If unchanged, skip read + hash +
            # DB-query entirely. This takes a 62s warm-boot to ~1-2s.
            #
            # A path missing from fts_index has stored_mtime_ns == 0, which
            # never matches a real file's mtime — so it falls through to Tier 2
            # and gets indexed. That is the property that lets an EMPTY store
            # repopulate itself here.
            if stored_mtime_ns != 0 and stored_mtime_ns == current_mtime_ns:
                mtime_skipped += 1
                continue

            # Tier 2: mtime changed OR no stored mtime (post-migration first boot).
            # Read body + hash to decide whether content actually changed or just
            # mtime ticked (touch / save-noop).
            try:
                doc = self._vault.read(relative)
            except Exception:
                continue

            content_hash = hashlib.md5(doc.raw.encode()).hexdigest()
            title = doc.metadata.get("title", file_path.stem)
            # Extract slug from frontmatter (wiki articles store it)
            slug = doc.metadata.get("slug") or ""

            if stored and stored[0] == content_hash:
                # Content unchanged — the fts_docs row is already correct, so
                # only refresh mtime_ns to restore the next boot's fast path.
                # Batched: one executemany at the end.
                mtime_refresh_batch.append((_trusted_mtime_ns(current_mtime_ns), relative))
                hash_matched_mtime_updated += 1
                continue

            # Full upsert into the store: fts_docs (corpus) + fts_index
            # (skip-state), both written by _write_fts.
            fts_ops.append(("upsert", relative, {
                "title": title, "content": doc.content, "slug": slug,
                "content_hash": content_hash, "mtime_ns": _trusted_mtime_ns(current_mtime_ns),
            }))
            indexed += 1

        return fts_ops, mtime_refresh_batch, indexed, mtime_skipped, hash_matched_mtime_updated

    async def index_vault(self, stop: threading.Event | None = None) -> int:
        """Scan vault and index all markdown files. Returns count of indexed files.

        2026-05-13: two-tier skip-when-unchanged. The build-trace instrumentation
        revealed this method was the actual ~62s/boot bottleneck on a 1700-article
        vault — every file read + hashed + DB-queried even when nothing changed.

        Tier 1 (fast path): ``os.stat`` returns mtime in nanoseconds. If the stored
        mtime_ns matches, the file body is byte-identical to the last index pass and
        we can skip read + hash entirely.

        Tier 2 (slow path): mtime mismatch. Read body + compute hash. If hash matches
        the stored content_hash, the user touched the file without changing it — we
        only need to update mtime_ns. Otherwise full upsert into the store.

        Skip-state comes SOLELY from ``fts_index`` in vault_search.db (the
        retire dropped the parallel ``vault_index`` snapshot). A path stale or
        missing there is reprocessed and repaired into ``fts_docs`` +
        ``fts_index``, so an EMPTY store is fully repopulated by this pass
        alone, and a failed store write self-heals on the next pass (its
        ``fts_index`` row stays stale). Requires an attached store — without
        one there is nowhere to index TO, and the pass reports that rather than
        silently returning a plausible number.
        """
        if not self._store_available():
            log.warning(
                "index_vault: no vault_search.db attached — nothing indexed. "
                "Search is served exclusively from that store since the "
                "legacy-substrate retire.",
            )
            return 0

        # Tier 0: snapshot the store's skip-state once into memory. Saves ~1700
        # round-trips when nothing has changed (the common boot path). A failed
        # read degrades to "everything stale" (a full repair pass) rather than
        # silently skipping maintenance.
        existing: dict[str, tuple[str, int]] = {}
        try:
            async with self._store_conn(readonly=True) as conn:
                cursor = await conn.execute(
                    "SELECT path, content_hash, COALESCE(mtime_ns, 0) FROM fts_index"
                )
                for row in await cursor.fetchall():
                    existing[row[0]] = (row[1] or "", int(row[2] or 0))
        except Exception:
            log.warning(
                "fts_index: failed to snapshot index state — treating every "
                "path as stale (full repair pass)", exc_info=True,
            )
            existing = {}

        # The scan reads, parses and hashes every changed file. It runs in a
        # worker thread: on the event loop it froze the server for 5-10 s at
        # a time, and the web boot awaited it for 23 minutes (2026-12-12).
        try:
            (fts_ops, mtime_refresh_batch, indexed, mtime_skipped,
             hash_matched_mtime_updated) = await asyncio.to_thread(
                self._plan_index_pass, existing, stop,
            )
        except IndexPassStopped:
            log.info("Vault index pass stopped before writing (shutdown)")
            return 0

        if not await self._write_fts(fts_ops, mtime_refresh=mtime_refresh_batch):
            # Rule 20: the batch is transactional, so a failure means NOTHING
            # landed. Reporting `indexed` here would be a count of work that
            # did not happen. The paths keep their stale fts_index rows and the
            # next pass retries them.
            log.warning(
                "Vault index pass did not commit — %d file update(s) stay "
                "stale and will be retried on the next pass", indexed,
            )
            return 0
        log.info(
            "Vault indexed: %d files updated, %d unchanged via mtime (fast path), "
            "%d hash-matched (mtime refresh)",
            indexed,
            mtime_skipped,
            hash_matched_mtime_updated,
        )
        return indexed

    async def index_messages(self, *, limit: int | None = None) -> int:
        """Index chat + channel messages into ``fts_docs`` — the Recall Floor.

        Chat/channel history lives in the ``messages`` table (agntspace.db) but
        was never searchable — only the rolling in-context buffer reached the
        model, so "what did I tell you last week" was unanswerable. This makes
        every past user/agent turn retrievable through the SAME FTS path that
        serves vault files; ``memory/retrieval.py`` is source-agnostic, so
        message rows fuse into ranking automatically once they're here (doc-id
        ``messages:{id}``).

        Idempotent: messages are immutable once written, so an id already in
        ``fts_index`` is skipped — the store's own skip-state is the single
        authority since the retire. ``limit`` caps a single backfill pass
        (None = all unindexed). Returns the count of newly-indexed messages.
        """
        if private_result(self._vault, "messages:"):
            return 0
        if not self._store_available():
            log.warning(
                "index_messages: no vault_search.db attached — nothing indexed.",
            )
            return 0

        # Doc-ids already in the store (path = "messages:{id}").
        try:
            async with self._store_conn(readonly=True) as conn:
                cur = await conn.execute(
                    "SELECT path FROM fts_index WHERE path LIKE 'messages:%'"
                )
                already = {row[0] for row in await cur.fetchall()}
        except Exception:
            log.warning(
                "index_messages: failed to read fts_index — treating every "
                "message as unindexed", exc_info=True,
            )
            already = set()

        # Index user + assistant turns with real content. Tool rows and
        # empty/whitespace-only content are not user-facing recall material.
        try:
            cur = await self._db.execute(
                "SELECT id, conversation_id, role, content, created_at, provenance "
                "FROM messages "
                "WHERE role IN ('user', 'assistant') "
                "AND content IS NOT NULL AND TRIM(content) != '' "
                "ORDER BY id"
            )
            rows = await cur.fetchall()
        except Exception:
            log.exception("index_messages: failed to read messages table")
            return 0

        indexed = 0
        fts_ops: list[tuple] = []
        for mid, conv_id, role, content, created_at, provenance in rows:
            path = message_doc_id(mid)
            if path in already:
                continue
            title = _message_title(conv_id, role, created_at, provenance)
            content_hash = hashlib.md5((content or "").encode()).hexdigest()
            fts_ops.append(("upsert", path, {
                "title": title, "content": content, "slug": "",
                "content_hash": content_hash, "mtime_ns": 0,
            }))
            indexed += 1
            if limit is not None and indexed >= limit:
                break

        if indexed:
            if not await self._write_fts(fts_ops):
                log.warning(
                    "Recall floor: %d message(s) did not commit — they stay "
                    "unindexed and are retried on the next pass", indexed,
                )
                return 0
            log.info("Recall floor: indexed %d new messages into fts_docs", indexed)
        return indexed

    async def index_one_message(self, message_id: str) -> bool:
        """Index a SINGLE message into ``fts_docs`` on write (Recall Floor GAP 2).

        Companion to ``index_messages`` (the full backfill). Called fire-and-
        forget from ConversationMemory right after a user message is added or an
        assistant message finalizes, so a just-sent turn is keyword-searchable
        immediately instead of only at the next boot/reindex. Avoids the full-
        table scan ``index_messages`` does — reads just this row by id.
        Idempotent (delete-then-insert). Fail-soft: returns False on any
        problem, never raises (the caller is on the chat path).
        """
        if not message_id or not self._store_available() or private_result(self._vault, "messages:"):
            return False
        try:
            cur = await self._db.execute(
                "SELECT id, conversation_id, role, content, created_at, provenance "
                "FROM messages WHERE id = ? LIMIT 1",
                (message_id,),
            )
            row = await cur.fetchone()
        except Exception:
            log.debug("index_one_message: read failed for %s", message_id, exc_info=True)
            return False
        if row is None:
            return False
        mid, conv_id, role, content, created_at, provenance = row
        if role not in ("user", "assistant") or not (content or "").strip():
            return False
        path = message_doc_id(mid)
        title = _message_title(conv_id, role, created_at, provenance)
        content_hash = hashlib.md5((content or "").encode()).hexdigest()
        # Report what the STORE did, not what we attempted — a failed write
        # leaves the turn unsearchable, and True would be a lie the caller
        # cannot detect.
        return await self._write_fts([("upsert", path, {
            "title": title, "content": content, "slug": "",
            "content_hash": content_hash, "mtime_ns": 0,
        })])

    async def _write_fts(
        self,
        fts_ops: list[tuple],
        *,
        mtime_refresh: list[tuple[int, str]] | None = None,
    ) -> bool:
        """Apply index mutations to vault_search.db — the SOLE search store:
        ``fts_docs`` (the FTS5 corpus ``search()`` matches) + ``fts_index``
        (this pipeline's skip-state).

        Transactional: every op in the batch lands or none does. A failure is
        VISIBLE (warning — search reads this store, so a silent failure means
        stale results) and SELF-HEALING: the failed paths' ``fts_index`` rows
        keep their old values, so the next index pass sees them as stale and
        reprocesses them. Since the retire that self-heal is the ONLY recovery
        path — the belt-and-braces backfill from agntspace.db is gone — which
        is why this returns its outcome instead of swallowing it.

        ``fts_ops`` items: ``("upsert", path, payload)`` where payload carries
        ``{title, content, slug, content_hash, mtime_ns}`` (delete-then-insert
        — FTS5 has no REPLACE) or ``("delete", path, None)``.
        ``mtime_refresh`` items are ``(mtime_ns, path)`` pairs for rows whose
        content is unchanged and only need their fast-path stamp restored;
        batched into the same transaction as one executemany.

        Runs on the persistent connection (web) or a short-lived ephemeral rw
        connection (worker/scheduler path mode — closing the connection
        discards any partial transaction).

        Returns True when the batch committed (or there was nothing to do),
        False when it failed.
        """
        if not fts_ops and not mtime_refresh:
            return True
        if not self._store_available():
            return False
        try:
            async with self._store_conn(readonly=False) as conn:
                now = datetime.now(UTC).isoformat()
                for op, path, payload in fts_ops:
                    await conn.execute(
                        "DELETE FROM fts_docs WHERE path = ?", (path,),
                    )
                    if op == "upsert":
                        await conn.execute(
                            "INSERT INTO fts_docs(path, title, content) VALUES (?, ?, ?)",
                            (path, payload["title"], payload["content"]),
                        )
                        await conn.execute(
                            "INSERT OR REPLACE INTO fts_index"
                            "(path, title, content_hash, slug, mtime_ns, indexed_at) "
                            "VALUES (?, ?, ?, ?, ?, ?)",
                            (path, payload["title"], payload["content_hash"],
                             payload.get("slug", ""), payload.get("mtime_ns", 0), now),
                        )
                    else:
                        await conn.execute(
                            "DELETE FROM fts_index WHERE path = ?", (path,),
                        )
                if mtime_refresh:
                    # Single executemany — one UPDATE per file costs ~5ms of
                    # fixed round-trip on Windows (~5.5s across 1100 files).
                    await conn.executemany(
                        "UPDATE fts_index SET mtime_ns = ? WHERE path = ?",
                        mtime_refresh,
                    )
                await conn.commit()
            return True
        except Exception:
            log.warning(
                "vault_search.db FTS write failed for %d op(s) — search may "
                "serve stale results for those paths until the next index "
                "pass repairs them",
                len(fts_ops) + len(mtime_refresh or []), exc_info=True,
            )
            # A dangling open transaction on the PERSISTENT connection would
            # otherwise be committed by an unrelated later commit; ephemeral
            # connections are already closed (close discards the transaction).
            if self._search_db is not None:
                try:
                    await self._search_db.rollback()
                except Exception:
                    log.debug("fts store rollback failed", exc_info=True)
            return False

    async def search(self, query: str, limit: int = 10) -> list[dict]:
        """Search vault content. Returns matching files with snippets."""
        if not query.strip():
            return []

        # FTS5 query — escape special chars
        safe_query = self._escape_fts_query(query)
        if safe_query == '""':
            return []  # All tokens were FTS5-meaningful punctuation; nothing to search.

        if not self._store_available():
            log.warning(
                "search: no vault_search.db attached — returning no results "
                "rather than a partial answer from a store that no longer exists",
            )
            return []
        try:
            return await self._search_store(safe_query, limit)
        except aiosqlite.OperationalError as exc:
            # Defense-in-depth: any FTS5 syntax that slips past _escape_fts_query
            # degrades to "no results" instead of crashing the agent's tool loop.
            log.warning(
                "FTS5 query rejected (returning empty results): query=%r safe=%r err=%s",
                query, safe_query, exc,
            )
            return []
        except Exception:
            # There is no second store to fall back to since the retire, so a
            # failure here is loud rather than a silently-degraded answer.
            log.warning(
                "vault_search.db FTS query failed: query=%r", query, exc_info=True,
            )
            return []

    async def _search_store(self, safe_query: str, limit: int) -> list[dict]:
        """FTS search over the vault_search.db ``fts_docs`` store.

        Returns ``{path, title, snippet, score, **meta}`` rows. The frontmatter
        slug joins from ``fts_index``, so wiki articles with a custom slug route
        correctly; rows predating that bookkeeping fall back to the
        filename-derived slug inside ``_classify_result``. ``score`` is FTS5's
        native ``rank``. Runs on the persistent connection (web) or a
        short-lived ephemeral ro connection (worker/scheduler path mode).
        """
        async with self._store_conn(readonly=True) as conn:
            cursor = await conn.execute(
                "SELECT f.path, f.title, "
                "snippet(fts_docs, 2, '**', '**', '...', 40) AS snippet, f.rank, i.slug "
                "FROM fts_docs f "
                "LEFT JOIN fts_index i ON i.path = f.path "
                "WHERE fts_docs MATCH ? ORDER BY f.rank LIMIT ?",
                (safe_query, limit),
            )
            rows = await cursor.fetchall()
            await cursor.close()
        results = []
        for row in rows:
            if private_result(self._vault, row[0]):
                continue
            meta = _classify_result(row[0], slug=row[4] or None)
            results.append({
                "path": row[0],
                "title": row[1],
                "snippet": row[2],
                "score": row[3],
                **meta.to_dict(),
            })
        return results

    async def search_any(self, words: Sequence[str], *, area: str = "", limit: int = 10) -> list[dict]:
        """Documents matching ANY of ``words`` (best first), optionally only
        under one logical area (``memory``, ``knowledge/main``).

        ``search`` matches every token of a query, which suits a person's
        search box; a correction's sentence almost never appears whole, so
        ``/calibrate`` asks for the documents that share its key words.
        Each word is quoted, as in ``search``. ``[]`` when the store is
        unavailable or no word is usable."""
        tokens = [t for w in words for t in re.findall(r"\w+", str(w), flags=re.UNICODE)]
        if not tokens or not self._store_available():
            return []
        match = " OR ".join(f'"{t}"' for t in dict.fromkeys(tokens))
        prefix = f"{area.rstrip('/')}/" if area else ""
        try:
            async with self._store_conn(readonly=True) as conn:
                cursor = await conn.execute(
                    "SELECT f.path, f.title, "
                    "snippet(fts_docs, 2, '**', '**', '...', 24) AS snippet, f.rank "
                    "FROM fts_docs f WHERE fts_docs MATCH ? AND f.path LIKE ? "
                    "ORDER BY f.rank LIMIT ?",
                    (match, prefix + "%", limit),
                )
                rows = await cursor.fetchall()
                await cursor.close()
        except Exception:
            log.debug("search_any failed (returning no results)", exc_info=True)
            return []
        return [{"path": r[0], "title": r[1], "snippet": r[2], "score": r[3]} for r in rows if not private_result(self._vault, r[0])]

    async def remove_file(self, path: str) -> None:
        """Remove a file from the search index."""
        await self.remove_paths([path])

    async def remove_paths(self, paths: Sequence[str]) -> int:
        """Remove doc-ids from ``fts_docs`` + ``fts_index``. Returns the number
        of distinct doc-ids purged.

        Batch form of ``remove_file``; the single-path case delegates here so
        there is exactly ONE definition of "gone from the keyword tier".
        Deleting a conversation purges every message doc in one call rather
        than N round-trips, and — unlike the indexing path — this AWAITS the
        write, because a dropped purge is a privacy leak rather than a stale
        search result.

        ``fts_docs.content`` holds the message body in plaintext, so a purge
        that doesn't land here leaves the content MATCHable. See
        ``vault/message_docs.py`` for why that matters. A failed write returns
        0 — the caller must not be told a purge happened when it did not.
        """
        unique = [p for p in dict.fromkeys(paths) if p]
        if not unique:
            return 0
        ok = True
        for chunk in chunked(unique):
            if not await self._write_fts([("delete", p, None) for p in chunk]):
                ok = False
        if not ok:
            log.warning(
                "remove_paths: purge of %d doc-id(s) did not commit — their "
                "text is still MATCHable in fts_docs", len(unique),
            )
            return 0
        return len(unique)

    async def list_indexed_paths(self) -> list[str]:
        """Every doc-id currently in the index, deduped across ``fts_index``
        and ``fts_docs``.

        Both are scanned because a doc present in only one of them is invisible
        to a scan of the other and would keep serving its text forever (a
        half-applied purge, or a row predating the skip-state bookkeeping).
        Callers that decide what to DELETE from this list must see everything
        that could serve a hit.

        Read-only; returns [] rather than raising, since every caller is a
        maintenance sweep that must not take down its host.
        """
        if not self._store_available():
            return []
        found: set[str] = set()
        try:
            async with self._store_conn(readonly=True) as conn:
                for table in ("fts_index", "fts_docs"):
                    try:
                        cursor = await conn.execute(f"SELECT path FROM {table}")  # noqa: S608 — fixed identifiers
                        found.update(row[0] for row in await cursor.fetchall())
                    except Exception:
                        log.debug("list_indexed_paths: %s scan failed", table, exc_info=True)
        except Exception:
            log.debug("list_indexed_paths: store unreachable", exc_info=True)
        return sorted(found)

    async def count_by_area(self) -> dict[str, int] | None:
        """Documents in the index per vault area (``memory.workspace_map.area_of``):
        true counts over ``fts_docs``. Entries with no area (chat messages)
        are left out. None when the store cannot be read, so a caller can say
        the count is unknown instead of showing zero."""
        from agntspace.memory.workspace_map import area_of

        if not self._store_available():
            return None
        counts: dict[str, int] = {}
        try:
            async with self._store_conn(readonly=True) as conn:
                cursor = await conn.execute("SELECT path FROM fts_docs")
                for (path,) in await cursor.fetchall():
                    area = area_of(str(path or ""))
                    if area:
                        counts[area] = counts.get(area, 0) + 1
        except Exception:
            log.debug("count_by_area: store unreachable", exc_info=True)
            return None
        return counts

    async def purge_orphan_message_docs(self) -> int:
        """Drop ``messages:{id}`` docs whose ``messages`` row is gone. Returns
        the count purged. Idempotent — a clean index returns 0 cheaply.

        This is the runtime backstop for the keyword tier (three-layer
        defense): ``ConversationMemory`` purges on delete, this repairs
        anything that slipped through — a store write that failed, a delete
        from a process with no store attached, or rows predating the fix (103
        measured on the live vault 2026-07-15).

        Candidates are harvested from ``fts_index`` AND ``fts_docs``
        independently, then unioned: a purge that landed on one but not the
        other leaves a doc the skip-state can no longer see, so a
        single-table sweep would never find it and ``fts_docs`` would keep
        serving the deleted text forever. The ``messages`` table in
        agntspace.db remains the authority on which of them are orphans.
        """
        if not self._store_available():
            return 0
        candidates: set[str] = set()
        try:
            async with self._store_conn(readonly=True) as conn:
                for table in ("fts_index", "fts_docs"):
                    cursor = await conn.execute(
                        f"SELECT path FROM {table} WHERE path LIKE '{MESSAGE_DOC_PREFIX}%'",  # noqa: S608 — fixed identifiers
                    )
                    candidates.update(row[0] for row in await cursor.fetchall())
        except Exception:
            log.exception("purge_orphan_message_docs: store scan failed")
            return 0
        orphans = await orphan_message_docs(self._db, candidates)
        if not orphans:
            return 0
        purged = await self.remove_paths(orphans)
        log.warning(
            "Recall floor: purged %d orphaned message doc(s) from the keyword "
            "index (deleted conversations whose search rows survived)", purged,
        )
        return purged

    @staticmethod
    def _escape_fts_query(query: str) -> str:
        """Build a defensively-escaped FTS5 MATCH expression.

        Two layers of safety:
          1. Tokens are split on Unicode-aware word boundaries via `re.findall`,
             dropping every FTS5-meaningful punctuation char (`:`, `"`, `(`,
             `)`, `*`, `+`, `^`, `?`, etc.) at tokenization time. The remaining
             tokens contain only letters, digits, and underscores.
          2. Each clean token is wrapped in `"..."` so even Unicode-letter
             reserved words (`AND`, `OR`, `NOT`, `NEAR`) are treated as terms.

        Returns `'""'` (empty phrase — caller short-circuits to `[]`) when the
        input contains no usable tokens.
        """
        # \w matches [A-Za-z0-9_] plus Unicode letters in re's default mode.
        tokens = re.findall(r"\w+", query, flags=re.UNICODE)
        if not tokens:
            return '""'
        return " ".join(f'"{tok}"' for tok in tokens)
