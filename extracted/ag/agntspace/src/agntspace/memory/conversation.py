"""Conversation memory with SQLite persistence."""

from __future__ import annotations

import json
import logging
import re
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

import aiosqlite

from agntspace.llm.base import Message
from agntspace.vault.message_docs import message_doc_id

log = logging.getLogger(__name__)

# Title provenance (Rule 27a). The distinction that matters is not
# agent-vs-user but FILL-vs-CORRECTION: `user` named a conversation nobody
# had titled, `user_override` replaced a title WE wrote. Only the second is
# evidence the titler was wrong, and only the second is worth learning from.
_TITLE_SOURCE_AUTO = "auto"
_TITLE_SOURCE_USER = "user"
_TITLE_SOURCE_CORRECTION = "user_override"

# How many correction pairs survive on disk. A style corpus, not an audit
# log: the tenth-oldest rename says less about how the user names things
# today than the newest one does, and an unbounded table on a hot path is
# how a learning loop becomes a performance bug.
_TITLE_CORRECTIONS_KEPT = 50


def _routine_from_provenance(prov_json: str | None) -> dict | None:
    """``{name, status}`` when a ROUTINE posted this reply (A3:
    ``provenance.kind == 'routine'``), else None. Fail-soft like its sibling."""
    if not prov_json:
        return None
    try:
        prov = json.loads(prov_json)
    except (ValueError, TypeError):
        return None
    if not isinstance(prov, dict) or prov.get("kind") != "routine":
        return None
    return {"name": str(prov.get("routine") or ""), "status": str(prov.get("status") or "success")}


def _agent_key_from_provenance(prov_json: str | None) -> str:
    """The bot that authored a reply (``provenance.agent_key``), or ''.
    Fail-soft on a render path — malformed JSON is simply 'no bot'."""
    if not prov_json:
        return ""
    try:
        prov = json.loads(prov_json)
    except (ValueError, TypeError):
        return ""
    key = prov.get("agent_key") if isinstance(prov, dict) else None
    return key.strip() if isinstance(key, str) else ""


def _attachments_from_provenance(prov_json: str | None) -> list[dict]:
    """Extract UI-renderable image attachments from a message's provenance JSON.

    Returns ``[{id, mime_type, data_url}]`` where ``data_url`` is whatever the
    bubble's ``<img>`` loads: an inline base64 data URI for a web-chat upload
    (``data``), or a same-origin ``/api/…`` URL for a channel-filed photo
    (``url`` — ``/api/finance/photo/…`` or ``/api/attachment/preview/…``,
    written by the Telegram mirror since 2026-09-07). Only a root-relative
    ``/api/`` URL is honoured: a stored absolute URL would make the bubble
    fetch from another host on load. Empty list when there are no
    attachments or the JSON is malformed — fail-soft, never raise on a render
    path.
    """
    if not prov_json:
        return []
    try:
        prov = json.loads(prov_json)
    except (ValueError, TypeError):
        return []
    atts = prov.get("attachments") if isinstance(prov, dict) else None
    if not isinstance(atts, list):
        return []
    out: list[dict] = []
    for a in atts:
        if not isinstance(a, dict):
            continue
        mt = a.get("media_type") or "image/jpeg"
        data = a.get("data")
        url = a.get("url")
        if data:
            src = f"data:{mt};base64,{data}"
        elif isinstance(url, str) and url.startswith("/api/") and not url.startswith("/api//"):
            src = url
        else:
            continue
        out.append({"id": a.get("id") or "", "mime_type": mt, "data_url": src})
    return out


def _like_escape(term: str) -> str:
    """Escape LIKE wildcards so a user's literal ``%``/``_`` don't glob.

    Paired with ``ESCAPE '\\'`` in the query. Backslash first so we don't
    double-escape the escapes we add.
    """
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _message_snippet(content: str, tokens: list[str], width: int = 160) -> str:
    """A match-centered one-line snippet for a message-search result row.

    Collapses whitespace/newlines to single spaces (message bodies carry
    markdown + channel envelopes), finds the earliest occurrence of any
    search token, and returns a ``width``-char window around it with ellipsis
    markers when truncated. Falls back to the leading window when no token is
    found (shouldn't happen — the SQL already matched — but keeps it total).
    """
    text = " ".join((content or "").split())
    if not text:
        return ""
    low = text.lower()
    pos = -1
    for tok in tokens:
        i = low.find(tok.lower())
        if i != -1 and (pos == -1 or i < pos):
            pos = i
    if pos == -1:
        pos = 0
    start = max(0, pos - 40)
    end = min(len(text), start + width)
    snip = text[start:end]
    if start > 0:
        snip = "… " + snip
    if end < len(text):
        snip = snip + " …"
    return snip


class ConversationMemory:
    """Manages conversation history in SQLite."""

    def __init__(
        self,
        db: aiosqlite.Connection,
        db_read: aiosqlite.Connection | None = None,
    ) -> None:
        self._db = db
        self._privacy_contract = None
        self._last_message_time: datetime | None = None
        # P2.2 (2026-05-11 night-4): optional read-replica connection. When
        # provided, pure-SELECT methods route through it so they don't queue
        # behind in-flight writes on ``self._db``. Falls back to the writer
        # connection when None — preserves legacy single-connection behavior
        # for tests that pass only ``db``.
        self._db_read = db_read if db_read is not None else db
        self._skill_loader: object | None = None  # post-wired from main.py
        # P4.4 — optional conversation prefetch cache. Post-wired from main.py
        # so write methods can invalidate cache slots after mutating state.
        # When None (tests, minimal installs), invalidation calls are no-ops.
        self._prefetch_cache: object | None = None
        # Recall Floor GAP 2 — optional VaultSearch for on-write FTS indexing.
        # Post-wired from main.py. When None (tests, minimal installs), the
        # on-write hooks are no-ops and messages index at the next boot/reindex.
        self._vault_search: object | None = None
        # The semantic tier, serving BOTH halves of the message lifecycle:
        # delete-time purging (privacy — must happen the moment the rows are
        # deleted) and on-write embedding (Recall Floor GAP 3). Post-wired from
        # main.py like _vault_search. The halves gate differently — see
        # attach_embeddings.
        self._vault_embeddings: object | None = None
        # Recall Floor GAP 3 write gate. Off unless attach_embeddings opts in,
        # so a bare ConversationMemory (tests, minimal installs) never reaches
        # for the embedder. Initialised here — not only in attach_embeddings —
        # so the on-write hook can read it on an instance that never attached.
        self._embed_on_write: bool = False
        # Per-instance migration flag — each new ConversationMemory (e.g.
        # one per test) runs its own additive migration. Previously this
        # was a class-level flag which broke fresh in-memory test DBs.
        self._migrations_applied: bool = False

    def attach_search(self, vault_search: object | None) -> None:
        """Wire (or clear) the VaultSearch used for on-write FTS indexing."""
        self._vault_search = vault_search

    def attach_embeddings(
        self,
        vault_embeddings: object | None,
        *,
        embed_on_write: bool = False,
    ) -> None:
        """Wire (or clear) the VaultEmbeddings sink for the semantic tier.

        The reference is stored UNCONDITIONALLY, and that asymmetry is
        load-bearing. ``embed_on_write`` gates only the WRITE half (Recall
        Floor GAP 3's on-write embedding, which costs an Ollama round-trip and
        is pointless when ``[storage].input_index`` is off). The DELETE half —
        ``_purge_message_docs`` — needs this reference whatever the flag says:
        a flag-off install still holds ``messages:`` rows from whenever the
        flag was last on, and deleted chat surviving in the semantic tier gets
        ranked back into the prompt at salience 0.9. Gating the attach itself
        would silently disarm the purge on exactly those installs.

        Purging is pure SQL over rows that already exist, so it works with the
        embedder offline; embedding is not, which is why only one half gates.
        """
        self._vault_embeddings = vault_embeddings
        self._embed_on_write = embed_on_write

    def _index_one(self, message_id: str) -> None:
        """Fire-and-forget on-write FTS index of one message (Recall Floor GAP 2).

        Zero hot-path latency: schedules the index as a background task AFTER
        the row is committed and returns immediately, so the chat turn never
        waits on indexing. No-op when no VaultSearch is attached or no running
        loop (sync construction in tests). Fail-soft inside index_one_message.
        """
        vs = self._vault_search
        if vs is None or not message_id:
            return
        try:
            import asyncio  # noqa: PLC0415
            asyncio.create_task(vs.index_one_message(message_id))  # type: ignore[attr-defined]
        except RuntimeError:
            pass  # no running event loop (e.g. sync test construction)

    def _embed_one(self, message_id: str) -> None:
        """Fire-and-forget on-write SEMANTIC index of one message (GAP 3).

        Semantic twin of ``_index_one``. Before this hook, embedding was
        boot-only: a message written after the last restart was keyword-
        searchable in under a second but semantically INVISIBLE until the next
        boot — so "what do I need to buy" missed "to buy at Bauhaus" (no shared
        term) unless the server happened to have restarted since.

        Zero hot-path latency: hands the id to the embedder's debounced
        scheduler, which returns after a set insert. The blocking Ollama call
        happens later, in a worker thread, off this turn. No-op when no
        VaultEmbeddings is attached or the Recall Floor is off.

        Deliberately swallows everything: this sits on a live chat turn, and a
        recall optimization must never be the reason a message fails to send.
        """
        emb = self._vault_embeddings
        if emb is None or not self._embed_on_write or not message_id:
            return
        try:
            emb.schedule_message_embed(message_id)  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001 — never raise into a chat turn
            pass

    async def _purge_message_docs(self, message_ids: Sequence[str]) -> None:
        """Erase these messages from EVERY search tier. Privacy-critical.

        The deliberate mirror-image of ``_index_one``: that one is
        fire-and-forget because a late index is a cosmetic delay, while a
        dropped PURGE is a privacy leak — the row is gone from ``messages``
        but its plaintext lives on in ``vault_fts`` / ``vault_embeddings`` /
        ``fts_docs`` / ``vec_chunks``, still MATCHable and still eligible for
        injection into ``# Relevant Memories`` at salience 0.9. So this is
        AWAITED, on both sinks, and never scheduled as a detached task.

        Fail-soft by design, and the choice is load-bearing: the ``messages``
        rows are already deleted when we get here, so raising would abort a
        delete the user already performed and leave the DB half-torn. A sink
        failure is logged at WARNING (visible) and repaired by the boot sweep
        (``purge_orphan_message_docs``) — the second layer that exists exactly
        for this case.
        """
        if not message_ids:
            return
        paths = [message_doc_id(mid) for mid in message_ids if mid]
        if not paths:
            return
        for sink, tier in (
            (self._vault_search, "keyword"),
            (self._vault_embeddings, "semantic"),
        ):
            if sink is None:
                continue
            try:
                await sink.remove_paths(paths)  # type: ignore[attr-defined]
            except Exception:
                log.warning(
                    "Failed to purge %d deleted message(s) from the %s search "
                    "index — the rows are gone but their text may remain "
                    "searchable until the next boot sweep repairs it",
                    len(paths), tier, exc_info=True,
                )

    async def _ensure_schema(self) -> None:
        """Apply additive column migrations once per connection.

        ``streaming INTEGER DEFAULT 0`` marks a message whose content is
        still being written (draft assistant replies during a chat turn).
        The UI reads this flag to render an in-flight cursor and to show
        partial text on reconnect. Pre-migration rows default to 0 which
        is the correct "finalized" semantics.

        ``model TEXT DEFAULT ''`` records the LLM model id that produced
        the assistant message (e.g. ``anthropic/claude-sonnet-4-5``,
        ``ollama/qwen2.5:14b``). Per-message granularity correctly
        reflects that hybrid routing can pick different models on
        different turns. Empty string is the legacy default — pre-
        migration rows + messages produced before this surface landed
        render without the chip.
        """
        if self._migrations_applied:
            return
        # Title provenance + the correction corpus (Rule 27, 2026-08-05). The
        # titler is LLM-driven, so a rename is a CORRECTION of an agent
        # suggestion — it used to be recorded as a `user_override` activity
        # event and discarded, which is the exact "visible but not
        # instructive" gap Rule 27 exists to close. Pre-migration rows get
        # `''`: unstamped, not "the user decided it" (Rule 16).
        try:
            await self._db.execute(
                "ALTER TABLE conversations ADD COLUMN title_source TEXT NOT NULL DEFAULT ''"
            )
            await self._db.commit()
        except Exception:
            # Column already exists — idempotent
            pass
        try:
            await self._db.execute(
                "CREATE TABLE IF NOT EXISTS title_corrections ("
                "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "  before_title TEXT NOT NULL,"
                "  after_title TEXT NOT NULL,"
                "  created_at TEXT NOT NULL"
                ")"
            )
            await self._db.commit()
        except Exception:
            log.debug("title_corrections table unavailable", exc_info=True)
        try:
            await self._db.execute(
                "ALTER TABLE messages ADD COLUMN streaming INTEGER DEFAULT 0"
            )
            await self._db.commit()
        except Exception:
            # Column already exists — idempotent
            pass
        try:
            await self._db.execute(
                "ALTER TABLE messages ADD COLUMN model TEXT DEFAULT ''"
            )
            await self._db.commit()
        except Exception:
            # Column already exists — idempotent
            pass
        # Message branching (2026-07-07). ``is_active`` soft-deletes a
        # superseded reply (edit/regenerate) instead of DELETEing it, so the
        # old version survives as a sibling; the visible reads filter
        # ``COALESCE(is_active,1)=1``. ``branch_group_id`` groups the sibling
        # assistant replies so the UI can render ``< n/m >`` and switch
        # between them. Pre-migration rows default to is_active=1 (active) +
        # branch_group_id=NULL (unbranched) — identical to pre-branching.
        try:
            await self._db.execute(
                "ALTER TABLE messages ADD COLUMN is_active INTEGER NOT NULL DEFAULT 1"
            )
            await self._db.commit()
        except Exception:
            # Column already exists — idempotent
            pass
        try:
            await self._db.execute(
                "ALTER TABLE messages ADD COLUMN branch_group_id TEXT DEFAULT NULL"
            )
            await self._db.commit()
        except Exception:
            # Column already exists — idempotent
            pass
        # Cut 2: ``restore_set`` snapshots the active-path tail a user-prompt
        # version owned when superseded, so switching back restores the exact
        # downstream subtree (nesting-safe). NULL for everything but edited
        # user messages.
        try:
            await self._db.execute(
                "ALTER TABLE messages ADD COLUMN restore_set TEXT DEFAULT NULL"
            )
            await self._db.commit()
        except Exception:
            # Column already exists — idempotent
            pass
        # Compaction (ARMS Phase 5, 2026-10-31): a rolling summary of the older
        # part of a conversation, replayed in place of the turns it covers, and
        # the per-conversation "always keep" instruction for it. The newest row
        # per conversation is the live one; older rows are history.
        try:
            await self._db.execute(
                "ALTER TABLE conversations ADD COLUMN compaction_keep TEXT NOT NULL DEFAULT ''"
            )
            await self._db.commit()
        except Exception:
            # Column already exists — idempotent
            pass
        try:
            await self._db.execute(
                "CREATE TABLE IF NOT EXISTS conversation_compactions ("
                "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "  conversation_id TEXT NOT NULL,"
                "  upto_created_at TEXT NOT NULL,"
                "  upto_message_id TEXT NOT NULL,"
                "  message_count INTEGER NOT NULL,"
                "  covered_chars INTEGER NOT NULL,"
                "  summary TEXT NOT NULL,"
                "  keep TEXT NOT NULL DEFAULT '',"
                "  source TEXT NOT NULL DEFAULT 'auto',"
                "  model TEXT NOT NULL DEFAULT '',"
                "  untrusted INTEGER NOT NULL DEFAULT 0,"
                "  created_at TEXT NOT NULL"
                ")"
            )
            await self._db.execute(
                "CREATE INDEX IF NOT EXISTS idx_compactions_conversation "
                "ON conversation_compactions(conversation_id, id)"
            )
            await self._db.commit()
        except Exception:
            log.debug("conversation_compactions table unavailable", exc_info=True)
        self._migrations_applied = True

    def _load_auto_title_config(self) -> dict:
        """Load auto-title config from the conversation meta-skill."""
        if not self._skill_loader:
            return {}
        try:
            cfg = self._skill_loader.load_skill_config_file("conversation", "auto-title.yaml")
            return cfg if isinstance(cfg, dict) else {}
        except Exception:
            return {}

    async def create_conversation(
        self, title: str | None = None, conversation_id: str | None = None
    ) -> str:
        """Create a new conversation. Returns conversation ID."""
        cid = conversation_id or uuid.uuid4().hex
        now = datetime.now(UTC).isoformat()
        await self._db.execute(
            "INSERT INTO conversations (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (cid, title or "New conversation", now, now),
        )
        await self._db.commit()
        return cid

    # ── Conversation titling ──────────────────────────────────────────
    _CHANNEL_PREFIX_RE = re.compile(r"^\[Channel:[^\]]*\]\s*")
    _SENDER_RE = re.compile(r"\[Channel:[^\]]*Sender:\s*([^|\]]+?)\s*(\|\s*self-chat\s*)?\]")

    @classmethod
    def _strip_channel_prefix(cls, text: str) -> str:
        """Drop a leading ``[Channel: … | Sender: …]`` envelope from stored text."""
        return cls._CHANNEL_PREFIX_RE.sub("", text or "").strip()

    @classmethod
    def snippet_title(cls, text: str, limit: int = 48) -> str:
        """A human title from a message body: strip the channel envelope,
        collapse newlines, truncate. The ChatGPT default until the LLM
        auto-title produces a nicer topic label."""
        t = cls._strip_channel_prefix(text).replace("\n", " ").strip()
        # Drop a leading image-markdown (receipt photos) so a title isn't "![…]".
        t = re.sub(r"^!\[[^\]]*\]\([^)]*\)\s*", "", t).strip()
        if len(t) > limit:
            t = t[:limit].rstrip() + "…"
        return t

    async def _friendly_channel_title(self, conversation_id: str) -> str | None:
        """A clean sidebar label for a ``channel-<name>-<chat_id>`` thread:
        ``"Telegram (You)"`` for the owner's own chat, ``"Telegram — <sender>"``
        otherwise, falling back to the bare channel name. Never the raw chat id.
        """
        parts = conversation_id.split("-", 2)
        if len(parts) < 3 or not parts[1]:
            return None
        channel = parts[1].capitalize()
        # Scan the most RECENT user messages for a Sender / self-chat marker —
        # recent turns carry the current "[Channel: … | self-chat]" envelope,
        # whereas the oldest messages may be receipt photos with no marker.
        cur = await self._db_read.execute(
            "SELECT content FROM messages WHERE conversation_id = ? AND role = 'user' "
            "ORDER BY created_at DESC LIMIT 10",
            (conversation_id,),
        )
        rows = await cur.fetchall()
        sender = ""
        for (content,) in rows:
            m = self._SENDER_RE.search(content or "")
            if m:
                if m.group(2):  # "| self-chat"
                    return f"{channel} (You)"
                sender = (m.group(1) or "").strip()
                if sender:
                    break
        return f"{channel} — {sender}" if sender else channel

    async def _first_user_snippet(self, conversation_id: str) -> str | None:
        cur = await self._db_read.execute(
            "SELECT content FROM messages WHERE conversation_id = ? AND role = 'user' "
            "ORDER BY created_at ASC LIMIT 1",
            (conversation_id,),
        )
        row = await cur.fetchone()
        if not row:
            return None
        snip = self.snippet_title(row[0])
        return snip or None

    async def backfill_titles(self) -> int:
        """Give every unnamed / crudely-named conversation a real title.

        The sidebar was a wall of "New conversation" (≈half the threads)
        because auto-title only runs after a *successful* turn — so every
        conversation whose LLM turn failed (e.g. the provider-out-of-credit
        window) stayed generic. This is the self-healing backfill:

        - **Channel threads** (`channel-<name>-<chat_id>`) → a friendly
          channel label from the first messages ("Telegram (You)" /
          "Telegram — <sender>"), replacing "New conversation" AND the
          crude "Telegram — <numeric-chat-id>" this method used to write.
        - **Web threads** still titled "New conversation" → a snippet of the
          first user message (the LLM auto-title upgrades it later).

        Idempotent; safe every boot. Returns the number of rows retitled.
        """
        cur = await self._db.execute(
            "SELECT id, title FROM conversations "
            "WHERE title = 'New conversation' OR id LIKE 'channel-%'"
        )
        rows = await cur.fetchall()
        retitled = 0
        for cid, title in rows:
            new_title: str | None = None
            if cid.startswith("channel-"):
                # Only touch the default, a crude title that leaks the raw
                # chat id, or a bare channel name (upgradable to "(You)" /
                # "— <sender>") — never overwrite a name the user chose.
                _parts = cid.split("-", 2)
                chat_id = _parts[2] if len(_parts) >= 3 else ""
                bare = _parts[1].capitalize() if len(_parts) >= 2 else ""
                crude = (
                    title == "New conversation"
                    or (chat_id and chat_id in title)
                    or title == bare
                )
                if crude:
                    new_title = await self._friendly_channel_title(cid)
            elif title == "New conversation":
                new_title = await self._first_user_snippet(cid)
            if new_title and new_title != title:
                await self._db.execute(
                    "UPDATE conversations SET title = ? WHERE id = ?",
                    (new_title, cid),
                )
                retitled += 1
        if retitled:
            await self._db.commit()
        return retitled

    async def signal_ws_push(self, conversation_id: str) -> None:
        """Record that ``conversation_id`` got a new message from another
        process, so the web process's relay can nudge any open chat socket
        to reload. Fire-and-forget; a failure here never blocks the turn.

        Written by the scheduler process (channel poller) after storing a
        channel turn. The web process drains via :meth:`drain_ws_push_signals`.
        """
        if not conversation_id:
            return
        try:
            now = datetime.now(UTC).isoformat()
            await self._db.execute(
                "INSERT INTO ws_push_signal (conversation_id, created_at) VALUES (?, ?)",
                (conversation_id, now),
            )
            await self._db.commit()
        except Exception:
            log.debug("signal_ws_push failed for %s", conversation_id, exc_info=True)

    async def drain_ws_push_signals(self, limit: int = 200) -> list[str]:
        """Pop pending live-push signals and return their conversation ids.

        Reads then deletes the drained rows in one transaction so a signal
        is delivered at most once. Returns the DISTINCT conversation ids
        (deduped — many messages in a burst collapse to one reload). Empty
        list on the common no-pending path. Fail-soft: returns [] on error.
        """
        try:
            cur = await self._db.execute(
                "SELECT id, conversation_id FROM ws_push_signal ORDER BY id LIMIT ?",
                (limit,),
            )
            rows = await cur.fetchall()
            if not rows:
                return []
            ids = [r[0] for r in rows]
            placeholders = ",".join("?" for _ in ids)
            await self._db.execute(
                f"DELETE FROM ws_push_signal WHERE id IN ({placeholders})",  # noqa: S608 — ids are ints
                ids,
            )
            await self._db.commit()
            # Preserve first-seen order while deduping.
            seen: set[str] = set()
            out: list[str] = []
            for _id, conv in rows:
                if conv and conv not in seen:
                    seen.add(conv)
                    out.append(conv)
            return out
        except Exception:
            log.debug("drain_ws_push_signals failed", exc_info=True)
            return []

    def bind_privacy(self, contract) -> None:
        self._privacy_contract = contract

    def replay_after(self) -> str:
        return self._privacy_contract.replay_after() if self._privacy_contract is not None else ""

    def _message_time(self) -> str:
        # Windows can give consecutive writes the same wall time. Compaction
        # and replay use a strict timestamp cursor, so a tie loses messages.
        now = datetime.now(UTC)
        if self._last_message_time is not None and now <= self._last_message_time:
            now = self._last_message_time + timedelta(microseconds=1)
        self._last_message_time = now
        return now.isoformat(timespec="microseconds")

    async def add_message(
        self, conversation_id: str, role: str, content: str,
        provenance: dict | None = None,
        *, message_id: str | None = None,
    ) -> str:
        """Store a message. Returns message ID.

        Lazily creates the conversation row if it does not exist yet, so
        opening a chat UI without sending anything never leaves an empty
        row in the list.

        *provenance* is an optional dict stamped on user messages at the
        channel boundary — ``{kind, source_channel, origin_session,
        source_tool}``.  Stored as JSON in the ``provenance`` column so
        every message row carries its full origin context.

        ``message_id`` optionally supplies a stable idempotency identity for
        durable notification retries. An existing identical row is reused;
        reusing its identity for different content is rejected.
        """
        import json as _json

        mid = message_id or uuid.uuid4().hex
        now = self._message_time()
        token_count = len(content) // 4  # rough approximation
        prov_json = _json.dumps(provenance) if provenance else None
        # The first user message becomes the initial title (ChatGPT default)
        # so a brand-new web thread is never shown as "New conversation" —
        # the LLM auto-title upgrades it to a topic label on a good turn.
        # INSERT OR IGNORE means channel threads (pre-created with a proper
        # title) and existing conversations keep their title untouched.
        _lazy_title = "New conversation"
        if role == "user":
            _snip = self.snippet_title(content)
            if _snip:
                _lazy_title = _snip
        await self._db.execute(
            "INSERT OR IGNORE INTO conversations (id, title, created_at, updated_at) "
            "SELECT ?, ?, ?, ? WHERE NOT EXISTS (SELECT 1 FROM messages WHERE id = ?)",
            (conversation_id, _lazy_title, now, now, mid),
        )
        inserted = await self._db.execute(
            "INSERT OR IGNORE INTO messages (id, conversation_id, role, content, created_at, token_count, provenance) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (mid, conversation_id, role, content, now, token_count, prov_json),
        )
        if inserted.rowcount == 0:
            existing = await self._db.execute(
                "SELECT conversation_id, role, content, provenance FROM messages WHERE id = ?", (mid,),
            )
            row = await existing.fetchone()
            await self._db.commit()
            if tuple(row or ()) != (conversation_id, role, content, prov_json):
                raise ValueError("Message identity already belongs to different content")
            return mid
        # Touch updated_at and auto-unarchive: a new message on an archived
        # thread pulls it back into the sidebar, matching every messaging app.
        await self._db.execute(
            "UPDATE conversations SET updated_at = ?, archived = 0 WHERE id = ?",
            (now, conversation_id),
        )
        await self._db.commit()
        # P4.4 — invalidate the prefetch cache messages slot for this conv
        # so the next `get_context_messages` call doesn't serve a snapshot
        # that's missing the row we just added. Fail-soft.
        self._invalidate_prefetch_messages(conversation_id)
        # GAP 2/3 — make this turn keyword- AND semantically-searchable
        # immediately (both fire-and-forget).
        self._index_one(mid)
        self._embed_one(mid)
        return mid

    async def upsert_assistant_message(
        self,
        conversation_id: str,
        content: str,
        *,
        message_id: str | None = None,
        streaming: bool = True,
        model: str | None = None,
        branch_group_id: str | None = None,
        provenance: dict | None = None,
    ) -> str:
        """Create-or-update an assistant message. Returns the message id.

        ``provenance`` (A1, 2026-09-02) stamps origin on the REPLY — today
        ``{kind: 'bot_thread', agent_key}`` when a bound bot answered. Same
        discipline as ``model``: ``None`` leaves the column untouched on
        UPDATE (mid-stream upserts do not carry it), NULL on INSERT.

        The incremental-persist path (2026-04-19): chat_stream writes a
        draft assistant row at stream start (no ``message_id``), then
        updates the same row as chunks arrive (with ``message_id`` +
        ``streaming=True``), then finalizes on ``done=True`` (with
        ``message_id`` + ``streaming=False``). If the WebSocket is
        dropped mid-stream, whatever content has been persisted so far
        survives — the user sees partial text on reconnect instead of
        an empty page.

        Lazily creates the conversation row if missing, same as
        ``add_message``. Updates ``conversations.updated_at`` on every
        call so the conversation sorts correctly in the sidebar.

        ``model`` (optional) is the LLM model id that produced this
        message. Persisted on the row so the UI can render a per-message
        chip showing which model fired (matters under hybrid routing
        where different turns can land on different models). ``None``
        leaves the column unchanged on UPDATE (so mid-stream upserts
        don't clobber a previously-stamped value) and stores empty
        string on INSERT.

        ``branch_group_id`` (optional) stamps the new reply into a sibling
        branch group so message branching can render ``< n/m >`` and switch
        between alternative replies. Applied ONLY on the INSERT path (the
        first upsert of a turn) — mid-stream UPDATE upserts never touch it,
        so a regenerated reply keeps the group id it was seeded with. ``None``
        leaves the column NULL (unbranched, the common case).
        """
        await self._ensure_schema()
        now = self._message_time()
        streaming_flag = 1 if streaming else 0
        token_count = len(content) // 4
        model_value = model if model is not None else ""
        prov_json = json.dumps(provenance) if provenance else None

        if message_id is None:
            mid = uuid.uuid4().hex
            await self._db.execute(
                "INSERT OR IGNORE INTO conversations (id, title, created_at, updated_at) "
                "VALUES (?, ?, ?, ?)",
                (conversation_id, "New conversation", now, now),
            )
            await self._db.execute(
                "INSERT INTO messages "
                "(id, conversation_id, role, content, created_at, token_count, streaming, model, "
                " branch_group_id, provenance) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (mid, conversation_id, "assistant", content, now, token_count, streaming_flag,
                 model_value, branch_group_id, prov_json),
            )
            await self._db.execute(
                "UPDATE conversations SET updated_at = ?, archived = 0 WHERE id = ?",
                (now, conversation_id),
            )
            await self._db.commit()
            # P4.4 — drop cached messages slot since we just added a new
            # assistant draft row. Subsequent chunk UPDATEs to this same
            # row don't re-invalidate (cache would have already been
            # invalidated by the user-message add_message that opened
            # the turn).
            self._invalidate_prefetch_messages(conversation_id)
            # GAP 2 — index only a one-shot complete insert (streaming=False);
            # a streaming draft starts empty and is indexed on finalize below.
            if not streaming:
                self._index_one(mid)
                self._embed_one(mid)
            return mid

        # UPDATE path — same row, new content. Do NOT rewrite created_at
        # (clients key off it for ordering). Refresh conversation
        # updated_at so the sidebar surfaces the activity. Only touch
        # the model column when the caller passed a non-None value;
        # mid-stream chunk upserts don't carry it.
        if model is not None:
            await self._db.execute(
                "UPDATE messages SET content = ?, token_count = ?, streaming = ?, model = ? WHERE id = ?",
                (content, token_count, streaming_flag, model_value, message_id),
            )
        else:
            await self._db.execute(
                "UPDATE messages SET content = ?, token_count = ?, streaming = ? WHERE id = ?",
                (content, token_count, streaming_flag, message_id),
            )
        if prov_json is not None:
            await self._db.execute(
                "UPDATE messages SET provenance = ? WHERE id = ?", (prov_json, message_id),
            )
        await self._db.execute(
            "UPDATE conversations SET updated_at = ?, archived = 0 WHERE id = ?",
            (now, conversation_id),
        )
        await self._db.commit()
        # GAP 2 — index on FINALIZE only (streaming=False), not on every chunk
        # upsert, so a 200-chunk reply re-indexes once, not 200×.
        if not streaming:
            self._index_one(message_id)
            self._embed_one(message_id)
        return message_id

    async def cleanup_orphan_streaming_messages(
        self,
        *,
        max_age_seconds: int = 300,
        sentinel_suffix: str = (
            "\n\n⚠ Reply did not complete — the server restarted mid-stream."
        ),
    ) -> dict:
        """Finalize any ``streaming=1`` rows older than ``max_age_seconds``.

        Closes the "server restarted mid-stream" failure mode (P3.2,
        Hermes-borrow auto-resume): when the python process dies hard
        (SIGKILL / power loss / supervised restart), the ``finally``
        block in ``chat_stream`` doesn't run, so the draft assistant
        row is left with ``streaming=1`` forever. The UI sees a frozen
        "thinking" cursor that never resolves.

        This helper runs ONCE at boot from ``main.py`` lifespan
        startup. Idempotent: a second call on a clean DB is a no-op.
        Pure SQL — no LLM, no network.

        Args:
            max_age_seconds: Only finalize rows whose ``created_at`` is
                older than this many seconds ago. Default 300s = 5 min
                — well past any legitimate active stream, including
                long-running ``research_deep`` / ``research_paper``
                tool calls that pause the stream for minutes before
                emitting the next chunk. Lower this only if you
                tolerate killing real in-flight turns from a parallel
                worker process.
            sentinel_suffix: Appended to the row's content so the user
                sees WHY the reply stopped. Empty string disables the
                append (just clears the streaming flag).

        Returns:
            ``{"finalized": int, "max_age_seconds": int}``. ``finalized``
            is the count of rows updated (zero on a clean DB).
        """
        await self._ensure_schema()
        cutoff_iso = datetime.fromtimestamp(
            datetime.now(UTC).timestamp() - max_age_seconds, tz=UTC,
        ).isoformat()
        # Two-step (count via SELECT, then UPDATE) so we can return an
        # accurate count without depending on cursor.rowcount which
        # varies in shape across aiosqlite versions.
        async with self._db.execute(
            "SELECT COUNT(*) FROM messages "
            "WHERE streaming = 1 AND created_at < ?",
            (cutoff_iso,),
        ) as cursor:
            row = await cursor.fetchone()
            count = int(row[0]) if row else 0
        if count == 0:
            return {"finalized": 0, "max_age_seconds": max_age_seconds}
        if sentinel_suffix:
            # Append the sentinel only when the row's content doesn't
            # already carry it — defensive against repeated calls if a
            # caller invokes this multiple times before adding fresh
            # streaming rows.
            await self._db.execute(
                "UPDATE messages SET "
                "  content = CASE "
                "    WHEN content LIKE ? THEN content "
                "    ELSE content || ? "
                "  END, "
                "  streaming = 0 "
                "WHERE streaming = 1 AND created_at < ?",
                (f"%{sentinel_suffix}%", sentinel_suffix, cutoff_iso),
            )
        else:
            await self._db.execute(
                "UPDATE messages SET streaming = 0 "
                "WHERE streaming = 1 AND created_at < ?",
                (cutoff_iso,),
            )
        await self._db.commit()
        return {"finalized": count, "max_age_seconds": max_age_seconds}

    async def add_tool_message(
        self,
        conversation_id: str,
        tool_name: str,
        tool_input: dict,
        result: dict,
        *,
        status: str = "ok",
        duration_ms: int = 0,
    ) -> str:
        """Persist a tool-call trace as a ``role=tool`` message.

        Every tool call the agent runs during a chat turn leaves a
        visible trace in conversation history so the UI can render it
        as an expandable card ("Claude used tool X → {result preview}").
        Content is a compact JSON payload: the tool name, key input
        hints, outcome classification, truncated result preview.
        Returns the message id so downstream handlers can cross-link.
        """
        import json as _json

        await self._ensure_schema()
        payload = {
            "tool": tool_name,
            "input_keys": sorted(tool_input.keys()) if isinstance(tool_input, dict) else [],
            "status": status,
            "duration_ms": duration_ms,
        }
        if isinstance(result, dict):
            payload["result_keys"] = sorted(result.keys())[:12]
            err = result.get("error")
            if isinstance(err, str) and err:
                payload["error_preview"] = err[:240]
        body = _json.dumps(payload)

        mid = uuid.uuid4().hex
        now = self._message_time()
        await self._db.execute(
            "INSERT OR IGNORE INTO conversations (id, title, created_at, updated_at) "
            "VALUES (?, ?, ?, ?)",
            (conversation_id, "New conversation", now, now),
        )
        await self._db.execute(
            "INSERT INTO messages "
            "(id, conversation_id, role, content, created_at, token_count, streaming) "
            "VALUES (?, ?, ?, ?, ?, ?, 0)",
            (mid, conversation_id, "tool", body, now, len(body) // 4),
        )
        await self._db.execute(
            "UPDATE conversations SET updated_at = ?, archived = 0 WHERE id = ?",
            (now, conversation_id),
        )
        await self._db.commit()
        return mid

    async def get_messages(
        self, conversation_id: str, limit: int = 50
    ) -> list[Message]:
        """Get recent messages for a conversation, ordered by time.

        Text-reader path (memory consolidation, the conversation-read
        tool) — user rows get the image-attachment note re-attached
        (``_replay_attachments_note``), because the stored content of an
        image turn is clean (a single space when image-only) and a blank
        row tells these readers nothing the user actually said.
        """
        # P2.2: pure SELECT — route through the read-replica connection so it
        # doesn't queue behind in-flight writes on _db.
        # Branching: only the active path is visible — superseded siblings
        # (is_active=0) never feed summaries, memory consolidation, or replay.
        cursor = await self._db_read.execute(
            "SELECT role, content, provenance FROM messages "
            "WHERE conversation_id = ? AND COALESCE(is_active, 1) = 1 "
            "AND created_at > ? ORDER BY created_at ASC LIMIT ?",
            (conversation_id, self.replay_after(), limit),
        )
        rows = await cursor.fetchall()
        out: list[Message] = []
        for row in rows:
            content = row[1]
            if row[0] == "user":
                content = self._replay_context_notes(content, row[2])
            out.append(Message(role=row[0], content=content))
        return out

    async def get_messages_detailed(
        self, conversation_id: str, limit: int = 100, before: str | None = None,
        *, owner_history: bool = False,
    ) -> list[dict]:
        """Fetch messages with the metadata the UI needs to render them:
        id, role, content, streaming flag, created_at. The streaming flag
        lets the chat UI show an in-flight cursor on draft assistant rows
        (set to True while a turn is being written, cleared when the turn
        finalizes). Used by ``GET /api/conversations/{id}/messages``.

        ``before`` (a ``created_at`` cursor) pages further back into history:
        when set, returns the newest ``limit`` messages STRICTLY OLDER than it,
        so scroll-to-top lazy-loading walks the full thread. ``created_at`` is
        microsecond-precise and monotonic per conversation, so a strict ``<``
        cursor never skips or duplicates a row at the page boundary.
        """
        await self._ensure_schema()
        # P2.2: pure SELECT — read-replica path. Migration above runs on _db
        # (writer) because ALTER is a DDL write.
        #
        # Return the MOST RECENT ``limit`` messages, displayed oldest-first.
        # A chat pane must show the tail of the conversation (a Telegram
        # thread with 129 messages should show today's turns, not messages
        # 1–100). The prior ``ORDER BY created_at ASC LIMIT`` returned the
        # OLDEST ``limit`` rows, so anything past ``limit`` messages hid the
        # newest ones entirely. Inner query grabs the newest ``limit`` (DESC),
        # outer re-sorts ascending for render. Matches get_context_messages,
        # which already takes the newest window for the LLM.
        # Branching: filter to the active path (``COALESCE(is_active,1)=1``)
        # so superseded siblings never render, and compute ``branch_index`` /
        # ``branch_count`` for the active row via correlated subqueries over its
        # ``branch_group_id``, counting same-role siblings (assistant reply
        # regenerations in Cut 1; user prompt versions in Cut 2 — a group is
        # always single-role). count=1 / index=0 when unbranched
        # (branch_group_id IS NULL) — the UI hides the ``< n/m >`` control
        # unless count>1.
        _select = (
            "SELECT id, role, content, created_at, streaming, model, provenance, "
            "       branch_index, branch_count FROM ("
            "  SELECT m.id, m.role, m.content, m.created_at, "
            "         COALESCE(m.streaming, 0) AS streaming, COALESCE(m.model, '') AS model, "
            "         m.provenance, "
            "         CASE WHEN m.branch_group_id IS NULL THEN 0 ELSE ("
            "           SELECT COUNT(*) FROM messages s "
            "           WHERE s.conversation_id = m.conversation_id "
            "             AND s.role = m.role AND s.branch_group_id = m.branch_group_id "
            "             AND s.created_at < m.created_at"
            "         ) END AS branch_index, "
            "         CASE WHEN m.branch_group_id IS NULL THEN 1 ELSE ("
            "           SELECT COUNT(*) FROM messages s "
            "           WHERE s.conversation_id = m.conversation_id "
            "             AND s.role = m.role AND s.branch_group_id = m.branch_group_id"
            "         ) END AS branch_count "
            "  FROM messages m "
            "  WHERE m.conversation_id = ? AND COALESCE(m.is_active, 1) = 1 AND m.created_at > ? "
        )
        floor = "" if owner_history else self.replay_after()
        if before:
            cursor = await self._db_read.execute(
                _select
                + "    AND m.created_at < ? "
                "  ORDER BY m.created_at DESC LIMIT ?"
                ") ORDER BY created_at ASC",
                (conversation_id, floor, before, limit),
            )
        else:
            cursor = await self._db_read.execute(
                _select
                + "  ORDER BY m.created_at DESC LIMIT ?"
                ") ORDER BY created_at ASC",
                (conversation_id, floor, limit),
            )
        rows = await cursor.fetchall()
        out: list[dict] = []
        for row in rows:
            msg = {
                "id": row[0],
                "role": row[1],
                "content": row[2],
                "created_at": row[3],
                "streaming": bool(row[4]),
                "model": row[5],
                "branch_index": int(row[7] or 0),
                "branch_count": int(row[8] or 1),
            }
            # Older subscription receipts can identify the selected model
            # without recording whether the provider confirmed it.
            if msg["role"] == "assistant" and msg["id"].startswith("agent-execution-result-"):
                provenance = self._parse_provenance(row[6]) or {}
                attempt = provenance.get("attempt_id")
                if (
                    provenance.get("kind") == "agent_execution_result"
                    and isinstance(attempt, str)
                    and attempt
                    and msg["id"] == f"agent-execution-result-{attempt}"
                ):
                    msg["execution_attempt_id"] = attempt
                    if provenance.get("model_source") in ("requested", "provider_reported"):
                        msg["model_source"] = provenance["model_source"]
                    model = provenance.get("model")
                    if not msg["model"] and isinstance(model, str):
                        msg["model"] = model
            atts = _attachments_from_provenance(row[6])
            if atts:
                msg["attachments"] = atts
            bot = _agent_key_from_provenance(row[6])
            if bot:
                msg["agent_key"] = bot
            routine = _routine_from_provenance(row[6])
            if routine:
                msg["routine"] = routine
            out.append(msg)
        return out

    async def search_messages(self, query: str, limit: int = 12) -> list[dict]:
        """Cross-conversation message search for the Cmd+K palette.

        Token-AND substring match over user + assistant message content,
        JOINed to the parent conversation for its title. Queries the messages
        table DIRECTLY — independent of the opt-in ``vault_fts`` message index
        (``[storage].input_index``) — so search always works on any install.

        Returns most-recent matches first, each carrying enough to render a
        palette row and deep-link to ``/chat/{conversation_id}?msg={id}``:
        ``{conversation_id, conversation_title, message_id, role, snippet,
        created_at}``. Tool traces + empty rows are excluded.
        """
        await self._ensure_schema()
        tokens = [t for t in (query or "").split() if t.strip()]
        if not tokens:
            return []
        # Token-AND: a message matches when it contains EVERY whitespace-
        # separated term (any order, case-insensitive via LIKE). Fully
        # parameterised — no SQL-injection surface. Cap the token count so a
        # pathological query can't build an enormous WHERE clause.
        clauses = ["m.created_at > ?", "c.created_at > ?"]
        floor = self.replay_after()
        params: list[object] = [floor, floor]
        for tok in tokens[:8]:
            clauses.append("m.content LIKE ? ESCAPE '\\'")
            params.append(f"%{_like_escape(tok)}%")
        where = " AND ".join(clauses)
        sql = (
            "SELECT m.conversation_id, COALESCE(c.title, '') AS ctitle, "
            "       m.id, m.role, m.content, m.created_at "
            "FROM messages m JOIN conversations c ON c.id = m.conversation_id "
            "WHERE m.role IN ('user', 'assistant') AND m.content IS NOT NULL "
            f"  AND TRIM(m.content) != '' AND {where} "
            "ORDER BY m.created_at DESC LIMIT ?"
        )
        params.append(limit)
        cursor = await self._db_read.execute(sql, tuple(params))
        rows = await cursor.fetchall()
        return [
            {
                "conversation_id": row[0],
                "conversation_title": row[1] or "Untitled conversation",
                "message_id": row[2],
                "role": row[3],
                "snippet": _message_snippet(row[4] or "", tokens),
                "created_at": row[5],
            }
            for row in rows
        ]

    async def get_message(
        self, conversation_id: str, message_id: str
    ) -> dict | None:
        """Fetch a single message by id, scoped to its conversation.

        Used by the edit/regenerate flow to validate that the target message
        belongs to the conversation the user is editing in. Returns None if
        the message does not exist OR does not belong to this conversation.
        """
        cursor = await self._db.execute(
            "SELECT id, role, content, created_at FROM messages "
            "WHERE id = ? AND conversation_id = ? AND created_at > ?",
            (message_id, conversation_id, self.replay_after()),
        )
        row = await cursor.fetchone()
        if not row:
            return None
        return {
            "id": row[0],
            "role": row[1],
            "content": row[2],
            "created_at": row[3],
        }

    async def update_user_message_content(
        self, conversation_id: str, message_id: str, new_content: str
    ) -> bool:
        """Rewrite a user message's content. Returns True if updated.

        Refuses to touch non-user messages — agents should not be able to
        rewrite their own past output, and the UI never offers it. The
        caller (PATCH route) is responsible for truncating subsequent
        messages so the conversation stays coherent.
        """
        cursor = await self._db.execute(
            "SELECT role FROM messages WHERE id = ? AND conversation_id = ?",
            (message_id, conversation_id),
        )
        row = await cursor.fetchone()
        if not row or row[0] != "user":
            return False
        token_count = len(new_content) // 4
        await self._db.execute(
            "UPDATE messages SET content = ?, token_count = ? WHERE id = ?",
            (new_content, token_count, message_id),
        )
        now = datetime.now(UTC).isoformat()
        await self._db.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (now, conversation_id),
        )
        await self._db.commit()
        return True

    async def delete_messages_after(
        self,
        conversation_id: str,
        message_id: str,
        *,
        inclusive: bool = False,
        preserve: bool = False,
    ) -> int:
        """Remove every message in this conversation that comes after
        ``message_id`` in time order. Returns the affected row count.

        Used by:
          - **edit**: ``inclusive=False`` — keep the edited user message,
            wipe the assistant reply (and any tool traces) that came from
            the previous version of it.
          - **regenerate**: ``inclusive=False`` against the last user
            message — same shape, wipe everything after the user's last
            turn.

        Cutoff is the target message's ``created_at``. We remove strictly
        after when ``inclusive=False``, otherwise from-and-including the
        cutoff. Returns ``0`` if the target message does not exist (no-op
        rather than raise — caller may have raced with another delete).

        ``preserve`` (message branching, 2026-07-07): when True, SOFT-delete
        (``UPDATE ... SET is_active=0``) the trailing rows instead of hard
        DELETEing them, so the superseded reply survives as a branch sibling.
        Only rows currently on the active path are touched (already-inactive
        siblings from a prior branch are left alone). Default False preserves
        the legacy destructive behavior for any caller that truly wants rows
        gone.
        """
        cursor = await self._db.execute(
            "SELECT created_at FROM messages WHERE id = ? AND conversation_id = ?",
            (message_id, conversation_id),
        )
        row = await cursor.fetchone()
        if not row:
            return 0
        cutoff = row[0]
        op = ">=" if inclusive else ">"
        doomed: list[str] = []
        if preserve:
            cursor = await self._db.execute(
                "UPDATE messages SET is_active = 0 "
                f"WHERE conversation_id = ? AND created_at {op} ? "
                "AND COALESCE(is_active, 1) = 1",
                (conversation_id, cutoff),
            )
        else:
            # Capture the doc-ids before the rows vanish — same reason as
            # delete_conversation. Only the hard-delete branch purges: a
            # preserved branch is still REACHABLE by the user (they can
            # navigate back to that sibling), so it must stay searchable.
            # Soft-delete is curation; only a hard delete is erasure.
            id_cursor = await self._db.execute(
                f"SELECT id FROM messages WHERE conversation_id = ? AND created_at {op} ?",  # noqa: S608 — op is a literal
                (conversation_id, cutoff),
            )
            doomed = [r[0] for r in await id_cursor.fetchall()]
            cursor = await self._db.execute(
                f"DELETE FROM messages WHERE conversation_id = ? AND created_at {op} ?",
                (conversation_id, cutoff),
            )
        deleted = cursor.rowcount or 0
        # Refresh updated_at so the sidebar order stays current.
        now = datetime.now(UTC).isoformat()
        await self._db.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (now, conversation_id),
        )
        await self._db.commit()
        await self._purge_message_docs(doomed)
        return deleted

    async def prepare_branch(
        self, conversation_id: str, anchor_message_id: str,
    ) -> str | None:
        """Stamp the active reply after ``anchor_message_id`` with a
        ``branch_group_id`` and return it, so the fresh regenerated reply can
        join the same sibling group.

        Message-branching entry point shared by edit + regenerate. Does NOT
        soft-delete — the caller pairs this with
        ``delete_messages_after(..., preserve=True)`` (which reports the
        truncation count). Steps:

        1. Find the currently-active assistant reply strictly after the anchor
           (the reply about to be superseded).
        2. Resolve the sibling group id: reuse the reply's existing
           ``branch_group_id`` when it already belongs to a group (2nd+
           regenerate), else mint a new uuid and stamp it on that reply.

        Returns the ``branch_group_id`` (existing or newly minted), or ``None``
        when there is no active assistant reply after the anchor (nothing to
        branch — the regenerated reply is simply the first on this turn).
        """
        await self._ensure_schema()
        cursor = await self._db.execute(
            "SELECT created_at FROM messages WHERE id = ? AND conversation_id = ?",
            (anchor_message_id, conversation_id),
        )
        anchor = await cursor.fetchone()
        if not anchor:
            return None
        anchor_cutoff = anchor[0]

        # The active assistant reply immediately after the anchor.
        cursor = await self._db.execute(
            "SELECT id, branch_group_id FROM messages "
            "WHERE conversation_id = ? AND role = 'assistant' AND created_at > ? "
            "AND COALESCE(is_active, 1) = 1 "
            "ORDER BY created_at DESC LIMIT 1",
            (conversation_id, anchor_cutoff),
        )
        reply = await cursor.fetchone()
        if not reply:
            return None
        reply_id, existing_group = reply[0], reply[1]
        group_id = existing_group or uuid.uuid4().hex
        if not existing_group:
            await self._db.execute(
                "UPDATE messages SET branch_group_id = ? WHERE id = ?",
                (group_id, reply_id),
            )
            await self._db.commit()
        return group_id

    async def _active_tail_ids(
        self, conversation_id: str, from_created_at: str,
    ) -> list[str]:
        """Return the ids of every ACTIVE message at/after ``from_created_at``.

        Because the active path is linear and ordered by ``created_at``, the
        active rows from a user message onward ARE that message's downstream
        subtree (its reply, following turns, and whichever nested branch
        selections are currently active). This is the snapshot a prompt version
        stores so a later switch-back restores the exact subtree — including
        nested branch choices — rather than a naive time-range.
        """
        cursor = await self._db.execute(
            "SELECT id FROM messages "
            "WHERE conversation_id = ? AND created_at >= ? AND COALESCE(is_active, 1) = 1 "
            "ORDER BY created_at ASC",
            (conversation_id, from_created_at),
        )
        return [r[0] for r in await cursor.fetchall()]

    async def branch_user_message(
        self, conversation_id: str, message_id: str, new_content: str,
    ) -> dict | None:
        """Edit a user message by creating a new PROMPT VERSION (Cut 2).

        Instead of rewriting the message in place + destroying its downstream
        turns, this preserves the old prompt + its entire subtree as an
        inactive sibling and inserts the edited prompt as the new active
        version. The user navigates versions with ``< n/m >`` on the user
        bubble; switching restores the other version's subtree intact.

        Steps (one commit):
          1. Snapshot the old prompt's active tail (itself + downstream) into
             its ``restore_set`` so a switch-back restores the exact subtree.
          2. Deactivate that whole tail (is_active=0), old prompt included.
          3. Resolve the version group: reuse the old prompt's
             ``branch_group_id`` (2nd+ edit) or mint one and stamp it.
          4. Insert the edited prompt as a NEW active user row in the same
             group, at the current time (end of the thread).

        Returns ``{new_message_id, branch_group_id, replay_text}`` — the caller
        drives the WebSocket regenerate against the new active path to produce a
        fresh reply. Returns ``None`` when the target is missing or not a user
        message (the caller falls back / 400s).
        """
        await self._ensure_schema()
        cursor = await self._db.execute(
            "SELECT role, created_at, branch_group_id FROM messages "
            "WHERE id = ? AND conversation_id = ?",
            (message_id, conversation_id),
        )
        row = await cursor.fetchone()
        if not row or row[0] != "user":
            return None
        old_created_at, existing_group = row[1], row[2]

        # 1+2. Snapshot the old prompt's active tail, store it on the old row,
        # then deactivate the tail (old prompt included — it's now a version).
        tail_ids = await self._active_tail_ids(conversation_id, old_created_at)
        group_id = existing_group or uuid.uuid4().hex
        import json as _json
        await self._db.execute(
            "UPDATE messages SET restore_set = ?, branch_group_id = ? WHERE id = ?",
            (_json.dumps(tail_ids), group_id, message_id),
        )
        await self._db.execute(
            "UPDATE messages SET is_active = 0 "
            "WHERE conversation_id = ? AND created_at >= ? AND COALESCE(is_active, 1) = 1",
            (conversation_id, old_created_at),
        )

        # 4. Insert the edited prompt as the new active version at end-of-thread.
        new_id = uuid.uuid4().hex
        now = self._message_time()
        token_count = len(new_content) // 4
        await self._db.execute(
            "INSERT INTO messages "
            "(id, conversation_id, role, content, created_at, token_count, is_active, "
            " branch_group_id) "
            "VALUES (?, ?, 'user', ?, ?, ?, 1, ?)",
            (new_id, conversation_id, new_content, now, token_count, group_id),
        )
        await self._db.execute(
            "UPDATE conversations SET updated_at = ?, archived = 0 WHERE id = ?",
            (now, conversation_id),
        )
        await self._db.commit()
        self._invalidate_prefetch_messages(conversation_id)
        self._index_one(new_id)
        self._embed_one(new_id)
        return {
            "new_message_id": new_id,
            "branch_group_id": group_id,
            "replay_text": new_content,
        }

    async def list_branch_siblings(
        self, conversation_id: str, message_id: str,
    ) -> list[dict]:
        """Return every sibling in ``message_id``'s branch group, oldest-first,
        each as ``{id, created_at, is_active, index}``.

        Works for both group kinds — assistant reply regenerations (Cut 1) and
        user prompt versions (Cut 2) — by matching the target message's own
        role. Empty list when the message doesn't exist, isn't in this
        conversation, or carries no ``branch_group_id`` (unbranched). ``index``
        is the 0-based position the switch endpoint uses to resolve a target.
        """
        cursor = await self._db.execute(
            "SELECT role, branch_group_id FROM messages WHERE id = ? AND conversation_id = ?",
            (message_id, conversation_id),
        )
        row = await cursor.fetchone()
        if not row or not row[1]:
            return []
        role, group_id = row[0], row[1]
        cursor = await self._db.execute(
            "SELECT id, created_at, COALESCE(is_active, 1) FROM messages "
            "WHERE conversation_id = ? AND role = ? AND branch_group_id = ? "
            "ORDER BY created_at ASC",
            (conversation_id, role, group_id),
        )
        rows = await cursor.fetchall()
        return [
            {"id": r[0], "created_at": r[1], "is_active": bool(r[2]), "index": i}
            for i, r in enumerate(rows)
        ]

    async def switch_active_branch(
        self, conversation_id: str, target_message_id: str,
    ) -> bool:
        """Make ``target_message_id`` the active version in its branch group.

        Dispatches by the target's role:
          - **assistant** (Cut 1) — swap the trailing reply + its tool traces
            (last-turn only; refuses a mid-conversation switch).
          - **user** (Cut 2) — swap the whole PROMPT VERSION subtree via the
            stored ``restore_set`` snapshots (works at any position, nesting-
            safe).

        Returns True on a successful switch, False when refused (missing /
        wrong-conversation target, no ``branch_group_id``, or an assistant
        mid-conversation switch).
        """
        await self._ensure_schema()
        cursor = await self._db.execute(
            "SELECT role, created_at, branch_group_id FROM messages "
            "WHERE id = ? AND conversation_id = ?",
            (target_message_id, conversation_id),
        )
        target = await cursor.fetchone()
        if not target or not target[2]:
            return False
        if target[0] == "user":
            return await self._switch_user_version(
                conversation_id, target_message_id, target[1], target[2],
            )
        if target[0] != "assistant":
            return False
        t_target, group_id = target[1], target[2]

        # All siblings, oldest-first, so we can find the group's time bounds.
        cursor = await self._db.execute(
            "SELECT created_at FROM messages "
            "WHERE conversation_id = ? AND role = 'assistant' AND branch_group_id = ? "
            "ORDER BY created_at ASC",
            (conversation_id, group_id),
        )
        sib_rows = await cursor.fetchall()
        if not sib_rows:
            return False
        earliest = sib_rows[0][0]
        latest = sib_rows[-1][0]

        # Guard: refuse to switch a mid-conversation branch (a later user turn
        # exists). Only the last turn is safely switchable in Cut 1.
        cursor = await self._db.execute(
            "SELECT COUNT(*) FROM messages "
            "WHERE conversation_id = ? AND role = 'user' AND created_at > ?",
            (conversation_id, latest),
        )
        later = await cursor.fetchone()
        if later and int(later[0]) > 0:
            return False

        # Anchor = the last user message before the earliest sibling.
        cursor = await self._db.execute(
            "SELECT MAX(created_at) FROM messages "
            "WHERE conversation_id = ? AND role = 'user' AND created_at < ?",
            (conversation_id, earliest),
        )
        anchor_row = await cursor.fetchone()
        anchor_cutoff = anchor_row[0] if anchor_row else None

        # Lower bound of the target's tool window = the previous sibling's
        # created_at, or the anchor when the target is the earliest sibling.
        prev = [c[0] for c in sib_rows if c[0] < t_target]
        lower = prev[-1] if prev else anchor_cutoff

        # Deactivate the entire post-anchor tail. When there's no anchor
        # (shouldn't happen — a reply always follows a user message), fall back
        # to the earliest sibling so we never disturb earlier turns.
        deactivate_floor = anchor_cutoff if anchor_cutoff is not None else earliest
        _floor_op = ">" if anchor_cutoff is not None else ">="
        await self._db.execute(
            "UPDATE messages SET is_active = 0 "
            f"WHERE conversation_id = ? AND created_at {_floor_op} ?",
            (conversation_id, deactivate_floor),
        )
        # Reactivate the chosen reply.
        await self._db.execute(
            "UPDATE messages SET is_active = 1 WHERE id = ?",
            (target_message_id,),
        )
        # Reactivate the chosen reply's own tool traces (the tools created
        # between its lower bound and its own timestamp).
        if lower is not None:
            await self._db.execute(
                "UPDATE messages SET is_active = 1 "
                "WHERE conversation_id = ? AND role = 'tool' "
                "AND created_at > ? AND created_at < ?",
                (conversation_id, lower, t_target),
            )
        now = datetime.now(UTC).isoformat()
        await self._db.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (now, conversation_id),
        )
        await self._db.commit()
        self._invalidate_prefetch_messages(conversation_id)
        return True

    async def _switch_user_version(
        self, conversation_id: str, target_id: str, target_created_at: str, group_id: str,
    ) -> bool:
        """Switch the active PROMPT VERSION (Cut 2) to ``target_id``.

        Snapshot-restore: the active path is linear, so the CURRENTLY-active
        version's subtree is exactly the active tail from its own timestamp. We
        (1) re-snapshot that tail onto the current version (capturing any nested
        branch selections made while it was active), (2) deactivate it, then
        (3) reactivate the target version's stored ``restore_set`` — the exact
        subtree it owned when superseded. This is correct under arbitrary
        nesting because each snapshot records the precise active-row set, not a
        time-range.
        """
        import json as _json

        # The current active member of this group (there is exactly one).
        cursor = await self._db.execute(
            "SELECT id, created_at FROM messages "
            "WHERE conversation_id = ? AND role = 'user' AND branch_group_id = ? "
            "AND COALESCE(is_active, 1) = 1 "
            "ORDER BY created_at ASC LIMIT 1",
            (conversation_id, group_id),
        )
        current = await cursor.fetchone()
        if current and current[0] == target_id:
            return True  # already active — no-op

        # 1+2. Re-snapshot the current version's live tail, then deactivate it.
        if current is not None:
            cur_tail = await self._active_tail_ids(conversation_id, current[1])
            await self._db.execute(
                "UPDATE messages SET restore_set = ? WHERE id = ?",
                (_json.dumps(cur_tail), current[0]),
            )
            if cur_tail:
                _ph = ",".join("?" * len(cur_tail))
                await self._db.execute(
                    f"UPDATE messages SET is_active = 0 WHERE id IN ({_ph})",
                    tuple(cur_tail),
                )

        # 3. Reactivate the target version's stored subtree. Fall back to the
        # target row alone if no snapshot was recorded (defensive — a well-
        # formed version always has one).
        cursor = await self._db.execute(
            "SELECT restore_set FROM messages WHERE id = ?", (target_id,),
        )
        rs_row = await cursor.fetchone()
        restore_ids: list[str] = []
        if rs_row and rs_row[0]:
            try:
                loaded = _json.loads(rs_row[0])
                if isinstance(loaded, list):
                    restore_ids = [str(x) for x in loaded]
            except (ValueError, TypeError):
                restore_ids = []
        if not restore_ids:
            restore_ids = [target_id]
        _ph = ",".join("?" * len(restore_ids))
        await self._db.execute(
            f"UPDATE messages SET is_active = 1 WHERE conversation_id = ? AND id IN ({_ph})",
            (conversation_id, *restore_ids),
        )
        now = datetime.now(UTC).isoformat()
        await self._db.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (now, conversation_id),
        )
        await self._db.commit()
        self._invalidate_prefetch_messages(conversation_id)
        return True

    async def get_last_user_message(self, conversation_id: str) -> dict | None:
        """Return the most recent ``role=user`` message, or None.

        Used by the regenerate flow to find what the agent should reply
        to after the assistant turn has been wiped. Filters to the ACTIVE
        path — after a Cut 2 prompt-version switch the newest user row by
        time may be an inactive version, so an unfiltered query would
        regenerate against the wrong prompt.
        """
        cursor = await self._db.execute(
            "SELECT id, role, content, created_at FROM messages "
            "WHERE conversation_id = ? AND role = 'user' AND COALESCE(is_active, 1) = 1 "
            "AND created_at > ? ORDER BY created_at DESC LIMIT 1",
            (conversation_id, self.replay_after()),
        )
        row = await cursor.fetchone()
        if not row:
            return None
        return {
            "id": row[0],
            "role": row[1],
            "content": row[2],
            "created_at": row[3],
        }

    async def get_last_user_provenance(self, conversation_id: str) -> dict | None:
        """Parsed provenance for the newest active user message that carries
        an attachment, or None.

        ``route_attachment(when="last")`` uses this when the delivery ledger
        is empty but a prior turn still carries ``attachments`` /
        ``filed_attachments`` — the web-chat failure mode where vision can
        describe the image (or the replayed ``attachments_note``) and the
        tool still answered ``no_recent_attachment``.

        Walks recent user rows newest-first rather than taking the absolute
        newest message: a follow-up text-only turn ("file that to Dev -
        InfraAgent") is the common shape and must not blind recovery to the
        image turn sitting one row earlier.
        """
        cursor = await self._db.execute(
            "SELECT provenance FROM messages "
            "WHERE conversation_id = ? AND role = 'user' AND COALESCE(is_active, 1) = 1 "
            "AND created_at > ? ORDER BY created_at DESC LIMIT 20",
            (conversation_id, self.replay_after()),
        )
        rows = await cursor.fetchall()
        for row in rows:
            if not row or not row[0]:
                continue
            try:
                prov = json.loads(row[0])
            except (ValueError, TypeError):
                continue
            if not isinstance(prov, dict):
                continue
            if self._provenance_carries_attachment(prov):
                return prov
        return None

    @staticmethod
    def _provenance_carries_attachment(prov: dict) -> bool:
        """True when provenance can rebuild a delivery for ``when="last"``."""
        for filed in prov.get("filed_attachments") or []:
            if not isinstance(filed, dict):
                continue
            if str(filed.get("logical_path") or "").strip() and str(
                filed.get("filename") or ""
            ).strip():
                return True
        for att in prov.get("attachments") or []:
            if isinstance(att, dict) and str(att.get("data") or "").strip():
                return True
        return False

    async def get_messages_since(
        self,
        since_iso: str,
        limit: int = 500,
    ) -> list[dict]:
        """Return all messages newer than ``since_iso`` across every conversation.

        Phase 6 (memory dreaming) needs this to feed the light dream phase
        with recent chat experience. Each row is a dict with the
        conversation id, role, content, and created_at timestamp — enough
        for the dream gathering helper to pair user→assistant turns and
        produce stable episode_ids.

        Returns rows in chronological order across all conversations
        (oldest first). The hard cap is a safety net against runaway
        dream phases on a heavily-used vault; in normal use the lookback
        window keeps the result well under it.
        """
        # P2.2: pure SELECT — read-replica path. Dream phases call this on a
        # 6h cron and walk many rows; keeping it off the writer connection
        # avoids stalling concurrent chat persists.
        cursor = await self._db_read.execute(
            "SELECT conversation_id, id, role, content, created_at FROM messages "
            "WHERE created_at >= ? ORDER BY created_at ASC LIMIT ?",
            (max(since_iso, self.replay_after()), limit),
        )
        rows = await cursor.fetchall()
        return [
            {
                "conversation_id": row[0],
                "message_id": row[1],
                "role": row[2],
                "content": row[3],
                "created_at": row[4],
            }
            for row in rows
        ]

    async def get_context_messages(
        self, conversation_id: str, max_tokens: int | None = None
    ) -> list[Message]:
        """Get messages that fit within a token budget.

        Takes the most recent messages up to max_tokens (the compaction
        skill's ``window_tokens``, 8000 when it cannot be read).
        Token count approximated as len(content) / 4.
        Uses SQL LIMIT to avoid fetching entire conversation history.

        **Compaction (ARMS Phase 5).** When the conversation has a summary
        that still matches the messages it covers, the context starts with
        that summary and replays only the messages after its cutoff; the
        summary is billed against the budget. A summary built from any
        untrusted channel message is replayed inside the untrusted envelope.

        **Only returns ``user`` and ``assistant`` rows.** ``tool`` rows
        exist in the DB so the UI can render tool traces in history, but
        they are NOT replayed to the LLM on subsequent turns — OpenAI's
        strict format requires every ``tool`` message to follow an
        ``assistant`` message whose ``tool_calls`` array references it by
        id, and we don't reconstruct that scaffolding. The final assistant
        reply already summarized the tool outcome, which is sufficient LLM
        context. Filtering here (not at the call site) guarantees the
        invariant holds for every future caller.
        """
        # Fetch at most 100 recent messages — far more than any token budget needs.
        # P2.2: pure SELECT — read-replica path. Called at the top of every
        # chat turn to build the prompt context; keeping it off the writer
        # connection means a slow KB-ingest write doesn't tail the chat path.
        # Branching: replay ONLY the active path — a superseded reply
        # (is_active=0) must never leak back into the LLM's context, or a
        # regenerated turn would be conditioned on the answer it replaced.
        from agntspace.memory import compaction as _compaction

        cfg = _compaction.load_config(self._skill_loader)
        if max_tokens is None:
            max_tokens = int(cfg.get("window_tokens", 8000)) if cfg else 8000
        summary_message: Message | None = None
        after = self.replay_after()
        comp = await self.get_compaction(conversation_id) if cfg and cfg.get("enabled", True) else None
        if comp is not None and not comp["stale"]:
            text = _compaction.render_summary(comp, cfg)
            if comp["untrusted"]:
                from agntspace.security.prompt_guard import sanitize_for_llm

                text = sanitize_for_llm(text, source="untrusted_channel", context="conversation summary")
            summary_message = Message(role="user", content=text)
            after = max(after, comp["upto_created_at"])
        cursor = await self._db_read.execute(
            "SELECT role, content, token_count, provenance FROM messages "
            "WHERE conversation_id = ? AND role IN ('user', 'assistant') "
            "AND COALESCE(is_active, 1) = 1 AND created_at > ? "
            "ORDER BY created_at DESC LIMIT 100",
            (conversation_id, after),
        )
        rows = await cursor.fetchall()

        selected: list[Message] = []
        total_tokens = len(summary_message.content) // 4 if summary_message else 0
        for row in rows:
            content = row[1]
            if row[0] == "user":
                # Parse provenance ONCE per row — it carries the base64 of
                # any image attachment, so a second json.loads per helper
                # would double a real cost on the hot path of every turn.
                prov = self._parse_provenance(row[3])
                # Image-attachment note replay (2026-08-21): the stored row
                # is CLEAN (store_message seam) — the vision description
                # rides in provenance and is re-attached to the LLM's copy
                # only, here. Same stored-row-never-mutated pattern as A4.
                # Runs BEFORE the envelope so that, should an untrusted
                # channel row ever carry a note (vision transcribes visible
                # text — injection can ride in a picture), the note lands
                # INSIDE the untrusted block, never beside it.
                content = self._replay_context_notes(content, prov)
                # A4 (2026-07-21): re-envelope untrusted channel rows at
                # ASSEMBLY time. The live turn sends sanitize_for_llm-
                # enveloped text to the LLM but STORES the raw copy (so
                # user-visible history stays clean) — which meant an
                # injection in a channel message replayed un-enveloped on
                # every later turn. This is the read-path fix the
                # prompt-guard coverage ledger deferred as PENDING: the
                # stored row is never mutated; only the LLM's copy is
                # wrapped, per-row, provenance-gated.
                content = self._replay_envelope(content, prov)
            tokens = row[2] or len(row[1]) // 4
            # Assembly-time annotations (note, envelope) are real prompt
            # bytes — bill them against the budget, same len/4 estimate as
            # the stored part, or a long description could push the
            # assembled context past max_tokens unnoticed.
            if len(content) > len(row[1]):
                tokens += (len(content) - len(row[1])) // 4
            if total_tokens + tokens > max_tokens:
                break
            selected.append(Message(role=row[0], content=content))
            total_tokens += tokens

        selected.reverse()  # oldest first
        if summary_message is not None:
            selected.insert(0, summary_message)
        return selected

    # Compaction (ARMS Phase 5) -----------------------------------------

    async def _covered_signature(self, conversation_id: str, upto_created_at: str) -> tuple[int, int]:
        """(count, total length) of the active user/assistant messages up to a
        cutoff: what a summary covers. A change means the summary is stale."""
        cursor = await self._db_read.execute(
            "SELECT COUNT(*), COALESCE(SUM(LENGTH(content)), 0) FROM messages "
            "WHERE conversation_id = ? AND role IN ('user', 'assistant') "
            "AND COALESCE(is_active, 1) = 1 AND created_at <= ? AND created_at > ?",
            (conversation_id, upto_created_at, self.replay_after()),
        )
        row = await cursor.fetchone()
        return (int(row[0] or 0), int(row[1] or 0)) if row else (0, 0)

    async def get_compaction(self, conversation_id: str) -> dict | None:
        """The conversation's live summary, or None. ``stale`` is True when the
        messages it covers changed since (an edit, a delete, a branch switch):
        a stale summary is never replayed."""
        try:
            cursor = await self._db_read.execute(
                "SELECT id, upto_created_at, upto_message_id, message_count, covered_chars, "
                "summary, keep, source, model, untrusted, created_at "
                "FROM conversation_compactions WHERE conversation_id = ? ORDER BY id DESC LIMIT 1",
                (conversation_id,),
            )
            row = await cursor.fetchone()
        except aiosqlite.OperationalError:
            return None  # table not created yet on this database
        if not row or row[1] <= self.replay_after():
            return None
        comp = {
            "id": row[0], "upto_created_at": row[1], "upto_message_id": row[2],
            "message_count": int(row[3]), "covered_chars": int(row[4]), "summary": row[5],
            "keep": row[6], "source": row[7], "model": row[8], "untrusted": bool(row[9]),
            "created_at": row[10],
        }
        count, chars = await self._covered_signature(conversation_id, comp["upto_created_at"])
        comp["stale"] = (count, chars) != (comp["message_count"], comp["covered_chars"])
        return comp

    async def compaction_rows(self, conversation_id: str, *, after_created_at: str | None = None) -> list[dict]:
        """Active user/assistant messages after a cutoff, oldest first, as a
        compaction pass reads them: raw content, the replay copy the agent sees
        (envelope included), a token estimate and whether it is untrusted."""
        from agntspace.security.prompt_guard import has_envelope

        cursor = await self._db.execute(
            "SELECT id, role, content, created_at, token_count, provenance FROM messages "
            "WHERE conversation_id = ? AND role IN ('user', 'assistant') "
            "AND COALESCE(is_active, 1) = 1 AND created_at > ? ORDER BY created_at ASC",
            (conversation_id, max(after_created_at or "", self.replay_after())),
        )
        out: list[dict] = []
        for mid, role, content, created_at, token_count, prov_raw in await cursor.fetchall():
            replay = content or ""
            if role == "user":
                prov = self._parse_provenance(prov_raw)
                replay = self._replay_envelope(self._replay_context_notes(replay, prov), prov)
            out.append({
                "id": mid, "role": role, "content": content or "", "replay": replay,
                "created_at": created_at, "tokens": int(token_count or 0) or len(replay) // 4,
                "untrusted": has_envelope(replay),
            })
        return out

    async def save_compaction(
        self,
        conversation_id: str,
        *,
        upto_created_at: str,
        upto_message_id: str,
        summary: str,
        keep: str = "",
        source: str = "auto",
        model: str = "",
        untrusted: bool = False,
    ) -> int:
        """Store a new live summary; returns how many messages it covers
        (counted here, from the messages themselves)."""
        await self._ensure_schema()
        count, chars = await self._covered_signature(conversation_id, upto_created_at)
        await self._db.execute(
            "INSERT INTO conversation_compactions (conversation_id, upto_created_at, upto_message_id, "
            "message_count, covered_chars, summary, keep, source, model, untrusted, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (conversation_id, upto_created_at, upto_message_id, count, chars, summary, keep, source,
             model, int(bool(untrusted)), datetime.now(UTC).isoformat()),
        )
        await self._db.commit()
        if self._prefetch_cache is not None:
            try:
                self._prefetch_cache.invalidate_messages(conversation_id)  # type: ignore[attr-defined]
            except Exception:
                log.debug("prefetch invalidate after compaction failed", exc_info=True)
        return count

    async def get_compaction_keep(self, conversation_id: str) -> str:
        """The conversation's "always keep" instruction for summaries ("" = none)."""
        await self._ensure_schema()
        cursor = await self._db.execute(
            "SELECT compaction_keep FROM conversations WHERE id = ? AND created_at > ?",
            (conversation_id, self.replay_after()),
        )
        row = await cursor.fetchone()
        return str(row[0] or "") if row else ""

    async def set_compaction_keep(self, conversation_id: str, keep: str) -> bool:
        """Set the "always keep" instruction. False when there is no such conversation."""
        await self._ensure_schema()
        cursor = await self._db.execute(
            "UPDATE conversations SET compaction_keep = ? WHERE id = ?", ((keep or "").strip(), conversation_id),
        )
        await self._db.commit()
        return bool(cursor.rowcount)

    # A4 — channel-history replay re-enveloping ------------------------

    # The envelope's BEGIN marker for the untrusted_channel label —
    # doubles as the idempotence guard (never wrap a row that already
    # carries an envelope, e.g. pre-fix data stored from an enveloped copy).
    _UNTRUSTED_CHANNEL_MARK = "BEGIN UNTRUSTED CHANNEL MESSAGE"

    @staticmethod
    def _channel_prefix_info(content: str) -> tuple[bool, bool, str]:
        """Parse the stored ``[Channel: … | Sender: …]`` head of a message.

        Returns ``(is_channel_prefixed, is_self_chat, prefix)``. Parsed by
        bracket-scan rather than ``_SENDER_RE`` because the prefix can carry
        trailing tokens (``| self-chat``, ``| first-contact``) in any
        combination and the regex anchors on the closing bracket.
        """
        if not content.startswith("[Channel:"):
            return False, False, ""
        end = content.find("]")
        if end == -1:
            return False, False, ""
        head = content[: end + 1]
        return True, "| self-chat" in head, head

    @staticmethod
    def _parse_provenance(provenance: str | dict | None) -> dict | None:
        """One provenance parse for every assembly-time replay helper.

        Accepts the raw JSON column, an already-parsed dict (so a caller
        that annotates a row twice parses it once — provenance carries
        image base64, so the parse is not free), or None. Malformed /
        non-dict → None, never a raise on the chat hot path.
        """
        if not provenance:
            return None
        if isinstance(provenance, dict):
            return provenance
        try:
            parsed = json.loads(provenance)
        except (TypeError, ValueError):
            return None
        return parsed if isinstance(parsed, dict) else None

    def _replay_envelope(self, content: str, provenance_raw: str | dict | None) -> str:
        """Wrap an untrusted channel user row for LLM replay (A4).

        Trust decision, in order:
        1. Already enveloped → return unchanged (idempotent).
        2. Provenance ``kind=="channel"`` with an ``is_self`` key → trust
           ``is_self`` (stamped by handle_channel_message since 2026-07-21).
        3. Channel provenance WITHOUT ``is_self`` (legacy rows) or no
           provenance but a ``[Channel: …]`` content prefix → fall back to
           the ``| self-chat`` prefix token (the only stored trust signal
           those rows carry).
        4. Anything else (web chat, no channel signal) → return unchanged.

        The wrap mirrors the live turn exactly: the channel prefix stays
        OUTSIDE the envelope, the message body goes through
        ``sanitize_for_llm(source="untrusted_channel")`` (neutralize +
        boundary block + mark_scope_untrusted — a replayed injection must
        escalate destructive actions the same way a live one does).
        """
        if not content or self._UNTRUSTED_CHANNEL_MARK in content:
            return content

        is_channel_prefixed, prefix_self, head = self._channel_prefix_info(content)

        prov = self._parse_provenance(provenance_raw)

        if prov is not None and prov.get("kind") == "channel":
            if "is_self" in prov:
                untrusted = not bool(prov.get("is_self"))
            else:
                # Legacy channel row — the content prefix token is the
                # only self-chat signal it carries.
                untrusted = not prefix_self
        elif is_channel_prefixed:
            # No (channel) provenance at all — rows from before the
            # provenance column existed. The prefix identifies them.
            untrusted = not prefix_self
        else:
            return content

        if not untrusted:
            return content

        from agntspace.security.prompt_guard import sanitize_for_llm

        if prov is not None:
            ctx = f"{prov.get('source_channel', 'channel')}:{prov.get('sender', 'history')}"
        else:
            ctx = "channel:history"
        body = content[len(head):].lstrip("\n") if head else content
        enveloped = sanitize_for_llm(body, source="untrusted_channel", context=ctx)
        return f"{head}\n\n{enveloped}" if head else enveloped

    # Image-attachment note replay (2026-08-21) -------------------------
    #
    # A web-chat image turn stores the user's TEXT clean (an image-only
    # turn stores a single space) with the base64 + the vision-describe
    # note riding in provenance. The bubble renders the image from
    # provenance; the LLM sees only the stored content — so without this
    # replay the model has no trace the image ever existed and denies it
    # one turn later ("I see no image attachment in this chat"). Same
    # assembly-time seam as _replay_envelope: the stored row is never
    # mutated, only the LLM's copy is annotated, and every chat path
    # (stream, regenerate, Agent.chat, prefetch cache) inherits it.

    @classmethod
    def _replay_context_notes(cls, content: str, provenance_raw: str | dict | None) -> str:
        """Keep the selected module/item with its original turn, across navigation."""
        from agntspace.infra.module_context import module_context_note

        prov = cls._parse_provenance(provenance_raw)
        content = cls._replay_attachments_note(content, prov)
        note = module_context_note(prov.get("module_context")) if prov else ""
        return f"{content}\n\n{note}" if note else content

    @classmethod
    def _replay_attachments_note(cls, content: str, provenance_raw: str | dict | None) -> str:
        """Append the persisted image-attachment note to the LLM's copy.

        Rows written before 2026-08-21 carry attachments but no stored
        note (the description was computed and thrown away) — those get
        an honest generic marker so the model at least knows an image is
        there, instead of reading the row as blank. Fail-soft: malformed
        provenance returns the content unchanged.
        """
        prov = cls._parse_provenance(provenance_raw)
        if prov is None:
            return content
        note = prov.get("attachments_note")
        if not (isinstance(note, str) and note.strip()):
            atts = prov.get("attachments")
            n_images = (
                sum(1 for a in atts if isinstance(a, dict) and a.get("kind") == "image")
                if isinstance(atts, list) else 0
            )
            if not n_images:
                return content
            label = "an image" if n_images == 1 else f"{n_images} images"
            note = (
                f"[The user attached {label} to this message; "
                "no stored description is available.]"
            )
        base = content.strip() if content else ""
        return f"{base}\n\n{note}" if base else note

    async def list_conversations(self, limit: int = 0, include_archived: bool = False) -> list[dict]:
        """List recent conversations with metadata.

        Only conversations that have at least one message are returned —
        empty rows (from WS connects that never sent a message, or legacy
        auto-created rows) are hidden — EXCEPT a thread bound to a bot
        (A2 parked, 2026-09-02): a bind is a deliberate act, and hiding the
        empty bound row made every roster "Message" click mint another
        one because the reuse lookup could not see it.  ``limit=0``
        (default) returns all.
        """
        base = (
            "SELECT c.id, c.title, c.created_at, c.updated_at, c.archived, "
            "COALESCE(c.default_model, ''), COALESCE(c.pinned, 0), COALESCE(c.agent_key, '') "
            "FROM conversations c "
            "WHERE (EXISTS (SELECT 1 FROM messages m WHERE m.conversation_id = c.id) "
            "OR COALESCE(c.agent_key, '') != '')"
        )
        # Pinned conversations sort to the top regardless of recency.
        order = " ORDER BY c.pinned DESC, c.updated_at DESC"
        if include_archived:
            query = base + order
        else:
            query = base + " AND c.archived = 0" + order
        params: tuple = ()
        if limit > 0:
            query += " LIMIT ?"
            params = (limit,)
        # P2.2: pure SELECT — read-replica path. Chat sidebar polls this often;
        # routing it past the writer connection prevents the sidebar from
        # freezing while a chat turn is mid-persist on _db.
        cursor = await self._db_read.execute(query, params)
        rows = await cursor.fetchall()
        return [
            {
                "id": row[0],
                "title": row[1],
                "created_at": row[2],
                "updated_at": row[3],
                "archived": bool(row[4]) if len(row) > 4 else False,
                "default_model": (row[5] or "") if len(row) > 5 else "",
                "pinned": bool(row[6]) if len(row) > 6 else False,
                "agent_key": (row[7] or "") if len(row) > 7 else "",
            }
            for row in rows
        ]

    async def archive_conversation(self, conversation_id: str) -> None:
        """Archive a conversation (hidden from default list, not deleted)."""
        await self._db.execute(
            "UPDATE conversations SET archived = 1 WHERE id = ?",
            (conversation_id,),
        )
        await self._db.commit()

    async def unarchive_conversation(self, conversation_id: str) -> None:
        """Restore an archived conversation."""
        await self._db.execute(
            "UPDATE conversations SET archived = 0 WHERE id = ?",
            (conversation_id,),
        )
        await self._db.commit()

    async def delete_conversation(self, conversation_id: str) -> None:
        """Permanently delete a conversation, its messages, and every trace of
        them in the search index.

        "Permanently" is the whole contract here. Deleting the rows alone left
        the conversation fully recallable — the ``messages:{id}`` docs in
        ``vault_fts`` / ``vault_embeddings`` and their vault_search.db mirrors
        outlived it and kept getting injected into the agent's context, so a
        user who deleted a chat could still have it quoted back at them.

        Ids are collected BEFORE the delete: the doc-ids are derived from the
        rows, so once they're gone there is nothing left to compute the purge
        from.
        """
        cursor = await self._db.execute(
            "SELECT id FROM messages WHERE conversation_id = ?", (conversation_id,),
        )
        message_ids = [row[0] for row in await cursor.fetchall()]
        await self._db.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
        await self._db.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
        await self._db.commit()
        await self._purge_message_docs(message_ids)

    async def update_title(
        self, conversation_id: str, title: str, *, source: str = "",
    ) -> None:
        """Update a conversation's title, recording WHO decided it (Rule 27a).

        ``source`` is the provenance vocabulary the correction loop reads:
        ``auto`` (this titler wrote it), ``user`` (the user named a
        conversation that had no agent title), ``user_override`` (the user
        replaced OUR title — the only value that means we were wrong).

        Renaming over an ``auto`` title also CAPTURES the pair, which is what
        makes the next title better instead of merely different. Default ``""``
        keeps legacy callers unstamped rather than silently claiming one of
        them decided it (Rule 16).
        """
        prior_source, prior_title = "", ""
        try:
            cursor = await self._db.execute(
                "SELECT COALESCE(title_source, ''), title FROM conversations WHERE id = ?",
                (conversation_id,),
            )
            row = await cursor.fetchone()
            if row:
                prior_source, prior_title = str(row[0] or ""), str(row[1] or "")
        except Exception:
            log.debug("update_title: prior provenance unavailable", exc_info=True)

        # A rename over OUR title is a correction, whatever the caller says.
        # Deriving it here rather than trusting the call site is what keeps
        # the 1,329-fills-to-5-corrections skew (the finance precedent) from
        # repeating: every surface that renames would otherwise have to
        # remember to pass the right word.
        if source == "user" and prior_source == _TITLE_SOURCE_AUTO:
            source = _TITLE_SOURCE_CORRECTION

        await self._db.execute(
            "UPDATE conversations SET title = ?, title_source = ? WHERE id = ?",
            (title, source, conversation_id),
        )
        await self._db.commit()

        if source == _TITLE_SOURCE_CORRECTION and prior_title and prior_title != title:
            await self._record_title_correction(prior_title, title)

    async def _record_title_correction(self, before: str, after: str) -> None:
        """Keep the (our title → their title) pair. Never raises.

        Bounded by ``max_examples`` on read, and pruned here, because this is
        a style corpus, not an audit log — the tenth-oldest rename says less
        about how the user names things today than the newest one does.
        """
        try:
            await self._db.execute(
                "INSERT INTO title_corrections (before_title, after_title, created_at) "
                "VALUES (?, ?, ?)",
                (before, after, datetime.now(UTC).isoformat()),
            )
            await self._db.execute(
                "DELETE FROM title_corrections WHERE id NOT IN "
                "(SELECT id FROM title_corrections ORDER BY id DESC LIMIT ?)",
                (_TITLE_CORRECTIONS_KEPT,),
            )
            await self._db.commit()
        except Exception:
            # A broken learning loop must never break renaming a conversation.
            log.debug("title correction capture failed", exc_info=True)

    async def _title_style_examples(self, cfg: dict) -> str:
        """The user's own rewrites, as few-shot guidance. "" when none.

        Empty is the correct output on a fresh vault and must stay cheap:
        a titler that has never been corrected behaves exactly as before,
        byte for byte, so this can never be blamed for a regression it did
        not cause.
        """
        raw = cfg.get("style_learning")
        style = raw if isinstance(raw, dict) else {}
        if not style.get("enabled", True):
            return ""
        pairs = await self.title_corrections(int(style.get("max_examples", 5)))
        pairs = [(b, a) for b, a in pairs if b and a]
        if not pairs:
            return ""
        header = str(style.get("header", (
            "The user has renamed titles you generated before. Match the "
            "style they chose — length, capitalisation, and how specific "
            "they are. Your title (rejected) -> their title (preferred):"
        ))).strip()
        budget = int(style.get("max_chars", 600))
        lines: list[str] = []
        for before, after in pairs:
            row = f'- "{before}" -> "{after}"'
            if sum(len(x) + 1 for x in lines) + len(row) > budget:
                break
            lines.append(row)
        return f"{header}\n" + "\n".join(lines) if lines else ""

    async def title_corrections(self, limit: int) -> list[tuple[str, str]]:
        """The most recent (our title → their title) pairs, newest first."""
        if limit <= 0:
            return []
        try:
            cursor = await self._db.execute(
                "SELECT before_title, after_title FROM title_corrections "
                "ORDER BY id DESC LIMIT ?",
                (limit,),
            )
            return [(str(a or ""), str(b or "")) for a, b in await cursor.fetchall()]
        except Exception:
            log.debug("title corrections unavailable", exc_info=True)
            return []

    async def set_pinned(self, conversation_id: str, pinned: bool) -> None:
        """Pin or unpin a conversation (sticks to the top of the sidebar)."""
        await self._db.execute(
            "UPDATE conversations SET pinned = ? WHERE id = ?",
            (1 if pinned else 0, conversation_id),
        )
        await self._db.commit()

    async def set_conversation_model(self, conversation_id: str, model: str) -> None:
        """Set the per-conversation model override (free-model chat picker).

        ``model`` is a concrete ``provider/model`` name, or an empty string to
        clear the override (back to "auto" — the chat slot / configured model).

        Upserts the conversation row so a pick on a BRAND-NEW conversation
        (no message yet → no row) persists for reopen + future turns. The
        empty row stays hidden from the sidebar (``list_conversations`` filters
        to rows that have at least one message) until the first message lands.
        """
        now = datetime.now(UTC).isoformat()
        await self._db.execute(
            "INSERT OR IGNORE INTO conversations (id, title, created_at, updated_at) "
            "VALUES (?, ?, ?, ?)",
            (conversation_id, "", now, now),
        )
        await self._db.execute(
            "UPDATE conversations SET default_model = ? WHERE id = ?",
            (model or "", conversation_id),
        )
        await self._db.commit()

    async def get_conversation_model(self, conversation_id: str) -> str:
        """Return the per-conversation model override, or "" when unset/auto.

        Tolerates a pre-migration row (no ``default_model`` column on very old
        DBs) by returning "" rather than raising.
        """
        try:
            async with self._db.execute(
                "SELECT default_model FROM conversations WHERE id = ?",
                (conversation_id,),
            ) as cur:
                row = await cur.fetchone()
            return (row[0] or "") if row else ""
        except Exception:
            return ""

    async def set_conversation_agent(self, conversation_id: str, agent_key: str) -> None:
        """Bind (or unbind, ``''``) a conversation to a bot (A1, 2026-09-02).

        Same upsert shape as ``set_conversation_model``: a bind on a brand-new
        thread (no message yet) persists, and the bound row IS listed while
        empty (so a second "Message" click reuses it, A2 parked).
        """
        now = datetime.now(UTC).isoformat()
        await self._db.execute(
            "INSERT OR IGNORE INTO conversations (id, title, created_at, updated_at) "
            "VALUES (?, ?, ?, ?)",
            (conversation_id, "", now, now),
        )
        await self._db.execute(
            "UPDATE conversations SET agent_key = ? WHERE id = ?",
            ((agent_key or "").strip(), conversation_id),
        )
        await self._db.commit()

    async def get_conversation_agent(self, conversation_id: str) -> str:
        """The bot a conversation is bound to, or '' (main agent). Tolerates a
        pre-migration row by returning '' rather than raising."""
        try:
            async with self._db.execute(
                "SELECT agent_key FROM conversations WHERE id = ?",
                (conversation_id,),
            ) as cur:
                row = await cur.fetchone()
            return (row[0] or "") if row else ""
        except Exception:
            return ""

    # ── group threads (B5, 2026-09-06) ────────────────────────────────
    async def get_participants(self, conversation_id: str) -> list[str]:
        """The thread's participant agent keys in join order — [] for an
        ordinary conversation or a pre-migration row (never raises)."""
        from agntspace.agent.group_thread import parse_participants

        try:
            async with self._db.execute(
                "SELECT participants FROM conversations WHERE id = ?", (conversation_id,)
            ) as cur:
                row = await cur.fetchone()
            return parse_participants(row[0] if row else "")
        except Exception:
            return []

    async def set_participants(self, conversation_id: str, keys: list[str]) -> list[str]:
        """Replace the roster (deduped, order kept). Upserts the row like the
        agent binding does, so a thread can be assembled before its first
        message."""
        from agntspace.agent.group_thread import parse_participants

        clean = parse_participants(list(keys or []))
        now = datetime.now(UTC).isoformat()
        await self._db.execute(
            "INSERT OR IGNORE INTO conversations (id, title, created_at, updated_at) "
            "VALUES (?, ?, ?, ?)",
            (conversation_id, "", now, now),
        )
        await self._db.execute(
            "UPDATE conversations SET participants = ? WHERE id = ?",
            (json.dumps(clean) if clean else "", conversation_id),
        )
        await self._db.commit()
        return clean

    async def add_participant(self, conversation_id: str, agent_key: str) -> bool:
        """True when the agent joined; False when it already was a participant."""
        key = (agent_key or "").strip()
        if not key:
            return False
        current = await self.get_participants(conversation_id)
        if key in current:
            return False
        await self.set_participants(conversation_id, [*current, key])
        return True

    async def remove_participant(self, conversation_id: str, agent_key: str) -> bool:
        key = (agent_key or "").strip()
        current = await self.get_participants(conversation_id)
        if key not in current:
            return False
        await self.set_participants(conversation_id, [k for k in current if k != key])
        return True

    async def auto_title(self, conversation_id: str, llm=None) -> str | None:
        """Auto-generate a title from the conversation using LLM.

        Only updates if current title is 'New conversation'.
        Uses the LLM to create a short descriptive title from the
        first user message and assistant response.
        Returns the new title or None if not changed.
        """
        cursor = await self._db.execute(
            "SELECT title FROM conversations WHERE id = ?", (conversation_id,),
        )
        row = await cursor.fetchone()
        if not row or row[0] != "New conversation":
            return None

        # Grab first few messages for context
        cursor = await self._db.execute(
            "SELECT role, content FROM messages WHERE conversation_id = ? "
            "ORDER BY created_at ASC LIMIT 4",
            (conversation_id,),
        )
        rows = await cursor.fetchall()
        if not rows:
            return None

        # Build a snippet of the conversation for the LLM
        _title_cfg = self._load_auto_title_config()
        _snippet_len = _title_cfg.get("snippet_length", 300)
        snippet_parts = []
        for role, content in rows:
            text = content.strip()[:_snippet_len]
            snippet_parts.append(f"{role}: {text}")
        snippet = "\n".join(snippet_parts)

        title = None

        # Load auto-title config from conversation skill YAML
        _title_cfg = self._load_auto_title_config()
        _sys_prompt = _title_cfg.get("system_prompt", (
            "Generate a short conversation title (max 6 words) that captures "
            "the topic of this conversation. Return ONLY the title text, "
            "nothing else. No quotes, no punctuation at the end, no prefix."
        ))
        _max_tokens = _title_cfg.get("max_tokens", 30)
        _temperature = _title_cfg.get("temperature", 0.3)
        _max_title_len = _title_cfg.get("max_title_length", 80)

        # Rule 27 read-back: the titles the user REWROTE are the only direct
        # evidence of how they want conversations named, and they used to be
        # thrown away. Injected as few-shot pairs so the next title moves
        # toward their style instead of repeating the mistake that got
        # renamed. Bounded by config — an unbounded corpus would eventually
        # cost more prompt than the title is worth.
        _system = _sys_prompt.strip()
        learned = await self._title_style_examples(_title_cfg)
        if learned:
            _system = f"{_system}\n\n{learned}"

        if llm:
            try:
                response = await llm.complete(
                    messages=[Message(role="user", content=snippet)],
                    system=_system,
                    max_tokens=_max_tokens,
                    temperature=_temperature,
                )
                title = response.content.strip().strip('"\'').strip()
                log.debug("LLM auto-title: %r", title)
                # Sanity check — if LLM returned something too long or empty, fall back
                if not title or len(title) > _max_title_len:
                    title = None
            except Exception as exc:
                # A rejected key is a warning. An unexpected failure stays
                # an exception — the fallback title below still runs either way.
                from agntspace.llm.base import log_llm_failure

                log_llm_failure(log, "Auto-title LLM call failed", exc=exc)

        if not title:
            # Fallback: truncate first user message
            user_text = rows[0][1].strip()
            title = user_text[:50].rstrip()
            if len(user_text) > 50:
                title += "…"
            title = title.replace("\n", " ")

        if not title:
            return None

        await self.update_title(
            conversation_id, title, source=_TITLE_SOURCE_AUTO,
        )
        return title

    async def purge_empty(self) -> int:
        """Delete message-less conversation rows (WS connects that never sent,
        legacy auto-created rows). Returns count deleted.

        A row BOUND to a bot is kept even while empty (A3, 2026-09-02): the
        roster Message button and every routine create their thread before
        the first message, and this purge deleted them at the next boot —
        measured live on a bound thread that vanished after a restart.
        """
        cursor = await self._db.execute(
            "DELETE FROM conversations WHERE NOT EXISTS "
            "(SELECT 1 FROM messages m WHERE m.conversation_id = conversations.id) "
            "AND COALESCE(agent_key, '') = ''"
        )
        await self._db.commit()
        return cursor.rowcount or 0

    async def conversation_exists(self, conversation_id: str) -> bool:
        """Check if a conversation exists."""
        # P2.2: pure SELECT — read-replica path.
        cursor = await self._db_read.execute(
            "SELECT 1 FROM conversations WHERE id = ?", (conversation_id,)
        )
        return await cursor.fetchone() is not None

    # ── Artifact context (feedback loop) ──

    async def set_artifact(
        self,
        conversation_id: str,
        artifact_type: str,
        artifact_path: str,
        metadata: dict | None = None,
    ) -> None:
        """Set the in-focus artifact for a conversation.

        Called when a tool produces a mutable output (presentation, article,
        report). The artifact stays in focus until replaced or cleared, so
        follow-up messages like "make slide 3 more detailed" know what to
        refine.
        """
        import json
        meta_json = json.dumps(metadata) if metadata else None
        try:
            await self._db.execute(
                "UPDATE conversations SET artifact_type = ?, artifact_path = ?, "
                "artifact_meta = ? WHERE id = ?",
                (artifact_type, artifact_path, meta_json, conversation_id),
            )
            await self._db.commit()
            # P4.4 — drop cached artifact slot since we just changed it.
            self._invalidate_prefetch_artifact(conversation_id)
        except Exception:
            log.debug("Failed to set artifact for %s", conversation_id, exc_info=True)

    async def get_artifact(self, conversation_id: str) -> dict | None:
        """Get the in-focus artifact for a conversation, if any."""
        import json
        try:
            cursor = await self._db.execute(
                "SELECT artifact_type, artifact_path, artifact_meta "
                "FROM conversations WHERE id = ? AND created_at > ?",
                (conversation_id, self.replay_after()),
            )
            row = await cursor.fetchone()
            if (row and row[0] and self._privacy_contract is not None
                    and self._privacy_contract.is_strictly_private(row[1] or "")):
                return None
            if row and row[0]:
                return {
                    "type": row[0],
                    "path": row[1],
                    "metadata": json.loads(row[2]) if row[2] else {},
                }
        except Exception:
            log.debug("Failed to get artifact for %s", conversation_id, exc_info=True)
        return None

    async def clear_artifact(self, conversation_id: str) -> None:
        """Clear the in-focus artifact for a conversation."""
        try:
            await self._db.execute(
                "UPDATE conversations SET artifact_type = NULL, artifact_path = NULL, "
                "artifact_meta = NULL WHERE id = ?",
                (conversation_id,),
            )
            await self._db.commit()
            # P4.4 — drop cached artifact slot since we just cleared it.
            self._invalidate_prefetch_artifact(conversation_id)
        except Exception:
            pass

    # ─── P4.4 prefetch cache invalidation helpers ───
    def _invalidate_prefetch_messages(self, conversation_id: str) -> None:
        """Drop the cached messages slot for a conversation. Fail-soft."""
        cache = self._prefetch_cache
        if cache is None:
            return
        try:
            cache.invalidate_messages(conversation_id)
        except Exception:
            log.debug("prefetch cache messages invalidation failed", exc_info=True)

    def _invalidate_prefetch_artifact(self, conversation_id: str) -> None:
        """Drop the cached artifact slot for a conversation. Fail-soft."""
        cache = self._prefetch_cache
        if cache is None:
            return
        try:
            cache.invalidate_artifact(conversation_id)
        except Exception:
            log.debug("prefetch cache artifact invalidation failed", exc_info=True)
