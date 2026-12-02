import threading

from opentelemetry.trace import get_current_span

from uncountable.integration.construct_client import construct_uncountable_client
from uncountable.integration.telemetry import Logger
from uncountable.integration.webhook_entity import create_missing_webhook_entities
from uncountable.types import job_definition_t

_BOOTSTRAP_SCOPE_NAME = "bootstrap_webhook_entities"
_BOOTSTRAP_THREAD_NAME = "webhook-entity-bootstrap"


def _bootstrap_profile_webhook_entities(
    *,
    profile_metadata: job_definition_t.ProfileMetadata,
    jobs: list[job_definition_t.UncountableWebhookJobDefinition],
    logger: Logger,
) -> None:
    created_job_ids = create_missing_webhook_entities(
        client=construct_uncountable_client(profile_metadata, logger),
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


def _bootstrap_webhook_entities(
    profiles: list[job_definition_t.ProfileMetadata],
) -> None:
    logger = Logger(get_current_span())
    with logger.push_scope(_BOOTSTRAP_SCOPE_NAME):
        for profile_metadata in profiles:
            webhook_jobs = [
                job
                for job in profile_metadata.jobs
                if isinstance(job, job_definition_t.UncountableWebhookJobDefinition)
            ]
            if len(webhook_jobs) == 0:
                continue
            try:
                _bootstrap_profile_webhook_entities(
                    profile_metadata=profile_metadata, jobs=webhook_jobs, logger=logger
                )
            except Exception as e:
                logger.log_exception(
                    e,
                    message=f"failed to bootstrap webhook entities for profile {profile_metadata.name}",
                    attributes={"profile.name": profile_metadata.name},
                )


def start_webhook_entity_bootstrap(
    profiles: list[job_definition_t.ProfileMetadata],
) -> None:
    threading.Thread(
        target=_bootstrap_webhook_entities,
        args=(profiles,),
        name=_BOOTSTRAP_THREAD_NAME,
        daemon=True,
    ).start()
