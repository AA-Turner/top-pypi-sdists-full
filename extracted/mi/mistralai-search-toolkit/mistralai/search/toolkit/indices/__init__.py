"""Deprecated: use ``mistralai.search.toolkit.search`` instead.

This module will be removed before 1.0.0.
"""

import warnings

warnings.warn(
    "mistralai.search.toolkit.indices is deprecated, use mistralai.search.toolkit.search instead. "
    "This module will be removed before 1.0.0.",
    DeprecationWarning,
    stacklevel=2,
)

from mistralai.search.toolkit.search import (  # noqa: E402, F401
    BaseSearchQuery,
    DocumentNotFoundError,
    IndexingError,
    KeywordSearchQuery,
    KeywordStoreIndex,
    SearchError,
    SearchResult,
    SearchResultChunk,
    SearchResultGroup,
    StoreIndex,
    VectorSearchQuery,
    VectorStoreIndex,
)

__all__ = [
    "BaseSearchQuery",
    "DocumentNotFoundError",
    "IndexingError",
    "KeywordSearchQuery",
    "KeywordStoreIndex",
    "SearchError",
    "SearchResult",
    "SearchResultChunk",
    "SearchResultGroup",
    "StoreIndex",
    "VectorSearchQuery",
    "VectorStoreIndex",
]
