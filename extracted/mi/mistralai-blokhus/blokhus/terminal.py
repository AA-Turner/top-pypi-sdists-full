import asyncio
from dataclasses import dataclass
from types import TracebackType
from typing import TYPE_CHECKING, Literal, Self

from .errors import ApiError, SandboxSDKError

if TYPE_CHECKING:
    import blokhus_core as core


@dataclass(frozen=True)
class TerminalScriptResult:
    output: bytes
    outcome: Literal["exit", "syntax_error", "timed_out"]
    exit_code: int
    shell_ready: bool
    lost_bytes: int = 0
    start_unconfirmed: str | None = None

    @property
    def output_complete(self) -> bool:
        return self.lost_bytes == 0


class TerminalScriptError(SandboxSDKError):
    """Completion is unconfirmed; output is partial and input must not be replayed.

    A `terminal_code` of `script_disk_full`, `script_stage_failed`,
    `gpu_unsupported`, `gpu_host_fault` or `gpu_unknown` means the script did not
    start, and the terminal can run the next script.
    """

    def __init__(
        self, detail: ApiError, *, output: bytes, terminal_code: str | None = None
    ) -> None:
        super().__init__(detail, terminal_code=terminal_code)
        self.output = output


class TerminalConnection:
    """Async PTY with resumable output and non-replayable raw input.

    Use one output consumer: as in the Go and TypeScript SDKs, receive() and
    run_script() fail while another of them is in flight, so a background
    receive loop cannot run alongside a script. Disconnecting leaves the shell
    running. Managed scripts recover automatically using ordered
    guest-deduplicated actions; the terminal reattaches at the output offset as
    soon as a retryable disconnect ends its reader, so an idle terminal stays
    attached across API restarts; input that was written is never replayed.
    Unread output beyond `ClientConfig.output_limit_bytes` is dropped and
    counted as lost. process_id is a Blokhus handle, not a Linux PID.
    """

    holds_paused: bool = False

    def __init__(self, native: "core.Terminal") -> None:
        self._native = native

    @property
    def session_id(self) -> str:
        return self._native.session_id

    @property
    def process_id(self) -> int | None:
        return self._native.process_id

    @property
    def exit_code(self) -> int | None:
        return self._native.exit_code

    @property
    def closed(self) -> bool:
        return self._native.closed

    async def reconnect(self) -> None:
        """Reattach within one cumulative recovery budget; never start a shell."""
        await self._native.reconnect()

    async def send(self, data: bytes) -> None:
        await self._native.send(data)

    async def run_script(
        self, script: str, *, timeout_ms: int | None, gpu: bool = False
    ) -> TerminalScriptResult:
        """Run a deduplicated Bash action.

        With `gpu`, it runs on a GPU as `exec(gpu=True)` does: a queued sandbox's action
        waits for a lease, and its timeout starts when the lease is granted.

        Cancellation leaves the action pending: another script is refused until
        the guest reports the first one completed, which then frees the shell.
        """
        try:
            (
                output,
                outcome,
                exit_code,
                shell_ready,
                lost,
                start_unconfirmed,
            ) = await self._native.run_script(script, timeout_ms, gpu)
        except asyncio.CancelledError as error:
            error.add_note(
                f"Terminal session {self.session_id} action is unconfirmed. "
                "Execution was not cancelled; do not rerun."
            )
            raise
        self._native.consume_script()
        return TerminalScriptResult(
            output, outcome, exit_code, shell_ready, lost, start_unconfirmed
        )

    async def receive(self, *, timeout: float | None = None) -> bytes | None:
        """Output is consumed only once returned: a read that times out or is
        cancelled leaves it for the next one."""
        try:
            ready, data = self._native.try_peek()
            if not ready:
                async with asyncio.timeout(timeout):
                    data = await self._native.peek()
        except SandboxSDKError:
            self._native.consume(0)
            raise
        self._native.consume(len(data) if data else 0)
        return data

    async def resize(self, *, rows: int, cols: int) -> None:
        await self._native.resize(rows, cols)

    async def disconnect(self) -> None:
        await self._native.disconnect()

    async def interrupt(self) -> None:
        """Signal the shell and foreground job without replay."""
        await self._native.interrupt()

    async def terminate_foreground(self) -> None:
        """Abort the current foreground job without replay or shell replacement."""
        await self._native.terminate_foreground()

    async def close(self) -> None:
        await self._native.close()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.close()
