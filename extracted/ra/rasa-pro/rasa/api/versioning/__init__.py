"""Path-based version resolution for ``rasa.api`` components."""

from rasa.api.versioning.discover import (
    MAX_PUBLISHED_VERSIONS,
    ApiModuleRef,
    current_version,
    ensure_previous_adapter,
    installed_versions,
    load_adapt_previous,
    parse_api_module,
    previous_version,
)
from rasa.api.versioning.exceptions import (
    AmbiguousApiVersionError,
    ApiRegistryError,
    ApiVersionError,
    MissingApiAdapterError,
    UnknownApiVersionError,
)
from rasa.api.versioning.resolve import (
    ResolvedApiVersion,
    describe_api_class,
    prepare_instance,
    resolve_version,
)

__all__ = [
    "AmbiguousApiVersionError",
    "ApiModuleRef",
    "ApiRegistryError",
    "ApiVersionError",
    "MAX_PUBLISHED_VERSIONS",
    "MissingApiAdapterError",
    "ResolvedApiVersion",
    "UnknownApiVersionError",
    "current_version",
    "describe_api_class",
    "ensure_previous_adapter",
    "installed_versions",
    "load_adapt_previous",
    "parse_api_module",
    "prepare_instance",
    "previous_version",
    "resolve_version",
]
