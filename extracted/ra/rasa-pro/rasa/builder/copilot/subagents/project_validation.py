"""Validation of the project a subagent edits, as a tool and as an output check.

A subagent that writes the agent's files must leave a project that validates.
It gets a ``validate_project`` tool to check its work, and its final answer is
sent back while the project still fails validation. Warnings do not fail
validation, but the tool lists them so the subagent can fix them.
"""

from __future__ import annotations

import asyncio
from typing import List

try:
    from pydantic_ai import Agent, ModelRetry, RunContext
except ImportError as exc:
    raise ImportError(
        "pydantic-ai-slim is required for Copilot v2. "
        "Install with: pip install rasa-pro[copilot-v2]"
    ) from exc

from rasa.builder.copilot.mcp_server.models import ValidationResponse
from rasa.builder.copilot.pydantic_ai.run_context import CopilotRunContext
from rasa.builder.exceptions import ValidationError
from rasa.builder.job_helpers import validate_project_for_generator
from rasa.builder.project_generator.project_generator import ProjectGenerator
from rasa.builder.validation_service import format_validation_warnings
from rasa.mantle.validation_finding import ValidationFinding

VALIDATE_PROJECT_TOOL_NAME = "validate_project"
VALIDATION_PASSED_TEXT = "Validation passed with no findings."


class ProjectValidation:
    """Validates the project a subagent edits, and again only after a file write.

    A subagent never commits, so in its run ``made_changes`` means that a file
    changed since the last validation.
    """

    def __init__(self, project_generator: ProjectGenerator) -> None:
        self._project_generator = project_generator
        self._errors: str | None = None
        self._warnings: List[ValidationFinding] = []
        self._validated = False

    async def errors(self, deps: CopilotRunContext) -> str | None:
        """Return the project's validation errors as text, or None when it is valid."""
        if self._validated and not deps.made_changes:
            return self._errors
        # Cleared before the run, so a write that lands during it still counts.
        deps.made_changes = False
        self._errors, self._warnings = await self._validate()
        self._validated = True
        return self._errors

    def passed_message(self) -> str:
        """Return the result of a validation that passed, listing its warnings."""
        if not self._warnings:
            return VALIDATION_PASSED_TEXT
        return format_validation_warnings(self._warnings)

    def passed(self, deps: CopilotRunContext) -> bool:
        """Return whether the last validation passed and no file changed since."""
        return self._validated and self._errors is None and not deps.made_changes

    async def _validate(self) -> tuple[str | None, List[ValidationFinding]]:
        """Return the validation errors as text, or None, and the warnings."""
        try:
            warnings = await asyncio.to_thread(
                validate_project_for_generator, self._project_generator
            )
        except ValidationError as exc:
            return exc.get_error_message_with_logs(), []
        return None, warnings


def register_project_validation(
    agent: Agent[CopilotRunContext, str], validation: ProjectValidation
) -> None:
    """Give *agent* the ``validate_project`` tool and a valid-project output check.

    Both share *validation*, so the check reuses the tool's last result while
    no file changed.
    """

    @agent.tool(
        name=VALIDATE_PROJECT_TOOL_NAME,
        description="Validate the Mantle project and return every finding.",
    )
    async def validate_project(
        ctx: RunContext[CopilotRunContext],
    ) -> ValidationResponse:
        """Validate the project and return its findings.

        Never raises: the findings come back in the tool result so the model
        can act on them, mirroring how every other Copilot v2 tool reports
        failures inline rather than aborting the run.
        """
        errors = await validation.errors(ctx.deps)
        if errors is None:
            return ValidationResponse(success=True, message=validation.passed_message())
        return ValidationResponse(success=False, message=errors)

    @agent.output_validator
    async def require_valid_project(
        ctx: RunContext[CopilotRunContext], output: str
    ) -> str:
        """Send the model back to work while the project fails validation.

        On the last retry the output is accepted as it is, so the caller's own
        validation reports the failure instead of a retry-limit error.
        """
        if ctx.retry >= ctx.max_retries:
            return output
        errors = await validation.errors(ctx.deps)
        if errors is not None:
            raise ModelRetry(
                f"The project still fails validation. Fix every finding, then "
                f"call {VALIDATE_PROJECT_TOOL_NAME} again.\n\n{errors}"
            )
        return output
