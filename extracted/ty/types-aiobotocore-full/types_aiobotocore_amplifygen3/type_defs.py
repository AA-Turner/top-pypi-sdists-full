"""
Type annotations for amplifygen3 service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_amplifygen3/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_amplifygen3.type_defs import AcceptForkPullRequestDeploymentRequestTypeDef

    data: AcceptForkPullRequestDeploymentRequestTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Union

from .literals import (
    AccessControlGrantTypeType,
    AccessControlScopeType,
    AccessControlStatusType,
    AccessControlTokenTypeType,
    AccessRuleOperatorType,
    AliasTypeType,
    ApiKeyStatusType,
    AppEnvironmentTypeType,
    BackendStatusType,
    BranchStatusType,
    CertificateStatusType,
    CloudWatchLogsDeliveryStatusType,
    ConnectionTypeType,
    DatabaseCloudWatchLogsDeliveryStatusType,
    DatabaseS3DeliveryStatusType,
    DeploymentStatusReasonCodeType,
    DeploymentStatusType,
    DeploymentStepStatusType,
    DeploymentTriggerEventType,
    DnsManagementTypeType,
    DnsRecordPurposeType,
    DnsRecordTypeType,
    DomainAssociationStatusType,
    DomainConnectStatusType,
    DomainStatusReasonCodeType,
    EnvironmentAliasRoutingModeType,
    EnvironmentRolePermissionModeType,
    EnvironmentTypeType,
    EnvironmentVariableScopeType,
    EnvironmentVariableTypeType,
    ForkPullRequestAcceptanceOutcomeType,
    GitProviderType,
    GradualRolloutStatusType,
    IdentityProviderStatusType,
    NetworkConnectorStatusType,
    OwnershipVerificationStatusType,
    PlanTierType,
    ProviderTypeType,
    PublishableKeyActionType,
    RedirectStatusCodeType,
    RefreshTokenStrategyType,
    RolloutPresetType,
    S3DeliveryStatusType,
    SkewProtectionStatusType,
    SourceTypeType,
    ViolationCodeType,
    WafCloudWatchLogsDeliveryStatusType,
    WafLogScopeType,
    WafS3DeliveryStatusType,
    WafStatusReasonCodeType,
    WafStatusType,
)

if sys.version_info >= (3, 12):
    from typing import NotRequired, TypedDict
else:
    from typing_extensions import NotRequired, TypedDict


__all__ = (
    "AcceptForkPullRequestDeploymentRequestTypeDef",
    "AcceptForkPullRequestDeploymentResponseTypeDef",
    "AccessControlRuleOutputTypeDef",
    "AccessControlRuleTypeDef",
    "AccessControlRuleUnionTypeDef",
    "AccessControlSummaryTypeDef",
    "AccessLogConfigRequestTypeDef",
    "AccessLogConfigTypeDef",
    "AccessRuleConditionTypeDef",
    "AliasRoutingTypeDef",
    "AliasSummaryTypeDef",
    "ApiKeySummaryTypeDef",
    "AppBackendRequestTypeDef",
    "AppBackendTypeDef",
    "AppBuildConfigRequestTypeDef",
    "AppBuildConfigTypeDef",
    "AppGitHubSourceRequestTypeDef",
    "AppGitHubSourceTypeDef",
    "AppGitLabSourceRequestTypeDef",
    "AppGitLabSourceTypeDef",
    "AppLimitTypeDef",
    "AppSourceConfigRequestTypeDef",
    "AppSourceConfigTypeDef",
    "AppSummaryTypeDef",
    "AppUpdateBuildConfigRequestTypeDef",
    "AppUpdateGitHubSourceRequestTypeDef",
    "AppUpdateGitLabSourceRequestTypeDef",
    "AppUpdateSourceConfigRequestTypeDef",
    "AppUpdateWebConfigRequestTypeDef",
    "AppWebConfigRequestTypeDef",
    "AppWebConfigTypeDef",
    "BackendDatabaseUsageTypeDef",
    "BedrockConfigurationTypeDef",
    "BranchBackendTypeDef",
    "BranchDatabaseConfigurationTypeDef",
    "BranchDatabaseConnectionTypeDef",
    "BranchDatabaseUsageTypeDef",
    "BranchSummaryTypeDef",
    "BuildStepTypeDef",
    "CancelGradualRolloutRequestTypeDef",
    "CloudWatchLogsDeliveryConfigRequestTypeDef",
    "CloudWatchLogsDeliveryConfigTypeDef",
    "ConnectorReferenceSummaryTypeDef",
    "CreateAppRequestTypeDef",
    "CreateAppResponseTypeDef",
    "CreateDeploymentRequestTypeDef",
    "CreateDeploymentResponseTypeDef",
    "CreateDomainAssociationRequestTypeDef",
    "CreateDomainAssociationResponseTypeDef",
    "CreateEnvironmentRequestTypeDef",
    "CreateEnvironmentResponseTypeDef",
    "CreateIntegrationConfigurationRequestTypeDef",
    "CreateIntegrationConfigurationResponseTypeDef",
    "CreateIntegrationConnectionRequestTypeDef",
    "CreateIntegrationConnectionResponseTypeDef",
    "CreateNetworkConnectorRequestTypeDef",
    "CreateNetworkConnectorResponseTypeDef",
    "CreateSourceUploadRequestTypeDef",
    "CreateSourceUploadResponseTypeDef",
    "CustomConfigurationTypeDef",
    "DatabaseCloudWatchLogsDeliveryConfigRequestTypeDef",
    "DatabaseCloudWatchLogsDeliveryConfigTypeDef",
    "DatabaseConfigRequestTypeDef",
    "DatabaseConfigTypeDef",
    "DatabaseLogConfigRequestTypeDef",
    "DatabaseLogConfigTypeDef",
    "DatabaseS3DeliveryConfigRequestTypeDef",
    "DatabaseS3DeliveryConfigTypeDef",
    "DefaultEnvironmentConfigurationTypeDef",
    "DeleteAliasRequestTypeDef",
    "DeleteAppRequestTypeDef",
    "DeleteBackendFromAppRequestTypeDef",
    "DeleteBranchRequestTypeDef",
    "DeleteDeploymentRequestTypeDef",
    "DeleteDomainAssociationRequestTypeDef",
    "DeleteDomainAssociationResponseTypeDef",
    "DeleteEnvironmentRequestTypeDef",
    "DeleteEnvironmentVariablesRequestTypeDef",
    "DeleteGitConnectionRequestTypeDef",
    "DeleteIdentityProviderConfigRequestTypeDef",
    "DeleteIntegrationConfigurationRequestTypeDef",
    "DeleteIntegrationConnectionRequestTypeDef",
    "DeleteNetworkConnectorRequestTypeDef",
    "DeleteNetworkConnectorResponseTypeDef",
    "DeleteSourceUploadRequestTypeDef",
    "DeployStepTypeDef",
    "DeploymentBackendTypeDef",
    "DeploymentBranchBackendTypeDef",
    "DeploymentBranchTypeDef",
    "DeploymentGitSourceRequestTypeDef",
    "DeploymentGitSourceTypeDef",
    "DeploymentManualUploadSourceRequestTypeDef",
    "DeploymentManualUploadSourceTypeDef",
    "DeploymentSourceConfigRequestTypeDef",
    "DeploymentSourceConfigTypeDef",
    "DeploymentStepsTypeDef",
    "DeploymentSummaryTypeDef",
    "DisableAccessControlRequestTypeDef",
    "DnsRecordTypeDef",
    "DomainAssociationAccountSummaryTypeDef",
    "DomainAssociationSummaryTypeDef",
    "DsqlConfigurationTypeDef",
    "EmptyResponseMetadataTypeDef",
    "EnableAccessControlRequestTypeDef",
    "EnableAccessControlResponseTypeDef",
    "EnvironmentAliasConfigTypeDef",
    "EnvironmentBackendConfigRequestTypeDef",
    "EnvironmentBackendSummaryTypeDef",
    "EnvironmentBackendTypeDef",
    "EnvironmentGitSourceRequestTypeDef",
    "EnvironmentGitSourceTypeDef",
    "EnvironmentNetworkConfigRequestTypeDef",
    "EnvironmentNetworkConfigTypeDef",
    "EnvironmentPermissionsConfigRequestTypeDef",
    "EnvironmentSourceConfigRequestTypeDef",
    "EnvironmentSourceConfigTypeDef",
    "EnvironmentSummaryTypeDef",
    "EnvironmentUpdateBackendRequestTypeDef",
    "EnvironmentUpdateNetworkConfigRequestTypeDef",
    "EnvironmentUpdateSourceConfigRequestTypeDef",
    "EnvironmentUpdateWebConfigRequestTypeDef",
    "EnvironmentVariableInputTypeDef",
    "EnvironmentVariableOutputTypeDef",
    "EnvironmentWebConfigRequestTypeDef",
    "EnvironmentWebConfigSummaryTypeDef",
    "EnvironmentWebConfigTypeDef",
    "FileReferenceTypeDef",
    "FolderReferenceTypeDef",
    "GetAccessControlRequestTypeDef",
    "GetAccessControlResponseTypeDef",
    "GetAliasRequestTypeDef",
    "GetAliasResponseTypeDef",
    "GetApiKeyRequestTypeDef",
    "GetApiKeyResponseTypeDef",
    "GetAppRequestTypeDef",
    "GetAppResponseTypeDef",
    "GetBranchRequestTypeDef",
    "GetBranchResponseTypeDef",
    "GetDeploymentRequestTypeDef",
    "GetDeploymentResponseTypeDef",
    "GetDomainAssociationRequestTypeDef",
    "GetDomainAssociationResponseTypeDef",
    "GetDomainConnectUrlRequestTypeDef",
    "GetDomainConnectUrlResponseTypeDef",
    "GetEnvironmentRequestTypeDef",
    "GetEnvironmentResponseTypeDef",
    "GetEnvironmentsForNetworkConnectorRequestPaginateTypeDef",
    "GetEnvironmentsForNetworkConnectorRequestTypeDef",
    "GetEnvironmentsForNetworkConnectorResponseTypeDef",
    "GetFileRequestTypeDef",
    "GetFileResponseTypeDef",
    "GetFolderRequestTypeDef",
    "GetFolderResponseTypeDef",
    "GetIdentityProviderConfigRequestTypeDef",
    "GetIdentityProviderConfigResponseTypeDef",
    "GetIntegrationConfigurationRequestTypeDef",
    "GetIntegrationConfigurationResponseTypeDef",
    "GetIntegrationConnectionRequestTypeDef",
    "GetIntegrationConnectionResponseTypeDef",
    "GetNetworkConnectorRequestTypeDef",
    "GetNetworkConnectorResponseTypeDef",
    "GetRestoreWindowRequestTypeDef",
    "GetRestoreWindowResponseTypeDef",
    "GetSourceUploadRequestTypeDef",
    "GetSourceUploadResponseTypeDef",
    "GitBranchSummaryTypeDef",
    "GitConnectionSummaryTypeDef",
    "GradualRolloutConfigTypeDef",
    "GradualRolloutStateTypeDef",
    "IamIdentityCenterConfigTypeDef",
    "IdentityProviderConfigRequestTypeDef",
    "IdentityProviderConfigTypeDef",
    "IntegrationConfigurationSummaryTypeDef",
    "IntegrationConnectionSummaryTypeDef",
    "IntegrationEnvironmentVariableDescriptorTypeDef",
    "IntegrationEnvironmentVariableInputTypeDef",
    "IntegrationEnvironmentVariableTypeDef",
    "IntegrationTypeTypeDef",
    "ListAccessControlsRequestPaginateTypeDef",
    "ListAccessControlsRequestTypeDef",
    "ListAccessControlsResponseTypeDef",
    "ListAliasesRequestPaginateTypeDef",
    "ListAliasesRequestTypeDef",
    "ListAliasesResponseTypeDef",
    "ListApiKeysRequestPaginateTypeDef",
    "ListApiKeysRequestTypeDef",
    "ListApiKeysResponseTypeDef",
    "ListAppsRequestPaginateTypeDef",
    "ListAppsRequestTypeDef",
    "ListAppsResponseTypeDef",
    "ListBranchesRequestPaginateTypeDef",
    "ListBranchesRequestTypeDef",
    "ListBranchesResponseTypeDef",
    "ListDeploymentsForAppRequestPaginateTypeDef",
    "ListDeploymentsForAppRequestTypeDef",
    "ListDeploymentsForAppResponseTypeDef",
    "ListDeploymentsForEnvironmentRequestPaginateTypeDef",
    "ListDeploymentsForEnvironmentRequestTypeDef",
    "ListDeploymentsForEnvironmentResponseTypeDef",
    "ListDomainAssociationsForAccountRequestPaginateTypeDef",
    "ListDomainAssociationsForAccountRequestTypeDef",
    "ListDomainAssociationsForAccountResponseTypeDef",
    "ListDomainAssociationsForAppRequestPaginateTypeDef",
    "ListDomainAssociationsForAppRequestTypeDef",
    "ListDomainAssociationsForAppResponseTypeDef",
    "ListEnvironmentVariablesRequestPaginateTypeDef",
    "ListEnvironmentVariablesRequestTypeDef",
    "ListEnvironmentVariablesResponseTypeDef",
    "ListEnvironmentsRequestPaginateTypeDef",
    "ListEnvironmentsRequestTypeDef",
    "ListEnvironmentsResponseTypeDef",
    "ListGitBranchesRequestPaginateTypeDef",
    "ListGitBranchesRequestTypeDef",
    "ListGitBranchesResponseTypeDef",
    "ListGitConnectionsRequestPaginateTypeDef",
    "ListGitConnectionsRequestTypeDef",
    "ListGitConnectionsResponseTypeDef",
    "ListIntegrationConfigurationsRequestPaginateTypeDef",
    "ListIntegrationConfigurationsRequestTypeDef",
    "ListIntegrationConfigurationsResponseTypeDef",
    "ListIntegrationConnectionsRequestPaginateTypeDef",
    "ListIntegrationConnectionsRequestTypeDef",
    "ListIntegrationConnectionsResponseTypeDef",
    "ListIntegrationTypesRequestPaginateTypeDef",
    "ListIntegrationTypesRequestTypeDef",
    "ListIntegrationTypesResponseTypeDef",
    "ListNetworkConnectorsRequestPaginateTypeDef",
    "ListNetworkConnectorsRequestTypeDef",
    "ListNetworkConnectorsResponseTypeDef",
    "ListPlanViolationsRequestPaginateTypeDef",
    "ListPlanViolationsRequestTypeDef",
    "ListPlanViolationsResponseTypeDef",
    "ListRepositoriesRequestPaginateTypeDef",
    "ListRepositoriesRequestTypeDef",
    "ListRepositoriesResponseTypeDef",
    "ListSourceUploadsRequestPaginateTypeDef",
    "ListSourceUploadsRequestTypeDef",
    "ListSourceUploadsResponseTypeDef",
    "ListTagsForResourceRequestTypeDef",
    "ListTagsForResourceResponseTypeDef",
    "MigrationStepTypeDef",
    "NetworkConnectorSummaryTypeDef",
    "OidcConfigOutputTypeDef",
    "OidcConfigTypeDef",
    "PaginatorConfigTypeDef",
    "PlanViolationTypeDef",
    "PresetConfigTypeDef",
    "PutEnvironmentVariablesRequestTypeDef",
    "PutIdentityProviderConfigRequestTypeDef",
    "PutIdentityProviderConfigResponseTypeDef",
    "RedirectRoutingTypeDef",
    "RegionLimitTypeDef",
    "RepositorySummaryTypeDef",
    "ResetCacheInputTypeDef",
    "ResourceConfigurationTypeDef",
    "ResponseMetadataTypeDef",
    "RestoreBranchRequestTypeDef",
    "RestoreBranchResponseTypeDef",
    "RestoreSourceBranchTypeDef",
    "ResumeBackendRequestTypeDef",
    "ResumeBackendResponseTypeDef",
    "RevokeApiKeyRequestTypeDef",
    "RevokeApiKeyResponseTypeDef",
    "RolloutStageTypeDef",
    "RotateIdentityProviderSecretRequestTypeDef",
    "RoutingConfigEntryTypeDef",
    "RoutingTypeDef",
    "S3ConfigurationTypeDef",
    "S3DeliveryConfigRequestTypeDef",
    "S3DeliveryConfigTypeDef",
    "SkewProtectionConfigTypeDef",
    "SourceUploadSummaryTypeDef",
    "StartAuthorizationFlowRequestTypeDef",
    "StartAuthorizationFlowResponseTypeDef",
    "StartCacheRevalidationInputTypeDef",
    "TagResourceRequestTypeDef",
    "TimestampTypeDef",
    "UntagResourceRequestTypeDef",
    "UpdateAccessControlRequestTypeDef",
    "UpdateAccessControlResponseTypeDef",
    "UpdateAliasRoutingRequestTypeDef",
    "UpdateAliasRoutingResponseTypeDef",
    "UpdateAppRequestTypeDef",
    "UpdateDomainAssociationRequestTypeDef",
    "UpdateDomainAssociationResponseTypeDef",
    "UpdateEnvironmentRequestTypeDef",
    "UpdateIntegrationConfigurationRequestTypeDef",
    "UpdateNetworkConnectorRequestTypeDef",
    "UpdateNetworkConnectorResponseTypeDef",
    "ViolationResourceTypeDef",
    "WafCloudWatchLogsDeliveryConfigRequestTypeDef",
    "WafCloudWatchLogsDeliveryConfigTypeDef",
    "WafConfigTypeDef",
    "WafLogConfigRequestTypeDef",
    "WafLogConfigTypeDef",
    "WafS3DeliveryConfigRequestTypeDef",
    "WafS3DeliveryConfigTypeDef",
    "ZipUploadRequestTypeDef",
    "ZipUploadTypeDef",
)


class AcceptForkPullRequestDeploymentRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    CommitSha: str
    PullRequestNumber: NotRequired[str]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class AccessRuleConditionTypeDef(TypedDict):
    Key: str
    Value: str
    Operator: NotRequired[AccessRuleOperatorType]


class CloudWatchLogsDeliveryConfigRequestTypeDef(TypedDict):
    Status: CloudWatchLogsDeliveryStatusType
    SamplingRate: NotRequired[int]


class S3DeliveryConfigRequestTypeDef(TypedDict):
    Status: S3DeliveryStatusType
    SamplingRate: NotRequired[int]
    BucketArn: NotRequired[str]


class CloudWatchLogsDeliveryConfigTypeDef(TypedDict):
    Status: CloudWatchLogsDeliveryStatusType
    SamplingRate: NotRequired[int]
    LogGroupArn: NotRequired[str]


class S3DeliveryConfigTypeDef(TypedDict):
    Status: S3DeliveryStatusType
    SamplingRate: NotRequired[int]
    BucketArn: NotRequired[str]


class AliasRoutingTypeDef(TypedDict):
    AliasArn: str


class RoutingConfigEntryTypeDef(TypedDict):
    DeploymentId: str
    Weight: int


class ApiKeySummaryTypeDef(TypedDict):
    ApiKeyId: str
    Status: ApiKeyStatusType
    CreatedAt: datetime
    UpdatedAt: datetime


class AppBackendRequestTypeDef(TypedDict):
    MigrationsDirectory: NotRequired[str]


class BackendDatabaseUsageTypeDef(TypedDict):
    LastUsedAt: NotRequired[datetime]
    MonthlyBackendCapacityUnitHours: NotRequired[float]


class AppBuildConfigRequestTypeDef(TypedDict):
    InstallCommand: NotRequired[str]
    BuildCommand: NotRequired[str]
    RootDirectory: NotRequired[str]
    OutputDirectory: NotRequired[str]


class AppBuildConfigTypeDef(TypedDict):
    InstallCommand: str
    BuildCommand: str
    OutputDirectory: str
    RootDirectory: NotRequired[str]


class AppGitHubSourceRequestTypeDef(TypedDict):
    RepositoryUrl: str
    ProductionBranch: str


class AppGitHubSourceTypeDef(TypedDict):
    RepositoryUrl: str


class AppGitLabSourceRequestTypeDef(TypedDict):
    RepositoryUrl: str
    Owner: str
    ProductionBranch: str


class AppGitLabSourceTypeDef(TypedDict):
    RepositoryUrl: str
    Owner: str


class AppLimitTypeDef(TypedDict):
    Arn: str
    Region: str
    Current: int
    TargetLimit: int


class AppUpdateBuildConfigRequestTypeDef(TypedDict):
    InstallCommand: NotRequired[str]
    BuildCommand: NotRequired[str]
    RootDirectory: NotRequired[str]
    OutputDirectory: NotRequired[str]


class AppUpdateGitHubSourceRequestTypeDef(TypedDict):
    RepositoryUrl: str


class AppUpdateGitLabSourceRequestTypeDef(TypedDict):
    RepositoryUrl: str
    Owner: str


class BedrockConfigurationTypeDef(TypedDict):
    RegionName: str
    ModelId: NotRequired[str]


class BranchDatabaseConfigurationTypeDef(TypedDict):
    MaxBackendCapacityUnits: NotRequired[int]
    BackupRetentionDays: NotRequired[int]


class BranchDatabaseConnectionTypeDef(TypedDict):
    Host: str
    Port: int
    Username: str
    DatabaseName: str


class BranchDatabaseUsageTypeDef(TypedDict):
    StorageBytes: NotRequired[int]
    Connections: NotRequired[int]
    LastUsedAt: NotRequired[datetime]
    SampledAt: NotRequired[datetime]
    MonthlyBackendCapacityUnitHours: NotRequired[float]


class RestoreSourceBranchTypeDef(TypedDict):
    BranchName: str
    BranchArn: str
    RestoreToTime: datetime


class BuildStepTypeDef(TypedDict):
    Status: DeploymentStepStatusType
    StartedAt: NotRequired[datetime]
    EndedAt: NotRequired[datetime]


class CancelGradualRolloutRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    AliasName: str


class ConnectorReferenceSummaryTypeDef(TypedDict):
    EnvironmentName: str
    EnvironmentArn: str
    AppName: str
    AppArn: str
    ConnectionTypes: list[ConnectionTypeType]


DnsRecordTypeDef = TypedDict(
    "DnsRecordTypeDef",
    {
        "Type": DnsRecordTypeType,
        "Name": str,
        "Value": str,
        "Purpose": DnsRecordPurposeType,
    },
)


class EnvironmentNetworkConfigRequestTypeDef(TypedDict):
    BuildNetworkConnectorArn: NotRequired[str]
    ComputeNetworkConnectorArn: NotRequired[str]


IntegrationEnvironmentVariableInputTypeDef = TypedDict(
    "IntegrationEnvironmentVariableInputTypeDef",
    {
        "Key": str,
        "KeyOverride": NotRequired[str],
        "Value": NotRequired[str],
        "Type": NotRequired[EnvironmentVariableTypeType],
    },
)


class CreateIntegrationConnectionRequestTypeDef(TypedDict):
    IntegrationArn: str
    EnvironmentArn: str


class CreateNetworkConnectorRequestTypeDef(TypedDict):
    NetworkConnectorName: str
    SubnetIds: Sequence[str]
    SecurityGroupIds: Sequence[str]
    NetworkConnectorRoleArn: str
    Tags: NotRequired[Mapping[str, str]]


class ZipUploadRequestTypeDef(TypedDict):
    Digest: str


class ZipUploadTypeDef(TypedDict):
    Digest: str
    UploadUrl: str
    UrlExpiresAt: datetime


class CustomConfigurationTypeDef(TypedDict):
    ResourceArn: NotRequired[str]


class DatabaseCloudWatchLogsDeliveryConfigRequestTypeDef(TypedDict):
    Status: DatabaseCloudWatchLogsDeliveryStatusType
    SamplingRate: NotRequired[int]


class DatabaseCloudWatchLogsDeliveryConfigTypeDef(TypedDict):
    Status: DatabaseCloudWatchLogsDeliveryStatusType
    SamplingRate: NotRequired[int]
    LogGroupArn: NotRequired[str]


class DatabaseConfigRequestTypeDef(TypedDict):
    MaxBackendCapacityUnits: NotRequired[int]
    BackupRetentionDays: NotRequired[int]


class DatabaseConfigTypeDef(TypedDict):
    MaxBackendCapacityUnits: NotRequired[int]
    BackupRetentionDays: NotRequired[int]


class DatabaseS3DeliveryConfigRequestTypeDef(TypedDict):
    Status: DatabaseS3DeliveryStatusType
    SamplingRate: NotRequired[int]
    BucketArn: NotRequired[str]


class DatabaseS3DeliveryConfigTypeDef(TypedDict):
    Status: DatabaseS3DeliveryStatusType
    SamplingRate: NotRequired[int]
    BucketArn: NotRequired[str]


class EnvironmentPermissionsConfigRequestTypeDef(TypedDict):
    ExecutionRoleArn: str
    PermissionMode: NotRequired[EnvironmentRolePermissionModeType]


class DeleteAliasRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    AliasName: str


class DeleteAppRequestTypeDef(TypedDict):
    AppName: str


class DeleteBackendFromAppRequestTypeDef(TypedDict):
    AppName: str


class DeleteBranchRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    BranchName: str


class DeleteDeploymentRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    DeploymentId: str


class DeleteDomainAssociationRequestTypeDef(TypedDict):
    AppName: str
    DomainName: str


class DeleteEnvironmentRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str


class DeleteEnvironmentVariablesRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    Keys: Sequence[str]


class DeleteGitConnectionRequestTypeDef(TypedDict):
    Provider: GitProviderType
    Owner: str


class DeleteIdentityProviderConfigRequestTypeDef(TypedDict):
    AppName: str


class DeleteIntegrationConfigurationRequestTypeDef(TypedDict):
    IntegrationName: str


class DeleteIntegrationConnectionRequestTypeDef(TypedDict):
    ConnectionId: str


class DeleteNetworkConnectorRequestTypeDef(TypedDict):
    NetworkConnectorName: str


class DeleteSourceUploadRequestTypeDef(TypedDict):
    SourceUploadId: str


class DeployStepTypeDef(TypedDict):
    Status: DeploymentStepStatusType
    StartedAt: NotRequired[datetime]
    EndedAt: NotRequired[datetime]


class DeploymentBranchBackendTypeDef(TypedDict):
    Url: NotRequired[str]
    PublishableKeyId: NotRequired[str]


class DeploymentGitSourceRequestTypeDef(TypedDict):
    GitRef: str


class DeploymentGitSourceTypeDef(TypedDict):
    GitRef: str
    RepositoryUrl: str
    CommitId: NotRequired[str]
    CommitMessage: NotRequired[str]
    Author: NotRequired[str]


class DeploymentManualUploadSourceRequestTypeDef(TypedDict):
    SourceUploadId: str
    SourceType: SourceTypeType


class DeploymentManualUploadSourceTypeDef(TypedDict):
    SourceUploadId: str
    SourceType: SourceTypeType


class MigrationStepTypeDef(TypedDict):
    Status: DeploymentStepStatusType
    StartedAt: NotRequired[datetime]
    EndedAt: NotRequired[datetime]
    AppliedMigrationNames: NotRequired[list[str]]
    SkippedMigrationNames: NotRequired[list[str]]


class DisableAccessControlRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str


class DsqlConfigurationTypeDef(TypedDict):
    ClusterArn: str
    DatabaseUser: str


class EnvironmentAliasConfigTypeDef(TypedDict):
    RoutingMode: NotRequired[EnvironmentAliasRoutingModeType]


class EnvironmentGitSourceRequestTypeDef(TypedDict):
    BranchMatchPatterns: Sequence[str]
    DeploymentTriggerEvents: NotRequired[Sequence[DeploymentTriggerEventType]]


class EnvironmentGitSourceTypeDef(TypedDict):
    BranchMatchPatterns: list[str]
    DeploymentTriggerEvents: NotRequired[list[DeploymentTriggerEventType]]


class EnvironmentNetworkConfigTypeDef(TypedDict):
    BuildNetworkConnectorArn: NotRequired[str]
    ComputeNetworkConnectorArn: NotRequired[str]


class EnvironmentUpdateNetworkConfigRequestTypeDef(TypedDict):
    BuildNetworkConnectorArn: NotRequired[str]
    ComputeNetworkConnectorArn: NotRequired[str]


class SkewProtectionConfigTypeDef(TypedDict):
    Status: NotRequired[SkewProtectionStatusType]
    CookieMaxAgeSeconds: NotRequired[int]


EnvironmentVariableInputTypeDef = TypedDict(
    "EnvironmentVariableInputTypeDef",
    {
        "Key": str,
        "Value": str,
        "Type": EnvironmentVariableTypeType,
        "Comment": NotRequired[str],
        "Scope": NotRequired[EnvironmentVariableScopeType],
    },
)
EnvironmentVariableOutputTypeDef = TypedDict(
    "EnvironmentVariableOutputTypeDef",
    {
        "Key": str,
        "Type": EnvironmentVariableTypeType,
        "Value": NotRequired[str],
        "Comment": NotRequired[str],
        "SourceIntegrationArn": NotRequired[str],
        "Scope": NotRequired[EnvironmentVariableScopeType],
    },
)


class FileReferenceTypeDef(TypedDict):
    AbsolutePath: str
    RelativePath: str


class FolderReferenceTypeDef(TypedDict):
    AbsolutePath: str
    RelativePath: str


class GetAccessControlRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str


class GetAliasRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    AliasName: str


class GetApiKeyRequestTypeDef(TypedDict):
    BranchArn: str
    ApiKeyId: str


class GetAppRequestTypeDef(TypedDict):
    AppName: str


class WafConfigTypeDef(TypedDict):
    WebAclArn: NotRequired[str]
    WafStatus: NotRequired[WafStatusType]
    StatusReason: NotRequired[str]
    StatusReasonCode: NotRequired[WafStatusReasonCodeType]


class GetBranchRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    BranchName: str


class GetDeploymentRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    DeploymentId: str


class GetDomainAssociationRequestTypeDef(TypedDict):
    AppName: str
    DomainName: str


class GetDomainConnectUrlRequestTypeDef(TypedDict):
    AppName: str
    DomainName: str
    CallbackUrl: NotRequired[str]


class GetEnvironmentRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class GetEnvironmentsForNetworkConnectorRequestTypeDef(TypedDict):
    NetworkConnectorName: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class GetFileRequestTypeDef(TypedDict):
    Provider: GitProviderType
    Owner: str
    RepositoryPath: str
    FilePath: str
    Branch: str
    RepositoryName: NotRequired[str]


class GetFolderRequestTypeDef(TypedDict):
    Provider: GitProviderType
    Owner: str
    RepositoryPath: str
    FolderPath: str
    Branch: str
    RepositoryName: NotRequired[str]


class GetIdentityProviderConfigRequestTypeDef(TypedDict):
    AppName: str


class GetIntegrationConfigurationRequestTypeDef(TypedDict):
    IntegrationName: str


IntegrationEnvironmentVariableTypeDef = TypedDict(
    "IntegrationEnvironmentVariableTypeDef",
    {
        "Key": str,
        "KeyOverride": NotRequired[str],
        "Value": NotRequired[str],
        "Type": NotRequired[EnvironmentVariableTypeType],
    },
)


class GetIntegrationConnectionRequestTypeDef(TypedDict):
    ConnectionId: str


class GetNetworkConnectorRequestTypeDef(TypedDict):
    NetworkConnectorName: str


class GetRestoreWindowRequestTypeDef(TypedDict):
    BranchArn: str


class GetSourceUploadRequestTypeDef(TypedDict):
    SourceUploadId: str


class GitBranchSummaryTypeDef(TypedDict):
    Name: str


class GitConnectionSummaryTypeDef(TypedDict):
    Provider: GitProviderType
    Owner: str


class PresetConfigTypeDef(TypedDict):
    Preset: RolloutPresetType


class RolloutStageTypeDef(TypedDict):
    Weight: int
    EffectiveAt: NotRequired[datetime]


class IamIdentityCenterConfigTypeDef(TypedDict):
    InstanceArn: NotRequired[str]
    GroupId: NotRequired[str]


class OidcConfigTypeDef(TypedDict):
    IssuerUrl: str
    ClientId: str
    ClientSecret: str
    TokenType: NotRequired[AccessControlTokenTypeType]
    TokenValidations: NotRequired[Sequence[str]]
    AuthorizationEndpoint: NotRequired[str]
    TokenEndpoint: NotRequired[str]
    GrantType: NotRequired[AccessControlGrantTypeType]
    RefreshTokenStrategy: NotRequired[RefreshTokenStrategyType]
    AuthorizeRequestParams: NotRequired[Mapping[str, str]]
    TokenRequestParams: NotRequired[Mapping[str, str]]


class OidcConfigOutputTypeDef(TypedDict):
    IssuerUrl: NotRequired[str]
    ClientId: NotRequired[str]
    TokenType: NotRequired[AccessControlTokenTypeType]
    TokenValidations: NotRequired[list[str]]
    AuthorizationEndpoint: NotRequired[str]
    TokenEndpoint: NotRequired[str]
    GrantType: NotRequired[AccessControlGrantTypeType]
    RefreshTokenStrategy: NotRequired[RefreshTokenStrategyType]
    AuthorizeRequestParams: NotRequired[dict[str, str]]
    TokenRequestParams: NotRequired[dict[str, str]]


class IntegrationConnectionSummaryTypeDef(TypedDict):
    ConnectionId: str
    IntegrationName: str
    IntegrationArn: str
    EnvironmentArn: str
    CreatedAt: datetime
    UpdatedAt: NotRequired[datetime]


class IntegrationEnvironmentVariableDescriptorTypeDef(TypedDict):
    Key: str


class ListAccessControlsRequestTypeDef(TypedDict):
    AppName: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListAliasesRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListApiKeysRequestTypeDef(TypedDict):
    BranchArn: str
    Status: NotRequired[ApiKeyStatusType]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListAppsRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListBranchesRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListDeploymentsForAppRequestTypeDef(TypedDict):
    AppName: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListDeploymentsForEnvironmentRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListDomainAssociationsForAccountRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListDomainAssociationsForAppRequestTypeDef(TypedDict):
    AppName: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListEnvironmentVariablesRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListEnvironmentsRequestTypeDef(TypedDict):
    AppName: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListGitBranchesRequestTypeDef(TypedDict):
    Provider: GitProviderType
    Owner: str
    RepositoryPath: str
    RepositoryName: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListGitConnectionsRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListIntegrationConfigurationsRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListIntegrationConnectionsRequestTypeDef(TypedDict):
    IntegrationArn: NotRequired[str]
    EnvironmentArn: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListIntegrationTypesRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListNetworkConnectorsRequestTypeDef(TypedDict):
    StatusFilter: NotRequired[NetworkConnectorStatusType]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class NetworkConnectorSummaryTypeDef(TypedDict):
    NetworkConnectorName: str
    NetworkConnectorArn: str
    Status: NetworkConnectorStatusType
    StatusReason: NotRequired[str]


class ListPlanViolationsRequestTypeDef(TypedDict):
    TargetPlan: PlanTierType
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListRepositoriesRequestTypeDef(TypedDict):
    Provider: GitProviderType
    Owner: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class RepositorySummaryTypeDef(TypedDict):
    Provider: GitProviderType
    Owner: str
    Name: str
    DefaultBranch: str
    RepositoryPath: str
    UpdatedAt: NotRequired[datetime]
    CloneUrl: NotRequired[str]


class ListSourceUploadsRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class SourceUploadSummaryTypeDef(TypedDict):
    SourceUploadId: str
    CreatedAt: datetime
    UploadExpiresAt: datetime
    SizeInBytes: int


class ListTagsForResourceRequestTypeDef(TypedDict):
    resourceArn: str


class RegionLimitTypeDef(TypedDict):
    Region: str
    Current: int
    TargetLimit: int


class ViolationResourceTypeDef(TypedDict):
    Arn: str


class RedirectRoutingTypeDef(TypedDict):
    TargetUrl: str
    StatusCode: RedirectStatusCodeType


class ResetCacheInputTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    DeploymentId: str
    CacheTags: Sequence[str]


class S3ConfigurationTypeDef(TypedDict):
    BucketArn: str


TimestampTypeDef = Union[datetime, str]


class ResumeBackendRequestTypeDef(TypedDict):
    AppName: str


class RevokeApiKeyRequestTypeDef(TypedDict):
    BranchArn: str
    ApiKeyId: str


class RotateIdentityProviderSecretRequestTypeDef(TypedDict):
    AppName: str
    ClientSecret: str


class StartAuthorizationFlowRequestTypeDef(TypedDict):
    Provider: GitProviderType
    RedirectUrl: str


class StartCacheRevalidationInputTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    DeploymentId: str
    CacheTags: Sequence[str]
    ExpirationPeriodSeconds: NotRequired[int]


class TagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    Tags: Mapping[str, str]


class UntagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    TagKeys: Sequence[str]


class UpdateNetworkConnectorRequestTypeDef(TypedDict):
    NetworkConnectorName: str
    SubnetIds: NotRequired[Sequence[str]]
    SecurityGroupIds: NotRequired[Sequence[str]]
    NetworkConnectorRoleArn: NotRequired[str]


class WafCloudWatchLogsDeliveryConfigRequestTypeDef(TypedDict):
    Status: WafCloudWatchLogsDeliveryStatusType
    SamplingRate: NotRequired[int]
    Scope: NotRequired[WafLogScopeType]


class WafCloudWatchLogsDeliveryConfigTypeDef(TypedDict):
    Status: WafCloudWatchLogsDeliveryStatusType
    SamplingRate: NotRequired[int]
    Scope: NotRequired[WafLogScopeType]
    LogGroupArn: NotRequired[str]


class WafS3DeliveryConfigRequestTypeDef(TypedDict):
    Status: WafS3DeliveryStatusType
    SamplingRate: NotRequired[int]
    Scope: NotRequired[WafLogScopeType]
    BucketArn: NotRequired[str]


class WafS3DeliveryConfigTypeDef(TypedDict):
    Status: WafS3DeliveryStatusType
    SamplingRate: NotRequired[int]
    Scope: NotRequired[WafLogScopeType]
    BucketArn: NotRequired[str]


class AcceptForkPullRequestDeploymentResponseTypeDef(TypedDict):
    Outcome: ForkPullRequestAcceptanceOutcomeType
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAppResponseTypeDef(TypedDict):
    AppArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateDeploymentResponseTypeDef(TypedDict):
    DeploymentId: str
    DeploymentArn: str
    Status: DeploymentStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class CreateEnvironmentResponseTypeDef(TypedDict):
    EnvironmentArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateIntegrationConfigurationResponseTypeDef(TypedDict):
    IntegrationArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateIntegrationConnectionResponseTypeDef(TypedDict):
    ConnectionId: str
    IntegrationName: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateNetworkConnectorResponseTypeDef(TypedDict):
    Status: NetworkConnectorStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteDomainAssociationResponseTypeDef(TypedDict):
    DomainStatus: DomainAssociationStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteNetworkConnectorResponseTypeDef(TypedDict):
    Status: NetworkConnectorStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class EmptyResponseMetadataTypeDef(TypedDict):
    ResponseMetadata: ResponseMetadataTypeDef


class EnableAccessControlResponseTypeDef(TypedDict):
    Status: AccessControlStatusType
    StatusReason: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetApiKeyResponseTypeDef(TypedDict):
    ApiKey: str
    ApiKeyId: str
    CreatedAt: datetime
    Status: ApiKeyStatusType
    UpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetDomainConnectUrlResponseTypeDef(TypedDict):
    Status: DomainConnectStatusType
    SignedRedirectUrl: str
    ProviderId: str
    ProviderDisplayName: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetFileResponseTypeDef(TypedDict):
    FilePath: str
    Content: bytes
    Sha: str
    Size: int
    ResponseMetadata: ResponseMetadataTypeDef


class GetIntegrationConnectionResponseTypeDef(TypedDict):
    ConnectionId: str
    IntegrationName: str
    IntegrationArn: str
    EnvironmentArn: str
    CreatedAt: datetime
    UpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetNetworkConnectorResponseTypeDef(TypedDict):
    NetworkConnectorName: str
    NetworkConnectorArn: str
    SubnetIds: list[str]
    SecurityGroupIds: list[str]
    NetworkConnectorRoleArn: str
    Status: NetworkConnectorStatusType
    StatusReason: str
    CreatedAt: datetime
    UpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetRestoreWindowResponseTypeDef(TypedDict):
    EarliestRestorableTime: datetime
    LatestRestorableTime: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class ListTagsForResourceResponseTypeDef(TypedDict):
    Tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class PutIdentityProviderConfigResponseTypeDef(TypedDict):
    Status: IdentityProviderStatusType
    StatusReason: str
    ResponseMetadata: ResponseMetadataTypeDef


class RestoreBranchResponseTypeDef(TypedDict):
    BranchArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class ResumeBackendResponseTypeDef(TypedDict):
    Status: BackendStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class RevokeApiKeyResponseTypeDef(TypedDict):
    ApiKeyId: str
    Status: ApiKeyStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class StartAuthorizationFlowResponseTypeDef(TypedDict):
    GitProviderAuthorizationUrl: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateAccessControlResponseTypeDef(TypedDict):
    Status: AccessControlStatusType
    StatusReason: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateDomainAssociationResponseTypeDef(TypedDict):
    DomainStatus: DomainAssociationStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateNetworkConnectorResponseTypeDef(TypedDict):
    Status: NetworkConnectorStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class AccessControlRuleOutputTypeDef(TypedDict):
    AnyAuthenticatedUser: NotRequired[dict[str, Any]]
    UserClaims: NotRequired[list[AccessRuleConditionTypeDef]]


class AccessControlRuleTypeDef(TypedDict):
    AnyAuthenticatedUser: NotRequired[Mapping[str, Any]]
    UserClaims: NotRequired[Sequence[AccessRuleConditionTypeDef]]


class AccessLogConfigRequestTypeDef(TypedDict):
    CloudWatchLogsConfig: NotRequired[CloudWatchLogsDeliveryConfigRequestTypeDef]
    S3Config: NotRequired[S3DeliveryConfigRequestTypeDef]


class AccessLogConfigTypeDef(TypedDict):
    CloudWatchLogsConfig: NotRequired[CloudWatchLogsDeliveryConfigTypeDef]
    S3Config: NotRequired[S3DeliveryConfigTypeDef]


AliasSummaryTypeDef = TypedDict(
    "AliasSummaryTypeDef",
    {
        "AliasName": str,
        "AliasArn": str,
        "Type": AliasTypeType,
        "CreatedAt": datetime,
        "Url": NotRequired[str],
        "RoutingConfig": NotRequired[list[RoutingConfigEntryTypeDef]],
        "UpdatedAt": NotRequired[datetime],
    },
)


class ListApiKeysResponseTypeDef(TypedDict):
    ApiKeys: list[ApiKeySummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AppBackendTypeDef(TypedDict):
    MigrationsDirectory: NotRequired[str]
    Status: NotRequired[BackendStatusType]
    DatabaseUsage: NotRequired[BackendDatabaseUsageTypeDef]


class AppWebConfigRequestTypeDef(TypedDict):
    BuildConfig: NotRequired[AppBuildConfigRequestTypeDef]


class AppWebConfigTypeDef(TypedDict):
    BuildConfig: AppBuildConfigTypeDef


class AppSourceConfigRequestTypeDef(TypedDict):
    GitHubSource: NotRequired[AppGitHubSourceRequestTypeDef]
    GitLabSource: NotRequired[AppGitLabSourceRequestTypeDef]


class AppSourceConfigTypeDef(TypedDict):
    GitHubSource: NotRequired[AppGitHubSourceTypeDef]
    GitLabSource: NotRequired[AppGitLabSourceTypeDef]


class AppUpdateWebConfigRequestTypeDef(TypedDict):
    BuildConfig: NotRequired[AppUpdateBuildConfigRequestTypeDef]


class AppUpdateSourceConfigRequestTypeDef(TypedDict):
    GitHubSource: NotRequired[AppUpdateGitHubSourceRequestTypeDef]
    GitLabSource: NotRequired[AppUpdateGitLabSourceRequestTypeDef]
    NoSource: NotRequired[Mapping[str, Any]]


class BranchBackendTypeDef(TypedDict):
    Url: NotRequired[str]
    Status: NotRequired[BranchStatusType]
    DatabaseConfig: NotRequired[BranchDatabaseConfigurationTypeDef]
    Auth: NotRequired[str]
    DatabaseUsage: NotRequired[BranchDatabaseUsageTypeDef]
    DatabaseConnection: NotRequired[BranchDatabaseConnectionTypeDef]


class BranchSummaryTypeDef(TypedDict):
    BranchName: str
    BranchArn: str
    CreatedAt: datetime
    GitBranchName: NotRequired[str]
    SourceBranch: NotRequired[RestoreSourceBranchTypeDef]


class GetEnvironmentsForNetworkConnectorResponseTypeDef(TypedDict):
    ConnectorReferences: list[ConnectorReferenceSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CreateDomainAssociationResponseTypeDef(TypedDict):
    DomainAssociationArn: str
    DomainStatus: DomainAssociationStatusType
    DnsRecords: list[DnsRecordTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class CreateSourceUploadRequestTypeDef(TypedDict):
    ZipUpload: ZipUploadRequestTypeDef


class CreateSourceUploadResponseTypeDef(TypedDict):
    SourceUploadId: str
    ZipUpload: ZipUploadTypeDef
    UploadExpiresAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetSourceUploadResponseTypeDef(TypedDict):
    SourceUploadId: str
    ZipUpload: ZipUploadTypeDef
    CreatedAt: datetime
    UploadExpiresAt: datetime
    SizeInBytes: int
    ResponseMetadata: ResponseMetadataTypeDef


class EnvironmentBackendConfigRequestTypeDef(TypedDict):
    Auth: NotRequired[str]
    Database: NotRequired[DatabaseConfigRequestTypeDef]


class DeploymentBackendTypeDef(TypedDict):
    MigrationsDirectory: NotRequired[str]
    Auth: NotRequired[str]
    Database: NotRequired[DatabaseConfigTypeDef]


class DatabaseLogConfigRequestTypeDef(TypedDict):
    CloudWatchLogsConfig: NotRequired[DatabaseCloudWatchLogsDeliveryConfigRequestTypeDef]
    S3Config: NotRequired[DatabaseS3DeliveryConfigRequestTypeDef]


class DatabaseLogConfigTypeDef(TypedDict):
    CloudWatchLogsConfig: NotRequired[DatabaseCloudWatchLogsDeliveryConfigTypeDef]
    S3Config: NotRequired[DatabaseS3DeliveryConfigTypeDef]


class DeploymentBranchTypeDef(TypedDict):
    BranchName: str
    BranchArn: str
    Backend: NotRequired[DeploymentBranchBackendTypeDef]


class DeploymentSourceConfigRequestTypeDef(TypedDict):
    GitSource: NotRequired[DeploymentGitSourceRequestTypeDef]
    ManualUploadSource: NotRequired[DeploymentManualUploadSourceRequestTypeDef]


class DeploymentSourceConfigTypeDef(TypedDict):
    GitSource: NotRequired[DeploymentGitSourceTypeDef]
    ManualUploadSource: NotRequired[DeploymentManualUploadSourceTypeDef]


class DeploymentStepsTypeDef(TypedDict):
    Build: NotRequired[BuildStepTypeDef]
    Migration: NotRequired[MigrationStepTypeDef]
    Deploy: NotRequired[DeployStepTypeDef]


class EnvironmentSourceConfigRequestTypeDef(TypedDict):
    GitSource: NotRequired[EnvironmentGitSourceRequestTypeDef]


class EnvironmentUpdateSourceConfigRequestTypeDef(TypedDict):
    GitSource: NotRequired[EnvironmentGitSourceRequestTypeDef]
    NoSource: NotRequired[Mapping[str, Any]]


class EnvironmentSourceConfigTypeDef(TypedDict):
    GitSource: NotRequired[EnvironmentGitSourceTypeDef]


class EnvironmentWebConfigRequestTypeDef(TypedDict):
    EnvironmentAliasConfig: NotRequired[EnvironmentAliasConfigTypeDef]
    SkewProtectionConfig: NotRequired[SkewProtectionConfigTypeDef]


class PutEnvironmentVariablesRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    EnvironmentVariables: Sequence[EnvironmentVariableInputTypeDef]


class ListEnvironmentVariablesResponseTypeDef(TypedDict):
    EnvironmentVariables: list[EnvironmentVariableOutputTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GetFolderResponseTypeDef(TypedDict):
    FolderPath: str
    SubFolders: list[FolderReferenceTypeDef]
    Files: list[FileReferenceTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GetEnvironmentsForNetworkConnectorRequestPaginateTypeDef(TypedDict):
    NetworkConnectorName: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAccessControlsRequestPaginateTypeDef(TypedDict):
    AppName: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAliasesRequestPaginateTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListApiKeysRequestPaginateTypeDef(TypedDict):
    BranchArn: str
    Status: NotRequired[ApiKeyStatusType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAppsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListBranchesRequestPaginateTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDeploymentsForAppRequestPaginateTypeDef(TypedDict):
    AppName: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDeploymentsForEnvironmentRequestPaginateTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDomainAssociationsForAccountRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDomainAssociationsForAppRequestPaginateTypeDef(TypedDict):
    AppName: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListEnvironmentVariablesRequestPaginateTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListEnvironmentsRequestPaginateTypeDef(TypedDict):
    AppName: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListGitBranchesRequestPaginateTypeDef(TypedDict):
    Provider: GitProviderType
    Owner: str
    RepositoryPath: str
    RepositoryName: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListGitConnectionsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListIntegrationConfigurationsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListIntegrationConnectionsRequestPaginateTypeDef(TypedDict):
    IntegrationArn: NotRequired[str]
    EnvironmentArn: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListIntegrationTypesRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListNetworkConnectorsRequestPaginateTypeDef(TypedDict):
    StatusFilter: NotRequired[NetworkConnectorStatusType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPlanViolationsRequestPaginateTypeDef(TypedDict):
    TargetPlan: PlanTierType
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListRepositoriesRequestPaginateTypeDef(TypedDict):
    Provider: GitProviderType
    Owner: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSourceUploadsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListGitBranchesResponseTypeDef(TypedDict):
    Branches: list[GitBranchSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListGitConnectionsResponseTypeDef(TypedDict):
    GitConnections: list[GitConnectionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GradualRolloutConfigTypeDef(TypedDict):
    PresetConfig: NotRequired[PresetConfigTypeDef]


class GradualRolloutStateTypeDef(TypedDict):
    Status: GradualRolloutStatusType
    SourceRoutingConfig: list[RoutingConfigEntryTypeDef]
    TargetRoutingConfig: list[RoutingConfigEntryTypeDef]
    Schedule: list[RolloutStageTypeDef]
    CurrentStageIndex: int
    StartedAt: datetime
    EndedAt: NotRequired[datetime]


class IdentityProviderConfigRequestTypeDef(TypedDict):
    Oidc: NotRequired[OidcConfigTypeDef]
    IamIdentityCenter: NotRequired[IamIdentityCenterConfigTypeDef]


class IdentityProviderConfigTypeDef(TypedDict):
    Oidc: NotRequired[OidcConfigOutputTypeDef]
    IamIdentityCenter: NotRequired[IamIdentityCenterConfigTypeDef]


class ListIntegrationConnectionsResponseTypeDef(TypedDict):
    IntegrationConnections: list[IntegrationConnectionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class IntegrationTypeTypeDef(TypedDict):
    Id: str
    Name: str
    EnvironmentVariables: list[IntegrationEnvironmentVariableDescriptorTypeDef]


class ListNetworkConnectorsResponseTypeDef(TypedDict):
    NetworkConnectors: list[NetworkConnectorSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListRepositoriesResponseTypeDef(TypedDict):
    Repositories: list[RepositorySummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListSourceUploadsResponseTypeDef(TypedDict):
    SourceUploads: list[SourceUploadSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class PlanViolationTypeDef(TypedDict):
    Code: ViolationCodeType
    Message: NotRequired[str]
    RegionLimits: NotRequired[list[RegionLimitTypeDef]]
    AppLimits: NotRequired[list[AppLimitTypeDef]]
    Resources: NotRequired[list[ViolationResourceTypeDef]]


class RoutingTypeDef(TypedDict):
    alias: NotRequired[AliasRoutingTypeDef]
    redirect: NotRequired[RedirectRoutingTypeDef]


class ResourceConfigurationTypeDef(TypedDict):
    S3: NotRequired[S3ConfigurationTypeDef]
    Dsql: NotRequired[DsqlConfigurationTypeDef]
    Bedrock: NotRequired[BedrockConfigurationTypeDef]
    Custom: NotRequired[CustomConfigurationTypeDef]


class RestoreBranchRequestTypeDef(TypedDict):
    BranchArn: str
    RestoreToTime: TimestampTypeDef


class WafLogConfigRequestTypeDef(TypedDict):
    CloudWatchLogsConfig: NotRequired[WafCloudWatchLogsDeliveryConfigRequestTypeDef]
    S3Config: NotRequired[WafS3DeliveryConfigRequestTypeDef]


class WafLogConfigTypeDef(TypedDict):
    CloudWatchLogsConfig: NotRequired[WafCloudWatchLogsDeliveryConfigTypeDef]
    S3Config: NotRequired[WafS3DeliveryConfigTypeDef]


class AccessControlSummaryTypeDef(TypedDict):
    EnvironmentName: str
    Status: AccessControlStatusType
    ProviderType: NotRequired[ProviderTypeType]
    Scope: NotRequired[AccessControlScopeType]
    Rule: NotRequired[AccessControlRuleOutputTypeDef]
    EnabledAt: NotRequired[datetime]


class GetAccessControlResponseTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    ProviderType: ProviderTypeType
    Scope: AccessControlScopeType
    Rule: AccessControlRuleOutputTypeDef
    Status: AccessControlStatusType
    StatusReason: str
    EnabledAt: datetime
    UpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


AccessControlRuleUnionTypeDef = Union[AccessControlRuleTypeDef, AccessControlRuleOutputTypeDef]


class EnvironmentUpdateWebConfigRequestTypeDef(TypedDict):
    AccessLogConfig: NotRequired[AccessLogConfigRequestTypeDef]
    EnvironmentAliasConfig: NotRequired[EnvironmentAliasConfigTypeDef]
    SkewProtectionConfig: NotRequired[SkewProtectionConfigTypeDef]


class EnvironmentWebConfigSummaryTypeDef(TypedDict):
    AccessLogConfig: NotRequired[AccessLogConfigTypeDef]


class EnvironmentWebConfigTypeDef(TypedDict):
    AccessLogConfig: NotRequired[AccessLogConfigTypeDef]
    EnvironmentAliasConfig: NotRequired[EnvironmentAliasConfigTypeDef]
    SkewProtectionConfig: NotRequired[SkewProtectionConfigTypeDef]


class ListAliasesResponseTypeDef(TypedDict):
    Aliases: list[AliasSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AppSummaryTypeDef(TypedDict):
    AppName: str
    AppArn: str
    CreatedAt: datetime
    SourceConfig: NotRequired[AppSourceConfigTypeDef]
    UpdatedAt: NotRequired[datetime]


class GetAppResponseTypeDef(TypedDict):
    AppName: str
    AppArn: str
    SourceConfig: AppSourceConfigTypeDef
    Web: AppWebConfigTypeDef
    Backend: AppBackendTypeDef
    WafConfigs: list[WafConfigTypeDef]
    CreatedAt: datetime
    UpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateAppRequestTypeDef(TypedDict):
    AppName: str
    SourceConfig: NotRequired[AppUpdateSourceConfigRequestTypeDef]
    Web: NotRequired[AppUpdateWebConfigRequestTypeDef]
    Backend: NotRequired[AppBackendRequestTypeDef]


class GetBranchResponseTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    BranchName: str
    BranchArn: str
    GitBranchName: str
    CreatedAt: datetime
    Backend: BranchBackendTypeDef
    SourceBranch: RestoreSourceBranchTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListBranchesResponseTypeDef(TypedDict):
    Branches: list[BranchSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DefaultEnvironmentConfigurationTypeDef(TypedDict):
    EnvironmentType: AppEnvironmentTypeType
    EnvironmentPermissionsConfig: EnvironmentPermissionsConfigRequestTypeDef
    EnvironmentNetworkConfig: NotRequired[EnvironmentNetworkConfigRequestTypeDef]
    Backend: NotRequired[EnvironmentBackendConfigRequestTypeDef]


class EnvironmentUpdateBackendRequestTypeDef(TypedDict):
    Auth: NotRequired[str]
    Database: NotRequired[DatabaseConfigRequestTypeDef]
    DatabaseLogConfig: NotRequired[DatabaseLogConfigRequestTypeDef]


class EnvironmentBackendSummaryTypeDef(TypedDict):
    DatabaseLogConfig: NotRequired[DatabaseLogConfigTypeDef]


class EnvironmentBackendTypeDef(TypedDict):
    Auth: NotRequired[str]
    Database: NotRequired[DatabaseConfigTypeDef]
    DatabaseLogConfig: NotRequired[DatabaseLogConfigTypeDef]


class CreateDeploymentRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    SourceConfig: NotRequired[DeploymentSourceConfigRequestTypeDef]
    Description: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]
    BranchArn: NotRequired[str]
    PublishableKeyAction: NotRequired[PublishableKeyActionType]


class DeploymentSummaryTypeDef(TypedDict):
    DeploymentId: str
    DeploymentArn: str
    EnvironmentName: str
    Status: DeploymentStatusType
    CreatedAt: datetime
    AppName: NotRequired[str]
    SourceConfig: NotRequired[DeploymentSourceConfigTypeDef]
    Description: NotRequired[str]
    DomainName: NotRequired[str]
    StartedAt: NotRequired[datetime]
    EndedAt: NotRequired[datetime]
    ExpiredAt: NotRequired[datetime]
    StatusReason: NotRequired[str]
    StatusReasonCode: NotRequired[DeploymentStatusReasonCodeType]
    BranchName: NotRequired[str]
    BranchArn: NotRequired[str]


class GetDeploymentResponseTypeDef(TypedDict):
    AppName: str
    DeploymentId: str
    DeploymentArn: str
    EnvironmentName: str
    SourceConfig: DeploymentSourceConfigTypeDef
    Description: str
    Status: DeploymentStatusType
    DomainName: str
    Aliases: list[AliasSummaryTypeDef]
    EnvironmentVariables: list[EnvironmentVariableOutputTypeDef]
    CreatedAt: datetime
    StartedAt: datetime
    EndedAt: datetime
    ExpiredAt: datetime
    StatusReason: str
    StatusReasonCode: DeploymentStatusReasonCodeType
    SessionPolicy: str
    Branch: DeploymentBranchTypeDef
    Backend: DeploymentBackendTypeDef
    Steps: DeploymentStepsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateEnvironmentRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    EnvironmentRoleArn: str
    EnvironmentRolePermissionMode: NotRequired[EnvironmentRolePermissionModeType]
    SourceConfig: NotRequired[EnvironmentSourceConfigRequestTypeDef]
    GradualRolloutConfig: NotRequired[GradualRolloutConfigTypeDef]
    Tags: NotRequired[Mapping[str, str]]
    Web: NotRequired[EnvironmentWebConfigRequestTypeDef]
    NetworkConfig: NotRequired[EnvironmentNetworkConfigRequestTypeDef]
    Backend: NotRequired[EnvironmentBackendConfigRequestTypeDef]


class UpdateAliasRoutingRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    AliasName: str
    RoutingConfig: Sequence[RoutingConfigEntryTypeDef]
    GradualRolloutConfig: NotRequired[GradualRolloutConfigTypeDef]


GetAliasResponseTypeDef = TypedDict(
    "GetAliasResponseTypeDef",
    {
        "AliasName": str,
        "AliasArn": str,
        "Type": AliasTypeType,
        "Url": str,
        "RoutingConfig": list[RoutingConfigEntryTypeDef],
        "GradualRolloutConfig": GradualRolloutConfigTypeDef,
        "GradualRolloutState": GradualRolloutStateTypeDef,
        "CreatedAt": datetime,
        "UpdatedAt": datetime,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class UpdateAliasRoutingResponseTypeDef(TypedDict):
    GradualRolloutState: GradualRolloutStateTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PutIdentityProviderConfigRequestTypeDef(TypedDict):
    AppName: str
    IdentityProviderName: str
    IdentityProviderConfig: IdentityProviderConfigRequestTypeDef
    ClientToken: NotRequired[str]


class GetIdentityProviderConfigResponseTypeDef(TypedDict):
    AppName: str
    IdentityProviderName: str
    IdentityProviderConfig: IdentityProviderConfigTypeDef
    Status: IdentityProviderStatusType
    StatusReason: str
    CreatedAt: datetime
    UpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class ListIntegrationTypesResponseTypeDef(TypedDict):
    IntegrationTypes: list[IntegrationTypeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListPlanViolationsResponseTypeDef(TypedDict):
    Violations: list[PlanViolationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CreateDomainAssociationRequestTypeDef(TypedDict):
    AppName: str
    DomainName: str
    Routing: RoutingTypeDef
    DnsManagementType: DnsManagementTypeType
    Tags: NotRequired[Mapping[str, str]]


class DomainAssociationAccountSummaryTypeDef(TypedDict):
    DomainName: str
    AppName: str
    DomainStatus: DomainAssociationStatusType
    Routing: RoutingTypeDef


class DomainAssociationSummaryTypeDef(TypedDict):
    DomainAssociationArn: str
    DomainName: str
    DomainStatus: DomainAssociationStatusType
    Routing: RoutingTypeDef


class GetDomainAssociationResponseTypeDef(TypedDict):
    DomainAssociationArn: str
    DomainName: str
    AppName: str
    Routing: RoutingTypeDef
    DnsManagementType: DnsManagementTypeType
    DomainStatus: DomainAssociationStatusType
    StatusReasonCode: DomainStatusReasonCodeType
    StatusMessage: str
    OwnershipVerificationStatus: OwnershipVerificationStatusType
    CertificateStatus: CertificateStatusType
    DnsRecords: list[DnsRecordTypeDef]
    CreatedAt: datetime
    UpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateDomainAssociationRequestTypeDef(TypedDict):
    AppName: str
    DomainName: str
    Routing: NotRequired[RoutingTypeDef]


class CreateIntegrationConfigurationRequestTypeDef(TypedDict):
    IntegrationName: str
    IntegrationTypeId: str
    ResourceConfiguration: NotRequired[ResourceConfigurationTypeDef]
    Tags: NotRequired[Mapping[str, str]]
    EnvironmentVariables: NotRequired[Sequence[IntegrationEnvironmentVariableInputTypeDef]]


class GetIntegrationConfigurationResponseTypeDef(TypedDict):
    IntegrationName: str
    IntegrationArn: str
    IntegrationTypeId: str
    ResourceConfiguration: ResourceConfigurationTypeDef
    CreatedAt: datetime
    UpdatedAt: datetime
    EnvironmentVariables: list[IntegrationEnvironmentVariableTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class IntegrationConfigurationSummaryTypeDef(TypedDict):
    IntegrationName: str
    IntegrationArn: str
    IntegrationTypeId: str
    CreatedAt: datetime
    EnvironmentVariables: list[IntegrationEnvironmentVariableTypeDef]
    ResourceConfiguration: NotRequired[ResourceConfigurationTypeDef]
    UpdatedAt: NotRequired[datetime]


class UpdateIntegrationConfigurationRequestTypeDef(TypedDict):
    IntegrationName: str
    IntegrationTypeId: NotRequired[str]
    ResourceConfiguration: NotRequired[ResourceConfigurationTypeDef]
    EnvironmentVariables: NotRequired[Sequence[IntegrationEnvironmentVariableInputTypeDef]]
    RemoveEnvironmentVariableKeys: NotRequired[Sequence[str]]


class ListAccessControlsResponseTypeDef(TypedDict):
    AccessControls: list[AccessControlSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class EnableAccessControlRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    Scope: NotRequired[AccessControlScopeType]
    Rule: NotRequired[AccessControlRuleUnionTypeDef]
    ClientToken: NotRequired[str]


class UpdateAccessControlRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    Scope: NotRequired[AccessControlScopeType]
    Rule: NotRequired[AccessControlRuleUnionTypeDef]
    ClientToken: NotRequired[str]


class ListAppsResponseTypeDef(TypedDict):
    Apps: list[AppSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CreateAppRequestTypeDef(TypedDict):
    AppName: str
    DefaultEnvironmentsConfiguration: Sequence[DefaultEnvironmentConfigurationTypeDef]
    SourceConfig: NotRequired[AppSourceConfigRequestTypeDef]
    Web: NotRequired[AppWebConfigRequestTypeDef]
    Backend: NotRequired[AppBackendRequestTypeDef]
    Tags: NotRequired[Mapping[str, str]]


class UpdateEnvironmentRequestTypeDef(TypedDict):
    AppName: str
    EnvironmentName: str
    EnvironmentRoleArn: NotRequired[str]
    EnvironmentRolePermissionMode: NotRequired[EnvironmentRolePermissionModeType]
    SourceConfig: NotRequired[EnvironmentUpdateSourceConfigRequestTypeDef]
    WafLogConfigs: NotRequired[Sequence[WafLogConfigRequestTypeDef]]
    GradualRolloutConfig: NotRequired[GradualRolloutConfigTypeDef]
    Web: NotRequired[EnvironmentUpdateWebConfigRequestTypeDef]
    Backend: NotRequired[EnvironmentUpdateBackendRequestTypeDef]
    NetworkConfig: NotRequired[EnvironmentUpdateNetworkConfigRequestTypeDef]


EnvironmentSummaryTypeDef = TypedDict(
    "EnvironmentSummaryTypeDef",
    {
        "AppName": str,
        "EnvironmentName": str,
        "EnvironmentArn": str,
        "Type": EnvironmentTypeType,
        "CreatedAt": datetime,
        "SourceConfig": NotRequired[EnvironmentSourceConfigTypeDef],
        "WafLogConfigs": NotRequired[list[WafLogConfigTypeDef]],
        "Web": NotRequired[EnvironmentWebConfigSummaryTypeDef],
        "Backend": NotRequired[EnvironmentBackendSummaryTypeDef],
        "UpdatedAt": NotRequired[datetime],
    },
)
GetEnvironmentResponseTypeDef = TypedDict(
    "GetEnvironmentResponseTypeDef",
    {
        "AppName": str,
        "EnvironmentName": str,
        "EnvironmentArn": str,
        "Type": EnvironmentTypeType,
        "EnvironmentRoleArn": str,
        "EnvironmentRolePermissionMode": EnvironmentRolePermissionModeType,
        "SourceConfig": EnvironmentSourceConfigTypeDef,
        "WafLogConfigs": list[WafLogConfigTypeDef],
        "GradualRolloutConfig": GradualRolloutConfigTypeDef,
        "Web": EnvironmentWebConfigTypeDef,
        "Backend": EnvironmentBackendTypeDef,
        "NetworkConfig": EnvironmentNetworkConfigTypeDef,
        "CreatedAt": datetime,
        "UpdatedAt": datetime,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class ListDeploymentsForAppResponseTypeDef(TypedDict):
    Deployments: list[DeploymentSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListDeploymentsForEnvironmentResponseTypeDef(TypedDict):
    Deployments: list[DeploymentSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListDomainAssociationsForAccountResponseTypeDef(TypedDict):
    DomainAssociations: list[DomainAssociationAccountSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListDomainAssociationsForAppResponseTypeDef(TypedDict):
    DomainAssociations: list[DomainAssociationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListIntegrationConfigurationsResponseTypeDef(TypedDict):
    IntegrationConfigurations: list[IntegrationConfigurationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListEnvironmentsResponseTypeDef(TypedDict):
    Environments: list[EnvironmentSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]
