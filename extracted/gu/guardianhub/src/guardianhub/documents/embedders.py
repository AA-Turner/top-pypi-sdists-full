"""Embedders and re-rankers.

    LiteLLMEmbedder   OpenAI-compatible /v1/embeddings through our LiteLLM gateway (BGE-M3, e5 ... served by vLLM,
                      TEI or Ollama behind it), so embedding traffic shows up in the LLM gateway view like any call.
    LiteLLMReranker   /v1/rerank through LiteLLM (Cohere-style request), for a cross-encoder such as
                      bge-reranker-v2-m3.
    HashEmbedder      deterministic bag-of-words vectors with no model: tests and offline demos only.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import math
from typing import Dict, List, Optional, Sequence

import httpx

from guardianhub.documents.models import Embedding
from guardianhub.documents.text import words


def _gateway() -> tuple[str, Dict[str, str]]:
    from guardianhub.config.settings import settings
    base = str(settings.endpoints.get("LLM_URL") or "http://litellm-proxy.yantram-mind.svc.cluster.local:4000")
    base = base.rstrip("/")
    if base.endswith("/v1"):
        base = base[:-3]
    key = settings.credentials.get("LITELLM_MASTER_KEY")
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    return base, headers


logger = logging.getLogger(__name__)

# A busy or restarting embedding server answers 429 (LiteLLM's cooldown), 5xx, or not at all. Each used to fail
# its document (30 Nov: 60 of 84 uploaded READMEs, and every search). Retried with backoff, honouring Retry-After.
RETRY_STATUS = {429, 500, 502, 503, 504}
RETRY_DELAYS = (2.0, 5.0, 15.0, 30.0)


async def _post_with_retry(client: httpx.AsyncClient, url: str, payload: dict, headers: dict,
                           delays: Sequence[float] = RETRY_DELAYS) -> httpx.Response:
    for attempt in range(len(delays) + 1):
        try:
            resp = await client.post(url, json=payload, headers=headers)
            if resp.status_code not in RETRY_STATUS or attempt == len(delays):
                resp.raise_for_status()
                return resp
            wait = delays[attempt]
            try:
                wait = min(max(wait, float(resp.headers.get("retry-after", 0))), 60.0)
            except ValueError:
                pass
            logger.warning("%s answered %s; retrying in %.0f s (%d of %d)", url, resp.status_code, wait,
                           attempt + 1, len(delays))
        except (httpx.TransportError, httpx.TimeoutException) as e:
            if attempt == len(delays):
                raise
            wait = delays[attempt]
            logger.warning("%s unreachable (%s); retrying in %.0f s (%d of %d)", url, type(e).__name__, wait,
                           attempt + 1, len(delays))
        await asyncio.sleep(wait)
    raise RuntimeError("unreachable")


def _caller_user() -> str:
    try:
        from guardianhub.clients.llm_worker import llm_caller
        return llm_caller("embeddings")["user"]
    except Exception:
        return "document-intelligence"


class LiteLLMEmbedder:
    def __init__(self, model: str = "bge-m3", dim: int = 1024, *, query_prefix: str = "", passage_prefix: str = "",
                 client: Optional[httpx.AsyncClient] = None, timeout: float = 180.0,
                 retry_delays: Sequence[float] = RETRY_DELAYS):
        self.model, self.dim, self.sparse = model, dim, False
        self.retry_delays = retry_delays
        self.query_prefix, self.passage_prefix = query_prefix, passage_prefix
        self._client = client
        self._timeout = timeout

    async def _embed(self, texts: Sequence[str]) -> List[Embedding]:
        base, headers = _gateway()
        payload = {"model": self.model, "input": list(texts), "user": _caller_user()}
        client = self._client or httpx.AsyncClient(timeout=self._timeout)
        try:
            resp = await _post_with_retry(client, f"{base}/v1/embeddings", payload, headers, self.retry_delays)
            data = sorted(resp.json()["data"], key=lambda d: d["index"])
        finally:
            if self._client is None:
                await client.aclose()
        out = []
        for d in data:
            vec = d["embedding"]
            if len(vec) != self.dim:
                raise ValueError(f"{self.model} returned {len(vec)} dimensions, expected {self.dim}")
            out.append(Embedding(dense=vec))
        return out

    async def embed_passages(self, texts: Sequence[str]) -> List[Embedding]:
        return await self._embed([self.passage_prefix + t for t in texts]) if texts else []

    async def embed_query(self, text: str) -> Embedding:
        return (await self._embed([self.query_prefix + text]))[0]


class LiteLLMReranker:
    def __init__(self, model: str = "bge-reranker-v2-m3", *, client: Optional[httpx.AsyncClient] = None,
                 timeout: float = 60.0, retry_delays: Sequence[float] = (2.0, 5.0)):
        self.model = model
        self.retry_delays = retry_delays
        self._client = client
        self._timeout = timeout

    async def rerank(self, query: str, passages: Sequence[str]) -> List[float]:
        if not passages:
            return []
        base, headers = _gateway()
        payload = {"model": self.model, "query": query, "documents": list(passages), "top_n": len(passages)}
        client = self._client or httpx.AsyncClient(timeout=self._timeout)
        try:
            resp = await _post_with_retry(client, f"{base}/v1/rerank", payload, headers, self.retry_delays)
            results = resp.json().get("results", [])
        finally:
            if self._client is None:
                await client.aclose()
        scores = [0.0] * len(passages)
        for r in results:
            scores[int(r["index"])] = float(r.get("relevance_score", r.get("score", 0.0)))
        return scores


class HashEmbedder:
    """Words hashed into a fixed-size vector (plus matching sparse weights). Similar wording -> similar vectors,
    nothing more: it cannot match across languages or synonyms. For tests and offline runs."""

    def __init__(self, dim: int = 256, sparse: bool = True, sparse_dim: int = 4096, model: str = "hash-test"):
        self.model, self.dim, self.sparse, self.sparse_dim = model, dim, sparse, sparse_dim

    def _vec(self, text: str) -> Embedding:
        dense = [0.0] * self.dim
        sparse: Dict[int, float] = {}
        for w in words(text.lower()):
            h = int.from_bytes(hashlib.md5(w.encode("utf-8")).digest()[:8], "big")
            dense[h % self.dim] += 1.0 if (h >> 60) & 1 else -1.0
            if self.sparse:
                sparse[h % self.sparse_dim] = sparse.get(h % self.sparse_dim, 0.0) + 1.0
        norm = math.sqrt(sum(x * x for x in dense)) or 1.0
        return Embedding(dense=[x / norm for x in dense], sparse=sparse)

    async def embed_passages(self, texts: Sequence[str]) -> List[Embedding]:
        return [self._vec(t) for t in texts]

    async def embed_query(self, text: str) -> Embedding:
        return self._vec(text)
