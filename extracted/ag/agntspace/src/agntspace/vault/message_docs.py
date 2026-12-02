"""Conversation-message doc-ids in the search index — the shared vocabulary.

Chat + channel messages are indexed into the same corpus as vault files (the
Recall Floor, 2026-06-24) under the synthetic doc-id ``messages:{message_id}``.
They are NOT vault files: no path on disk, no mtime, nothing to re-read. That
makes them the one indexed thing whose *deletion* has no self-healing path —
a vault file's index row is repaired by the next index pass over the file,
but a deleted message's row has no file to reconcile against, so it survives
forever unless the delete purges it explicitly.

This module is the single owner of that doc-id vocabulary + the orphan
predicate. It exists because the alternative — the literal ``"messages:"``
scattered across search.py, embeddings.py, retrieval.py and conversation.py —
is exactly how a delete path forgets one tier.

**Why orphans are a privacy bug, not a hygiene one** (measured on the live
vault 2026-07-15): ``vault_fts.content``, ``vault_embeddings.chunk_text`` and
``vec_chunks.chunk_text`` all store the message body in PLAINTEXT. An index
row whose ``messages`` row is gone is still MATCHed by FTS, still ranked by
the semantic tier, and still eligible for injection into the per-turn
``# Relevant Memories`` block at salience 0.9 (``memory/retrieval.py``) —
second only to the user's own journal. The user deletes a conversation and
the agent quotes it back at them.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

import aiosqlite

# The doc-id namespace. Every consumer imports this rather than re-typing it.
MESSAGE_DOC_PREFIX = "messages:"

# SQLite's default SQLITE_MAX_VARIABLE_NUMBER is 999 on older builds. Chunk
# well under it so an IN (...) purge of a long conversation never trips the
# limit on any interpreter we ship against.
_SQL_VAR_CHUNK = 400


def message_doc_id(message_id: str) -> str:
    """``"abc123"`` → ``"messages:abc123"``."""
    return f"{MESSAGE_DOC_PREFIX}{message_id}"


def message_id_from_doc(path: str) -> str:
    """``"messages:abc123"`` → ``"abc123"``. Empty string when not a message doc."""
    if not is_message_doc(path):
        return ""
    return path[len(MESSAGE_DOC_PREFIX):]


def is_message_doc(path: str) -> bool:
    """True when *path* is a conversation-message doc-id rather than a vault file."""
    return bool(path) and path.startswith(MESSAGE_DOC_PREFIX)


def chunked(seq: Sequence[str], size: int = _SQL_VAR_CHUNK) -> Iterable[Sequence[str]]:
    """Yield *seq* in SQL-variable-safe slices."""
    for start in range(0, len(seq), size):
        yield seq[start:start + size]


async def orphan_message_docs(
    db: aiosqlite.Connection, candidates: Iterable[str],
) -> list[str]:
    """Return the subset of *candidates* whose ``messages`` row no longer exists.

    *candidates* are ``messages:{id}`` doc-ids harvested from any index tier
    (source or mirror). Liveness is resolved by chunked ``SELECT id FROM
    messages WHERE id IN (...)`` against *db* — bounded by the number of
    INDEXED docs, never by the size of the ``messages`` table, so the sweep
    costs the same on a vault with 500 messages or 500 000.

    Non-message paths are ignored (a vault file is not this module's business:
    it has a real file whose absence the normal index pass reconciles).
    """
    docs = sorted({p for p in candidates if is_message_doc(p)})
    if not docs:
        return []
    live: set[str] = set()
    for chunk in chunked(docs):
        ids = [message_id_from_doc(p) for p in chunk]
        placeholders = ",".join("?" * len(ids))
        cursor = await db.execute(
            f"SELECT id FROM messages WHERE id IN ({placeholders})",  # noqa: S608 — placeholders only
            ids,
        )
        live.update(message_doc_id(row[0]) for row in await cursor.fetchall())
    return [p for p in docs if p not in live]
