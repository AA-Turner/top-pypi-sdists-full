"""The `[checks]` table: the workflow of another repository that checks a pull request's commit and reports on it."""

from __future__ import annotations

from dataclasses import dataclass, field

from action_platform.core.exception import ConfigError
from action_platform.core.targets import DEFAULT_WORKFLOW_REF, REPOSITORY, inputs_of

COMMIT_INPUT = "commit"
PULL_INPUT = "pull"


@dataclass(frozen=True)
class ChecksSpec:
    repository: str
    workflow: str
    ref: str = DEFAULT_WORKFLOW_REF
    inputs: dict[str, str] = field(default_factory=dict)

    @classmethod
    def parse(cls, raw: dict) -> ChecksSpec | None:
        """The table as declared; None when the manifest has none."""
        if not raw:
            return None

        if not isinstance(raw, dict):
            raise ConfigError("[checks] must be a table")

        repository = str(raw.get("workflow_repository") or "")
        workflow = str(raw.get("workflow") or "")

        if not REPOSITORY.match(repository):
            raise ConfigError("[checks] workflow_repository is owner/name")

        if not workflow:
            raise ConfigError("[checks] names no workflow")

        return cls(
            repository=repository,
            workflow=workflow,
            ref=str(raw.get("workflow_ref") or DEFAULT_WORKFLOW_REF),
            inputs=inputs_of(raw.get("workflow_inputs")),
        )

    def params(self, commit: str, number: int) -> dict[str, str]:
        """What a run takes: the fixed inputs, the commit and the pull request's number."""
        return {**self.inputs, COMMIT_INPUT: commit, PULL_INPUT: str(number)}


__all__ = ["COMMIT_INPUT", "PULL_INPUT", "ChecksSpec"]
