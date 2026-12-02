"""Secret-free command construction and probing for Claude Code.

Only Anthropic's published CLI is supported.  Subscription credentials remain
inside Claude Code's own auth store and never enter AgntSpace argv, records, or
environment variables.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from agntspace.agent_execution.accounts import AccountStatus, RuntimeAccount
from agntspace.agent_execution.backends.claude_code import (
    ClaudeCodeAdapterUnavailable,
    ClaudeCodeAgentExecutionBackend,
    ClaudeCodeCompatibility,
)
from agntspace.agent_execution.models import BillingKind, ExecutionRequest

CLAUDE_CODE_MINIMUM_VERSION = (2, 1, 268)
CLAUDE_CODE_PROTOCOL_REVISION = "stream-json-v1"
CLAUDE_CODE_READ_ONLY_PROFILE = "claude-restricted-readonly-v1"
_VERSION_RE = re.compile(r"(?P<major>\d+)\.(?P<minor>\d+)\.(?P<patch>\d+)")


class ClaudeCodeProbeError(RuntimeError):
    """Bounded, credential-free runtime probe failure."""


@dataclass(frozen=True)
class CommandResult:
    returncode: int
    stdout: str = ""
    stderr: str = ""


CommandRunner = Callable[
    [Sequence[str], Path, Mapping[str, str]], Awaitable[CommandResult]
]


async def run_claude_code_probe_command(
    argv: Sequence[str],
    cwd: Path,
    environment: Mapping[str, str],
) -> CommandResult:
    """Run a bounded, non-inference CLI probe without a shell."""
    import asyncio

    if not argv or not Path(argv[0]).is_absolute():
        raise ClaudeCodeProbeError("absolute_claude_executable_required")
    try:
        process = await asyncio.create_subprocess_exec(
            *argv,
            cwd=str(cwd),
            env=dict(environment),
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=15)
    except TimeoutError as exc:
        process.kill()
        await process.wait()
        raise ClaudeCodeProbeError("claude_probe_timeout") from exc
    if len(stdout) > 1_000_000 or len(stderr) > 1_000_000:
        raise ClaudeCodeProbeError("claude_probe_output_too_large")
    return CommandResult(
        returncode=int(process.returncode or 0),
        stdout=stdout.decode("utf-8", errors="replace"),
        stderr=stderr.decode("utf-8", errors="replace"),
    )


class ClaudeCodeProcess(Protocol):
    """Small subprocess surface used by the streaming transport."""

    def stdout_lines(self) -> AsyncIterator[str]: ...

    async def wait(self) -> int: ...

    async def interrupt(self) -> None: ...


ProcessFactory = Callable[
    [Sequence[str], Path, Mapping[str, str]], Awaitable[ClaudeCodeProcess]
]

_SUBSCRIPTION_ENV_ALLOWLIST = {  # arch:deterministic — OS/Claude configuration keys required by the published CLI, never provider credentials
    "APPDATA",
    "CLAUDE_CONFIG_DIR",
    "HOME",
    "LOCALAPPDATA",
    "PATH",
    "SYSTEMDRIVE",
    "SYSTEMROOT",
    "TEMP",
    "TMP",
    "USERPROFILE",
    "WINDIR",
}


def claude_subscription_environment(source: Mapping[str, str] | None = None) -> dict[str, str]:
    """Return only host variables needed for direct Claude CLI subscription auth."""
    candidate = source if source is not None else os.environ
    return {
        key: value
        for key, value in candidate.items()
        if key.upper() in _SUBSCRIPTION_ENV_ALLOWLIST and value
    }


class AsyncioClaudeCodeProcess:
    """Async process wrapper with bounded stdout and process-tree interruption."""

    def __init__(self, process) -> None:  # noqa: ANN001
        self._process = process

    async def stdout_lines(self) -> AsyncIterator[str]:
        stdout = self._process.stdout
        if stdout is None:
            raise ClaudeCodeAdapterUnavailable("claude_stdout_unavailable")
        while True:
            raw = await stdout.readline()
            if not raw:
                return
            if len(raw) > 2_000_000:
                raise ClaudeCodeAdapterUnavailable("claude_stream_line_too_large")
            yield raw.decode("utf-8", errors="strict").rstrip("\r\n")

    async def wait(self) -> int:
        return int(await self._process.wait())

    async def interrupt(self) -> None:
        if self._process.returncode is not None:
            return
        if os.name == "nt":
            try:
                self._process.send_signal(signal.CTRL_BREAK_EVENT)
            except (AttributeError, ProcessLookupError):
                self._process.terminate()
        else:
            self._process.send_signal(signal.SIGINT)


async def spawn_claude_code_process(
    argv: Sequence[str],
    cwd: Path,
    environment: Mapping[str, str],
) -> ClaudeCodeProcess:
    """Spawn the published CLI without a shell or provider credential environment."""
    import asyncio
    if not argv or not Path(argv[0]).is_absolute():
        raise ClaudeCodeAdapterUnavailable("absolute_claude_executable_required")
    creationflags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
    process = await asyncio.create_subprocess_exec(
        *argv,
        cwd=str(cwd),
        env=dict(environment),
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        creationflags=creationflags,
    )
    return AsyncioClaudeCodeProcess(process)


@dataclass
class _Attempt:
    request: ExecutionRequest
    vendor_session_id: str
    events: list[dict[str, Any]] = field(default_factory=list)
    result: dict[str, Any] | None = None
    process: ClaudeCodeProcess | None = None
    task: Any | None = None
    done: Any | None = None
    interrupted: bool = False


def claude_code_read_only_argv(
    executable: str,
    *,
    instruction: str,
    session_id: str,
    resume_session_id: str = "",
) -> tuple[str, ...]:
    """Build the subscription-compatible, read-only headless command.

    ``--bare`` is intentionally forbidden because it does not load subscription
    OAuth. Safe mode disables host customizations, while the exact ``Read`` tool
    allowlist and ``dontAsk`` permission mode fail closed without prompting.
    """
    argv = [
        executable,
        "--safe-mode",
        "--permission-mode",
        "dontAsk",
        "--tools",
        "Read",
        "--output-format",
        "stream-json",
        "--verbose",
        "--include-partial-messages",
        "--print",
    ]
    if resume_session_id:
        argv.extend(("--resume", resume_session_id))
    else:
        argv.extend(("--session-id", session_id))
    argv.append(instruction)
    return tuple(argv)


async def inspect_claude_code_cli(
    executable: str,
    *,
    cwd: Path,
    runner: CommandRunner,
    isolation_qualified: bool,
    subscription_verified: bool,
    evidence: str = "",
    model: str = "",
    machine: str = "",
    account_ref: str = "",
    environment: Mapping[str, str] | None = None,
) -> ClaudeCodeCompatibility:
    """Inspect version and auth method without starting inference."""
    probe_environment = dict(environment or {})
    version_result = await runner((executable, "--version"), cwd, probe_environment)
    match = _VERSION_RE.search(version_result.stdout)
    version = match.group(0) if match else ""
    version_tuple = (
        tuple(int(match.group(name)) for name in ("major", "minor", "patch"))
        if match
        else (0, 0, 0)
    )

    auth_result = await runner((executable, "auth", "status"), cwd, probe_environment)
    auth_method = ""
    if auth_result.stdout:
        try:
            auth_payload = json.loads(auth_result.stdout)
        except json.JSONDecodeError:
            auth_payload = {}
        if isinstance(auth_payload, dict):
            auth_method = str(auth_payload.get("authMethod", ""))

    compatible = (
        version_result.returncode == 0
        and version_tuple >= CLAUDE_CODE_MINIMUM_VERSION
        and auth_result.returncode == 0
        and auth_method == "claude.ai"
    )
    return ClaudeCodeCompatibility(
        runtime_version=version,
        protocol_revision=CLAUDE_CODE_PROTOCOL_REVISION if compatible else "",
        profile=CLAUDE_CODE_READ_ONLY_PROFILE,
        protocol_compatible=compatible,
        isolation_qualified=isolation_qualified,
        subscription_verified=subscription_verified,
        auth_method=auth_method,
        evidence=evidence,
        model=model,
        machine=machine,
        account_ref=account_ref,
    )


def build_qualified_claude_code_backend(
    account: RuntimeAccount,
    *,
    profile_home: Path,
    machine: str,
    executable: str | None = None,
    process_factory: ProcessFactory = spawn_claude_code_process,
    environment: Mapping[str, str] | None = None,
) -> ClaudeCodeAgentExecutionBackend:
    """Construct a previously qualified direct-subscription CLI backend.

    No credential store is accepted. The published CLI authenticates the end
    user directly, and the recorded qualification binds its version/profile.
    """
    if (
        account.backend != "claude_code"
        or account.status != AccountStatus.READY
        or account.billing != BillingKind.SUBSCRIPTION
        or account.runtime_profile != CLAUDE_CODE_READ_ONLY_PROFILE
        or not account.runtime_version
        or not account.model
        or not account.verified_at
    ):
        raise ClaudeCodeAdapterUnavailable("qualified_account_required")
    resolved = executable or shutil.which("claude")
    if not resolved:
        raise ClaudeCodeAdapterUnavailable("claude_runtime_not_installed")
    resolved_path = Path(resolved).resolve()
    if not resolved_path.is_file():
        raise ClaudeCodeAdapterUnavailable("claude_runtime_not_installed")
    profile_home = profile_home.resolve()
    workspace_root = profile_home / "workspace"
    profile_home.mkdir(parents=True, exist_ok=True)
    workspace_root.mkdir(parents=True, exist_ok=True)
    profile_home.chmod(0o700)
    workspace_root.chmod(0o700)
    compatibility = ClaudeCodeCompatibility(
        runtime_version=account.runtime_version,
        protocol_revision=CLAUDE_CODE_PROTOCOL_REVISION,
        profile=account.runtime_profile,
        protocol_compatible=True,
        isolation_qualified=True,
        subscription_verified=True,
        auth_method="claude.ai",
        evidence=account.readiness_evidence,
        model=account.model,
        machine=machine,
        account_ref=(
            f"account-{hashlib.sha256(account.account_ref.encode()).hexdigest()[:16]}"
            if account.account_ref
            else ""
        ),
    )
    transport = ClaudeCodeCliTransport(
        executable=str(resolved_path),
        workspace_root=workspace_root,
        compatibility=compatibility,
        process_factory=process_factory,
        environment=claude_subscription_environment(environment),
    )
    return ClaudeCodeAgentExecutionBackend(transport)


class ClaudeCodeCliTransport:
    """Drive one published CLI process per AgntSpace attempt.

    The transport retains only bounded normalized events and the vendor session
    identifier required for an explicit resume. Raw stderr, credentials, prompts,
    and full vendor messages are never persisted here.
    """

    def __init__(
        self,
        *,
        executable: str,
        workspace_root: Path,
        compatibility: ClaudeCodeCompatibility,
        process_factory: ProcessFactory,
        environment: Mapping[str, str] | None = None,
    ) -> None:
        self._executable = executable
        self._workspace_root = workspace_root.resolve()
        self._compatibility = compatibility
        self._process_factory = process_factory
        self._environment = dict(environment or {})
        self._attempts: dict[str, _Attempt] = {}

    async def inspect(self) -> ClaudeCodeCompatibility:
        return self._compatibility

    async def start(self, request: ExecutionRequest) -> str:
        if request.attempt_id in self._attempts:
            raise ClaudeCodeAdapterUnavailable("attempt_already_started")
        vendor_session_id = str(uuid.uuid5(uuid.NAMESPACE_URL, request.idempotency_key))
        attempt = _Attempt(request=request, vendor_session_id=vendor_session_id)
        self._attempts[request.attempt_id] = attempt
        await self._launch(attempt)
        return request.attempt_id

    async def _launch(self, attempt: _Attempt, *, resume: bool = False) -> None:
        import asyncio

        argv = claude_code_read_only_argv(
            self._executable,
            instruction=attempt.request.instruction,
            session_id=attempt.vendor_session_id,
            resume_session_id=attempt.vendor_session_id if resume else "",
        )
        # Deliberately empty: Claude Code owns subscription auth in its own store.
        attempt.process = await self._process_factory(
            argv, self._workspace_root, self._environment
        )
        attempt.done = asyncio.Event()
        attempt.task = asyncio.create_task(self._consume(attempt))

    def _append_event(
        self,
        attempt: _Attempt,
        kind: str,
        payload: Mapping[str, Any] | None = None,
        *,
        reason_code: str = "",
    ) -> None:
        sequence = len(attempt.events) + 1
        attempt.events.append(
            {
                "event_id": f"{attempt.request.attempt_id}:{sequence}",
                "execution_id": attempt.request.execution_id,
                "attempt_id": attempt.request.attempt_id,
                "sequence": sequence,
                "kind": kind,
                "payload": dict(payload or {}),
                "reason_code": reason_code,
            }
        )

    async def _consume(self, attempt: _Attempt) -> None:
        assert attempt.process is not None and attempt.done is not None
        self._append_event(attempt, "started")
        terminal_seen = False
        try:
            async for line in attempt.process.stdout_lines():
                try:
                    message = json.loads(line)
                except json.JSONDecodeError:
                    raise ClaudeCodeAdapterUnavailable("malformed_stream_json") from None
                if not isinstance(message, dict):
                    raise ClaudeCodeAdapterUnavailable("malformed_stream_message")
                terminal_seen = self._consume_message(attempt, message) or terminal_seen
            returncode = await attempt.process.wait()
            if attempt.interrupted:
                self._finish(attempt, "interrupted", reason_code="user_interrupted")
            elif returncode != 0 and not terminal_seen:
                self._finish(attempt, "failed", reason_code="claude_process_failed")
            elif not terminal_seen:
                self._finish(attempt, "failed", reason_code="terminal_result_missing")
        except ClaudeCodeAdapterUnavailable as exc:
            self._finish(attempt, "failed", reason_code=str(exc))
        finally:
            attempt.done.set()

    def _consume_message(self, attempt: _Attempt, message: Mapping[str, Any]) -> bool:
        message_type = str(message.get("type", ""))
        if message_type == "system" and message.get("subtype") == "init":
            reported_session = str(message.get("session_id", ""))
            if reported_session and reported_session != attempt.vendor_session_id:
                raise ClaudeCodeAdapterUnavailable("session_identity_mismatch")
            return False
        if message_type == "stream_event":
            event = message.get("event")
            if not isinstance(event, dict):
                raise ClaudeCodeAdapterUnavailable("malformed_stream_event")
            delta = event.get("delta")
            if isinstance(delta, dict) and delta.get("type") == "text_delta":
                text = delta.get("text")
                if not isinstance(text, str):
                    raise ClaudeCodeAdapterUnavailable("malformed_text_delta")
                self._append_event(attempt, "output_delta", {"text": text})
            return False
        if message_type == "result":
            reported_session = str(message.get("session_id", ""))
            if reported_session and reported_session != attempt.vendor_session_id:
                raise ClaudeCodeAdapterUnavailable("session_identity_mismatch")
            is_error = message.get("is_error") is True
            status = "failed" if is_error else "completed"
            reason = "claude_result_error" if is_error else ""
            self._finish(
                attempt,
                status,
                output_text=str(message.get("result", "")),
                model=self._reported_model(message),
                usage=self._normalized_usage(message.get("usage")),
                reason_code=reason,
            )
            return True
        # Forward compatibility is fail-closed only for messages that claim to
        # carry output or a terminal result. Auxiliary status messages are ignored.
        return False

    @staticmethod
    def _reported_model(message: Mapping[str, Any]) -> str:
        model = message.get("model")
        if isinstance(model, str):
            return model
        usage = message.get("modelUsage")
        if isinstance(usage, dict) and len(usage) == 1:
            return str(next(iter(usage)))
        return ""

    @staticmethod
    def _normalized_usage(raw: Any) -> dict[str, int] | None:
        if not isinstance(raw, dict):
            return None
        input_tokens = raw.get("input_tokens", 0)
        cached = raw.get("cache_read_input_tokens", 0)
        output_tokens = raw.get("output_tokens", 0)
        if any(type(value) is not int or value < 0 for value in (input_tokens, cached, output_tokens)):
            raise ClaudeCodeAdapterUnavailable("malformed_usage")
        return {
            "input_tokens": input_tokens,
            "cached_input_tokens": cached,
            "output_tokens": output_tokens,
            "reasoning_output_tokens": 0,
            "total_tokens": input_tokens + output_tokens,
        }

    def _finish(
        self,
        attempt: _Attempt,
        status: str,
        *,
        output_text: str = "",
        model: str = "",
        usage: dict[str, int] | None = None,
        reason_code: str = "",
    ) -> None:
        if attempt.result is not None:
            return
        event_kind = {
            "completed": "completed",
            "interrupted": "cancelled",
        }.get(status, "failed")
        self._append_event(attempt, event_kind, reason_code=reason_code)
        attempt.result = {
            "execution_id": attempt.request.execution_id,
            "attempt_id": attempt.request.attempt_id,
            "status": status,
            "output_text": output_text,
            "checkpoint_ref": f"claude-session:{attempt.vendor_session_id}",
            "artifact_refs": [],
            "verification": "not_run",
            "reason_code": reason_code,
            "model": model,
            "usage": usage,
        }

    async def events(
        self,
        attempt_id: str,
        *,
        after_sequence: int = 0,
    ) -> AsyncIterator[Mapping[str, Any]]:
        attempt = self._require_attempt(attempt_id)
        sent = after_sequence
        while True:
            while sent < len(attempt.events):
                event = attempt.events[sent]
                sent += 1
                yield event
            if attempt.done is not None and attempt.done.is_set():
                return
            import asyncio

            await asyncio.sleep(0.01)

    async def approve(self, attempt_id: str, approval_id: str, *, approved: bool) -> bool:
        self._require_attempt(attempt_id)
        return False

    async def interrupt(self, attempt_id: str) -> bool:
        attempt = self._require_attempt(attempt_id)
        if attempt.done is not None and attempt.done.is_set():
            return True
        attempt.interrupted = True
        if attempt.process is not None:
            await attempt.process.interrupt()
        return True

    async def resume(self, request: ExecutionRequest, checkpoint_ref: str) -> bool:
        prefix = "claude-session:"
        if not checkpoint_ref.startswith(prefix):
            raise ClaudeCodeAdapterUnavailable("checkpoint_format_invalid")
        vendor_session_id = checkpoint_ref[len(prefix):]
        try:
            uuid.UUID(vendor_session_id)
        except ValueError:
            raise ClaudeCodeAdapterUnavailable("checkpoint_format_invalid") from None
        if request.attempt_id in self._attempts:
            raise ClaudeCodeAdapterUnavailable("attempt_already_started")
        attempt = _Attempt(request=request, vendor_session_id=vendor_session_id)
        self._attempts[request.attempt_id] = attempt
        await self._launch(attempt, resume=True)
        return True

    async def result(self, attempt_id: str) -> Mapping[str, Any] | None:
        return self._require_attempt(attempt_id).result

    async def close(self) -> None:
        import asyncio

        for attempt_id in tuple(self._attempts):
            await self.interrupt(attempt_id)
        tasks = [attempt.task for attempt in self._attempts.values() if attempt.task is not None]
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    def _require_attempt(self, attempt_id: str) -> _Attempt:
        attempt = self._attempts.get(attempt_id)
        if attempt is None:
            raise ClaudeCodeAdapterUnavailable("attempt_not_found")
        return attempt
