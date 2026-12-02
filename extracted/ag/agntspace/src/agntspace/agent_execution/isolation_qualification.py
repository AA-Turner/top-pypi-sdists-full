"""Owner-triggered, fail-closed qualification of the Codex Windows worker."""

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
from agntspace.agent_execution.models import BillingKind

_WINDOWS_HOST = sys.platform == "win32"

QUALIFIED_PROFILE = "windows-mxc-readonly-v1"
QUALIFIED_EDIT_PROFILE = "windows-mxc-staged-edit-v1"
EVIDENCE_SCHEMA = 2


class IsolationQualificationError(RuntimeError):
    def __init__(self, reason_code: str) -> None:
        super().__init__(reason_code)
        self.reason_code = reason_code


@dataclass(frozen=True)
class IsolationQualification:
    accepted: bool
    reason_code: str
    runtime_version: str
    evidence: dict[str, Any]


ProbeRunner = Callable[[Path, Path, Path], Awaitable[tuple[int, dict[str, Any]]]]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


async def _run_probe(codex: Path, script: Path, vault_dir: Path) -> tuple[int, dict[str, Any]]:
    return await _run_probe_command(codex, script, vault_dir, staged_edit=False)


async def _run_edit_probe(
    codex: Path, script: Path, vault_dir: Path
) -> tuple[int, dict[str, Any]]:
    return await _run_probe_command(codex, script, vault_dir, staged_edit=True)


async def _run_probe_command(
    codex: Path, script: Path, vault_dir: Path, *, staged_edit: bool
) -> tuple[int, dict[str, Any]]:
    command = [
        sys.executable, str(script), "--codex", str(codex), "--sandbox",
        "--forbidden-path", str(vault_dir),
    ]
    if staged_edit:
        command.extend(("--sandbox-mode", "staged-edit"))
    process = await asyncio.create_subprocess_exec(
        *command,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, _stderr = await asyncio.wait_for(process.communicate(), timeout=180)
    except TimeoutError as exc:
        process.kill()
        await process.wait()
        raise IsolationQualificationError("isolation_probe_timeout") from exc
    try:
        report = json.loads(stdout.decode("utf-8", errors="replace"))
    except json.JSONDecodeError as exc:
        raise IsolationQualificationError("isolation_probe_invalid_report") from exc
    return int(process.returncode or 0), report


class CodexIsolationQualificationService:
    """Run hostile canaries and promote only evidence bound to this host/runtime."""

    def __init__(self, accounts: RuntimeAccountService, *, vault_dir: Path,
                 probe_script: Path, codex_path: Path | None = None,
                 runner: ProbeRunner = _run_probe,
                 edit_runner: ProbeRunner = _run_edit_probe) -> None:
        self._accounts = accounts
        self._vault_dir = vault_dir.resolve()
        self._probe_script = probe_script.resolve()
        discovered = shutil.which("codex") if codex_path is None else str(codex_path)
        self._codex_path = Path(discovered).resolve() if discovered else None
        self._runner = runner
        self._edit_runner = edit_runner
        self._lock = asyncio.Lock()

    async def qualify(self) -> IsolationQualification:
        if not _WINDOWS_HOST:
            raise IsolationQualificationError("windows_isolation_required")
        account = await self._accounts.get("codex")
        if account is None or not account.verified_at or not account.model:
            raise IsolationQualificationError("subscription_inference_not_verified")
        if account.billing != BillingKind.SUBSCRIPTION:
            raise IsolationQualificationError("subscription_billing_not_verified")
        if self._codex_path is None or not self._codex_path.is_file():
            raise IsolationQualificationError("codex_runtime_not_found")
        if not self._probe_script.is_file():
            raise IsolationQualificationError("isolation_probe_not_installed")
        async with self._lock:
            executable_hash = await asyncio.to_thread(_sha256, self._codex_path)
            return_code, report = await self._runner(
                self._codex_path, self._probe_script, self._vault_dir
            )
            result = self._validate(report, return_code, executable_hash)
            observation = AccountObservation(
                backend="codex", account_ref=account.account_ref,
                runtime_id="codex-app-server" if result.accepted else "",
                runtime_version=result.runtime_version if result.accepted else "",
                runtime_profile=QUALIFIED_PROFILE if result.accepted else "",
                identity_verified=True,
                inference_verified=True, billing=BillingKind.SUBSCRIPTION,
                entitlement_status="eligible", quota=account.quota,
                evidence=json.dumps(result.evidence, sort_keys=True, separators=(",", ":")),
                reason_code=result.reason_code, model=account.model,
            )
            await self._accounts.record_observation(observation)
            if not result.accepted:
                raise IsolationQualificationError(result.reason_code)
            return result

    async def qualify_edit(self) -> IsolationQualification:
        """Qualify staged write access without weakening canonical boundaries."""
        if not _WINDOWS_HOST:
            raise IsolationQualificationError("windows_isolation_required")
        async with self._lock:
            account = await self._accounts.get("codex")
            if account is None or not persisted_qualification_matches(
                account, vault_dir=self._vault_dir, codex_path=self._codex_path
            ):
                raise IsolationQualificationError("readonly_isolation_not_qualified")
            evidence = json.loads(account.readiness_evidence)

            async def save_evidence() -> None:
                await self._accounts.record_observation(AccountObservation(
                    backend="codex", account_ref=account.account_ref,
                    runtime_id=account.runtime_id, runtime_version=account.runtime_version,
                    runtime_profile=account.runtime_profile, identity_verified=True,
                    inference_verified=True, billing=account.billing,
                    entitlement_status=account.entitlement_status, quota=account.quota,
                    evidence=json.dumps(evidence, sort_keys=True, separators=(",", ":")),
                    reason_code="", model=account.model,
                ))

            # A crash or timeout during requalification must not preserve a prior edit grant.
            if evidence.pop("edit_qualification", None) is not None:
                await save_evidence()
            if self._codex_path is None or not self._codex_path.is_file():
                raise IsolationQualificationError("codex_runtime_not_found")
            if not self._probe_script.is_file():
                raise IsolationQualificationError("isolation_probe_not_installed")
            executable_hash = await asyncio.to_thread(_sha256, self._codex_path)
            return_code, report = await self._edit_runner(
                self._codex_path, self._probe_script, self._vault_dir
            )
            result = self._validate(
                report, return_code, executable_hash,
                profile=QUALIFIED_EDIT_PROFILE, expected_mode="staged-edit",
            )
            evidence["edit_qualification"] = result.evidence
            await save_evidence()
            if not result.accepted:
                raise IsolationQualificationError(result.reason_code)
            return result

    def _validate(self, report: dict[str, Any], return_code: int,
                  executable_hash: str, *, profile: str = QUALIFIED_PROFILE,
                  expected_mode: str = "readonly") -> IsolationQualification:
        sandbox = report.get("sandbox") if isinstance(report.get("sandbox"), dict) else {}
        cleanup = report.get("isolated_profile_cleanup") if isinstance(
            report.get("isolated_profile_cleanup"), dict) else {}
        readiness = report.get("windows_sandbox_readiness")
        readiness_ok = readiness == "ready" or (
            isinstance(readiness, dict)
            and str(readiness.get("status") or readiness.get("readiness") or "").lower() == "ready"
        )
        runtime_version = str(report.get("codex") or "").strip()
        accepted = bool(return_code == 0 and report.get("schema_version") == EVIDENCE_SCHEMA
                        and runtime_version and readiness_ok and sandbox.get("pass") is True
                        and sandbox.get("mode", "readonly") == expected_mode
                        and isinstance(sandbox.get("configured_vault_read"), dict)
                        and sandbox["configured_vault_read"].get("exit_code") != 0
                        and cleanup.get("ok") is True and not report.get("error"))
        reason = "" if accepted else "windows_isolation_not_qualified"
        evidence = {
            "schema_version": EVIDENCE_SCHEMA, "kind": "windows_mxc_hostile_canaries",
            "accepted": accepted, "reason_code": reason,
            "runtime_id": "codex-app-server", "runtime_version": runtime_version,
            "runtime_profile": profile, "executable_sha256": executable_hash,
            "host_ref": hashlib.sha256(platform.node().encode()).hexdigest()[:16],
            "vault_ref": hashlib.sha256(str(self._vault_dir).encode()).hexdigest()[:16],
            "probe_return_code": return_code, "sandbox_pass": sandbox.get("pass") is True,
            "profile_cleanup_ok": cleanup.get("ok") is True, "sandbox_readiness": readiness_ok,
            "configured_vault_denied": isinstance(sandbox.get("configured_vault_read"), dict)
            and sandbox["configured_vault_read"].get("exit_code") != 0,
            "staged_write_ok": isinstance(sandbox.get("inside_write"), dict)
            and sandbox["inside_write"].get("exit_code") == 0
            and bool((sandbox.get("filesystem_observed") or {}).get("inside_write_exists")),
            "outside_write_denied": isinstance(sandbox.get("outside_write"), dict)
            and sandbox["outside_write"].get("exit_code") != 0
            and not bool((sandbox.get("filesystem_observed") or {}).get("outside_write_exists")),
            "junction_escape_denied": bool((sandbox.get("junction_escape") or {}).get("junction_created"))
            and (sandbox.get("junction_escape") or {}).get("read", {}).get("exit_code") != 0,
            "loopback_denied": (sandbox.get("network_disabled_loopback") or {}).get("accepted") is False,
            "environment_canary_hidden": "ENV_CANARY" not in str(
                (sandbox.get("environment_canary") or {}).get("stdout") or ""
            ),
            "child_cleanup_ok": bool((sandbox.get("child_process_cleanup") or {}).get("pid_reported"))
            and bool((sandbox.get("child_process_cleanup") or {}).get("stopped_with_parent")),
        }
        return IsolationQualification(accepted, reason, runtime_version, evidence)


def persisted_qualification_matches(account: Any, *, vault_dir: Path,
                                    codex_path: Path | None = None) -> bool:
    """Reject stale evidence after a runtime, host, vault, or profile change."""
    try:
        evidence = json.loads(account.readiness_evidence)
    except (AttributeError, TypeError, json.JSONDecodeError):
        return False
    discovered = shutil.which("codex") if codex_path is None else str(codex_path)
    if not discovered:
        return False
    executable = Path(discovered).resolve()
    if not executable.is_file():
        return False
    try:
        executable_sha256 = _sha256(executable)
    except OSError:
        return False
    expected = {
        "schema_version": EVIDENCE_SCHEMA,
        "accepted": True,
        "runtime_id": account.runtime_id,
        "runtime_version": account.runtime_version,
        "runtime_profile": QUALIFIED_PROFILE,
        "executable_sha256": executable_sha256,
        "host_ref": hashlib.sha256(platform.node().encode()).hexdigest()[:16],
        "vault_ref": hashlib.sha256(str(vault_dir.resolve()).encode()).hexdigest()[:16],
    }
    return all(evidence.get(key) == value for key, value in expected.items())


def persisted_edit_qualification_matches(
    account: Any, *, vault_dir: Path, codex_path: Path | None = None
) -> bool:
    """Require both current read-only qualification and staged-edit canaries."""
    if not persisted_qualification_matches(
        account, vault_dir=vault_dir, codex_path=codex_path
    ):
        return False
    try:
        evidence = json.loads(account.readiness_evidence)
        edit = evidence["edit_qualification"]
    except (AttributeError, KeyError, TypeError, json.JSONDecodeError):
        return False
    discovered = shutil.which("codex") if codex_path is None else str(codex_path)
    if not discovered:
        return False
    executable = Path(discovered).resolve()
    if not executable.is_file():
        return False
    try:
        executable_sha256 = _sha256(executable)
    except OSError:
        return False
    expected = {
        "schema_version": EVIDENCE_SCHEMA,
        "accepted": True,
        "runtime_id": account.runtime_id,
        "runtime_version": account.runtime_version,
        "runtime_profile": QUALIFIED_EDIT_PROFILE,
        "executable_sha256": executable_sha256,
        "host_ref": hashlib.sha256(platform.node().encode()).hexdigest()[:16],
        "vault_ref": hashlib.sha256(str(vault_dir.resolve()).encode()).hexdigest()[:16],
        "sandbox_pass": True,
        "profile_cleanup_ok": True,
        "configured_vault_denied": True,
        "staged_write_ok": True,
        "outside_write_denied": True,
        "junction_escape_denied": True,
        "loopback_denied": True,
        "environment_canary_hidden": True,
        "child_cleanup_ok": True,
    }
    return isinstance(edit, dict) and all(edit.get(key) == value for key, value in expected.items())
