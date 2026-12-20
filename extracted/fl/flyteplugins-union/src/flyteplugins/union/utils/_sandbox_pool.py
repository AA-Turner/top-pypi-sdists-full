"""Sandbox pool names, shared by ``remote.SandboxPool`` and its CLI commands.

Nothing here imports ``flyteplugins.union.remote``: the CLI imports it at module top, and every plugin
command is loaded on any ``flyte`` invocation.
"""

from __future__ import annotations

#: The runtimes a sandbox pool can be for.
RUNTIMES = ("microvm", "gvisor")
DEFAULT_RUNTIME = "microvm"
