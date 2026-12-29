import asyncio

import requests
from opentelemetry.trace import get_current_span

from uncountable.core.client import APIResponseError, SDKError
from uncountable.integration.construct_client import construct_uncountable_client
from uncountable.integration.secret_retrieval.basic_secret import SecretRetrievalError
from uncountable.integration.telemetry import Logger
from uncountable.integration.webhook_entity import create_missing_webhook_entities
from uncountable.types import job_definition_t

_BOOTSTRAP_SCOPE_NAME = "bootstrap_webhook_entities"
_BOOTSTRAP_TASK_NAME = "webhook-entity-bootstrap"
_BOOTSTRAP_READ_TIMEOUT_SECS = 30
_BACKGROUND_TASKS: set[asyncio.Task[None]] = set()


def _bootstrap_profile_webhook_entities(
    *,
    profile_metadata: job_definition_t.ProfileMetadata,
    jobs: list[job_definition_t.UncountableWebhookJobDefinition],
) -> None:
    logger = Logger(get_current_span())
    logger.bind(attributes={"profile.name": profile_metadata.name})
    with logger.push_scope(_BOOTSTRAP_SCOPE_NAME):
        try:
            created_job_ids = create_missing_webhook_entities(
                client=construct_uncountable_client(
                    profile_metadata,
                    logger,
                    read_attempt_timeout_secs=_BOOTSTRAP_READ_TIMEOUT_SECS,
                ),
                profile_metadata=profile_metadata,
                jobs=jobs,
            )
            logger.log_debug(
                f"bootstrapped {len(created_job_ids)} webhook entities for profile {profile_metadata.name}",
                attributes={
                    "profile.name": profile_metadata.name,
                    "webhook.created_job_ids": created_job_ids,
                },
            )
        except (
            APIResponseError,
            SDKError,
            SecretRetrievalError,
            requests.RequestException,
        ) as e:
            logger.log_exception(
                e,
                message=f"failed to bootstrap webhook entities for profile {profile_metadata.name}",
                attributes={"profile.name": profile_metadata.name},
            )


async def _bootstrap_webhook_entities(
    *,
    profiles: list[job_definition_t.ProfileMetadata],
) -> None:
    tasks = [
        asyncio.to_thread(
            _bootstrap_profile_webhook_entities,
            profile_metadata=profile_metadata,
            jobs=webhook_jobs,
        )
        for profile_metadata in profiles
        if len(
            webhook_jobs := [
                job
                for job in profile_metadata.jobs
                if isinstance(job, job_definition_t.UncountableWebhookJobDefinition)
            ]
        )
        > 0
    ]
    if len(tasks) > 0:
        await asyncio.gather(*tasks)


def start_webhook_entity_bootstrap(
    profiles: list[job_definition_t.ProfileMetadata],
) -> None:
    task = asyncio.create_task(
        _bootstrap_webhook_entities(profiles=profiles),
        name=_BOOTSTRAP_TASK_NAME,
    )
    _BACKGROUND_TASKS.add(task)
    task.add_done_callback(_BACKGROUND_TASKS.discard)
