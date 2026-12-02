"""Hybrid retrieval: dense + sparse + keyword lists from the store, reciprocal rank fusion, an optional cross-encoder
re-rank of the top candidates, then recency / authority / superseded adjustments. Search-results mode (RFP 5.5(f))
is this result as it is; the answer path feeds it to the LLM.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Dict, List, Optional

from guardianhub.documents.fusion import adjust, normalise_rerank, reciprocal_rank_fusion
from guardianhub.documents.models import Hit, SearchMode, SearchQuery, SearchResult
from guardianhub.documents.ports import Embedder, KnowledgeStore, Reranker
from guardianhub.documents.profile import CorpusConfig

logger = logging.getLogger(__name__)


class NoLiveIndex(RuntimeError):
    pass


class HybridRetriever:
    def __init__(self, store: KnowledgeStore, embedder: Embedder, corpus: CorpusConfig,
                 reranker: Optional[Reranker] = None):
        self.store = store
        self.embedder = embedder
        self.corpus = corpus
        self.reranker = reranker

    async def search(self, query: SearchQuery) -> SearchResult:
        r = self.corpus.retrieval
        timings: Dict[str, float] = {}
        t0 = time.perf_counter()
        version = await self.store.live_version(query.corpus)
        if version is None:
            raise NoLiveIndex(f"corpus '{query.corpus}' has no live index yet")

        lists: Dict[str, List[Hit]] = {}
        tasks = {}
        if query.mode in (SearchMode.HYBRID, SearchMode.DENSE):
            t = time.perf_counter()
            emb = await self.embedder.embed_query(query.text)
            timings["embed_ms"] = (time.perf_counter() - t) * 1000
            tasks["dense"] = self.store.search_dense(query, version, emb.dense, r.dense_k)
            if query.mode == SearchMode.HYBRID and emb.sparse and version.sparse_dim:
                tasks["sparse"] = self.store.search_sparse(query, version, emb.sparse, r.sparse_k)
        if query.mode in (SearchMode.HYBRID, SearchMode.KEYWORD):
            tasks["keyword"] = self.store.search_keyword(query, version, r.keyword_k, r.keyword_language)
        t = time.perf_counter()
        results = await asyncio.gather(*tasks.values())
        timings["search_ms"] = (time.perf_counter() - t) * 1000
        lists = dict(zip(tasks.keys(), results))

        fused = reciprocal_rank_fusion(lists, k=r.rrf_k, weights=r.weights)
        base = "fused"
        if self.reranker and r.rerank and fused:
            head = fused[: r.rerank_top_n]
            t = time.perf_counter()
            try:
                scores = normalise_rerank(await self.reranker.rerank(query.text, [h.chunk.embed_text for h in head]))
            except Exception as e:
                # The re-ranker only reorders: without it the fused ranking still answers (a search used to fail
                # outright when the re-ranker timed out behind bulk indexing, 30 Nov)
                logger.warning("re-rank skipped for %s: %s", query.corpus, str(e)[:200])
                timings["rerank_skipped"] = 1.0
                scores = None
            timings["rerank_ms"] = (time.perf_counter() - t) * 1000
            if scores is not None:
                for h, s in zip(head, scores):
                    h.scores["rerank"] = s
                fused = head          # past the re-rank window nothing outranks a scored passage
                base = "rerank"
        ranked = adjust(fused, r, base=base)[: query.top_k or r.final_k]
        timings["total_ms"] = (time.perf_counter() - t0) * 1000
        return SearchResult(query=query, hits=ranked, index_version=version.version, timings_ms=timings)
