from opentelemetry.trace import get_current_span

from uncountable.integration.construct_client import construct_uncountable_client
from uncountable.integration.scan_profiles import load_profiles
from uncountable.integration.telemetry import Logger
from uncountable.integration.webhook_entity import create_missing_webhook_entities
from uncountable.types import job_definition_t


def provision_webhook(*, job_id: str) -> str | None:
    logger = Logger(get_current_span())
    for profile_metadata in load_profiles():
        for job in profile_metadata.jobs:
            if (
                isinstance(job, job_definition_t.UncountableWebhookJobDefinition)
                and job.id == job_id
            ):
                create_missing_webhook_entities(
                    client=construct_uncountable_client(profile_metadata, logger),
                    profile_metadata=profile_metadata,
                    jobs=[job],
                )
                return profile_metadata.name
    return None
