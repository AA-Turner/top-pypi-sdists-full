"""Deprecated: use ``mistralai.search.toolkit.search.models`` instead.

This module will be removed before 1.0.0.
"""

import warnings

warnings.warn(
    "mistralai.search.toolkit.indices.models is deprecated, use mistralai.search.toolkit.search.models instead. "
    "This module will be removed before 1.0.0.",
    DeprecationWarning,
    stacklevel=2,
)

from mistralai.search.toolkit.search.models import (  # noqa: E402, F401
    BaseSearchQuery,
    KeywordSearchQuery,
    SearchResult,
    SearchResultChunk,
    SearchResultGroup,
    VectorSearchQuery,
)

__all__ = [
    "BaseSearchQuery",
    "KeywordSearchQuery",
    "SearchResult",
    "SearchResultChunk",
    "SearchResultGroup",
    "VectorSearchQuery",
]
