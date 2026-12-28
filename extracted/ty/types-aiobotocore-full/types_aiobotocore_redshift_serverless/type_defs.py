"""
Type annotations for redshift-serverless service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_redshift_serverless/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_redshift_serverless.type_defs import AssociationTypeDef

    data: AssociationTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Sequence
from datetime import datetime
from typing import Union

from .literals import (
    ExpressS3TableGranularityType,
    IdentityFederationModeType,
    LakehouseIdcRegistrationType,
    LakehouseRegistrationType,
    LogDestinationTypeType,
    LogExportType,
    ManagedWorkgroupStatusType,
    NamespaceStatusType,
    OfferingTypeType,
    PerformanceTargetStatusType,
    S3TableActionType,
    S3TableGranularityType,
    SnapshotStatusType,
    StateType,
    UsageLimitBreachActionType,
    UsageLimitPeriodType,
    UsageLimitUsageTypeType,
    WorkgroupStatusType,
)

if sys.version_info >= (3, 12):
    from typing import NotRequired, TypedDict
else:
    from typing_extensions import NotRequired, TypedDict


__all__ = (
    "AssociationTypeDef",
    "ConfigParameterTypeDef",
    "ConvertRecoveryPointToSnapshotRequestTypeDef",
    "ConvertRecoveryPointToSnapshotResponseTypeDef",
    "CreateCustomDomainAssociationRequestTypeDef",
    "CreateCustomDomainAssociationResponseTypeDef",
    "CreateEndpointAccessRequestTypeDef",
    "CreateEndpointAccessResponseTypeDef",
    "CreateNamespaceRequestTypeDef",
    "CreateNamespaceResponseTypeDef",
    "CreateReservationRequestTypeDef",
    "CreateReservationResponseTypeDef",
    "CreateRoleAssociationRequestTypeDef",
    "CreateRoleAssociationResponseTypeDef",
    "CreateScheduledActionRequestTypeDef",
    "CreateScheduledActionResponseTypeDef",
    "CreateSnapshotCopyConfigurationRequestTypeDef",
    "CreateSnapshotCopyConfigurationResponseTypeDef",
    "CreateSnapshotRequestTypeDef",
    "CreateSnapshotResponseTypeDef",
    "CreateSnapshotScheduleActionParametersOutputTypeDef",
    "CreateSnapshotScheduleActionParametersTypeDef",
    "CreateUsageLimitRequestTypeDef",
    "CreateUsageLimitResponseTypeDef",
    "CreateWorkgroupRequestTypeDef",
    "CreateWorkgroupResponseTypeDef",
    "DeleteCustomDomainAssociationRequestTypeDef",
    "DeleteEndpointAccessRequestTypeDef",
    "DeleteEndpointAccessResponseTypeDef",
    "DeleteNamespaceRequestTypeDef",
    "DeleteNamespaceResponseTypeDef",
    "DeleteResourcePolicyRequestTypeDef",
    "DeleteRoleAssociationRequestTypeDef",
    "DeleteRoleAssociationResponseTypeDef",
    "DeleteScheduledActionRequestTypeDef",
    "DeleteScheduledActionResponseTypeDef",
    "DeleteSnapshotCopyConfigurationRequestTypeDef",
    "DeleteSnapshotCopyConfigurationResponseTypeDef",
    "DeleteSnapshotRequestTypeDef",
    "DeleteSnapshotResponseTypeDef",
    "DeleteUsageLimitRequestTypeDef",
    "DeleteUsageLimitResponseTypeDef",
    "DeleteWorkgroupRequestTypeDef",
    "DeleteWorkgroupResponseTypeDef",
    "EndpointAccessTypeDef",
    "EndpointTypeDef",
    "ExpressConfigurationTypeDef",
    "ExpressS3TablePublishStatusTypeDef",
    "GetCredentialsRequestTypeDef",
    "GetCredentialsResponseTypeDef",
    "GetCustomDomainAssociationRequestTypeDef",
    "GetCustomDomainAssociationResponseTypeDef",
    "GetEndpointAccessRequestTypeDef",
    "GetEndpointAccessResponseTypeDef",
    "GetExpressConfigurationResponseTypeDef",
    "GetIdentityCenterAuthTokenRequestTypeDef",
    "GetIdentityCenterAuthTokenResponseTypeDef",
    "GetNamespaceRequestTypeDef",
    "GetNamespaceResponseTypeDef",
    "GetRecoveryPointRequestTypeDef",
    "GetRecoveryPointResponseTypeDef",
    "GetReservationOfferingRequestTypeDef",
    "GetReservationOfferingResponseTypeDef",
    "GetReservationRequestTypeDef",
    "GetReservationResponseTypeDef",
    "GetResourcePolicyRequestTypeDef",
    "GetResourcePolicyResponseTypeDef",
    "GetScheduledActionRequestTypeDef",
    "GetScheduledActionResponseTypeDef",
    "GetSnapshotRequestTypeDef",
    "GetSnapshotResponseTypeDef",
    "GetTableRestoreStatusRequestTypeDef",
    "GetTableRestoreStatusResponseTypeDef",
    "GetTrackRequestTypeDef",
    "GetTrackResponseTypeDef",
    "GetUsageLimitRequestTypeDef",
    "GetUsageLimitResponseTypeDef",
    "GetWorkgroupRequestTypeDef",
    "GetWorkgroupResponseTypeDef",
    "IamPrincipalInputTypeDef",
    "IamPrincipalOutputTypeDef",
    "IdentityConfigurationOutputTypeDef",
    "IdentityConfigurationTypeDef",
    "IdentityConfigurationUnionTypeDef",
    "IdentityFederationSettingTypeDef",
    "ListCustomDomainAssociationsRequestPaginateTypeDef",
    "ListCustomDomainAssociationsRequestTypeDef",
    "ListCustomDomainAssociationsResponseTypeDef",
    "ListEndpointAccessRequestPaginateTypeDef",
    "ListEndpointAccessRequestTypeDef",
    "ListEndpointAccessResponseTypeDef",
    "ListManagedWorkgroupsRequestPaginateTypeDef",
    "ListManagedWorkgroupsRequestTypeDef",
    "ListManagedWorkgroupsResponseTypeDef",
    "ListNamespacesRequestPaginateTypeDef",
    "ListNamespacesRequestTypeDef",
    "ListNamespacesResponseTypeDef",
    "ListRecoveryPointsRequestPaginateTypeDef",
    "ListRecoveryPointsRequestTypeDef",
    "ListRecoveryPointsResponseTypeDef",
    "ListReservationOfferingsRequestPaginateTypeDef",
    "ListReservationOfferingsRequestTypeDef",
    "ListReservationOfferingsResponseTypeDef",
    "ListReservationsRequestPaginateTypeDef",
    "ListReservationsRequestTypeDef",
    "ListReservationsResponseTypeDef",
    "ListRoleAssociationsRequestTypeDef",
    "ListRoleAssociationsResponseTypeDef",
    "ListScheduledActionsRequestPaginateTypeDef",
    "ListScheduledActionsRequestTypeDef",
    "ListScheduledActionsResponseTypeDef",
    "ListSnapshotCopyConfigurationsRequestPaginateTypeDef",
    "ListSnapshotCopyConfigurationsRequestTypeDef",
    "ListSnapshotCopyConfigurationsResponseTypeDef",
    "ListSnapshotsRequestPaginateTypeDef",
    "ListSnapshotsRequestTypeDef",
    "ListSnapshotsResponseTypeDef",
    "ListTableRestoreStatusRequestPaginateTypeDef",
    "ListTableRestoreStatusRequestTypeDef",
    "ListTableRestoreStatusResponseTypeDef",
    "ListTagsForResourceRequestTypeDef",
    "ListTagsForResourceResponseTypeDef",
    "ListTracksRequestPaginateTypeDef",
    "ListTracksRequestTypeDef",
    "ListTracksResponseTypeDef",
    "ListUsageLimitsRequestPaginateTypeDef",
    "ListUsageLimitsRequestTypeDef",
    "ListUsageLimitsResponseTypeDef",
    "ListWorkgroupsRequestPaginateTypeDef",
    "ListWorkgroupsRequestTypeDef",
    "ListWorkgroupsResponseTypeDef",
    "LoggingConfigurationStatusTypeDef",
    "LoggingConfigurationTypeDef",
    "ManagedWorkgroupListItemTypeDef",
    "NamespaceTypeDef",
    "NetworkInterfaceTypeDef",
    "PaginatorConfigTypeDef",
    "PerformanceTargetTypeDef",
    "PrincipalInputTypeDef",
    "PrincipalOutputTypeDef",
    "PutResourcePolicyRequestTypeDef",
    "PutResourcePolicyResponseTypeDef",
    "RecoveryPointTypeDef",
    "ReservationOfferingTypeDef",
    "ReservationTypeDef",
    "ResourcePolicyTypeDef",
    "ResponseMetadataTypeDef",
    "RestoreFromRecoveryPointRequestTypeDef",
    "RestoreFromRecoveryPointResponseTypeDef",
    "RestoreFromSnapshotRequestTypeDef",
    "RestoreFromSnapshotResponseTypeDef",
    "RestoreTableFromRecoveryPointRequestTypeDef",
    "RestoreTableFromRecoveryPointResponseTypeDef",
    "RestoreTableFromSnapshotRequestTypeDef",
    "RestoreTableFromSnapshotResponseTypeDef",
    "RoleAssociationEntryTypeDef",
    "S3TablePublishStatusTypeDef",
    "ScheduleOutputTypeDef",
    "ScheduleTypeDef",
    "ScheduleUnionTypeDef",
    "ScheduledActionAssociationTypeDef",
    "ScheduledActionResponseTypeDef",
    "ServerlessTrackTypeDef",
    "SnapshotCopyConfigurationTypeDef",
    "SnapshotTypeDef",
    "SystemRolesFederationSettingOutputTypeDef",
    "SystemRolesFederationSettingTypeDef",
    "TableRestoreStatusTypeDef",
    "TagResourceRequestTypeDef",
    "TagTypeDef",
    "TargetActionOutputTypeDef",
    "TargetActionTypeDef",
    "TargetActionUnionTypeDef",
    "TimestampTypeDef",
    "UntagResourceRequestTypeDef",
    "UpdateCustomDomainAssociationRequestTypeDef",
    "UpdateCustomDomainAssociationResponseTypeDef",
    "UpdateEndpointAccessRequestTypeDef",
    "UpdateEndpointAccessResponseTypeDef",
    "UpdateExpressConfigurationRequestTypeDef",
    "UpdateExpressConfigurationResponseTypeDef",
    "UpdateLakehouseConfigurationRequestTypeDef",
    "UpdateLakehouseConfigurationResponseTypeDef",
    "UpdateNamespaceRequestTypeDef",
    "UpdateNamespaceResponseTypeDef",
    "UpdateScheduledActionRequestTypeDef",
    "UpdateScheduledActionResponseTypeDef",
    "UpdateSnapshotCopyConfigurationRequestTypeDef",
    "UpdateSnapshotCopyConfigurationResponseTypeDef",
    "UpdateSnapshotRequestTypeDef",
    "UpdateSnapshotResponseTypeDef",
    "UpdateTargetTypeDef",
    "UpdateUsageLimitRequestTypeDef",
    "UpdateUsageLimitResponseTypeDef",
    "UpdateWorkgroupRequestTypeDef",
    "UpdateWorkgroupResponseTypeDef",
    "UsageLimitTypeDef",
    "VpcEndpointTypeDef",
    "VpcSecurityGroupMembershipTypeDef",
    "WorkgroupTypeDef",
)


class AssociationTypeDef(TypedDict):
    customDomainCertificateArn: NotRequired[str]
    customDomainCertificateExpiryTime: NotRequired[datetime]
    customDomainName: NotRequired[str]
    workgroupName: NotRequired[str]


class ConfigParameterTypeDef(TypedDict):
    parameterKey: NotRequired[str]
    parameterValue: NotRequired[str]


class TagTypeDef(TypedDict):
    key: str
    value: str


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class SnapshotTypeDef(TypedDict):
    namespaceName: NotRequired[str]
    namespaceArn: NotRequired[str]
    snapshotName: NotRequired[str]
    snapshotCreateTime: NotRequired[datetime]
    adminUsername: NotRequired[str]
    status: NotRequired[SnapshotStatusType]
    kmsKeyId: NotRequired[str]
    ownerAccount: NotRequired[str]
    totalBackupSizeInMegaBytes: NotRequired[float]
    actualIncrementalBackupSizeInMegaBytes: NotRequired[float]
    backupProgressInMegaBytes: NotRequired[float]
    currentBackupRateInMegaBytesPerSecond: NotRequired[float]
    estimatedSecondsToCompletion: NotRequired[int]
    elapsedTimeInSeconds: NotRequired[int]
    snapshotRetentionPeriod: NotRequired[int]
    snapshotRemainingDays: NotRequired[int]
    snapshotRetentionStartTime: NotRequired[datetime]
    snapshotArn: NotRequired[str]
    accountsWithRestoreAccess: NotRequired[list[str]]
    accountsWithProvisionedRestoreAccess: NotRequired[list[str]]
    adminPasswordSecretArn: NotRequired[str]
    adminPasswordSecretKmsKeyId: NotRequired[str]


class CreateCustomDomainAssociationRequestTypeDef(TypedDict):
    workgroupName: str
    customDomainName: str
    customDomainCertificateArn: str


class CreateEndpointAccessRequestTypeDef(TypedDict):
    endpointName: str
    subnetIds: Sequence[str]
    workgroupName: str
    vpcSecurityGroupIds: NotRequired[Sequence[str]]
    ownerAccount: NotRequired[str]


class CreateReservationRequestTypeDef(TypedDict):
    capacity: int
    offeringId: str
    clientToken: NotRequired[str]


TimestampTypeDef = Union[datetime, str]


class CreateSnapshotCopyConfigurationRequestTypeDef(TypedDict):
    namespaceName: str
    destinationRegion: str
    snapshotRetentionPeriod: NotRequired[int]
    destinationKmsKeyId: NotRequired[str]


class SnapshotCopyConfigurationTypeDef(TypedDict):
    snapshotCopyConfigurationId: NotRequired[str]
    snapshotCopyConfigurationArn: NotRequired[str]
    namespaceName: NotRequired[str]
    destinationRegion: NotRequired[str]
    snapshotRetentionPeriod: NotRequired[int]
    destinationKmsKeyId: NotRequired[str]


class CreateUsageLimitRequestTypeDef(TypedDict):
    resourceArn: str
    usageType: UsageLimitUsageTypeType
    amount: int
    period: NotRequired[UsageLimitPeriodType]
    breachAction: NotRequired[UsageLimitBreachActionType]


class UsageLimitTypeDef(TypedDict):
    usageLimitId: NotRequired[str]
    usageLimitArn: NotRequired[str]
    resourceArn: NotRequired[str]
    usageType: NotRequired[UsageLimitUsageTypeType]
    amount: NotRequired[int]
    period: NotRequired[UsageLimitPeriodType]
    breachAction: NotRequired[UsageLimitBreachActionType]


class PerformanceTargetTypeDef(TypedDict):
    status: NotRequired[PerformanceTargetStatusType]
    level: NotRequired[int]


class DeleteCustomDomainAssociationRequestTypeDef(TypedDict):
    workgroupName: str
    customDomainName: str


class DeleteEndpointAccessRequestTypeDef(TypedDict):
    endpointName: str


class DeleteNamespaceRequestTypeDef(TypedDict):
    namespaceName: str
    finalSnapshotName: NotRequired[str]
    finalSnapshotRetentionPeriod: NotRequired[int]


class DeleteResourcePolicyRequestTypeDef(TypedDict):
    resourceArn: str


class DeleteScheduledActionRequestTypeDef(TypedDict):
    scheduledActionName: str


class DeleteSnapshotCopyConfigurationRequestTypeDef(TypedDict):
    snapshotCopyConfigurationId: str


class DeleteSnapshotRequestTypeDef(TypedDict):
    snapshotName: str


class DeleteUsageLimitRequestTypeDef(TypedDict):
    usageLimitId: str


class DeleteWorkgroupRequestTypeDef(TypedDict):
    workgroupName: str


class VpcSecurityGroupMembershipTypeDef(TypedDict):
    vpcSecurityGroupId: NotRequired[str]
    status: NotRequired[str]


class ExpressS3TablePublishStatusTypeDef(TypedDict):
    s3Tables: NotRequired[list[str]]
    s3TableNamespace: NotRequired[str]
    s3TableGranularity: NotRequired[ExpressS3TableGranularityType]
    enabledAll: NotRequired[bool]
    lastIngestionTimes: NotRequired[dict[str, str]]


class GetCredentialsRequestTypeDef(TypedDict):
    dbName: NotRequired[str]
    durationSeconds: NotRequired[int]
    workgroupName: NotRequired[str]
    customDomainName: NotRequired[str]


class GetCustomDomainAssociationRequestTypeDef(TypedDict):
    customDomainName: str
    workgroupName: str


class GetEndpointAccessRequestTypeDef(TypedDict):
    endpointName: str


class GetIdentityCenterAuthTokenRequestTypeDef(TypedDict):
    workgroupNames: Sequence[str]


class GetNamespaceRequestTypeDef(TypedDict):
    namespaceName: str


class GetRecoveryPointRequestTypeDef(TypedDict):
    recoveryPointId: str


class RecoveryPointTypeDef(TypedDict):
    recoveryPointId: NotRequired[str]
    recoveryPointCreateTime: NotRequired[datetime]
    totalSizeInMegaBytes: NotRequired[float]
    namespaceName: NotRequired[str]
    workgroupName: NotRequired[str]
    namespaceArn: NotRequired[str]


class GetReservationOfferingRequestTypeDef(TypedDict):
    offeringId: str


class ReservationOfferingTypeDef(TypedDict):
    offeringId: NotRequired[str]
    duration: NotRequired[int]
    upfrontCharge: NotRequired[float]
    hourlyCharge: NotRequired[float]
    currencyCode: NotRequired[str]
    offeringType: NotRequired[OfferingTypeType]


class GetReservationRequestTypeDef(TypedDict):
    reservationId: str


class GetResourcePolicyRequestTypeDef(TypedDict):
    resourceArn: str


class ResourcePolicyTypeDef(TypedDict):
    resourceArn: NotRequired[str]
    policy: NotRequired[str]


class GetScheduledActionRequestTypeDef(TypedDict):
    scheduledActionName: str


class GetSnapshotRequestTypeDef(TypedDict):
    snapshotName: NotRequired[str]
    ownerAccount: NotRequired[str]
    snapshotArn: NotRequired[str]


class GetTableRestoreStatusRequestTypeDef(TypedDict):
    tableRestoreRequestId: str


class TableRestoreStatusTypeDef(TypedDict):
    tableRestoreRequestId: NotRequired[str]
    status: NotRequired[str]
    message: NotRequired[str]
    requestTime: NotRequired[datetime]
    namespaceName: NotRequired[str]
    workgroupName: NotRequired[str]
    snapshotName: NotRequired[str]
    progressInMegaBytes: NotRequired[int]
    totalDataInMegaBytes: NotRequired[int]
    sourceDatabaseName: NotRequired[str]
    sourceSchemaName: NotRequired[str]
    sourceTableName: NotRequired[str]
    targetDatabaseName: NotRequired[str]
    targetSchemaName: NotRequired[str]
    newTableName: NotRequired[str]
    recoveryPointId: NotRequired[str]


class GetTrackRequestTypeDef(TypedDict):
    trackName: str


class GetUsageLimitRequestTypeDef(TypedDict):
    usageLimitId: str


class GetWorkgroupRequestTypeDef(TypedDict):
    workgroupName: str


class IamPrincipalInputTypeDef(TypedDict):
    arn: str


class IamPrincipalOutputTypeDef(TypedDict):
    arn: str
    resolvedUniqueId: NotRequired[str]


class IdentityFederationSettingTypeDef(TypedDict):
    mode: NotRequired[IdentityFederationModeType]
    inherited: NotRequired[bool]


class SystemRolesFederationSettingOutputTypeDef(TypedDict):
    roles: NotRequired[list[str]]
    inherited: NotRequired[bool]


class SystemRolesFederationSettingTypeDef(TypedDict):
    roles: NotRequired[Sequence[str]]
    inherited: NotRequired[bool]


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListCustomDomainAssociationsRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]
    customDomainName: NotRequired[str]
    customDomainCertificateArn: NotRequired[str]


class ListEndpointAccessRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]
    workgroupName: NotRequired[str]
    vpcId: NotRequired[str]
    ownerAccount: NotRequired[str]


class ListManagedWorkgroupsRequestTypeDef(TypedDict):
    sourceArn: NotRequired[str]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ManagedWorkgroupListItemTypeDef(TypedDict):
    managedWorkgroupName: NotRequired[str]
    managedWorkgroupId: NotRequired[str]
    sourceArn: NotRequired[str]
    status: NotRequired[ManagedWorkgroupStatusType]
    creationDate: NotRequired[datetime]


class ListNamespacesRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListReservationOfferingsRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListReservationsRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListRoleAssociationsRequestTypeDef(TypedDict):
    targetArn: str
    roleType: NotRequired[str]


class ListScheduledActionsRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]
    namespaceName: NotRequired[str]


class ScheduledActionAssociationTypeDef(TypedDict):
    namespaceName: NotRequired[str]
    scheduledActionName: NotRequired[str]


class ListSnapshotCopyConfigurationsRequestTypeDef(TypedDict):
    namespaceName: NotRequired[str]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListTableRestoreStatusRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]
    namespaceName: NotRequired[str]
    workgroupName: NotRequired[str]


class ListTagsForResourceRequestTypeDef(TypedDict):
    resourceArn: str


class ListTracksRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListUsageLimitsRequestTypeDef(TypedDict):
    resourceArn: NotRequired[str]
    usageType: NotRequired[UsageLimitUsageTypeType]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListWorkgroupsRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]
    ownerAccount: NotRequired[str]


class LoggingConfigurationTypeDef(TypedDict):
    logExports: NotRequired[Sequence[LogExportType]]
    logDestinationType: NotRequired[LogDestinationTypeType]
    s3TableAction: NotRequired[S3TableActionType]
    s3TableNames: NotRequired[Sequence[str]]
    s3TableKmsKeyId: NotRequired[str]
    s3TableGranularity: NotRequired[ExpressS3TableGranularityType]


class S3TablePublishStatusTypeDef(TypedDict):
    s3Tables: NotRequired[list[str]]
    s3TableNamespace: NotRequired[str]
    s3TableGranularity: NotRequired[S3TableGranularityType]
    enabledAll: NotRequired[bool]
    lastIngestionTimes: NotRequired[dict[str, str]]


class NetworkInterfaceTypeDef(TypedDict):
    networkInterfaceId: NotRequired[str]
    subnetId: NotRequired[str]
    privateIpAddress: NotRequired[str]
    availabilityZone: NotRequired[str]
    ipv6Address: NotRequired[str]


class PutResourcePolicyRequestTypeDef(TypedDict):
    resourceArn: str
    policy: str


class RestoreFromRecoveryPointRequestTypeDef(TypedDict):
    recoveryPointId: str
    namespaceName: str
    workgroupName: str
    maintainIntegration: NotRequired[bool]


class RestoreFromSnapshotRequestTypeDef(TypedDict):
    namespaceName: str
    workgroupName: str
    snapshotName: NotRequired[str]
    snapshotArn: NotRequired[str]
    ownerAccount: NotRequired[str]
    manageAdminPassword: NotRequired[bool]
    adminPasswordSecretKmsKeyId: NotRequired[str]
    maintainIntegration: NotRequired[bool]


class RestoreTableFromRecoveryPointRequestTypeDef(TypedDict):
    namespaceName: str
    workgroupName: str
    recoveryPointId: str
    sourceDatabaseName: str
    sourceTableName: str
    newTableName: str
    sourceSchemaName: NotRequired[str]
    targetDatabaseName: NotRequired[str]
    targetSchemaName: NotRequired[str]
    activateCaseSensitiveIdentifier: NotRequired[bool]


class RestoreTableFromSnapshotRequestTypeDef(TypedDict):
    namespaceName: str
    workgroupName: str
    snapshotName: str
    sourceDatabaseName: str
    sourceTableName: str
    newTableName: str
    sourceSchemaName: NotRequired[str]
    targetDatabaseName: NotRequired[str]
    targetSchemaName: NotRequired[str]
    activateCaseSensitiveIdentifier: NotRequired[bool]


class ScheduleOutputTypeDef(TypedDict):
    at: NotRequired[datetime]
    cron: NotRequired[str]


class UpdateTargetTypeDef(TypedDict):
    trackName: NotRequired[str]
    workgroupVersion: NotRequired[str]


class UntagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tagKeys: Sequence[str]


class UpdateCustomDomainAssociationRequestTypeDef(TypedDict):
    workgroupName: str
    customDomainName: str
    customDomainCertificateArn: str


class UpdateEndpointAccessRequestTypeDef(TypedDict):
    endpointName: str
    vpcSecurityGroupIds: NotRequired[Sequence[str]]


class UpdateLakehouseConfigurationRequestTypeDef(TypedDict):
    namespaceName: str
    lakehouseRegistration: NotRequired[LakehouseRegistrationType]
    catalogName: NotRequired[str]
    lakehouseIdcRegistration: NotRequired[LakehouseIdcRegistrationType]
    lakehouseIdcApplicationArn: NotRequired[str]
    dryRun: NotRequired[bool]


class UpdateSnapshotCopyConfigurationRequestTypeDef(TypedDict):
    snapshotCopyConfigurationId: str
    snapshotRetentionPeriod: NotRequired[int]


class UpdateSnapshotRequestTypeDef(TypedDict):
    snapshotName: str
    retentionPeriod: NotRequired[int]


class UpdateUsageLimitRequestTypeDef(TypedDict):
    usageLimitId: str
    amount: NotRequired[int]
    breachAction: NotRequired[UsageLimitBreachActionType]


class ConvertRecoveryPointToSnapshotRequestTypeDef(TypedDict):
    recoveryPointId: str
    snapshotName: str
    retentionPeriod: NotRequired[int]
    tags: NotRequired[Sequence[TagTypeDef]]


class CreateSnapshotRequestTypeDef(TypedDict):
    namespaceName: str
    snapshotName: str
    retentionPeriod: NotRequired[int]
    tags: NotRequired[Sequence[TagTypeDef]]


class CreateSnapshotScheduleActionParametersOutputTypeDef(TypedDict):
    namespaceName: str
    snapshotNamePrefix: str
    retentionPeriod: NotRequired[int]
    tags: NotRequired[list[TagTypeDef]]


class CreateSnapshotScheduleActionParametersTypeDef(TypedDict):
    namespaceName: str
    snapshotNamePrefix: str
    retentionPeriod: NotRequired[int]
    tags: NotRequired[Sequence[TagTypeDef]]


class TagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tags: Sequence[TagTypeDef]


class CreateCustomDomainAssociationResponseTypeDef(TypedDict):
    customDomainName: str
    workgroupName: str
    customDomainCertificateArn: str
    customDomainCertificateExpiryTime: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetCredentialsResponseTypeDef(TypedDict):
    dbUser: str
    dbPassword: str
    expiration: datetime
    nextRefreshTime: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetCustomDomainAssociationResponseTypeDef(TypedDict):
    customDomainName: str
    workgroupName: str
    customDomainCertificateArn: str
    customDomainCertificateExpiryTime: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetIdentityCenterAuthTokenResponseTypeDef(TypedDict):
    token: str
    expirationTime: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class ListCustomDomainAssociationsResponseTypeDef(TypedDict):
    associations: list[AssociationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListTagsForResourceResponseTypeDef(TypedDict):
    tags: list[TagTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateCustomDomainAssociationResponseTypeDef(TypedDict):
    customDomainName: str
    workgroupName: str
    customDomainCertificateArn: str
    customDomainCertificateExpiryTime: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateLakehouseConfigurationResponseTypeDef(TypedDict):
    namespaceName: str
    lakehouseIdcApplicationArn: str
    lakehouseRegistrationStatus: str
    catalogArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class ConvertRecoveryPointToSnapshotResponseTypeDef(TypedDict):
    snapshot: SnapshotTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateSnapshotResponseTypeDef(TypedDict):
    snapshot: SnapshotTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteSnapshotResponseTypeDef(TypedDict):
    snapshot: SnapshotTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetSnapshotResponseTypeDef(TypedDict):
    snapshot: SnapshotTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListSnapshotsResponseTypeDef(TypedDict):
    snapshots: list[SnapshotTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class UpdateSnapshotResponseTypeDef(TypedDict):
    snapshot: SnapshotTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListRecoveryPointsRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]
    startTime: NotRequired[TimestampTypeDef]
    endTime: NotRequired[TimestampTypeDef]
    namespaceName: NotRequired[str]
    namespaceArn: NotRequired[str]


class ListSnapshotsRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]
    namespaceName: NotRequired[str]
    namespaceArn: NotRequired[str]
    ownerAccount: NotRequired[str]
    startTime: NotRequired[TimestampTypeDef]
    endTime: NotRequired[TimestampTypeDef]


class ScheduleTypeDef(TypedDict):
    at: NotRequired[TimestampTypeDef]
    cron: NotRequired[str]


class CreateSnapshotCopyConfigurationResponseTypeDef(TypedDict):
    snapshotCopyConfiguration: SnapshotCopyConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteSnapshotCopyConfigurationResponseTypeDef(TypedDict):
    snapshotCopyConfiguration: SnapshotCopyConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListSnapshotCopyConfigurationsResponseTypeDef(TypedDict):
    snapshotCopyConfigurations: list[SnapshotCopyConfigurationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class UpdateSnapshotCopyConfigurationResponseTypeDef(TypedDict):
    snapshotCopyConfiguration: SnapshotCopyConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateUsageLimitResponseTypeDef(TypedDict):
    usageLimit: UsageLimitTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteUsageLimitResponseTypeDef(TypedDict):
    usageLimit: UsageLimitTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetUsageLimitResponseTypeDef(TypedDict):
    usageLimit: UsageLimitTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListUsageLimitsResponseTypeDef(TypedDict):
    usageLimits: list[UsageLimitTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class UpdateUsageLimitResponseTypeDef(TypedDict):
    usageLimit: UsageLimitTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateWorkgroupRequestTypeDef(TypedDict):
    workgroupName: str
    namespaceName: str
    baseCapacity: NotRequired[int]
    enhancedVpcRouting: NotRequired[bool]
    configParameters: NotRequired[Sequence[ConfigParameterTypeDef]]
    securityGroupIds: NotRequired[Sequence[str]]
    subnetIds: NotRequired[Sequence[str]]
    publiclyAccessible: NotRequired[bool]
    tags: NotRequired[Sequence[TagTypeDef]]
    port: NotRequired[int]
    maxCapacity: NotRequired[int]
    pricePerformanceTarget: NotRequired[PerformanceTargetTypeDef]
    ipAddressType: NotRequired[str]
    trackName: NotRequired[str]
    extraComputeForAutomaticOptimization: NotRequired[bool]


class UpdateWorkgroupRequestTypeDef(TypedDict):
    workgroupName: str
    baseCapacity: NotRequired[int]
    enhancedVpcRouting: NotRequired[bool]
    configParameters: NotRequired[Sequence[ConfigParameterTypeDef]]
    publiclyAccessible: NotRequired[bool]
    subnetIds: NotRequired[Sequence[str]]
    securityGroupIds: NotRequired[Sequence[str]]
    port: NotRequired[int]
    maxCapacity: NotRequired[int]
    ipAddressType: NotRequired[str]
    pricePerformanceTarget: NotRequired[PerformanceTargetTypeDef]
    trackName: NotRequired[str]
    extraComputeForAutomaticOptimization: NotRequired[bool]


class LoggingConfigurationStatusTypeDef(TypedDict):
    logExports: NotRequired[list[LogExportType]]
    s3TablePublishStatus: NotRequired[ExpressS3TablePublishStatusTypeDef]


class GetRecoveryPointResponseTypeDef(TypedDict):
    recoveryPoint: RecoveryPointTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListRecoveryPointsResponseTypeDef(TypedDict):
    recoveryPoints: list[RecoveryPointTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class GetReservationOfferingResponseTypeDef(TypedDict):
    reservationOffering: ReservationOfferingTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListReservationOfferingsResponseTypeDef(TypedDict):
    reservationOfferingsList: list[ReservationOfferingTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ReservationTypeDef(TypedDict):
    reservationId: NotRequired[str]
    reservationArn: NotRequired[str]
    startDate: NotRequired[datetime]
    endDate: NotRequired[datetime]
    capacity: NotRequired[int]
    offering: NotRequired[ReservationOfferingTypeDef]
    status: NotRequired[str]


class GetResourcePolicyResponseTypeDef(TypedDict):
    resourcePolicy: ResourcePolicyTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PutResourcePolicyResponseTypeDef(TypedDict):
    resourcePolicy: ResourcePolicyTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetTableRestoreStatusResponseTypeDef(TypedDict):
    tableRestoreStatus: TableRestoreStatusTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListTableRestoreStatusResponseTypeDef(TypedDict):
    tableRestoreStatuses: list[TableRestoreStatusTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class RestoreTableFromRecoveryPointResponseTypeDef(TypedDict):
    tableRestoreStatus: TableRestoreStatusTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class RestoreTableFromSnapshotResponseTypeDef(TypedDict):
    tableRestoreStatus: TableRestoreStatusTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PrincipalInputTypeDef(TypedDict):
    iam: NotRequired[IamPrincipalInputTypeDef]


class PrincipalOutputTypeDef(TypedDict):
    iam: NotRequired[IamPrincipalOutputTypeDef]


class IdentityConfigurationOutputTypeDef(TypedDict):
    identityFederation: NotRequired[IdentityFederationSettingTypeDef]
    systemRolesFederation: NotRequired[SystemRolesFederationSettingOutputTypeDef]


class IdentityConfigurationTypeDef(TypedDict):
    identityFederation: NotRequired[IdentityFederationSettingTypeDef]
    systemRolesFederation: NotRequired[SystemRolesFederationSettingTypeDef]


class ListCustomDomainAssociationsRequestPaginateTypeDef(TypedDict):
    customDomainName: NotRequired[str]
    customDomainCertificateArn: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListEndpointAccessRequestPaginateTypeDef(TypedDict):
    workgroupName: NotRequired[str]
    vpcId: NotRequired[str]
    ownerAccount: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListManagedWorkgroupsRequestPaginateTypeDef(TypedDict):
    sourceArn: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListNamespacesRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListRecoveryPointsRequestPaginateTypeDef(TypedDict):
    startTime: NotRequired[TimestampTypeDef]
    endTime: NotRequired[TimestampTypeDef]
    namespaceName: NotRequired[str]
    namespaceArn: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListReservationOfferingsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListReservationsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListScheduledActionsRequestPaginateTypeDef(TypedDict):
    namespaceName: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSnapshotCopyConfigurationsRequestPaginateTypeDef(TypedDict):
    namespaceName: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSnapshotsRequestPaginateTypeDef(TypedDict):
    namespaceName: NotRequired[str]
    namespaceArn: NotRequired[str]
    ownerAccount: NotRequired[str]
    startTime: NotRequired[TimestampTypeDef]
    endTime: NotRequired[TimestampTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTableRestoreStatusRequestPaginateTypeDef(TypedDict):
    namespaceName: NotRequired[str]
    workgroupName: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTracksRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListUsageLimitsRequestPaginateTypeDef(TypedDict):
    resourceArn: NotRequired[str]
    usageType: NotRequired[UsageLimitUsageTypeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListWorkgroupsRequestPaginateTypeDef(TypedDict):
    ownerAccount: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListManagedWorkgroupsResponseTypeDef(TypedDict):
    managedWorkgroups: list[ManagedWorkgroupListItemTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListScheduledActionsResponseTypeDef(TypedDict):
    scheduledActions: list[ScheduledActionAssociationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class UpdateExpressConfigurationRequestTypeDef(TypedDict):
    configParameters: NotRequired[Sequence[ConfigParameterTypeDef]]
    maxCapacity: NotRequired[int]
    loggingConfiguration: NotRequired[LoggingConfigurationTypeDef]


class VpcEndpointTypeDef(TypedDict):
    vpcEndpointId: NotRequired[str]
    vpcId: NotRequired[str]
    networkInterfaces: NotRequired[list[NetworkInterfaceTypeDef]]


class ServerlessTrackTypeDef(TypedDict):
    trackName: NotRequired[str]
    workgroupVersion: NotRequired[str]
    updateTargets: NotRequired[list[UpdateTargetTypeDef]]


class TargetActionOutputTypeDef(TypedDict):
    createSnapshot: NotRequired[CreateSnapshotScheduleActionParametersOutputTypeDef]


class TargetActionTypeDef(TypedDict):
    createSnapshot: NotRequired[CreateSnapshotScheduleActionParametersTypeDef]


ScheduleUnionTypeDef = Union[ScheduleTypeDef, ScheduleOutputTypeDef]


class CreateReservationResponseTypeDef(TypedDict):
    reservation: ReservationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetReservationResponseTypeDef(TypedDict):
    reservation: ReservationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListReservationsResponseTypeDef(TypedDict):
    reservationsList: list[ReservationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateRoleAssociationRequestTypeDef(TypedDict):
    targetArn: str
    roleType: str
    principal: PrincipalInputTypeDef


class DeleteRoleAssociationRequestTypeDef(TypedDict):
    targetArn: str
    roleType: str
    principal: PrincipalInputTypeDef


class CreateRoleAssociationResponseTypeDef(TypedDict):
    targetArn: str
    roleType: str
    principal: PrincipalOutputTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteRoleAssociationResponseTypeDef(TypedDict):
    targetArn: str
    roleType: str
    principal: PrincipalOutputTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class RoleAssociationEntryTypeDef(TypedDict):
    roleType: str
    principals: list[PrincipalOutputTypeDef]


class NamespaceTypeDef(TypedDict):
    namespaceArn: NotRequired[str]
    namespaceId: NotRequired[str]
    namespaceName: NotRequired[str]
    adminUsername: NotRequired[str]
    dbName: NotRequired[str]
    kmsKeyId: NotRequired[str]
    defaultIamRoleArn: NotRequired[str]
    iamRoles: NotRequired[list[str]]
    logExports: NotRequired[list[LogExportType]]
    status: NotRequired[NamespaceStatusType]
    creationDate: NotRequired[datetime]
    adminPasswordSecretArn: NotRequired[str]
    adminPasswordSecretKmsKeyId: NotRequired[str]
    lakehouseRegistrationStatus: NotRequired[str]
    catalogArn: NotRequired[str]
    s3TablePublishStatus: NotRequired[S3TablePublishStatusTypeDef]
    identityConfiguration: NotRequired[IdentityConfigurationOutputTypeDef]


IdentityConfigurationUnionTypeDef = Union[
    IdentityConfigurationTypeDef, IdentityConfigurationOutputTypeDef
]


class EndpointAccessTypeDef(TypedDict):
    endpointName: NotRequired[str]
    endpointStatus: NotRequired[str]
    workgroupName: NotRequired[str]
    endpointCreateTime: NotRequired[datetime]
    port: NotRequired[int]
    address: NotRequired[str]
    subnetIds: NotRequired[list[str]]
    vpcSecurityGroups: NotRequired[list[VpcSecurityGroupMembershipTypeDef]]
    vpcEndpoint: NotRequired[VpcEndpointTypeDef]
    endpointArn: NotRequired[str]


class EndpointTypeDef(TypedDict):
    address: NotRequired[str]
    port: NotRequired[int]
    vpcEndpoints: NotRequired[list[VpcEndpointTypeDef]]


class GetTrackResponseTypeDef(TypedDict):
    track: ServerlessTrackTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListTracksResponseTypeDef(TypedDict):
    tracks: list[ServerlessTrackTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ScheduledActionResponseTypeDef(TypedDict):
    scheduledActionName: NotRequired[str]
    schedule: NotRequired[ScheduleOutputTypeDef]
    scheduledActionDescription: NotRequired[str]
    nextInvocations: NotRequired[list[datetime]]
    roleArn: NotRequired[str]
    state: NotRequired[StateType]
    startTime: NotRequired[datetime]
    endTime: NotRequired[datetime]
    targetAction: NotRequired[TargetActionOutputTypeDef]
    namespaceName: NotRequired[str]
    scheduledActionUuid: NotRequired[str]


TargetActionUnionTypeDef = Union[TargetActionTypeDef, TargetActionOutputTypeDef]


class ListRoleAssociationsResponseTypeDef(TypedDict):
    targetArn: str
    roleAssociations: list[RoleAssociationEntryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class CreateNamespaceResponseTypeDef(TypedDict):
    namespace: NamespaceTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteNamespaceResponseTypeDef(TypedDict):
    namespace: NamespaceTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetNamespaceResponseTypeDef(TypedDict):
    namespace: NamespaceTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListNamespacesResponseTypeDef(TypedDict):
    namespaces: list[NamespaceTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class RestoreFromRecoveryPointResponseTypeDef(TypedDict):
    recoveryPointId: str
    namespace: NamespaceTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class RestoreFromSnapshotResponseTypeDef(TypedDict):
    snapshotName: str
    ownerAccount: str
    namespace: NamespaceTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateNamespaceResponseTypeDef(TypedDict):
    namespace: NamespaceTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateNamespaceRequestTypeDef(TypedDict):
    namespaceName: str
    adminUsername: NotRequired[str]
    adminUserPassword: NotRequired[str]
    dbName: NotRequired[str]
    kmsKeyId: NotRequired[str]
    defaultIamRoleArn: NotRequired[str]
    iamRoles: NotRequired[Sequence[str]]
    logExports: NotRequired[Sequence[LogExportType]]
    tags: NotRequired[Sequence[TagTypeDef]]
    manageAdminPassword: NotRequired[bool]
    adminPasswordSecretKmsKeyId: NotRequired[str]
    redshiftIdcApplicationArn: NotRequired[str]
    identityConfiguration: NotRequired[IdentityConfigurationUnionTypeDef]


class UpdateNamespaceRequestTypeDef(TypedDict):
    namespaceName: str
    adminUserPassword: NotRequired[str]
    adminUsername: NotRequired[str]
    kmsKeyId: NotRequired[str]
    defaultIamRoleArn: NotRequired[str]
    iamRoles: NotRequired[Sequence[str]]
    logExports: NotRequired[Sequence[LogExportType]]
    manageAdminPassword: NotRequired[bool]
    adminPasswordSecretKmsKeyId: NotRequired[str]
    logDestinationType: NotRequired[LogDestinationTypeType]
    s3TableAction: NotRequired[S3TableActionType]
    s3TableNames: NotRequired[Sequence[str]]
    s3TableKmsKeyId: NotRequired[str]
    s3TableGranularity: NotRequired[S3TableGranularityType]
    identityConfiguration: NotRequired[IdentityConfigurationUnionTypeDef]


class CreateEndpointAccessResponseTypeDef(TypedDict):
    endpoint: EndpointAccessTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteEndpointAccessResponseTypeDef(TypedDict):
    endpoint: EndpointAccessTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetEndpointAccessResponseTypeDef(TypedDict):
    endpoint: EndpointAccessTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListEndpointAccessResponseTypeDef(TypedDict):
    endpoints: list[EndpointAccessTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class UpdateEndpointAccessResponseTypeDef(TypedDict):
    endpoint: EndpointAccessTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ExpressConfigurationTypeDef(TypedDict):
    workgroupArn: NotRequired[str]
    workgroupName: NotRequired[str]
    configParameters: NotRequired[list[ConfigParameterTypeDef]]
    maxCapacity: NotRequired[int]
    endpoint: NotRequired[EndpointTypeDef]
    dbName: NotRequired[str]
    loggingConfiguration: NotRequired[LoggingConfigurationStatusTypeDef]


class WorkgroupTypeDef(TypedDict):
    workgroupId: NotRequired[str]
    workgroupArn: NotRequired[str]
    workgroupName: NotRequired[str]
    namespaceName: NotRequired[str]
    baseCapacity: NotRequired[int]
    enhancedVpcRouting: NotRequired[bool]
    configParameters: NotRequired[list[ConfigParameterTypeDef]]
    securityGroupIds: NotRequired[list[str]]
    subnetIds: NotRequired[list[str]]
    status: NotRequired[WorkgroupStatusType]
    endpoint: NotRequired[EndpointTypeDef]
    publiclyAccessible: NotRequired[bool]
    creationDate: NotRequired[datetime]
    port: NotRequired[int]
    customDomainName: NotRequired[str]
    customDomainCertificateArn: NotRequired[str]
    customDomainCertificateExpiryTime: NotRequired[datetime]
    workgroupVersion: NotRequired[str]
    patchVersion: NotRequired[str]
    maxCapacity: NotRequired[int]
    crossAccountVpcs: NotRequired[list[str]]
    ipAddressType: NotRequired[str]
    pricePerformanceTarget: NotRequired[PerformanceTargetTypeDef]
    trackName: NotRequired[str]
    pendingTrackName: NotRequired[str]
    extraComputeForAutomaticOptimization: NotRequired[bool]


class CreateScheduledActionResponseTypeDef(TypedDict):
    scheduledAction: ScheduledActionResponseTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteScheduledActionResponseTypeDef(TypedDict):
    scheduledAction: ScheduledActionResponseTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetScheduledActionResponseTypeDef(TypedDict):
    scheduledAction: ScheduledActionResponseTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateScheduledActionResponseTypeDef(TypedDict):
    scheduledAction: ScheduledActionResponseTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateScheduledActionRequestTypeDef(TypedDict):
    scheduledActionName: str
    targetAction: TargetActionUnionTypeDef
    schedule: ScheduleUnionTypeDef
    roleArn: str
    namespaceName: str
    enabled: NotRequired[bool]
    scheduledActionDescription: NotRequired[str]
    startTime: NotRequired[TimestampTypeDef]
    endTime: NotRequired[TimestampTypeDef]


class UpdateScheduledActionRequestTypeDef(TypedDict):
    scheduledActionName: str
    targetAction: NotRequired[TargetActionUnionTypeDef]
    schedule: NotRequired[ScheduleUnionTypeDef]
    roleArn: NotRequired[str]
    enabled: NotRequired[bool]
    scheduledActionDescription: NotRequired[str]
    startTime: NotRequired[TimestampTypeDef]
    endTime: NotRequired[TimestampTypeDef]


class GetExpressConfigurationResponseTypeDef(TypedDict):
    expressConfiguration: ExpressConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateExpressConfigurationResponseTypeDef(TypedDict):
    expressConfiguration: ExpressConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateWorkgroupResponseTypeDef(TypedDict):
    workgroup: WorkgroupTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteWorkgroupResponseTypeDef(TypedDict):
    workgroup: WorkgroupTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetWorkgroupResponseTypeDef(TypedDict):
    workgroup: WorkgroupTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListWorkgroupsResponseTypeDef(TypedDict):
    workgroups: list[WorkgroupTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class UpdateWorkgroupResponseTypeDef(TypedDict):
    workgroup: WorkgroupTypeDef
    ResponseMetadata: ResponseMetadataTypeDef
