"""Vault search API endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Request

router = APIRouter(prefix="/search", tags=["search"])


def _vault_notes_only(items: list[dict]) -> list[dict]:
    """Keep only user-knowledge hits for the chat related-notes sidebar.

    Drops two kinds of non-note hits that the ``/hybrid`` endpoint (which
    powers that sidebar and nothing else) should never surface as
    "Related in vault":

    - **Conversation history** — Recall-Floor ``messages:{id}`` doc-ids
      (chat turns are indexed for global search, but showing other messages
      as raw ``messages:509c…`` chips is noise, not knowledge).
    - **Internal system files** — ``system/`` (skills, identity, security):
      the agent's own plumbing, never a "note" the user references.

    Global vault search is untouched — it keeps conversation recall + system
    files; only this sidebar filters.
    """
    out = []
    for it in items:
        path = str(it.get("path", ""))
        if path.startswith("messages:") or path.startswith("system/"):
            continue
        out.append(it)
    return out


def _wrap_search(items: list[dict], limit: int) -> dict:
    """Pack ranked search results into the Rule-20 response shape.

    The underlying search backends are called with ``limit + 1`` so we can
    detect whether more matches exist beyond the page. ``total`` is the
    count of items actually returned in this response — which equals the
    real total only when ``has_more`` is False. When ``has_more`` is True,
    callers should render ``"≥{total} matches"`` (the actual count is
    unknown without an unbounded scan, which is intentionally too expensive
    for top-N ranked search).
    """
    has_more = len(items) > limit
    sliced = items[:limit]
    return {"items": sliced, "total": len(sliced), "has_more": has_more}


@router.get("")
async def search_vault(request: Request, q: str, limit: int = 10) -> dict:
    """Search vault content via FTS5. Returns ``{items, total, has_more}``."""
    vault_search = request.app.state.vault_search
    items = await vault_search.search(q, limit=limit + 1)
    return _wrap_search(items, limit)


@router.get("/messages")
async def search_messages(request: Request, q: str, limit: int = 12) -> dict:
    """Search chat + channel message history. Returns ``{items, total, has_more}``.

    Powers the Cmd+K palette's Messages section. Queries the messages table
    directly (independent of the opt-in message index) so it
    always works. Each item carries ``conversation_id`` + ``message_id`` for
    deep-linking to ``/chat/{conversation_id}?msg={message_id}``.
    """
    memory = getattr(request.app.state, "memory", None)
    if memory is None:
        return _wrap_search([], limit)
    query = (q or "").strip()
    if len(query) < 2:
        return _wrap_search([], limit)
    items = await memory.search_messages(query, limit=limit + 1)
    return _wrap_search(items, limit)


@router.get("/semantic")
async def semantic_search(request: Request, q: str, limit: int = 10) -> dict:
    """Semantic search via vector embeddings (Ollama `/api/embed`).

    When Ollama isn't running OR the embedding model (`bge-m3` by default)
    isn't pulled, degrades to keyword-only FTS5 so callers don't see 5xx.
    The precise reason is surfaced by ``vault_embeddings.health()`` for
    the capability-indicator UI to read. Returns ``{items, total, has_more}``.
    """
    from agntspace.vault.embeddings import EmbeddingsUnavailable

    embeddings = getattr(request.app.state, "vault_embeddings", None)
    if not embeddings:
        return _wrap_search([], limit)
    try:
        items = await embeddings.search(q, limit=limit + 1)
        return _wrap_search(items, limit)
    except EmbeddingsUnavailable:
        vault_search = getattr(request.app.state, "vault_search", None)
        if vault_search is None:
            return _wrap_search([], limit)
        items = await vault_search.search(q, limit=limit + 1)
        return _wrap_search(items, limit)


@router.get("/hybrid")
async def hybrid_search(request: Request, q: str, limit: int = 10) -> dict:
    """Hybrid search: 70% semantic + 30% keyword, with graceful FTS-only fallback.

    Falls back to keyword-only in two cases:
      1. `vault_embeddings` isn't wired (fresh vault before first index).
      2. Ollama isn't reachable OR the embedding model isn't pulled — the
         hybrid endpoint silently downgrades to FTS5 so best-effort callers
         (e.g. the chat related-notes sidebar) keep working.

    Returns ``{items, total, has_more}``.
    """
    from agntspace.vault.embeddings import EmbeddingsUnavailable

    embeddings = getattr(request.app.state, "vault_embeddings", None)
    vault_search = getattr(request.app.state, "vault_search", None)
    # Over-fetch: conversation-history hits are dropped, so pull a larger
    # candidate pool to still fill `limit` real articles even when the top
    # matches are chat turns.
    pool = max(limit * 4, limit + 12)

    async def _fts_topup(items: list[dict]) -> list[dict]:
        """Fill up to `limit` with keyword (FTS) article hits when the
        semantic side comes up short. The vector index can be sparse (e.g.
        only chat turns embedded, before a full article re-index), which
        would otherwise leave the related-notes sidebar empty even though
        FTS has all articles. Dedupes by path, preserving semantic order.
        """
        if len(items) >= limit or vault_search is None:
            return items
        fts = _vault_notes_only(await vault_search.search(q, limit=pool))
        seen = {str(i.get("path", "")) for i in items}
        items.extend(f for f in fts if str(f.get("path", "")) not in seen)
        return items

    if not embeddings:
        if vault_search is None:
            return _wrap_search([], limit)
        items = _vault_notes_only(await vault_search.search(q, limit=pool))
        return _wrap_search(items, limit)
    try:
        items = _vault_notes_only(await embeddings.hybrid_search(q, limit=pool))
        items = await _fts_topup(items)
        return _wrap_search(items, limit)
    except EmbeddingsUnavailable:
        if vault_search is None:
            return _wrap_search([], limit)
        items = _vault_notes_only(await vault_search.search(q, limit=pool))
        return _wrap_search(items, limit)


@router.post("/reindex")
async def reindex(request: Request) -> dict:
    """Rebuild the vault search index (FTS5 + embeddings)."""
    vault_search = request.app.state.vault_search
    fts_count = await vault_search.index_vault()

    emb_count = 0
    embeddings = getattr(request.app.state, "vault_embeddings", None)
    if embeddings:
        emb_count = await embeddings.index_vault()

    # Recall Floor (input-awareness, 2026-06-24): when [storage].input_index is
    # on, also (re)index chat + channel messages into BOTH tiers so retrieval
    # can reach past conversation. FTS is always safe; the embeddings tier is
    # best-effort — it degrades to FTS-only when Ollama is offline (fail-open).
    msg_fts = msg_emb = 0
    from agntspace.infra.config import get_settings  # noqa: PLC0415
    if getattr(get_settings(), "input_index", False):
        import logging  # noqa: PLC0415
        _log = logging.getLogger(__name__)
        try:
            msg_fts = await vault_search.index_messages()
        except Exception:
            _log.debug("reindex: message FTS backfill failed", exc_info=True)
        if embeddings:
            from agntspace.vault.embeddings import EmbeddingsUnavailable  # noqa: PLC0415
            try:
                msg_emb = await embeddings.index_messages()
            except EmbeddingsUnavailable:
                pass  # Ollama offline — FTS tier still indexed the messages
            except Exception:
                _log.debug("reindex: message embedding backfill failed", exc_info=True)

    return {
        "fts_indexed": fts_count,
        "embeddings_indexed": emb_count,
        "messages_fts_indexed": msg_fts,
        "messages_embedded": msg_emb,
    }
