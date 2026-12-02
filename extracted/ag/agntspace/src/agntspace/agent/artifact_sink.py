"""Artifacts produced somewhere inside a scope, collected by whoever opened it.

A chat turn learns about a deck because the tool result flows back up to
``chat_stream``, which lifts the ``deck_preview`` frame out of it. A background
job has no such path: ``WorkflowSupervisor.execute`` returns
``WorkflowExecution``, whose ``StepResult`` carries the agent's *text*, not the
tool's result dict. The build step's deck is therefore invisible to the job
that commissioned it — and a job that cannot see its own deliverable cannot
show it to the user, which is the whole point of the job.

So the producing tool announces the artifact, and whoever opened the scope
collects it. ContextVar-scoped, exactly like ``llm/progress.py``: an async
task inherits a copy of the context at creation and ``asyncio.to_thread``
propagates it too, so a sink installed before the workflow starts sees
artifacts produced deep inside it — and never sees another job's.

The producer never awaits the sink and swallows anything it raises: announcing
an artifact must not be able to fail the write that produced it.
"""
from __future__ import annotations

import logging
from collections.abc import Callable
from contextvars import ContextVar, Token
from typing import Any

log = logging.getLogger(__name__)

ArtifactSink = Callable[[dict[str, Any]], None]

_ARTIFACT_SINK: ContextVar[ArtifactSink | None] = ContextVar(
    "agnt_artifact_sink", default=None
)


def set_artifact_sink(sink: ArtifactSink | None) -> Token:
    """Install *sink* for the current context; returns the token for reset."""
    return _ARTIFACT_SINK.set(sink)


def reset_artifact_sink(token: Token) -> None:
    """Undo ``set_artifact_sink``. Tolerates a reset from another context, or a
    token already spent, by clearing instead — either way the sink must go."""
    try:
        _ARTIFACT_SINK.reset(token)
    except (ValueError, RuntimeError):
        _ARTIFACT_SINK.set(None)


def current_artifact_sink() -> ArtifactSink | None:
    return _ARTIFACT_SINK.get()


def notify_artifact(artifact: dict[str, Any]) -> None:
    """Announce an artifact to the installed sink, if any. Never raises."""
    sink = _ARTIFACT_SINK.get()
    if sink is None:
        return
    try:
        sink(dict(artifact))
    except Exception:
        log.debug("artifact sink raised — ignored", exc_info=True)


class ArtifactCollector:
    """Collects what was announced inside one scope, newest last.

    Used as ``with ArtifactCollector() as bag:`` around the work, then read
    from ``bag.artifacts``.
    """

    def __init__(self) -> None:
        self.artifacts: list[dict[str, Any]] = []
        self._token: Token | None = None

    def __enter__(self) -> ArtifactCollector:
        self._token = set_artifact_sink(self.artifacts.append)
        return self

    def __exit__(self, *_exc: object) -> None:
        if self._token is not None:
            reset_artifact_sink(self._token)
            self._token = None

    def latest(self, kind: str) -> dict[str, Any] | None:
        """The most recent artifact of *kind* — a workflow that revised its
        deck twice should hand over the revision, not the first draft."""
        for artifact in reversed(self.artifacts):
            if artifact.get("kind") == kind:
                return artifact
        return None
