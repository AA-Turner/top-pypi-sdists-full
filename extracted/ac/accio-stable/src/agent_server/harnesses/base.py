from __future__ import annotations

import asyncio
import os
import re
import signal
from abc import ABC, abstractmethod
from pathlib import Path
from tempfile import TemporaryFile
from typing import TYPE_CHECKING, BinaryIO, ClassVar, Mapping, Optional

from packaging.specifiers import SpecifierSet
from packaging.version import Version

from model_proxy.diagnostics import sanitize, secret_values
from model_proxy.hooks import Disposable
from model_proxy.types.llmcall import (
    LLMCallContext,
    LLMCallRequest,
    LLMCallRequestPreparation,
    LLMCallResponse,
)

from agent_server.harnesses.session_history import LoadedTrajectory, NativeHistory
from agent_server.types import harness as HarnessType
from agent_server.types.errors import HarnessError, HarnessProcessError, HarnessTransportError
from agent_server.utils.process import capture_cli_output, merge_environment
from agent_server.utils.replies import reply_events


def _process_group_exists(pgid: int) -> bool:
    try:
        os.killpg(pgid, 0)
    except ProcessLookupError:
        return False
    return True


async def _wait_for_process_group_exit(pgid: int, timeout: float) -> bool:
    deadline = asyncio.get_running_loop().time() + timeout
    while _process_group_exists(pgid):
        remaining = deadline - asyncio.get_running_loop().time()
        if remaining <= 0:
            return False
        await asyncio.sleep(min(0.05, remaining))
    return True


def _observe_cli_task(task: asyncio.Task) -> None:
    if not task.cancelled():
        task.exception()


def _mask_cli_output(output: bytes, secrets: tuple[str, ...]) -> bytes:
    text = output.decode("utf-8", errors="surrogateescape")
    return sanitize(text, secrets).encode("utf-8", errors="surrogateescape")


class BaseHarness(ABC):
    _registered_id: ClassVar[Optional[str]] = None

    if TYPE_CHECKING:
        from agent_server.harnesses.registry import HarnessRegister
        harness_registration: ClassVar[HarnessRegister]

    def __init__(
        self,
        config: HarnessType.HarnessConfig,
        context: HarnessType.HarnessContext,
    ) -> None:
        self.config = config
        self.context = context
        self.executable: Optional[str] = None
        self.detected_version: Optional[str] = None
        self.status = HarnessType.HarnessStatus.IDLE
        # Harness-native continuation identity.  This is deliberately separate
        # from ``context.session_id``: the latter is the public Session ID
        # established by POST /v1/session/create (normally supplied as the
        # downstream session_id) and is used for API addressing and model
        # attribution.  ``resume_session_id`` is owned solely by the Harness
        # and is used only when its native CLI/SDK needs to resume state.
        self.resume_session_id: Optional[str] = None
        self._cli_turn_start: Optional[asyncio.Task[asyncio.subprocess.Process]] = None
        self._cli_turn_process: Optional[asyncio.subprocess.Process] = None
        self._cli_turn_stop: Optional[asyncio.Task[HarnessType.HarnessStopResult]] = None
        self._llmcall_request_disposer: Optional[Disposable] = None
        self._llmcall_response_disposer: Optional[Disposable] = None
        self._llmcall_preparation_disposer: Optional[Disposable] = None
        self._closed = False

    @classmethod
    @abstractmethod
    def defaults(cls) -> HarnessType.HarnessDefaults:
        raise NotImplementedError

    @property
    def id(self) -> str:
        """Return the stable ID injected by ``HarnessRegister``."""

        if self._registered_id is None:
            raise RuntimeError("Harness type has not been registered")
        return self._registered_id

    @property
    def closed(self) -> bool:
        return self._closed

    def supports_attachments(self, turn_input: HarnessType.HarnessInput) -> bool:
        """Whether this Session can process the Turn's nonempty list of images."""
        return False

    @property
    def model_proxy_url(self) -> str:
        """Return the process-local Model Proxy origin for this Harness."""

        return self.session_runtime.model_proxy.url

    @abstractmethod
    async def initialize(self) -> None:
        raise NotImplementedError

    async def check_version(self) -> None:
        """Reject incompatible native CLIs before starting the Agent."""

        requirement = self.harness_registration.version
        if requirement is None:
            return
        try:
            if self.executable is None:
                raise HarnessError("Harness executable is not resolved")
            specifier = SpecifierSet(
                requirement if requirement.lstrip().startswith(("<", ">", "=", "!", "~"))
                else "==" + requirement.strip()
            )
            process = await asyncio.create_subprocess_exec(
                self.executable, "--version",
                cwd=str(self.config.runtime.agent_workspace),
                env=merge_environment(self.config.env),
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            )
            try:
                stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=15)
            except BaseException:
                if process.returncode is None:
                    process.kill()
                await process.wait()
                raise
            if process.returncode != 0:
                raise HarnessError("%s --version failed (exit %s)" % (self.id, process.returncode))
            output = (stdout or stderr).decode("utf-8", errors="replace").strip()
            # Native CLIs print either a bare version or a name followed by it.
            match = re.search(r"(?<![\w.])v?(\d+\.\d+(?:\.\d+)*(?:[a-zA-Z0-9.+-]*))(?![\w.])", output)
            if match is None:
                raise HarnessError("%s --version did not report a parseable version" % self.id)
            actual = Version(match.group(1))
            if not specifier.contains(actual, prereleases=True):
                raise HarnessError(
                    "%s version %s does not satisfy %s" % (self.id, actual, requirement)
                )
            self.detected_version = str(actual)
        except BaseException as exc:
            self.status = HarnessType.HarnessStatus.ERROR
            if isinstance(exc, (ValueError, OSError, asyncio.TimeoutError)):
                raise HarnessError("%s version check failed (required %s): %s" % (
                    self.id, requirement, type(exc).__name__)) from exc
            raise

    async def run(self, turn_input: HarnessType.HarnessInput) -> list[dict] | None:
        """Guard direct calls as well as Turns admitted by the HTTP service."""
        if turn_input.attachments and not self.supports_attachments(turn_input):
            raise HarnessTransportError(f"{self.id} does not support these attachments for this Turn")
        return await self._run(turn_input)

    @abstractmethod
    async def _run(self, turn_input: HarnessType.HarnessInput) -> list[dict] | None:
        raise NotImplementedError

    async def stop(self) -> HarnessType.HarnessStopResult:
        return HarnessType.HarnessStopResult(HarnessType.HarnessStopStatus.UNSUPPORTED)

    async def initialize_with_trajectory(self) -> None:
        """Validate the trajectory before launch and import it before publishing the Session."""
        load_config = self.config.load_trajectory
        trajectory = None
        if load_config is not None and load_config.mode == "native":
            trajectory = await asyncio.to_thread(
                NativeHistory.read, self.config.runtime.agent_workspace, load_config.path, self.id,
            )
        elif load_config is not None:
            trajectory = await asyncio.to_thread(
                LoadedTrajectory, self.config.runtime.agent_workspace, load_config.path,
                self.session_runtime.model_proxy.config.provider.protocol,
            )
            for message in trajectory.messages:
                if isinstance(message.get("content"), list):
                    self._validate_sft_blocks(message["role"], message["content"])
        await self.initialize()
        if trajectory is not None:
            await self.load_trajectory(trajectory)

    def _validate_sft_blocks(self, role: str, blocks: list[dict]) -> None:
        """Override to enforce native restrictions after shared SFT validation and before launch."""

    async def load_trajectory(self, trajectory: LoadedTrajectory | NativeHistory) -> None:
        """Import validated history into the native Harness session."""
        raise HarnessError(f"{self.id} does not support loading trajectories")

    async def export_native_history(self) -> NativeHistory:
        """Read the current native main session after successful execution."""
        raise HarnessError(f"{self.id} does not support exporting native history")

    def register_model_proxy_hooks(self) -> None:
        """Register this Harness's LLM-call collectors once."""

        if (
            self._llmcall_request_disposer is not None
            and self._llmcall_response_disposer is not None
        ):
            return
        # The runtime is registered before resource initialization, so hook
        # registration can safely resolve the process-owned Model Proxy here.
        session_runtime = self.session_runtime
        self._llmcall_request_disposer = (
            session_runtime.model_proxy.register_llmcall_request_handler(
                self.handle_llmcall_request, upstream=True
            )
        )
        self._llmcall_response_disposer = (
            session_runtime.model_proxy.register_llmcall_response_handler(
                self.handle_llmcall_response, upstream=True
            )
        )

    def prepare_llmcall_request(
        self, context: LLMCallContext, request: LLMCallRequest,
    ) -> LLMCallRequestPreparation:
        """Apply native header semantics without modifying conversation history."""
        return LLMCallRequestPreparation(request, headers=self._prepare_llmcall_headers(context))

    def _prepare_llmcall_headers(self, context: LLMCallContext) -> dict[str, str]:
        """Return adapter-owned header overrides for the model request."""
        return {}

    async def handle_llmcall_request(
        self,
        call_context: LLMCallContext,
        request: LLMCallRequest,
    ) -> None:
        """Store the effective upstream request unchanged."""

        artifacts = getattr(self.session_runtime.model_proxy, "artifacts", None)
        if artifacts is not None and not artifacts.config.trajectory_enabled:
            return
        trajectory_storage = self.session_runtime.trajectory_storage
        await trajectory_storage.record_request(
            context=call_context,
            request=request,
        )

    async def handle_llmcall_response(
        self,
        call_context: LLMCallContext,
        response: LLMCallResponse,
    ) -> None:
        """Store upstream output before client protocol conversion."""

        artifacts = getattr(self.session_runtime.model_proxy, "artifacts", None)
        if artifacts is not None and not artifacts.config.trajectory_enabled:
            return
        await self.session_runtime.trajectory_storage.record_response(
            context=call_context,
            response=response,
        )

    @property
    def session_runtime(self):
        """Resolve and verify this Harness's process-owned Session runtime."""

        from agent_server.app import AgentServerContext

        runtime = AgentServerContext.get_context().unique_session
        if runtime.harness is not self:
            raise RuntimeError("Harness does not own the unique Session runtime")
        return runtime

    async def close(self) -> None:
        """Release common resources and mark an interrupted run as an error."""

        if self._closed:
            return
        try:
            await self.stop()
        finally:
            if self._llmcall_request_disposer is not None:
                self._llmcall_request_disposer.dispose()
                self._llmcall_request_disposer = None
            if self._llmcall_response_disposer is not None:
                self._llmcall_response_disposer.dispose()
                self._llmcall_response_disposer = None
            if self._llmcall_preparation_disposer is not None:
                self._llmcall_preparation_disposer.dispose()
                self._llmcall_preparation_disposer = None
        if self._has_cli_turn():
            raise HarnessTransportError("CLI process group exit could not be confirmed")
        self.resume_session_id = None
        self.executable = None
        if self.status is HarnessType.HarnessStatus.RUNNING:
            self.status = HarnessType.HarnessStatus.ERROR
        self._closed = True

    async def execute_cli_turn(  # pylint: disable=too-many-locals
        self,
        command: list[str],
        *,
        env: Mapping[str, str],
        input_bytes: bytes | None = None,
        stdout_file: BinaryIO | None = None,
    ) -> None:
        """Execute one foreground CLI Turn and persist its diagnostic output."""

        if self._closed:
            raise HarnessTransportError("Harness is closed")
        if self._has_cli_turn():
            raise HarnessTransportError("A CLI Turn is already running")
        self.status = HarnessType.HarnessStatus.RUNNING
        try:
            process = await self._launch_cli_turn(command, env, input_bytes is not None)
            captured = await self._capture_cli(process, command, input_bytes, stdout_file)
            artifacts = captured[0] if captured else None
            stdout, stderr = captured[1] if captured else (
                await process.communicate(input_bytes) if input_bytes is not None else await process.communicate())
            # Raw output belongs to artifacts; public error tails still mask known credentials.
            secrets = self._cli_secrets(env)
            stdout = _mask_cli_output(stdout, secrets)
            stderr = _mask_cli_output(stderr, secrets)
            self._release_exited_cli(process)
            if process.returncode != 0:
                stdout_text = stdout.decode("utf-8", errors="replace")
                stderr_text = stderr.decode("utf-8", errors="replace")
                details = {
                    "exit_code": process.returncode,
                    "stdout_tail": stdout_text[-4000:],
                    "stderr_tail": stderr_text[-4000:],
                    "stdout_truncated": len(stdout_text) > 4000,
                    "stderr_truncated": len(stderr_text) > 4000,
                    "stdout_log": str(artifacts.root / "logs/agent.stdout.log") if artifacts else None,
                    "stderr_log": str(artifacts.root / "logs/agent.stderr.log") if artifacts else None,
                }
                error_type = HarnessProcessError
                if self._cli_turn_process is not None:
                    # A native completion marker cannot prove that descendants exited.
                    error_type = HarnessTransportError
                    details["process_group_running"] = True
                raise error_type(
                    "%s exited with code %s; stdout_tail=%r; stderr_tail=%r"
                    % (type(self).__name__, process.returncode,
                       details["stdout_tail"], details["stderr_tail"]),
                    details,
                )
            if self._cli_turn_process is not None:
                raise HarnessTransportError("CLI exited while its process group was still running")
        except BaseException:
            self.status = HarnessType.HarnessStatus.ERROR
            raise
        self.status = HarnessType.HarnessStatus.COMPLETED

    def _cli_secrets(self, env: Mapping[str, str]) -> tuple[str, ...]:
        secrets = set(secret_values(self.config, env))
        secrets.update(value for server in self.config.mcp_servers.values() for value in server.headers.values()
                       if value)
        return tuple(sorted(secrets, key=len, reverse=True))

    def _release_exited_cli(self, process: asyncio.subprocess.Process) -> None:
        if not _process_group_exists(process.pid):
            self._cli_turn_process = None

    async def _run_cli_turn_with_events(
        self, command: list[str], *, env: Mapping[str, str], input_bytes: bytes | None = None,
    ) -> list[dict]:
        """Capture this invocation's native JSON events, preserving order and boundaries."""
        try:
            with TemporaryFile() as output:
                return await self._collect_cli_events(command, env, input_bytes, output)
        except HarnessTransportError:
            self.status = HarnessType.HarnessStatus.ERROR
            raise

    async def _collect_cli_events(
        self, command: list[str], env: Mapping[str, str], input_bytes: bytes | None, output: BinaryIO,
    ) -> list[dict]:
        await self.execute_cli_turn(command, env=env, input_bytes=input_bytes, stdout_file=output)
        output.seek(0)
        return self._parse_events(output)

    def _parse_events(self, output: BinaryIO) -> list[dict]:
        return list(reply_events(output, self.id))

    async def _launch_cli_turn(
        self, command: list[str], env: Mapping[str, str], pipe_stdin: bool,
    ) -> asyncio.subprocess.Process:
        # The child can exist before create_subprocess_exec returns its handle.
        # Keep the launch owned even if the run waiter is cancelled in that gap.
        start = self._cli_turn_start = asyncio.create_task(self._start_cli_turn(command, dict(env), pipe_stdin))
        start.add_done_callback(self._on_cli_turn_started)
        try:
            return await asyncio.shield(start)
        except asyncio.CancelledError:
            self._request_cli_turn_stop()
            raise
        except OSError as exc:
            raise HarnessTransportError("%s could not start: %s" % (type(self).__name__, exc)) from exc

    async def _start_cli_turn(
        self, command: list[str], env: dict[str, str], pipe_stdin: bool,
    ) -> asyncio.subprocess.Process:
        process = await asyncio.create_subprocess_exec(
            *command,
            cwd=str(self.config.runtime.agent_workspace),
            env=env,
            stdin=asyncio.subprocess.PIPE if pipe_stdin else None,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            start_new_session=True,
        )
        self._cli_turn_process = process
        return process

    def _on_cli_turn_started(self, task: asyncio.Task[asyncio.subprocess.Process]) -> None:
        self._cli_turn_start = None
        _observe_cli_task(task)

    def _has_cli_turn(self) -> bool:
        return (self._cli_turn_start is not None or self._cli_turn_process is not None
                or (self._cli_turn_stop is not None and not self._cli_turn_stop.done()))

    async def _capture_cli(self, process, command, input_bytes, stdout_file):
        try:
            session = self.session_runtime
        except RuntimeError:
            session = None
        artifacts = getattr(session.model_proxy, "artifacts", None) if session is not None else None
        if artifacts is None and stdout_file is None:
            return None
        output = await capture_cli_output(
            process, artifacts,
            turn_id=session.execution.turn_id if session is not None and session.execution else None,
            command=command, cwd=self.config.runtime.agent_workspace,
            input_bytes=input_bytes, stdout_file=stdout_file)
        return artifacts, output

    async def stop_cli_turn(self) -> HarnessType.HarnessStopResult:
        """Stop the active CLI Turn process group, escalating when necessary."""

        if not self._has_cli_turn():
            return HarnessType.HarnessStopResult(HarnessType.HarnessStopStatus.STOPPED)
        return await asyncio.shield(self._request_cli_turn_stop())

    def _request_cli_turn_stop(self) -> asyncio.Task[HarnessType.HarnessStopResult]:
        # Stop and close can share cleanup. A caller timing out must not orphan
        # a child whose handle is still being published by the launch task.
        if self._cli_turn_stop is None or self._cli_turn_stop.done():
            self._cli_turn_stop = asyncio.create_task(self._stop_cli_process_group())
            self._cli_turn_stop.add_done_callback(_observe_cli_task)
        return self._cli_turn_stop

    async def _stop_cli_process_group(self) -> HarnessType.HarnessStopResult:
        start = self._cli_turn_start
        if start is not None:
            await asyncio.wait({start})
        process = self._cli_turn_process
        if process is None:
            return HarnessType.HarnessStopResult(HarnessType.HarnessStopStatus.STOPPED)
        self.status = HarnessType.HarnessStatus.ERROR
        for sig in (signal.SIGTERM, signal.SIGKILL):
            try:
                os.killpg(process.pid, sig)
            except ProcessLookupError:
                break
            if await _wait_for_process_group_exit(process.pid, 5.0):
                break
        else:
            return HarnessType.HarnessStopResult(
                HarnessType.HarnessStopStatus.UNKNOWN, "CLI process group is still present"
            )
        self._cli_turn_process = None
        return HarnessType.HarnessStopResult(HarnessType.HarnessStopStatus.STOPPED)


def home_path(*parts: str) -> Path:
    return Path.home().joinpath(*parts)
