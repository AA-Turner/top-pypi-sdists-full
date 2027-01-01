"""Constants shared across the mantle packages."""

from __future__ import annotations

# Bounds each cache of schemas, argument models and adapters built per tool
# function or model type, so the functions and types they hold stay bounded.
TOOL_TYPE_CACHE_SIZE = 256
