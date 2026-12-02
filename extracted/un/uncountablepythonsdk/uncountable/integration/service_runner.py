from dataclasses import dataclass

from uncountable.integration.construct_client import construct_uncountable_client
from uncountable.integration.service import ServiceArguments, resolve_service
from uncountable.integration.telemetry import Logger, get_otel_tracer
from uncountable.types.job_definition_t import IntegrationService, ProfileMetadata


@dataclass(kw_only=True)
class ServiceToStart:
    profile_metadata: ProfileMetadata
    service: IntegrationService


def select_enabled_services(
    profiles: list[ProfileMetadata],
) -> list[ServiceToStart]:
    return [
        ServiceToStart(profile_metadata=profile_metadata, service=service)
        for profile_metadata in profiles
        for service in profile_metadata.services
        if service.enabled
    ]


def run_service(
    *, service: IntegrationService, profile_metadata: ProfileMetadata
) -> None:
    with get_otel_tracer().start_as_current_span(
        name=f"run_service: {service.id}"
    ) as span:
        logger = Logger(span)
        client = construct_uncountable_client(
            profile_meta=profile_metadata, logger=logger
        )
        service_instance = resolve_service(service, profile_metadata)
        service_instance.run(
            ServiceArguments(
                service_definition=service,
                profile_metadata=profile_metadata,
                client=client,
                logger=logger,
            )
        )
