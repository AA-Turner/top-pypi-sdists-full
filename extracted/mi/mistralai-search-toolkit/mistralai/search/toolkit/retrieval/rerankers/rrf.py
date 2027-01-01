from collections.abc import Sequence

from mistralai.search.toolkit.context import RetrievalContext
from mistralai.search.toolkit.retrieval.rerankers.base import GroupedRanker
from mistralai.search.toolkit.search import SearchResult, SearchResultGroup


class RRFRanker(GroupedRanker):
    """
    Ranks multiple result groups using Reciprocal Rank Fusion (RRF).

    RRF combines results using only rank positions, not input scores. The
    formula is: w / (k + rank), where k is the RRF constant, rank is the
    position in the result list and w is the group's weight.

    Ranks rather than scores because the arms being fused usually have
    incomparable score scales -- a BM25 score is unbounded while a cosine
    similarity is not -- so a weighted sum of scores would need a scaling factor
    discovered per corpus. Ranks have no units, so a weight means the same thing
    anywhere.
    """

    rrf_k: int
    top_k: int | None
    weights: Sequence[float] | None

    def __init__(self, rrf_k: int = 60, top_k: int | None = None, weights: Sequence[float] | None = None):
        """
        Reciprocal Rank Fusion (RRF) ranker.

        Args:
            rrf_k: The reciprocal rank constant.
            top_k: Maximum number of results in the final fused result group.
            weights: One weight per input group, in the order the groups are
                passed to ``rank``. Only the ratio matters. ``None`` weights
                every group equally, which is plain RRF.
        """
        self.rrf_k = rrf_k
        self.top_k = top_k
        self.weights = weights

    async def rank(
        self, query: str, result_groups: list[SearchResultGroup], context: RetrievalContext = RetrievalContext()
    ) -> list[SearchResultGroup]:
        """
        Rank ResultGroups using Reciprocal Rank Fusion (RRF).

        Returns:
            A single fused group of results ranked by the RRF score.
        """

        if not result_groups:
            return [SearchResultGroup(group_id="rrf_fused", results=[])]
        if self.weights is not None and len(self.weights) != len(result_groups):
            raise ValueError(f"Expected one weight per group, got {len(self.weights)} for {len(result_groups)}")

        # Calculate RRF scores for each unique chunk
        # map chunk.id -> (SearchResult, cumulative_rrf_score)
        chunk_scores: dict[str, tuple[SearchResult, float]] = {}

        for index, group in enumerate(result_groups):
            weight = 1.0 if self.weights is None else self.weights[index]
            for rank, result in enumerate(group.results, start=1):
                chunk_id = result.chunk.id
                rrf_contribution = weight / (self.rrf_k + rank)

                if chunk_id in chunk_scores:
                    existing_result, existing_score = chunk_scores[chunk_id]
                    chunk_scores[chunk_id] = (
                        existing_result,
                        existing_score + rrf_contribution,
                    )
                else:
                    chunk_scores[chunk_id] = (result, rrf_contribution)

        # Sort by RRF score descending
        scored_results = sorted(chunk_scores.values(), key=lambda x: x[1], reverse=True)

        # Build fused results with updated scores
        fused_results = [
            SearchResult(
                chunk=result.chunk,
                score=rrf_score,
                distance=result.distance,
                retriever_id=result.retriever_id,
            )
            for result, rrf_score in scored_results
        ]

        if self.top_k is not None:
            fused_results = fused_results[: self.top_k]

        return [SearchResultGroup(group_id="rrf_fused", results=fused_results)]
