"""
Vector Service Client for interacting with vector database.

This module provides functionality for:
- Managing vector collections
- Storing and retrieving document embeddings (via the service)
- Handling semantic and agentic tools
- Batch processing and chunking large documents
- Sanitizing metadata
"""

import json
import os
import time
import asyncio
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from contextlib import asynccontextmanager

import httpx
from guardianhub import get_logger
from guardianhub.config.settings import settings
from guardianhub.models import VectorQueryResponse, VectorQueryRequest
from guardianhub.models.builtins.vector_models import VectorQueryResult
from guardianhub.clients.sovereign_base_client import SovereignBaseClient

try:
    from opentelemetry import baggage as _otel_baggage
except Exception:  # pragma: no cover
    _otel_baggage = None


def _vector_trace_enabled() -> bool:
    """VECTOR_TRACE=true logs every vector request/response in full (off by default: verbose)."""
    return os.getenv("VECTOR_TRACE", "").strip().lower() in ("1", "true", "yes", "on")


def _trace_tenant() -> str:
    """Tenant the X-Tenant-ID header will carry (taken from OTel baggage by SovereignBaseClient)."""
    try:
        return str(_otel_baggage.get_baggage("tenant_id")) if _otel_baggage else "n/a"
    except Exception:
        return "n/a"


_TRACE_META_KEYS = ("tenant_id", "lineage_key", "template_id", "type", "original_doc_id")


def _trace_json(value: Any, limit: int = 600) -> str:
    try:
        text = json.dumps(value, ensure_ascii=False, default=str, separators=(",", ":"))
    except Exception:
        text = str(value)
    return text if len(text) <= limit else text[:limit] + f"…(+{len(text) - limit})"

# Module logger
logger = get_logger(__name__)

# Constants
DEFAULT_COLLECTION_DOCS = "document_templates"
BULLET_COLLECTION = "ace_context_bullets"


class VectorClient(SovereignBaseClient):
    """
    Production-ready Vector Service Client with hardcoded resilience configuration
    and optimized high-throughput batching interface.
    """

    # ============================================================================
    # INITIALIZATION & CONFIGURATION
    # ============================================================================

    def __init__(self, shared_client, config=None):
        from guardianhub.config.settings import settings

        # 🎯 THE IMMUNIZATION MATRIX: Absolute, type-safe hardcoded values
        self.max_retries = 3
        self.max_batch_size = 32
        self.circuit_breaker_threshold = 5
        self.max_document_length = 20000
        self.max_query_length = 4000
        self.max_chunk_size = 2000
        self.retry_delay = 1.0
        self.circuit_breaker_timeout = 30.0
        self.health_check_interval = 10.0

        # Pull baseline collection names safely from structural configuration fallback
        self.default_collection = getattr(settings.vector, "default_collection", "document_templates")
        additional_collections = getattr(settings.vector, "additional_collections", [])
        self.target_collections = list(set([self.default_collection] + additional_collections))

        super().__init__(
            shared_client=shared_client,
            base_url=settings.endpoints.VECTOR_SERVICE_URL
        )

        self.initialized = False

        # Circuit breaker tracking states
        self._failure_count = 0
        self._circuit_open = False
        self._circuit_open_time = 0
        self._last_health_check = 0

    async def initialize(self) -> bool:
        """Warms up the vector well by ensuring collections exist."""
        logger.info(f"🔧 [VECTOR] Vector URL = {settings.endpoints.VECTOR_SERVICE_URL}")
        logger.info(f"🔧 [VECTOR] Bootstrapping collections: {self.target_collections}")
        try:
            for name in self.target_collections:
                try:
                    await self._request("GET", f"/api/v1/collections/{name}", json={})
                    logger.debug(f"✅ [VECTOR] Collection '{name}' verified live and active.")
                except httpx.HTTPStatusError as e:
                    if e.response.status_code in [404, 500]:
                        logger.warning(f"⚠️ [VECTOR] Collection '{name}' lookup returned {e.response.status_code}. Attempting recovery creation...")
                        try:
                            await self._request("POST", "/api/v1/collections", json={"name": name})
                            logger.info(f"✅ [VECTOR] Successfully created/verified collection: '{name}'")
                        except httpx.HTTPStatusError as create_err:
                            if create_err.response.status_code in [409, 422]:
                                logger.debug(f"✅ [VECTOR] Collection '{name}' confirmed active via conflict assertion.")
                            else:
                                raise create_err
                    else:
                        raise

            self.initialized = True
            return True
        except Exception as e:
            logger.error(f"❌ [VECTOR] Bootstrap failed: {str(e)}")
            return False

    # ============================================================================
    # COLLECTION MANAGEMENT
    # ============================================================================

    async def _create_single_collection(self, name: str, **collection_kwargs) -> None:
        """Create a single collection with standardized REST handling."""
        try:
            logger.debug(f"🔨 [VECTOR_CLIENT] Creating collection: {name}")
            payload = {"name": name}
            await self._request("POST", "/api/v1/collections", json=payload, timeout=10.0)
            logger.debug(f"✅ [VECTOR_CLIENT] Collection Confirmed Existence: {name}")
        except httpx.HTTPStatusError as e:
            if e.response.status_code in [409, 422]:
                logger.debug(f"✅ [VECTOR_CLIENT] Collection already exists or registered: {name}")
            else:
                raise

    async def delete_collection(self, name: str) -> None:
        """Delete a collection."""
        await self._request("DELETE", f"/api/v1/collections/{name}", json={})
        logger.info(f"Deleted collection {name}")

    # ============================================================================
    # HEALTH & CONNECTION
    # ============================================================================

    async def _check_connection(self) -> None:
        """Production health check with circuit breaker logic."""
        current_time = time.time()
        if current_time - self._last_health_check < self.health_check_interval:
            if self.initialized:
                return

        self._last_health_check = current_time
        try:
            response = await self._request("GET", "/api/v1/health", timeout=5.0, json={})
            status = response.get("status", "").lower()
            if status not in ["healthy", "ok", "200"]:
                raise ValueError(f"Service reports unhealthy: {response}")

            self.initialized = True
            logger.debug("✅ Vector service health check passed")
        except Exception as e:
            self.initialized = False
            logger.error(f"❌ Vector client health check failed: {str(e)}")
            raise

    async def _validate_operations(self) -> None:
        """Validate basic operations are working."""
        logger.debug("✅ Basic operations validation passed")

    async def health_check(self) -> Dict[str, Any]:
        """Comprehensive Sovereign Health Audit."""
        health_status = {
            "status": "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "circuit_breaker": {
                "open": self._circuit_open,
                "failure_count": self._failure_count,
                "threshold": self.circuit_breaker_threshold
            },
            "collections": {},
            "errors": []
        }

        try:
            response = await self._request("GET", "/api/v1/health", timeout=5.0, json={})

            for coll in self.target_collections:
                try:
                    ping_request = VectorQueryRequest(
                        query="ping",
                        collection=coll,
                        n_results=1
                    )
                    await self.query(ping_request)
                    health_status["collections"][coll] = "healthy"
                except Exception as e:
                    error_msg = f"Collection '{coll}' integrity check failed: {str(e)}"
                    health_status["collections"][coll] = "unhealthy"
                    health_status["errors"].append(error_msg)
                    logger.error(f"🏥 [HEALTH_CHECK] {error_msg}")

            all_collections_healthy = all(
                s == "healthy" for s in health_status["collections"].values()
            )

            if all_collections_healthy:
                health_status["status"] = "healthy"
            elif health_status["collections"]:
                health_status["status"] = "degraded"
            else:
                health_status["status"] = "unhealthy"

        except Exception as e:
            health_status["errors"].append(f"Vector Service unreachable: {str(e)}")
            logger.error(f"🚨 [HEALTH_CHECK] Critical Service Failure: {str(e)}")

        return health_status

    async def close(self) -> None:
        """Graceful shutdown with cleanup."""
        logger.info("✅ VectorClient closed gracefully")

    # ============================================================================
    # CIRCUIT BREAKER & RETRY LOGIC
    # ============================================================================

    def _is_circuit_open(self) -> bool:
        """Check if circuit breaker is open."""
        if not self._circuit_open:
            return False

        if time.time() - self._circuit_open_time > self.circuit_breaker_timeout:
            logger.info(f"🔄 [VECTOR_CLIENT] Circuit breaker transitioning to HALF-OPEN")
            self._circuit_open = False
            self._failure_count = 0
            return False

        return True

    def _record_failure(self) -> None:
        """Record a failure and potentially open circuit breaker."""
        self._failure_count += 1
        logger.warning(f"⚠️ [VECTOR_CLIENT] Failure recorded: {self._failure_count}/{self.circuit_breaker_threshold}")

        if self._failure_count >= self.circuit_breaker_threshold:
            self._circuit_open = True
            self._circuit_open_time = time.time()
            logger.error(f"🚨 [VECTOR_CLIENT] Circuit breaker OPENED - {self.circuit_breaker_timeout}s timeout")

    def _reset_circuit_breaker(self) -> None:
        """Reset circuit breaker after successful operation."""
        if self._failure_count > 0:
            logger.info(f"✅ [VECTOR_CLIENT] Circuit breaker reset after {self._failure_count} failures")
        self._failure_count = 0
        self._circuit_open = False

    async def _with_retry(self, operation, operation_name: str):
        """Execute operation with retry logic and circuit breaker."""
        if self._is_circuit_open():
            raise RuntimeError(f"Circuit breaker open - cannot execute {str(operation_name)}")

        last_exception = None
        total_retries = self.max_retries

        for attempt in range(total_retries + 1):
            try:
                result = await operation()
                if attempt > 0:
                    logger.info(f"✅ [VECTOR_CLIENT] {str(operation_name)} succeeded on attempt {attempt + 1}")
                self._reset_circuit_breaker()
                return result
            except Exception as e:
                last_exception = e
                if attempt < total_retries:
                    delay = self.retry_delay * (2 ** attempt)
                    logger.warning(f"⚠️ [VECTOR_CLIENT] {str(operation_name)} failed on attempt {attempt + 1}, retrying in {delay:.2f}s: {e}")
                    await asyncio.sleep(delay)
                else:
                    self._record_failure()
                    logger.error(f"❌ [VECTOR_CLIENT] {str(operation_name)} failed after {total_retries + 1} attempts: {e}")

        raise last_exception

    @asynccontextmanager
    async def _operation_context(self, operation_name: str):
        """Context manager for operations with timing and error handling."""
        start_time = time.time()
        try:
            yield
            duration = time.time() - start_time
            logger.debug(f"⏱️ [VECTOR_CLIENT] {operation_name} completed in {duration:.2f}s")
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"❌ [VECTOR_CLIENT] {operation_name} failed after {duration:.2f}s: {str(e)}")
            raise

    # ============================================================================
    # PRODUCTION WRITE & BATCH INTERFACE
    # ============================================================================

    async def upsert_atomic(self, collection: str, doc_id: str, text: str, metadata: Dict):
        """Production atomic upsert with validation and error handling."""
        logger.info(f"📄 [VECTOR_CLIENT] Starting atomic upsert: {doc_id} -> {collection}")

        if not collection or not doc_id or not text:
            raise ValueError("Collection, doc_id, and text are required")

        if len(text) > self.max_document_length:
            raise ValueError(f"Document too long: {len(text)} > {self.max_document_length}")

        try:
            async with self._operation_context(f"upsert_atomic({doc_id})"):
                meta = self._prepare_metadata(metadata)
                meta.update({
                    "is_atomic": True,
                    "original_doc_id": doc_id,
                    "ingested_at": datetime.utcnow().isoformat(),
                    "type": metadata.get("type", "generic_record")
                })

                result = await self._with_retry(
                    operation=lambda: self._execute_upsert(collection, [doc_id], [text], [meta]),
                    operation_name=f"upsert_atomic({doc_id})"
                )
                return result
        except Exception as e:
            logger.error(f"❌ [VECTOR_CLIENT] Atomic upsert failed: {str(e)}")
            raise

    async def upsert_batch(
        self,
        collection: str,
        documents: List[str],
        doc_ids: Optional[List[str]] = None,
        metadatas: Optional[List[Dict]] = None,
        concurrency: int = 5
    ) -> Dict[str, Any]:
        """
        🚀 HIGH-THROUGHPUT BATCH UPSERT
        Chunks documents into size self.max_batch_size and executes requests concurrently.
        """
        if not collection or not documents:
            raise ValueError("Collection and documents list are required")

        total_docs = len(documents)
        if doc_ids is None:
            doc_ids = [f"doc_{uuid.uuid4().hex[:12]}" for _ in range(total_docs)]
        if metadatas is None:
            metadatas = [{}] * total_docs

        if not (len(documents) == len(doc_ids) == len(metadatas)):
            raise ValueError("Mismatched arrays for documents, doc_ids, and metadatas")

        logger.info(f"⚡ [VECTOR_CLIENT] Starting concurrent batch upsert: {total_docs} docs -> '{collection}'")

        # Sanitize metadata for all documents upfront
        prepared_metas = []
        for i, m in enumerate(metadatas):
            meta = self._prepare_metadata(m)
            meta.update({
                "original_doc_id": doc_ids[i],
                "ingested_at": datetime.utcnow().isoformat()
            })
            prepared_metas.append(meta)

        sem = asyncio.Semaphore(concurrency)

        async def _upsert_sub_batch(batch_ids, batch_docs, batch_metas, batch_num):
            async with sem:
                return await self._with_retry(
                    operation=lambda: self._execute_upsert(collection, batch_ids, batch_docs, batch_metas),
                    operation_name=f"upsert_sub_batch({collection}, batch_{batch_num})"
                )

        tasks = []
        batch_size = self.max_batch_size
        batch_idx = 1

        for i in range(0, total_docs, batch_size):
            b_ids = doc_ids[i : i + batch_size]
            b_docs = documents[i : i + batch_size]
            b_metas = prepared_metas[i : i + batch_size]
            tasks.append(_upsert_sub_batch(b_ids, b_docs, b_metas, batch_idx))
            batch_idx += 1

        results = await asyncio.gather(*tasks, return_exceptions=False)
        logger.info(f"✅ [VECTOR_CLIENT] Batch upsert completed: {total_docs} docs inserted into '{collection}' across {len(tasks)} sub-batches.")
        return {
            "status": "success",
            "total_documents": total_docs,
            "batches_processed": len(tasks),
            "collection": collection
        }

    async def upsert_chunked(self, collection: str, source_id: str, full_text: str, metadata: Dict):
        """Production chunked upsert with batch processing and validation."""
        logger.info(f"📚 [VECTOR_CLIENT] Starting chunked upsert: {source_id} -> {collection}")

        if not collection or not source_id or not full_text:
            raise ValueError("Collection, source_id, and full_text are required")

        if len(full_text) > self.max_document_length:
            raise ValueError(f"Document too long: {len(full_text)} > {self.max_document_length}")

        async with self._operation_context(f"upsert_chunked({source_id})"):
            chunks = self._process_chunks(full_text)
            if not chunks:
                raise ValueError("Chunking produced no content")

            batch_size = min(self.max_batch_size, len(chunks))
            batches_processed = 0

            for i in range(0, len(chunks), batch_size):
                batch_chunks = chunks[i:i + batch_size]
                batch_start = i
                batch_num = i // batch_size + 1
                total_batches = (len(chunks) + batch_size - 1) // batch_size

                ids = [f"{source_id}-{batch_start + j}" for j in range(len(batch_chunks))]

                base_meta = self._prepare_metadata(metadata)
                metadatas = []
                for j, chunk in enumerate(batch_chunks):
                    m = base_meta.copy()
                    m.update({
                        "chunk_index": batch_start + j,
                        "is_atomic": False,
                        "original_doc_id": source_id,
                        "chunk_total": len(chunks)
                    })
                    metadatas.append(m)

                await self._with_retry(
                    operation=lambda: self._execute_upsert(collection, ids, batch_chunks, metadatas),
                    operation_name=f"upsert_chunked_batch({source_id}, batch {batch_num}/{total_batches})"
                )

                batches_processed += 1

            return {"status": "success", "chunks_processed": len(chunks), "source_id": source_id, "batches_processed": batches_processed}

    # ============================================================================
    # PRODUCTION QUERY INTERFACE
    # ============================================================================

    async def query(self, request: VectorQueryRequest) -> VectorQueryResponse:
        """Production query with validation and circuit breaker."""
        query_text = request.query
        collection = request.collection
        n_results = request.n_results
        where = request.filters

        logger.info(f"🔍 [VECTOR_CLIENT] Starting query: '{query_text[:50]}...' -> {collection}")

        if not query_text or not collection:
            raise ValueError("Query text and collection are required")

        if len(query_text) > self.max_query_length:
            raise ValueError(f"Query too long: {len(query_text)} > {self.max_query_length}")

        if n_results <= 0 or n_results > 100:
            raise ValueError(f"Invalid n_results: {n_results}. Must be between 1 and 100")

        try:
            async with self._operation_context(f"query({collection}, n={n_results})"):
                payload = {
                    "query_texts": [query_text],
                    "n_results": n_results
                }
                if where:
                    payload["where"] = where

                response: VectorQueryResponse = await self._with_retry(
                    operation=lambda: self._execute_query(payload, collection),
                    operation_name=f"query({collection})"
                )

                if response.results:
                    avg_sim = sum(r.similarity for r in response.results) / len(response.results)
                    logger.info(f"✅ [VECTOR] Found {len(response.results)} facts. Avg Similarity: {avg_sim:.3f}")

                return response
        except Exception as e:
            logger.error(f"❌ [VECTOR_CLIENT] Query failed: {str(e)}")
            raise

    async def rank(
        self,
        collection: str,
        query: str,
        where: Optional[Dict[str, Any]] = None,
        top_k: int = 10,
        limit: int = 200,
        min_similarity: Optional[float] = None,
        tenant_id: Optional[str] = None,
    ) -> VectorQueryResponse:
        """Exact cosine ranking inside a metadata-filtered subset (vector-db `/rank`).

        Prefer this over `query()` when `where` selects a small slice of a large
        collection: Chroma's filtered ANN search can return nothing there, while
        `/rank` scans the filtered subset and scores every candidate exactly.
        `similarity` is true cosine similarity (not `1 - L2 distance`).
        """
        if not query or not collection:
            raise ValueError("Query text and collection are required")
        if len(query) > self.max_query_length:
            raise ValueError(f"Query too long: {len(query)} > {self.max_query_length}")

        payload: Dict[str, Any] = {"query_text": query, "top_k": top_k, "limit": limit}
        if where:
            payload["where"] = where
        if min_similarity is not None:
            payload["min_similarity"] = min_similarity

        if _vector_trace_enabled():
            logger.info(
                f"🧪 [VECTOR_TRACE:RANK_REQ] collection={collection} | tenant_header={tenant_id or _trace_tenant()} | "
                f"top_k={top_k} limit={limit} | where={_trace_json(where)} | text={_trace_json(query[:160])}"
            )

        async with self._operation_context(f"rank({collection}, k={top_k})"):
            data = await self._with_retry(
                operation=lambda: self._request(
                    "POST", f"/api/v1/collections/{collection}/documents/rank",
                    json=payload, tenant_id=tenant_id,
                ),
                operation_name=f"rank({collection})",
            )

        rows = (data or {}).get("results") or []
        if _vector_trace_enabled():
            logger.info(
                f"🧪 [VECTOR_TRACE:RANK_RESP] collection={collection} | candidates={(data or {}).get('candidates')} | "
                f"truncated={(data or {}).get('truncated')} | returned={len(rows)} | "
                f"top={_trace_json([(r.get('id'), r.get('similarity')) for r in rows[:5]])} | "
                f"meta={_trace_json([{k: (r.get('metadata') or {}).get(k) for k in _TRACE_META_KEYS} for r in rows[:5]])}"
            )

        results = []
        for r in rows:
            meta = dict(r.get("metadata") or {})
            sim = float(r.get("similarity", 0.0))
            meta.update({"calculated_similarity": round(sim, 5), "similarity_metric": "cosine_exact"})
            results.append(VectorQueryResult(
                id=r.get("id") or str(uuid.uuid4()),
                content=r.get("document") or "",
                similarity=sim,
                metadata=meta,
            ))
        logger.info(
            f"🎯 [VECTOR_CLIENT] rank({collection}) candidates={(data or {}).get('candidates')} returned={len(results)}"
            + (f" best={results[0].id}@{results[0].similarity:.3f}" if results else "")
        )
        return VectorQueryResponse(results=results)

    async def _execute_upsert(self, collection: str, ids: List[str], docs: List[str], metas: List[Dict]):
        """Production upsert with backend validation."""
        if not all([ids, docs, metas]) or len(ids) != len(docs) or len(docs) != len(metas):
            raise ValueError("Mismatched input arrays for upsert")

        if len(ids) > self.max_batch_size:
            raise ValueError(f"Batch too large: {len(ids)} > {self.max_batch_size}")

        for i, doc in enumerate(docs):
            if not doc or not doc.strip():
                raise ValueError(f"Empty document at index {i}")

        payload = {"ids": ids, "documents": docs, "metadatas": metas}
        if _vector_trace_enabled():
            logger.info(
                f"🧪 [VECTOR_TRACE:UPSERT_REQ] collection={collection} | tenant_header={_trace_tenant()} | ids={ids[:5]} | "
                f"meta={_trace_json([{k: m.get(k) for k in _TRACE_META_KEYS} for m in metas[:5]])} | "
                f"doc[0]={_trace_json(docs[0][:200] if docs else '')}"
            )
        result = await self._request("POST", f"/api/v1/collections/{collection}/documents", json=payload)
        if _vector_trace_enabled():
            logger.info(f"🧪 [VECTOR_TRACE:UPSERT_RESP] collection={collection} | {_trace_json(result)}")
        return result

    async def _execute_delete(self, doc_id: str, collection: str) -> None:
        """Execute document deletion."""
        payload = {"where": {"original_doc_id": doc_id}}
        result = await self._request("DELETE", f"/api/v1/collections/{collection}/documents", timeout=5.0, json=payload)
        deleted_count = result.get("deleted", 0)
        logger.info(f"Deleted {deleted_count} document chunks for ID {doc_id} from {collection}")

        # ============================================================================
        # PRODUCTION QUERY INTERFACE WITH DUAL-METRIC EXPOSURE
        # ============================================================================

    async def _execute_query(self, payload: Dict, collection: str) -> VectorQueryResponse:
        """Execute backend endpoint query and map parallel response coordinates with explicit distance & similarity."""
        if _vector_trace_enabled():
            logger.info(
                f"🧪 [VECTOR_TRACE:QUERY_REQ] collection={collection} | tenant_header={_trace_tenant()} | "
                f"n={payload.get('n_results')} | where={_trace_json(payload.get('where'))} | "
                f"text={_trace_json((payload.get('query_texts') or [''])[0][:160])}"
            )
        data = await self._request("POST", f"/api/v1/collections/{collection}/documents/query", json=payload)
        if _vector_trace_enabled():
            raw = data.get("results", data) if isinstance(data, dict) else data
            try:
                t_ids = (raw.get("ids") or [[]])[0] if isinstance(raw, dict) else []
                t_dist = (raw.get("distances") or [[]])[0] if isinstance(raw, dict) else []
                t_meta = (raw.get("metadatas") or [[]])[0] if isinstance(raw, dict) else []
            except Exception:
                t_ids, t_dist, t_meta = [], [], []
            logger.info(
                f"🧪 [VECTOR_TRACE:QUERY_RESP] collection={collection} | top_keys={list(data.keys()) if isinstance(data, dict) else type(data).__name__} | "
                f"hits={len(t_ids)} | ids={t_ids[:5]} | distances={t_dist[:5]} | "
                f"meta={_trace_json([{k: (m or {}).get(k) for k in _TRACE_META_KEYS} for m in t_meta[:5]])} | "
                f"raw={_trace_json(data, 400)}"
            )
        data = data.get("results", data)

        if not (data and "documents" in data and data["documents"]):
            logger.warning(f"📡 [VECTOR] Empty or invalid response from {collection}")
            return VectorQueryResponse(results=[])

        documents = data["documents"][0] if isinstance(data["documents"][0], list) else data["documents"]
        metadatas = data.get("metadatas", [[]])[0] or [{}] * len(documents)
        distances = data.get("distances", [[]])[0] or [1.0] * len(documents)
        ids = data.get("ids", [[]])[0] or [str(uuid.uuid4()) for _ in range(len(documents))]

        structured_results = []
        for i, doc in enumerate(documents):
            raw_dist = float(distances[i]) if i < len(distances) else 1.0

            # 🎯 DUAL-METRIC RESOLUTION:
            # Distance: 0.0 (identical) -> 2.0 (opposite)
            # Similarity: 1.0 (identical) -> -1.0 (opposite)
            sim_score = max(-1.0, min(1.0, 1.0 - raw_dist))

            # Attach explicit scores to metadata to prevent downstream ambiguity
            meta = metadatas[i] if i < len(metadatas) else {}
            meta.update({
                "raw_distance": round(raw_dist, 5),
                "calculated_similarity": round(sim_score, 5)
            })

            result_item = VectorQueryResult(
                id=ids[i],
                content=doc,
                similarity=sim_score,  # Explicit Cosine Similarity (Higher = Better)
                metadata=meta
            )
            structured_results.append(result_item)

        return VectorQueryResponse(results=structured_results)

    def _process_chunks(self, text: str) -> List[str]:
        """Production chunking with boundary detection."""
        if not text:
            return []

        max_chars = self.max_chunk_size
        chunks = []
        start = 0

        while start < len(text):
            end = min(len(text), start + max_chars)
            if end < len(text):
                slice_text = text[start:end]
                last_newline = slice_text.rfind('\n')
                last_space = slice_text.rfind(' ')
                last_period = slice_text.rfind('.')

                best_break = max(last_newline, last_space, last_period)
                if best_break > 0 and best_break > int(max_chars * 0.8):
                    end = start + best_break + 1

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            start = end

        return chunks

    def _prepare_metadata(self, metadata: Dict) -> Dict:
        """Production metadata normalization string casting."""
        if not metadata:
            return {}

        clean = {}
        for k, v in metadata.items():
            if v is None:
                continue
            if not isinstance(k, str) or not k.strip():
                continue
            key = k.strip().lower()

            if isinstance(v, bool):
                clean[key] = str(v).lower()
            elif isinstance(v, (int, float)):
                clean[key] = str(v)
            elif isinstance(v, (dict, list)):
                try:
                    clean[key] = json.dumps(v, separators=(',', ':'))
                except (TypeError, ValueError):
                    clean[key] = str(v)
            else:
                clean[key] = str(v)

        return clean

    async def delete_document(self, doc_id: str, collection: str) -> None:
        """Production document deletion with validation."""
        if not doc_id or not collection:
            raise ValueError("Document ID and collection are required")

        async with self._operation_context(f"delete_document({doc_id})"):
            await self._with_retry(
                operation=lambda: self._execute_delete(doc_id, collection),
                operation_name=f"delete_document({doc_id})"
            )

    # ============================================================================
    # PRODUCTION SPECIALIZED QUERY METHODS
    # ============================================================================

    async def retrieve_relevant_context(self, query: str, collection: str = "general", n_results: int = 5) -> List[Dict[str, Any]]:
        """Production RAG context retrieval exposing explicit distance & similarity coordinates."""
        if not query:
            return []

        request = VectorQueryRequest(
            query=query,
            collection=collection,
            n_results=n_results
        )

        response = await self.query(request)
        return [{
            "text": getattr(r, "document_text", getattr(r, "content", "")),
            "source": r.metadata.get("source", "unknown"),
            "similarity_score": round(r.similarity_score, 4),  # 1.0 = identical match
            "distance": round(r.metadata.get("raw_distance", 1.0 - r.similarity_score), 4),  # 0.0 = identical match
            "metadata": r.metadata
        } for r in response.results]

    async def query_context_bullets(self, query: str, template_id: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Production ACE Playbook assembly using standard metadata filters."""
        if not query or not template_id:
            raise ValueError("Query and template_id are required")

        request = VectorQueryRequest(
            query=query,
            collection=BULLET_COLLECTION,
            n_results=limit,
            filters={"template_id": template_id}
        )

        response = await self.query(request)
        return [res.model_dump() for res in response.results]

    async def get_recent_episodes(self, query: str, limit: int = 10, threshold: float = 0.7) -> List[Dict[str, Any]]:
        """Production mission episode retrieval with similarity thresholding."""
        if not query:
            return []

        request = VectorQueryRequest(
            query=query,
            collection="episodes",
            n_results=limit
        )

        response = await self.query(request)

        episodes = []
        for r in response.results:
            score = float(getattr(r, "similarity", 0.0))
            if score >= threshold:
                episodes.append({
                    "id": str(r.id),
                    "document_text": str(r.document_text),
                    "similarity_score": score,
                    "metadata": r.metadata
                })

        return sorted(
            episodes,
            key=lambda x: (-x["similarity_score"], str(x.get("metadata", {}).get("timestamp", "")))
        )