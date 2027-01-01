"""Defaults shared by every knowledge store."""

from __future__ import annotations

# One value for the turn and for each builtin client. The turn gives up after
# this many seconds, and the client must stop by then too: a search the turn
# stopped waiting for keeps its worker thread until the client returns.
DEFAULT_SEARCH_TIMEOUT_SECONDS = 5.0
