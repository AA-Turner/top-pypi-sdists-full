import importlib
import inspect
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass

from uncountable.core.client import Client
from uncountable.integration.telemetry import Logger
from uncountable.types.job_definition_t import (
    IntegrationService,
    ProfileMetadata,
)

__all__ = [
    "Service",
    "ServiceArguments",
    "register_service",
    "resolve_service",
    "resolve_service_class",
]


@dataclass(kw_only=True)
class ServiceArguments:
    service_definition: IntegrationService
    profile_metadata: ProfileMetadata
    client: Client
    logger: Logger


class Service(ABC):
    _unc_service_registered: bool = False

    @abstractmethod
    def run(self, args: ServiceArguments) -> None: ...


def register_service[ST](cls: ST) -> ST:
    if not (isinstance(cls, type) and issubclass(cls, Service)):
        raise TypeError(
            f"@register_service can only be applied to Service subclasses, got {cls}"
        )
    cls._unc_service_registered = True
    return cls


def resolve_service_class(
    service: IntegrationService, profile_metadata: ProfileMetadata
) -> type[Service]:
    service_module_path = ".".join([
        os.environ["UNC_PROFILES_MODULE"],
        profile_metadata.name,
        service.import_path,
    ])
    service_module = importlib.import_module(service_module_path)
    found_services: list[type[Service]] = []
    for _, service_class in inspect.getmembers(service_module, inspect.isclass):
        if (
            service_class.__module__ == service_module.__name__
            and getattr(service_class, "_unc_service_registered", False)
            and issubclass(service_class, Service)
        ):
            found_services.append(service_class)
    assert len(found_services) == 1, (
        f"expected exactly one registered service class in {service.import_path}, found {len(found_services)}"
    )
    return found_services[0]


def resolve_service(
    service: IntegrationService, profile_metadata: ProfileMetadata
) -> Service:
    service_class = resolve_service_class(service, profile_metadata)
    return service_class()
