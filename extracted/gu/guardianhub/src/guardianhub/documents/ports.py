"""The interfaces document intelligence depends on. Adapters implement them; the pipeline only knows these.

    Fetcher     reads a source (Crawl4AI, a sitemap reader, an upload area, a SharePoint connector ...)
    Extractor   turns fetched bytes or HTML into a DocumentRecord with blocks (Docling, an HTML parser, OCR ...)
    Embedder    dense (and optionally sparse) vectors for passages and queries (LiteLLM -> BGE-M3 ...)
    Reranker    scores (query, passage) pairs (a cross-encoder)
    KnowledgeStore  documents, chunks, index versions and search (pgvector ...)

Keeping them as Protocols lets the same workflows run a government portal today and an enterprise wiki tomorrow,
and lets each piece be swapped (Chroma -> pgvector, PaddleOCR -> Tesseract) without touching the rest.
"""

from __future__ import annotations

from datetime import datetime
from typing import AsyncIterator, Dict, Iterable, List, Optional, Protocol, Sequence, runtime_checkable

from guardianhub.documents.models import (
    Chunk, DocumentRecord, Embedding, FetchedPage, Hit, IndexVersion, SearchQuery, SourceSpec,
)


@runtime_checkable
class Fetcher(Protocol):
    async def crawl(self, source: SourceSpec, *, max_pages: int,
                    known: Dict[str, str]) -> AsyncIterator[FetchedPage]:
        """Pages and linked documents of a source. `known` maps canonical URL -> last etag/last-modified, so the
        fetcher can skip a request when the server says nothing changed (it then yields status_code 304)."""
        ...


@runtime_checkable
class Extractor(Protocol):
    def accepts(self, page: FetchedPage) -> bool:
        ...

    async def extract(self, page: FetchedPage, *, corpus: str, source: SourceSpec) -> DocumentRecord:
        """Title, language, dates, blocks in reading order (and OCR for scans)."""
        ...


@runtime_checkable
class Embedder(Protocol):
    model: str
    dim: int
    sparse: bool

    async def embed_passages(self, texts: Sequence[str]) -> List[Embedding]:
        ...

    async def embed_query(self, text: str) -> Embedding:
        ...


@runtime_checkable
class Reranker(Protocol):
    async def rerank(self, query: str, passages: Sequence[str]) -> List[float]:
        """One relevance score per passage, higher is better."""
        ...


@runtime_checkable
class KnowledgeStore(Protocol):
    # schema and corpora
    async def ensure_schema(self) -> None: ...
    async def ensure_corpus(self, corpus: str, profile: dict) -> None: ...

    # documents (latest extracted content, independent of index versions)
    async def known_documents(self, corpus: str, source_id: str) -> Dict[str, dict]:
        """canonical url -> {doc_id, content_hash, etag, last_modified, status, missed_runs, raw_hash, duplicate,
        by_hand}"""
        ...

    async def save_document(self, doc: DocumentRecord, *, etag: str = "", last_modified: str = "",
                            run_id: str = "") -> None: ...
    async def touch_documents(self, corpus: str, doc_ids: Iterable[str], run_id: str) -> None:
        """Mark documents as seen in this run without changing their content."""
        ...
    async def load_document(self, corpus: str, doc_id: str) -> Optional[DocumentRecord]: ...
    async def labelled_documents(self, corpus: str, source_id: Optional[str] = None) -> List[dict]:
        """{doc_id, source_id, url, title, facets, by_hand} of every document that is not withdrawn."""
        ...
    async def set_facets(self, corpus: str, facets: Dict[str, Dict[str, List[str]]]) -> None:
        """doc id -> its facets, on the document and on its passages in every index version."""
        ...
    async def set_label_by_hand(self, corpus: str, doc_id: str, name: str, value: Optional[str]) -> bool:
        """Keep a person's choice for one facet (None: back to the rules). False when there is no such document."""
        ...
    async def find_near_duplicate(self, corpus: str, simhash: int, *, exclude_doc_id: str,
                                  max_distance: int = 3) -> Optional[str]: ...
    async def mark_missing(self, corpus: str, source_id: str, run_id: str, *,
                           withdraw_after: int) -> List[str]:
        """Count a missed run for documents not seen in `run_id`; withdraw those missed `withdraw_after` times.
        Returns the withdrawn doc ids."""
        ...
    async def active_document_ids(self, corpus: str, source_id: Optional[str] = None) -> List[str]: ...
    async def unindexed_document_ids(self, corpus: str, version: int, source_id: Optional[str] = None,
                                     limit: Optional[int] = None) -> List[str]:
        """Active, non-duplicate documents that `version` lacks or holds at an older content hash, oldest change
        first. The index step works from this, so a crawl that dies part-way loses nothing."""
        ...
    async def mark_indexed(self, corpus: str, version: int, doc_id: str, chunks: int = 0) -> None:
        """Record that `version` holds the document's current content (replace_document_chunks does it too)."""
        ...

    # index versions
    async def create_version(self, corpus: str, *, embed_model: str, dim: int, sparse_dim: int = 0,
                             notes: str = "") -> IndexVersion: ...
    async def live_version(self, corpus: str) -> Optional[IndexVersion]: ...
    async def ensure_live_version(self, corpus: str, *, embed_model: str, dim: int, sparse_dim: int = 0,
                                  notes: str = "first build") -> IndexVersion:
        """The live version, or a first one created and promoted atomically (one per corpus, however many
        crawls start together)."""
        ...
    async def list_versions(self, corpus: str) -> List[IndexVersion]: ...
    async def promote(self, corpus: str, version: int) -> IndexVersion: ...
    async def rollback(self, corpus: str) -> IndexVersion: ...
    async def drop_version(self, corpus: str, version: int) -> None: ...

    # chunks
    async def replace_document_chunks(self, corpus: str, version: int, doc_id: str,
                                      chunks: Sequence[Chunk], embeddings: Sequence[Embedding]) -> int: ...
    async def delete_document_chunks(self, corpus: str, version: int, doc_id: str) -> int: ...

    # search: each returns its own ranked list; fusion happens in the retriever
    async def search_dense(self, query: SearchQuery, version: IndexVersion, vector: List[float],
                           k: int) -> List[Hit]: ...
    async def search_sparse(self, query: SearchQuery, version: IndexVersion, weights: Dict[int, float],
                            k: int) -> List[Hit]: ...
    async def search_keyword(self, query: SearchQuery, version: IndexVersion, k: int,
                             text_config: str = "simple") -> List[Hit]: ...
