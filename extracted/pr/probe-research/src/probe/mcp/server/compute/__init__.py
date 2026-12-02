"""compute: registers the read-only MCP `compute` tool (`compute.py`; its reads: `tools/reads/compute.py`)."""

from .compute import register_compute

__all__ = ["register_compute"]
