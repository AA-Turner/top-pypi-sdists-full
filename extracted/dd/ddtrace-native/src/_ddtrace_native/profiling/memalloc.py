"""Sampling of memory allocations made through the Python allocators (memalloc).

Import raises ImportError if the extension is unavailable.
"""

from .collector._memalloc import heap, is_started, start, stop

__all__ = ["heap", "is_started", "start", "stop"]
