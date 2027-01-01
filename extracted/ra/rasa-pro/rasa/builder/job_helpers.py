"""Helper functions for job execution.

This module contains utility functions used by various job implementations
to reduce duplication and improve maintainability.
"""

from typing import Any, Dict, List, Optional

import structlog
from sanic import Sanic

from rasa.builder import config
from rasa.builder.commit_authors import StudioUser
from rasa.builder.copilot.models import LogContent, TrainingErrorLog
from rasa.builder.exceptions import ValidationError
from rasa.builder.job_manager import JobInfo, job_manager
from rasa.builder.models import JobStatus, JobStatusEvent
from rasa.builder.project_generator.project_generator import ProjectGenerator
from rasa.builder.validation_service import (
    project_sub_agents_path,
    validate_mantle_project,
    validate_project,
)
from rasa.mantle.validation_finding import ValidationFinding
from rasa.shared.project_structure import has_mantle_project_layout

structlogger = structlog.get_logger()


async def push_job_status_event(
    job: JobInfo,
    status: JobStatus,
    message: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = None,
) -> None:
    """Push a job status event to the job queue.

    Args:
        job: The job information instance.
        status: The job status to push.
        message: Optional message to include with the status.
        payload: Optional payload data to include with the status.
    """
    event = JobStatusEvent.from_status(
        status=status.value, message=message, payload=payload
    )
    job.status = status.value
    await job.put(event)


async def push_error_and_start_copilot_analysis(
    app: "Sanic",
    project_generator: ProjectGenerator,
    original_job: JobInfo,
    original_job_status: JobStatus,
    error_message: str,
    bot_files: Dict[str, Any],
    commit_sha: Optional[str] = None,
) -> None:
    """Start a copilot analysis job and notify the client.

    Creates a copilot analysis job and sends the new job ID to the client. The new
    job runs in the background.

    Args:
        app: The Sanic application instance
        project_generator: Generator of the agent's project whose job failed
        original_job: The original job that failed
        original_job_status: The status of the job that failed
        error_message: The error message to analyze
        bot_files: The bot files to include in analysis
        commit_sha: The commit SHA to link the copilot analysis job to
    """
    # Import here to avoid circular dependency
    from rasa.builder.jobs import run_copilot_training_error_analysis_job

    # Create a copilot analysis job. Send the new job ID to the client and
    # run the Copilot Analysis job in the background.
    message = "Failed to train the assistant. Starting copilot analysis."

    copilot_job = job_manager.create_job(commit_sha, agent_id=original_job.agent_id)
    # Push the error status event for the original job
    await push_job_status_event(
        original_job,
        original_job_status,
        message=message,
        payload={"copilot_job_id": copilot_job.id},
    )
    # Run the copilot analysis job in the background
    app.add_task(
        run_copilot_training_error_analysis_job(
            app,
            project_generator,
            copilot_job,
            error_message,
            bot_files,
            originating_job_id=original_job.id,
        )
    )
    structlogger.debug(
        f"update_files_job.{original_job_status.value}.copilot_analysis_start",
        event_info=message,
        job_id=original_job.id,
        error=error_message,
        copilot_job_id=copilot_job.id,
    )


def validate_project_for_generator(
    project_generator: ProjectGenerator,
) -> List[ValidationFinding]:
    """Validate a project, dispatching on the detected engine layout.

    Mantle (CALM v2) projects have no `config.yml`/domain/`data` tree, so they
    are validated directly against the project folder rather than through a
    `TrainingDataImporter`, which only understands the v1 layout.

    Blocks while another validation holds the process-wide validation lock, so
    callers on the event loop run it via `asyncio.to_thread`.

    Args:
        project_generator: The project generator instance.

    Returns:
        The warnings of a Mantle project, which do not fail validation. A
        project of the older layout reports none.

    Raises:
        ValidationError: If validation fails.
    """
    if has_mantle_project_layout(project_generator.project_folder):
        return validate_mantle_project(project_generator.project_folder)

    training_input = project_generator.get_training_input()
    validate_project(
        training_input.importer,
        endpoints_path=training_input.endpoints_file,
        sub_agents_path=project_sub_agents_path(project_generator.project_folder),
    )
    return []


# Rollback-specific helpers


async def perform_rollback(
    project_generator: ProjectGenerator,
    job: JobInfo,
    commit_sha: str,
    author: Optional[StudioUser] = None,
) -> str:
    """Perform the git rollback operation.

    Args:
        project_generator: The project generator instance
        job: The job information instance
        commit_sha: SHA of the commit to rollback to
        author: The Studio user who asked for the rollback, if Studio said

    Returns:
        The SHA of the rollback commit
    """
    await push_job_status_event(job, JobStatus.rolling_back)
    rollback_commit_sha = await project_generator.git_service.rollback_to_commit(
        commit_sha, author
    )
    await push_job_status_event(job, JobStatus.rollback_success)
    return rollback_commit_sha


async def handle_rollback_error(
    job: JobInfo,
    exc: Exception,
    commit_sha: str,
    error_status: JobStatus,
    log_traceback: bool = False,
) -> None:
    """Handle rollback job errors with appropriate logging and status updates.

    Args:
        job: The job information instance
        exc: The exception that occurred
        commit_sha: SHA of the commit being rolled back to
        error_status: The error status to set
        log_traceback: Whether to log the full traceback
    """
    log_method = structlogger.exception if log_traceback else structlogger.debug
    log_method(
        f"rollback_job.{error_status.value}",
        job_id=job.id,
        error=str(exc),
        commit_sha=commit_sha,
    )
    await push_job_status_event(job, error_status, message=str(exc))
    job_manager.mark_done(job, error=str(exc))


async def handle_rollback_validation_error(
    app: Sanic,
    project_generator: ProjectGenerator,
    job: JobInfo,
    exc: ValidationError,
    commit_sha: str,
) -> None:
    """Handle validation error in rollback job.

    Args:
        app: The Sanic application instance
        project_generator: Generator of the agent's project that was rolled back
        job: The job information instance
        exc: The exception that occurred
        commit_sha: SHA of the commit being rolled back to
    """
    # Import here to avoid circular dependency
    from rasa.builder.jobs import run_copilot_rollback_message_job

    log_levels = ["error"]
    if config.VALIDATION_FAIL_ON_WARNINGS:
        log_levels.append("warning")
    structlogger.debug(
        "copilot_rollback_job.validation_error",
        job_id=job.id,
        error=str(exc),
        validation_logs=exc.validation_logs,
        included_log_levels=log_levels,
    )
    error_message = exc.get_error_message_with_logs(log_levels=log_levels)
    # Push error event and start copilot analysis job
    # Create message content blocks with log content and available files
    log_content_block = LogContent(
        type="log", content=error_message, context="training_error"
    )
    # Send original error log
    training_error_log = TrainingErrorLog(logs=[log_content_block])

    await push_job_status_event(
        job, JobStatus.validation_error, payload=training_error_log.sse_data
    )

    copilot_rollback_message_job = job_manager.create_job(
        commit_sha=commit_sha, agent_id=job.agent_id
    )

    app.add_task(
        run_copilot_rollback_message_job(
            app,
            project_generator,
            copilot_rollback_message_job,
            "rollback_message_response",
            JobStatus.rollback_message,
            training_error_log=training_error_log,
        )
    )

    await push_job_status_event(
        job,
        JobStatus.done,
        payload={"copilot_rollback_message_job_id": copilot_rollback_message_job.id},
    )

    # After error mark job as done
    job_manager.mark_done(job, error=error_message)
