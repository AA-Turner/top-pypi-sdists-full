"""
Type annotations for opensearch service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearch/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_opensearch.type_defs import NaturalLanguageQueryGenerationOptionsInputTypeDef

    data: NaturalLanguageQueryGenerationOptionsInputTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Union

from .literals import (
    ActionSeverityType,
    ActionStatusType,
    ActionTypeType,
    AppConfigTypeType,
    ApplicationStatusType,
    AutoTuneDesiredStateType,
    AutoTuneStateType,
    CapabilityStatusType,
    ClonedBlueGreenScheduledActionTypeType,
    ConfigChangeStatusType,
    ConnectionModeType,
    CutoverStatusType,
    CutoverTargetType,
    DataSourceAttachmentStatusType,
    DataSourceStatusType,
    DeploymentStatusType,
    DeploymentStrategyType,
    DescribePackagesFilterNameType,
    DiffStatusType,
    DomainHealthType,
    DomainPackageStatusType,
    DomainProcessingStatusTypeType,
    DomainStateType,
    DomainUseCaseType,
    DryRunModeType,
    EncryptionModeType,
    EngineModeType,
    EngineTypeType,
    InboundConnectionStatusCodeType,
    IndexStatusType,
    IngestionInitialScanType,
    IngestionIssueCodeType,
    IngestionJobStatusType,
    IngestionStateType,
    IngestionStreamStatusType,
    InitiatedByType,
    InsightEntityTypeType,
    InsightFeedbackThumbsType,
    InsightFieldTypeType,
    InsightPriorityLevelType,
    InsightResponseStatusType,
    InsightSortOrderType,
    InsightStatusType,
    InsightTypeType,
    IPAddressTypeType,
    LogTypeType,
    MaintenanceStatusType,
    MaintenanceTypeType,
    MasterNodeStatusType,
    NaturalLanguageQueryGenerationCurrentStateType,
    NaturalLanguageQueryGenerationDesiredStateType,
    NodeStatusType,
    NodeTypeType,
    OpenSearchPartitionInstanceTypeType,
    OpenSearchWarmPartitionInstanceTypeType,
    OptionStateType,
    OutboundConnectionStatusCodeType,
    OverallChangeStatusType,
    PackageScopeOperationEnumType,
    PackageStatusType,
    PackageTypeType,
    PauseStateType,
    PrincipalTypeType,
    PropertyValueTypeType,
    ReplicationRoleType,
    ReplicationStatusType,
    RequirementLevelType,
    ReservedInstancePaymentOptionType,
    RetentionActionType,
    RolesKeyIdCOptionType,
    RollbackOnDisableType,
    ScheduleAtType,
    ScheduledAutoTuneActionTypeType,
    ScheduledAutoTuneSeverityTypeType,
    ScheduledByType,
    SkipUnavailableStatusType,
    SubjectKeyIdCOptionType,
    TLSSecurityPolicyType,
    TrafficSplitStatusType,
    UpgradeStatusType,
    UpgradeStepType,
    ValidationFailureSeverityType,
    VolumeTypeType,
    VpcEndpointErrorCodeType,
    VpcEndpointStatusType,
    ZoneStatusType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AIMLOptionsInputTypeDef",
    "AIMLOptionsOutputTypeDef",
    "AIMLOptionsStatusTypeDef",
    "AWSDomainInformationTypeDef",
    "AcceptInboundConnectionRequestTypeDef",
    "AcceptInboundConnectionResponseTypeDef",
    "AccessPoliciesStatusTypeDef",
    "AddDataSourceRequestTypeDef",
    "AddDataSourceResponseTypeDef",
    "AddDirectQueryDataSourceRequestTypeDef",
    "AddDirectQueryDataSourceResponseTypeDef",
    "AddReplicationPeerRequestTypeDef",
    "AddReplicationPeerResponseTypeDef",
    "AddTagsRequestTypeDef",
    "AdditionalLimitTypeDef",
    "AdvancedOptionsStatusTypeDef",
    "AdvancedSecurityOptionsInputTypeDef",
    "AdvancedSecurityOptionsStatusTypeDef",
    "AdvancedSecurityOptionsTypeDef",
    "AppConfigTypeDef",
    "ApplicationSummaryTypeDef",
    "AssociatePackageRequestTypeDef",
    "AssociatePackageResponseTypeDef",
    "AssociatePackagesRequestTypeDef",
    "AssociatePackagesResponseTypeDef",
    "AttachDataSourceRequestTypeDef",
    "AttachDataSourceResponseTypeDef",
    "AuthorizeVpcEndpointAccessRequestTypeDef",
    "AuthorizeVpcEndpointAccessResponseTypeDef",
    "AuthorizedPrincipalTypeDef",
    "AutoTuneDetailsTypeDef",
    "AutoTuneMaintenanceScheduleOutputTypeDef",
    "AutoTuneMaintenanceScheduleTypeDef",
    "AutoTuneMaintenanceScheduleUnionTypeDef",
    "AutoTuneOptionsExtraTypeDef",
    "AutoTuneOptionsInputTypeDef",
    "AutoTuneOptionsOutputTypeDef",
    "AutoTuneOptionsStatusTypeDef",
    "AutoTuneOptionsTypeDef",
    "AutoTuneOptionsUnionTypeDef",
    "AutoTuneStatusTypeDef",
    "AutoTuneTypeDef",
    "AutomatedSnapshotPauseOptionsStatusTypeDef",
    "AutomatedSnapshotPauseOptionsTypeDef",
    "AutomatedSnapshotPauseRequestOptionsTypeDef",
    "AvailabilityZoneInfoTypeDef",
    "CancelDomainConfigChangeRequestTypeDef",
    "CancelDomainConfigChangeResponseTypeDef",
    "CancelIngestionJobRequestTypeDef",
    "CancelIngestionJobResponseTypeDef",
    "CancelServiceSoftwareUpdateRequestTypeDef",
    "CancelServiceSoftwareUpdateResponseTypeDef",
    "CancelledChangePropertyTypeDef",
    "CapabilityBaseRequestConfigTypeDef",
    "CapabilityBaseResponseConfigTypeDef",
    "CapabilityExtendedResponseConfigTypeDef",
    "CapabilityFailureTypeDef",
    "CatalogConfigurationTypeDef",
    "CatalogOptionsStatusTypeDef",
    "CatalogOptionsTypeDef",
    "CategoryDiffResultTypeDef",
    "ChangeProgressDetailsTypeDef",
    "ChangeProgressStageTypeDef",
    "ChangeProgressStatusDetailsTypeDef",
    "ClonedBlueGreenOptionsTypeDef",
    "ClonedBlueGreenScheduledActionTypeDef",
    "ClonedBlueGreenUpgradeDetailsTypeDef",
    "CloudWatchDirectQueryDataSourceTypeDef",
    "ClusterConfigOutputTypeDef",
    "ClusterConfigStatusTypeDef",
    "ClusterConfigTypeDef",
    "ClusterConfigUnionTypeDef",
    "CognitoOptionsStatusTypeDef",
    "CognitoOptionsTypeDef",
    "ColdStorageOptionsTypeDef",
    "CompareDomainConfigurationRequestTypeDef",
    "CompareDomainConfigurationResponseTypeDef",
    "CompatibleVersionsMapTypeDef",
    "ConnectionPropertiesTypeDef",
    "CreateApplicationRequestTypeDef",
    "CreateApplicationResponseTypeDef",
    "CreateDomainRequestTypeDef",
    "CreateDomainResponseTypeDef",
    "CreateIndexRequestTypeDef",
    "CreateIndexResponseTypeDef",
    "CreateIngestionJobRequestTypeDef",
    "CreateIngestionJobResponseTypeDef",
    "CreateIngestionStreamRequestTypeDef",
    "CreateIngestionStreamResponseTypeDef",
    "CreateOutboundConnectionRequestTypeDef",
    "CreateOutboundConnectionResponseTypeDef",
    "CreatePackageRequestTypeDef",
    "CreatePackageResponseTypeDef",
    "CreateVpcEndpointRequestTypeDef",
    "CreateVpcEndpointResponseTypeDef",
    "CrossClusterSearchConnectionPropertiesTypeDef",
    "CutoverOptionsTypeDef",
    "CutoverRequestOptionsTypeDef",
    "DataSourceAttachmentSummaryTypeDef",
    "DataSourceDetailsTypeDef",
    "DataSourceTypeDef",
    "DataSourceTypeTypeDef",
    "DeleteApplicationRequestTypeDef",
    "DeleteDataSourceRequestTypeDef",
    "DeleteDataSourceResponseTypeDef",
    "DeleteDirectQueryDataSourceRequestTypeDef",
    "DeleteDomainRequestTypeDef",
    "DeleteDomainResponseTypeDef",
    "DeleteInboundConnectionRequestTypeDef",
    "DeleteInboundConnectionResponseTypeDef",
    "DeleteIndexRequestTypeDef",
    "DeleteIndexResponseTypeDef",
    "DeleteIngestionStreamRequestTypeDef",
    "DeleteIngestionStreamResponseTypeDef",
    "DeleteOutboundConnectionRequestTypeDef",
    "DeleteOutboundConnectionResponseTypeDef",
    "DeletePackageRequestTypeDef",
    "DeletePackageResponseTypeDef",
    "DeleteVpcEndpointRequestTypeDef",
    "DeleteVpcEndpointResponseTypeDef",
    "DeploymentStrategyOptionsStatusTypeDef",
    "DeploymentStrategyOptionsTypeDef",
    "DeploymentStrategyOverrideOptionsTypeDef",
    "DeregisterCapabilityRequestTypeDef",
    "DeregisterCapabilityResponseTypeDef",
    "DescribeDataSourceAttachmentRequestTypeDef",
    "DescribeDataSourceAttachmentResponseTypeDef",
    "DescribeDomainAutoTunesRequestTypeDef",
    "DescribeDomainAutoTunesResponseTypeDef",
    "DescribeDomainChangeProgressRequestTypeDef",
    "DescribeDomainChangeProgressResponseTypeDef",
    "DescribeDomainConfigRequestTypeDef",
    "DescribeDomainConfigResponseTypeDef",
    "DescribeDomainHealthRequestTypeDef",
    "DescribeDomainHealthResponseTypeDef",
    "DescribeDomainNodesRequestTypeDef",
    "DescribeDomainNodesResponseTypeDef",
    "DescribeDomainReplicationRequestTypeDef",
    "DescribeDomainReplicationResponseTypeDef",
    "DescribeDomainRequestTypeDef",
    "DescribeDomainResponseTypeDef",
    "DescribeDomainsRequestTypeDef",
    "DescribeDomainsResponseTypeDef",
    "DescribeDryRunProgressRequestTypeDef",
    "DescribeDryRunProgressResponseTypeDef",
    "DescribeInboundConnectionsRequestTypeDef",
    "DescribeInboundConnectionsResponseTypeDef",
    "DescribeInsightDetailsRequestTypeDef",
    "DescribeInsightDetailsResponseTypeDef",
    "DescribeInstanceTypeLimitsRequestTypeDef",
    "DescribeInstanceTypeLimitsResponseTypeDef",
    "DescribeOutboundConnectionsRequestTypeDef",
    "DescribeOutboundConnectionsResponseTypeDef",
    "DescribePackagesFilterTypeDef",
    "DescribePackagesRequestTypeDef",
    "DescribePackagesResponseTypeDef",
    "DescribeReservedInstanceOfferingsRequestTypeDef",
    "DescribeReservedInstanceOfferingsResponseTypeDef",
    "DescribeReservedInstancesRequestTypeDef",
    "DescribeReservedInstancesResponseTypeDef",
    "DescribeVpcEndpointsRequestTypeDef",
    "DescribeVpcEndpointsResponseTypeDef",
    "DetachDataSourceRequestTypeDef",
    "DetachDataSourceResponseTypeDef",
    "DiffItemsTypeDef",
    "DirectQueryDataSourceTypeDef",
    "DirectQueryDataSourceTypeTypeDef",
    "DissociatePackageRequestTypeDef",
    "DissociatePackageResponseTypeDef",
    "DissociatePackagesRequestTypeDef",
    "DissociatePackagesResponseTypeDef",
    "DivergentFieldTypeDef",
    "DivergentItemTypeDef",
    "DomainConfigTypeDef",
    "DomainEndpointOptionsStatusTypeDef",
    "DomainEndpointOptionsTypeDef",
    "DomainInfoTypeDef",
    "DomainInformationContainerTypeDef",
    "DomainMaintenanceDetailsTypeDef",
    "DomainNodesStatusTypeDef",
    "DomainPackageDetailsTypeDef",
    "DomainStatusTypeDef",
    "DryRunProgressStatusTypeDef",
    "DryRunResultsTypeDef",
    "DurationTypeDef",
    "EBSOptionsStatusTypeDef",
    "EBSOptionsTypeDef",
    "EmptyResponseMetadataTypeDef",
    "EncryptionAtRestOptionsStatusTypeDef",
    "EncryptionAtRestOptionsTypeDef",
    "EngineModeStatusTypeDef",
    "EnvironmentInfoTypeDef",
    "ErrorDetailsTypeDef",
    "ExportOptionsTypeDef",
    "FailoverReplicationRequestTypeDef",
    "FailoverReplicationResponseTypeDef",
    "FilterTypeDef",
    "GetApplicationRequestTypeDef",
    "GetApplicationResponseTypeDef",
    "GetCapabilityRequestTypeDef",
    "GetCapabilityResponseTypeDef",
    "GetCompatibleVersionsRequestTypeDef",
    "GetCompatibleVersionsResponseTypeDef",
    "GetDataSourceRequestTypeDef",
    "GetDataSourceResponseTypeDef",
    "GetDefaultApplicationSettingResponseTypeDef",
    "GetDirectQueryDataSourceRequestTypeDef",
    "GetDirectQueryDataSourceResponseTypeDef",
    "GetDomainMaintenanceStatusRequestTypeDef",
    "GetDomainMaintenanceStatusResponseTypeDef",
    "GetIndexRequestTypeDef",
    "GetIndexResponseTypeDef",
    "GetIngestionJobRequestTypeDef",
    "GetIngestionJobResponseTypeDef",
    "GetIngestionStreamRequestTypeDef",
    "GetIngestionStreamResponseTypeDef",
    "GetMigrationRequestTypeDef",
    "GetMigrationResponseTypeDef",
    "GetPackageVersionHistoryRequestTypeDef",
    "GetPackageVersionHistoryResponseTypeDef",
    "GetUpgradeHistoryRequestTypeDef",
    "GetUpgradeHistoryResponseTypeDef",
    "GetUpgradeStatusRequestTypeDef",
    "GetUpgradeStatusResponseTypeDef",
    "IAMFederationOptionsInputTypeDef",
    "IAMFederationOptionsOutputTypeDef",
    "IPAddressTypeStatusTypeDef",
    "IamIdentityCenterOptionsInputTypeDef",
    "IamIdentityCenterOptionsTypeDef",
    "IdentityCenterOptionsInputTypeDef",
    "IdentityCenterOptionsStatusTypeDef",
    "IdentityCenterOptionsTypeDef",
    "InboundConnectionStatusTypeDef",
    "InboundConnectionTypeDef",
    "IngestionIssueTypeDef",
    "IngestionJobDetailTypeDef",
    "IngestionJobS3SourceTypeDef",
    "IngestionJobSourceTypeDef",
    "IngestionJobSummaryTypeDef",
    "IngestionS3StatisticsTypeDef",
    "IngestionStatisticsTypeDef",
    "IngestionStreamBucketConfigTypeDef",
    "IngestionStreamDetailTypeDef",
    "IngestionStreamS3SourceOutputTypeDef",
    "IngestionStreamS3SourceTypeDef",
    "IngestionStreamSourceOutputTypeDef",
    "IngestionStreamSourceTypeDef",
    "IngestionStreamSourceUnionTypeDef",
    "IngestionStreamSummaryTypeDef",
    "InsightEntityTypeDef",
    "InsightFeedbackEntityTypeDef",
    "InsightFeedbackRequestTypeDef",
    "InsightFeedbackResponseTypeDef",
    "InsightFieldTypeDef",
    "InsightTimeRangeTypeDef",
    "InsightTypeDef",
    "InstanceCountLimitsTypeDef",
    "InstanceLimitsTypeDef",
    "InstanceTypeDetailsTypeDef",
    "JWTOptionsInputTypeDef",
    "JWTOptionsOutputTypeDef",
    "KeyStoreAccessOptionTypeDef",
    "LimitsTypeDef",
    "ListApplicationsRequestPaginateTypeDef",
    "ListApplicationsRequestTypeDef",
    "ListApplicationsResponseTypeDef",
    "ListDataSourceAttachmentsRequestTypeDef",
    "ListDataSourceAttachmentsResponseTypeDef",
    "ListDataSourcesRequestTypeDef",
    "ListDataSourcesResponseTypeDef",
    "ListDirectQueryDataSourcesRequestTypeDef",
    "ListDirectQueryDataSourcesResponseTypeDef",
    "ListDomainMaintenancesRequestTypeDef",
    "ListDomainMaintenancesResponseTypeDef",
    "ListDomainNamesRequestTypeDef",
    "ListDomainNamesResponseTypeDef",
    "ListDomainsForPackageRequestTypeDef",
    "ListDomainsForPackageResponseTypeDef",
    "ListIngestionJobsRequestPaginateTypeDef",
    "ListIngestionJobsRequestTypeDef",
    "ListIngestionJobsResponseTypeDef",
    "ListIngestionStreamsRequestPaginateTypeDef",
    "ListIngestionStreamsRequestTypeDef",
    "ListIngestionStreamsResponseTypeDef",
    "ListInsightsRequestTypeDef",
    "ListInsightsResponseTypeDef",
    "ListInstanceTypeDetailsRequestTypeDef",
    "ListInstanceTypeDetailsResponseTypeDef",
    "ListMigrationsRequestTypeDef",
    "ListMigrationsResponseTypeDef",
    "ListPackagesForDomainRequestTypeDef",
    "ListPackagesForDomainResponseTypeDef",
    "ListScheduledActionsRequestTypeDef",
    "ListScheduledActionsResponseTypeDef",
    "ListTagsRequestTypeDef",
    "ListTagsResponseTypeDef",
    "ListVersionsRequestTypeDef",
    "ListVersionsResponseTypeDef",
    "ListVpcEndpointAccessRequestTypeDef",
    "ListVpcEndpointAccessResponseTypeDef",
    "ListVpcEndpointsForDomainRequestTypeDef",
    "ListVpcEndpointsForDomainResponseTypeDef",
    "ListVpcEndpointsRequestTypeDef",
    "ListVpcEndpointsResponseTypeDef",
    "LogPublishingOptionTypeDef",
    "LogPublishingOptionsStatusTypeDef",
    "MasterUserOptionsTypeDef",
    "MigrationErrorTypeDef",
    "MigrationOptionsTypeDef",
    "MigrationSourceTypeDef",
    "MigrationSummaryTypeDef",
    "MigrationWorkspaceTypeDef",
    "ModifyingPropertiesTypeDef",
    "NaturalLanguageQueryGenerationOptionsInputTypeDef",
    "NaturalLanguageQueryGenerationOptionsOutputTypeDef",
    "NodeConfigTypeDef",
    "NodeOptionTypeDef",
    "NodeToNodeEncryptionOptionsStatusTypeDef",
    "NodeToNodeEncryptionOptionsTypeDef",
    "OffPeakWindowOptionsStatusTypeDef",
    "OffPeakWindowOptionsTypeDef",
    "OffPeakWindowTypeDef",
    "OptionStatusTypeDef",
    "OutboundConnectionStatusTypeDef",
    "OutboundConnectionTypeDef",
    "PackageAssociationConfigurationTypeDef",
    "PackageConfigurationTypeDef",
    "PackageDetailsForAssociationTypeDef",
    "PackageDetailsTypeDef",
    "PackageEncryptionOptionsTypeDef",
    "PackageSourceTypeDef",
    "PackageVendingOptionsTypeDef",
    "PackageVersionHistoryTypeDef",
    "PaginatorConfigTypeDef",
    "PluginPropertiesTypeDef",
    "PrometheusDirectQueryDataSourceTypeDef",
    "PurchaseReservedInstanceOfferingRequestTypeDef",
    "PurchaseReservedInstanceOfferingResponseTypeDef",
    "PutDefaultApplicationSettingRequestTypeDef",
    "PutDefaultApplicationSettingResponseTypeDef",
    "RecurringChargeTypeDef",
    "RegisterCapabilityRequestTypeDef",
    "RegisterCapabilityResponseTypeDef",
    "RejectInboundConnectionRequestTypeDef",
    "RejectInboundConnectionResponseTypeDef",
    "RemoveReplicationPeerRequestTypeDef",
    "RemoveReplicationPeerResponseTypeDef",
    "RemoveTagsRequestTypeDef",
    "ReplicationPeerTypeDef",
    "ReservedInstanceOfferingTypeDef",
    "ReservedInstanceTypeDef",
    "ResponseMetadataTypeDef",
    "RetentionOptionsTypeDef",
    "RevokeVpcEndpointAccessRequestTypeDef",
    "RollbackServiceSoftwareOptionsTypeDef",
    "RollbackServiceSoftwareUpdateRequestTypeDef",
    "RollbackServiceSoftwareUpdateResponseTypeDef",
    "S3GlueDataCatalogTypeDef",
    "S3TablesEncryptionConfigurationTypeDef",
    "S3VectorsEngineTypeDef",
    "SAMLIdpTypeDef",
    "SAMLOptionsInputTypeDef",
    "SAMLOptionsOutputTypeDef",
    "SavedObjectIdentifierTypeDef",
    "ScheduledActionTypeDef",
    "ScheduledAutoTuneDetailsTypeDef",
    "SecurityLakeDirectQueryDataSourceTypeDef",
    "ServerlessVectorAccelerationTypeDef",
    "ServiceManagedS3TablesCatalogTypeDef",
    "ServiceOptionsOutputTypeDef",
    "ServiceOptionsTypeDef",
    "ServiceOptionsUnionTypeDef",
    "ServiceSoftwareOptionsTypeDef",
    "SnapshotOptionsStatusTypeDef",
    "SnapshotOptionsTypeDef",
    "SoftwareUpdateOptionsStatusTypeDef",
    "SoftwareUpdateOptionsTypeDef",
    "StartDomainMaintenanceRequestTypeDef",
    "StartDomainMaintenanceResponseTypeDef",
    "StartMigrationRequestTypeDef",
    "StartMigrationResponseTypeDef",
    "StartServiceSoftwareUpdateRequestTypeDef",
    "StartServiceSoftwareUpdateResponseTypeDef",
    "StorageTypeLimitTypeDef",
    "StorageTypeTypeDef",
    "SwitchoverReplicationRequestTypeDef",
    "SwitchoverReplicationResponseTypeDef",
    "TagTypeDef",
    "TimestampTypeDef",
    "TrafficPercentsTypeDef",
    "TrafficSplitOptionsTypeDef",
    "TrafficSplitRequestOptionsTypeDef",
    "UpdateApplicationRequestTypeDef",
    "UpdateApplicationResponseTypeDef",
    "UpdateCloneRequestTypeDef",
    "UpdateCloneResponseTypeDef",
    "UpdateDataSourceRequestTypeDef",
    "UpdateDataSourceResponseTypeDef",
    "UpdateDirectQueryDataSourceRequestTypeDef",
    "UpdateDirectQueryDataSourceResponseTypeDef",
    "UpdateDomainConfigRequestTypeDef",
    "UpdateDomainConfigResponseTypeDef",
    "UpdateIndexRequestTypeDef",
    "UpdateIndexResponseTypeDef",
    "UpdatePackageRequestTypeDef",
    "UpdatePackageResponseTypeDef",
    "UpdatePackageScopeRequestTypeDef",
    "UpdatePackageScopeResponseTypeDef",
    "UpdateScheduledActionRequestTypeDef",
    "UpdateScheduledActionResponseTypeDef",
    "UpdateVpcEndpointRequestTypeDef",
    "UpdateVpcEndpointResponseTypeDef",
    "UpgradeDomainRequestTypeDef",
    "UpgradeDomainResponseTypeDef",
    "UpgradeHistoryTypeDef",
    "UpgradeStepItemTypeDef",
    "UseCaseStatusTypeDef",
    "VPCDerivedInfoStatusTypeDef",
    "VPCDerivedInfoTypeDef",
    "VPCOptionsTypeDef",
    "ValidationFailureTypeDef",
    "VersionStatusTypeDef",
    "VpcEndpointErrorTypeDef",
    "VpcEndpointSummaryTypeDef",
    "VpcEndpointTypeDef",
    "WindowStartTimeTypeDef",
    "WorkspaceConfigurationInputTypeDef",
    "ZoneAwarenessConfigTypeDef",
)


class NaturalLanguageQueryGenerationOptionsInputTypeDef(TypedDict):
    DesiredState: NotRequired[NaturalLanguageQueryGenerationDesiredStateType]


class S3VectorsEngineTypeDef(TypedDict):
    Enabled: NotRequired[bool]


class ServerlessVectorAccelerationTypeDef(TypedDict):
    Enabled: NotRequired[bool]


class NaturalLanguageQueryGenerationOptionsOutputTypeDef(TypedDict):
    DesiredState: NotRequired[NaturalLanguageQueryGenerationDesiredStateType]
    CurrentState: NotRequired[NaturalLanguageQueryGenerationCurrentStateType]


class OptionStatusTypeDef(TypedDict):
    CreationDate: datetime
    UpdateDate: datetime
    State: OptionStateType
    UpdateVersion: NotRequired[int]
    PendingDeletion: NotRequired[bool]


class AWSDomainInformationTypeDef(TypedDict):
    DomainName: str
    OwnerId: NotRequired[str]
    Region: NotRequired[str]


class AcceptInboundConnectionRequestTypeDef(TypedDict):
    ConnectionId: str


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class TagTypeDef(TypedDict):
    Key: str
    Value: str


class AddReplicationPeerRequestTypeDef(TypedDict):
    DomainName: str
    PeerDomainArn: str
    DryRun: NotRequired[bool]


class AdditionalLimitTypeDef(TypedDict):
    LimitName: NotRequired[str]
    LimitValues: NotRequired[list[str]]


class IAMFederationOptionsInputTypeDef(TypedDict):
    Enabled: NotRequired[bool]
    SubjectKey: NotRequired[str]
    RolesKey: NotRequired[str]


class JWTOptionsInputTypeDef(TypedDict):
    Enabled: NotRequired[bool]
    SubjectKey: NotRequired[str]
    RolesKey: NotRequired[str]
    JwksUrl: NotRequired[str]
    PublicKey: NotRequired[str]


class MasterUserOptionsTypeDef(TypedDict):
    MasterUserARN: NotRequired[str]
    MasterUserName: NotRequired[str]
    MasterUserPassword: NotRequired[str]


class IAMFederationOptionsOutputTypeDef(TypedDict):
    Enabled: NotRequired[bool]
    SubjectKey: NotRequired[str]
    RolesKey: NotRequired[str]


class JWTOptionsOutputTypeDef(TypedDict):
    Enabled: NotRequired[bool]
    SubjectKey: NotRequired[str]
    RolesKey: NotRequired[str]
    JwksUrl: NotRequired[str]
    PublicKey: NotRequired[str]


class AppConfigTypeDef(TypedDict):
    key: NotRequired[AppConfigTypeType]
    value: NotRequired[str]


ApplicationSummaryTypeDef = TypedDict(
    "ApplicationSummaryTypeDef",
    {
        "id": NotRequired[str],
        "arn": NotRequired[str],
        "name": NotRequired[str],
        "endpoint": NotRequired[str],
        "status": NotRequired[ApplicationStatusType],
        "createdAt": NotRequired[datetime],
        "lastUpdatedAt": NotRequired[datetime],
    },
)


class WorkspaceConfigurationInputTypeDef(TypedDict):
    name: str
    workspaceType: str


class ServiceOptionsOutputTypeDef(TypedDict):
    SupportedRegions: NotRequired[list[str]]


class ScheduledAutoTuneDetailsTypeDef(TypedDict):
    Date: NotRequired[datetime]
    ActionType: NotRequired[ScheduledAutoTuneActionTypeType]
    Action: NotRequired[str]
    Severity: NotRequired[ScheduledAutoTuneSeverityTypeType]


class DurationTypeDef(TypedDict):
    Value: NotRequired[int]
    Unit: NotRequired[Literal["HOURS"]]


TimestampTypeDef = Union[datetime, str]


class AutoTuneOptionsOutputTypeDef(TypedDict):
    State: NotRequired[AutoTuneStateType]
    ErrorMessage: NotRequired[str]
    UseOffPeakWindow: NotRequired[bool]


class AutoTuneStatusTypeDef(TypedDict):
    CreationDate: datetime
    UpdateDate: datetime
    State: AutoTuneStateType
    UpdateVersion: NotRequired[int]
    ErrorMessage: NotRequired[str]
    PendingDeletion: NotRequired[bool]


class AutomatedSnapshotPauseOptionsTypeDef(TypedDict):
    Enabled: bool
    StartTime: NotRequired[datetime]
    EndTime: NotRequired[datetime]
    State: NotRequired[PauseStateType]


class AvailabilityZoneInfoTypeDef(TypedDict):
    AvailabilityZoneName: NotRequired[str]
    ZoneStatus: NotRequired[ZoneStatusType]
    ConfiguredDataNodeCount: NotRequired[str]
    AvailableDataNodeCount: NotRequired[str]
    TotalShards: NotRequired[str]
    TotalUnAssignedShards: NotRequired[str]


class CancelDomainConfigChangeRequestTypeDef(TypedDict):
    DomainName: str
    DryRun: NotRequired[bool]


class CancelledChangePropertyTypeDef(TypedDict):
    PropertyName: NotRequired[str]
    CancelledValue: NotRequired[str]
    ActiveValue: NotRequired[str]


class CancelIngestionJobRequestTypeDef(TypedDict):
    DomainName: str
    IngestionJobId: str


class CancelServiceSoftwareUpdateRequestTypeDef(TypedDict):
    DomainName: str


class ServiceSoftwareOptionsTypeDef(TypedDict):
    CurrentVersion: NotRequired[str]
    NewVersion: NotRequired[str]
    UpdateAvailable: NotRequired[bool]
    Cancellable: NotRequired[bool]
    UpdateStatus: NotRequired[DeploymentStatusType]
    Description: NotRequired[str]
    AutomatedUpdateDate: NotRequired[datetime]
    OptionalDeployment: NotRequired[bool]


class CapabilityBaseRequestConfigTypeDef(TypedDict):
    aiConfig: NotRequired[Mapping[str, Any]]


class CapabilityBaseResponseConfigTypeDef(TypedDict):
    aiConfig: NotRequired[dict[str, Any]]


class CapabilityExtendedResponseConfigTypeDef(TypedDict):
    aiConfig: NotRequired[dict[str, Any]]


class CapabilityFailureTypeDef(TypedDict):
    reason: NotRequired[Literal["KMS_KEY_INSUFFICIENT_PERMISSION"]]
    details: NotRequired[str]


class ChangeProgressDetailsTypeDef(TypedDict):
    ChangeId: NotRequired[str]
    Message: NotRequired[str]
    ConfigChangeStatus: NotRequired[ConfigChangeStatusType]
    InitiatedBy: NotRequired[InitiatedByType]
    StartTime: NotRequired[datetime]
    LastUpdatedTime: NotRequired[datetime]


class ChangeProgressStageTypeDef(TypedDict):
    Name: NotRequired[str]
    Status: NotRequired[str]
    Description: NotRequired[str]
    LastUpdated: NotRequired[datetime]


class ValidationFailureTypeDef(TypedDict):
    Code: NotRequired[str]
    Message: NotRequired[str]
    Severity: NotRequired[ValidationFailureSeverityType]


class RetentionOptionsTypeDef(TypedDict):
    RetentionInHours: NotRequired[int]
    RetentionAction: NotRequired[RetentionActionType]


class ClonedBlueGreenScheduledActionTypeDef(TypedDict):
    Action: NotRequired[ClonedBlueGreenScheduledActionTypeType]
    ScheduledTime: NotRequired[datetime]


class TrafficPercentsTypeDef(TypedDict):
    PrimaryReadTrafficPercent: int
    CloneReadTrafficPercent: int


class CloudWatchDirectQueryDataSourceTypeDef(TypedDict):
    RoleArn: str


class ColdStorageOptionsTypeDef(TypedDict):
    Enabled: bool


class ZoneAwarenessConfigTypeDef(TypedDict):
    AvailabilityZoneCount: NotRequired[int]


class CognitoOptionsTypeDef(TypedDict):
    Enabled: NotRequired[bool]
    UserPoolId: NotRequired[str]
    IdentityPoolId: NotRequired[str]
    RoleArn: NotRequired[str]


class CompareDomainConfigurationRequestTypeDef(TypedDict):
    SourceDomainArn: str
    TargetDomainArn: str
    Categories: Sequence[str]


class CompatibleVersionsMapTypeDef(TypedDict):
    SourceVersion: NotRequired[str]
    TargetVersions: NotRequired[list[str]]


class CrossClusterSearchConnectionPropertiesTypeDef(TypedDict):
    SkipUnavailable: NotRequired[SkipUnavailableStatusType]


class DataSourceTypeDef(TypedDict):
    dataSourceArn: NotRequired[str]
    dataSourceDescription: NotRequired[str]
    iamRoleForDataSourceArn: NotRequired[str]


class IamIdentityCenterOptionsInputTypeDef(TypedDict):
    enabled: NotRequired[bool]
    iamIdentityCenterInstanceArn: NotRequired[str]
    iamRoleForIdentityCenterApplicationArn: NotRequired[str]


class IamIdentityCenterOptionsTypeDef(TypedDict):
    enabled: NotRequired[bool]
    iamIdentityCenterInstanceArn: NotRequired[str]
    iamRoleForIdentityCenterApplicationArn: NotRequired[str]
    iamIdentityCenterApplicationArn: NotRequired[str]


class DeploymentStrategyOptionsTypeDef(TypedDict):
    DeploymentStrategy: DeploymentStrategyType


class DomainEndpointOptionsTypeDef(TypedDict):
    EnforceHTTPS: NotRequired[bool]
    TLSSecurityPolicy: NotRequired[TLSSecurityPolicyType]
    CustomEndpointEnabled: NotRequired[bool]
    CustomEndpoint: NotRequired[str]
    CustomEndpointCertificateArn: NotRequired[str]


class EBSOptionsTypeDef(TypedDict):
    EBSEnabled: NotRequired[bool]
    VolumeType: NotRequired[VolumeTypeType]
    VolumeSize: NotRequired[int]
    Iops: NotRequired[int]
    Throughput: NotRequired[int]


class EncryptionAtRestOptionsTypeDef(TypedDict):
    Enabled: NotRequired[bool]
    KmsKeyId: NotRequired[str]
    EncryptionMode: NotRequired[EncryptionModeType]


class IdentityCenterOptionsInputTypeDef(TypedDict):
    EnabledAPIAccess: NotRequired[bool]
    IdentityCenterInstanceARN: NotRequired[str]
    IdentityCenterInstanceRegion: NotRequired[str]
    SubjectKey: NotRequired[SubjectKeyIdCOptionType]
    RolesKey: NotRequired[RolesKeyIdCOptionType]


class LogPublishingOptionTypeDef(TypedDict):
    CloudWatchLogsLogGroupArn: NotRequired[str]
    Enabled: NotRequired[bool]


class NodeToNodeEncryptionOptionsTypeDef(TypedDict):
    Enabled: NotRequired[bool]


class SnapshotOptionsTypeDef(TypedDict):
    AutomatedSnapshotStartHour: NotRequired[int]


class SoftwareUpdateOptionsTypeDef(TypedDict):
    AutoSoftwareUpdateEnabled: NotRequired[bool]
    UseLatestServiceSoftwareForBlueGreen: NotRequired[bool]


class VPCOptionsTypeDef(TypedDict):
    SubnetIds: NotRequired[Sequence[str]]
    SecurityGroupIds: NotRequired[Sequence[str]]
    EgressEnabled: NotRequired[bool]


class CreateIndexRequestTypeDef(TypedDict):
    DomainName: str
    IndexName: str
    IndexSchema: Mapping[str, Any]


class OutboundConnectionStatusTypeDef(TypedDict):
    StatusCode: NotRequired[OutboundConnectionStatusCodeType]
    Message: NotRequired[str]


class PackageConfigurationTypeDef(TypedDict):
    LicenseRequirement: RequirementLevelType
    ConfigurationRequirement: RequirementLevelType
    LicenseFilepath: NotRequired[str]
    RequiresRestartForConfigurationUpdate: NotRequired[bool]


class PackageEncryptionOptionsTypeDef(TypedDict):
    EncryptionEnabled: bool
    KmsKeyIdentifier: NotRequired[str]


class PackageSourceTypeDef(TypedDict):
    S3BucketName: NotRequired[str]
    S3Key: NotRequired[str]


class PackageVendingOptionsTypeDef(TypedDict):
    VendingEnabled: bool


class CutoverOptionsTypeDef(TypedDict):
    Target: CutoverTargetType
    Status: CutoverStatusType


class CutoverRequestOptionsTypeDef(TypedDict):
    Target: CutoverTargetType


class DataSourceAttachmentSummaryTypeDef(TypedDict):
    attachmentId: NotRequired[str]
    dataSourceArn: NotRequired[str]
    status: NotRequired[DataSourceAttachmentStatusType]


class S3GlueDataCatalogTypeDef(TypedDict):
    RoleArn: NotRequired[str]


DeleteApplicationRequestTypeDef = TypedDict(
    "DeleteApplicationRequestTypeDef",
    {
        "id": str,
    },
)


class DeleteDataSourceRequestTypeDef(TypedDict):
    DomainName: str
    Name: str


class DeleteDirectQueryDataSourceRequestTypeDef(TypedDict):
    DataSourceName: str


class DeleteDomainRequestTypeDef(TypedDict):
    DomainName: str


class DeleteInboundConnectionRequestTypeDef(TypedDict):
    ConnectionId: str


class DeleteIndexRequestTypeDef(TypedDict):
    DomainName: str
    IndexName: str


class DeleteIngestionStreamRequestTypeDef(TypedDict):
    DomainName: str
    IngestionStreamId: str


class DeleteOutboundConnectionRequestTypeDef(TypedDict):
    ConnectionId: str


class DeletePackageRequestTypeDef(TypedDict):
    PackageID: str


class DeleteVpcEndpointRequestTypeDef(TypedDict):
    VpcEndpointId: str


class VpcEndpointSummaryTypeDef(TypedDict):
    VpcEndpointId: NotRequired[str]
    VpcEndpointOwner: NotRequired[str]
    DomainArn: NotRequired[str]
    Status: NotRequired[VpcEndpointStatusType]


class DeregisterCapabilityRequestTypeDef(TypedDict):
    applicationId: str
    capabilityName: str


DescribeDataSourceAttachmentRequestTypeDef = TypedDict(
    "DescribeDataSourceAttachmentRequestTypeDef",
    {
        "id": str,
        "dataSourceArn": str,
    },
)


class DescribeDomainAutoTunesRequestTypeDef(TypedDict):
    DomainName: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class DescribeDomainChangeProgressRequestTypeDef(TypedDict):
    DomainName: str
    ChangeId: NotRequired[str]


class DescribeDomainConfigRequestTypeDef(TypedDict):
    DomainName: str


class DescribeDomainHealthRequestTypeDef(TypedDict):
    DomainName: str


class DescribeDomainNodesRequestTypeDef(TypedDict):
    DomainName: str


class DomainNodesStatusTypeDef(TypedDict):
    NodeId: NotRequired[str]
    NodeType: NotRequired[NodeTypeType]
    AvailabilityZone: NotRequired[str]
    InstanceType: NotRequired[OpenSearchPartitionInstanceTypeType]
    NodeStatus: NotRequired[NodeStatusType]
    StorageType: NotRequired[str]
    StorageVolumeType: NotRequired[VolumeTypeType]
    StorageSize: NotRequired[str]


class DescribeDomainReplicationRequestTypeDef(TypedDict):
    DomainName: str


class ReplicationPeerTypeDef(TypedDict):
    PeerDomainArn: NotRequired[str]
    PeerRole: NotRequired[ReplicationRoleType]
    Status: NotRequired[ReplicationStatusType]
    StatusMessage: NotRequired[str]


class DescribeDomainRequestTypeDef(TypedDict):
    DomainName: str


class DescribeDomainsRequestTypeDef(TypedDict):
    DomainNames: Sequence[str]


class DescribeDryRunProgressRequestTypeDef(TypedDict):
    DomainName: str
    DryRunId: NotRequired[str]
    LoadDryRunConfig: NotRequired[bool]


class DryRunResultsTypeDef(TypedDict):
    DeploymentType: NotRequired[str]
    Message: NotRequired[str]


class FilterTypeDef(TypedDict):
    Name: NotRequired[str]
    Values: NotRequired[Sequence[str]]


InsightEntityTypeDef = TypedDict(
    "InsightEntityTypeDef",
    {
        "Type": InsightEntityTypeType,
        "Value": NotRequired[str],
    },
)
InsightFieldTypeDef = TypedDict(
    "InsightFieldTypeDef",
    {
        "Name": str,
        "Type": InsightFieldTypeType,
        "Value": str,
    },
)


class DescribeInstanceTypeLimitsRequestTypeDef(TypedDict):
    InstanceType: OpenSearchPartitionInstanceTypeType
    EngineVersion: str
    DomainName: NotRequired[str]


class DescribePackagesFilterTypeDef(TypedDict):
    Name: NotRequired[DescribePackagesFilterNameType]
    Value: NotRequired[Sequence[str]]


class DescribeReservedInstanceOfferingsRequestTypeDef(TypedDict):
    ReservedInstanceOfferingId: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class DescribeReservedInstancesRequestTypeDef(TypedDict):
    ReservedInstanceId: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class DescribeVpcEndpointsRequestTypeDef(TypedDict):
    VpcEndpointIds: Sequence[str]


class VpcEndpointErrorTypeDef(TypedDict):
    VpcEndpointId: NotRequired[str]
    ErrorCode: NotRequired[VpcEndpointErrorCodeType]
    ErrorMessage: NotRequired[str]


DetachDataSourceRequestTypeDef = TypedDict(
    "DetachDataSourceRequestTypeDef",
    {
        "id": str,
        "dataSourceArn": str,
    },
)


class PrometheusDirectQueryDataSourceTypeDef(TypedDict):
    RoleArn: str
    WorkspaceArn: str


class SecurityLakeDirectQueryDataSourceTypeDef(TypedDict):
    RoleArn: str


class DissociatePackageRequestTypeDef(TypedDict):
    PackageID: str
    DomainName: str


class DissociatePackagesRequestTypeDef(TypedDict):
    PackageList: Sequence[str]
    DomainName: str


class DivergentFieldTypeDef(TypedDict):
    Path: NotRequired[str]
    SourceValue: NotRequired[str]
    TargetValue: NotRequired[str]
    Policy: NotRequired[Literal["redacted"]]


class ModifyingPropertiesTypeDef(TypedDict):
    Name: NotRequired[str]
    ActiveValue: NotRequired[str]
    PendingValue: NotRequired[str]
    ValueType: NotRequired[PropertyValueTypeType]


class DomainInfoTypeDef(TypedDict):
    DomainName: NotRequired[str]
    EngineType: NotRequired[EngineTypeType]


class DomainMaintenanceDetailsTypeDef(TypedDict):
    MaintenanceId: NotRequired[str]
    DomainName: NotRequired[str]
    Action: NotRequired[MaintenanceTypeType]
    NodeId: NotRequired[str]
    Status: NotRequired[MaintenanceStatusType]
    StatusMessage: NotRequired[str]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


class ErrorDetailsTypeDef(TypedDict):
    ErrorType: NotRequired[str]
    ErrorMessage: NotRequired[str]


class IdentityCenterOptionsTypeDef(TypedDict):
    EnabledAPIAccess: NotRequired[bool]
    IdentityCenterInstanceARN: NotRequired[str]
    IdentityCenterInstanceRegion: NotRequired[str]
    SubjectKey: NotRequired[SubjectKeyIdCOptionType]
    RolesKey: NotRequired[RolesKeyIdCOptionType]
    IdentityCenterApplicationARN: NotRequired[str]
    IdentityStoreId: NotRequired[str]


class VPCDerivedInfoTypeDef(TypedDict):
    VPCId: NotRequired[str]
    SubnetIds: NotRequired[list[str]]
    AvailabilityZones: NotRequired[list[str]]
    SecurityGroupIds: NotRequired[list[str]]
    EgressEnabled: NotRequired[bool]


SavedObjectIdentifierTypeDef = TypedDict(
    "SavedObjectIdentifierTypeDef",
    {
        "type": str,
        "id": str,
    },
)


class FailoverReplicationRequestTypeDef(TypedDict):
    DomainName: str
    PeerDomainArn: str
    AllowDataLoss: bool


GetApplicationRequestTypeDef = TypedDict(
    "GetApplicationRequestTypeDef",
    {
        "id": str,
    },
)


class GetCapabilityRequestTypeDef(TypedDict):
    applicationId: str
    capabilityName: str


class GetCompatibleVersionsRequestTypeDef(TypedDict):
    DomainName: NotRequired[str]


class GetDataSourceRequestTypeDef(TypedDict):
    DomainName: str
    Name: str


class GetDirectQueryDataSourceRequestTypeDef(TypedDict):
    DataSourceName: str


class GetDomainMaintenanceStatusRequestTypeDef(TypedDict):
    DomainName: str
    MaintenanceId: str


class GetIndexRequestTypeDef(TypedDict):
    DomainName: str
    IndexName: str


class GetIngestionJobRequestTypeDef(TypedDict):
    DomainName: str
    IngestionJobId: str


class GetIngestionStreamRequestTypeDef(TypedDict):
    DomainName: str
    IngestionStreamId: str


class GetMigrationRequestTypeDef(TypedDict):
    migrationId: str


class MigrationErrorTypeDef(TypedDict):
    code: NotRequired[str]
    message: NotRequired[str]


class MigrationSourceTypeDef(TypedDict):
    datasourceArn: str


class GetPackageVersionHistoryRequestTypeDef(TypedDict):
    PackageID: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class GetUpgradeHistoryRequestTypeDef(TypedDict):
    DomainName: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class GetUpgradeStatusRequestTypeDef(TypedDict):
    DomainName: str


class InboundConnectionStatusTypeDef(TypedDict):
    StatusCode: NotRequired[InboundConnectionStatusCodeType]
    Message: NotRequired[str]


class IngestionIssueTypeDef(TypedDict):
    Code: NotRequired[IngestionIssueCodeType]
    Message: NotRequired[str]


class IngestionJobS3SourceTypeDef(TypedDict):
    Bucket: str
    BucketOwnerAccountId: NotRequired[str]
    KeyPrefix: NotRequired[str]


class IngestionJobSummaryTypeDef(TypedDict):
    IngestionJobId: NotRequired[str]
    Arn: NotRequired[str]
    IngestionJobName: NotRequired[str]
    IndexName: NotRequired[str]
    Status: NotRequired[IngestionJobStatusType]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


class IngestionS3StatisticsTypeDef(TypedDict):
    ObjectsDiscovered: NotRequired[int]
    ObjectsIngested: NotRequired[int]
    ObjectsFailed: NotRequired[int]


class IngestionStreamBucketConfigTypeDef(TypedDict):
    Bucket: str
    BucketOwnerAccountId: NotRequired[str]
    InitialScan: NotRequired[IngestionInitialScanType]


class IngestionStreamSummaryTypeDef(TypedDict):
    IngestionStreamId: NotRequired[str]
    Arn: NotRequired[str]
    IngestionStreamName: NotRequired[str]
    IndexName: NotRequired[str]
    Status: NotRequired[IngestionStreamStatusType]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


InsightFeedbackEntityTypeDef = TypedDict(
    "InsightFeedbackEntityTypeDef",
    {
        "Type": Literal["DomainName"],
        "Value": str,
    },
)


class InsightTimeRangeTypeDef(TypedDict):
    From: int
    To: int


InsightTypeDef = TypedDict(
    "InsightTypeDef",
    {
        "InsightId": NotRequired[str],
        "DisplayName": NotRequired[str],
        "Type": NotRequired[InsightTypeType],
        "Priority": NotRequired[InsightPriorityLevelType],
        "Status": NotRequired[InsightStatusType],
        "CreationTime": NotRequired[datetime],
        "UpdateTime": NotRequired[datetime],
        "IsExperimental": NotRequired[bool],
    },
)


class InstanceCountLimitsTypeDef(TypedDict):
    MinimumInstanceCount: NotRequired[int]
    MaximumInstanceCount: NotRequired[int]


class InstanceTypeDetailsTypeDef(TypedDict):
    InstanceType: NotRequired[OpenSearchPartitionInstanceTypeType]
    EncryptionEnabled: NotRequired[bool]
    CognitoEnabled: NotRequired[bool]
    AppLogsEnabled: NotRequired[bool]
    AdvancedSecurityEnabled: NotRequired[bool]
    WarmEnabled: NotRequired[bool]
    InstanceRole: NotRequired[list[str]]
    AvailabilityZones: NotRequired[list[str]]


class KeyStoreAccessOptionTypeDef(TypedDict):
    KeyStoreAccessEnabled: bool
    KeyAccessRoleArn: NotRequired[str]


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListApplicationsRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    statuses: NotRequired[Sequence[ApplicationStatusType]]
    maxResults: NotRequired[int]


ListDataSourceAttachmentsRequestTypeDef = TypedDict(
    "ListDataSourceAttachmentsRequestTypeDef",
    {
        "id": str,
        "nextToken": NotRequired[str],
        "maxResults": NotRequired[int],
    },
)


class ListDataSourcesRequestTypeDef(TypedDict):
    DomainName: str


class ListDirectQueryDataSourcesRequestTypeDef(TypedDict):
    NextToken: NotRequired[str]


class ListDomainMaintenancesRequestTypeDef(TypedDict):
    DomainName: str
    Action: NotRequired[MaintenanceTypeType]
    Status: NotRequired[MaintenanceStatusType]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListDomainNamesRequestTypeDef(TypedDict):
    EngineType: NotRequired[EngineTypeType]


class ListDomainsForPackageRequestTypeDef(TypedDict):
    PackageID: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListIngestionJobsRequestTypeDef(TypedDict):
    DomainName: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListIngestionStreamsRequestTypeDef(TypedDict):
    DomainName: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListInstanceTypeDetailsRequestTypeDef(TypedDict):
    EngineVersion: str
    DomainName: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    RetrieveAZs: NotRequired[bool]
    InstanceType: NotRequired[str]


class ListMigrationsRequestTypeDef(TypedDict):
    applicationId: str
    status: NotRequired[str]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListPackagesForDomainRequestTypeDef(TypedDict):
    DomainName: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListScheduledActionsRequestTypeDef(TypedDict):
    DomainName: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


ScheduledActionTypeDef = TypedDict(
    "ScheduledActionTypeDef",
    {
        "Id": str,
        "Type": ActionTypeType,
        "Severity": ActionSeverityType,
        "ScheduledTime": int,
        "Description": NotRequired[str],
        "ScheduledBy": NotRequired[ScheduledByType],
        "Status": NotRequired[ActionStatusType],
        "Mandatory": NotRequired[bool],
        "Cancellable": NotRequired[bool],
    },
)


class ListTagsRequestTypeDef(TypedDict):
    ARN: str


class ListVersionsRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListVpcEndpointAccessRequestTypeDef(TypedDict):
    DomainName: str
    NextToken: NotRequired[str]


class ListVpcEndpointsForDomainRequestTypeDef(TypedDict):
    DomainName: str
    NextToken: NotRequired[str]


class ListVpcEndpointsRequestTypeDef(TypedDict):
    NextToken: NotRequired[str]


MigrationWorkspaceTypeDef = TypedDict(
    "MigrationWorkspaceTypeDef",
    {
        "workspaceId": NotRequired[str],
        "createWorkspace": NotRequired[bool],
        "name": NotRequired[str],
        "type": NotRequired[str],
    },
)
NodeConfigTypeDef = TypedDict(
    "NodeConfigTypeDef",
    {
        "Enabled": NotRequired[bool],
        "Type": NotRequired[OpenSearchPartitionInstanceTypeType],
        "Count": NotRequired[int],
    },
)


class WindowStartTimeTypeDef(TypedDict):
    Hours: int
    Minutes: int


class PluginPropertiesTypeDef(TypedDict):
    Name: NotRequired[str]
    Description: NotRequired[str]
    Version: NotRequired[str]
    ClassName: NotRequired[str]
    UncompressedSizeInBytes: NotRequired[int]


class PurchaseReservedInstanceOfferingRequestTypeDef(TypedDict):
    ReservedInstanceOfferingId: str
    ReservationName: str
    InstanceCount: NotRequired[int]


class PutDefaultApplicationSettingRequestTypeDef(TypedDict):
    applicationArn: str
    setAsDefault: bool


class RecurringChargeTypeDef(TypedDict):
    RecurringChargeAmount: NotRequired[float]
    RecurringChargeFrequency: NotRequired[str]


class RejectInboundConnectionRequestTypeDef(TypedDict):
    ConnectionId: str


class RemoveReplicationPeerRequestTypeDef(TypedDict):
    DomainName: str
    PeerDomainArn: str


class RemoveTagsRequestTypeDef(TypedDict):
    ARN: str
    TagKeys: Sequence[str]


class RollbackServiceSoftwareOptionsTypeDef(TypedDict):
    CurrentVersion: NotRequired[str]
    NewVersion: NotRequired[str]
    RollbackAvailable: NotRequired[bool]
    Description: NotRequired[str]


class RollbackServiceSoftwareUpdateRequestTypeDef(TypedDict):
    DomainName: str


class S3TablesEncryptionConfigurationTypeDef(TypedDict):
    Enabled: NotRequired[bool]
    KmsKeyArn: NotRequired[str]


class SAMLIdpTypeDef(TypedDict):
    MetadataContent: str
    EntityId: str


class ServiceOptionsTypeDef(TypedDict):
    SupportedRegions: NotRequired[Sequence[str]]


class StartDomainMaintenanceRequestTypeDef(TypedDict):
    DomainName: str
    Action: MaintenanceTypeType
    NodeId: NotRequired[str]


class StartServiceSoftwareUpdateRequestTypeDef(TypedDict):
    DomainName: str
    ScheduleAt: NotRequired[ScheduleAtType]
    DesiredStartTime: NotRequired[int]


class StorageTypeLimitTypeDef(TypedDict):
    LimitName: NotRequired[str]
    LimitValues: NotRequired[list[str]]


class SwitchoverReplicationRequestTypeDef(TypedDict):
    DomainName: str
    PeerDomainArn: str


class TrafficSplitRequestOptionsTypeDef(TypedDict):
    Strategy: Literal["ShiftReadTrafficPercent"]
    CloneReadTrafficPercent: int


class UpdateIndexRequestTypeDef(TypedDict):
    DomainName: str
    IndexName: str
    IndexSchema: Mapping[str, Any]


class UpdatePackageScopeRequestTypeDef(TypedDict):
    PackageID: str
    Operation: PackageScopeOperationEnumType
    PackageUserList: Sequence[str]


class UpdateScheduledActionRequestTypeDef(TypedDict):
    DomainName: str
    ActionID: str
    ActionType: ActionTypeType
    ScheduleAt: ScheduleAtType
    DesiredStartTime: NotRequired[int]


class UpgradeStepItemTypeDef(TypedDict):
    UpgradeStep: NotRequired[UpgradeStepType]
    UpgradeStepStatus: NotRequired[UpgradeStatusType]
    Issues: NotRequired[list[str]]
    ProgressPercent: NotRequired[float]


class AIMLOptionsInputTypeDef(TypedDict):
    NaturalLanguageQueryGenerationOptions: NotRequired[
        NaturalLanguageQueryGenerationOptionsInputTypeDef
    ]
    S3VectorsEngine: NotRequired[S3VectorsEngineTypeDef]
    ServerlessVectorAcceleration: NotRequired[ServerlessVectorAccelerationTypeDef]


class AIMLOptionsOutputTypeDef(TypedDict):
    NaturalLanguageQueryGenerationOptions: NotRequired[
        NaturalLanguageQueryGenerationOptionsOutputTypeDef
    ]
    S3VectorsEngine: NotRequired[S3VectorsEngineTypeDef]
    ServerlessVectorAcceleration: NotRequired[ServerlessVectorAccelerationTypeDef]


class AccessPoliciesStatusTypeDef(TypedDict):
    Options: str
    Status: OptionStatusTypeDef


class AdvancedOptionsStatusTypeDef(TypedDict):
    Options: dict[str, str]
    Status: OptionStatusTypeDef


class EngineModeStatusTypeDef(TypedDict):
    Options: EngineModeType
    Status: OptionStatusTypeDef


class IPAddressTypeStatusTypeDef(TypedDict):
    Options: IPAddressTypeType
    Status: OptionStatusTypeDef


class UseCaseStatusTypeDef(TypedDict):
    Options: DomainUseCaseType
    Status: OptionStatusTypeDef


class VersionStatusTypeDef(TypedDict):
    Options: str
    Status: OptionStatusTypeDef


class DomainInformationContainerTypeDef(TypedDict):
    AWSDomainInformation: NotRequired[AWSDomainInformationTypeDef]


class AddDataSourceResponseTypeDef(TypedDict):
    Message: str
    ResponseMetadata: ResponseMetadataTypeDef


class AddDirectQueryDataSourceResponseTypeDef(TypedDict):
    DataSourceArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class AddReplicationPeerResponseTypeDef(TypedDict):
    DomainArn: str
    Status: ReplicationStatusType
    ResponseMetadata: ResponseMetadataTypeDef


AttachDataSourceResponseTypeDef = TypedDict(
    "AttachDataSourceResponseTypeDef",
    {
        "attachmentId": str,
        "id": str,
        "arn": str,
        "dataSourceArn": str,
        "status": DataSourceAttachmentStatusType,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class CancelIngestionJobResponseTypeDef(TypedDict):
    IngestionJobId: str
    DomainName: str
    IngestionJobName: str
    Status: IngestionJobStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class CreateIndexResponseTypeDef(TypedDict):
    Status: IndexStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteDataSourceResponseTypeDef(TypedDict):
    Message: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteIndexResponseTypeDef(TypedDict):
    Status: IndexStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteIngestionStreamResponseTypeDef(TypedDict):
    IngestionStreamId: str
    DomainName: str
    IngestionStreamName: str
    Status: IngestionStreamStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class DeregisterCapabilityResponseTypeDef(TypedDict):
    status: CapabilityStatusType
    ResponseMetadata: ResponseMetadataTypeDef


DescribeDataSourceAttachmentResponseTypeDef = TypedDict(
    "DescribeDataSourceAttachmentResponseTypeDef",
    {
        "attachmentId": str,
        "id": str,
        "arn": str,
        "dataSourceArn": str,
        "status": DataSourceAttachmentStatusType,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
DetachDataSourceResponseTypeDef = TypedDict(
    "DetachDataSourceResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "dataSourceArn": str,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class EmptyResponseMetadataTypeDef(TypedDict):
    ResponseMetadata: ResponseMetadataTypeDef


class FailoverReplicationResponseTypeDef(TypedDict):
    DomainArn: str
    Status: ReplicationStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class GetDefaultApplicationSettingResponseTypeDef(TypedDict):
    applicationArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetDomainMaintenanceStatusResponseTypeDef(TypedDict):
    Status: MaintenanceStatusType
    StatusMessage: str
    NodeId: str
    Action: MaintenanceTypeType
    CreatedAt: datetime
    UpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetIndexResponseTypeDef(TypedDict):
    IndexSchema: dict[str, Any]
    ResponseMetadata: ResponseMetadataTypeDef


class GetUpgradeStatusResponseTypeDef(TypedDict):
    UpgradeStep: UpgradeStepType
    StepStatus: UpgradeStatusType
    UpgradeName: str
    ResponseMetadata: ResponseMetadataTypeDef


class InsightFeedbackResponseTypeDef(TypedDict):
    Status: InsightResponseStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class ListVersionsResponseTypeDef(TypedDict):
    Versions: list[str]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class PurchaseReservedInstanceOfferingResponseTypeDef(TypedDict):
    ReservedInstanceId: str
    ReservationName: str
    ResponseMetadata: ResponseMetadataTypeDef


class PutDefaultApplicationSettingResponseTypeDef(TypedDict):
    applicationArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class RemoveReplicationPeerResponseTypeDef(TypedDict):
    DomainArn: str
    Status: ReplicationStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class StartDomainMaintenanceResponseTypeDef(TypedDict):
    MaintenanceId: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartMigrationResponseTypeDef(TypedDict):
    migrationId: str
    status: str
    ResponseMetadata: ResponseMetadataTypeDef


class SwitchoverReplicationResponseTypeDef(TypedDict):
    DomainArn: str
    Status: ReplicationStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateDataSourceResponseTypeDef(TypedDict):
    Message: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateDirectQueryDataSourceResponseTypeDef(TypedDict):
    DataSourceArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateIndexResponseTypeDef(TypedDict):
    Status: IndexStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class UpdatePackageScopeResponseTypeDef(TypedDict):
    PackageID: str
    Operation: PackageScopeOperationEnumType
    PackageUserList: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class AddTagsRequestTypeDef(TypedDict):
    ARN: str
    TagList: Sequence[TagTypeDef]


class ListTagsResponseTypeDef(TypedDict):
    TagList: list[TagTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ListApplicationsResponseTypeDef(TypedDict):
    ApplicationSummaries: list[ApplicationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


AttachDataSourceRequestTypeDef = TypedDict(
    "AttachDataSourceRequestTypeDef",
    {
        "id": str,
        "dataSourceArn": str,
        "workspaceId": NotRequired[str],
        "workspaceConfiguration": NotRequired[WorkspaceConfigurationInputTypeDef],
        "clientToken": NotRequired[str],
    },
)


class AuthorizedPrincipalTypeDef(TypedDict):
    PrincipalType: NotRequired[PrincipalTypeType]
    Principal: NotRequired[str]
    ServiceOptions: NotRequired[ServiceOptionsOutputTypeDef]


class AutoTuneDetailsTypeDef(TypedDict):
    ScheduledAutoTuneDetails: NotRequired[ScheduledAutoTuneDetailsTypeDef]


class AutoTuneMaintenanceScheduleOutputTypeDef(TypedDict):
    StartAt: NotRequired[datetime]
    Duration: NotRequired[DurationTypeDef]
    CronExpressionForRecurrence: NotRequired[str]


class AutoTuneMaintenanceScheduleTypeDef(TypedDict):
    StartAt: NotRequired[TimestampTypeDef]
    Duration: NotRequired[DurationTypeDef]
    CronExpressionForRecurrence: NotRequired[str]


class AutomatedSnapshotPauseRequestOptionsTypeDef(TypedDict):
    Enabled: bool
    StartTime: NotRequired[TimestampTypeDef]
    EndTime: NotRequired[TimestampTypeDef]


class AutomatedSnapshotPauseOptionsStatusTypeDef(TypedDict):
    Options: AutomatedSnapshotPauseOptionsTypeDef
    Status: OptionStatusTypeDef


class EnvironmentInfoTypeDef(TypedDict):
    AvailabilityZoneInformation: NotRequired[list[AvailabilityZoneInfoTypeDef]]


class CancelDomainConfigChangeResponseTypeDef(TypedDict):
    CancelledChangeIds: list[str]
    CancelledChangeProperties: list[CancelledChangePropertyTypeDef]
    DryRun: bool
    ResponseMetadata: ResponseMetadataTypeDef


class CancelServiceSoftwareUpdateResponseTypeDef(TypedDict):
    ServiceSoftwareOptions: ServiceSoftwareOptionsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class StartServiceSoftwareUpdateResponseTypeDef(TypedDict):
    ServiceSoftwareOptions: ServiceSoftwareOptionsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class RegisterCapabilityRequestTypeDef(TypedDict):
    applicationId: str
    capabilityName: str
    capabilityConfig: CapabilityBaseRequestConfigTypeDef


class RegisterCapabilityResponseTypeDef(TypedDict):
    capabilityName: str
    applicationId: str
    status: CapabilityStatusType
    capabilityConfig: CapabilityBaseResponseConfigTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetCapabilityResponseTypeDef(TypedDict):
    capabilityName: str
    applicationId: str
    status: CapabilityStatusType
    capabilityConfig: CapabilityExtendedResponseConfigTypeDef
    failures: list[CapabilityFailureTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DryRunProgressStatusTypeDef(TypedDict):
    DryRunId: str
    DryRunStatus: str
    CreationDate: str
    UpdateDate: str
    ValidationFailures: NotRequired[list[ValidationFailureTypeDef]]
    AcceptedWarnings: NotRequired[list[str]]


class ClonedBlueGreenOptionsTypeDef(TypedDict):
    RetentionOptions: NotRequired[RetentionOptionsTypeDef]


class ClonedBlueGreenUpgradeDetailsTypeDef(TypedDict):
    TrafficSplit: NotRequired[TrafficPercentsTypeDef]
    ScheduledAction: NotRequired[ClonedBlueGreenScheduledActionTypeDef]
    RetentionInHours: NotRequired[int]


class TrafficSplitOptionsTypeDef(TypedDict):
    Current: TrafficPercentsTypeDef
    Target: TrafficPercentsTypeDef
    Status: TrafficSplitStatusType


class CognitoOptionsStatusTypeDef(TypedDict):
    Options: CognitoOptionsTypeDef
    Status: OptionStatusTypeDef


class GetCompatibleVersionsResponseTypeDef(TypedDict):
    CompatibleVersions: list[CompatibleVersionsMapTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ConnectionPropertiesTypeDef(TypedDict):
    Endpoint: NotRequired[str]
    CrossClusterSearch: NotRequired[CrossClusterSearchConnectionPropertiesTypeDef]


class CreateApplicationRequestTypeDef(TypedDict):
    name: str
    clientToken: NotRequired[str]
    dataSources: NotRequired[Sequence[DataSourceTypeDef]]
    iamIdentityCenterOptions: NotRequired[IamIdentityCenterOptionsInputTypeDef]
    appConfigs: NotRequired[Sequence[AppConfigTypeDef]]
    tagList: NotRequired[Sequence[TagTypeDef]]
    kmsKeyArn: NotRequired[str]


UpdateApplicationRequestTypeDef = TypedDict(
    "UpdateApplicationRequestTypeDef",
    {
        "id": str,
        "dataSources": NotRequired[Sequence[DataSourceTypeDef]],
        "appConfigs": NotRequired[Sequence[AppConfigTypeDef]],
        "iamIdentityCenterOptions": NotRequired[IamIdentityCenterOptionsInputTypeDef],
    },
)
CreateApplicationResponseTypeDef = TypedDict(
    "CreateApplicationResponseTypeDef",
    {
        "id": str,
        "name": str,
        "arn": str,
        "dataSources": list[DataSourceTypeDef],
        "iamIdentityCenterOptions": IamIdentityCenterOptionsTypeDef,
        "appConfigs": list[AppConfigTypeDef],
        "tagList": list[TagTypeDef],
        "createdAt": datetime,
        "kmsKeyArn": str,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
GetApplicationResponseTypeDef = TypedDict(
    "GetApplicationResponseTypeDef",
    {
        "id": str,
        "arn": str,
        "name": str,
        "endpoint": str,
        "status": ApplicationStatusType,
        "iamIdentityCenterOptions": IamIdentityCenterOptionsTypeDef,
        "dataSources": list[DataSourceTypeDef],
        "appConfigs": list[AppConfigTypeDef],
        "createdAt": datetime,
        "lastUpdatedAt": datetime,
        "kmsKeyArn": str,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
UpdateApplicationResponseTypeDef = TypedDict(
    "UpdateApplicationResponseTypeDef",
    {
        "id": str,
        "name": str,
        "arn": str,
        "dataSources": list[DataSourceTypeDef],
        "iamIdentityCenterOptions": IamIdentityCenterOptionsTypeDef,
        "appConfigs": list[AppConfigTypeDef],
        "createdAt": datetime,
        "lastUpdatedAt": datetime,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class DeploymentStrategyOptionsStatusTypeDef(TypedDict):
    Options: DeploymentStrategyOptionsTypeDef
    Status: OptionStatusTypeDef


class DomainEndpointOptionsStatusTypeDef(TypedDict):
    Options: DomainEndpointOptionsTypeDef
    Status: OptionStatusTypeDef


class EBSOptionsStatusTypeDef(TypedDict):
    Options: EBSOptionsTypeDef
    Status: OptionStatusTypeDef


class EncryptionAtRestOptionsStatusTypeDef(TypedDict):
    Options: EncryptionAtRestOptionsTypeDef
    Status: OptionStatusTypeDef


class LogPublishingOptionsStatusTypeDef(TypedDict):
    Options: NotRequired[dict[LogTypeType, LogPublishingOptionTypeDef]]
    Status: NotRequired[OptionStatusTypeDef]


class NodeToNodeEncryptionOptionsStatusTypeDef(TypedDict):
    Options: NodeToNodeEncryptionOptionsTypeDef
    Status: OptionStatusTypeDef


class SnapshotOptionsStatusTypeDef(TypedDict):
    Options: SnapshotOptionsTypeDef
    Status: OptionStatusTypeDef


class SoftwareUpdateOptionsStatusTypeDef(TypedDict):
    Options: NotRequired[SoftwareUpdateOptionsTypeDef]
    Status: NotRequired[OptionStatusTypeDef]


class CreateVpcEndpointRequestTypeDef(TypedDict):
    DomainArn: str
    VpcOptions: VPCOptionsTypeDef
    ClientToken: NotRequired[str]


class UpdateVpcEndpointRequestTypeDef(TypedDict):
    VpcEndpointId: str
    VpcOptions: VPCOptionsTypeDef


class UpdatePackageRequestTypeDef(TypedDict):
    PackageID: str
    PackageSource: PackageSourceTypeDef
    PackageDescription: NotRequired[str]
    CommitMessage: NotRequired[str]
    PackageConfiguration: NotRequired[PackageConfigurationTypeDef]
    PackageEncryptionOptions: NotRequired[PackageEncryptionOptionsTypeDef]


class CreatePackageRequestTypeDef(TypedDict):
    PackageName: str
    PackageType: PackageTypeType
    PackageSource: PackageSourceTypeDef
    PackageDescription: NotRequired[str]
    PackageConfiguration: NotRequired[PackageConfigurationTypeDef]
    EngineVersion: NotRequired[str]
    PackageVendingOptions: NotRequired[PackageVendingOptionsTypeDef]
    PackageEncryptionOptions: NotRequired[PackageEncryptionOptionsTypeDef]


class ListDataSourceAttachmentsResponseTypeDef(TypedDict):
    attachments: list[DataSourceAttachmentSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class DataSourceTypeTypeDef(TypedDict):
    S3GlueDataCatalog: NotRequired[S3GlueDataCatalogTypeDef]


class DeleteVpcEndpointResponseTypeDef(TypedDict):
    VpcEndpointSummary: VpcEndpointSummaryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListVpcEndpointsForDomainResponseTypeDef(TypedDict):
    VpcEndpointSummaryList: list[VpcEndpointSummaryTypeDef]
    NextToken: str
    ResponseMetadata: ResponseMetadataTypeDef


class ListVpcEndpointsResponseTypeDef(TypedDict):
    VpcEndpointSummaryList: list[VpcEndpointSummaryTypeDef]
    NextToken: str
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeDomainNodesResponseTypeDef(TypedDict):
    DomainNodesStatusList: list[DomainNodesStatusTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeDomainReplicationResponseTypeDef(TypedDict):
    DomainArn: str
    Role: ReplicationRoleType
    Peers: list[ReplicationPeerTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeInboundConnectionsRequestTypeDef(TypedDict):
    Filters: NotRequired[Sequence[FilterTypeDef]]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class DescribeOutboundConnectionsRequestTypeDef(TypedDict):
    Filters: NotRequired[Sequence[FilterTypeDef]]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class DescribeInsightDetailsRequestTypeDef(TypedDict):
    Entity: InsightEntityTypeDef
    InsightId: str
    ShowHtmlContent: NotRequired[bool]


class DescribeInsightDetailsResponseTypeDef(TypedDict):
    Fields: list[InsightFieldTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DescribePackagesRequestTypeDef(TypedDict):
    Filters: NotRequired[Sequence[DescribePackagesFilterTypeDef]]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class DirectQueryDataSourceTypeTypeDef(TypedDict):
    CloudWatchLog: NotRequired[CloudWatchDirectQueryDataSourceTypeDef]
    SecurityLake: NotRequired[SecurityLakeDirectQueryDataSourceTypeDef]
    Prometheus: NotRequired[PrometheusDirectQueryDataSourceTypeDef]


class DivergentItemTypeDef(TypedDict):
    Name: NotRequired[str]
    Fields: NotRequired[list[DivergentFieldTypeDef]]


class ListDomainNamesResponseTypeDef(TypedDict):
    DomainNames: list[DomainInfoTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ListDomainMaintenancesResponseTypeDef(TypedDict):
    DomainMaintenances: list[DomainMaintenanceDetailsTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class IdentityCenterOptionsStatusTypeDef(TypedDict):
    Options: IdentityCenterOptionsTypeDef
    Status: OptionStatusTypeDef


class VPCDerivedInfoStatusTypeDef(TypedDict):
    Options: VPCDerivedInfoTypeDef
    Status: OptionStatusTypeDef


class VpcEndpointTypeDef(TypedDict):
    VpcEndpointId: NotRequired[str]
    VpcEndpointOwner: NotRequired[str]
    DomainArn: NotRequired[str]
    VpcOptions: NotRequired[VPCDerivedInfoTypeDef]
    Status: NotRequired[VpcEndpointStatusType]
    Endpoint: NotRequired[str]


ExportOptionsTypeDef = TypedDict(
    "ExportOptionsTypeDef",
    {
        "types": NotRequired[Sequence[str]],
        "objects": NotRequired[Sequence[SavedObjectIdentifierTypeDef]],
        "includeReferencesDeep": NotRequired[bool],
    },
)


class GetMigrationResponseTypeDef(TypedDict):
    migrationId: str
    status: str
    applicationId: str
    source: MigrationSourceTypeDef
    exportedCount: int
    importedCount: int
    error: MigrationErrorTypeDef
    createdAt: datetime
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class MigrationSummaryTypeDef(TypedDict):
    migrationId: NotRequired[str]
    status: NotRequired[str]
    applicationId: NotRequired[str]
    source: NotRequired[MigrationSourceTypeDef]
    exportedCount: NotRequired[int]
    importedCount: NotRequired[int]
    error: NotRequired[MigrationErrorTypeDef]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


class IngestionJobSourceTypeDef(TypedDict):
    S3: IngestionJobS3SourceTypeDef


class ListIngestionJobsResponseTypeDef(TypedDict):
    IngestionJobSummaries: list[IngestionJobSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class IngestionStatisticsTypeDef(TypedDict):
    S3: NotRequired[IngestionS3StatisticsTypeDef]


class IngestionStreamS3SourceOutputTypeDef(TypedDict):
    SqsArn: str
    Buckets: NotRequired[list[IngestionStreamBucketConfigTypeDef]]


class IngestionStreamS3SourceTypeDef(TypedDict):
    SqsArn: str
    Buckets: NotRequired[Sequence[IngestionStreamBucketConfigTypeDef]]


class ListIngestionStreamsResponseTypeDef(TypedDict):
    IngestionStreamSummaries: list[IngestionStreamSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class InsightFeedbackRequestTypeDef(TypedDict):
    Entity: InsightFeedbackEntityTypeDef
    InsightId: str
    Thumbs: InsightFeedbackThumbsType
    FeedbackText: NotRequired[str]


class ListInsightsRequestTypeDef(TypedDict):
    Entity: InsightEntityTypeDef
    TimeRange: NotRequired[InsightTimeRangeTypeDef]
    SortOrder: NotRequired[InsightSortOrderType]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListInsightsResponseTypeDef(TypedDict):
    Insights: list[InsightTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class InstanceLimitsTypeDef(TypedDict):
    InstanceCountLimits: NotRequired[InstanceCountLimitsTypeDef]


class ListInstanceTypeDetailsResponseTypeDef(TypedDict):
    InstanceTypeDetails: list[InstanceTypeDetailsTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class PackageAssociationConfigurationTypeDef(TypedDict):
    KeyStoreAccessOption: NotRequired[KeyStoreAccessOptionTypeDef]


class ListApplicationsRequestPaginateTypeDef(TypedDict):
    statuses: NotRequired[Sequence[ApplicationStatusType]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListIngestionJobsRequestPaginateTypeDef(TypedDict):
    DomainName: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListIngestionStreamsRequestPaginateTypeDef(TypedDict):
    DomainName: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListScheduledActionsResponseTypeDef(TypedDict):
    ScheduledActions: list[ScheduledActionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class UpdateScheduledActionResponseTypeDef(TypedDict):
    ScheduledAction: ScheduledActionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class NodeOptionTypeDef(TypedDict):
    NodeType: NotRequired[Literal["coordinator"]]
    NodeConfig: NotRequired[NodeConfigTypeDef]


class OffPeakWindowTypeDef(TypedDict):
    WindowStartTime: NotRequired[WindowStartTimeTypeDef]


class PackageDetailsTypeDef(TypedDict):
    PackageID: NotRequired[str]
    PackageName: NotRequired[str]
    PackageType: NotRequired[PackageTypeType]
    PackageDescription: NotRequired[str]
    PackageStatus: NotRequired[PackageStatusType]
    CreatedAt: NotRequired[datetime]
    LastUpdatedAt: NotRequired[datetime]
    AvailablePackageVersion: NotRequired[str]
    ErrorDetails: NotRequired[ErrorDetailsTypeDef]
    EngineVersion: NotRequired[str]
    AvailablePluginProperties: NotRequired[PluginPropertiesTypeDef]
    AvailablePackageConfiguration: NotRequired[PackageConfigurationTypeDef]
    AllowListedUserList: NotRequired[list[str]]
    PackageOwner: NotRequired[str]
    PackageVendingOptions: NotRequired[PackageVendingOptionsTypeDef]
    PackageEncryptionOptions: NotRequired[PackageEncryptionOptionsTypeDef]


class PackageVersionHistoryTypeDef(TypedDict):
    PackageVersion: NotRequired[str]
    CommitMessage: NotRequired[str]
    CreatedAt: NotRequired[datetime]
    PluginProperties: NotRequired[PluginPropertiesTypeDef]
    PackageConfiguration: NotRequired[PackageConfigurationTypeDef]


class ReservedInstanceOfferingTypeDef(TypedDict):
    ReservedInstanceOfferingId: NotRequired[str]
    InstanceType: NotRequired[OpenSearchPartitionInstanceTypeType]
    Duration: NotRequired[int]
    FixedPrice: NotRequired[float]
    UsagePrice: NotRequired[float]
    CurrencyCode: NotRequired[str]
    PaymentOption: NotRequired[ReservedInstancePaymentOptionType]
    RecurringCharges: NotRequired[list[RecurringChargeTypeDef]]


class ReservedInstanceTypeDef(TypedDict):
    ReservationName: NotRequired[str]
    ReservedInstanceId: NotRequired[str]
    BillingSubscriptionId: NotRequired[int]
    ReservedInstanceOfferingId: NotRequired[str]
    InstanceType: NotRequired[OpenSearchPartitionInstanceTypeType]
    StartTime: NotRequired[datetime]
    Duration: NotRequired[int]
    FixedPrice: NotRequired[float]
    UsagePrice: NotRequired[float]
    CurrencyCode: NotRequired[str]
    InstanceCount: NotRequired[int]
    State: NotRequired[str]
    PaymentOption: NotRequired[ReservedInstancePaymentOptionType]
    RecurringCharges: NotRequired[list[RecurringChargeTypeDef]]


class RollbackServiceSoftwareUpdateResponseTypeDef(TypedDict):
    RollbackServiceSoftwareOptions: RollbackServiceSoftwareOptionsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ServiceManagedS3TablesCatalogTypeDef(TypedDict):
    EncryptionConfiguration: NotRequired[S3TablesEncryptionConfigurationTypeDef]


class SAMLOptionsInputTypeDef(TypedDict):
    Enabled: NotRequired[bool]
    Idp: NotRequired[SAMLIdpTypeDef]
    MasterUserName: NotRequired[str]
    MasterBackendRole: NotRequired[str]
    SubjectKey: NotRequired[str]
    RolesKey: NotRequired[str]
    SessionTimeoutMinutes: NotRequired[int]


class SAMLOptionsOutputTypeDef(TypedDict):
    Enabled: NotRequired[bool]
    Idp: NotRequired[SAMLIdpTypeDef]
    SubjectKey: NotRequired[str]
    RolesKey: NotRequired[str]
    SessionTimeoutMinutes: NotRequired[int]


ServiceOptionsUnionTypeDef = Union[ServiceOptionsTypeDef, ServiceOptionsOutputTypeDef]


class StorageTypeTypeDef(TypedDict):
    StorageTypeName: NotRequired[str]
    StorageSubTypeName: NotRequired[str]
    StorageTypeLimits: NotRequired[list[StorageTypeLimitTypeDef]]


class UpdateCloneRequestTypeDef(TypedDict):
    DomainName: str
    TrafficSplitOptions: NotRequired[TrafficSplitRequestOptionsTypeDef]
    CutoverOptions: NotRequired[CutoverRequestOptionsTypeDef]
    RetentionOptions: NotRequired[RetentionOptionsTypeDef]


class UpgradeHistoryTypeDef(TypedDict):
    UpgradeName: NotRequired[str]
    StartTimestamp: NotRequired[datetime]
    UpgradeStatus: NotRequired[UpgradeStatusType]
    StepsList: NotRequired[list[UpgradeStepItemTypeDef]]


class AIMLOptionsStatusTypeDef(TypedDict):
    Options: NotRequired[AIMLOptionsOutputTypeDef]
    Status: NotRequired[OptionStatusTypeDef]


class InboundConnectionTypeDef(TypedDict):
    LocalDomainInfo: NotRequired[DomainInformationContainerTypeDef]
    RemoteDomainInfo: NotRequired[DomainInformationContainerTypeDef]
    ConnectionId: NotRequired[str]
    ConnectionStatus: NotRequired[InboundConnectionStatusTypeDef]
    ConnectionMode: NotRequired[ConnectionModeType]


class AuthorizeVpcEndpointAccessResponseTypeDef(TypedDict):
    AuthorizedPrincipal: AuthorizedPrincipalTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListVpcEndpointAccessResponseTypeDef(TypedDict):
    AuthorizedPrincipalList: list[AuthorizedPrincipalTypeDef]
    NextToken: str
    ResponseMetadata: ResponseMetadataTypeDef


class AutoTuneTypeDef(TypedDict):
    AutoTuneType: NotRequired[Literal["SCHEDULED_ACTION"]]
    AutoTuneDetails: NotRequired[AutoTuneDetailsTypeDef]


class AutoTuneOptionsExtraTypeDef(TypedDict):
    DesiredState: NotRequired[AutoTuneDesiredStateType]
    RollbackOnDisable: NotRequired[RollbackOnDisableType]
    MaintenanceSchedules: NotRequired[list[AutoTuneMaintenanceScheduleOutputTypeDef]]
    UseOffPeakWindow: NotRequired[bool]


AutoTuneMaintenanceScheduleUnionTypeDef = Union[
    AutoTuneMaintenanceScheduleTypeDef, AutoTuneMaintenanceScheduleOutputTypeDef
]


class AutoTuneOptionsTypeDef(TypedDict):
    DesiredState: NotRequired[AutoTuneDesiredStateType]
    RollbackOnDisable: NotRequired[RollbackOnDisableType]
    MaintenanceSchedules: NotRequired[Sequence[AutoTuneMaintenanceScheduleTypeDef]]
    UseOffPeakWindow: NotRequired[bool]


class DescribeDomainHealthResponseTypeDef(TypedDict):
    DomainState: DomainStateType
    AvailabilityZoneCount: str
    ActiveAvailabilityZoneCount: str
    StandByAvailabilityZoneCount: str
    DataNodeCount: str
    DedicatedMaster: bool
    MasterEligibleNodeCount: str
    WarmNodeCount: str
    MasterNode: MasterNodeStatusType
    ClusterHealth: DomainHealthType
    TotalShards: str
    TotalUnAssignedShards: str
    EnvironmentInformation: list[EnvironmentInfoTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DeploymentStrategyOverrideOptionsTypeDef(TypedDict):
    DeploymentStrategy: Literal["ClonedBlueGreen"]
    ClonedBlueGreenOptions: NotRequired[ClonedBlueGreenOptionsTypeDef]


class ChangeProgressStatusDetailsTypeDef(TypedDict):
    ChangeId: NotRequired[str]
    StartTime: NotRequired[datetime]
    Status: NotRequired[OverallChangeStatusType]
    PendingProperties: NotRequired[list[str]]
    CompletedProperties: NotRequired[list[str]]
    TotalNumberOfStages: NotRequired[int]
    ChangeProgressStages: NotRequired[list[ChangeProgressStageTypeDef]]
    LastUpdatedTime: NotRequired[datetime]
    ConfigChangeStatus: NotRequired[ConfigChangeStatusType]
    InitiatedBy: NotRequired[InitiatedByType]
    ClonedBlueGreenUpgradeDetails: NotRequired[ClonedBlueGreenUpgradeDetailsTypeDef]
    ValidationFailures: NotRequired[list[ValidationFailureTypeDef]]
    AcceptedWarnings: NotRequired[list[str]]


class UpdateCloneResponseTypeDef(TypedDict):
    DomainName: str
    ChangeId: str
    CutoverOptions: CutoverOptionsTypeDef
    TrafficSplitOptions: TrafficSplitOptionsTypeDef
    RetentionOptions: RetentionOptionsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateOutboundConnectionRequestTypeDef(TypedDict):
    LocalDomainInfo: DomainInformationContainerTypeDef
    RemoteDomainInfo: DomainInformationContainerTypeDef
    ConnectionAlias: str
    ConnectionMode: NotRequired[ConnectionModeType]
    ConnectionProperties: NotRequired[ConnectionPropertiesTypeDef]


class CreateOutboundConnectionResponseTypeDef(TypedDict):
    LocalDomainInfo: DomainInformationContainerTypeDef
    RemoteDomainInfo: DomainInformationContainerTypeDef
    ConnectionAlias: str
    ConnectionStatus: OutboundConnectionStatusTypeDef
    ConnectionId: str
    ConnectionMode: ConnectionModeType
    ConnectionProperties: ConnectionPropertiesTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class OutboundConnectionTypeDef(TypedDict):
    LocalDomainInfo: NotRequired[DomainInformationContainerTypeDef]
    RemoteDomainInfo: NotRequired[DomainInformationContainerTypeDef]
    ConnectionId: NotRequired[str]
    ConnectionAlias: NotRequired[str]
    ConnectionStatus: NotRequired[OutboundConnectionStatusTypeDef]
    ConnectionMode: NotRequired[ConnectionModeType]
    ConnectionProperties: NotRequired[ConnectionPropertiesTypeDef]


class AddDataSourceRequestTypeDef(TypedDict):
    DomainName: str
    Name: str
    DataSourceType: DataSourceTypeTypeDef
    Description: NotRequired[str]


class DataSourceDetailsTypeDef(TypedDict):
    DataSourceType: NotRequired[DataSourceTypeTypeDef]
    Name: NotRequired[str]
    Description: NotRequired[str]
    Status: NotRequired[DataSourceStatusType]


class GetDataSourceResponseTypeDef(TypedDict):
    DataSourceType: DataSourceTypeTypeDef
    Name: str
    Description: str
    Status: DataSourceStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateDataSourceRequestTypeDef(TypedDict):
    DomainName: str
    Name: str
    DataSourceType: DataSourceTypeTypeDef
    Description: NotRequired[str]
    Status: NotRequired[DataSourceStatusType]


class AddDirectQueryDataSourceRequestTypeDef(TypedDict):
    DataSourceName: str
    DataSourceType: DirectQueryDataSourceTypeTypeDef
    Description: NotRequired[str]
    OpenSearchArns: NotRequired[Sequence[str]]
    DataSourceAccessPolicy: NotRequired[str]
    TagList: NotRequired[Sequence[TagTypeDef]]


class DirectQueryDataSourceTypeDef(TypedDict):
    DataSourceName: NotRequired[str]
    DataSourceType: NotRequired[DirectQueryDataSourceTypeTypeDef]
    Description: NotRequired[str]
    OpenSearchArns: NotRequired[list[str]]
    DataSourceArn: NotRequired[str]
    TagList: NotRequired[list[TagTypeDef]]


class GetDirectQueryDataSourceResponseTypeDef(TypedDict):
    DataSourceName: str
    DataSourceType: DirectQueryDataSourceTypeTypeDef
    Description: str
    OpenSearchArns: list[str]
    DataSourceAccessPolicy: str
    DataSourceArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateDirectQueryDataSourceRequestTypeDef(TypedDict):
    DataSourceName: str
    DataSourceType: DirectQueryDataSourceTypeTypeDef
    Description: NotRequired[str]
    OpenSearchArns: NotRequired[Sequence[str]]
    DataSourceAccessPolicy: NotRequired[str]


class DiffItemsTypeDef(TypedDict):
    SourceOnly: NotRequired[list[str]]
    TargetOnly: NotRequired[list[str]]
    Diverged: NotRequired[list[DivergentItemTypeDef]]


class CreateVpcEndpointResponseTypeDef(TypedDict):
    VpcEndpoint: VpcEndpointTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeVpcEndpointsResponseTypeDef(TypedDict):
    VpcEndpoints: list[VpcEndpointTypeDef]
    VpcEndpointErrors: list[VpcEndpointErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateVpcEndpointResponseTypeDef(TypedDict):
    VpcEndpoint: VpcEndpointTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class MigrationOptionsTypeDef(TypedDict):
    source: MigrationSourceTypeDef
    workspace: MigrationWorkspaceTypeDef
    exportOptions: NotRequired[ExportOptionsTypeDef]
    conflictResolution: NotRequired[str]


class ListMigrationsResponseTypeDef(TypedDict):
    migrations: list[MigrationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateIngestionJobRequestTypeDef(TypedDict):
    DomainName: str
    IngestionJobName: str
    IndexName: str
    Source: IngestionJobSourceTypeDef
    FailureIndexName: NotRequired[str]
    TagList: NotRequired[Sequence[TagTypeDef]]


class IngestionJobDetailTypeDef(TypedDict):
    IngestionJobId: NotRequired[str]
    Arn: NotRequired[str]
    DomainArn: NotRequired[str]
    DomainName: NotRequired[str]
    IngestionJobName: NotRequired[str]
    IndexName: NotRequired[str]
    FailureIndexName: NotRequired[str]
    Source: NotRequired[IngestionJobSourceTypeDef]
    Status: NotRequired[IngestionJobStatusType]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]
    State: NotRequired[IngestionStateType]
    Statistics: NotRequired[IngestionStatisticsTypeDef]
    FailureReasons: NotRequired[list[IngestionIssueTypeDef]]
    ActiveAlerts: NotRequired[list[IngestionIssueTypeDef]]


class IngestionStreamSourceOutputTypeDef(TypedDict):
    S3: IngestionStreamS3SourceOutputTypeDef


class IngestionStreamSourceTypeDef(TypedDict):
    S3: IngestionStreamS3SourceTypeDef


class AssociatePackageRequestTypeDef(TypedDict):
    PackageID: str
    DomainName: str
    PrerequisitePackageIDList: NotRequired[Sequence[str]]
    AssociationConfiguration: NotRequired[PackageAssociationConfigurationTypeDef]


class DomainPackageDetailsTypeDef(TypedDict):
    PackageID: NotRequired[str]
    PackageName: NotRequired[str]
    PackageType: NotRequired[PackageTypeType]
    LastUpdated: NotRequired[datetime]
    DomainName: NotRequired[str]
    DomainPackageStatus: NotRequired[DomainPackageStatusType]
    PackageVersion: NotRequired[str]
    PrerequisitePackageIDList: NotRequired[list[str]]
    ReferencePath: NotRequired[str]
    ErrorDetails: NotRequired[ErrorDetailsTypeDef]
    AssociationConfiguration: NotRequired[PackageAssociationConfigurationTypeDef]


class PackageDetailsForAssociationTypeDef(TypedDict):
    PackageID: str
    PrerequisitePackageIDList: NotRequired[Sequence[str]]
    AssociationConfiguration: NotRequired[PackageAssociationConfigurationTypeDef]


class ClusterConfigOutputTypeDef(TypedDict):
    InstanceType: NotRequired[OpenSearchPartitionInstanceTypeType]
    InstanceCount: NotRequired[int]
    DedicatedMasterEnabled: NotRequired[bool]
    ZoneAwarenessEnabled: NotRequired[bool]
    ZoneAwarenessConfig: NotRequired[ZoneAwarenessConfigTypeDef]
    DedicatedMasterType: NotRequired[OpenSearchPartitionInstanceTypeType]
    DedicatedMasterCount: NotRequired[int]
    WarmEnabled: NotRequired[bool]
    WarmType: NotRequired[OpenSearchWarmPartitionInstanceTypeType]
    WarmCount: NotRequired[int]
    ColdStorageOptions: NotRequired[ColdStorageOptionsTypeDef]
    MultiAZWithStandbyEnabled: NotRequired[bool]
    NodeOptions: NotRequired[list[NodeOptionTypeDef]]


class ClusterConfigTypeDef(TypedDict):
    InstanceType: NotRequired[OpenSearchPartitionInstanceTypeType]
    InstanceCount: NotRequired[int]
    DedicatedMasterEnabled: NotRequired[bool]
    ZoneAwarenessEnabled: NotRequired[bool]
    ZoneAwarenessConfig: NotRequired[ZoneAwarenessConfigTypeDef]
    DedicatedMasterType: NotRequired[OpenSearchPartitionInstanceTypeType]
    DedicatedMasterCount: NotRequired[int]
    WarmEnabled: NotRequired[bool]
    WarmType: NotRequired[OpenSearchWarmPartitionInstanceTypeType]
    WarmCount: NotRequired[int]
    ColdStorageOptions: NotRequired[ColdStorageOptionsTypeDef]
    MultiAZWithStandbyEnabled: NotRequired[bool]
    NodeOptions: NotRequired[Sequence[NodeOptionTypeDef]]


class OffPeakWindowOptionsTypeDef(TypedDict):
    Enabled: NotRequired[bool]
    OffPeakWindow: NotRequired[OffPeakWindowTypeDef]


class CreatePackageResponseTypeDef(TypedDict):
    PackageDetails: PackageDetailsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeletePackageResponseTypeDef(TypedDict):
    PackageDetails: PackageDetailsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribePackagesResponseTypeDef(TypedDict):
    PackageDetailsList: list[PackageDetailsTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class UpdatePackageResponseTypeDef(TypedDict):
    PackageDetails: PackageDetailsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetPackageVersionHistoryResponseTypeDef(TypedDict):
    PackageID: str
    PackageVersionHistoryList: list[PackageVersionHistoryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DescribeReservedInstanceOfferingsResponseTypeDef(TypedDict):
    ReservedInstanceOfferings: list[ReservedInstanceOfferingTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DescribeReservedInstancesResponseTypeDef(TypedDict):
    ReservedInstances: list[ReservedInstanceTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CatalogConfigurationTypeDef(TypedDict):
    ServiceManagedS3Tables: NotRequired[ServiceManagedS3TablesCatalogTypeDef]


class AdvancedSecurityOptionsInputTypeDef(TypedDict):
    Enabled: NotRequired[bool]
    InternalUserDatabaseEnabled: NotRequired[bool]
    MasterUserOptions: NotRequired[MasterUserOptionsTypeDef]
    SAMLOptions: NotRequired[SAMLOptionsInputTypeDef]
    JWTOptions: NotRequired[JWTOptionsInputTypeDef]
    IAMFederationOptions: NotRequired[IAMFederationOptionsInputTypeDef]
    AnonymousAuthEnabled: NotRequired[bool]


class AdvancedSecurityOptionsTypeDef(TypedDict):
    Enabled: NotRequired[bool]
    InternalUserDatabaseEnabled: NotRequired[bool]
    SAMLOptions: NotRequired[SAMLOptionsOutputTypeDef]
    JWTOptions: NotRequired[JWTOptionsOutputTypeDef]
    IAMFederationOptions: NotRequired[IAMFederationOptionsOutputTypeDef]
    AnonymousAuthDisableDate: NotRequired[datetime]
    AnonymousAuthEnabled: NotRequired[bool]


class AuthorizeVpcEndpointAccessRequestTypeDef(TypedDict):
    DomainName: str
    Account: NotRequired[str]
    Service: NotRequired[Literal["application.opensearchservice.amazonaws.com"]]
    ServiceOptions: NotRequired[ServiceOptionsUnionTypeDef]


class RevokeVpcEndpointAccessRequestTypeDef(TypedDict):
    DomainName: str
    Account: NotRequired[str]
    Service: NotRequired[Literal["application.opensearchservice.amazonaws.com"]]
    ServiceOptions: NotRequired[ServiceOptionsUnionTypeDef]


class LimitsTypeDef(TypedDict):
    StorageTypes: NotRequired[list[StorageTypeTypeDef]]
    InstanceLimits: NotRequired[InstanceLimitsTypeDef]
    AdditionalLimits: NotRequired[list[AdditionalLimitTypeDef]]


class GetUpgradeHistoryResponseTypeDef(TypedDict):
    UpgradeHistories: list[UpgradeHistoryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AcceptInboundConnectionResponseTypeDef(TypedDict):
    Connection: InboundConnectionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteInboundConnectionResponseTypeDef(TypedDict):
    Connection: InboundConnectionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeInboundConnectionsResponseTypeDef(TypedDict):
    Connections: list[InboundConnectionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class RejectInboundConnectionResponseTypeDef(TypedDict):
    Connection: InboundConnectionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeDomainAutoTunesResponseTypeDef(TypedDict):
    AutoTunes: list[AutoTuneTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AutoTuneOptionsStatusTypeDef(TypedDict):
    Options: NotRequired[AutoTuneOptionsExtraTypeDef]
    Status: NotRequired[AutoTuneStatusTypeDef]


class AutoTuneOptionsInputTypeDef(TypedDict):
    DesiredState: NotRequired[AutoTuneDesiredStateType]
    MaintenanceSchedules: NotRequired[Sequence[AutoTuneMaintenanceScheduleUnionTypeDef]]
    UseOffPeakWindow: NotRequired[bool]


AutoTuneOptionsUnionTypeDef = Union[AutoTuneOptionsTypeDef, AutoTuneOptionsExtraTypeDef]


class UpgradeDomainRequestTypeDef(TypedDict):
    DomainName: str
    TargetVersion: str
    PerformCheckOnly: NotRequired[bool]
    AdvancedOptions: NotRequired[Mapping[str, str]]
    DeploymentStrategyOptions: NotRequired[DeploymentStrategyOverrideOptionsTypeDef]


class UpgradeDomainResponseTypeDef(TypedDict):
    UpgradeId: str
    DomainName: str
    TargetVersion: str
    PerformCheckOnly: bool
    AdvancedOptions: dict[str, str]
    DeploymentStrategyOptions: DeploymentStrategyOverrideOptionsTypeDef
    ChangeProgressDetails: ChangeProgressDetailsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeDomainChangeProgressResponseTypeDef(TypedDict):
    ChangeProgressStatus: ChangeProgressStatusDetailsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteOutboundConnectionResponseTypeDef(TypedDict):
    Connection: OutboundConnectionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeOutboundConnectionsResponseTypeDef(TypedDict):
    Connections: list[OutboundConnectionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListDataSourcesResponseTypeDef(TypedDict):
    DataSources: list[DataSourceDetailsTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ListDirectQueryDataSourcesResponseTypeDef(TypedDict):
    DirectQueryDataSources: list[DirectQueryDataSourceTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class CategoryDiffResultTypeDef(TypedDict):
    Status: NotRequired[DiffStatusType]
    InSync: NotRequired[int]
    SourceOnly: NotRequired[int]
    TargetOnly: NotRequired[int]
    Diverged: NotRequired[int]
    Items: NotRequired[DiffItemsTypeDef]
    Truncated: NotRequired[bool]


class StartMigrationRequestTypeDef(TypedDict):
    applicationId: str
    migrationOptions: MigrationOptionsTypeDef
    clientToken: NotRequired[str]


class CreateIngestionJobResponseTypeDef(TypedDict):
    IngestionJobDetail: IngestionJobDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetIngestionJobResponseTypeDef(TypedDict):
    IngestionJobDetail: IngestionJobDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class IngestionStreamDetailTypeDef(TypedDict):
    IngestionStreamId: NotRequired[str]
    Arn: NotRequired[str]
    DomainArn: NotRequired[str]
    DomainName: NotRequired[str]
    IngestionStreamName: NotRequired[str]
    IndexName: NotRequired[str]
    FailureIndexName: NotRequired[str]
    Source: NotRequired[IngestionStreamSourceOutputTypeDef]
    RoleArn: NotRequired[str]
    Status: NotRequired[IngestionStreamStatusType]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]
    State: NotRequired[IngestionStateType]
    Statistics: NotRequired[IngestionStatisticsTypeDef]
    FailureReasons: NotRequired[list[IngestionIssueTypeDef]]
    ActiveAlerts: NotRequired[list[IngestionIssueTypeDef]]


IngestionStreamSourceUnionTypeDef = Union[
    IngestionStreamSourceTypeDef, IngestionStreamSourceOutputTypeDef
]


class AssociatePackageResponseTypeDef(TypedDict):
    DomainPackageDetails: DomainPackageDetailsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class AssociatePackagesResponseTypeDef(TypedDict):
    DomainPackageDetailsList: list[DomainPackageDetailsTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DissociatePackageResponseTypeDef(TypedDict):
    DomainPackageDetails: DomainPackageDetailsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DissociatePackagesResponseTypeDef(TypedDict):
    DomainPackageDetailsList: list[DomainPackageDetailsTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ListDomainsForPackageResponseTypeDef(TypedDict):
    DomainPackageDetailsList: list[DomainPackageDetailsTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListPackagesForDomainResponseTypeDef(TypedDict):
    DomainPackageDetailsList: list[DomainPackageDetailsTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AssociatePackagesRequestTypeDef(TypedDict):
    PackageList: Sequence[PackageDetailsForAssociationTypeDef]
    DomainName: str


class ClusterConfigStatusTypeDef(TypedDict):
    Options: ClusterConfigOutputTypeDef
    Status: OptionStatusTypeDef


ClusterConfigUnionTypeDef = Union[ClusterConfigTypeDef, ClusterConfigOutputTypeDef]


class OffPeakWindowOptionsStatusTypeDef(TypedDict):
    Options: NotRequired[OffPeakWindowOptionsTypeDef]
    Status: NotRequired[OptionStatusTypeDef]


class CatalogOptionsTypeDef(TypedDict):
    Enabled: bool
    Catalog: NotRequired[CatalogConfigurationTypeDef]


class AdvancedSecurityOptionsStatusTypeDef(TypedDict):
    Options: AdvancedSecurityOptionsTypeDef
    Status: OptionStatusTypeDef


class DescribeInstanceTypeLimitsResponseTypeDef(TypedDict):
    LimitsByRole: dict[str, LimitsTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class CompareDomainConfigurationResponseTypeDef(TypedDict):
    SourceDomainArn: str
    TargetDomainArn: str
    Categories: dict[str, CategoryDiffResultTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class CreateIngestionStreamResponseTypeDef(TypedDict):
    IngestionStreamDetail: IngestionStreamDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetIngestionStreamResponseTypeDef(TypedDict):
    IngestionStreamDetail: IngestionStreamDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateIngestionStreamRequestTypeDef(TypedDict):
    DomainName: str
    IngestionStreamName: str
    IndexName: str
    Source: IngestionStreamSourceUnionTypeDef
    RoleArn: str
    FailureIndexName: NotRequired[str]
    TagList: NotRequired[Sequence[TagTypeDef]]


class CatalogOptionsStatusTypeDef(TypedDict):
    Options: NotRequired[CatalogOptionsTypeDef]
    Status: NotRequired[OptionStatusTypeDef]


class CreateDomainRequestTypeDef(TypedDict):
    DomainName: str
    EngineVersion: NotRequired[str]
    ClusterConfig: NotRequired[ClusterConfigUnionTypeDef]
    EBSOptions: NotRequired[EBSOptionsTypeDef]
    AccessPolicies: NotRequired[str]
    IPAddressType: NotRequired[IPAddressTypeType]
    SnapshotOptions: NotRequired[SnapshotOptionsTypeDef]
    VPCOptions: NotRequired[VPCOptionsTypeDef]
    CognitoOptions: NotRequired[CognitoOptionsTypeDef]
    EncryptionAtRestOptions: NotRequired[EncryptionAtRestOptionsTypeDef]
    NodeToNodeEncryptionOptions: NotRequired[NodeToNodeEncryptionOptionsTypeDef]
    AdvancedOptions: NotRequired[Mapping[str, str]]
    LogPublishingOptions: NotRequired[Mapping[LogTypeType, LogPublishingOptionTypeDef]]
    CatalogOptions: NotRequired[CatalogOptionsTypeDef]
    DomainEndpointOptions: NotRequired[DomainEndpointOptionsTypeDef]
    AdvancedSecurityOptions: NotRequired[AdvancedSecurityOptionsInputTypeDef]
    IdentityCenterOptions: NotRequired[IdentityCenterOptionsInputTypeDef]
    TagList: NotRequired[Sequence[TagTypeDef]]
    AutoTuneOptions: NotRequired[AutoTuneOptionsInputTypeDef]
    OffPeakWindowOptions: NotRequired[OffPeakWindowOptionsTypeDef]
    SoftwareUpdateOptions: NotRequired[SoftwareUpdateOptionsTypeDef]
    AIMLOptions: NotRequired[AIMLOptionsInputTypeDef]
    DeploymentStrategyOptions: NotRequired[DeploymentStrategyOptionsTypeDef]
    AutomatedSnapshotPauseOptions: NotRequired[AutomatedSnapshotPauseRequestOptionsTypeDef]
    UseCase: NotRequired[DomainUseCaseType]
    EngineMode: NotRequired[EngineModeType]


class DomainStatusTypeDef(TypedDict):
    DomainId: str
    DomainName: str
    ARN: str
    ClusterConfig: ClusterConfigOutputTypeDef
    Created: NotRequired[bool]
    Deleted: NotRequired[bool]
    Endpoint: NotRequired[str]
    EndpointV2: NotRequired[str]
    Endpoints: NotRequired[dict[str, str]]
    DomainEndpointV2HostedZoneId: NotRequired[str]
    Processing: NotRequired[bool]
    UpgradeProcessing: NotRequired[bool]
    EngineVersion: NotRequired[str]
    EBSOptions: NotRequired[EBSOptionsTypeDef]
    AccessPolicies: NotRequired[str]
    IPAddressType: NotRequired[IPAddressTypeType]
    SnapshotOptions: NotRequired[SnapshotOptionsTypeDef]
    VPCOptions: NotRequired[VPCDerivedInfoTypeDef]
    CognitoOptions: NotRequired[CognitoOptionsTypeDef]
    EncryptionAtRestOptions: NotRequired[EncryptionAtRestOptionsTypeDef]
    NodeToNodeEncryptionOptions: NotRequired[NodeToNodeEncryptionOptionsTypeDef]
    AdvancedOptions: NotRequired[dict[str, str]]
    LogPublishingOptions: NotRequired[dict[LogTypeType, LogPublishingOptionTypeDef]]
    CatalogOptions: NotRequired[CatalogOptionsTypeDef]
    ServiceSoftwareOptions: NotRequired[ServiceSoftwareOptionsTypeDef]
    DomainEndpointOptions: NotRequired[DomainEndpointOptionsTypeDef]
    AdvancedSecurityOptions: NotRequired[AdvancedSecurityOptionsTypeDef]
    IdentityCenterOptions: NotRequired[IdentityCenterOptionsTypeDef]
    AutoTuneOptions: NotRequired[AutoTuneOptionsOutputTypeDef]
    ChangeProgressDetails: NotRequired[ChangeProgressDetailsTypeDef]
    OffPeakWindowOptions: NotRequired[OffPeakWindowOptionsTypeDef]
    SoftwareUpdateOptions: NotRequired[SoftwareUpdateOptionsTypeDef]
    DomainProcessingStatus: NotRequired[DomainProcessingStatusTypeType]
    ModifyingProperties: NotRequired[list[ModifyingPropertiesTypeDef]]
    AIMLOptions: NotRequired[AIMLOptionsOutputTypeDef]
    DeploymentStrategyOptions: NotRequired[DeploymentStrategyOptionsTypeDef]
    AutomatedSnapshotPauseOptions: NotRequired[AutomatedSnapshotPauseOptionsTypeDef]
    UseCase: NotRequired[DomainUseCaseType]
    EngineMode: NotRequired[EngineModeType]


class UpdateDomainConfigRequestTypeDef(TypedDict):
    DomainName: str
    ClusterConfig: NotRequired[ClusterConfigUnionTypeDef]
    EBSOptions: NotRequired[EBSOptionsTypeDef]
    SnapshotOptions: NotRequired[SnapshotOptionsTypeDef]
    VPCOptions: NotRequired[VPCOptionsTypeDef]
    CognitoOptions: NotRequired[CognitoOptionsTypeDef]
    AdvancedOptions: NotRequired[Mapping[str, str]]
    AccessPolicies: NotRequired[str]
    IPAddressType: NotRequired[IPAddressTypeType]
    LogPublishingOptions: NotRequired[Mapping[LogTypeType, LogPublishingOptionTypeDef]]
    CatalogOptions: NotRequired[CatalogOptionsTypeDef]
    EncryptionAtRestOptions: NotRequired[EncryptionAtRestOptionsTypeDef]
    DomainEndpointOptions: NotRequired[DomainEndpointOptionsTypeDef]
    NodeToNodeEncryptionOptions: NotRequired[NodeToNodeEncryptionOptionsTypeDef]
    AdvancedSecurityOptions: NotRequired[AdvancedSecurityOptionsInputTypeDef]
    IdentityCenterOptions: NotRequired[IdentityCenterOptionsInputTypeDef]
    AutoTuneOptions: NotRequired[AutoTuneOptionsUnionTypeDef]
    DryRun: NotRequired[bool]
    DryRunMode: NotRequired[DryRunModeType]
    OffPeakWindowOptions: NotRequired[OffPeakWindowOptionsTypeDef]
    SoftwareUpdateOptions: NotRequired[SoftwareUpdateOptionsTypeDef]
    AIMLOptions: NotRequired[AIMLOptionsInputTypeDef]
    DeploymentStrategyOptions: NotRequired[DeploymentStrategyOptionsTypeDef]
    AutomatedSnapshotPauseOptions: NotRequired[AutomatedSnapshotPauseRequestOptionsTypeDef]
    UseCase: NotRequired[DomainUseCaseType]
    EngineMode: NotRequired[EngineModeType]
    AcceptedWarnings: NotRequired[Sequence[str]]


class DomainConfigTypeDef(TypedDict):
    EngineVersion: NotRequired[VersionStatusTypeDef]
    ClusterConfig: NotRequired[ClusterConfigStatusTypeDef]
    EBSOptions: NotRequired[EBSOptionsStatusTypeDef]
    AccessPolicies: NotRequired[AccessPoliciesStatusTypeDef]
    IPAddressType: NotRequired[IPAddressTypeStatusTypeDef]
    SnapshotOptions: NotRequired[SnapshotOptionsStatusTypeDef]
    VPCOptions: NotRequired[VPCDerivedInfoStatusTypeDef]
    CognitoOptions: NotRequired[CognitoOptionsStatusTypeDef]
    EncryptionAtRestOptions: NotRequired[EncryptionAtRestOptionsStatusTypeDef]
    NodeToNodeEncryptionOptions: NotRequired[NodeToNodeEncryptionOptionsStatusTypeDef]
    AdvancedOptions: NotRequired[AdvancedOptionsStatusTypeDef]
    LogPublishingOptions: NotRequired[LogPublishingOptionsStatusTypeDef]
    CatalogOptions: NotRequired[CatalogOptionsStatusTypeDef]
    DomainEndpointOptions: NotRequired[DomainEndpointOptionsStatusTypeDef]
    AdvancedSecurityOptions: NotRequired[AdvancedSecurityOptionsStatusTypeDef]
    IdentityCenterOptions: NotRequired[IdentityCenterOptionsStatusTypeDef]
    AutoTuneOptions: NotRequired[AutoTuneOptionsStatusTypeDef]
    ChangeProgressDetails: NotRequired[ChangeProgressDetailsTypeDef]
    OffPeakWindowOptions: NotRequired[OffPeakWindowOptionsStatusTypeDef]
    SoftwareUpdateOptions: NotRequired[SoftwareUpdateOptionsStatusTypeDef]
    ModifyingProperties: NotRequired[list[ModifyingPropertiesTypeDef]]
    AIMLOptions: NotRequired[AIMLOptionsStatusTypeDef]
    DeploymentStrategyOptions: NotRequired[DeploymentStrategyOptionsStatusTypeDef]
    AutomatedSnapshotPauseOptions: NotRequired[AutomatedSnapshotPauseOptionsStatusTypeDef]
    UseCase: NotRequired[UseCaseStatusTypeDef]
    EngineMode: NotRequired[EngineModeStatusTypeDef]


class CreateDomainResponseTypeDef(TypedDict):
    DomainStatus: DomainStatusTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteDomainResponseTypeDef(TypedDict):
    DomainStatus: DomainStatusTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeDomainResponseTypeDef(TypedDict):
    DomainStatus: DomainStatusTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeDomainsResponseTypeDef(TypedDict):
    DomainStatusList: list[DomainStatusTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeDryRunProgressResponseTypeDef(TypedDict):
    DryRunProgressStatus: DryRunProgressStatusTypeDef
    DryRunConfig: DomainStatusTypeDef
    DryRunResults: DryRunResultsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeDomainConfigResponseTypeDef(TypedDict):
    DomainConfig: DomainConfigTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateDomainConfigResponseTypeDef(TypedDict):
    DomainConfig: DomainConfigTypeDef
    DryRunResults: DryRunResultsTypeDef
    DryRunProgressStatus: DryRunProgressStatusTypeDef
    ResponseMetadata: ResponseMetadataTypeDef
