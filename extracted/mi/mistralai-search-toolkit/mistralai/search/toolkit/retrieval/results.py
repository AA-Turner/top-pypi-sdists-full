from itertools import chain

from mistralai.search.toolkit.search import SearchResult


def concat_results(*results: list[SearchResult]) -> list[SearchResult]:
    """
    Provides unique concatenated results by chunk id.

    Deduplication keys on ``chunk.id``, which is the chunk's deterministic
    retrievable identity: when not explicitly supplied it is computed as
    ``compute_id(source_id, locator)``, so the same atom retrieved from
    different retrievers collapses to a single result. Chunks carrying an
    explicit (e.g. random) id fall back to deduplicating by that id.

    The search results appear in the order provided within each list of search
    results. The first occurrence is retained in the event of a duplicate.

    Args:
        *results: Groups of results.

    Returns:
        List of deduplicated search results.
    """

    seen_chunk_ids = set[str]()
    deduplicated_results: list[SearchResult] = []

    for result in chain.from_iterable(results):
        chunk_id = result.chunk.id
        if chunk_id not in seen_chunk_ids:
            seen_chunk_ids.add(chunk_id)
            deduplicated_results.append(result)

    return deduplicated_results
