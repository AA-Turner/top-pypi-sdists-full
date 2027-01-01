import re
from collections.abc import Iterable, Mapping
from typing import Any

import dagster as dg

RUNTIME_REQUIREMENTS_METADATA_KEY = "segmentstream/runtime_requirements"

_CONNECTION_KEY = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
_SECRET_NAME = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
MAXIMUM_CAPABILITIES = 64


def runtime_requirements(
    *,
    connections: Iterable[str] = (),
    secrets: Iterable[str] = (),
) -> Mapping[str, dg.MetadataValue]:
    """Declare the credential capabilities required while materializing an asset.

    ``secrets`` (workspace secrets for ``get_secret``) is deprecated and works until 2027-01-19;
    declare a connection instead.
    """
    # @legacy pipeline.get-secret: `secrets`

    connection_keys = _validated_values(
        connections,
        pattern=_CONNECTION_KEY,
        description="connection key",
    )
    secret_names = _validated_values(
        secrets,
        pattern=_SECRET_NAME,
        description="secret name",
    )
    if len(connection_keys) + len(secret_names) > MAXIMUM_CAPABILITIES:
        raise ValueError(
            f"An asset may require at most {MAXIMUM_CAPABILITIES} runtime credential capabilities."
        )
    return {
        RUNTIME_REQUIREMENTS_METADATA_KEY: dg.MetadataValue.json(
            {
                "connections": list(connection_keys),
                "secrets": list(secret_names),
            }
        )
    }


def requirements_from_metadata(metadata: Mapping[str, Any]) -> dict[str, list[str]]:
    raw = metadata.get(RUNTIME_REQUIREMENTS_METADATA_KEY)
    value = getattr(raw, "value", raw)
    if value is None:
        return {"connections": [], "secrets": []}
    if not isinstance(value, Mapping) or set(value) != {"connections", "secrets"}:
        raise ValueError(
            f"{RUNTIME_REQUIREMENTS_METADATA_KEY} must be created with runtime_requirements()."
        )
    connections = value.get("connections")
    secrets = value.get("secrets")
    if not isinstance(connections, list) or not isinstance(secrets, list):
        raise ValueError(
            f"{RUNTIME_REQUIREMENTS_METADATA_KEY} must be created with runtime_requirements()."
        )
    try:
        normalized_connections = _validated_values(
            connections,
            pattern=_CONNECTION_KEY,
            description="connection key",
        )
        normalized_secrets = _validated_values(
            secrets,
            pattern=_SECRET_NAME,
            description="secret name",
        )
    except (TypeError, ValueError) as error:
        raise ValueError(
            f"{RUNTIME_REQUIREMENTS_METADATA_KEY} must be created with runtime_requirements()."
        ) from error
    if len(normalized_connections) + len(normalized_secrets) > MAXIMUM_CAPABILITIES:
        raise ValueError(
            f"An asset may require at most {MAXIMUM_CAPABILITIES} runtime credential capabilities."
        )
    return {
        "connections": list(normalized_connections),
        "secrets": list(normalized_secrets),
    }


def _validated_values(
    values: Iterable[str],
    *,
    pattern: re.Pattern[str],
    description: str,
) -> tuple[str, ...]:
    if isinstance(values, (str, bytes)):
        raise TypeError(f"{description}s must be an iterable of strings")
    result = tuple(values)
    if any(not isinstance(value, str) or pattern.fullmatch(value) is None for value in result):
        raise ValueError(f"Invalid runtime {description}.")
    if len(result) != len(set(result)):
        raise ValueError(f"Runtime {description}s must be unique.")
    return tuple(sorted(result))


__all__ = [
    "RUNTIME_REQUIREMENTS_METADATA_KEY",
    "requirements_from_metadata",
    "runtime_requirements",
]
