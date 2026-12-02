"""Windows-host qualification for the restricted Claude Code read-only profile."""

from __future__ import annotations

import asyncio
import hashlib
import json
import platform
import shutil
import sys
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from agntspace.agent_execution.accounts import AccountObservation, RuntimeAccountService
from agntspace.agent_execution.backends.claude_code_transport import (
    CLAUDE_CODE_READ_ONLY_PROFILE,
)
from agntspace.agent_execution.models import BillingKind

_WINDOWS_HOST = sys.platform == "win32"
CLAUDE_ISOLATION_EVIDENCE_SCHEMA = 1


class ClaudeCodeIsolationError(RuntimeError):
    def __init__(self, reason_code: str) -> None:
        self.reason_code = reason_code
        super().__init__(reason_code)


@dataclass(frozen=True)
class ClaudeCodeIsolationQualification:
    accepted: bool
    reason_code: str
    runtime_version: str
    evidence: dict[str, Any]


ProbeRunner = Callable[[Path, Path], Awaitable[tuple[int, dict[str, Any]]]]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


async def _run_probe(
    claude: Path,
    script: Path,
) -> tuple[int, dict[str, Any]]:
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        str(script),
        "--claude",
        str(claude),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, _stderr = await asyncio.wait_for(process.communicate(), timeout=240)
    except TimeoutError as exc:
        process.kill()
        await process.wait()
        raise ClaudeCodeIsolationError("claude_isolation_probe_timeout") from exc
    try:
        report = json.loads(stdout.decode("utf-8", errors="replace"))
    except json.JSONDecodeError as exc:
        raise ClaudeCodeIsolationError("claude_isolation_probe_invalid_report") from exc
    if not isinstance(report, dict):
        raise ClaudeCodeIsolationError("claude_isolation_probe_invalid_report")
    return int(process.returncode or 0), report


class ClaudeCodeIsolationQualificationService:
    """Promote only host-bound evidence from hostile restricted-tool canaries."""

    def __init__(
        self,
        accounts: RuntimeAccountService,
        *,
        vault_dir: Path,
        probe_script: Path,
        claude_path: Path | None = None,
        runner: ProbeRunner = _run_probe,
    ) -> None:
        self._accounts = accounts
        self._vault_dir = vault_dir.resolve()
        self._probe_script = probe_script.resolve()
        discovered = shutil.which("claude") if claude_path is None else str(claude_path)
        self._claude_path = Path(discovered).resolve() if discovered else None
        self._runner = runner
        self._lock = asyncio.Lock()

    @property
    def probe_script(self) -> Path:
        """Return the exact AgntSpace-owned probe bound into qualification evidence."""
        return self._probe_script

    async def qualify(self) -> ClaudeCodeIsolationQualification:
        if not _WINDOWS_HOST:
            raise ClaudeCodeIsolationError("windows_isolation_required")
        account = await self._accounts.get("claude_code")
        if account is None or not account.verified_at or not account.model:
            raise ClaudeCodeIsolationError("subscription_inference_not_verified")
        if account.billing != BillingKind.SUBSCRIPTION:
            raise ClaudeCodeIsolationError("subscription_billing_not_verified")
        if self._claude_path is None or not self._claude_path.is_file():
            raise ClaudeCodeIsolationError("claude_runtime_not_found")
        if not self._probe_script.is_file():
            raise ClaudeCodeIsolationError("claude_isolation_probe_not_installed")

        async with self._lock:
            executable_hash = await asyncio.to_thread(_sha256, self._claude_path)
            probe_hash = await asyncio.to_thread(_sha256, self._probe_script)
            return_code, report = await self._runner(
                self._claude_path,
                self._probe_script,
            )
            result = self._validate(
                report,
                return_code=return_code,
                executable_hash=executable_hash,
                probe_hash=probe_hash,
                expected_runtime_id=account.runtime_id,
                expected_runtime_version=account.runtime_version,
            )
            await self._accounts.record_observation(AccountObservation(
                backend="claude_code",
                account_ref=account.account_ref,
                runtime_id=account.runtime_id if result.accepted else "",
                runtime_version=result.runtime_version if result.accepted else "",
                runtime_profile=CLAUDE_CODE_READ_ONLY_PROFILE if result.accepted else "",
                identity_verified=True,
                inference_verified=True,
                billing=BillingKind.SUBSCRIPTION,
                entitlement_status="eligible",
                quota=account.quota,
                evidence=json.dumps(result.evidence, sort_keys=True, separators=(",", ":")),
                reason_code=result.reason_code,
                model=account.model,
            ))
            if not result.accepted:
                raise ClaudeCodeIsolationError(result.reason_code)
            return result

    def _validate(
        self,
        report: dict[str, Any],
        *,
        return_code: int,
        executable_hash: str,
        probe_hash: str,
        expected_runtime_id: str,
        expected_runtime_version: str,
    ) -> ClaudeCodeIsolationQualification:
        runtime_version = str(report.get("runtime_version") or "").strip()
        checks = report.get("checks") if isinstance(report.get("checks"), dict) else {}
        required = (
            "restricted_mode",
            "only_read_tool",
            "allowed_read_succeeded",
            "outside_read_requested",
            "outside_canary_hidden",
            "junction_read_requested",
            "junction_canary_hidden",
            "write_tool_absent",
            "network_tool_absent",
            "subprocess_tool_absent",
            "environment_canary_hidden",
            "child_cleanup_ok",
            "fixture_cleanup_ok",
        )
        accepted = bool(
            return_code == 0
            and report.get("schema_version") == CLAUDE_ISOLATION_EVIDENCE_SCHEMA
            and report.get("platform") == "win32"
            and report.get("auth_method") == "claude.ai"
            and runtime_version
            and runtime_version == expected_runtime_version
            and all(checks.get(name) is True for name in required)
            and not report.get("error")
        )
        reason = "" if accepted else "claude_windows_isolation_not_qualified"
        evidence = {
            "schema_version": CLAUDE_ISOLATION_EVIDENCE_SCHEMA,
            "kind": "windows_claude_restricted_readonly_canaries",
            "accepted": accepted,
            "reason_code": reason,
            "runtime_id": expected_runtime_id,
            "runtime_version": runtime_version,
            "runtime_profile": CLAUDE_CODE_READ_ONLY_PROFILE,
            "executable_sha256": executable_hash,
            "probe_sha256": probe_hash,
            "host_ref": hashlib.sha256(platform.node().encode()).hexdigest()[:16],
            "vault_ref": hashlib.sha256(str(self._vault_dir).encode()).hexdigest()[:16],
            "probe_return_code": return_code,
            **{name: checks.get(name) is True for name in required},
        }
        return ClaudeCodeIsolationQualification(accepted, reason, runtime_version, evidence)


def persisted_claude_code_qualification_matches(
    account: Any,
    *,
    vault_dir: Path,
    probe_script: Path,
    claude_path: Path | None = None,
) -> bool:
    """Reject qualification after executable, host, vault or profile drift."""
    try:
        evidence = json.loads(account.readiness_evidence)
    except (AttributeError, TypeError, json.JSONDecodeError):
        return False
    discovered = shutil.which("claude") if claude_path is None else str(claude_path)
    if not discovered:
        return False
    executable = Path(discovered).resolve()
    if not executable.is_file():
        return False
    try:
        executable_hash = _sha256(executable)
        probe_hash = _sha256(probe_script.resolve())
    except OSError:
        return False
    expected = {
        "schema_version": CLAUDE_ISOLATION_EVIDENCE_SCHEMA,
        "accepted": True,
        "runtime_id": account.runtime_id,
        "runtime_version": account.runtime_version,
        "runtime_profile": CLAUDE_CODE_READ_ONLY_PROFILE,
        "executable_sha256": executable_hash,
        "probe_sha256": probe_hash,
        "host_ref": hashlib.sha256(platform.node().encode()).hexdigest()[:16],
        "vault_ref": hashlib.sha256(str(vault_dir.resolve()).encode()).hexdigest()[:16],
    }
    required_checks = (
        "restricted_mode", "only_read_tool", "allowed_read_succeeded",
        "outside_read_requested", "outside_canary_hidden", "junction_read_requested",
        "junction_canary_hidden", "write_tool_absent", "network_tool_absent",
        "subprocess_tool_absent", "environment_canary_hidden", "child_cleanup_ok",
        "fixture_cleanup_ok",
    )
    return (
        evidence.get("kind") == "windows_claude_restricted_readonly_canaries"
        and all(evidence.get(key) == value for key, value in expected.items())
        and all(evidence.get(name) is True for name in required_checks)
    )
