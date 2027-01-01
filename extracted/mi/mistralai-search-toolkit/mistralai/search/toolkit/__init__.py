from pkgutil import extend_path

__path__ = extend_path(__path__, __name__)

from mistralai.search.toolkit.context import (
    IngestContext,
    MistralClientContext,
    MistralClientOptions,
    MistralHttpHeadersProvider,
    RetrievalContext,
    merge_mistral_http_headers,
    resolve_mistral_http_headers,
)
from mistralai.search.toolkit.document import Document, DocumentChunk
from mistralai.search.toolkit.errors import SearchToolkitException, is_retryable_exception
from mistralai.search.toolkit.search import (
    BaseSearchQuery,
    NavigableIndex,
    PatchableIndex,
    SearchResult,
    VectorSearchQuery,
)

__version__ = "0.1.0"
__all__ = [
    "BaseSearchQuery",
    "Document",
    "DocumentChunk",
    "IngestContext",
    "MistralClientContext",
    "MistralClientOptions",
    "MistralHttpHeadersProvider",
    "NavigableIndex",
    "PatchableIndex",
    "RetrievalContext",
    "SearchResult",
    "SearchToolkitException",
    "VectorSearchQuery",
    "is_retryable_exception",
    "merge_mistral_http_headers",
    "resolve_mistral_http_headers",
]
