"""
Type annotations for backup-external service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_backup_external.type_defs import NotificationTypeDef

    data: NotificationTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from .literals import (
    AgentPlatformType,
    ApplianceEnvironmentTypeType,
    ApplianceHealthStatusType,
    ApplianceManagementStatusType,
    ApplianceOperationModeForUpdateType,
    ApplianceOperationModeType,
    DiskStatusType,
    DiskTypeType,
    MssqlDatabaseRecoveryModelType,
    NasProtocolType,
    NodeHealthStatusType,
    NodeManagementStatusType,
    ResourceProviderAgentComplianceStatusType,
    ResourceProviderAgentUpgradeStatusType,
    ResourceProviderStatusType,
    ResourceProviderTypeType,
    ResourceTargetConfigurationSourceType,
    ResourceTargetStatusType,
    ResourceTargetTypeType,
    ServerFilesystemBackupConsistencyType,
    SizingIntervalUnitType,
    SizingNasDataProfileType,
    SizingNodeTypeType,
    VmwareVmBackupConsistencyType,
)

if sys.version_info >= (3, 12):
    from typing import NotRequired, TypedDict
else:
    from typing_extensions import NotRequired, TypedDict


__all__ = (
    "ApplianceListMemberTypeDef",
    "ApplianceNetworkConfigurationForCreateTypeDef",
    "ApplianceNetworkConfigurationForGetApplianceTypeDef",
    "ApplianceNetworkConfigurationForUpdateTypeDef",
    "ApplianceNodeListMemberTypeDef",
    "AssociateDiskInputTypeDef",
    "CreateApplianceInputTypeDef",
    "CreateApplianceOutputTypeDef",
    "CreateResourceProviderInputTypeDef",
    "CreateResourceProviderOutputTypeDef",
    "DeleteApplianceInputTypeDef",
    "DeleteApplianceOutputTypeDef",
    "DeleteNodeInputTypeDef",
    "DeleteNodeOutputTypeDef",
    "DeleteResourceProviderInputTypeDef",
    "DeleteResourceTargetInputTypeDef",
    "GetActivationCredentialsInputTypeDef",
    "GetActivationCredentialsOutputTypeDef",
    "GetAgentDownloadInputTypeDef",
    "GetAgentDownloadOutputTypeDef",
    "GetAgentUpgradeSettingsInputTypeDef",
    "GetAgentUpgradeSettingsOutputTypeDef",
    "GetApplianceInputTypeDef",
    "GetApplianceOutputTypeDef",
    "GetApplianceSizingRecommendationInputTypeDef",
    "GetApplianceSizingRecommendationOutputTypeDef",
    "GetNodeInputTypeDef",
    "GetNodeOutputTypeDef",
    "GetResourceProviderInputTypeDef",
    "GetResourceProviderOutputTypeDef",
    "GetResourceTargetInputTypeDef",
    "GetResourceTargetOutputTypeDef",
    "ListAppliancesInputPaginateTypeDef",
    "ListAppliancesInputTypeDef",
    "ListAppliancesOutputTypeDef",
    "ListDisksDiskSummaryTypeDef",
    "ListDisksInputPaginateTypeDef",
    "ListDisksInputTypeDef",
    "ListDisksOutputTypeDef",
    "ListNodesInputPaginateTypeDef",
    "ListNodesInputTypeDef",
    "ListNodesOutputTypeDef",
    "ListResourceProvidersInputPaginateTypeDef",
    "ListResourceProvidersInputTypeDef",
    "ListResourceProvidersOutputTypeDef",
    "ListResourceTargetsInputPaginateTypeDef",
    "ListResourceTargetsInputTypeDef",
    "ListResourceTargetsOutputTypeDef",
    "ListTagsInputTypeDef",
    "ListTagsOutputTypeDef",
    "NotificationTypeDef",
    "PaginatorConfigTypeDef",
    "PutAgentUpgradeSettingsInputTypeDef",
    "ResourceProviderConfigurationForMssqlServerTypeDef",
    "ResourceProviderConfigurationForNasShareTypeDef",
    "ResourceProviderConfigurationForOracledbClusterTypeDef",
    "ResourceProviderConfigurationForOracledbServerTypeDef",
    "ResourceProviderConfigurationForServerHostTypeDef",
    "ResourceProviderConfigurationForVmwareEsxiTypeDef",
    "ResourceProviderConfigurationForVmwareVcenterTypeDef",
    "ResourceProviderConfigurationTypeDef",
    "ResourceProviderListItemTypeDef",
    "ResourceProviderMetadataForMssqlServerTypeDef",
    "ResourceProviderMetadataForOracledbClusterTypeDef",
    "ResourceProviderMetadataForOracledbServerTypeDef",
    "ResourceProviderMetadataForServerHostTypeDef",
    "ResourceProviderMetadataTypeDef",
    "ResourceTargetConfigurationForMssqlDatabaseTypeDef",
    "ResourceTargetConfigurationForNasFilesystemTypeDef",
    "ResourceTargetConfigurationForOracledbDatabaseTypeDef",
    "ResourceTargetConfigurationForServerFilesystemTypeDef",
    "ResourceTargetConfigurationForVmwareVmTypeDef",
    "ResourceTargetConfigurationTypeDef",
    "ResourceTargetConfigurationsTypeDef",
    "ResourceTargetListItemTypeDef",
    "ResourceTargetMetadataForMssqlDatabaseTypeDef",
    "ResourceTargetMetadataForOracledbDatabaseTypeDef",
    "ResourceTargetMetadataForVmwareVmTypeDef",
    "ResourceTargetMetadataTypeDef",
    "ResponseMetadataTypeDef",
    "ServerFilesystemPostBackupScriptTypeDef",
    "ServerFilesystemPreBackupScriptTypeDef",
    "SizingBackupConfigurationTypeDef",
    "SizingBackupRuleTypeDef",
    "SizingDatabaseBackupConfigurationTypeDef",
    "SizingNasBackupConfigurationTypeDef",
    "SizingProjectionTypeDef",
    "SizingStandardBackupConfigurationTypeDef",
    "SizingWorkloadTypeDef",
    "StartResourceProviderAgentUpgradeInputTypeDef",
    "StartResourceProviderAgentUpgradeOutputTypeDef",
    "StartResourceProviderMigrationInputTypeDef",
    "StartResourceProviderMigrationOutputTypeDef",
    "StartResourceProviderSyncInputTypeDef",
    "StartResourceProviderSyncOutputTypeDef",
    "TagResourceInputTypeDef",
    "UntagResourceInputTypeDef",
    "UpdateApplianceInputTypeDef",
    "UpdateApplianceOutputTypeDef",
    "UpdateResourceProviderInputTypeDef",
    "UpdateResourceTargetInputTypeDef",
    "VerifiedApplianceNodeListMemberTypeDef",
    "VerifyNodesInputTypeDef",
    "VerifyNodesOutputTypeDef",
)


class NotificationTypeDef(TypedDict):
    Message: str


class ApplianceNetworkConfigurationForCreateTypeDef(TypedDict):
    SubnetGateway: str
    SubnetMask: str
    DnsServers: Sequence[str]
    NtpServers: Sequence[str]
    DomainName: NotRequired[str]
    SearchDomains: NotRequired[Sequence[str]]


class ApplianceNetworkConfigurationForGetApplianceTypeDef(TypedDict):
    SubnetGateway: str
    SubnetMask: str
    DomainName: NotRequired[str]
    SearchDomains: NotRequired[list[str]]
    DnsServers: NotRequired[list[str]]
    NtpServers: NotRequired[list[str]]


class ApplianceNetworkConfigurationForUpdateTypeDef(TypedDict):
    DomainName: NotRequired[str]
    SearchDomains: NotRequired[Sequence[str]]
    DnsServers: NotRequired[Sequence[str]]
    NtpServers: NotRequired[Sequence[str]]


class AssociateDiskInputTypeDef(TypedDict):
    ApplianceArn: str
    NodeArn: str
    DiskIdentifier: str
    DiskType: DiskTypeType


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class DeleteApplianceInputTypeDef(TypedDict):
    ApplianceArn: str
    Force: NotRequired[bool]


class DeleteNodeInputTypeDef(TypedDict):
    ApplianceArn: str
    NodeArn: str


class DeleteResourceProviderInputTypeDef(TypedDict):
    Arn: str


class DeleteResourceTargetInputTypeDef(TypedDict):
    Arn: str


class GetActivationCredentialsInputTypeDef(TypedDict):
    ApplianceArn: str


class GetAgentDownloadInputTypeDef(TypedDict):
    ApplianceArn: str
    Platform: AgentPlatformType


class GetAgentUpgradeSettingsInputTypeDef(TypedDict):
    ApplianceArn: str


class GetApplianceInputTypeDef(TypedDict):
    ApplianceArn: str


class SizingProjectionTypeDef(TypedDict):
    Year: int
    RequiredNodeCount: int
    DataStorageSizeTiBPerNode: float
    MetadataStorageSizeTiBPerNode: float


class GetNodeInputTypeDef(TypedDict):
    ApplianceArn: str
    NodeArn: str


class GetResourceProviderInputTypeDef(TypedDict):
    Arn: str


class GetResourceTargetInputTypeDef(TypedDict):
    Arn: str


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListAppliancesInputTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListDisksDiskSummaryTypeDef(TypedDict):
    DiskIdentifier: str
    DevicePath: str
    SizeInBytes: int
    Status: DiskStatusType
    AssociatedAt: NotRequired[datetime]
    DiskType: NotRequired[DiskTypeType]


class ListDisksInputTypeDef(TypedDict):
    ApplianceArn: str
    NodeArn: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListNodesInputTypeDef(TypedDict):
    ApplianceArn: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListResourceProvidersInputTypeDef(TypedDict):
    ApplianceArn: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    ResourceProviderType: NotRequired[ResourceProviderTypeType]


class ResourceProviderListItemTypeDef(TypedDict):
    ApplianceArn: str
    Arn: str
    CreatedAt: datetime
    ProviderType: ResourceProviderTypeType
    Status: ResourceProviderStatusType
    AgentComplianceStatus: NotRequired[ResourceProviderAgentComplianceStatusType]
    AgentUpgradeStatus: NotRequired[ResourceProviderAgentUpgradeStatusType]
    AgentUpgradeStatusMessage: NotRequired[str]
    AgentVersionCurrent: NotRequired[str]
    AgentVersionLatest: NotRequired[str]
    LastSyncStartedAt: NotRequired[datetime]
    LastSyncCompletedAt: NotRequired[datetime]
    Name: NotRequired[str]
    SecretConfigurationArn: NotRequired[str]
    StatusMessage: NotRequired[str]
    UpdatedAt: NotRequired[datetime]


class ListResourceTargetsInputTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    ResourceProviderArn: NotRequired[str]
    ResourceTargetType: NotRequired[ResourceTargetTypeType]


class ResourceTargetListItemTypeDef(TypedDict):
    Arn: str
    CreatedAt: datetime
    ProviderArn: str
    ProviderType: ResourceProviderTypeType
    Status: ResourceTargetStatusType
    TargetType: ResourceTargetTypeType
    ExternalIdentifier: NotRequired[str]
    ExternalName: NotRequired[str]
    LastSyncedAt: NotRequired[datetime]
    Name: NotRequired[str]
    StatusMessage: NotRequired[str]
    UpdatedAt: NotRequired[datetime]


class ListTagsInputTypeDef(TypedDict):
    ResourceArn: str


class PutAgentUpgradeSettingsInputTypeDef(TypedDict):
    ApplianceArn: str
    EnableAutoUpgrade: bool
    StartHourUtc: NotRequired[int]
    EndHourUtc: NotRequired[int]


class ResourceProviderConfigurationForMssqlServerTypeDef(TypedDict):
    Endpoint: str


ResourceProviderConfigurationForNasShareTypeDef = TypedDict(
    "ResourceProviderConfigurationForNasShareTypeDef",
    {
        "SharePath": str,
        "Protocol": NasProtocolType,
    },
)


class ResourceProviderConfigurationForOracledbClusterTypeDef(TypedDict):
    Endpoint: str
    AlternativeEndpoint: NotRequired[str]


class ResourceProviderConfigurationForOracledbServerTypeDef(TypedDict):
    Endpoint: str


class ResourceProviderConfigurationForServerHostTypeDef(TypedDict):
    Endpoint: str


class ResourceProviderConfigurationForVmwareEsxiTypeDef(TypedDict):
    Endpoint: str
    MaxConcurrentStreamsPerDatastore: NotRequired[int]
    MinFreeDatastoreSpaceForBackupPercentage: NotRequired[float]
    MinFreeDatastoreSpaceForBackupGB: NotRequired[float]


class ResourceProviderConfigurationForVmwareVcenterTypeDef(TypedDict):
    Endpoint: str
    MaxConcurrentStreamsPerDatastore: NotRequired[int]
    MinFreeDatastoreSpaceForBackupPercentage: NotRequired[float]
    MinFreeDatastoreSpaceForBackupGB: NotRequired[float]
    MaxConcurrentVmBackups: NotRequired[int]


class ResourceProviderMetadataForMssqlServerTypeDef(TypedDict):
    DatabaseCount: NotRequired[int]
    InstanceCount: NotRequired[int]
    OsName: NotRequired[str]
    OsType: NotRequired[str]


class ResourceProviderMetadataForOracledbClusterTypeDef(TypedDict):
    ClusterNodeCount: NotRequired[int]
    DatabaseCount: NotRequired[int]


class ResourceProviderMetadataForOracledbServerTypeDef(TypedDict):
    DatabaseCount: NotRequired[int]
    OsName: NotRequired[str]
    SoftwareVersion: NotRequired[str]


class ResourceProviderMetadataForServerHostTypeDef(TypedDict):
    LogicalSizeInBytes: NotRequired[int]
    OsName: NotRequired[str]
    OsType: NotRequired[str]


class ResourceTargetConfigurationForMssqlDatabaseTypeDef(TypedDict):
    FullBackupAfterDays: int
    IsCopyOnlyFull: bool
    FullBackupAfterScheduleExpression: NotRequired[str]
    BackupStreamCount: NotRequired[int]
    LogBackupFrequencyInMinutes: NotRequired[int]


class ResourceTargetConfigurationForNasFilesystemTypeDef(TypedDict):
    AllowUnencryptedDataTransfer: bool


class ResourceTargetConfigurationForOracledbDatabaseTypeDef(TypedDict):
    FullBackupAfterDays: int
    FullBackupAfterScheduleExpression: NotRequired[str]
    BackupChannelCount: NotRequired[int]
    BackupNodeHostName: NotRequired[str]
    LogBackupFrequencyInMinutes: NotRequired[int]
    LogRetentionOnHostInHours: NotRequired[int]


class ServerFilesystemPostBackupScriptTypeDef(TypedDict):
    ScriptPath: str
    ScriptParams: NotRequired[str]
    TimeoutInMinutes: NotRequired[int]


class ServerFilesystemPreBackupScriptTypeDef(TypedDict):
    ContinueBackupOnScriptFailure: bool
    ScriptPath: str
    ScriptParams: NotRequired[str]
    TimeoutInMinutes: NotRequired[int]


class ResourceTargetConfigurationForVmwareVmTypeDef(TypedDict):
    BackupConsistency: NotRequired[VmwareVmBackupConsistencyType]


class ResourceTargetMetadataForMssqlDatabaseTypeDef(TypedDict):
    CompatibilityLevel: NotRequired[str]
    DatabaseName: NotRequired[str]
    DatabaseIdentifier: NotRequired[str]
    FilestreamStatus: NotRequired[str]
    InstanceName: NotRequired[str]
    IsSystemDb: NotRequired[bool]
    LogicalSizeInBytes: NotRequired[int]
    RecoveryModel: NotRequired[MssqlDatabaseRecoveryModelType]
    SoftwareVersion: NotRequired[str]
    TransparentDataEncryptionEnabled: NotRequired[bool]


class ResourceTargetMetadataForOracledbDatabaseTypeDef(TypedDict):
    DatabaseName: NotRequired[str]
    DatabaseIdentifier: NotRequired[str]
    LogicalSizeInBytes: NotRequired[int]
    SoftwareVersion: NotRequired[str]
    TransparentDataEncryptionEnabled: NotRequired[bool]


class ResourceTargetMetadataForVmwareVmTypeDef(TypedDict):
    GuestOsType: NotRequired[str]
    IpAddress: NotRequired[str]
    LogicalSizeInBytes: NotRequired[int]
    ResourcePoolPath: NotRequired[str]
    VirtualHardwareVersion: NotRequired[str]
    VmFolderPath: NotRequired[str]
    VmName: NotRequired[str]
    VmMoId: NotRequired[str]
    VmwareToolsStatus: NotRequired[str]


class SizingBackupRuleTypeDef(TypedDict):
    Frequency: NotRequired[int]
    FrequencyUnit: NotRequired[SizingIntervalUnitType]
    DeleteAfterDays: NotRequired[int]
    EnableContinuousBackup: NotRequired[bool]
    LogBackupFrequencyInMinutes: NotRequired[int]


class StartResourceProviderAgentUpgradeInputTypeDef(TypedDict):
    Arn: str


class StartResourceProviderMigrationInputTypeDef(TypedDict):
    Arn: str
    DestinationApplianceArn: str


class StartResourceProviderSyncInputTypeDef(TypedDict):
    Arn: str


class TagResourceInputTypeDef(TypedDict):
    ResourceArn: str
    Tags: Mapping[str, str]


class UntagResourceInputTypeDef(TypedDict):
    ResourceArn: str
    TagKeys: Sequence[str]


class VerifiedApplianceNodeListMemberTypeDef(TypedDict):
    NodeArn: str
    NodeManagementStatus: NodeManagementStatusType


class VerifyNodesInputTypeDef(TypedDict):
    ApplianceArn: str
    NodeArns: Sequence[str]


class ApplianceListMemberTypeDef(TypedDict):
    ApplianceArn: str
    ApplianceName: str
    EnvironmentType: ApplianceEnvironmentTypeType
    ApplianceManagementStatus: ApplianceManagementStatusType
    ApplianceOperationMode: ApplianceOperationModeType
    CreatedAt: datetime
    HealthStatus: NotRequired[ApplianceHealthStatusType]
    Notifications: NotRequired[list[NotificationTypeDef]]
    DeletedAt: NotRequired[datetime]
    PatchedAt: NotRequired[datetime]


class ApplianceNodeListMemberTypeDef(TypedDict):
    ApplianceArn: str
    NodeArn: str
    IpAddress: str
    EnvironmentType: ApplianceEnvironmentTypeType
    NodeManagementStatus: NodeManagementStatusType
    CreatedAt: datetime
    HealthStatus: NotRequired[NodeHealthStatusType]
    Notifications: NotRequired[list[NotificationTypeDef]]
    DeletedAt: NotRequired[datetime]
    SoftwareVersion: NotRequired[str]


class CreateApplianceInputTypeDef(TypedDict):
    ApplianceName: str
    EnvironmentType: ApplianceEnvironmentTypeType
    ApplianceIamRoleArn: str
    NodeFaultTolerance: int
    NetworkConfiguration: ApplianceNetworkConfigurationForCreateTypeDef
    ClientToken: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class UpdateApplianceInputTypeDef(TypedDict):
    ApplianceArn: str
    ApplianceName: NotRequired[str]
    ApplianceIamRoleArn: NotRequired[str]
    NodeFaultTolerance: NotRequired[int]
    NetworkConfiguration: NotRequired[ApplianceNetworkConfigurationForUpdateTypeDef]
    ApplianceOperationMode: NotRequired[ApplianceOperationModeForUpdateType]


class CreateApplianceOutputTypeDef(TypedDict):
    ApplianceArn: str
    CreatedAt: datetime
    Image: str
    AwsOvaImageRootCertificateDownloadUrl: str
    ActivationToken: str
    ActivationTokenExpiresAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class CreateResourceProviderOutputTypeDef(TypedDict):
    Arn: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteApplianceOutputTypeDef(TypedDict):
    ApplianceArn: str
    ApplianceManagementStatus: ApplianceManagementStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteNodeOutputTypeDef(TypedDict):
    ApplianceArn: str
    NodeArn: str
    NodeManagementStatus: NodeManagementStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class GetActivationCredentialsOutputTypeDef(TypedDict):
    Image: str
    AwsOvaImageRootCertificateDownloadUrl: str
    ActivationTokenExpiresAt: datetime
    ActivationToken: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetAgentDownloadOutputTypeDef(TypedDict):
    AgentDownloadUrl: str
    AgentVersion: str
    SigningCertificateDownloadUrl: str
    AgentCertificateBundleDownloadUrl: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetAgentUpgradeSettingsOutputTypeDef(TypedDict):
    EnableAutoUpgrade: bool
    StartHourUtc: int
    EndHourUtc: int
    ResponseMetadata: ResponseMetadataTypeDef


class GetApplianceOutputTypeDef(TypedDict):
    ApplianceArn: str
    ApplianceName: str
    EnvironmentType: ApplianceEnvironmentTypeType
    ApplianceIamRoleArn: str
    NodeFaultTolerance: int
    NetworkConfiguration: ApplianceNetworkConfigurationForGetApplianceTypeDef
    ApplianceManagementStatus: ApplianceManagementStatusType
    ApplianceOperationMode: ApplianceOperationModeType
    HealthStatus: ApplianceHealthStatusType
    Notifications: list[NotificationTypeDef]
    CreatedAt: datetime
    DeletedAt: datetime
    PatchedAt: datetime
    SoftwareVersion: str
    Tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class GetNodeOutputTypeDef(TypedDict):
    ApplianceArn: str
    NodeArn: str
    IpAddress: str
    EnvironmentType: ApplianceEnvironmentTypeType
    NodeManagementStatus: NodeManagementStatusType
    HealthStatus: NodeHealthStatusType
    Notifications: list[NotificationTypeDef]
    CreatedAt: datetime
    DeletedAt: datetime
    SoftwareVersion: str
    Tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class ListTagsOutputTypeDef(TypedDict):
    Tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class StartResourceProviderAgentUpgradeOutputTypeDef(TypedDict):
    UpgradeStartedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class StartResourceProviderMigrationOutputTypeDef(TypedDict):
    MigrationStartedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class StartResourceProviderSyncOutputTypeDef(TypedDict):
    SyncStartedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateApplianceOutputTypeDef(TypedDict):
    ApplianceArn: str
    ApplianceName: str
    ApplianceOperationMode: ApplianceOperationModeType
    ResponseMetadata: ResponseMetadataTypeDef


class GetApplianceSizingRecommendationOutputTypeDef(TypedDict):
    Projections: list[SizingProjectionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ListAppliancesInputPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDisksInputPaginateTypeDef(TypedDict):
    ApplianceArn: str
    NodeArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListNodesInputPaginateTypeDef(TypedDict):
    ApplianceArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListResourceProvidersInputPaginateTypeDef(TypedDict):
    ApplianceArn: NotRequired[str]
    ResourceProviderType: NotRequired[ResourceProviderTypeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListResourceTargetsInputPaginateTypeDef(TypedDict):
    ResourceProviderArn: NotRequired[str]
    ResourceTargetType: NotRequired[ResourceTargetTypeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDisksOutputTypeDef(TypedDict):
    Disks: list[ListDisksDiskSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListResourceProvidersOutputTypeDef(TypedDict):
    Items: list[ResourceProviderListItemTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListResourceTargetsOutputTypeDef(TypedDict):
    Items: list[ResourceTargetListItemTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ResourceProviderConfigurationTypeDef(TypedDict):
    MssqlServer: NotRequired[ResourceProviderConfigurationForMssqlServerTypeDef]
    NasShare: NotRequired[ResourceProviderConfigurationForNasShareTypeDef]
    OracledbServer: NotRequired[ResourceProviderConfigurationForOracledbServerTypeDef]
    OracledbCluster: NotRequired[ResourceProviderConfigurationForOracledbClusterTypeDef]
    ServerHost: NotRequired[ResourceProviderConfigurationForServerHostTypeDef]
    VmwareEsxi: NotRequired[ResourceProviderConfigurationForVmwareEsxiTypeDef]
    VmwareVcenter: NotRequired[ResourceProviderConfigurationForVmwareVcenterTypeDef]


class ResourceProviderMetadataTypeDef(TypedDict):
    MssqlServer: NotRequired[ResourceProviderMetadataForMssqlServerTypeDef]
    NasShare: NotRequired[dict[str, Any]]
    OracledbServer: NotRequired[ResourceProviderMetadataForOracledbServerTypeDef]
    OracledbCluster: NotRequired[ResourceProviderMetadataForOracledbClusterTypeDef]
    ServerHost: NotRequired[ResourceProviderMetadataForServerHostTypeDef]
    VmwareEsxi: NotRequired[dict[str, Any]]
    VmwareVcenter: NotRequired[dict[str, Any]]


class ResourceTargetConfigurationForServerFilesystemTypeDef(TypedDict):
    BackupConsistency: NotRequired[ServerFilesystemBackupConsistencyType]
    PostBackupScript: NotRequired[ServerFilesystemPostBackupScriptTypeDef]
    PreBackupScript: NotRequired[ServerFilesystemPreBackupScriptTypeDef]


class ResourceTargetMetadataTypeDef(TypedDict):
    MssqlDatabase: NotRequired[ResourceTargetMetadataForMssqlDatabaseTypeDef]
    NasFilesystem: NotRequired[dict[str, Any]]
    OracledbDatabase: NotRequired[ResourceTargetMetadataForOracledbDatabaseTypeDef]
    ServerFilesystem: NotRequired[dict[str, Any]]
    VmwareVm: NotRequired[ResourceTargetMetadataForVmwareVmTypeDef]


class SizingDatabaseBackupConfigurationTypeDef(TypedDict):
    BackupRules: Sequence[SizingBackupRuleTypeDef]
    FullBackupAfterDays: int
    LogChangeRatePercent: NotRequired[float]


class SizingNasBackupConfigurationTypeDef(TypedDict):
    DataProfile: SizingNasDataProfileType
    InitialFileCountInMillions: float
    BackupRules: Sequence[SizingBackupRuleTypeDef]


class SizingStandardBackupConfigurationTypeDef(TypedDict):
    BackupRules: Sequence[SizingBackupRuleTypeDef]


class VerifyNodesOutputTypeDef(TypedDict):
    VerifiedNodes: list[VerifiedApplianceNodeListMemberTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ListAppliancesOutputTypeDef(TypedDict):
    Appliances: list[ApplianceListMemberTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListNodesOutputTypeDef(TypedDict):
    Nodes: list[ApplianceNodeListMemberTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ResourceTargetConfigurationTypeDef(TypedDict):
    MssqlDatabase: NotRequired[ResourceTargetConfigurationForMssqlDatabaseTypeDef]
    NasFilesystem: NotRequired[ResourceTargetConfigurationForNasFilesystemTypeDef]
    OracledbDatabase: NotRequired[ResourceTargetConfigurationForOracledbDatabaseTypeDef]
    ServerFilesystem: NotRequired[ResourceTargetConfigurationForServerFilesystemTypeDef]
    VmwareVm: NotRequired[ResourceTargetConfigurationForVmwareVmTypeDef]


class ResourceTargetConfigurationsTypeDef(TypedDict):
    MssqlDatabase: NotRequired[ResourceTargetConfigurationForMssqlDatabaseTypeDef]
    NasFilesystem: NotRequired[ResourceTargetConfigurationForNasFilesystemTypeDef]
    OracledbDatabase: NotRequired[ResourceTargetConfigurationForOracledbDatabaseTypeDef]
    ServerFilesystem: NotRequired[ResourceTargetConfigurationForServerFilesystemTypeDef]
    VmwareVm: NotRequired[ResourceTargetConfigurationForVmwareVmTypeDef]


class SizingBackupConfigurationTypeDef(TypedDict):
    VmwareVm: NotRequired[SizingStandardBackupConfigurationTypeDef]
    MssqlDatabase: NotRequired[SizingDatabaseBackupConfigurationTypeDef]
    OracleDatabase: NotRequired[SizingDatabaseBackupConfigurationTypeDef]
    Nas: NotRequired[SizingNasBackupConfigurationTypeDef]
    PhysicalServer: NotRequired[SizingStandardBackupConfigurationTypeDef]


class GetResourceTargetOutputTypeDef(TypedDict):
    Arn: str
    CreatedAt: datetime
    ExternalIdentifier: str
    ExternalName: str
    LastSyncedAt: datetime
    Name: str
    ProviderArn: str
    ProviderType: ResourceProviderTypeType
    Status: ResourceTargetStatusType
    StatusMessage: str
    TargetConfiguration: ResourceTargetConfigurationTypeDef
    TargetConfigurationSource: ResourceTargetConfigurationSourceType
    TargetMetadata: ResourceTargetMetadataTypeDef
    TargetType: ResourceTargetTypeType
    UpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateResourceTargetInputTypeDef(TypedDict):
    Arn: str
    Name: NotRequired[str]
    TargetConfiguration: NotRequired[ResourceTargetConfigurationTypeDef]
    TargetConfigurationSource: NotRequired[ResourceTargetConfigurationSourceType]


class CreateResourceProviderInputTypeDef(TypedDict):
    ApplianceArn: str
    ProviderConfiguration: ResourceProviderConfigurationTypeDef
    ProviderType: ResourceProviderTypeType
    TargetConfiguration: ResourceTargetConfigurationsTypeDef
    ClientToken: NotRequired[str]
    Name: NotRequired[str]
    SecretConfigurationArn: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]
    TargetTagsOnCreate: NotRequired[Mapping[str, str]]
    TargetTagKeysToSync: NotRequired[Sequence[str]]
    AutoDeleteNotFoundTargetsAfterDays: NotRequired[int]


class GetResourceProviderOutputTypeDef(TypedDict):
    AgentComplianceStatus: ResourceProviderAgentComplianceStatusType
    AgentUpgradeStatus: ResourceProviderAgentUpgradeStatusType
    AgentUpgradeStatusMessage: str
    AgentVersionCurrent: str
    AgentVersionLatest: str
    ApplianceArn: str
    Arn: str
    CreatedAt: datetime
    LastSyncStartedAt: datetime
    LastSyncCompletedAt: datetime
    Name: str
    ProviderConfiguration: ResourceProviderConfigurationTypeDef
    ProviderMetadata: ResourceProviderMetadataTypeDef
    ProviderType: ResourceProviderTypeType
    SecretConfigurationArn: str
    Status: ResourceProviderStatusType
    StatusMessage: str
    TargetConfiguration: ResourceTargetConfigurationsTypeDef
    TargetTagsOnCreate: dict[str, str]
    TargetTagKeysToSync: list[str]
    AutoDeleteNotFoundTargetsAfterDays: int
    UpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateResourceProviderInputTypeDef(TypedDict):
    Arn: str
    Name: NotRequired[str]
    ProviderConfiguration: NotRequired[ResourceProviderConfigurationTypeDef]
    SecretConfigurationArn: NotRequired[str]
    TargetConfiguration: NotRequired[ResourceTargetConfigurationsTypeDef]
    TargetTagsOnCreate: NotRequired[Mapping[str, str]]
    TargetTagKeysToSync: NotRequired[Sequence[str]]
    AutoDeleteNotFoundTargetsAfterDays: NotRequired[int]


class SizingWorkloadTypeDef(TypedDict):
    InitialSizeTiB: float
    ChangeRatePercent: float
    AnnualGrowthRatePercent: float
    BackupConfiguration: SizingBackupConfigurationTypeDef
    CompletionWindowMinutes: NotRequired[int]
    EnableCopyToCloud: NotRequired[bool]


class GetApplianceSizingRecommendationInputTypeDef(TypedDict):
    Workloads: Sequence[SizingWorkloadTypeDef]
    ProjectionYears: int
    NodeType: SizingNodeTypeType
    NodeFaultTolerance: NotRequired[int]
