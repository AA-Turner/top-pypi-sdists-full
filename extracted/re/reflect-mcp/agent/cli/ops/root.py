"""Project root resolution for reflect ops.

Re-exports resolve_project_root() from agent.lib.root — the canonical
lib-layer implementation. Import from here or directly from agent.lib.root;
both are stable.

The resolution order is in agent/lib/roots.py.
"""
from __future__ import annotations

# Re-export for backward compat — callers that import from here still work.
from agent.lib.root import resolve_project_root  # noqa: F401
