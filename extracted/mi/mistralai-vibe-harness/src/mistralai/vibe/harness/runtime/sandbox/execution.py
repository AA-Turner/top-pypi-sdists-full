"""Run a sandbox in the calling process."""

from .definitions import (
    BashkitSandboxDefinition,
    BuiltinSandboxDefinition,
    JsonObject,
    LocalDockerSandboxDefinition,
    LocalHostSandboxDefinition,
    SandboxDriver,
)
from .drivers.bashkit import BashkitInProcessCalls, BashkitSandboxDriver
from .drivers.local_docker import LocalDockerInProcessCalls, LocalDockerSandboxDriver
from .drivers.local_host import LocalHostInProcessCalls, LocalHostSandboxDriver
from .in_process import InProcessRetry
from .port import InProcessSandboxCalls


class InProcessSandboxExecution(InProcessSandboxCalls):
    """A sandbox run in the calling process: its built-in drivers call the host directly, and
    retry a failed call as ``retry`` says."""

    def __init__(self, retry: InProcessRetry) -> None:
        self._retry = retry

    def builtin_driver(
        self, definition: BuiltinSandboxDefinition, restored_state: JsonObject | None
    ) -> SandboxDriver:
        match definition:
            case LocalDockerSandboxDefinition():
                return LocalDockerSandboxDriver(
                    definition, restored_state, calls=LocalDockerInProcessCalls(self._retry)
                )
            case LocalHostSandboxDefinition():
                return LocalHostSandboxDriver(
                    definition, restored_state, calls=LocalHostInProcessCalls(self._retry)
                )
            case BashkitSandboxDefinition():
                return BashkitSandboxDriver(
                    definition, restored_state, calls=BashkitInProcessCalls(self._retry)
                )


IN_PROCESS_SANDBOX_EXECUTION = InProcessSandboxExecution(InProcessRetry())
"""In-process execution with a Workflow host's default retries."""


__all__ = ["IN_PROCESS_SANDBOX_EXECUTION", "InProcessSandboxExecution"]
