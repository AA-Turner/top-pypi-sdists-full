"""Deprecated: use ``mistralai.search.toolkit.search.index`` instead.

This module will be removed before 1.0.0.
"""

import warnings

warnings.warn(
    "mistralai.search.toolkit.indices.base is deprecated, use mistralai.search.toolkit.search.index instead. "
    "This module will be removed before 1.0.0.",
    DeprecationWarning,
    stacklevel=2,
)

from mistralai.search.toolkit.search.index import (  # noqa: E402, F401
    KeywordStoreIndex,
    StoreIndex,
    VectorStoreIndex,
)

__all__ = [
    "KeywordStoreIndex",
    "StoreIndex",
    "VectorStoreIndex",
]
