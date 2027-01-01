import json
import os
import re
import threading
from typing import TYPE_CHECKING, Any, Literal, Self

if TYPE_CHECKING:
    from segmentstream._ontology import Ontology
    from segmentstream.connections._http_client import Connection
from urllib.parse import urlsplit

import dagster as dg
from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator, model_validator

from segmentstream._credential_provider import ExecutionCredentialsProvider

RUNTIME_CONTEXT_FD_ENV = "SEGMENTSTREAM_RUNTIME_CONTEXT_FD"

_CONNECTION_KEY = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
_PROVIDER_KEY = re.compile(r"^[a-z][a-z0-9-]{0,63}$")
_SECRET_NAME = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
_OAUTH2_SCOPE = re.compile(r"^[\x21\x23-\x5B\x5D-\x7E]{1,256}$")
# Keep the local handoff within the control-plane response budget. The CLI uses
# compact UTF-8 JSON, so the pipe payload cannot grow beyond the accepted body.
_MAXIMUM_CONTEXT_BYTES = 4 * 1_048_576
_MAXIMUM_SECRET_BYTES = 65_536
_MAXIMUM_ENTRIES = 64
# `segmentstream exec` grants travel in one request header, so local selections stay small.
_MAXIMUM_LOCAL_CONNECTIONS = 16
_MAXIMUM_SCOPES = 64
#: Where workspace secrets, automatic ontology access and evaluations are given, and where they
#: are not.
_PIPELINE_RUNS = (
    "a managed pipeline run or a step of the deployed SegmentStream engine; "
    "`segmentstream exec` and other local processes have none"
)


class RuntimeContextError(RuntimeError):
    """The process could not use its SegmentStream runtime context."""

    # Supplied when the HTTP proxy reports a failure.
    request_id: str | None = None
    detail: str | None = None


class RuntimeContextUnavailableError(RuntimeContextError):
    """The process was not launched with a SegmentStream runtime context."""


class RuntimeContextRefusedError(RuntimeContextError, dg.Failure):
    """SegmentStream refused the request, and retrying cannot succeed.

    As a Dagster ``Failure`` that disallows retries, it fails the step at once instead of
    applying the step's retry policy.
    """

    def __init__(self, message: str) -> None:
        dg.Failure.__init__(self, message, allow_retries=False)


class RuntimeValueNotGrantedError(RuntimeContextError):
    """The execution context does not grant access to the requested value."""


class ConnectionOwnerRequiredError(RuntimeContextRefusedError):
    """The connection is owned: each user of the workspace app connects their own account.

    A pipeline writes into the workspace's shared warehouse, so it never uses a user's
    credential, and retrying cannot succeed. Declare a shared connection for the pipeline.
    """


class _RuntimeConnection(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, populate_by_name=True)

    key: str
    apis: dict[str, str]
    default_api: str | None = Field(alias="defaultApi")

    @field_validator("key")
    @classmethod
    def validate_key(cls, value: str) -> str:
        if _CONNECTION_KEY.fullmatch(value) is None:
            raise ValueError("connection key is invalid")
        return value

    @field_validator("apis")
    @classmethod
    def validate_apis(cls, value: dict[str, str]) -> dict[str, str]:
        # The pipeline SDK pins the connections SDK exactly, so its internal validator is stable.
        from segmentstream_connections._http_configuration import validate_http_apis

        if not value:
            raise ValueError("connection has no declared HTTP APIs")
        return validate_http_apis(value)

    @model_validator(mode="after")
    def validate_default_api(self) -> Self:
        if self.default_api is not None and self.default_api not in self.apis:
            raise ValueError("default API is not declared")
        return self


class _RuntimeSecret(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    value: str = Field(repr=False)
    version: StrictInt

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if not 2 <= len(value) <= 80 or _SECRET_NAME.fullmatch(value) is None:
            raise ValueError("secret name is invalid")
        return value

    @field_validator("value")
    @classmethod
    def validate_value(cls, value: str) -> str:
        _require_secret_sized_value(value, description="secret value")
        return value

    @field_validator("version")
    @classmethod
    def validate_version(cls, value: int) -> int:
        if value < 1 or value > 2**63 - 1:
            raise ValueError("secret version is invalid")
        return value


class _RuntimeContextPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: StrictInt = Field(alias="schemaVersion")
    connections: tuple[_RuntimeConnection, ...]
    secrets: tuple[_RuntimeSecret, ...]

    @field_validator("connections", "secrets")
    @classmethod
    def validate_entry_count(cls, value: tuple[object, ...]) -> tuple[object, ...]:
        if len(value) > _MAXIMUM_ENTRIES:
            raise ValueError("runtime context contains too many entries")
        return value

    @field_validator("schema_version")
    @classmethod
    def validate_schema_version(cls, value: int) -> int:
        if value != 3:
            raise ValueError("runtime context schema version is unsupported")
        return value

    @model_validator(mode="after")
    def validate_unique_entries(self) -> Self:
        if len(self.connections) + len(self.secrets) > _MAXIMUM_ENTRIES:
            raise ValueError("runtime context contains too many entries")
        connection_keys = [connection.key for connection in self.connections]
        secret_names = [secret.name for secret in self.secrets]
        if len(connection_keys) != len(set(connection_keys)):
            raise ValueError("runtime context contains duplicate connection keys")
        if len(secret_names) != len(set(secret_names)):
            raise ValueError("runtime context contains duplicate secret names")
        return self


class _LocalRuntimeContextPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    schema_version: Literal[3] = Field(alias="schemaVersion")
    connections: tuple[_RuntimeConnection, ...] = Field(
        max_length=_MAXIMUM_LOCAL_CONNECTIONS, min_length=1
    )
    proxy_grant: str = Field(alias="proxyGrant", min_length=1, max_length=8192, repr=False)
    api_url: str = Field(alias="apiUrl")
    workspace_id: str = Field(alias="workspaceId", pattern=r"^[0-9a-f-]{36}$")

    @field_validator("api_url")
    @classmethod
    def validate_api_url(cls, value: str) -> str:
        parsed = urlsplit(value)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("SegmentStream API URL is invalid")
        return value.rstrip("/")

    @model_validator(mode="after")
    def validate_unique_entries(self) -> Self:
        keys = [item.key for item in self.connections]
        if len(keys) != len(set(keys)):
            raise ValueError("runtime context contains duplicate connection keys")
        return self


class _RuntimeContext:
    __slots__ = ("connections", "secrets")

    def __init__(self, payload: _RuntimeContextPayload) -> None:
        self.connections = {connection.key: connection for connection in payload.connections}
        self.secrets = {secret.name: secret for secret in payload.secrets}

    def get_secret(self, name: str) -> str:
        secret = self.secrets.get(name)
        if secret is None:
            raise RuntimeValueNotGrantedError(
                f"Secret {name!r} was not granted to this SegmentStream execution."
            )
        return secret.value

    def get_connection_configuration(self, key: str) -> _RuntimeConnection:
        connection = self.connections.get(key)
        if connection is None:
            raise RuntimeValueNotGrantedError(
                f"Connection {key!r} was not granted to this SegmentStream execution."
            )
        return connection


class _LocalRuntimeContext:
    __slots__ = ("connections", "_payload")

    def __init__(self, payload: _LocalRuntimeContextPayload) -> None:
        self.connections = {item.key: item for item in payload.connections}
        self._payload = payload

    def get_secret(self, name: str) -> str:
        raise RuntimeContextError(f"Workspace secrets are available only in {_PIPELINE_RUNS}.")

    def get_connection_configuration(self, key: str) -> _RuntimeConnection:
        connection = self.connections.get(key)
        if connection is None:
            raise RuntimeValueNotGrantedError(
                f"Connection {key!r} was not granted to this SegmentStream execution."
            )
        return connection

    def get_connection_request(self, key: str) -> tuple[str, dict[str, str]]:
        self.get_connection_configuration(key)
        context = self._payload
        return (
            f"{context.api_url}/api/v1/workspaces/{context.workspace_id}/connections/{key}/request",
            {"X-SegmentStream-Connection-Grant": context.proxy_grant},
        )


_context_lock = threading.Lock()
_cached_provider: ExecutionCredentialsProvider | None = None


# @legacy pipeline.get-secret
def get_secret(name: str) -> str:
    """Return a workspace secret granted to this pipeline run: in a managed run, one its grant
    names; in a step of the deployed SegmentStream engine, one an asset of the deployment
    declares in its ``secrets``.

    Deprecated: workspace secrets read by name work until 2027-01-19, and a deployment that
    starts declaring one is refused. Call the API through a connection the asset declares,
    ``get_connection(key).get_http_client()``, with its key set on the connection's page.
    """

    normalized_name = _normalize_secret_name(name)
    try:
        provider = _execution_credentials_provider()
    except RuntimeContextUnavailableError:
        raise RuntimeContextUnavailableError(
            f"Workspace secrets are available only in {_PIPELINE_RUNS}."
        ) from None
    # A provider's own failure, such as a retryable one, is raised as it is.
    return provider.get_secret(normalized_name)


def get_connection(key: str) -> "Connection":
    """Return a handle for an HTTP connection granted to this execution."""
    from segmentstream.connections._http_client import Connection

    return Connection(_normalize_connection_key(key), _execution_credentials_provider())


def get_ontology() -> "Ontology":
    """Return this pipeline run's own-workspace ontology handle, as the workspace's pipeline
    workers: in a managed run, or in a step of the deployed SegmentStream engine."""
    from segmentstream._ontology import Ontology
    from segmentstream._ontology_credentials import OntologyCredentialsProvider

    unavailable = RuntimeContextUnavailableError(
        f"Automatic ontology access is available only in {_PIPELINE_RUNS}. "
        "For local or external use, create Ontology(ontology_url=..., api_key=...)."
    )
    try:
        provider = _execution_credentials_provider()
    except RuntimeContextUnavailableError:
        raise unavailable from None
    if not isinstance(provider, OntologyCredentialsProvider):
        raise unavailable
    return Ontology._managed(provider)


def _execution_credentials_provider() -> ExecutionCredentialsProvider:
    global _cached_provider

    current = _cached_provider
    if current is not None:
        return current
    with _context_lock:
        current = _cached_provider
        if current is None:
            current = _load_execution_credentials_provider()
            _cached_provider = current
        return current


def _load_execution_credentials_provider() -> ExecutionCredentialsProvider:
    from segmentstream._managed_credentials import (
        MANAGED_CREDENTIAL_ENVIRONMENT,
        ManagedExecutionCredentialsProvider,
    )

    has_descriptor = RUNTIME_CONTEXT_FD_ENV in os.environ
    managed_variables = MANAGED_CREDENTIAL_ENVIRONMENT.intersection(os.environ)
    if has_descriptor and managed_variables:
        raise RuntimeContextError(
            "SegmentStream execution credentials have conflicting runtime transports."
        )
    if has_descriptor:
        return _load_runtime_context()
    if managed_variables:
        return ManagedExecutionCredentialsProvider.from_environment()
    from segmentstream._deployment_credentials import (
        DeploymentCredentialsProvider,
        deployment_identity_configured,
    )

    if deployment_identity_configured():
        return DeploymentCredentialsProvider.from_environment()
    raise RuntimeContextUnavailableError(
        "SegmentStream execution credentials are unavailable. For local commands, run this "
        "code with `segmentstream exec`."
    )


def _load_runtime_context() -> _LocalRuntimeContext:
    raw_descriptor = os.environ.pop(RUNTIME_CONTEXT_FD_ENV, None)
    if raw_descriptor is None or re.fullmatch(r"[0-9]+", raw_descriptor) is None:
        raise RuntimeContextUnavailableError(
            "SegmentStream runtime context is unavailable. Run this code with `segmentstream exec`."
        )
    descriptor = int(raw_descriptor)
    if descriptor < 3:
        raise RuntimeContextUnavailableError(
            "SegmentStream runtime context is unavailable. Run this code with `segmentstream exec`."
        )
    try:
        payload = _read_context_descriptor(descriptor)
    except ValueError:
        raise RuntimeContextError("SegmentStream runtime context is invalid.") from None
    except OSError:
        raise RuntimeContextUnavailableError(
            "SegmentStream runtime context is unavailable. Run this code with `segmentstream exec`."
        ) from None
    try:
        decoded = json.loads(payload, object_pairs_hook=_unique_object)
        return _LocalRuntimeContext(
            _LocalRuntimeContextPayload.model_validate(
                decoded,
                by_alias=True,
                by_name=False,
            )
        )
    except (UnicodeDecodeError, ValueError, TypeError):
        raise RuntimeContextError("SegmentStream runtime context is invalid.") from None


def _read_context_descriptor(descriptor: int) -> bytes:
    chunks: list[bytes] = []
    size = 0
    try:
        os.set_inheritable(descriptor, False)
        while True:
            chunk = os.read(descriptor, min(65_536, _MAXIMUM_CONTEXT_BYTES - size + 1))
            if not chunk:
                break
            size += len(chunk)
            if size > _MAXIMUM_CONTEXT_BYTES:
                raise ValueError("runtime context is too large")
            chunks.append(chunk)
    finally:
        os.close(descriptor)
    if not chunks:
        raise ValueError("runtime context is empty")
    return b"".join(chunks)


def _unique_object(items: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in items:
        if key in result:
            raise ValueError("runtime context contains duplicate JSON fields")
        result[key] = value
    return result


def _normalize_secret_name(value: str) -> str:
    if not isinstance(value, str):
        raise TypeError("secret name must be a string")
    name = value.strip().lower()
    if not 2 <= len(name) <= 80 or _SECRET_NAME.fullmatch(name) is None:
        raise ValueError("secret name is invalid")
    return name


def _normalize_connection_key(value: str) -> str:
    if not isinstance(value, str):
        raise TypeError("connection key must be a string")
    key = value.strip()
    if _CONNECTION_KEY.fullmatch(key) is None:
        raise ValueError("connection key is invalid")
    return key


def _require_secret_sized_value(value: str, *, description: str) -> None:
    if not isinstance(value, str) or not 1 <= len(value.encode("utf-8")) <= _MAXIMUM_SECRET_BYTES:
        raise ValueError(f"{description} is invalid")


def _reset_runtime_context_for_testing() -> None:
    global _cached_provider
    with _context_lock:
        _cached_provider = None


__all__ = [
    "RUNTIME_CONTEXT_FD_ENV",
    "RuntimeContextError",
    "RuntimeContextRefusedError",
    "RuntimeContextUnavailableError",
    "RuntimeValueNotGrantedError",
    "get_connection",
    "get_ontology",
    "get_secret",
]
