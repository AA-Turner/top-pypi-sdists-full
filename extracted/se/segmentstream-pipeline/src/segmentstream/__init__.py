"""Public SegmentStream workspace SDK."""

from typing import TYPE_CHECKING

from dagster import (
    AssetCheckExecutionContext as CheckContext,
)
from dagster import (
    AssetCheckResult as CheckResult,
)
from dagster import (
    Config,
    Output,
    RetryPolicy,
)

if TYPE_CHECKING:
    # What every asset call's context offers, continuation and continue_with included. At run time
    # s.Context stays Dagster's own class, the only annotation Dagster accepts on a native asset.
    from segmentstream.authoring._continuation import Context
else:
    from dagster import AssetExecutionContext as Context

# @legacy connections.pipeline-sdk-declarations: `s.<Preset>Connection` in connections.py keeps
# deploying; workspaces import the declarations from segmentstream_connections.
from segmentstream_connections import (
    ApifyConnection,
    ApiKeyConnection,
    ApolloConnection,
    Bearer,
    BigQueryConnection,
    ClientCredentialsConnection,
    DeelConnection,
    EvaluationConnection,
    GmailConnection,
    GoogleAdsConnection,
    GoogleSheetsConnection,
    HubSpotConnection,
    LinkedInAdsConnection,
    LinkedInCommunityConnection,
    MercuryConnection,
    MetaAdsConnection,
    MicrosoftAdsConnection,
    OAuth2Connection,
    OAuth2TokenSet,
    ResendConnection,
    Secret,
    SecretReference,
    SlackConnection,
    StarlingConnection,
    StripeConnection,
    SupabaseConnection,
    TelegramBotConnection,
    TikTokAdsConnection,
    Value,
    WhatsAppBusinessConnection,
    WhatsAppConnection,
    WiseConnection,
    XAdsConnection,
    XeroConnection,
    secret_ref,
)

# @legacy pipeline-sdk.legacy-ingestion-resource
from segmentstream._ingestion import (
    IngestionDataError,
    IngestionDefinitionError,
    IngestionError,
    IngestionResource,
    IngestionRow,
    ResourceSchema,
    SchemaEvolution,
    resource,
)
from segmentstream._ingestion._batch import IngestionBatch
from segmentstream._ontology import Ontology
from segmentstream._retries import NonRetryableError
from segmentstream._runtime_context import (
    ConnectionOwnerRequiredError,
    RuntimeContextError,
    RuntimeContextRefusedError,
    RuntimeContextUnavailableError,
    RuntimeValueNotGrantedError,
    get_connection,
    get_ontology,
    get_secret,
)
from segmentstream._runtime_requirements import (
    RUNTIME_REQUIREMENTS_METADATA_KEY,
    runtime_requirements,
)
from segmentstream.authoring import (
    AllowFailure,
    AllPartitions,
    AuthoringError,
    AuthoringIssue,
    BatchBackfillPolicy,
    Delivery,
    Engine,
    LatestPartitions,
    Partitioning,
    PerPartitionBackfillPolicy,
    SingleRunBackfillPolicy,
    TableStorage,
    Tier,
    asset_check,
    definitions,
    describe,
    destination,
    external_table,
    ingestion,
    job,
    model,
    schedule,
    validate,
)
from segmentstream.authoring._ingestion_modes import IngestionMode
from segmentstream.connections._evaluation_client import EvaluationClient
from segmentstream.connections._ga4_bigquery import Ga4BigQueryClient, Ga4QueryResult
from segmentstream.warehouse import (
    WAREHOUSE_DATE_PARTITION_COLUMN_METADATA_KEY,
    WAREHOUSE_IO_MANAGER_KEY,
    WAREHOUSE_RESOURCE_KEY,
    RelationAddress,
    WarehouseConfigurationError,
    WarehouseConnectionError,
    WarehouseMaterializationError,
    WarehouseResource,
    WarehouseRuntimeConfiguration,
    external_table_asset,
    relation_from_asset_key,
    warehouse_asset_metadata,
    warehouse_io_manager,
    warehouse_resources,
)


def ga4_bigquery_client(key: str, *, context: Context) -> Ga4BigQueryClient:
    """Create a GA4 BigQuery client for the current deployed model step."""
    return get_connection(key).ga4_bigquery_client(context)


def evaluation_client(key: str) -> EvaluationClient:
    """Create the evaluation client for a declared evaluation connection."""
    return get_connection(key).evaluation_client()


__all__ = [
    "AllPartitions",
    "AllowFailure",
    "Ga4QueryResult",
    "ga4_bigquery_client",
    "evaluation_client",
    "EvaluationClient",
    "EvaluationConnection",
    "ApiKeyConnection",
    "ApifyConnection",
    "Bearer",
    "BigQueryConnection",
    "ClientCredentialsConnection",
    "IngestionBatch",
    "IngestionMode",
    "Config",
    "Output",
    "RetryPolicy",
    "Context",
    "CheckContext",
    "CheckResult",
    "AuthoringError",
    "AuthoringIssue",
    "BatchBackfillPolicy",
    "Delivery",
    "Engine",
    "LatestPartitions",
    "Partitioning",
    "PerPartitionBackfillPolicy",
    "SingleRunBackfillPolicy",
    "Tier",
    "TableStorage",
    "asset_check",
    "definitions",
    "describe",
    "destination",
    "external_table",
    "ingestion",
    "job",
    "model",
    "schedule",
    "validate",
    "GmailConnection",
    "GoogleAdsConnection",
    "GoogleSheetsConnection",
    "MicrosoftAdsConnection",
    "TikTokAdsConnection",
    "LinkedInAdsConnection",
    "LinkedInCommunityConnection",
    "XAdsConnection",
    "XeroConnection",
    "HubSpotConnection",
    "MetaAdsConnection",
    "OAuth2Connection",
    "OAuth2TokenSet",
    "SlackConnection",
    "ApolloConnection",
    "MercuryConnection",
    "DeelConnection",
    "StarlingConnection",
    "WiseConnection",
    "ResendConnection",
    "StripeConnection",
    "SupabaseConnection",
    "TelegramBotConnection",
    "WhatsAppBusinessConnection",
    "WhatsAppConnection",
    "IngestionDataError",
    "IngestionDefinitionError",
    "IngestionError",
    "IngestionResource",
    "IngestionRow",
    "NonRetryableError",
    "ResourceSchema",
    "SchemaEvolution",
    "Secret",
    "SecretReference",
    "Value",
    "secret_ref",
    "WAREHOUSE_IO_MANAGER_KEY",
    "WAREHOUSE_DATE_PARTITION_COLUMN_METADATA_KEY",
    "WAREHOUSE_RESOURCE_KEY",
    "RelationAddress",
    "RuntimeContextError",
    "ConnectionOwnerRequiredError",
    "RuntimeContextRefusedError",
    "RuntimeContextUnavailableError",
    "RuntimeValueNotGrantedError",
    "RUNTIME_REQUIREMENTS_METADATA_KEY",
    "WarehouseConfigurationError",
    "WarehouseConnectionError",
    "WarehouseMaterializationError",
    "WarehouseResource",
    "WarehouseRuntimeConfiguration",
    "external_table_asset",
    "get_connection",
    "get_ontology",
    "Ontology",
    "get_secret",
    "relation_from_asset_key",
    "resource",
    "runtime_requirements",
    "warehouse_io_manager",
    "warehouse_asset_metadata",
    "warehouse_resources",
]
