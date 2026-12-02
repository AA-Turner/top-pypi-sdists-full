"""Host-owned verification recipes for a separately qualified edit sandbox.

This module constrains *what* is launched; it is not the containment boundary.
Callers must prove an isolation profile before any process starts. Recipes use
an absolute executable, fixed arguments, a clean environment, no shell, and
declare that they neither install dependencies nor require network access.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from agntspace.agent_execution.backends.codex_transport import (
    QUALIFIED_STAGED_EDIT_PROFILE,
    CodexProtocolError,
    StdioJsonlPeer,
    codex_command_sandbox_argv,
)
from agntspace.agent_execution.isolation_qualification import (
    persisted_edit_qualification_matches,
)
from agntspace.agent_execution.sandbox import (
    SourceStageRefused,
    StagedSource,
    VerificationOutcome,
    VerificationRecord,
)
from agntspace.infra.process_flags import no_window_creationflags


@dataclass(frozen=True)
class TestRecipe:
    recipe_id: str
    argv: tuple[str, ...]
    display_command: str
    environment: tuple[tuple[str, str], ...] = ()
    timeout_seconds: int = 300
    installs_dependencies: bool = False
    requires_network: bool = False


@dataclass(frozen=True)
class TestRunLimits:
    max_output_bytes: int = 2 * 1024 * 1024
    max_timeout_seconds: int = 900


class _OutputLimitExceeded(RuntimeError):
    pass


_SAFE_RECIPE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")
_BLOCKED_ENV_KEYS = frozenset({  # arch:deterministic — closed process-injection environment vocabulary
    "BASH_ENV",
    "COMSPEC",
    "ENV",
    "GIT_CONFIG_COUNT",
    "HOME",
    "NODE_OPTIONS",
    "NPM_CONFIG_USERCONFIG",
    "PYTHONHOME",
    "PYTHONPATH",
    "SHELL",
    "SSH_AUTH_SOCK",
    "USERPROFILE",
})
_CODEX_HOST_ENV_KEYS = (  # arch:deterministic — Windows runtime plumbing, never credentials
    "ALLUSERSPROFILE",
    "APPDATA",
    "COMSPEC",
    "HOMEDRIVE",
    "HOMEPATH",
    "LOCALAPPDATA",
    "NUMBER_OF_PROCESSORS",
    "OS",
    "PATH",
    "PATHEXT",
    "PROCESSOR_ARCHITECTURE",
    "PROGRAMDATA",
    "PROGRAMFILES",
    "PROGRAMFILES(X86)",
    "PROGRAMW6432",
    "PSMODULEPATH",
    "PUBLIC",
    "SYSTEMDRIVE",
    "SYSTEMROOT",
    "TEMP",
    "TMP",
    "USERDOMAIN",
    "USERNAME",
    "USERPROFILE",
    "WINDIR",
)

_WINDOWS_HOST = sys.platform == "win32"


def _codex_verifier_host_environment(profile_home: Path) -> dict[str, str]:
    environment = {
        key: os.environ[key]
        for key in _CODEX_HOST_ENV_KEYS
        if key in os.environ
    }
    environment["CODEX_HOME"] = str(profile_home)
    return environment


def verification_recipe_for_files(
    recipe_id: str,
    relative_paths: tuple[str, ...],
) -> TestRecipe | None:
    """Resolve one public recipe id to fixed host-owned PowerShell arguments."""
    if recipe_id == "none":
        return None
    if recipe_id != "auto-safe-syntax":
        raise SourceStageRefused("test_recipe_identity_invalid")
    suffixes = {Path(path).suffix.casefold() for path in relative_paths}
    if relative_paths and suffixes <= {".json"}:
        operation = (
            "Get-Content -LiteralPath $file -Raw -Encoding UTF8 | "
            "ConvertFrom-Json -ErrorAction Stop | Out-Null"
        )
        label = "Validate JSON syntax"
        resolved_id = "json-syntax-v1"
    elif relative_paths and suffixes <= {".ps1", ".psd1", ".psm1"}:
        operation = (
            "$text=Get-Content -LiteralPath $file -Raw -Encoding UTF8; "
            "[ScriptBlock]::Create($text) | Out-Null"
        )
        label = "Validate PowerShell syntax"
        resolved_id = "powershell-syntax-v1"
    else:
        return None
    encoded_paths = base64.b64encode(
        json.dumps(relative_paths, ensure_ascii=True).encode("utf-8")
    ).decode("ascii")
    script = (
        "$ErrorActionPreference='Stop';"
        f"$raw=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{encoded_paths}'));"
        "$files=@($raw | ConvertFrom-Json -ErrorAction Stop);"
        f"foreach($file in $files){{{operation}}}"
    )
    encoded_command = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    powershell = (
        Path(os.environ.get("SYSTEMROOT", r"C:\Windows"))
        / "System32"
        / "WindowsPowerShell"
        / "v1.0"
        / "powershell.exe"
    )
    return TestRecipe(
        recipe_id=resolved_id,
        argv=(
            str(powershell),
            "-NoLogo",
            "-NoProfile",
            "-NonInteractive",
            "-EncodedCommand",
            encoded_command,
        ),
        display_command=label,
        timeout_seconds=120,
    )


def _validated_recipe(recipe: TestRecipe, limits: TestRunLimits) -> tuple[str, ...]:
    if limits.max_output_bytes < 1 or limits.max_timeout_seconds < 1:
        raise SourceStageRefused("test_run_limits_invalid")
    if not _SAFE_RECIPE_ID.fullmatch(recipe.recipe_id):
        raise SourceStageRefused("test_recipe_identity_invalid")
    if not recipe.argv or not recipe.display_command.strip():
        raise SourceStageRefused("test_recipe_command_invalid")
    executable = Path(recipe.argv[0])
    if not executable.is_absolute():
        raise SourceStageRefused("test_recipe_executable_not_absolute")
    try:
        info = executable.lstat()
    except OSError as exc:
        raise SourceStageRefused("test_recipe_executable_unavailable") from exc
    attributes = int(getattr(info, "st_file_attributes", 0) or 0)
    reparse = int(getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))
    if executable.is_symlink() or attributes & reparse or not stat.S_ISREG(info.st_mode):
        raise SourceStageRefused("test_recipe_executable_unsafe")
    if recipe.installs_dependencies:
        raise SourceStageRefused("test_recipe_install_forbidden")
    if recipe.requires_network:
        raise SourceStageRefused("test_recipe_network_forbidden")
    if recipe.timeout_seconds < 1 or recipe.timeout_seconds > limits.max_timeout_seconds:
        raise SourceStageRefused("test_recipe_timeout_invalid")
    if len(recipe.argv) > 128 or any("\x00" in value or len(value) > 4_096 for value in recipe.argv):
        raise SourceStageRefused("test_recipe_arguments_invalid")
    seen: set[str] = set()
    for key, value in recipe.environment:
        normalized = key.upper()
        if (
            not key
            or normalized in seen
            or normalized in _BLOCKED_ENV_KEYS
            or "SECRET" in normalized
            or "TOKEN" in normalized
            or "KEY" in normalized
            or "PASSWORD" in normalized
            or not key.replace("_", "A").isalnum()
            or "\x00" in value
        ):
            raise SourceStageRefused("test_recipe_environment_forbidden", key)
        seen.add(normalized)
    return tuple(str(value) for value in recipe.argv)


async def _terminate_tree(process: asyncio.subprocess.Process) -> None:
    if process.returncode is not None:
        return
    if _WINDOWS_HOST:
        killer = await asyncio.create_subprocess_exec(
            "taskkill",
            "/F",
            "/T",
            "/PID",
            str(process.pid),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=no_window_creationflags(),
        )
        await killer.wait()
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    try:
        await asyncio.wait_for(process.wait(), timeout=10)
    except TimeoutError:
        process.kill()
        await process.wait()


async def _read_bounded(
    stream: asyncio.StreamReader,
    *,
    consumed: list[int],
    max_bytes: int,
    overflow_event: asyncio.Event,
) -> str:
    digest = hashlib.sha256()
    while chunk := await stream.read(65_536):
        digest.update(chunk)
        consumed[0] += len(chunk)
        if consumed[0] > max_bytes:
            overflow_event.set()
            raise _OutputLimitExceeded
    return digest.hexdigest()


async def run_test_recipe(
    *,
    staged: StagedSource,
    recipe: TestRecipe,
    isolation_profile_id: str,
    isolation_qualified: bool,
    cancel_event: asyncio.Event | None = None,
    limits: TestRunLimits = TestRunLimits(),
) -> VerificationRecord:
    """Run one fixed recipe only after a separate containment profile passed."""
    if not isolation_qualified or not isolation_profile_id.strip():
        raise SourceStageRefused("test_isolation_not_qualified")
    argv = _validated_recipe(recipe, limits)
    try:
        info = staged.root.lstat()
        attributes = int(getattr(info, "st_file_attributes", 0) or 0)
        reparse = int(getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))
        if staged.root.is_symlink() or attributes & reparse or not stat.S_ISDIR(info.st_mode):
            raise SourceStageRefused("test_stage_root_unsafe")
        cwd = staged.root.resolve(strict=True)
    except OSError as exc:
        raise SourceStageRefused("test_stage_root_unavailable") from exc

    environment = {key: value for key, value in recipe.environment}
    creationflags = no_window_creationflags(
        int(getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)),
    )
    process = await asyncio.create_subprocess_exec(
        *argv,
        cwd=cwd,
        env=environment,
        stdin=subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        creationflags=creationflags,
        start_new_session=not _WINDOWS_HOST,
    )
    assert process.stdout is not None and process.stderr is not None
    consumed = [0]
    overflow_event = asyncio.Event()
    stdout_task = asyncio.create_task(
        _read_bounded(
            process.stdout,
            consumed=consumed,
            max_bytes=limits.max_output_bytes,
            overflow_event=overflow_event,
        )
    )
    stderr_task = asyncio.create_task(
        _read_bounded(
            process.stderr,
            consumed=consumed,
            max_bytes=limits.max_output_bytes,
            overflow_event=overflow_event,
        )
    )
    wait_task = asyncio.create_task(process.wait())
    overflow_task = asyncio.create_task(overflow_event.wait())
    cancel_task = asyncio.create_task(cancel_event.wait()) if cancel_event is not None else None
    try:
        watched = {wait_task, overflow_task}
        if cancel_task is not None:
            watched.add(cancel_task)
        done, _ = await asyncio.wait(
            watched,
            timeout=recipe.timeout_seconds,
            return_when=asyncio.FIRST_COMPLETED,
        )
        output_exceeded = overflow_task in done and overflow_task.result()
        cancelled = cancel_task is not None and cancel_task in done and cancel_task.result()
        if output_exceeded or cancelled or wait_task not in done:
            await _terminate_tree(process)
            outcome = VerificationOutcome.UNKNOWN
            exit_code = None
            if output_exceeded:
                reason_code = "verification_output_limit"
            elif cancelled:
                reason_code = "verification_cancelled"
            else:
                reason_code = "verification_timeout"
        else:
            exit_code = wait_task.result()
            outcome = VerificationOutcome.PASSED if exit_code == 0 else VerificationOutcome.FAILED
            reason_code = "" if exit_code == 0 else "verification_exit_nonzero"
        stream_digests = await asyncio.gather(stdout_task, stderr_task, return_exceptions=True)
    except BaseException:
        await _terminate_tree(process)
        stdout_task.cancel()
        stderr_task.cancel()
        raise
    finally:
        overflow_task.cancel()
        if cancel_task is not None:
            cancel_task.cancel()
    digest = hashlib.sha256()
    for stream_digest in stream_digests:
        digest.update(stream_digest.encode("ascii") if isinstance(stream_digest, str) else b"unknown")
    return VerificationRecord(
        outcome=outcome,
        recipe_id=recipe.recipe_id,
        command_display=recipe.display_command,
        environment=isolation_profile_id,
        exit_code=exit_code,
        output_sha256=digest.hexdigest(),
        reason_code=reason_code,
    )


async def run_qualified_codex_test_recipe(
    *,
    staged: StagedSource,
    recipe: TestRecipe,
    account: object,
    vault_dir: Path,
    codex_path: Path,
    cancel_event: asyncio.Event | None = None,
    limits: TestRunLimits = TestRunLimits(),
) -> VerificationRecord:
    """Run a host-owned recipe inside the currently qualified Windows MXC.

    The app-server receives no provider credential and performs no model turn.
    A fresh CODEX_HOME prevents discovery of user configuration. Closing the
    app-server tears down the per-command MXC and its descendants.
    """
    if not _WINDOWS_HOST:
        raise SourceStageRefused("windows_test_isolation_required")
    codex_path = codex_path.resolve()
    vault_dir = vault_dir.resolve()
    if not persisted_edit_qualification_matches(
        account, vault_dir=vault_dir, codex_path=codex_path
    ):
        raise SourceStageRefused("test_isolation_not_qualified")
    argv = _validated_recipe(recipe, limits)
    try:
        info = staged.root.lstat()
        attributes = int(getattr(info, "st_file_attributes", 0) or 0)
        reparse = int(getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))
        if staged.root.is_symlink() or attributes & reparse or not stat.S_ISDIR(info.st_mode):
            raise SourceStageRefused("test_stage_root_unsafe")
        cwd = staged.root.resolve(strict=True)
    except OSError as exc:
        raise SourceStageRefused("test_stage_root_unavailable") from exc

    profile_home = Path(tempfile.mkdtemp(prefix="agntspace-codex-verify-"))
    peer = StdioJsonlPeer(
        codex_command_sandbox_argv(str(codex_path), workspace_root=cwd),
        env_supplier=lambda: _codex_verifier_host_environment(profile_home),
        cwd=cwd,
        timeout_seconds=float(recipe.timeout_seconds + 10),
    )
    request_task: asyncio.Task[dict] | None = None
    cancel_task = asyncio.create_task(cancel_event.wait()) if cancel_event is not None else None
    try:
        await peer.start()
        initialized = await peer.request(
            "initialize",
            {
                "clientInfo": {
                    "name": "agntspace-verifier",
                    "title": "AgntSpace verifier",
                    "version": "1",
                }
            },
        )
        if not initialized.get("userAgent"):
            raise CodexProtocolError("codex_initialize_incomplete")
        await peer.notify("initialized", {})
        request_task = asyncio.create_task(
            peer.request(
                "command/exec",
                {
                    "command": list(argv),
                    "cwd": str(cwd),
                    "env": {
                        "SYSTEMROOT": os.environ.get("SYSTEMROOT", r"C:\Windows"),
                        **dict(recipe.environment),
                    },
                    "timeoutMs": recipe.timeout_seconds * 1_000,
                },
            )
        )
        watched: set[asyncio.Task] = {request_task}
        if cancel_task is not None:
            watched.add(cancel_task)
        done, _ = await asyncio.wait(watched, return_when=asyncio.FIRST_COMPLETED)
        if cancel_task is not None and cancel_task in done and cancel_task.result():
            request_task.cancel()
            outcome = VerificationOutcome.UNKNOWN
            exit_code = None
            reason_code = "verification_cancelled"
            output = b""
        else:
            result = await request_task
            stdout = str(result.get("stdout", "")).encode("utf-8", errors="replace")
            stderr = str(result.get("stderr", "")).encode("utf-8", errors="replace")
            output = stdout + b"\0" + stderr
            if len(output) > limits.max_output_bytes:
                outcome = VerificationOutcome.UNKNOWN
                exit_code = None
                reason_code = "verification_output_limit"
            else:
                raw_exit = result.get("exitCode")
                exit_code = int(raw_exit) if isinstance(raw_exit, int) else None
                if exit_code is None:
                    outcome = VerificationOutcome.UNKNOWN
                    reason_code = "verification_runtime_incomplete"
                else:
                    outcome = (
                        VerificationOutcome.PASSED
                        if exit_code == 0
                        else VerificationOutcome.FAILED
                    )
                    reason_code = "" if exit_code == 0 else "verification_exit_nonzero"
    except CodexProtocolError as exc:
        output = str(exc).encode("utf-8", errors="replace")
        outcome = VerificationOutcome.UNKNOWN
        exit_code = None
        reason_code = "verification_runtime_error"
    finally:
        if request_task is not None and not request_task.done():
            request_task.cancel()
        if cancel_task is not None:
            cancel_task.cancel()
        await peer.close()
        await asyncio.to_thread(shutil.rmtree, profile_home, True)

    return VerificationRecord(
        outcome=outcome,
        recipe_id=recipe.recipe_id,
        command_display=recipe.display_command,
        environment=QUALIFIED_STAGED_EDIT_PROFILE,
        exit_code=exit_code,
        output_sha256=hashlib.sha256(output).hexdigest(),
        reason_code=reason_code,
    )
