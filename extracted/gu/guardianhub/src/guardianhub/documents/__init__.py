"""Document intelligence: crawl, extract, chunk, embed, index and search any corpus, configured by profile.

    from guardianhub.documents import load_corpus, DocumentRuntime, HybridRetriever

Core modules (models, profile, chunking, fusion, text, extractors, retrieval, pipeline) need only the base SDK.
`stores.PgVectorStore` needs asyncpg (the `brain` extra). The mission steps live on the document-ingestion agent.
"""

from guardianhub.documents.models import (
    Answer, Block, BlockKind, Chunk, Citation, CrawlReport, DocumentRecord, DocumentStatus, Embedding, FetchedPage, Hit,
    IndexReport, IndexStatus, IndexVersion, IngestMode, IngestRequest, SearchMode, SearchQuery, SearchResult,
    SourceKind, SourceSpec,
)
from guardianhub.documents.profile import CorpusConfig, FacetRule, FacetSpec, builtin_profiles, load_corpus, load_profile
from guardianhub.documents.pipeline import DocumentRuntime
from guardianhub.documents.retrieval import HybridRetriever, NoLiveIndex

__all__ = [
    "Answer", "Block", "BlockKind", "Chunk", "Citation", "CorpusConfig", "CrawlReport", "DocumentRecord",
    "DocumentRuntime", "DocumentStatus", "Embedding", "FacetRule", "FacetSpec", "FetchedPage", "Hit", "HybridRetriever",
    "IndexReport", "IndexStatus", "IndexVersion", "IngestMode", "IngestRequest", "NoLiveIndex", "SearchMode",
    "SearchQuery", "SearchResult", "SourceKind", "SourceSpec", "builtin_profiles", "load_corpus", "load_profile",
]
