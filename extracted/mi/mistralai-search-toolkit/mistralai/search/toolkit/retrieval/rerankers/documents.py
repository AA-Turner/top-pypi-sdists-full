"""Turning chunk hits into a ranking of documents.

A chunked index answers a query with chunks, and several of the top ones are usually the same
document. That makes ``top_k`` ambiguous: a caller asking for ten results can get four documents,
the rest being more of pages it can already reach positionally. Both rerankers here collapse to one
result per ``source_id`` so ``top_k`` means documents.

Post-retrieval rather than in the store, because no backend exposes a grouped top-k today. The
consequence is that a caller has to over-fetch -- ask for more chunks than the documents it wants --
and that responsibility stays with the caller, who is the only one who knows how many chunks a
document has.
"""

from collections.abc import Sequence

from structlog import get_logger

from mistralai.search.toolkit.context import RetrievalContext
from mistralai.search.toolkit.document.models import ChunkType
from mistralai.search.toolkit.retrieval.rerankers.rrf import RRFRanker
from mistralai.search.toolkit.search import SearchResult, SearchResultGroup

logger = get_logger(__name__)

DEFAULT_DOCUMENT_RRF_K = 3
"""Rank discount for fusing two rankings of the same documents.

Much sharper than the cross-retriever default of 60, and swept independently: arms over one
document set are far more correlated with each other -- a document's opening is one of its own
chunks -- so the top of each list deserves more of the weight.
"""


def collapse_to_documents(results: Sequence[SearchResult]) -> list[SearchResult]:
    """One result per ``source_id``, keeping the best-ranked chunk of each.

    Input order is assumed to be descending relevance, so the first chunk seen for a document is
    its best. A chunk with no ``source_id`` cannot be attributed to a document and is passed
    through rather than dropped: losing a hit would understate recall.
    """
    seen: set[str] = set()
    collapsed: list[SearchResult] = []
    for result in results:
        source_id = result.chunk.source_id
        if not source_id:
            collapsed.append(result)
            continue
        if source_id in seen:
            continue
        seen.add(source_id)
        collapsed.append(result)
    return collapsed


class DocumentCollapseReRanker:
    """Collapse chunk hits to one per document. Satisfies ``ReRanker``.

    Args:
        want: How many documents the caller needs. Only used to warn when the fetched chunks did
            not cover that many, which otherwise silently shrinks the effective ``top_k``:
            recall@100 gets computed over however many documents the chunks happened to cover and
            is still reported as recall@100.
    """

    def __init__(self, want: int | None = None) -> None:
        self.want = want

    async def rerank(
        self, query: str, search_results: list[SearchResult], context: RetrievalContext = RetrievalContext()
    ) -> list[SearchResult]:
        collapsed = collapse_to_documents(search_results)
        _warn_if_short(collapsed, want=self.want, chunks=len(search_results))
        return collapsed


class HeadFusionReRanker:
    """Fuse the plain document ranking with one built only from documents' *opening* chunks.

    A document's opening carries more answer-bearing signal than its tail, and chunking dilutes
    that: several mediocre mid-document chunks outrank one good opening. Measured on
    BrowseComp-Plus, where a truncated index beat a chunked one on retrieval (nDCG@10 0.100 against
    0.085); at ``head_share=0.7`` over 830 questions, +0.033 answer accuracy with *fewer* tool
    calls. Fusing rather than filtering keeps a document whose answer really is further in
    reachable.

    The chunk type is load-bearing, not decoration: a synthetic chunk -- a generated summary, an
    index entry -- also starts at offset 0, so without the check the head arm would rank documents
    by whether they have one.

    Args:
        head_share: Weight on the openings-only arm, 0 to 1. At 0 this is
            :class:`DocumentCollapseReRanker`.
        want: As :class:`DocumentCollapseReRanker`.
    """

    def __init__(self, head_share: float, rrf_k: int = DEFAULT_DOCUMENT_RRF_K, want: int | None = None) -> None:
        if not 0.0 <= head_share <= 1.0:
            raise ValueError(f"head_share must be between 0 and 1, got {head_share}")
        self.head_share = head_share
        self.rrf_k = rrf_k
        self.want = want

    async def rerank(
        self, query: str, search_results: list[SearchResult], context: RetrievalContext = RetrievalContext()
    ) -> list[SearchResult]:
        collapsed = collapse_to_documents(search_results)
        if not self.head_share:
            _warn_if_short(collapsed, want=self.want, chunks=len(search_results))
            return collapsed

        # The heads arm reorders the *same* results, so both groups carry one object per document
        # and the fusion has a chunk id to match them on.
        by_source = {result.chunk.source_id: result for result in collapsed if result.chunk.source_id}
        # An explicit == 0, not a falsy test: a backend that cannot report offsets sends None, and
        # counting that as an opening makes every chunk one, fusing the plain ranking with itself.
        heads = _unique(
            [
                by_source[result.chunk.source_id]
                for result in search_results
                if result.chunk.source_id in by_source
                and result.chunk.chunk_type == ChunkType.CONTENT
                and result.chunk.start_offset == 0
            ]
        )
        if not heads:
            _warn_no_openings(search_results)

        fused = await RRFRanker(rrf_k=self.rrf_k, weights=[1.0 - self.head_share, self.head_share]).rank(
            query,
            [
                SearchResultGroup(group_id="documents", results=collapsed),
                SearchResultGroup(group_id="openings", results=heads),
            ],
            context,
        )
        ranked = fused[0].results
        _warn_if_short(ranked, want=self.want, chunks=len(search_results))
        return ranked


def _unique(results: Sequence[SearchResult]) -> list[SearchResult]:
    """First-appearance order, de-duplicated by chunk id."""
    return list({result.chunk.id: result for result in results}.values())


def _warn_no_openings(search_results: Sequence[SearchResult]) -> None:
    """No chunk reported ``start_offset == 0``, so the heads arm is empty and the fusion is a no-op.

    Usually the backend does not carry offsets at all -- Vespa's chunks-per-document schema sends
    ``None`` -- in which case head fusion cannot work there and the caller should know rather than
    read the unchanged ranking as the feature having been applied.
    """
    logger.warning(
        "No opening chunks found; head fusion had no effect. The backend may not report offsets "
        "(Vespa's chunks-per-document schema does not) -- head fusion needs the document-per-chunk "
        "schema or Postgres.",
        chunks=len(search_results),
        offsets_missing=sum(1 for r in search_results if r.chunk.start_offset is None),
    )


def _warn_if_short(picked: Sequence[SearchResult], *, want: int | None, chunks: int) -> None:
    if want is None or len(picked) >= want:
        return
    logger.warning(
        "Fetched chunks collapsed to fewer documents than requested; increase the over-fetch",
        documents=len(picked),
        wanted=want,
        chunks=chunks,
    )
