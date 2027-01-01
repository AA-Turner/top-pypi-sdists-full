import asyncio
import subprocess
import tarfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import structlog
from sanic import Sanic

from rasa.builder import config
from rasa.builder.agent_id import set_assistant_id
from rasa.builder.commit_authors import StudioUser
from rasa.builder.constants import (
    MAX_ARCHIVE_FILE_SIZE,
    MAX_ARCHIVE_FILES,
    MAX_ARCHIVE_TOTAL_SIZE,
)
from rasa.builder.copilot.constants import (
    PROMPT_TO_BOT_KEY,
    PROMPT_TO_BOT_TEMPLATE_KEY,
)
from rasa.builder.copilot.copilot_templated_message_provider import (
    copilot_handler_default_responses,
    copilot_template_prompts,
    copilot_welcome_messages,
)
from rasa.builder.copilot.models import (
    CopilotTextContent,
    FileContent,
    InternalCopilotRequestChatMessage,
    LogContent,
    ResponseCategory,
    ResponseCompleteness,
    TrainingErrorLog,
)
from rasa.builder.copilot.thread_history import (
    persist_copilot_message_to_thread,
    persist_user_message_to_thread,
)
from rasa.builder.download import download_backup_from_url
from rasa.builder.exceptions import (
    InvalidFileContentError,
    LLMGenerationError,
    ProjectGenerationError,
    ValidationError,
)
from rasa.builder.git_service import (
    GitOperationInProgressError,
    SecretInCommitError,
)
from rasa.builder.github_clone import GitCloneError, clone_public_repo
from rasa.builder.job_helpers import (
    handle_rollback_error,
    handle_rollback_validation_error,
    perform_rollback,
    push_error_and_start_copilot_analysis,
    push_job_status_event,
    validate_project_for_generator,
)
from rasa.builder.job_manager import JobInfo, job_manager
from rasa.builder.models import (
    GitCommitInfo,
    JobStatus,
)
from rasa.builder.project_generator.project_generator import ProjectGenerator
from rasa.builder.project_info import ensure_first_used
from rasa.builder.telemetry.langfuse_integration.langfuse_compat import observe
from rasa.builder.telemetry.langfuse_integration.prompt_to_bot_langfuse_telemetry import (  # noqa: E501
    PromptToBotLangfuseTelemetry,
)
from rasa.cli.scaffold import ProjectTemplateName
from rasa.shared.project_structure import MANTLE_AGENT_FILE

structlogger = structlog.get_logger()


async def send_heartbeat(job: JobInfo, interval: int = 15) -> None:
    """Send a heartbeat event every `interval` seconds while running."""
    try:
        while True:
            await asyncio.sleep(interval)
            await push_job_status_event(job, JobStatus.heartbeat)
    except asyncio.CancelledError:
        structlogger.debug("send_heartbeat.cancelled", job_id=job.id)
        raise


@observe(
    capture_input=False,
    capture_output=False,
)
async def run_prompt_to_bot_job(
    app: Any,
    project_generator: ProjectGenerator,
    job: JobInfo,
    prompt: str,
    user_id: Optional[str] = None,
    assistant_id: Optional[str] = None,
) -> None:
    """Run the prompt-to-bot job in the background.

    Args:
        app: The Sanic application instance.
        project_generator: Generator of the agent's project the job operates on.
        job: The job information instance.
        prompt: The natural language prompt for bot generation.
        user_id: The user ID for the trace.
        assistant_id: The id Studio links events by, used as the new agent's id.
    """
    with PromptToBotLangfuseTelemetry.trace_attributes(user_id=user_id, job_id=job.id):
        await _run_prompt_to_bot_job(
            app, project_generator, job, prompt, user_id, assistant_id
        )


async def _run_prompt_to_bot_job(
    app: Any,
    project_generator: ProjectGenerator,
    job: JobInfo,
    prompt: str,
    user_id: Optional[str],
    assistant_id: Optional[str],
) -> None:
    """Run the prompt-to-bot job inside its Langfuse trace attributes."""
    PromptToBotLangfuseTelemetry.setup_prompt_to_bot_trace(
        prompt=prompt,
        user_id=user_id,
        job_id=job.id,
    )

    copilot_template_prompt_job = job_manager.create_job(agent_id=job.agent_id)
    heartbeat_task = asyncio.create_task(send_heartbeat(job))

    try:
        # 0. Persist initial user prompt
        app.add_task(
            run_copilot_template_prompt_job(
                app, copilot_template_prompt_job, custom_prompt=prompt
            )
        )
        await push_job_status_event(
            job,
            JobStatus.received,
            payload={"copilot_template_prompt_job_id": copilot_template_prompt_job.id},
        )

        # 1. Generating
        await push_job_status_event(job, JobStatus.generating)
        (
            attempts,
            commit_sha,
        ) = await project_generator.generate_project_with_retries(
            prompt,
            template=ProjectTemplateName.MANTLE,
            assistant_id=assistant_id,
        )
        bot_files = project_generator.get_bot_files()
        await push_job_status_event(job, JobStatus.generation_success)

        # Persist prompt to history after generation
        # This ensures the project directory and .rasa folder exist
        try:
            if prompt:
                await persist_user_message_to_thread(prompt)
        except Exception as persist_exc:
            # Don't fail the job if persistence fails, just log it
            structlogger.error(
                "prompt_to_bot_job.persist_prompt_failed",
                job_id=job.id,
                prompt=prompt,
                error=str(persist_exc),
            )

        # 2. Create copilot welcome message job
        copilot_welcome_job = job_manager.create_job(commit_sha, agent_id=job.agent_id)
        app.add_task(
            run_copilot_welcome_message_job(app, project_generator, copilot_welcome_job)
        )

        structlogger.info(
            "bot_builder_service.prompt_to_bot.success",
            files_generated=list(bot_files.keys()),
            copilot_welcome_job_id=copilot_welcome_job.id,
        )
        await push_job_status_event(
            job=job,
            status=JobStatus.done,
            payload={"copilot_welcome_job_id": copilot_welcome_job.id},
        )
        job_manager.mark_done(job)

        PromptToBotLangfuseTelemetry.update_prompt_to_bot_trace_output_success(
            bot_files=bot_files,
            attempts=attempts,
            max_attempts=config.PROJECT_GENERATION_MAX_RETRIES,
        )

    except ValidationError as exc:
        # Log levels to include in the error message
        log_levels = ["error"]
        if config.VALIDATION_FAIL_ON_WARNINGS:
            log_levels.append("warning")

        structlogger.debug(
            "prompt_to_bot_job.validation_error",
            job_id=job.id,
            error=str(exc),
            all_validation_logs=exc.validation_logs,
            included_log_levels=log_levels,
        )

        error_message = exc.get_error_message_with_logs(log_levels=log_levels)
        await push_job_status_event(
            job, JobStatus.validation_error, message=error_message
        )
        job_manager.mark_done(job, error=error_message)

        PromptToBotLangfuseTelemetry.update_prompt_to_bot_trace_output_failure(
            error=exc,
            attempts=config.PROJECT_GENERATION_MAX_RETRIES,
            max_attempts=config.PROJECT_GENERATION_MAX_RETRIES,
        )

    except (ProjectGenerationError, LLMGenerationError) as exc:
        structlogger.debug(
            "prompt_to_bot_job.generation_error", job_id=job.id, error=str(exc)
        )
        await push_job_status_event(job, JobStatus.generation_error, message=str(exc))
        job_manager.mark_done(job, error=str(exc))

        PromptToBotLangfuseTelemetry.update_prompt_to_bot_trace_output_failure(
            error=exc,
            attempts=config.PROJECT_GENERATION_MAX_RETRIES,
            max_attempts=config.PROJECT_GENERATION_MAX_RETRIES,
        )

    except Exception as exc:
        # Capture full traceback
        structlogger.exception(
            "prompt_to_bot_job.unexpected_error", job_id=job.id, error=str(exc)
        )
        await push_job_status_event(job, JobStatus.error, message=str(exc))
        job_manager.mark_done(job, error=str(exc))

        PromptToBotLangfuseTelemetry.update_prompt_to_bot_trace_output_failure(
            error=exc,
            attempts=config.PROJECT_GENERATION_MAX_RETRIES,
            max_attempts=config.PROJECT_GENERATION_MAX_RETRIES,
        )
    finally:
        heartbeat_task.cancel()
        try:
            await heartbeat_task
        except asyncio.CancelledError:
            pass
        except Exception as exc:
            structlogger.warning(
                "prompt_to_bot_job.heartbeat_task_failed",
                job_id=job.id,
                error=str(exc),
            )


async def run_template_to_bot_job(
    app: "Sanic",
    project_generator: ProjectGenerator,
    job: JobInfo,
    template_name: ProjectTemplateName,
    assistant_id: Optional[str] = None,
) -> None:
    """Run the template-to-bot job in the background.

    Args:
        app: The Sanic application instance.
        project_generator: Generator of the agent's project the job operates on.
        job: The job information instance.
        template_name: The name of the template to use for bot generation.
        assistant_id: The id Studio links events by, used as the new agent's id.
    """
    copilot_template_prompt_job = job_manager.create_job(agent_id=job.agent_id)
    await push_job_status_event(
        job,
        JobStatus.received,
        payload={"copilot_template_prompt_job_id": copilot_template_prompt_job.id},
    )

    try:
        app.add_task(
            run_copilot_template_prompt_job(
                app, copilot_template_prompt_job, template_name
            )
        )

        await push_job_status_event(job, JobStatus.generating)
        commit_sha = await project_generator.init_from_template(
            template_name, assistant_id=assistant_id
        )
        bot_files = project_generator.get_bot_files()
        await push_job_status_event(job, JobStatus.generation_success)

        # Persist template prompt to history after template initialization
        # This ensures the project directory and .rasa folder exist
        try:
            template_prompt = copilot_template_prompts().get(template_name.value)
            if template_prompt:
                await persist_user_message_to_thread(template_prompt)
        except Exception as persist_exc:
            # Don't fail the job if persistence fails, just log it
            structlogger.error(
                "template_to_bot_job.persist_template_prompt_failed",
                job_id=job.id,
                template=template_name.value,
                error=str(persist_exc),
            )

        copilot_welcome_job = job_manager.create_job(commit_sha, agent_id=job.agent_id)
        app.add_task(
            run_copilot_welcome_message_job(
                app, project_generator, copilot_welcome_job, template_name
            )
        )

        structlogger.info(
            "bot_builder_service.template_to_bot.success",
            files_generated=list(bot_files.keys()),
            copilot_template_prompt_job_id=copilot_template_prompt_job.id,
            copilot_welcome_job_id=copilot_welcome_job.id,
        )
        await push_job_status_event(
            job=job,
            status=JobStatus.done,
            payload={"copilot_welcome_job_id": copilot_welcome_job.id},
        )
        job_manager.mark_done(job)

    except ValidationError as exc:
        # Log levels to include in the error message
        log_levels = ["error"]
        if config.VALIDATION_FAIL_ON_WARNINGS:
            log_levels.append("warning")

        structlogger.debug(
            "template_to_bot_job.validation_error",
            job_id=job.id,
            error=str(exc),
            all_validation_logs=exc.validation_logs,
            included_log_levels=log_levels,
        )
        error_message = exc.get_error_message_with_logs(log_levels=log_levels)
        await push_job_status_event(
            job, JobStatus.validation_error, message=error_message
        )
        job_manager.mark_done(job, error=error_message)

    except ProjectGenerationError as exc:
        structlogger.debug(
            "template_to_bot_job.generation_error",
            job_id=job.id,
            error=str(exc),
        )
        await push_job_status_event(job, JobStatus.generation_error, message=str(exc))
        job_manager.mark_done(job, error=str(exc))

    except Exception as exc:
        # Capture full traceback
        structlogger.exception(
            "template_to_bot_job.unexpected_error",
            job_id=job.id,
            error=str(exc),
        )
        await push_job_status_event(job, JobStatus.error, message=str(exc))
        job_manager.mark_done(job, error=str(exc))


async def run_github_to_bot_job(
    app: "Sanic",
    project_generator: ProjectGenerator,
    job: JobInfo,
    repo_url: str,
    branch: Optional[str] = None,
) -> None:
    """Run the github-to-bot job: clone a public GitHub repository and validate.

    This job clones a public GitHub repository into the agent's project folder
    and validates the cloned project files.

    Args:
        app: The Sanic application instance.
        project_generator: Generator of the agent's project the job operates on.
        job: The job information instance.
        repo_url: HTTPS URL of the public GitHub repository.
        branch: Branch to checkout (defaults to default branch).
    """
    heartbeat_task = asyncio.create_task(send_heartbeat(job))

    try:
        await push_job_status_event(job, JobStatus.received)

        structlogger.info(
            "github_to_bot_job.starting",
            job_id=job.id,
            repo_url=repo_url,
            branch=branch,
        )

        # 1. Cleanup the project folder (like template-to-bot)
        project_generator.cleanup()

        # 2. Cloning
        await push_job_status_event(job, JobStatus.cloning)

        target_path = project_generator.project_folder

        # Clone the repository
        await clone_public_repo(
            repo_url=repo_url,
            target_path=target_path,
            branch=branch,
        )

        # Ensure project info is set up (similar to template-to-bot)
        ensure_first_used(project_generator.project_folder)

        await push_job_status_event(job, JobStatus.clone_success)

        # 3. Initialize git service for the cloned repo
        # For cloned repos, init_repo() returns early since .git exists,
        # but we still need to ensure builder directories are in .gitignore
        project_generator.git_service.init_repo()
        project_generator.git_service.ensure_builder_gitignore_entries()
        commit_sha = await project_generator.git_service.get_current_commit_sha()

        # 4. Validating
        await push_job_status_event(job, JobStatus.validating)
        await asyncio.to_thread(validate_project_for_generator, project_generator)
        await push_job_status_event(job, JobStatus.validation_success)

        # 5. Create copilot welcome message job
        copilot_welcome_job = job_manager.create_job(commit_sha, agent_id=job.agent_id)
        app.add_task(
            run_copilot_welcome_message_job(app, project_generator, copilot_welcome_job)
        )

        bot_files = project_generator.get_bot_files()
        structlogger.info(
            "github_to_bot_job.success",
            job_id=job.id,
            files_loaded=list(bot_files.keys()),
            commit_sha=commit_sha,
            copilot_welcome_job_id=copilot_welcome_job.id,
        )

        await push_job_status_event(
            job=job,
            status=JobStatus.done,
            payload={"copilot_welcome_job_id": copilot_welcome_job.id},
        )
        job_manager.mark_done(job)

    except GitCloneError as exc:
        error_message = str(exc)
        structlogger.error(
            "github_to_bot_job.clone_error",
            job_id=job.id,
            error=error_message,
        )
        await push_job_status_event(job, JobStatus.clone_error, message=error_message)
        job_manager.mark_done(job, error=error_message)

    except ValidationError as exc:
        log_levels = ["error"]
        if config.VALIDATION_FAIL_ON_WARNINGS:
            log_levels.append("warning")

        structlogger.debug(
            "github_to_bot_job.validation_error",
            job_id=job.id,
            error=str(exc),
            all_validation_logs=exc.validation_logs,
            included_log_levels=log_levels,
        )
        error_message = exc.get_error_message_with_logs(log_levels=log_levels)
        await push_job_status_event(
            job, JobStatus.validation_error, message=error_message
        )
        job_manager.mark_done(job, error=error_message)

    except Exception as exc:
        error_message = str(exc)
        structlogger.exception(
            "github_to_bot_job.unexpected_error",
            job_id=job.id,
            error=error_message,
        )
        await push_job_status_event(job, JobStatus.error, message=error_message)
        job_manager.mark_done(job, error=error_message)

    finally:
        # Cancel the heartbeat task - no need to await, the event loop
        # will clean it up. Awaiting could inadvertently suppress an outer
        # cancellation, which SonarQube warns against.
        if not heartbeat_task.done():
            heartbeat_task.cancel()


async def run_replace_all_files_job(
    app: "Sanic",
    project_generator: ProjectGenerator,
    job: JobInfo,
    bot_files: Dict[str, Any],
    commit_info: GitCommitInfo,
    assistant_id: Optional[str] = None,
) -> None:
    """Run the replace-all-files job in the background.

    This replaces all bot files with the provided files and deletes any files
    not included in the request (excluding models/, builds/ and the builder's
    kept folders, such as .rasa/ and eval/results/).

    Args:
        app: The Sanic application instance.
        project_generator: Generator of the agent's project the job operates on.
        job: The job information instance.
        bot_files: Dictionary of file names to content for replacement.
        commit_info: Optional arguments for the commit
        assistant_id: The id Studio links events by, written as the agent's id.
    """
    await push_job_status_event(job, JobStatus.received)

    commit_sha: Optional[str] = None
    try:
        bot_files, replaced_agent_id = _use_assistant_id_as_agent_id(
            bot_files, assistant_id
        )
        commit_sha = await project_generator.replace_all_bot_files(
            bot_files, commit_info
        )
        await push_job_status_event(
            job,
            JobStatus.validating,
            payload=(
                {"replaced_agent_id": replaced_agent_id} if replaced_agent_id else None
            ),
        )
        await asyncio.to_thread(validate_project_for_generator, project_generator)
        await push_job_status_event(job, JobStatus.validation_success)

        # Send final done event with copilot training success response job ID
        copilot_training_success_job = job_manager.create_job(
            commit_sha=commit_sha, agent_id=job.agent_id
        )
        app.add_task(
            run_copilot_training_success_job(
                app, project_generator, copilot_training_success_job
            )
        )

        await push_job_status_event(
            job=job,
            status=JobStatus.done,
            payload={
                "copilot_training_success_job_id": copilot_training_success_job.id
            },
        )
        job_manager.mark_done(job)

    except GitOperationInProgressError as exc:
        error_message = str(exc)
        structlogger.debug(
            "replace_all_files_job.operation_in_progress",
            job_id=job.id,
            error=error_message,
        )
        await push_job_status_event(job, JobStatus.error, message=error_message)
        job_manager.mark_done(job, error=error_message)

    except SecretInCommitError as exc:
        # The files stay on disk uncommitted; the message says how to fix them.
        error_message = str(exc)
        structlogger.info(
            "replace_all_files_job.secret_in_commit",
            job_id=job.id,
            file_paths=sorted({finding.file_path for finding in exc.findings}),
        )
        await push_job_status_event(job, JobStatus.error, message=error_message)
        job_manager.mark_done(job, error=error_message)

    except InvalidFileContentError as exc:
        error_message = str(exc)
        structlogger.debug(
            "replace_all_files_job.invalid_file_content",
            job_id=job.id,
            error=error_message,
        )
        await push_job_status_event(job, JobStatus.error, message=error_message)
        job_manager.mark_done(job, error=error_message)

    except ValidationError as exc:
        log_levels = ["error"]
        if config.VALIDATION_FAIL_ON_WARNINGS:
            log_levels.append("warning")
        structlogger.debug(
            "replace_all_files_job.validation_error",
            job_id=job.id,
            error=str(exc),
            validation_logs=exc.validation_logs,
            included_log_levels=log_levels,
        )
        error_message = exc.get_error_message_with_logs(log_levels=log_levels)
        # Push error event and start copilot analysis job
        await push_error_and_start_copilot_analysis(
            app,
            project_generator,
            job,
            JobStatus.validation_error,
            error_message,
            bot_files,
            commit_sha,
        )

        # After error mark job as done
        job_manager.mark_done(job, error=error_message)

    except Exception as exc:
        # Capture full traceback for anything truly unexpected
        error_message = str(exc)
        structlogger.exception(
            "replace_all_files_job.unexpected_error",
            job_id=job.id,
            error=error_message,
        )

        # Push error event and start copilot analysis job
        await push_error_and_start_copilot_analysis(
            app,
            project_generator,
            job,
            JobStatus.error,
            error_message,
            bot_files,
            commit_sha,
        )

        # After error mark job as done
        job_manager.mark_done(job, error=str(exc))


def _use_assistant_id_as_agent_id(
    bot_files: Dict[str, Any], assistant_id: Optional[str]
) -> Tuple[Dict[str, Any], Optional[str]]:
    """Set `agent.id` in the request's `agent.yml` to `assistant_id`.

    Writing it before the commit keeps it out of the working tree, where
    training would otherwise generate one and leave main with changes.

    Returns:
        The files to write, and the id that was replaced, if `agent.yml` had a
        different one.
    """
    agent_yml = bot_files.get(MANTLE_AGENT_FILE)
    if assistant_id is None or not isinstance(agent_yml, str):
        return bot_files, None
    updated, replaced_id = set_assistant_id(assistant_id, agent_yml)
    return {**bot_files, MANTLE_AGENT_FILE: updated}, replaced_id


async def run_copilot_training_error_analysis_job(
    app: "Sanic",
    project_generator: ProjectGenerator,
    job: JobInfo,
    training_error_message: str,
    bot_files: Dict[str, Any],
    originating_job_id: Optional[str] = None,
) -> None:
    """Run copilot training error analysis job.

    Args:
        app: The Sanic application instance.
        project_generator: Generator of the agent's project that failed.
        job: The analysis job itself.
        training_error_message: The training error log to analyze.
        bot_files: The bot files to include in the analysis.
        originating_job_id: Id of the job whose failure triggered this analysis.
            Recorded on the Copilot v2 analysis trace so a run can be joined
            back to its cause; optional, since not every caller has one.
    """
    await push_job_status_event(job, JobStatus.received)

    try:
        # Create message content blocks with log content and available files
        log_content_block = LogContent(
            type="log", content=training_error_message, context="training_error"
        )
        file_content_blocks = [
            FileContent(
                type="file",
                file_path=file_path,
                # we here omit the case where file_content is None (binary file)
                # to comply with the FileContent model schema
                file_content=file_content or "",
            )
            for file_path, file_content in bot_files.items()
        ]
        internal_request_message = InternalCopilotRequestChatMessage(
            role="internal_copilot_request",
            content=[log_content_block, *file_content_blocks],
            response_category=ResponseCategory.TRAINING_ERROR_LOG_ANALYSIS,
        )

        commit_info = None
        if job.commit_sha:
            # Get commit info
            commit_info = await project_generator.git_service.get_commit_info(
                job.commit_sha
            )

            commit_info["training_success"] = False

            # Send commit
            await push_job_status_event(
                job,
                JobStatus.copilot_analyzing,
                payload={
                    "response_category": ResponseCategory.COMMIT.value,
                    "commit": commit_info,
                    "completeness": ResponseCompleteness.COMPLETE.value,
                },
            )

        # Send original error log as part of copilot_analyzing stream
        training_error_log = TrainingErrorLog(logs=[log_content_block])
        await push_job_status_event(
            job, JobStatus.copilot_analyzing, payload=training_error_log.sse_data
        )

        from rasa.builder.copilot.pydantic_ai import training_error_analysis
        from rasa.builder.telemetry.langfuse_integration.copilot_v2_analysis_langfuse_telemetry import (  # noqa: E501
            CopilotV2AnalysisTrace,
        )

        # Root Langfuse trace for the analysis. Opened here, around the whole
        # drain, rather than inside the stream: a cancelled job unwinds the
        # consumer without closing the generator, so a context manager inside it
        # would leak the span on the commonest failure path.
        analysis_trace = CopilotV2AnalysisTrace(
            request_message=internal_request_message,
            job_id=job.id,
            commit_sha=job.commit_sha,
            originating_job_id=originating_job_id,
            project_id=config.HELLO_RASA_PROJECT_ID,
        )
        with analysis_trace.observe():
            analysis_stream = training_error_analysis.stream_training_error_analysis(
                internal_request_message,
                project_path=str(project_generator.project_folder),
            )
            analysis_text_parts: List[str] = []
            async for analysis_token in analysis_stream:
                await push_job_status_event(
                    job,
                    JobStatus.copilot_analyzing,
                    payload=analysis_token.sse_data,
                )
                analysis_trace.record_output(analysis_token)
                if isinstance(analysis_token, CopilotTextContent):
                    analysis_text_parts.append(analysis_token.content)
        analysis_text = "".join(analysis_text_parts)

        # Persist the training error analysis to the copilot thread
        await persist_copilot_message_to_thread(
            analysis_text,
            response_category=ResponseCategory.TRAINING_ERROR_LOG_ANALYSIS,
        )

        # Send success status
        await push_job_status_event(job, JobStatus.copilot_analysis_success)

        await push_job_status_event(job, JobStatus.done)
        job_manager.mark_done(job)

    except Exception as exc:
        structlogger.exception(
            "copilot_training_error_analysis_job.error",
            job_id=job.id,
            error=str(exc),
        )
        await push_job_status_event(
            job, JobStatus.copilot_analysis_error, message=str(exc)
        )
        job_manager.mark_done(job, error=str(exc))


async def run_copilot_welcome_message_job(
    app: "Sanic",
    project_generator: ProjectGenerator,
    job: JobInfo,
    template_name: Optional[ProjectTemplateName] = None,
) -> None:
    """Run the welcome message job in the background.

    This job sends a welcome message to the user after successful bot creation.
    For template-based bots, it sends a predefined message.
    For prompt-based bots, it can be extended to stream generated messages.

    Args:
        app: The Sanic application instance.
        project_generator: Generator of the agent's project the job operates on.
        job: The job information instance.
        template_name: The template name for template-based bots, None for prompt-based.
    """
    try:
        # Load welcome messages from YAML
        welcome_messages = copilot_welcome_messages()

        # Get the appropriate welcome message
        if template_name:
            welcome_message = welcome_messages.get(
                template_name.value,
                welcome_messages.get(PROMPT_TO_BOT_KEY),
            )
        else:
            welcome_message = await project_generator.generate_welcome_message(
                default_welcome_message=welcome_messages.get(PROMPT_TO_BOT_KEY),
                template_welcome_message=welcome_messages.get(
                    PROMPT_TO_BOT_TEMPLATE_KEY
                ),
            )

        commit_info = None
        if job.commit_sha:
            # Get commit info
            commit_info = await project_generator.git_service.get_commit_info(
                job.commit_sha
            )

            commit_info["training_success"] = True

            # Send commit
            await push_job_status_event(
                job,
                JobStatus.copilot_welcome_message,
                payload={
                    "response_category": ResponseCategory.COMMIT.value,
                    "commit": commit_info,
                    "completeness": ResponseCompleteness.COMPLETE.value,
                },
            )

        # Send the welcome message as a single event
        await push_job_status_event(
            job,
            JobStatus.copilot_welcome_message,
            payload={
                "content": welcome_message,
                "response_category": ResponseCategory.COPILOT.value,
                "completeness": ResponseCompleteness.COMPLETE.value,
            },
        )

        # Persist the welcome message to conversation history
        await persist_copilot_message_to_thread(welcome_message)

        # Mark job as done
        await push_job_status_event(job, JobStatus.done)
        job_manager.mark_done(job)

        structlogger.info(
            "copilot_welcome_message_job.success",
            job_id=job.id,
            template=template_name.value if template_name else PROMPT_TO_BOT_KEY,
        )

    except Exception as exc:
        structlogger.exception(
            "welcome_message_job.error",
            job_id=job.id,
            error=str(exc),
        )
        await push_job_status_event(job, JobStatus.error, message=str(exc))
        job_manager.mark_done(job, error=str(exc))


async def run_copilot_training_success_job(
    app: "Sanic",
    project_generator: ProjectGenerator,
    job: JobInfo,
) -> None:
    """Run the training success job in the background.

    This job sends a training success message to the user after successful bot training.

    Args:
        app: The Sanic application instance.
        project_generator: Generator of the agent's project the job operates on.
        job: The job information instance.
    """
    try:
        # Load copilot default messages from YAML
        internal_messages = copilot_handler_default_responses()

        # Get the appropriate training success message
        training_success_message = internal_messages.get("training_success_response")

        commit_info = None
        if job.commit_sha:
            # Get commit info
            commit_info = await project_generator.git_service.get_commit_info(
                job.commit_sha
            )

            # Add training success
            commit_info["training_success"] = True

            # Send commit
            await push_job_status_event(
                job,
                JobStatus.train_success_message,
                payload={
                    "response_category": ResponseCategory.COMMIT.value,
                    "commit": commit_info,
                    "completeness": ResponseCompleteness.COMPLETE.value,
                },
            )

        # Send the training success message
        await push_job_status_event(
            job,
            JobStatus.train_success_message,
            payload={
                "content": training_success_message,
                "response_category": ResponseCategory.COPILOT.value,
                "completeness": ResponseCompleteness.COMPLETE.value,
            },
        )

        await persist_copilot_message_to_thread(training_success_message)

        # Mark job as done
        await push_job_status_event(job, JobStatus.done)
        job_manager.mark_done(job)

        structlogger.info(
            "copilot_training_success_job.success",
            job_id=job.id,
        )

    except Exception as exc:
        structlogger.exception(
            "copilot_training_success_job.error",
            job_id=job.id,
            error=str(exc),
        )
        await push_job_status_event(job, JobStatus.error, message=str(exc))
        job_manager.mark_done(job, error=str(exc))


async def run_copilot_rollback_message_job(
    app: "Sanic",
    project_generator: ProjectGenerator,
    job: JobInfo,
    internal_message_key: str,
    status: JobStatus,
    training_error_log: Optional[TrainingErrorLog] = None,
) -> None:
    """Run the rollback message job in the background.

    This job sends a rollback message to the user after rollback.

    Args:
        app: The Sanic application instance.
        project_generator: Generator of the agent's project the job operates on.
        job: The job information instance.
        internal_message_key: The key of the internal message to send.
        status: The status of the job.
        training_error_log: Optional training error log to include in the message.

    Returns:
        None
    """
    try:
        # Load copilot default messages from YAML
        internal_messages = copilot_handler_default_responses()

        # Get the appropriate rollback message
        rollback_message = internal_messages.get(internal_message_key)

        commit_info = None
        if job.commit_sha:
            # Get commit info
            commit_info = await project_generator.git_service.get_commit_info(
                job.commit_sha
            )

            if training_error_log:
                # Send error log
                await push_job_status_event(
                    job, status, payload=training_error_log.sse_data
                )

                commit_info["training_success"] = False

            else:
                commit_info["training_success"] = True

            # Send commit
            await push_job_status_event(
                job,
                status,
                payload={
                    "response_category": ResponseCategory.COMMIT.value,
                    "commit": commit_info,
                    "completeness": ResponseCompleteness.COMPLETE.value,
                },
            )

        # Send the message
        await push_job_status_event(
            job,
            status,
            payload={
                "content": rollback_message,
                "response_category": ResponseCategory.COPILOT.value,
                "completeness": ResponseCompleteness.COMPLETE.value,
            },
        )

        await persist_copilot_message_to_thread(rollback_message)

        # Mark job as done
        await push_job_status_event(job, JobStatus.done)
        job_manager.mark_done(job)

        structlogger.info(
            "copilot_go_back_in_time_success_job.success",
            job_id=job.id,
        )

    except Exception as exc:
        structlogger.exception(
            "copilot_go_back_in_time_success_job.error",
            job_id=job.id,
            error=str(exc),
        )
        await push_job_status_event(job, JobStatus.error, message=str(exc))
        job_manager.mark_done(job, error=str(exc))


async def run_rollback_job(
    app: "Sanic",
    project_generator: ProjectGenerator,
    job: JobInfo,
    commit_sha: str,
    author: Optional[StudioUser] = None,
) -> None:
    """Run rollback job following existing patterns.

    Args:
        app: The Sanic application instance.
        project_generator: Generator of the agent's project the job operates on.
        job: The job information instance.
        commit_sha: SHA of the commit to rollback to.
        author: The Studio user who asked for the rollback, if Studio said.
    """
    await push_job_status_event(job, JobStatus.received)

    try:
        # 1. Rolling back
        rollback_commit_sha = await perform_rollback(
            project_generator, job, commit_sha, author
        )

        structlogger.info(
            "bot_builder_service.rollback.success", commit_sha=rollback_commit_sha
        )
        # 2. Validating (ok if fails)
        await push_job_status_event(job, JobStatus.validating)
        await asyncio.to_thread(validate_project_for_generator, project_generator)
        await push_job_status_event(job, JobStatus.validation_success)
        structlogger.info(
            "bot_builder_service.rollback.validation_success",
            commit_sha=rollback_commit_sha,
        )

        # 3. Send rollback message
        copilot_rollback_message_job = job_manager.create_job(
            commit_sha=rollback_commit_sha, agent_id=job.agent_id
        )
        app.add_task(
            run_copilot_rollback_message_job(
                app,
                project_generator,
                copilot_rollback_message_job,
                "rollback_message_response",
                JobStatus.rollback_message,
            )
        )

        # 4. Done
        await push_job_status_event(
            job,
            JobStatus.done,
            payload={
                "copilot_rollback_message_job_id": copilot_rollback_message_job.id
            },
        )
        job_manager.mark_done(job)

    except GitOperationInProgressError as exc:
        await handle_rollback_error(job, exc, commit_sha, JobStatus.error)
    except subprocess.CalledProcessError as exc:
        await handle_rollback_error(job, exc, commit_sha, JobStatus.rollback_error)
    except ValidationError as exc:
        await handle_rollback_validation_error(
            app, project_generator, job, exc, rollback_commit_sha
        )
    except Exception as exc:
        await handle_rollback_error(
            job, exc, commit_sha, JobStatus.error, log_traceback=True
        )


async def run_copilot_template_prompt_job(
    _app: "Sanic",
    job: JobInfo,
    template_name: Optional[ProjectTemplateName] = None,
    custom_prompt: Optional[str] = None,
) -> None:
    """Run the template prompt job in the background.

    This job sends the template prompt as a user message to the frontend
    at the start of a template-based bot creation. The message is persisted
    to history separately after template initialization.

    Args:
        _app: The Sanic application instance (unused, kept for caller API compat).
        job: The job information instance.
        template_name: Optional template name to get the prompt for.
        custom_prompt: Optional custom prompt by user.
    """
    try:
        template_prompts = copilot_template_prompts()
        prompt = custom_prompt or (
            template_prompts.get(template_name.value) if template_name else None
        )

        if not prompt:
            structlogger.warning(
                "copilot_template_prompt_job.no_prompt_found",
                job_id=job.id,
                template=template_name.value if template_name else None,
                custom_prompt=custom_prompt if custom_prompt else None,
            )
            await push_job_status_event(job, JobStatus.done)
            job_manager.mark_done(job)
            return

        await push_job_status_event(
            job,
            JobStatus.copilot_template_prompt,
            payload={
                "content": prompt,
                "completeness": ResponseCompleteness.COMPLETE.value,
            },
        )

        await push_job_status_event(job, JobStatus.done)
        job_manager.mark_done(job)

        structlogger.info(
            "copilot_template_prompt_job.success",
            job_id=job.id,
            template_name=template_name.value if template_name else None,
            custom_prompt=custom_prompt if custom_prompt else None,
            prompt=prompt,
        )

    except Exception as exc:
        structlogger.exception(
            "copilot_template_prompt_job.error",
            job_id=job.id,
            error=str(exc),
        )
        await push_job_status_event(job, JobStatus.error, message=str(exc))
        job_manager.mark_done(job, error=str(exc))


def _safe_tar_members(
    tar: tarfile.TarFile, destination_directory: Path
) -> List[tarfile.TarInfo]:
    """Get safe members for extraction to prevent path traversal and resource attacks.

    Args:
        tar: Open tar file handle
        destination_directory: Directory to which files will be extracted

    Returns:
        List of members that are safe to extract within destination_directory

    Raises:
        ProjectGenerationError: If archive violates security constraints
    """
    base_path = destination_directory.resolve()
    safe_members = []
    total_size = 0
    file_count = 0

    for member in tar.getmembers():
        name = member.name

        # Check file count limit
        file_count += 1
        if file_count > MAX_ARCHIVE_FILES:
            raise ProjectGenerationError(
                f"Archive contains too many files (>{MAX_ARCHIVE_FILES}).", attempts=1
            )

        # Skip empty names and absolute paths
        if not name or name.startswith("/") or name.startswith("\\"):
            continue

        # Disallow symlinks and hardlinks
        if member.issym() or member.islnk():
            continue

        # Check individual file size limit
        if member.size > MAX_ARCHIVE_FILE_SIZE:
            raise ProjectGenerationError(
                f"Archive contains file '{name}' that is too large "
                f"({member.size} bytes > {MAX_ARCHIVE_FILE_SIZE} bytes).",
                attempts=1,
            )

        # Check total size limit
        total_size += member.size
        if total_size > MAX_ARCHIVE_TOTAL_SIZE:
            raise ProjectGenerationError(
                "Archive total size too large "
                f"({total_size} bytes > {MAX_ARCHIVE_TOTAL_SIZE} bytes).",
                attempts=1,
            )

        # Compute the final path and ensure it's within base_path
        target_path = (base_path / name).resolve()
        try:
            target_path.relative_to(base_path)
        except ValueError:
            # Member would escape the destination directory
            continue

        safe_members.append(member)

    return safe_members


async def run_backup_to_bot_job(
    app: "Sanic",
    project_generator: ProjectGenerator,
    job: JobInfo,
    presigned_url: str,
) -> None:
    """Run the backup-to-bot job in the background.

    Args:
        app: The Sanic application instance.
        project_generator: Generator of the agent's project the job operates on.
        job: The job information instance.
        presigned_url: Presigned URL to download tar.gz backup data.
    """
    await push_job_status_event(job, JobStatus.received)

    temp_file_path = None
    try:
        # 1) Download and extract backup
        await push_job_status_event(job, JobStatus.generating)
        temp_file_path = await download_backup_from_url(presigned_url)

        # Clear existing project files, keeping the builder's kept folders and
        # __pycache__
        project_path = Path(project_generator.project_folder)
        project_generator.cleanup(
            skip_files=[*config.BUILDER_KEPT_FOLDERS, "__pycache__"]
        )

        # Extract the backup archive
        with tarfile.open(temp_file_path, "r:gz") as tar:
            safe_members = _safe_tar_members(tar, project_path)
            tar.extractall(path=project_path, members=safe_members)  # nosec B202:tarfile_unsafe_members

        await push_job_status_event(job, JobStatus.generation_success)

        # Ensure Git is initialized
        project_generator.migrate_git_repository_if_needed()
        # `cleanup` removed `.gitignore` and the archive does not carry it, while
        # `.git` came back, so nothing else restores the ignore rules. Take the
        # committed file first to keep its own lines.
        project_generator.git_service.restore_tracked_gitignore()
        project_generator.git_service.commit_builder_gitignore_entries()
        project_generator.git_service.untrack_eval_results()
        commit_sha = await project_generator.git_service.get_current_commit_sha()

        structlogger.info(
            "bot_builder_service.backup_to_bot.success",
            commit_sha=commit_sha,
        )
        await push_job_status_event(job, JobStatus.done)
        job_manager.mark_done(job)

    except tarfile.ReadError as exc:
        raise ProjectGenerationError(
            f"Failed to extract backup archive: {exc}. "
            f"Please ensure the backup file is a valid tar.gz archive.",
            attempts=1,
        )
    except ValidationError as exc:
        log_levels = ["error"]
        if config.VALIDATION_FAIL_ON_WARNINGS:
            log_levels.append("warning")

        structlogger.debug(
            "backup_to_bot_job.validation_error",
            job_id=job.id,
            error=str(exc),
            all_validation_logs=exc.validation_logs,
            included_log_levels=log_levels,
        )
        error_message = exc.get_error_message_with_logs(log_levels=log_levels)
        await push_job_status_event(
            job, JobStatus.validation_error, message=error_message
        )
        job_manager.mark_done(job, error=error_message)

    except ProjectGenerationError as exc:
        structlogger.debug(
            "backup_to_bot_job.generation_error", job_id=job.id, error=str(exc)
        )
        await push_job_status_event(job, JobStatus.generation_error, message=str(exc))
        job_manager.mark_done(job, error=str(exc))

    except Exception as exc:
        structlogger.exception(
            "backup_to_bot_job.unexpected_error", job_id=job.id, error=str(exc)
        )
        await push_job_status_event(job, JobStatus.error, message=str(exc))
        job_manager.mark_done(job, error=str(exc))
    finally:
        # Always clean up temp file
        if temp_file_path:
            try:
                Path(temp_file_path).unlink(missing_ok=True)
            except Exception:
                pass
