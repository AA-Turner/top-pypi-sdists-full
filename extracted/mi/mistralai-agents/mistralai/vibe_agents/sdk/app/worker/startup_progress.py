"""Report a new Session's preparation before its first Turn to its clients, as a progress notice.

A sandbox created meanwhile shows on its own notice (``sandbox_progress``).
"""

from collections.abc import Callable
from typing import Literal, Protocol

from temporalio.exceptions import is_cancelled_exception

from mistralai.vibe.harness.runtime.session.events.publisher import SessionEventPublisher
from mistralai.vibe_agents.sdk.app.worker import session_failure
from mistralai.vibe_agents.sdk.app.worker.progress_notice import ProgressNotice
from mistralai.vibe_agents.sdk.authoring import determinism

PROGRESS_TITLE = "Preparing environment"
PROGRESS_PHASE = "startup"

type StartupStage = Literal["session", "skills", "connectors", "connector_tools"]

# A client can localize a step by its code, and show its content otherwise.
_STAGES: dict[StartupStage, tuple[str, str]] = {
    "session": ("setup_session_prepare", "preparing session..."),
    "skills": ("setup_skills_fetch", "fetching skills..."),
    "connectors": ("setup_connectors_fetch", "fetching available connectors..."),
    "connector_tools": ("setup_connector_tools_fetch", "fetching tools from available connectors..."),
}
_READY = ("setup_startup_ready", "environment ready")
_FAILED = ("setup_startup_failed", "environment setup failed")


class StartupObserver(Protocol):
    """What a Session's preparation reports: each stage as it starts, then its outcome."""

    async def stage_started(self, stage: StartupStage) -> None: ...

    async def finished(self, error: BaseException | None) -> None: ...


class _Unobserved:
    """The preparation of a Session that shows none."""

    async def stage_started(self, stage: StartupStage) -> None:
        del stage

    async def finished(self, error: BaseException | None) -> None:
        del error


UNOBSERVED: StartupObserver = _Unobserved()


def startup_observer(
    publisher: SessionEventPublisher, *, now_unix_ms: Callable[[], int], new_root: bool
) -> StartupObserver:
    """The observer of a Session's preparation. Only a new root Session shows it, while its user waits: a continued
    one keeps what it prepared, and a child's runs inside its parent's Turn."""
    return StartupProgress(publisher, now_unix_ms=now_unix_ms) if new_root else UNOBSERVED


class StartupProgress:
    """Publish a Session's preparation as one ``operation_progress`` notice: opened at its first stage, changed at
    each later one, and completed once with its outcome.

    The notice carries no Turn: it runs before the first one. Best effort, as every ``ProgressNotice``.
    """

    def __init__(self, publisher: SessionEventPublisher, *, now_unix_ms: Callable[[], int]) -> None:
        self._notice = ProgressNotice(
            publisher,
            notice_id=f"progress:{PROGRESS_PHASE}:{determinism.uuid4()}",
            phase=PROGRESS_PHASE,
            title=PROGRESS_TITLE,
            turn_id=None,
            now_unix_ms=now_unix_ms,
        )

    async def stage_started(self, stage: StartupStage) -> None:
        """Show ``stage``. Does nothing once the notice is completed: a later refresh lists connectors again."""
        code, content = _STAGES[stage]
        if self._notice.opened:
            await self._notice.step(content, code=code)
        else:
            await self._notice.open(content, code=code)

    async def finished(self, error: BaseException | None) -> None:
        """Complete the notice with the preparation's outcome. Does nothing once it is completed."""
        if error is None:
            code, content = _READY
            await self._notice.complete("success", content=content, code=code)
        elif is_cancelled_exception(error):
            await self._notice.complete("cancelled")
        else:
            code, content = _FAILED
            await self._notice.complete(
                "failure",
                content=content,
                code=code,
                failure_code=str(session_failure.classify_session_failure(error).code),
            )


__all__ = [
    "PROGRESS_PHASE",
    "PROGRESS_TITLE",
    "UNOBSERVED",
    "StartupObserver",
    "StartupProgress",
    "StartupStage",
    "startup_observer",
]
