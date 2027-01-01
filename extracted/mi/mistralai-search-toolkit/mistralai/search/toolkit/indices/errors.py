"""Deprecated: use ``mistralai.search.toolkit.search.errors`` instead.

This module will be removed before 1.0.0.
"""

import warnings

warnings.warn(
    "mistralai.search.toolkit.indices.errors is deprecated, use mistralai.search.toolkit.search.errors instead. "
    "This module will be removed before 1.0.0.",
    DeprecationWarning,
    stacklevel=2,
)

from mistralai.search.toolkit.search.errors import (  # noqa: E402, F401
    DocumentNotFoundError,
    IndexException,
    IndexingError,
    SearchError,
)

__all__ = [
    "DocumentNotFoundError",
    "IndexException",
    "IndexingError",
    "SearchError",
]
