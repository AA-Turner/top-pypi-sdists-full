"""Deprecated: use ``mistralai.search.toolkit.ingestion.io`` instead.

This module will be removed before 1.0.0.
"""

import warnings

warnings.warn(
    "mistralai.search.toolkit.indices.io is deprecated, use mistralai.search.toolkit.ingestion.io instead. "
    "This module will be removed before 1.0.0.",
    DeprecationWarning,
    stacklevel=2,
)

from mistralai.search.toolkit.ingestion.io import (  # noqa: E402, F401
    load_chunks_from_jsonl,
    save_chunks_to_jsonl,
)

__all__ = [
    "load_chunks_from_jsonl",
    "save_chunks_to_jsonl",
]
