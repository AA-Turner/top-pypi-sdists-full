"""Errors of an ssh-debug connection, shared by ``remote.SSHDebug`` and ``flyte debug``.

Nothing here imports ``flyteplugins.union.remote``.
"""

from __future__ import annotations


class DebugRunTerminalError(RuntimeError):
    """Raised when the debug run/action is already in a terminal phase (its pod is gone).

    Reconnecting is pointless — there's nothing serving — so we fail fast instead of probing
    the dead route until timeout. Start a fresh debug run (a new ``--name``) to retry.
    """

    def __init__(self, run_name: str, action_name: str, phase: str) -> None:
        self.run_name = run_name
        self.action_name = action_name
        self.phase = phase
        super().__init__(
            f"Debug run {run_name}/{action_name} is {phase} (terminal) — its pod is gone, "
            "so there's nothing to connect to. Start a fresh debug run with a new --name."
        )
