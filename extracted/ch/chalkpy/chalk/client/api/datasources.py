from __future__ import annotations

import dataclasses
from datetime import datetime, timezone
from enum import Enum
from typing import TYPE_CHECKING, Dict, List, Optional, Union

from chalk._gen.chalk.server.v1.integrations_pb2 import (
    DeleteIntegrationRequest,
    GetIntegrationRequest,
    InsertIntegrationRequest,
)
from chalk._gen.chalk.server.v1.integrations_pb2 import Integration as IntegrationProto
from chalk._gen.chalk.server.v1.integrations_pb2 import IntegrationConfigValue
from chalk._gen.chalk.server.v1.integrations_pb2 import IntegrationKind as IntegrationKindProto
from chalk._gen.chalk.server.v1.integrations_pb2 import (
    ListIntegrationsRequest,
    TestIntegrationRequest,
    UpdateIntegrationRequest,
)

if TYPE_CHECKING:
    from chalk.client.client_grpc import StubRefresher


class IntegrationKind(str, Enum):
    ATHENA = "ATHENA"
    AWS = "AWS"
    BIGQUERY = "BIGQUERY"
    CLICKHOUSE = "CLICKHOUSE"
    COHERE = "COHERE"
    DATABRICKS = "DATABRICKS"
    DYNAMODB = "DYNAMODB"
    GCP = "GCP"
    HUGGINGFACE = "HUGGINGFACE"
    ICEBERG = "ICEBERG"
    KAFKA = "KAFKA"
    KINESIS = "KINESIS"
    LINEAR = "LINEAR"
    MSSQL = "MSSQL"
    MYSQL = "MYSQL"
    OPENAI = "OPENAI"
    POSTGRESQL = "POSTGRESQL"
    PUBSUB = "PUBSUB"
    REDSHIFT = "REDSHIFT"
    SALESFORCE = "SALESFORCE"
    SNOWFLAKE = "SNOWFLAKE"
    SPANNER = "SPANNER"
    TRINO = "TRINO"
    TURBOPUFFER = "TURBOPUFFER"
    UNKNOWN = "UNKNOWN"
    UNSPECIFIED = "UNSPECIFIED"


_PROTO_TO_KIND: Dict[str, IntegrationKind] = {
    f"INTEGRATION_KIND_{kind.value}": kind for kind in IntegrationKind if kind is not IntegrationKind.UNKNOWN
}

_CREATABLE_KINDS = frozenset(
    {
        IntegrationKind.ATHENA,
        IntegrationKind.BIGQUERY,
        IntegrationKind.CLICKHOUSE,
        IntegrationKind.DATABRICKS,
        IntegrationKind.DYNAMODB,
        IntegrationKind.ICEBERG,
        IntegrationKind.KAFKA,
        IntegrationKind.KINESIS,
        IntegrationKind.LINEAR,
        IntegrationKind.MSSQL,
        IntegrationKind.MYSQL,
        IntegrationKind.POSTGRESQL,
        IntegrationKind.PUBSUB,
        IntegrationKind.REDSHIFT,
        IntegrationKind.SALESFORCE,
        IntegrationKind.SNOWFLAKE,
        IntegrationKind.SPANNER,
        IntegrationKind.TRINO,
        IntegrationKind.TURBOPUFFER,
    }
)

_CREDENTIAL_KINDS = frozenset(
    {
        IntegrationKind.AWS,
        IntegrationKind.COHERE,
        IntegrationKind.GCP,
        IntegrationKind.HUGGINGFACE,
        IntegrationKind.OPENAI,
    }
)

_KIND_TO_PROTO: Dict[str, str] = {kind.value: name for name, kind in _PROTO_TO_KIND.items() if kind in _CREATABLE_KINDS}


def _resolve_integration_kind(kind: str | IntegrationKind) -> str:
    normalized = kind.upper().strip()
    valid_kinds = ", ".join(sorted(k.lower() for k in _KIND_TO_PROTO))
    if normalized in _CREDENTIAL_KINDS:
        raise ValueError(
            f"{normalized.lower()} is a credential integration. "
            + "Configure credential integrations in the Chalk dashboard. "
            + f"Valid kinds: {valid_kinds}"
        )
    proto_name = _KIND_TO_PROTO.get(normalized)
    if proto_name is not None:
        return proto_name
    if normalized == IntegrationKind.UNSPECIFIED.value:
        raise ValueError("Unspecified integration kind. Choose a specific kind to create a datasource.")
    raise ValueError(f"Unknown integration kind: {kind!r}. Valid kinds: {valid_kinds}")


def _proto_kind_to_integration_kind(kind: int) -> IntegrationKind:
    try:
        name = IntegrationKindProto.Name(kind)
    except ValueError:
        return IntegrationKind.UNKNOWN
    return _PROTO_TO_KIND.get(name, IntegrationKind.UNKNOWN)


@dataclasses.dataclass(frozen=True)
class Datasource:
    id: str
    name: str
    kind: IntegrationKind
    environment_id: str
    created_at: datetime
    updated_at: datetime

    @staticmethod
    def from_proto(proto: IntegrationProto) -> Datasource:
        return Datasource(
            id=proto.id,
            name=proto.name,
            kind=_proto_kind_to_integration_kind(proto.kind),
            environment_id=proto.environment_id,
            created_at=proto.created_at.ToDatetime(tzinfo=timezone.utc),
            updated_at=proto.updated_at.ToDatetime(tzinfo=timezone.utc),
        )


@dataclasses.dataclass(frozen=True)
class DatasourceTestResult:
    success: bool
    message: str
    latency_seconds: float


@dataclasses.dataclass(frozen=True)
class LinkedSecretRef:
    """Reference to an existing secret in the environment's secret store.

    Use in place of a literal string in a datasource ``config`` dict to
    point at a secret managed outside of the SDK (e.g. one created via
    the dashboard or an external secret manager).

    Example
    -------
    >>> client.api.datasources.create(
    ...     kind=IntegrationKind.SNOWFLAKE,
    ...     name="my_snowflake_source",
    ...     config={
    ...         "SNOWFLAKE_USER": "admin",
    ...         "SNOWFLAKE_PRIVATE_KEY_B64": LinkedSecretRef("snowflake-prod-key"),
    ...         ...
    ...     },
    ... )
    """

    secret_id: str


ConfigValue = Union[str, LinkedSecretRef]


def _build_config_map(config: Dict[str, ConfigValue]) -> Dict[str, IntegrationConfigValue]:
    out: Dict[str, IntegrationConfigValue] = {}
    for k, v in config.items():
        if isinstance(v, LinkedSecretRef):
            out[k] = IntegrationConfigValue(secret_id=v.secret_id)
        else:
            out[k] = IntegrationConfigValue(literal=v)
    return out


class DatasourceAPI:
    def __init__(self, stub_refresher: "StubRefresher"):
        super().__init__()
        self._stub_refresher = stub_refresher

    def list(self) -> List[Datasource]:
        """List all data sources in the current environment."""
        resp = self._stub_refresher.call_integrations_stub(
            lambda stub: stub.ListIntegrations(ListIntegrationsRequest())
        )
        return [Datasource.from_proto(i) for i in resp.integrations]

    def get(self, id: str) -> Datasource:
        """Get a data source by ID.

        Parameters
        ----------
        id
            The integration ID.
        """
        resp = self._stub_refresher.call_integrations_stub(
            lambda stub: stub.GetIntegration(GetIntegrationRequest(integration_id=id))
        )
        if not resp.HasField("integration_with_secrets"):
            raise LookupError(f"Datasource {id!r} not found")
        return Datasource.from_proto(resp.integration_with_secrets.integration)

    def create(
        self,
        kind: str | IntegrationKind,
        name: str,
        config: Dict[str, ConfigValue],
    ) -> Datasource:
        """Create a new data source.

        Parameters
        ----------
        kind
            The type of data source. Only data-source members of ``IntegrationKind``
            can be created; credential integrations must be configured in the Chalk
            dashboard. Can be an enum member or a string (e.g. ``"snowflake"``,
            ``"postgresql"``, ``"bigquery"``, ``"kafka"``).
        name
            A name for this data source integration. Must only contain letters,
            numbers, and underscores.
        config
            A dictionary of configuration values. Each value can be either a literal
            string or a :class:`LinkedSecretRef` pointing at an existing secret in the
            environment's secret store. For example, for BigQuery:
            ``{"BQ_PROJECT": "my-project", "BQ_DATASET": "my_dataset",
            "BQ_CREDENTIALS_BASE64": LinkedSecretRef("bq-sa-key")}``.
        """
        req = InsertIntegrationRequest(
            name=name,
            integration_kind=_resolve_integration_kind(kind),
            config=_build_config_map(config),
        )
        resp = self._stub_refresher.call_integrations_stub(lambda stub: stub.InsertIntegration(req))
        return Datasource.from_proto(resp.integration)

    def update(
        self,
        id: str,
        config: Optional[Dict[str, ConfigValue]] = None,
        name: Optional[str] = None,
    ) -> Datasource:
        """Update an existing data source.

        Parameters
        ----------
        id
            The integration ID to update.
        config
            Updated configuration values. Only provided keys are updated. Values
            may be literal strings or :class:`LinkedSecretRef` references to existing
            secrets.
        name
            Optionally update the integration name.
        """
        req = UpdateIntegrationRequest(integration_id=id)
        if name is not None:
            req.name = name
        if config is not None:
            for k, v in _build_config_map(config).items():
                req.config[k].CopyFrom(v)
        resp = self._stub_refresher.call_integrations_stub(lambda stub: stub.UpdateIntegration(req))
        return Datasource.from_proto(resp.integration)

    def delete(self, id: str) -> None:
        """Delete a data source.

        Parameters
        ----------
        id
            The integration ID to delete.
        """
        self._stub_refresher.call_integrations_stub(
            lambda stub: stub.DeleteIntegration(DeleteIntegrationRequest(id=id))
        )

    def test(self, id: str) -> DatasourceTestResult:
        """Test connectivity of an existing data source.

        Parameters
        ----------
        id
            The integration ID to test.
        """
        resp = self._stub_refresher.call_integrations_stub(
            lambda stub: stub.TestIntegration(TestIntegrationRequest(integration_id=id))
        )
        return DatasourceTestResult(
            success=resp.success,
            message=resp.message,
            latency_seconds=resp.latency_seconds,
        )
