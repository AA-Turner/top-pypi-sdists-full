"""Contracts for document intelligence: what flows between crawling, processing, indexing, retrieval and answering.

Every type here is plain data (pydantic), so it crosses Temporal boundaries, HTTP and MCP unchanged. Large content never
travels through a workflow: activities pass document ids and read content from the knowledge store.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

Facets = Dict[str, List[str]]   # facet name -> values; always a list, so filters are uniform ("state": ["Assam"])


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def stable_id(*parts: str, length: int = 24) -> str:
    """A short, stable id from its parts (document ids, chunk ids)."""
    return hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()[:length]


# ----------------------------------------------------------------------------- sources
class SourceKind(str, Enum):
    WEBSITE = "website"        # crawl from seed URLs, following links
    SITEMAP = "sitemap"        # URLs listed in sitemap.xml files
    UPLOAD = "upload"          # files added through the admin console
    CONNECTOR = "connector"    # a system with its own API (SharePoint, Drive, a scheme dashboard)


class Schedule(str, Enum):
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MANUAL = "manual"


class SourceSpec(BaseModel):
    """One knowledge source and how to read it. A corpus has many."""
    id: str
    kind: SourceKind = SourceKind.WEBSITE
    label: str = ""
    seeds: List[str] = Field(default_factory=list)            # start URLs (website) or sitemap URLs (sitemap)
    allowed_domains: List[str] = Field(default_factory=list)  # empty: the seeds' own domains
    include: List[str] = Field(default_factory=list)          # URL regexes to keep (empty: everything allowed)
    exclude: List[str] = Field(default_factory=list)          # URL regexes to skip
    max_pages: int = 2000
    max_depth: int = 4
    follow_documents: bool = True                             # download linked PDF / Office files
    render_js: bool = False                                   # headless browser for JavaScript pages
    respect_robots: bool = True
    requests_per_second: float = 1.0
    schedule: Schedule = Schedule.DAILY
    authority: float = 1.0                                    # 0..2: precedence among sources (official > secondary)
    facets: Facets = Field(default_factory=dict)              # values every document from this source carries
    connector: Dict[str, Any] = Field(default_factory=dict)   # connector-specific settings (never secrets: Vault refs)


# ----------------------------------------------------------------------------- documents
class BlockKind(str, Enum):
    HEADING = "heading"
    PARAGRAPH = "paragraph"
    LIST = "list"
    TABLE = "table"
    CAPTION = "caption"
    CODE = "code"


class Block(BaseModel):
    """One structural piece of a document, in reading order. Chunking keeps headings, tables and lists together."""
    kind: BlockKind
    text: str
    level: int = 0                 # heading level (1 = top); 0 for other blocks
    page: Optional[int] = None     # page number for paged documents
    rows: Optional[List[List[str]]] = None   # tables: header row first


class DocumentStatus(str, Enum):
    ACTIVE = "active"
    WITHDRAWN = "withdrawn"        # gone from the source; removed from the index
    SUPERSEDED = "superseded"      # a newer version exists; kept, but ranked down and flagged


class DocumentRecord(BaseModel):
    """A document after extraction: metadata plus its blocks. Its id is stable for a source and canonical URL."""
    corpus: str
    doc_id: str
    source_id: str
    url: str
    title: str = ""
    language: str = "und"          # en | hi | hi-Latn | und ...
    content_type: str = "text/html"
    published_at: Optional[datetime] = None
    modified_at: Optional[datetime] = None
    content_hash: str = ""
    simhash: int = 0               # 64-bit near-duplicate fingerprint, stored signed
    ocr: bool = False
    authority: float = 1.0
    facets: Facets = Field(default_factory=dict)
    attributes: Dict[str, Any] = Field(default_factory=dict)   # structured fields: tender reference, last date, venue
    status: DocumentStatus = DocumentStatus.ACTIVE
    superseded_by: Optional[str] = None
    blocks: List[Block] = Field(default_factory=list)

    @staticmethod
    def make_id(source_id: str, canonical_url: str) -> str:
        return stable_id(source_id, canonical_url)


class Chunk(BaseModel):
    """A retrievable passage. `embed_text` carries the title and heading trail so the passage keeps its context."""
    chunk_id: str
    doc_id: str
    corpus: str
    ordinal: int
    text: str
    embed_text: str
    heading_path: List[str] = Field(default_factory=list)
    kind: BlockKind = BlockKind.PARAGRAPH
    page_start: Optional[int] = None
    page_end: Optional[int] = None
    tokens: int = 0
    language: str = "und"
    url: str = ""
    title: str = ""
    published_at: Optional[datetime] = None
    authority: float = 1.0
    facets: Facets = Field(default_factory=dict)

    @staticmethod
    def make_id(doc_id: str, ordinal: int) -> str:
        return f"{doc_id}:{ordinal:05d}"


class Embedding(BaseModel):
    dense: List[float]
    sparse: Dict[int, float] = Field(default_factory=dict)   # token id -> weight (e.g. BGE-M3 lexical weights)


# ----------------------------------------------------------------------------- index versions
class IndexStatus(str, Enum):
    BUILDING = "building"
    LIVE = "live"
    RETIRED = "retired"            # kept for rollback
    FAILED = "failed"


class IndexVersion(BaseModel):
    corpus: str
    version: int
    status: IndexStatus
    embed_model: str
    dim: int
    sparse_dim: int = 0
    chunk_count: int = 0
    created_at: Optional[datetime] = None
    promoted_at: Optional[datetime] = None
    notes: str = ""


# ----------------------------------------------------------------------------- crawling and ingestion
class FetchedPage(BaseModel):
    """What a fetcher returns for one URL. Binary documents carry raw bytes as base64 or a stored object path."""
    url: str
    canonical_url: str = ""
    status_code: int = 200
    content_type: str = "text/html"
    title: str = ""
    html: str = ""
    markdown: str = ""
    body_b64: str = ""             # binary documents (PDF, DOCX ...)
    object_path: str = ""          # or where the bytes were stored
    etag: str = ""
    last_modified: str = ""
    links: List[str] = Field(default_factory=list)
    document_links: List[str] = Field(default_factory=list)
    fetched_at: datetime = Field(default_factory=utcnow)
    error: str = ""


class IngestMode(str, Enum):
    INCREMENTAL = "incremental"    # only new and changed documents, into the live index
    FULL = "full"                  # re-read everything (still skips unchanged content)


class IngestRequest(BaseModel):
    corpus: str
    source_id: str
    mode: IngestMode = IngestMode.INCREMENTAL
    tenant_id: Optional[str] = None
    max_pages: Optional[int] = None    # override for a quick run


class CrawlReport(BaseModel):
    """Per-source crawl health (RFP 5.4(k)): what was crawled, new, changed, unchanged, removed, failed, blocked."""
    corpus: str
    source_id: str
    run_id: str
    started_at: datetime = Field(default_factory=utcnow)
    finished_at: Optional[datetime] = None
    crawled: int = 0
    new: int = 0
    changed: int = 0
    unchanged: int = 0
    removed: int = 0
    failed: int = 0
    blocked: int = 0
    duplicates: int = 0
    documents_found: int = 0
    changed_doc_ids: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)


class IndexReport(BaseModel):
    corpus: str
    version: int
    documents: int = 0
    chunks: int = 0
    skipped: int = 0
    failed: List[str] = Field(default_factory=list)          # "document id: error"
    failed_ids: List[str] = Field(default_factory=list)


# ----------------------------------------------------------------------------- retrieval and answers
class SearchMode(str, Enum):
    HYBRID = "hybrid"
    DENSE = "dense"
    KEYWORD = "keyword"


class SearchQuery(BaseModel):
    corpus: str
    text: str
    language: Optional[str] = None
    filters: Facets = Field(default_factory=dict)          # facet name -> any of these values
    published_after: Optional[datetime] = None
    published_before: Optional[datetime] = None
    top_k: int = 8
    mode: SearchMode = SearchMode.HYBRID
    include_superseded: bool = False


class Hit(BaseModel):
    chunk: Chunk
    scores: Dict[str, float] = Field(default_factory=dict)   # dense, sparse, keyword, fused, rerank, final
    ranks: Dict[str, int] = Field(default_factory=dict)      # position in each list before fusion
    superseded: bool = False

    @property
    def score(self) -> float:
        return self.scores.get("final", self.scores.get("fused", 0.0))


class SearchResult(BaseModel):
    query: SearchQuery
    hits: List[Hit]
    index_version: int
    timings_ms: Dict[str, float] = Field(default_factory=dict)


class Citation(BaseModel):
    n: int
    chunk_id: str
    url: str
    title: str = ""
    snippet: str = ""


class Answer(BaseModel):
    text: str
    citations: List[Citation] = Field(default_factory=list)
    language: str = "en"
    grounded: bool = True
    refused: bool = False
    refusal_reason: str = ""
    curated: bool = False
    index_version: int = 0
    model: str = ""
