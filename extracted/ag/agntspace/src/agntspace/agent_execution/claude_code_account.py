"""Read-only discovery of direct Claude Code subscription authentication."""

from __future__ import annotations

import asyncio
import hashlib
import platform
import shutil
import uuid
from pathlib import Path

from agntspace.agent_execution.accounts import (
    AccountObservation,
    AccountStatus,
    RuntimeAccountService,
)
from agntspace.agent_execution.backends.claude_code import ClaudeCodeAdapterUnavailable
from agntspace.agent_execution.backends.claude_code_transport import (
    ClaudeCodeCliTransport,
    claude_subscription_environment,
    inspect_claude_code_cli,
    run_claude_code_probe_command,
    spawn_claude_code_process,
)
from agntspace.agent_execution.models import BillingKind, ExecutionRequest

_VERIFICATION_MARKER = "AgntSpace Claude subscription verified."


class ClaudeCodeVerificationError(RuntimeError):
    def __init__(self, reason_code: str) -> None:
        self.reason_code = reason_code
        super().__init__(reason_code)


class ClaudeCodeAccountProbe:
    """Observe published CLI version/auth method without reading its credentials."""

    def __init__(
        self,
        accounts: RuntimeAccountService,
        *,
        probe_dir: Path,
        runner=run_claude_code_probe_command,  # noqa: ANN001
    ) -> None:
        self._accounts = accounts
        self._probe_dir = probe_dir.resolve()
        self._runner = runner

    async def refresh(self, *, executable: str | None = None) -> dict:
        resolved = executable or shutil.which("claude")
        if not resolved or not Path(resolved).resolve().is_file():
            raise ClaudeCodeAdapterUnavailable("claude_runtime_not_installed")
        executable_path = Path(resolved).resolve()
        self._probe_dir.mkdir(parents=True, exist_ok=True)
        observation = await inspect_claude_code_cli(
            str(executable_path),
            cwd=self._probe_dir,
            runner=self._runner,
            isolation_qualified=False,
            subscription_verified=False,
            machine=platform.node() or "owner-node",
            environment=claude_subscription_environment(),
        )
        if observation.auth_method != "claude.ai":
            raise ClaudeCodeAdapterUnavailable("subscription_auth_required")
        if not observation.protocol_compatible:
            raise ClaudeCodeAdapterUnavailable("protocol_incompatible")
        await self._accounts.connect_external_runtime("claude_code")
        safe_runtime_ref = hashlib.sha256(str(executable_path).encode()).hexdigest()[:16]
        account = await self._accounts.record_observation(AccountObservation(
            backend="claude_code",
            account_ref="direct-anthropic-account",
            runtime_id=f"claude-code-{safe_runtime_ref}",
            runtime_version=observation.runtime_version,
            runtime_profile="",
            identity_verified=True,
            inference_verified=False,
            billing=BillingKind.SUBSCRIPTION,
            entitlement_status="unknown",
            quota={},
            evidence="direct-claude-login-detected; inference-and-isolation-not-verified",
            reason_code="subscription_inference_not_verified",
            model="",
        ))
        return {
            "backend": account.backend,
            "status": account.status.value,
            "connected": True,
            "auth_method": "claude.ai",
            "runtime_version": account.runtime_version,
            "billing": account.billing.value,
            "inference_verified": False,
            "isolation_qualified": False,
            "next_gate": "subscription_inference_verification",
        }


class ClaudeCodeSubscriptionVerifier:
    """Prove one CLI turn uses direct Claude-plan auth, then retain no session."""

    def __init__(
        self,
        accounts: RuntimeAccountService,
        *,
        probe_dir: Path,
        runner=run_claude_code_probe_command,  # noqa: ANN001
        process_factory=spawn_claude_code_process,  # noqa: ANN001
    ) -> None:
        self._accounts = accounts
        self._probe_dir = probe_dir.resolve()
        self._runner = runner
        self._process_factory = process_factory

    async def verify(self, *, executable: str | None = None) -> dict:
        resolved = executable or shutil.which("claude")
        if not resolved or not Path(resolved).resolve().is_file():
            raise ClaudeCodeVerificationError("claude_runtime_not_installed")
        executable_path = Path(resolved).resolve()
        self._probe_dir.mkdir(parents=True, exist_ok=True)
        environment = claude_subscription_environment()
        compatibility = await inspect_claude_code_cli(
            str(executable_path),
            cwd=self._probe_dir,
            runner=self._runner,
            isolation_qualified=False,
            subscription_verified=False,
            machine=platform.node() or "owner-node",
            environment=environment,
        )
        if compatibility.auth_method != "claude.ai":
            raise ClaudeCodeVerificationError("subscription_auth_required")
        if not compatibility.protocol_compatible:
            raise ClaudeCodeVerificationError("protocol_incompatible")

        # A quota-limited account already has the external-auth marker. Keep its
        # last provider observation until a successful probe supersedes it.
        prior = await self._accounts.get("claude_code")
        if prior is None or prior.status != AccountStatus.QUOTA_LIMITED:
            await self._accounts.connect_external_runtime("claude_code")
        transport = ClaudeCodeCliTransport(
            executable=str(executable_path),
            workspace_root=self._probe_dir,
            compatibility=compatibility,
            process_factory=self._process_factory,
            environment=environment,
        )
        nonce = uuid.uuid4().hex
        request = ExecutionRequest(
            execution_id=f"claude-verification-{nonce}",
            attempt_id=f"claude-verification-attempt-{nonce}",
            idempotency_key=f"claude-verification-once-{nonce}",
            principal_id="owner",
            project_id="runtime-qualification",
            instruction=f"Reply with exactly: {_VERIFICATION_MARKER}",
            context_snapshot_ref="none",
            policy_revision="subscription-verification-v1",
        )
        try:
            await transport.start(request)

            async def _drain() -> None:
                async for _event in transport.events(request.attempt_id):
                    pass

            await asyncio.wait_for(_drain(), timeout=90)
            result = await transport.result(request.attempt_id)
        except TimeoutError as exc:
            raise ClaudeCodeVerificationError("subscription_verification_timeout") from exc
        finally:
            await transport.close()

        if result is None or result.get("status") != "completed":
            reason = str((result or {}).get("reason_code") or "subscription_inference_failed")
            raise ClaudeCodeVerificationError(reason)
        if str(result.get("output_text") or "").strip() != _VERIFICATION_MARKER:
            raise ClaudeCodeVerificationError("subscription_verification_output_mismatch")
        observed_model = str(result.get("model") or "").strip()
        if not observed_model:
            raise ClaudeCodeVerificationError("runtime_model_not_verified")

        safe_runtime_ref = hashlib.sha256(str(executable_path).encode()).hexdigest()[:16]
        account = await self._accounts.record_observation(AccountObservation(
            backend="claude_code",
            account_ref="direct-anthropic-account",
            runtime_id=f"claude-code-{safe_runtime_ref}",
            runtime_version=compatibility.runtime_version,
            # Inference verification cannot qualify containment. The Windows
            # hostile-fixture gate adds this profile in a separate observation.
            runtime_profile="",
            identity_verified=True,
            inference_verified=True,
            billing=BillingKind.SUBSCRIPTION,
            entitlement_status="eligible",
            quota={"status": "available", "freshness": "completed-inference"},
            evidence="direct-claude-login; completed-inference; isolation-not-qualified",
            reason_code="isolation_not_qualified",
            model=observed_model,
        ))
        return {
            "inference_verified": True,
            "ready": False,
            "model": observed_model,
            "billing": account.billing.value,
            "next_gate": "windows_isolation",
        }
