"""
Type annotations for s3tables service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3tables/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_s3tables.type_defs import BlobTypeDef

    data: BlobTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import IO, Any, Union

from aiobotocore.response import StreamingBody

from .literals import (
    ChannelErrorCodeType,
    ChannelStateType,
    ChecksumAlgorithmType,
    CompressionCodecType,
    FindingCategoryType,
    IcebergCompactionStrategyType,
    IcebergNullOrderType,
    IcebergSortDirectionType,
    IncompatibleValuesPolicyType,
    JobStatusType,
    MaintenanceStatusType,
    MigrationFailureCodeType,
    MigrationRequestedStateType,
    MigrationStateType,
    MigrationTypeType,
    PartitionDateSourceType,
    PayloadFormatType,
    ReplicationMetricsStatusType,
    ReplicationStatusType,
    SSEAlgorithmType,
    StorageClassType,
    StorageLensMetricsCategoryTypeType,
    StorageLensOutputFormatType,
    TableBucketTypeType,
    TableMaintenanceJobTypeType,
    TableMaintenanceTypeType,
    TableRecordExpirationJobStatusType,
    TableRecordExpirationStatusType,
    TableTypeType,
    UnmatchedSourceFieldsPolicyType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "BlobTypeDef",
    "CompleteTableMigrationRequestTypeDef",
    "CreateNamespaceRequestTypeDef",
    "CreateNamespaceResponseTypeDef",
    "CreateTableBucketRequestTypeDef",
    "CreateTableBucketResponseTypeDef",
    "CreateTableRequestTypeDef",
    "CreateTableResponseTypeDef",
    "DataMigrationOverviewTypeDef",
    "DataMigrationSettingsTypeDef",
    "DeleteNamespaceRequestTypeDef",
    "DeleteStorageLensConfigurationRequestTypeDef",
    "DeleteTableBucketEncryptionRequestTypeDef",
    "DeleteTableBucketMetricsConfigurationRequestTypeDef",
    "DeleteTableBucketPolicyRequestTypeDef",
    "DeleteTableBucketReplicationRequestTypeDef",
    "DeleteTableBucketRequestTypeDef",
    "DeleteTablePolicyRequestTypeDef",
    "DeleteTableReplicationRequestTypeDef",
    "DeleteTableRequestTypeDef",
    "DestinationTableTypeDef",
    "DisassociateTableReplicationRequestTypeDef",
    "EmptyResponseMetadataTypeDef",
    "EncryptionConfigurationTypeDef",
    "GetChannelRequestTypeDef",
    "GetChannelResponseTypeDef",
    "GetNamespaceRequestTypeDef",
    "GetNamespaceResponseTypeDef",
    "GetStorageLensConfigurationRequestTypeDef",
    "GetStorageLensConfigurationResponseTypeDef",
    "GetTableBucketEncryptionRequestTypeDef",
    "GetTableBucketEncryptionResponseTypeDef",
    "GetTableBucketLoggingRequestTypeDef",
    "GetTableBucketLoggingResponseTypeDef",
    "GetTableBucketMaintenanceConfigurationRequestTypeDef",
    "GetTableBucketMaintenanceConfigurationResponseTypeDef",
    "GetTableBucketMetricsConfigurationRequestTypeDef",
    "GetTableBucketMetricsConfigurationResponseTypeDef",
    "GetTableBucketPolicyRequestTypeDef",
    "GetTableBucketPolicyResponseTypeDef",
    "GetTableBucketReplicationRequestTypeDef",
    "GetTableBucketReplicationResponseTypeDef",
    "GetTableBucketRequestTypeDef",
    "GetTableBucketResponseTypeDef",
    "GetTableBucketStorageClassRequestTypeDef",
    "GetTableBucketStorageClassResponseTypeDef",
    "GetTableEncryptionRequestTypeDef",
    "GetTableEncryptionResponseTypeDef",
    "GetTableMaintenanceConfigurationRequestTypeDef",
    "GetTableMaintenanceConfigurationResponseTypeDef",
    "GetTableMaintenanceJobStatusRequestTypeDef",
    "GetTableMaintenanceJobStatusResponseTypeDef",
    "GetTableMetadataLocationRequestTypeDef",
    "GetTableMetadataLocationResponseTypeDef",
    "GetTableMigrationRequestTypeDef",
    "GetTableMigrationResponseTypeDef",
    "GetTablePolicyRequestTypeDef",
    "GetTablePolicyResponseTypeDef",
    "GetTableRecordExpirationConfigurationRequestTypeDef",
    "GetTableRecordExpirationConfigurationResponseTypeDef",
    "GetTableRecordExpirationJobStatusRequestTypeDef",
    "GetTableRecordExpirationJobStatusResponseTypeDef",
    "GetTableReplicationRequestTypeDef",
    "GetTableReplicationResponseTypeDef",
    "GetTableReplicationStatusRequestTypeDef",
    "GetTableReplicationStatusResponseTypeDef",
    "GetTableRequestTypeDef",
    "GetTableResponseTypeDef",
    "GetTableStorageClassRequestTypeDef",
    "GetTableStorageClassResponseTypeDef",
    "GlueTableSourceTypeDef",
    "IcebergCompactionSettingsTypeDef",
    "IcebergMetadataTypeDef",
    "IcebergPartitionFieldTypeDef",
    "IcebergPartitionSpecTypeDef",
    "IcebergSchemaTypeDef",
    "IcebergSchemaV2TypeDef",
    "IcebergSnapshotManagementSettingsTypeDef",
    "IcebergSortFieldTypeDef",
    "IcebergSortOrderTypeDef",
    "IcebergUnreferencedFileRemovalSettingsTypeDef",
    "LastSuccessfulReplicatedUpdateTypeDef",
    "ListNamespacesRequestPaginateTypeDef",
    "ListNamespacesRequestTypeDef",
    "ListNamespacesResponseTypeDef",
    "ListStorageLensConfigurationsRequestPaginateTypeDef",
    "ListStorageLensConfigurationsRequestTypeDef",
    "ListStorageLensConfigurationsResponseTypeDef",
    "ListTableBucketsRequestPaginateTypeDef",
    "ListTableBucketsRequestTypeDef",
    "ListTableBucketsResponseTypeDef",
    "ListTableMigrationsRequestPaginateTypeDef",
    "ListTableMigrationsRequestTypeDef",
    "ListTableMigrationsResponseTypeDef",
    "ListTablesRequestPaginateTypeDef",
    "ListTablesRequestTypeDef",
    "ListTablesResponseTypeDef",
    "ListTagsForResourceRequestTypeDef",
    "ListTagsForResourceResponseTypeDef",
    "LoggingEnabledTypeDef",
    "MaintenanceSettingsTypeDef",
    "ManagedTableInformationTypeDef",
    "MigrationCompactionSettingsTypeDef",
    "MigrationFailureReasonTypeDef",
    "MigrationOutputConfigurationTypeDef",
    "MigrationOutputOverviewTypeDef",
    "MigrationPoliciesTypeDef",
    "MigrationReportPrefixesTypeDef",
    "MigrationSnapshotManagementSettingsTypeDef",
    "MigrationStatsTypeDef",
    "MigrationSummaryTypeDef",
    "MigrationTablePropertiesTypeDef",
    "NamespaceSummaryTypeDef",
    "PaginatorConfigTypeDef",
    "PartitionedPrefixTypeDef",
    "PlanningStatsTypeDef",
    "PutRowsRequestTypeDef",
    "PutRowsResponseTypeDef",
    "PutStorageLensConfigurationRequestTypeDef",
    "PutStorageLensConfigurationResponseTypeDef",
    "PutTableBucketEncryptionRequestTypeDef",
    "PutTableBucketLoggingRequestTypeDef",
    "PutTableBucketMaintenanceConfigurationRequestTypeDef",
    "PutTableBucketMetricsConfigurationRequestTypeDef",
    "PutTableBucketPolicyRequestTypeDef",
    "PutTableBucketReplicationRequestTypeDef",
    "PutTableBucketReplicationResponseTypeDef",
    "PutTableBucketStorageClassRequestTypeDef",
    "PutTableMaintenanceConfigurationRequestTypeDef",
    "PutTablePolicyRequestTypeDef",
    "PutTableRecordExpirationConfigurationRequestTypeDef",
    "PutTableReplicationRequestTypeDef",
    "PutTableReplicationResponseTypeDef",
    "RenameTableRequestTypeDef",
    "ReplicationDestinationStatusModelTypeDef",
    "ReplicationDestinationTypeDef",
    "ReplicationInformationTypeDef",
    "ReplicationMetricsTypeDef",
    "ReportOverviewTypeDef",
    "ResponseMetadataTypeDef",
    "S3BucketDestinationTypeDef",
    "SchemaFieldTypeDef",
    "SchemaV2FieldTypeDef",
    "SourceConfigurationTypeDef",
    "StartTableMigrationRequestTypeDef",
    "StartTableMigrationResponseTypeDef",
    "StorageClassConfigurationTypeDef",
    "StorageLensAwsOrgTypeDef",
    "StorageLensConfigurationItemTypeDef",
    "StorageLensConfigurationOutputTypeDef",
    "StorageLensConfigurationSummaryTypeDef",
    "StorageLensConfigurationTypeDef",
    "StorageLensConfigurationUnionTypeDef",
    "StorageLensDataExportTypeDef",
    "StorageLensScopeOutputTypeDef",
    "StorageLensScopeTypeDef",
    "StorageLensTableDestinationTypeDef",
    "SyncTableMigrationRequestTypeDef",
    "SyncTableMigrationResponseTypeDef",
    "TableBucketLoggingStatusTypeDef",
    "TableBucketMaintenanceConfigurationValueTypeDef",
    "TableBucketMaintenanceSettingsTypeDef",
    "TableBucketReplicationConfigurationOutputTypeDef",
    "TableBucketReplicationConfigurationTypeDef",
    "TableBucketReplicationConfigurationUnionTypeDef",
    "TableBucketReplicationRuleOutputTypeDef",
    "TableBucketReplicationRuleTypeDef",
    "TableBucketSummaryTypeDef",
    "TableMaintenanceConfigurationValueTypeDef",
    "TableMaintenanceJobStatusValueTypeDef",
    "TableMaintenanceSettingsTypeDef",
    "TableMetadataTypeDef",
    "TableRecordExpirationConfigurationValueTypeDef",
    "TableRecordExpirationJobMetricsTypeDef",
    "TableRecordExpirationSettingsTypeDef",
    "TableReplicationConfigurationOutputTypeDef",
    "TableReplicationConfigurationTypeDef",
    "TableReplicationConfigurationUnionTypeDef",
    "TableReplicationRuleOutputTypeDef",
    "TableReplicationRuleTypeDef",
    "TableSummaryTypeDef",
    "TagResourceRequestTypeDef",
    "TargetObjectKeyFormatTypeDef",
    "UntagResourceRequestTypeDef",
    "UpdateTableMetadataLocationRequestTypeDef",
    "UpdateTableMetadataLocationResponseTypeDef",
    "UpdateTableMigrationRequestTypeDef",
    "UpdateTableMigrationResponseTypeDef",
)

BlobTypeDef = Union[str, bytes, IO[Any], StreamingBody]


class CompleteTableMigrationRequestTypeDef(TypedDict):
    tableARN: str


class CreateNamespaceRequestTypeDef(TypedDict):
    tableBucketARN: str
    namespace: Sequence[str]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class EncryptionConfigurationTypeDef(TypedDict):
    sseAlgorithm: SSEAlgorithmType
    kmsKeyArn: NotRequired[str]


class StorageClassConfigurationTypeDef(TypedDict):
    storageClass: StorageClassType


class MigrationPoliciesTypeDef(TypedDict):
    unmatchedSourceFieldsPolicy: NotRequired[UnmatchedSourceFieldsPolicyType]
    incompatibleValuesPolicy: NotRequired[IncompatibleValuesPolicyType]


class DeleteNamespaceRequestTypeDef(TypedDict):
    tableBucketARN: str
    namespace: str


class DeleteStorageLensConfigurationRequestTypeDef(TypedDict):
    storageLensId: str


class DeleteTableBucketEncryptionRequestTypeDef(TypedDict):
    tableBucketARN: str


class DeleteTableBucketMetricsConfigurationRequestTypeDef(TypedDict):
    tableBucketARN: str


class DeleteTableBucketPolicyRequestTypeDef(TypedDict):
    tableBucketARN: str


class DeleteTableBucketReplicationRequestTypeDef(TypedDict):
    tableBucketARN: str
    versionToken: NotRequired[str]


class DeleteTableBucketRequestTypeDef(TypedDict):
    tableBucketARN: str


class DeleteTablePolicyRequestTypeDef(TypedDict):
    tableBucketARN: str
    namespace: str
    name: str


class DeleteTableReplicationRequestTypeDef(TypedDict):
    tableArn: str
    versionToken: str


class DeleteTableRequestTypeDef(TypedDict):
    tableBucketARN: str
    namespace: str
    name: str
    versionToken: NotRequired[str]


class MigrationTablePropertiesTypeDef(TypedDict):
    writeFormat: NotRequired[Literal["parquet"]]
    icebergFormatVersion: NotRequired[int]
    compressionCodec: NotRequired[CompressionCodecType]
    dictionaryEncoding: NotRequired[bool]


class DisassociateTableReplicationRequestTypeDef(TypedDict):
    tableArn: str


class GetChannelRequestTypeDef(TypedDict):
    tableARN: str
    channelId: NotRequired[str]


class GetNamespaceRequestTypeDef(TypedDict):
    tableBucketARN: str
    namespace: str


class GetStorageLensConfigurationRequestTypeDef(TypedDict):
    storageLensId: str


class GetTableBucketEncryptionRequestTypeDef(TypedDict):
    tableBucketARN: str


class GetTableBucketLoggingRequestTypeDef(TypedDict):
    tableBucketARN: str


class GetTableBucketMaintenanceConfigurationRequestTypeDef(TypedDict):
    tableBucketARN: str


class GetTableBucketMetricsConfigurationRequestTypeDef(TypedDict):
    tableBucketARN: str


class GetTableBucketPolicyRequestTypeDef(TypedDict):
    tableBucketARN: str


class GetTableBucketReplicationRequestTypeDef(TypedDict):
    tableBucketARN: str


class GetTableBucketRequestTypeDef(TypedDict):
    tableBucketARN: str


class GetTableBucketStorageClassRequestTypeDef(TypedDict):
    tableBucketARN: str


class GetTableEncryptionRequestTypeDef(TypedDict):
    tableBucketARN: str
    namespace: str
    name: str


class GetTableMaintenanceConfigurationRequestTypeDef(TypedDict):
    tableBucketARN: str
    namespace: str
    name: str


class GetTableMaintenanceJobStatusRequestTypeDef(TypedDict):
    tableBucketARN: str
    namespace: str
    name: str


class TableMaintenanceJobStatusValueTypeDef(TypedDict):
    status: JobStatusType
    lastRunTimestamp: NotRequired[datetime]
    failureMessage: NotRequired[str]


class GetTableMetadataLocationRequestTypeDef(TypedDict):
    tableBucketARN: str
    namespace: str
    name: str


class GetTableMigrationRequestTypeDef(TypedDict):
    migrationId: NotRequired[str]
    tableARN: NotRequired[str]


class MigrationFailureReasonTypeDef(TypedDict):
    code: MigrationFailureCodeType
    detail: NotRequired[str]


class MigrationStatsTypeDef(TypedDict):
    objectsMigrated: NotRequired[int]
    objectsFailedMigration: NotRequired[int]
    objectsPendingMigration: NotRequired[int]


class PlanningStatsTypeDef(TypedDict):
    objectsScanned: NotRequired[int]
    objectsPlanned: NotRequired[int]
    partitionCount: NotRequired[int]


class GetTablePolicyRequestTypeDef(TypedDict):
    tableBucketARN: str
    namespace: str
    name: str


class GetTableRecordExpirationConfigurationRequestTypeDef(TypedDict):
    tableArn: str


class GetTableRecordExpirationJobStatusRequestTypeDef(TypedDict):
    tableArn: str


class TableRecordExpirationJobMetricsTypeDef(TypedDict):
    deletedDataFiles: NotRequired[int]
    deletedRecords: NotRequired[int]
    removedFilesSize: NotRequired[int]


class GetTableReplicationRequestTypeDef(TypedDict):
    tableArn: str


class GetTableReplicationStatusRequestTypeDef(TypedDict):
    tableArn: str


class GetTableRequestTypeDef(TypedDict):
    tableBucketARN: NotRequired[str]
    namespace: NotRequired[str]
    name: NotRequired[str]
    tableArn: NotRequired[str]


class GetTableStorageClassRequestTypeDef(TypedDict):
    tableBucketARN: str
    namespace: str
    name: str


class GlueTableSourceTypeDef(TypedDict):
    catalogId: str
    databaseName: str
    tableName: str


class IcebergCompactionSettingsTypeDef(TypedDict):
    targetFileSizeMB: NotRequired[int]
    strategy: NotRequired[IcebergCompactionStrategyType]


class IcebergPartitionFieldTypeDef(TypedDict):
    sourceId: int
    transform: str
    name: str
    fieldId: NotRequired[int]


SchemaFieldTypeDef = TypedDict(
    "SchemaFieldTypeDef",
    {
        "name": str,
        "type": str,
        "id": NotRequired[int],
        "required": NotRequired[bool],
    },
)
SchemaV2FieldTypeDef = TypedDict(
    "SchemaV2FieldTypeDef",
    {
        "id": int,
        "name": str,
        "type": Mapping[str, Any],
        "required": bool,
        "doc": NotRequired[str],
    },
)


class IcebergSnapshotManagementSettingsTypeDef(TypedDict):
    minSnapshotsToKeep: NotRequired[int]
    maxSnapshotAgeHours: NotRequired[int]


class IcebergSortFieldTypeDef(TypedDict):
    sourceId: int
    transform: str
    direction: IcebergSortDirectionType
    nullOrder: IcebergNullOrderType


class IcebergUnreferencedFileRemovalSettingsTypeDef(TypedDict):
    unreferencedDays: NotRequired[int]
    nonCurrentDays: NotRequired[int]


class LastSuccessfulReplicatedUpdateTypeDef(TypedDict):
    metadataLocation: str
    timestamp: datetime


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListNamespacesRequestTypeDef(TypedDict):
    tableBucketARN: str
    prefix: NotRequired[str]
    continuationToken: NotRequired[str]
    maxNamespaces: NotRequired[int]


class NamespaceSummaryTypeDef(TypedDict):
    namespace: list[str]
    createdAt: datetime
    createdBy: str
    ownerAccountId: str
    namespaceId: NotRequired[str]
    tableBucketId: NotRequired[str]


class ListStorageLensConfigurationsRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]


StorageLensConfigurationSummaryTypeDef = TypedDict(
    "StorageLensConfigurationSummaryTypeDef",
    {
        "homeRegion": str,
        "id": str,
        "storageLensArn": str,
        "isEnabled": NotRequired[bool],
    },
)
ListTableBucketsRequestTypeDef = TypedDict(
    "ListTableBucketsRequestTypeDef",
    {
        "prefix": NotRequired[str],
        "continuationToken": NotRequired[str],
        "maxBuckets": NotRequired[int],
        "type": NotRequired[TableBucketTypeType],
    },
)
TableBucketSummaryTypeDef = TypedDict(
    "TableBucketSummaryTypeDef",
    {
        "arn": str,
        "name": str,
        "ownerAccountId": str,
        "createdAt": datetime,
        "tableBucketId": NotRequired[str],
        "type": NotRequired[TableBucketTypeType],
    },
)


class ListTableMigrationsRequestTypeDef(TypedDict):
    tableBucketARN: NotRequired[str]
    namespace: NotRequired[str]
    name: NotRequired[str]
    tableARN: NotRequired[str]
    state: NotRequired[MigrationStateType]
    hasValidPlan: NotRequired[bool]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


MigrationSummaryTypeDef = TypedDict(
    "MigrationSummaryTypeDef",
    {
        "migrationId": str,
        "tableBucketARN": str,
        "namespace": str,
        "name": str,
        "type": MigrationTypeType,
        "state": MigrationStateType,
        "createdAt": datetime,
        "stateUpdatedAt": datetime,
        "tableARN": NotRequired[str],
        "hasValidPlan": NotRequired[bool],
    },
)


class ListTablesRequestTypeDef(TypedDict):
    tableBucketARN: str
    namespace: NotRequired[str]
    prefix: NotRequired[str]
    continuationToken: NotRequired[str]
    maxTables: NotRequired[int]


TableSummaryTypeDef = TypedDict(
    "TableSummaryTypeDef",
    {
        "namespace": list[str],
        "name": str,
        "type": TableTypeType,
        "tableARN": str,
        "createdAt": datetime,
        "modifiedAt": datetime,
        "managedByService": NotRequired[str],
        "namespaceId": NotRequired[str],
        "tableBucketId": NotRequired[str],
    },
)


class ListTagsForResourceRequestTypeDef(TypedDict):
    resourceArn: str


class MigrationCompactionSettingsTypeDef(TypedDict):
    targetFileSizeMB: NotRequired[int]
    strategy: NotRequired[IcebergCompactionStrategyType]


class MigrationSnapshotManagementSettingsTypeDef(TypedDict):
    minSnapshotsToKeep: NotRequired[int]
    maxSnapshotAgeHours: NotRequired[int]


class ReplicationInformationTypeDef(TypedDict):
    sourceTableARN: str


class MigrationReportPrefixesTypeDef(TypedDict):
    tableCompatibilityReport: NotRequired[str]
    objectCompatibilityReport: NotRequired[str]
    objectMigrationReport: NotRequired[str]


class ReportOverviewTypeDef(TypedDict):
    prefix: NotRequired[str]
    key: NotRequired[str]
    checksumCRC64NVME: NotRequired[str]
    invalidFindings: NotRequired[dict[FindingCategoryType, int]]


class PartitionedPrefixTypeDef(TypedDict):
    partitionDateSource: PartitionDateSourceType


class PutTableBucketMetricsConfigurationRequestTypeDef(TypedDict):
    tableBucketARN: str


class PutTableBucketPolicyRequestTypeDef(TypedDict):
    tableBucketARN: str
    resourcePolicy: str


class PutTablePolicyRequestTypeDef(TypedDict):
    tableBucketARN: str
    namespace: str
    name: str
    resourcePolicy: str


class RenameTableRequestTypeDef(TypedDict):
    tableBucketARN: str
    namespace: str
    name: str
    newNamespaceName: NotRequired[str]
    newName: NotRequired[str]
    versionToken: NotRequired[str]


class ReplicationMetricsTypeDef(TypedDict):
    status: ReplicationMetricsStatusType


class StorageLensAwsOrgTypeDef(TypedDict):
    arn: NotRequired[str]


class StorageLensConfigurationItemTypeDef(TypedDict):
    isEnabled: bool


class StorageLensScopeOutputTypeDef(TypedDict):
    tableBuckets: NotRequired[list[str]]
    regions: NotRequired[list[str]]


class StorageLensScopeTypeDef(TypedDict):
    tableBuckets: NotRequired[Sequence[str]]
    regions: NotRequired[Sequence[str]]


class TableRecordExpirationSettingsTypeDef(TypedDict):
    days: NotRequired[int]


class TagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tags: Mapping[str, str]


class UntagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tagKeys: Sequence[str]


class UpdateTableMetadataLocationRequestTypeDef(TypedDict):
    tableBucketARN: str
    namespace: str
    name: str
    versionToken: str
    metadataLocation: str


class UpdateTableMigrationRequestTypeDef(TypedDict):
    requestedState: MigrationRequestedStateType
    tableARN: NotRequired[str]
    migrationId: NotRequired[str]
    updateDescription: NotRequired[str]


class PutRowsRequestTypeDef(TypedDict):
    tableARN: str
    payload: BlobTypeDef
    payloadFormat: PayloadFormatType
    channelId: NotRequired[str]
    checksumAlgorithm: NotRequired[ChecksumAlgorithmType]


class CreateNamespaceResponseTypeDef(TypedDict):
    tableBucketARN: str
    namespace: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class CreateTableBucketResponseTypeDef(TypedDict):
    arn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateTableResponseTypeDef(TypedDict):
    tableARN: str
    versionToken: str
    ResponseMetadata: ResponseMetadataTypeDef


class EmptyResponseMetadataTypeDef(TypedDict):
    ResponseMetadata: ResponseMetadataTypeDef


class GetChannelResponseTypeDef(TypedDict):
    state: ChannelStateType
    approximateNumberOfBufferedRows: int
    errorCode: ChannelErrorCodeType
    errorMessage: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetNamespaceResponseTypeDef(TypedDict):
    namespace: list[str]
    createdAt: datetime
    createdBy: str
    ownerAccountId: str
    namespaceId: str
    tableBucketId: str
    ResponseMetadata: ResponseMetadataTypeDef


GetTableBucketMetricsConfigurationResponseTypeDef = TypedDict(
    "GetTableBucketMetricsConfigurationResponseTypeDef",
    {
        "tableBucketARN": str,
        "id": str,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class GetTableBucketPolicyResponseTypeDef(TypedDict):
    resourcePolicy: str
    ResponseMetadata: ResponseMetadataTypeDef


GetTableBucketResponseTypeDef = TypedDict(
    "GetTableBucketResponseTypeDef",
    {
        "arn": str,
        "name": str,
        "ownerAccountId": str,
        "createdAt": datetime,
        "tableBucketId": str,
        "type": TableBucketTypeType,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class GetTableMetadataLocationResponseTypeDef(TypedDict):
    versionToken: str
    metadataLocation: str
    warehouseLocation: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetTablePolicyResponseTypeDef(TypedDict):
    resourcePolicy: str
    ResponseMetadata: ResponseMetadataTypeDef


class ListTagsForResourceResponseTypeDef(TypedDict):
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class PutRowsResponseTypeDef(TypedDict):
    acceptedRows: int
    ResponseMetadata: ResponseMetadataTypeDef


class PutStorageLensConfigurationResponseTypeDef(TypedDict):
    arn: str
    ResponseMetadata: ResponseMetadataTypeDef


class PutTableBucketReplicationResponseTypeDef(TypedDict):
    versionToken: str
    status: str
    ResponseMetadata: ResponseMetadataTypeDef


class PutTableReplicationResponseTypeDef(TypedDict):
    versionToken: str
    status: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartTableMigrationResponseTypeDef(TypedDict):
    migrationId: str
    state: MigrationStateType
    ResponseMetadata: ResponseMetadataTypeDef


class SyncTableMigrationResponseTypeDef(TypedDict):
    migrationId: str
    state: MigrationStateType
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateTableMetadataLocationResponseTypeDef(TypedDict):
    name: str
    tableARN: str
    namespace: list[str]
    versionToken: str
    metadataLocation: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateTableMigrationResponseTypeDef(TypedDict):
    migrationId: str
    state: MigrationStateType
    tableARN: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetTableBucketEncryptionResponseTypeDef(TypedDict):
    encryptionConfiguration: EncryptionConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetTableEncryptionResponseTypeDef(TypedDict):
    encryptionConfiguration: EncryptionConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PutTableBucketEncryptionRequestTypeDef(TypedDict):
    tableBucketARN: str
    encryptionConfiguration: EncryptionConfigurationTypeDef


S3BucketDestinationTypeDef = TypedDict(
    "S3BucketDestinationTypeDef",
    {
        "format": StorageLensOutputFormatType,
        "outputSchemaVersion": Literal["V_1"],
        "accountId": str,
        "arn": str,
        "prefix": NotRequired[str],
        "encryption": NotRequired[EncryptionConfigurationTypeDef],
    },
)


class StorageLensTableDestinationTypeDef(TypedDict):
    isEnabled: bool
    encryption: NotRequired[EncryptionConfigurationTypeDef]


class CreateTableBucketRequestTypeDef(TypedDict):
    name: str
    encryptionConfiguration: NotRequired[EncryptionConfigurationTypeDef]
    storageClassConfiguration: NotRequired[StorageClassConfigurationTypeDef]
    tags: NotRequired[Mapping[str, str]]


class GetTableBucketStorageClassResponseTypeDef(TypedDict):
    storageClassConfiguration: StorageClassConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetTableStorageClassResponseTypeDef(TypedDict):
    storageClassConfiguration: StorageClassConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PutTableBucketStorageClassRequestTypeDef(TypedDict):
    tableBucketARN: str
    storageClassConfiguration: StorageClassConfigurationTypeDef


class GetTableMaintenanceJobStatusResponseTypeDef(TypedDict):
    tableARN: str
    status: dict[TableMaintenanceJobTypeType, TableMaintenanceJobStatusValueTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GetTableRecordExpirationJobStatusResponseTypeDef(TypedDict):
    status: TableRecordExpirationJobStatusType
    lastRunTimestamp: datetime
    failureMessage: str
    metrics: TableRecordExpirationJobMetricsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SourceConfigurationTypeDef(TypedDict):
    glueTable: NotRequired[GlueTableSourceTypeDef]


class IcebergPartitionSpecTypeDef(TypedDict):
    fields: Sequence[IcebergPartitionFieldTypeDef]
    specId: NotRequired[int]


class IcebergSchemaTypeDef(TypedDict):
    fields: Sequence[SchemaFieldTypeDef]


IcebergSchemaV2TypeDef = TypedDict(
    "IcebergSchemaV2TypeDef",
    {
        "type": Literal["struct"],
        "fields": Sequence[SchemaV2FieldTypeDef],
        "schemaId": NotRequired[int],
        "identifierFieldIds": NotRequired[Sequence[int]],
    },
)


class TableMaintenanceSettingsTypeDef(TypedDict):
    icebergCompaction: NotRequired[IcebergCompactionSettingsTypeDef]
    icebergSnapshotManagement: NotRequired[IcebergSnapshotManagementSettingsTypeDef]


class IcebergSortOrderTypeDef(TypedDict):
    orderId: int
    fields: Sequence[IcebergSortFieldTypeDef]


class TableBucketMaintenanceSettingsTypeDef(TypedDict):
    icebergUnreferencedFileRemoval: NotRequired[IcebergUnreferencedFileRemovalSettingsTypeDef]


class ReplicationDestinationStatusModelTypeDef(TypedDict):
    replicationStatus: ReplicationStatusType
    destinationTableBucketArn: str
    destinationTableArn: NotRequired[str]
    lastSuccessfulReplicatedUpdate: NotRequired[LastSuccessfulReplicatedUpdateTypeDef]
    failureMessage: NotRequired[str]


class ListNamespacesRequestPaginateTypeDef(TypedDict):
    tableBucketARN: str
    prefix: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListStorageLensConfigurationsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


ListTableBucketsRequestPaginateTypeDef = TypedDict(
    "ListTableBucketsRequestPaginateTypeDef",
    {
        "prefix": NotRequired[str],
        "type": NotRequired[TableBucketTypeType],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)


class ListTableMigrationsRequestPaginateTypeDef(TypedDict):
    tableBucketARN: NotRequired[str]
    namespace: NotRequired[str]
    name: NotRequired[str]
    tableARN: NotRequired[str]
    state: NotRequired[MigrationStateType]
    hasValidPlan: NotRequired[bool]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTablesRequestPaginateTypeDef(TypedDict):
    tableBucketARN: str
    namespace: NotRequired[str]
    prefix: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListNamespacesResponseTypeDef(TypedDict):
    namespaces: list[NamespaceSummaryTypeDef]
    continuationToken: str
    ResponseMetadata: ResponseMetadataTypeDef


class ListStorageLensConfigurationsResponseTypeDef(TypedDict):
    storageLensConfigurations: list[StorageLensConfigurationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListTableBucketsResponseTypeDef(TypedDict):
    tableBuckets: list[TableBucketSummaryTypeDef]
    continuationToken: str
    ResponseMetadata: ResponseMetadataTypeDef


class ListTableMigrationsResponseTypeDef(TypedDict):
    migrations: list[MigrationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListTablesResponseTypeDef(TypedDict):
    tables: list[TableSummaryTypeDef]
    continuationToken: str
    ResponseMetadata: ResponseMetadataTypeDef


class MaintenanceSettingsTypeDef(TypedDict):
    icebergCompaction: NotRequired[MigrationCompactionSettingsTypeDef]
    icebergSnapshotManagement: NotRequired[MigrationSnapshotManagementSettingsTypeDef]


class ManagedTableInformationTypeDef(TypedDict):
    replicationInformation: NotRequired[ReplicationInformationTypeDef]


class MigrationOutputConfigurationTypeDef(TypedDict):
    bucket: str
    prefixes: NotRequired[MigrationReportPrefixesTypeDef]


class MigrationOutputOverviewTypeDef(TypedDict):
    bucket: str
    tableCompatibilityReport: ReportOverviewTypeDef
    objectCompatibilityReport: ReportOverviewTypeDef
    objectMigrationReport: ReportOverviewTypeDef


class TargetObjectKeyFormatTypeDef(TypedDict):
    partitionedPrefix: PartitionedPrefixTypeDef


class ReplicationDestinationTypeDef(TypedDict):
    destinationTableBucketARN: str
    metrics: NotRequired[ReplicationMetricsTypeDef]


class TableRecordExpirationConfigurationValueTypeDef(TypedDict):
    status: NotRequired[TableRecordExpirationStatusType]
    settings: NotRequired[TableRecordExpirationSettingsTypeDef]


class StorageLensDataExportTypeDef(TypedDict):
    cloudWatchMetrics: NotRequired[StorageLensConfigurationItemTypeDef]
    s3BucketDestination: NotRequired[S3BucketDestinationTypeDef]
    storageLensTableDestination: NotRequired[StorageLensTableDestinationTypeDef]


class TableMaintenanceConfigurationValueTypeDef(TypedDict):
    status: NotRequired[MaintenanceStatusType]
    settings: NotRequired[TableMaintenanceSettingsTypeDef]


class DestinationTableTypeDef(TypedDict):
    tableBucketARN: str
    namespace: str
    name: str
    encryptionConfiguration: NotRequired[EncryptionConfigurationTypeDef]
    storageClassConfiguration: NotRequired[StorageClassConfigurationTypeDef]
    tags: NotRequired[Mapping[str, str]]
    properties: NotRequired[MigrationTablePropertiesTypeDef]
    schema: NotRequired[IcebergSchemaV2TypeDef]
    icebergSortOrder: NotRequired[IcebergSortOrderTypeDef]


class IcebergMetadataTypeDef(TypedDict):
    schema: NotRequired[IcebergSchemaTypeDef]
    schemaV2: NotRequired[IcebergSchemaV2TypeDef]
    partitionSpec: NotRequired[IcebergPartitionSpecTypeDef]
    writeOrder: NotRequired[IcebergSortOrderTypeDef]
    properties: NotRequired[Mapping[str, str]]


class TableBucketMaintenanceConfigurationValueTypeDef(TypedDict):
    status: NotRequired[MaintenanceStatusType]
    settings: NotRequired[TableBucketMaintenanceSettingsTypeDef]


class GetTableReplicationStatusResponseTypeDef(TypedDict):
    sourceTableArn: str
    destinations: list[ReplicationDestinationStatusModelTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DataMigrationOverviewTypeDef(TypedDict):
    maintenanceSettings: MaintenanceSettingsTypeDef
    migrationPolicies: MigrationPoliciesTypeDef


class DataMigrationSettingsTypeDef(TypedDict):
    maintenanceSettings: NotRequired[MaintenanceSettingsTypeDef]
    migrationPolicies: NotRequired[MigrationPoliciesTypeDef]


GetTableResponseTypeDef = TypedDict(
    "GetTableResponseTypeDef",
    {
        "name": str,
        "type": TableTypeType,
        "tableARN": str,
        "namespace": list[str],
        "namespaceId": str,
        "versionToken": str,
        "metadataLocation": str,
        "warehouseLocation": str,
        "createdAt": datetime,
        "createdBy": str,
        "managedByService": str,
        "modifiedAt": datetime,
        "modifiedBy": str,
        "ownerAccountId": str,
        "format": Literal["ICEBERG"],
        "tableBucketId": str,
        "managedTableInformation": ManagedTableInformationTypeDef,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class SyncTableMigrationRequestTypeDef(TypedDict):
    roleARN: str
    tableARN: str
    migrationOutput: MigrationOutputConfigurationTypeDef
    reviewMigrationPlan: NotRequired[bool]


class LoggingEnabledTypeDef(TypedDict):
    targetBucket: str
    targetPrefix: str
    targetObjectKeyFormat: TargetObjectKeyFormatTypeDef


class TableBucketReplicationRuleOutputTypeDef(TypedDict):
    destinations: list[ReplicationDestinationTypeDef]


class TableBucketReplicationRuleTypeDef(TypedDict):
    destinations: Sequence[ReplicationDestinationTypeDef]


class TableReplicationRuleOutputTypeDef(TypedDict):
    destinations: list[ReplicationDestinationTypeDef]


class TableReplicationRuleTypeDef(TypedDict):
    destinations: Sequence[ReplicationDestinationTypeDef]


class GetTableRecordExpirationConfigurationResponseTypeDef(TypedDict):
    configuration: TableRecordExpirationConfigurationValueTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PutTableRecordExpirationConfigurationRequestTypeDef(TypedDict):
    tableArn: str
    value: TableRecordExpirationConfigurationValueTypeDef


StorageLensConfigurationOutputTypeDef = TypedDict(
    "StorageLensConfigurationOutputTypeDef",
    {
        "id": str,
        "advancedMetricsCategories": list[StorageLensMetricsCategoryTypeType],
        "isEnabled": bool,
        "include": NotRequired[StorageLensScopeOutputTypeDef],
        "exclude": NotRequired[StorageLensScopeOutputTypeDef],
        "dataExport": NotRequired[StorageLensDataExportTypeDef],
        "awsOrg": NotRequired[StorageLensAwsOrgTypeDef],
        "storageLensArn": NotRequired[str],
    },
)
StorageLensConfigurationTypeDef = TypedDict(
    "StorageLensConfigurationTypeDef",
    {
        "id": str,
        "advancedMetricsCategories": Sequence[StorageLensMetricsCategoryTypeType],
        "isEnabled": bool,
        "include": NotRequired[StorageLensScopeTypeDef],
        "exclude": NotRequired[StorageLensScopeTypeDef],
        "dataExport": NotRequired[StorageLensDataExportTypeDef],
        "awsOrg": NotRequired[StorageLensAwsOrgTypeDef],
        "storageLensArn": NotRequired[str],
    },
)


class GetTableMaintenanceConfigurationResponseTypeDef(TypedDict):
    tableARN: str
    configuration: dict[TableMaintenanceTypeType, TableMaintenanceConfigurationValueTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


PutTableMaintenanceConfigurationRequestTypeDef = TypedDict(
    "PutTableMaintenanceConfigurationRequestTypeDef",
    {
        "tableBucketARN": str,
        "namespace": str,
        "name": str,
        "type": TableMaintenanceTypeType,
        "value": TableMaintenanceConfigurationValueTypeDef,
    },
)


class TableMetadataTypeDef(TypedDict):
    iceberg: NotRequired[IcebergMetadataTypeDef]


class GetTableBucketMaintenanceConfigurationResponseTypeDef(TypedDict):
    tableBucketARN: str
    configuration: dict[
        Literal["icebergUnreferencedFileRemoval"], TableBucketMaintenanceConfigurationValueTypeDef
    ]
    ResponseMetadata: ResponseMetadataTypeDef


PutTableBucketMaintenanceConfigurationRequestTypeDef = TypedDict(
    "PutTableBucketMaintenanceConfigurationRequestTypeDef",
    {
        "tableBucketARN": str,
        "type": Literal["icebergUnreferencedFileRemoval"],
        "value": TableBucketMaintenanceConfigurationValueTypeDef,
    },
)
GetTableMigrationResponseTypeDef = TypedDict(
    "GetTableMigrationResponseTypeDef",
    {
        "migrationId": str,
        "tableBucketARN": str,
        "namespace": str,
        "tableARN": str,
        "name": str,
        "type": MigrationTypeType,
        "state": MigrationStateType,
        "roleARN": str,
        "reviewMigrationPlan": bool,
        "hasValidPlan": bool,
        "createdAt": datetime,
        "stateUpdatedAt": datetime,
        "failureReason": MigrationFailureReasonTypeDef,
        "planningStats": PlanningStatsTypeDef,
        "migrationStats": MigrationStatsTypeDef,
        "sourceType": Literal["glueTable"],
        "source": SourceConfigurationTypeDef,
        "dataMigration": DataMigrationOverviewTypeDef,
        "migrationOutput": MigrationOutputOverviewTypeDef,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class StartTableMigrationRequestTypeDef(TypedDict):
    roleARN: str
    destinationTable: DestinationTableTypeDef
    sourceType: Literal["glueTable"]
    source: SourceConfigurationTypeDef
    migrationOutput: MigrationOutputConfigurationTypeDef
    dataMigration: NotRequired[DataMigrationSettingsTypeDef]
    reviewMigrationPlan: NotRequired[bool]


class TableBucketLoggingStatusTypeDef(TypedDict):
    loggingEnabled: NotRequired[LoggingEnabledTypeDef]


class TableBucketReplicationConfigurationOutputTypeDef(TypedDict):
    role: str
    rules: list[TableBucketReplicationRuleOutputTypeDef]


class TableBucketReplicationConfigurationTypeDef(TypedDict):
    role: str
    rules: Sequence[TableBucketReplicationRuleTypeDef]


class TableReplicationConfigurationOutputTypeDef(TypedDict):
    role: str
    rules: list[TableReplicationRuleOutputTypeDef]


class TableReplicationConfigurationTypeDef(TypedDict):
    role: str
    rules: Sequence[TableReplicationRuleTypeDef]


class GetStorageLensConfigurationResponseTypeDef(TypedDict):
    storageLensConfiguration: StorageLensConfigurationOutputTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


StorageLensConfigurationUnionTypeDef = Union[
    StorageLensConfigurationTypeDef, StorageLensConfigurationOutputTypeDef
]
CreateTableRequestTypeDef = TypedDict(
    "CreateTableRequestTypeDef",
    {
        "tableBucketARN": str,
        "namespace": str,
        "name": str,
        "format": Literal["ICEBERG"],
        "metadata": NotRequired[TableMetadataTypeDef],
        "encryptionConfiguration": NotRequired[EncryptionConfigurationTypeDef],
        "storageClassConfiguration": NotRequired[StorageClassConfigurationTypeDef],
        "tags": NotRequired[Mapping[str, str]],
    },
)


class GetTableBucketLoggingResponseTypeDef(TypedDict):
    tableBucketLoggingStatus: TableBucketLoggingStatusTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PutTableBucketLoggingRequestTypeDef(TypedDict):
    tableBucketARN: str
    tableBucketLoggingStatus: TableBucketLoggingStatusTypeDef


class GetTableBucketReplicationResponseTypeDef(TypedDict):
    versionToken: str
    configuration: TableBucketReplicationConfigurationOutputTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


TableBucketReplicationConfigurationUnionTypeDef = Union[
    TableBucketReplicationConfigurationTypeDef, TableBucketReplicationConfigurationOutputTypeDef
]


class GetTableReplicationResponseTypeDef(TypedDict):
    versionToken: str
    configuration: TableReplicationConfigurationOutputTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


TableReplicationConfigurationUnionTypeDef = Union[
    TableReplicationConfigurationTypeDef, TableReplicationConfigurationOutputTypeDef
]


class PutStorageLensConfigurationRequestTypeDef(TypedDict):
    storageLensId: str
    storageLensConfiguration: StorageLensConfigurationUnionTypeDef
    tags: NotRequired[Mapping[str, str]]


class PutTableBucketReplicationRequestTypeDef(TypedDict):
    tableBucketARN: str
    configuration: TableBucketReplicationConfigurationUnionTypeDef
    versionToken: NotRequired[str]


class PutTableReplicationRequestTypeDef(TypedDict):
    tableArn: str
    configuration: TableReplicationConfigurationUnionTypeDef
    versionToken: NotRequired[str]
