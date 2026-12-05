"""Report a sandbox provisioned after Session open: to its clients as a progress notice, to operators as a metric."""

from collections.abc import Callable
from dataclasses import dataclass

from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe.harness.runtime.sandbox import (
    SandboxProvisioningError,
    SandboxProvisioningIdentity,
    SandboxProvisioningProgressStage,
)
from mistralai.vibe.harness.runtime.session.events.publisher import SessionEventPublisher
from mistralai.vibe_agents.sdk.app.worker import runtime_metrics, session_failure
from mistralai.vibe_agents.sdk.app.worker.progress_notice import ProgressNotice
from mistralai.vibe_agents.sdk.authoring import determinism
from mistralai.vibe_agents.sdk.sandbox.metrics import SandboxKind, SandboxProvisioningOutcome
from mistralai.vibe_agents.sdk.sandbox.refusal import sandbox_create_refusal

logger = get_logger(__name__)

PROGRESS_TITLE = "Preparing environment"
PROGRESS_PHASE = "sandbox"

# The codes Vibe Code Web localizes; other clients show the content.
_STAGES: dict[SandboxProvisioningProgressStage, tuple[str, str]] = {
    "create": ("setup_sandbox_create", "creating sandbox..."),
    "proxy": ("setup_sandbox_proxy", "configuring network access..."),
    "setup": ("setup_sandbox_setup_script", "running setup script..."),
    "hooks": ("setup_sandbox_hooks", "running sandbox hooks..."),
    "workspace": ("setup_workspace_restore", "retrieving files..."),
    "skills": ("setup_sandbox_skills", "writing skills..."),
}
_READY = ("setup_sandbox_ready", "environment ready")
_FAILED = ("setup_startup_failed", "environment setup failed")


@dataclass(slots=True)
class _Run:
    notice: ProgressNotice
    replacement: bool


class SandboxProvisioningProgress:
    """Publish each provisioning run as one ``operation_progress`` notice, opened at its first stage,
    changed at each later one and completed with its outcome, then record its duration.

    A sandbox hook's own steps (``experimental.progress`` in ``on_create``) show on the same notice,
    through ``step``: one publisher writes it, since a second one would patch from a stale copy.
    Best effort: a failed send is logged and never fails provisioning.
    """

    def __init__(
        self,
        publisher: SessionEventPublisher,
        *,
        sandbox: SandboxKind,
        active_turn_id: Callable[[], str | None],
        now_unix_ms: Callable[[], int],
    ) -> None:
        self._publisher = publisher
        self._sandbox = sandbox
        self._active_turn_id = active_turn_id
        self._now_unix_ms = now_unix_ms
        self._run: _Run | None = None

    async def provisioning_started(self, identity: SandboxProvisioningIdentity) -> None:
        self._run = _Run(
            replacement=identity.generation > 1,
            notice=ProgressNotice(
                self._publisher,
                notice_id=f"progress:{PROGRESS_PHASE}:{determinism.uuid4()}",
                phase=PROGRESS_PHASE,
                title=PROGRESS_TITLE,
                turn_id=self._active_turn_id(),
                now_unix_ms=self._now_unix_ms,
            ),
        )

    async def stage_started(self, stage: SandboxProvisioningProgressStage) -> None:
        run = self._run
        if run is None:
            return
        code, content = _STAGES[stage]
        if run.notice.opened:
            await run.notice.step(content, code=code)
        else:
            await run.notice.open(content, code=code)

    async def step(self, content: str, code: str | None) -> bool:
        """Show a step of the current stage on the open notice; return whether one is open.

        A sandbox provisioned at Session open has no notice: it shows nothing.
        """
        run = self._run
        if run is None or not run.notice.opened:
            return False
        await run.notice.step(content, code=code)
        return True

    async def provisioning_finished(self, error: SandboxProvisioningError | None) -> None:
        run, self._run = self._run, None
        if run is None:
            return
        runtime_metrics.record_sandbox_provisioning(
            sandbox=self._sandbox,
            outcome=_outcome(error),
            stage="none" if error is None else error.stage,
            replacement=run.replacement,
            duration_seconds=(self._now_unix_ms() - run.notice.created_at) / 1000,
        )
        if error is None:
            code, content = _READY
            await run.notice.complete("success", content=content, code=code)
            return
        code, content = _failure(error)
        await run.notice.complete(
            "failure",
            content=content,
            code=code,
            failure_code=str(session_failure.classify_session_failure(error).code),
        )

    async def provisioning_cancelled(self) -> None:
        """Close the open notice as cancelled, at the stage it stopped in, as when its Session closed."""
        run, self._run = self._run, None
        if run is not None:
            await run.notice.complete("cancelled")


def _failure(error: SandboxProvisioningError) -> tuple[str, str]:
    # A refusal's reason is the SDK's own text and tells the user what to change; other errors are not shown.
    code, content = _FAILED
    return code, sandbox_create_refusal(error) or content


def _outcome(error: SandboxProvisioningError | None) -> SandboxProvisioningOutcome:
    if error is None:
        return "ready"
    return "failed_retryable" if error.retryable else "failed"


__all__ = ["PROGRESS_PHASE", "PROGRESS_TITLE", "SandboxProvisioningProgress"]
