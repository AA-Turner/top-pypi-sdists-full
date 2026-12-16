"""
Type annotations for observabilityadmin service type definitions.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_observabilityadmin/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_boto3_observabilityadmin.type_defs import ActionConditionTypeDef

    data: ActionConditionTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Union

from .literals import (
    ActionType,
    AzureEventHubTierType,
    AzureTelemetryTypeType,
    CentralizationFailureReasonType,
    CentralizeWithDataProtectionType,
    ContextGraphStatusType,
    EncryptedLogGroupStrategyType,
    EncryptionConflictResolutionStrategyType,
    EncryptionScopeType,
    EncryptionStrategyType,
    FilterBehaviorType,
    FilterRequirementType,
    IntegrationStatusType,
    LogTypeType,
    MskEnhancedMonitoringLevelType,
    OutputFormatType,
    RecordFormatType,
    ResourceTypeType,
    RuleHealthType,
    SignalTypeType,
    SSEAlgorithmType,
    StatusType,
    TagConflictResolutionStrategyType,
    TagPropagationFailureReasonType,
    TagPropagationStatusType,
    TelemetryEnrichmentStatusType,
    TelemetryPipelineStatusType,
    TelemetrySourceTypeType,
    TelemetryStateType,
    TelemetryTypeType,
    ThirdPartyTelemetryEnrichmentStatusType,
    VPCFlowLogTagFieldResourceTypeType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "ActionConditionTypeDef",
    "AdvancedEventSelectorOutputTypeDef",
    "AdvancedEventSelectorTypeDef",
    "AdvancedFieldSelectorOutputTypeDef",
    "AdvancedFieldSelectorTypeDef",
    "AzureAwsManagedFlowLogsTypeDef",
    "AzureConnectorConfigurationTypeDef",
    "AzureConnectorQueryResultsTypeDef",
    "AzureConnectorQueryTypeDef",
    "AzureCustomerManagedFlowLogsOutputTypeDef",
    "AzureCustomerManagedFlowLogsTypeDef",
    "AzureEventHubConfigurationTypeDef",
    "AzureEventHubSummaryTypeDef",
    "AzureEventHubsQueryTypeDef",
    "AzureFlowLogStorageAccountScopeOutputTypeDef",
    "AzureFlowLogStorageAccountScopeTypeDef",
    "AzureFlowLogsInfrastructureOutputTypeDef",
    "AzureFlowLogsInfrastructureTypeDef",
    "AzureInfrastructureOutputTypeDef",
    "AzureInfrastructureTypeDef",
    "AzureManagementGroupSummaryTypeDef",
    "AzureManagementGroupsQueryTypeDef",
    "AzureQueryScopeTypeDef",
    "AzureRegionsQueryTypeDef",
    "AzureResourceIdScopeOutputTypeDef",
    "AzureResourceIdScopeTypeDef",
    "AzureResourceIdentifierSummaryTypeDef",
    "AzureResourceIdsQueryTypeDef",
    "AzureResourceTypesQueryTypeDef",
    "AzureScopeItemOutputTypeDef",
    "AzureScopeItemTypeDef",
    "AzureScopeOutputTypeDef",
    "AzureScopeTypeDef",
    "AzureSubscriptionScopeOutputTypeDef",
    "AzureSubscriptionScopeTypeDef",
    "AzureSubscriptionSummaryTypeDef",
    "AzureSubscriptionsQueryTypeDef",
    "AzureTelemetrySourceConfigurationInputTypeDef",
    "AzureTelemetrySourceConfigurationOutputTypeDef",
    "CentralizationRuleDestinationTypeDef",
    "CentralizationRuleOutputTypeDef",
    "CentralizationRuleSourceOutputTypeDef",
    "CentralizationRuleSourceTypeDef",
    "CentralizationRuleSummaryTypeDef",
    "CentralizationRuleTypeDef",
    "CentralizationRuleUnionTypeDef",
    "CloudtrailParametersOutputTypeDef",
    "CloudtrailParametersTypeDef",
    "ConditionTypeDef",
    "ConfigurationSummaryTypeDef",
    "ConnectorConfigurationTypeDef",
    "ConnectorQueryResultsTypeDef",
    "ConnectorQueryTypeDef",
    "ConnectorSummaryTypeDef",
    "ConnectorTypeDef",
    "CreateCentralizationRuleForOrganizationInputTypeDef",
    "CreateCentralizationRuleForOrganizationOutputTypeDef",
    "CreateConnectorInputTypeDef",
    "CreateConnectorOutputTypeDef",
    "CreateDatasetIntegrationInputTypeDef",
    "CreateDatasetIntegrationOutputTypeDef",
    "CreateS3TableIntegrationInputTypeDef",
    "CreateS3TableIntegrationOutputTypeDef",
    "CreateTelemetryPipelineInputTypeDef",
    "CreateTelemetryPipelineOutputTypeDef",
    "CreateTelemetryRuleForOrganizationInputTypeDef",
    "CreateTelemetryRuleForOrganizationOutputTypeDef",
    "CreateTelemetryRuleInputTypeDef",
    "CreateTelemetryRuleOutputTypeDef",
    "DataSourceTypeDef",
    "DatasetIntegrationSummaryTypeDef",
    "DeleteCentralizationRuleForOrganizationInputTypeDef",
    "DeleteConnectorInputTypeDef",
    "DeleteDatasetIntegrationInputTypeDef",
    "DeleteS3TableIntegrationInputTypeDef",
    "DeleteTelemetryPipelineInputTypeDef",
    "DeleteTelemetryRuleForOrganizationInputTypeDef",
    "DeleteTelemetryRuleInputTypeDef",
    "DestinationLogsConfigurationTypeDef",
    "DestinationMetricsConfigurationTypeDef",
    "DestinationProfilesConfigurationTypeDef",
    "ELBLoadBalancerLoggingParametersTypeDef",
    "EmptyResponseMetadataTypeDef",
    "EncryptionTypeDef",
    "FieldToMatchTypeDef",
    "FilterOutputTypeDef",
    "FilterTypeDef",
    "GetCentralizationRuleForOrganizationInputTypeDef",
    "GetCentralizationRuleForOrganizationOutputTypeDef",
    "GetConnectorInputTypeDef",
    "GetConnectorOutputTypeDef",
    "GetConnectorTelemetryManifestInputTypeDef",
    "GetConnectorTelemetryManifestOutputTypeDef",
    "GetConnectorTelemetrySetupInputTypeDef",
    "GetConnectorTelemetrySetupOutputTypeDef",
    "GetDatasetIntegrationInputTypeDef",
    "GetDatasetIntegrationOutputTypeDef",
    "GetS3TableIntegrationInputTypeDef",
    "GetS3TableIntegrationOutputTypeDef",
    "GetTelemetryEnrichmentStatusOutputTypeDef",
    "GetTelemetryEvaluationStatusForOrganizationOutputTypeDef",
    "GetTelemetryEvaluationStatusOutputTypeDef",
    "GetTelemetryPipelineInputTypeDef",
    "GetTelemetryPipelineOutputTypeDef",
    "GetTelemetryRuleForOrganizationInputTypeDef",
    "GetTelemetryRuleForOrganizationOutputTypeDef",
    "GetTelemetryRuleInputTypeDef",
    "GetTelemetryRuleOutputTypeDef",
    "GetThirdPartyTelemetryEnrichmentInputTypeDef",
    "GetThirdPartyTelemetryEnrichmentOutputTypeDef",
    "IntegrationSummaryTypeDef",
    "LabelNameConditionTypeDef",
    "ListCentralizationRulesForOrganizationInputPaginateTypeDef",
    "ListCentralizationRulesForOrganizationInputTypeDef",
    "ListCentralizationRulesForOrganizationOutputTypeDef",
    "ListConnectorsInputPaginateTypeDef",
    "ListConnectorsInputTypeDef",
    "ListConnectorsOutputTypeDef",
    "ListDatasetIntegrationsInputPaginateTypeDef",
    "ListDatasetIntegrationsInputTypeDef",
    "ListDatasetIntegrationsOutputTypeDef",
    "ListResourceTelemetryForOrganizationInputPaginateTypeDef",
    "ListResourceTelemetryForOrganizationInputTypeDef",
    "ListResourceTelemetryForOrganizationOutputTypeDef",
    "ListResourceTelemetryInputPaginateTypeDef",
    "ListResourceTelemetryInputTypeDef",
    "ListResourceTelemetryOutputTypeDef",
    "ListResourcesByConnectorInputTypeDef",
    "ListResourcesByConnectorOutputTypeDef",
    "ListS3TableIntegrationsInputPaginateTypeDef",
    "ListS3TableIntegrationsInputTypeDef",
    "ListS3TableIntegrationsOutputTypeDef",
    "ListTagsForResourceInputTypeDef",
    "ListTagsForResourceOutputTypeDef",
    "ListTelemetryPipelinesInputPaginateTypeDef",
    "ListTelemetryPipelinesInputTypeDef",
    "ListTelemetryPipelinesOutputTypeDef",
    "ListTelemetryRulesForOrganizationInputPaginateTypeDef",
    "ListTelemetryRulesForOrganizationInputTypeDef",
    "ListTelemetryRulesForOrganizationOutputTypeDef",
    "ListTelemetryRulesInputPaginateTypeDef",
    "ListTelemetryRulesInputTypeDef",
    "ListTelemetryRulesOutputTypeDef",
    "ListThirdPartyTelemetryEnrichmentsInputPaginateTypeDef",
    "ListThirdPartyTelemetryEnrichmentsInputTypeDef",
    "ListThirdPartyTelemetryEnrichmentsOutputTypeDef",
    "LogDeliveryParametersOutputTypeDef",
    "LogDeliveryParametersTypeDef",
    "LogGroupNameConfigurationTypeDef",
    "LoggingFilterOutputTypeDef",
    "LoggingFilterTypeDef",
    "LogsBackupConfigurationTypeDef",
    "LogsEncryptionConfigurationTypeDef",
    "MetricsBackupConfigurationTypeDef",
    "MskMonitoringParametersTypeDef",
    "PaginatorConfigTypeDef",
    "PipelineOutputErrorTypeDef",
    "PipelineOutputTypeDef",
    "ProfilesBackupConfigurationTypeDef",
    "PutConnectorTelemetryManifestInputTypeDef",
    "PutConnectorTelemetryManifestOutputTypeDef",
    "RecordTypeDef",
    "RegionStatusTypeDef",
    "ResponseMetadataTypeDef",
    "SetupArtifactTypeDef",
    "SingleHeaderTypeDef",
    "SourceLogsConfigurationTypeDef",
    "SourceMetricsConfigurationTypeDef",
    "SourceProfilesConfigurationTypeDef",
    "SourceProgressTypeDef",
    "SourceTypeDef",
    "StartTelemetryEnrichmentOutputTypeDef",
    "StartTelemetryEvaluationForOrganizationInputTypeDef",
    "StartTelemetryEvaluationInputTypeDef",
    "StartTelemetryPipelineRefreshInputTypeDef",
    "StartThirdPartyTelemetryEnrichmentInputTypeDef",
    "StartThirdPartyTelemetryEnrichmentOutputTypeDef",
    "StopTelemetryEnrichmentOutputTypeDef",
    "StopThirdPartyTelemetryEnrichmentInputTypeDef",
    "StopThirdPartyTelemetryEnrichmentOutputTypeDef",
    "TagFilterOutputTypeDef",
    "TagFilterTypeDef",
    "TagFilterUnionTypeDef",
    "TagPropagationConfigurationTypeDef",
    "TagResourceInputTypeDef",
    "TelemetryConfigurationTypeDef",
    "TelemetryDestinationConfigurationOutputTypeDef",
    "TelemetryDestinationConfigurationTypeDef",
    "TelemetryManifestInfrastructureOutputTypeDef",
    "TelemetryManifestInfrastructureTypeDef",
    "TelemetryManifestOutputTypeDef",
    "TelemetryManifestSourceOutputTypeDef",
    "TelemetryManifestSourceTypeDef",
    "TelemetryManifestTypeDef",
    "TelemetryManifestUnionTypeDef",
    "TelemetryPipelineConfigurationTypeDef",
    "TelemetryPipelineStatusReasonTypeDef",
    "TelemetryPipelineSummaryTypeDef",
    "TelemetryPipelineTypeDef",
    "TelemetryRuleOutputTypeDef",
    "TelemetryRuleSummaryTypeDef",
    "TelemetryRuleTypeDef",
    "TelemetryRuleUnionTypeDef",
    "TelemetrySourceConfigurationInputTypeDef",
    "TelemetrySourceConfigurationOutputTypeDef",
    "TestTelemetryPipelineInputTypeDef",
    "TestTelemetryPipelineOutputTypeDef",
    "ThirdPartyTelemetryEnrichmentSummaryTypeDef",
    "UntagResourceInputTypeDef",
    "UpdateCentralizationRuleForOrganizationInputTypeDef",
    "UpdateCentralizationRuleForOrganizationOutputTypeDef",
    "UpdateDatasetIntegrationInputTypeDef",
    "UpdateDatasetIntegrationOutputTypeDef",
    "UpdateTelemetryPipelineInputTypeDef",
    "UpdateTelemetryRuleForOrganizationInputTypeDef",
    "UpdateTelemetryRuleForOrganizationOutputTypeDef",
    "UpdateTelemetryRuleInputTypeDef",
    "UpdateTelemetryRuleOutputTypeDef",
    "VPCFlowLogParametersOutputTypeDef",
    "VPCFlowLogParametersTypeDef",
    "VPCFlowLogTagFieldSpecificationOutputTypeDef",
    "VPCFlowLogTagFieldSpecificationTypeDef",
    "ValidateTelemetryPipelineConfigurationInputTypeDef",
    "ValidateTelemetryPipelineConfigurationOutputTypeDef",
    "ValidationErrorTypeDef",
    "WAFLoggingParametersOutputTypeDef",
    "WAFLoggingParametersTypeDef",
)


class ActionConditionTypeDef(TypedDict):
    Action: NotRequired[ActionType]


class AdvancedFieldSelectorOutputTypeDef(TypedDict):
    Field: str
    Equals: NotRequired[list[str]]
    StartsWith: NotRequired[list[str]]
    EndsWith: NotRequired[list[str]]
    NotEquals: NotRequired[list[str]]
    NotStartsWith: NotRequired[list[str]]
    NotEndsWith: NotRequired[list[str]]


class AdvancedFieldSelectorTypeDef(TypedDict):
    Field: str
    Equals: NotRequired[Sequence[str]]
    StartsWith: NotRequired[Sequence[str]]
    EndsWith: NotRequired[Sequence[str]]
    NotEquals: NotRequired[Sequence[str]]
    NotStartsWith: NotRequired[Sequence[str]]
    NotEndsWith: NotRequired[Sequence[str]]


class AzureAwsManagedFlowLogsTypeDef(TypedDict):
    RetentionDays: int


class AzureConnectorConfigurationTypeDef(TypedDict):
    TenantIdentifier: str
    ClientIdentifier: str


class AzureEventHubSummaryTypeDef(TypedDict):
    ResourceId: str
    EventHubName: str
    NamespaceName: str
    FullyQualifiedNamespace: str
    Region: NotRequired[str]
    SubscriptionId: NotRequired[str]


class AzureManagementGroupSummaryTypeDef(TypedDict):
    Id: str
    Name: NotRequired[str]
    DisplayName: NotRequired[str]


class AzureResourceIdentifierSummaryTypeDef(TypedDict):
    ResourceId: str
    ResourceType: NotRequired[str]
    Region: NotRequired[str]
    SubscriptionId: NotRequired[str]
    Tags: NotRequired[dict[str, str]]


class AzureSubscriptionSummaryTypeDef(TypedDict):
    SubscriptionId: str
    DisplayName: NotRequired[str]
    State: NotRequired[str]
    ManagementGroupId: NotRequired[str]


class AzureManagementGroupsQueryTypeDef(TypedDict):
    ParentManagementGroupId: NotRequired[str]


class AzureSubscriptionsQueryTypeDef(TypedDict):
    ManagementGroupId: NotRequired[str]


class AzureFlowLogStorageAccountScopeOutputTypeDef(TypedDict):
    Region: str
    StorageAccountIds: list[str]


class AzureFlowLogStorageAccountScopeTypeDef(TypedDict):
    Region: str
    StorageAccountIds: Sequence[str]


class AzureEventHubConfigurationTypeDef(TypedDict):
    Tier: AzureEventHubTierType
    PartitionCount: int


class AzureQueryScopeTypeDef(TypedDict):
    ManagementGroupId: NotRequired[str]
    SubscriptionIds: NotRequired[Sequence[str]]


class AzureResourceIdScopeOutputTypeDef(TypedDict):
    Region: str
    ResourceIds: list[str]


class AzureResourceIdScopeTypeDef(TypedDict):
    Region: str
    ResourceIds: Sequence[str]


class AzureSubscriptionScopeOutputTypeDef(TypedDict):
    All: NotRequired[dict[str, Any]]
    Ids: NotRequired[list[str]]


class TagFilterOutputTypeDef(TypedDict):
    Key: str
    Values: list[str]


class AzureSubscriptionScopeTypeDef(TypedDict):
    All: NotRequired[Mapping[str, Any]]
    Ids: NotRequired[Sequence[str]]


class TagFilterTypeDef(TypedDict):
    Key: str
    Values: Sequence[str]


class AzureTelemetrySourceConfigurationInputTypeDef(TypedDict):
    AwsConfigConnectorArn: str


class AzureTelemetrySourceConfigurationOutputTypeDef(TypedDict):
    AwsConfigConnectorArn: NotRequired[str]
    ServiceLinkedRecorderArn: NotRequired[str]


class SourceLogsConfigurationTypeDef(TypedDict):
    EncryptedLogGroupStrategy: EncryptedLogGroupStrategyType
    LogGroupSelectionCriteria: NotRequired[str]
    DataSourceSelectionCriteria: NotRequired[str]
    CentralizeWithDataProtection: NotRequired[CentralizeWithDataProtectionType]


class SourceMetricsConfigurationTypeDef(TypedDict):
    MetricsSelectionCriteria: NotRequired[str]


class SourceProfilesConfigurationTypeDef(TypedDict):
    ProfilesSelectionCriteria: NotRequired[str]


class CentralizationRuleSummaryTypeDef(TypedDict):
    RuleName: NotRequired[str]
    RuleArn: NotRequired[str]
    CreatorAccountId: NotRequired[str]
    CreatedTimeStamp: NotRequired[int]
    CreatedRegion: NotRequired[str]
    LastUpdateTimeStamp: NotRequired[int]
    RuleHealth: NotRequired[RuleHealthType]
    FailureReason: NotRequired[CentralizationFailureReasonType]
    TagPropagationStatus: NotRequired[TagPropagationStatusType]
    TagPropagationFailureReason: NotRequired[TagPropagationFailureReasonType]
    ContextGraphStatus: NotRequired[ContextGraphStatusType]
    DestinationAccountId: NotRequired[str]
    DestinationRegion: NotRequired[str]


class LabelNameConditionTypeDef(TypedDict):
    LabelName: NotRequired[str]


DataSourceTypeDef = TypedDict(
    "DataSourceTypeDef",
    {
        "Name": NotRequired[str],
        "Type": NotRequired[str],
    },
)
SourceTypeDef = TypedDict(
    "SourceTypeDef",
    {
        "Type": NotRequired[str],
    },
)


class ConnectorSummaryTypeDef(TypedDict):
    Arn: str
    Provider: Literal["AZURE"]
    Name: NotRequired[str]
    CreatedTimeStamp: NotRequired[int]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class CreateDatasetIntegrationInputTypeDef(TypedDict):
    RoleArn: str
    Tags: NotRequired[Mapping[str, str]]


class EncryptionTypeDef(TypedDict):
    SseAlgorithm: SSEAlgorithmType
    KmsKeyArn: NotRequired[str]


class TelemetryPipelineConfigurationTypeDef(TypedDict):
    Body: str


class DatasetIntegrationSummaryTypeDef(TypedDict):
    Arn: str
    RoleArn: NotRequired[str]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


class DeleteCentralizationRuleForOrganizationInputTypeDef(TypedDict):
    RuleIdentifier: str


class DeleteConnectorInputTypeDef(TypedDict):
    ConnectorIdentifier: str


class DeleteDatasetIntegrationInputTypeDef(TypedDict):
    Arn: str


class DeleteS3TableIntegrationInputTypeDef(TypedDict):
    Arn: str


class DeleteTelemetryPipelineInputTypeDef(TypedDict):
    PipelineIdentifier: str


class DeleteTelemetryRuleForOrganizationInputTypeDef(TypedDict):
    RuleIdentifier: str


class DeleteTelemetryRuleInputTypeDef(TypedDict):
    RuleIdentifier: str


class LogGroupNameConfigurationTypeDef(TypedDict):
    LogGroupNamePattern: str


class LogsBackupConfigurationTypeDef(TypedDict):
    Region: str
    KmsKeyArn: NotRequired[str]


class LogsEncryptionConfigurationTypeDef(TypedDict):
    EncryptionStrategy: EncryptionStrategyType
    KmsKeyArn: NotRequired[str]
    EncryptionConflictResolutionStrategy: NotRequired[EncryptionConflictResolutionStrategyType]
    EncryptionScope: NotRequired[EncryptionScopeType]


class TagPropagationConfigurationTypeDef(TypedDict):
    DestinationRoleArn: str
    TagConflictResolutionStrategy: NotRequired[TagConflictResolutionStrategyType]


class MetricsBackupConfigurationTypeDef(TypedDict):
    Region: str


class ProfilesBackupConfigurationTypeDef(TypedDict):
    Region: str


class ELBLoadBalancerLoggingParametersTypeDef(TypedDict):
    OutputFormat: NotRequired[OutputFormatType]
    FieldDelimiter: NotRequired[str]


class SingleHeaderTypeDef(TypedDict):
    Name: NotRequired[str]


class GetCentralizationRuleForOrganizationInputTypeDef(TypedDict):
    RuleIdentifier: str


class GetConnectorInputTypeDef(TypedDict):
    ConnectorIdentifier: str


class GetConnectorTelemetryManifestInputTypeDef(TypedDict):
    ConnectorIdentifier: str


class GetConnectorTelemetrySetupInputTypeDef(TypedDict):
    ConnectorIdentifier: str
    Format: NotRequired[Literal["BICEP"]]


class SetupArtifactTypeDef(TypedDict):
    FileName: str
    Content: str
    Format: Literal["BICEP"]
    ContentType: NotRequired[str]


class GetDatasetIntegrationInputTypeDef(TypedDict):
    Arn: str


class GetS3TableIntegrationInputTypeDef(TypedDict):
    Arn: str


class RegionStatusTypeDef(TypedDict):
    Region: NotRequired[str]
    Status: NotRequired[str]
    FailureReason: NotRequired[str]
    RuleArn: NotRequired[str]


class GetTelemetryPipelineInputTypeDef(TypedDict):
    PipelineIdentifier: str


class GetTelemetryRuleForOrganizationInputTypeDef(TypedDict):
    RuleIdentifier: str


class GetTelemetryRuleInputTypeDef(TypedDict):
    RuleIdentifier: str


class GetThirdPartyTelemetryEnrichmentInputTypeDef(TypedDict):
    TelemetryEnrichmentIdentifier: str


class IntegrationSummaryTypeDef(TypedDict):
    Arn: NotRequired[str]
    Status: NotRequired[IntegrationStatusType]


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListCentralizationRulesForOrganizationInputTypeDef(TypedDict):
    RuleNamePrefix: NotRequired[str]
    AllRegions: NotRequired[bool]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListConnectorsInputTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListDatasetIntegrationsInputTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListResourceTelemetryForOrganizationInputTypeDef(TypedDict):
    AccountIdentifiers: NotRequired[Sequence[str]]
    ResourceIdentifierPrefix: NotRequired[str]
    ResourceTypes: NotRequired[Sequence[ResourceTypeType]]
    TelemetryConfigurationState: NotRequired[Mapping[TelemetryTypeType, TelemetryStateType]]
    ResourceTags: NotRequired[Mapping[str, str]]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class TelemetryConfigurationTypeDef(TypedDict):
    AccountIdentifier: NotRequired[str]
    TelemetryConfigurationState: NotRequired[dict[TelemetryTypeType, TelemetryStateType]]
    ResourceType: NotRequired[ResourceTypeType]
    ResourceIdentifier: NotRequired[str]
    ResourceTags: NotRequired[dict[str, str]]
    LastUpdateTimeStamp: NotRequired[int]
    TelemetrySourceType: NotRequired[TelemetrySourceTypeType]


class ListResourceTelemetryInputTypeDef(TypedDict):
    ResourceIdentifierPrefix: NotRequired[str]
    ResourceTypes: NotRequired[Sequence[ResourceTypeType]]
    TelemetryConfigurationState: NotRequired[Mapping[TelemetryTypeType, TelemetryStateType]]
    ResourceTags: NotRequired[Mapping[str, str]]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListS3TableIntegrationsInputTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListTagsForResourceInputTypeDef(TypedDict):
    ResourceARN: str


class ListTelemetryPipelinesInputTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListTelemetryRulesForOrganizationInputTypeDef(TypedDict):
    RuleNamePrefix: NotRequired[str]
    SourceAccountIds: NotRequired[Sequence[str]]
    SourceOrganizationUnitIds: NotRequired[Sequence[str]]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class TelemetryRuleSummaryTypeDef(TypedDict):
    RuleName: NotRequired[str]
    RuleArn: NotRequired[str]
    CreatedTimeStamp: NotRequired[int]
    LastUpdateTimeStamp: NotRequired[int]
    ResourceType: NotRequired[ResourceTypeType]
    TelemetryType: NotRequired[TelemetryTypeType]
    TelemetrySourceTypes: NotRequired[list[TelemetrySourceTypeType]]


class ListTelemetryRulesInputTypeDef(TypedDict):
    RuleNamePrefix: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListThirdPartyTelemetryEnrichmentsInputTypeDef(TypedDict):
    Status: NotRequired[ThirdPartyTelemetryEnrichmentStatusType]
    TelemetrySource: NotRequired[Literal["Azure"]]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ThirdPartyTelemetryEnrichmentSummaryTypeDef(TypedDict):
    Name: NotRequired[str]
    TelemetrySource: NotRequired[Literal["Azure"]]
    Status: NotRequired[ThirdPartyTelemetryEnrichmentStatusType]


class LogDeliveryParametersOutputTypeDef(TypedDict):
    LogTypes: NotRequired[list[LogTypeType]]


class LogDeliveryParametersTypeDef(TypedDict):
    LogTypes: NotRequired[Sequence[LogTypeType]]


class MskMonitoringParametersTypeDef(TypedDict):
    EnhancedMonitoring: NotRequired[MskEnhancedMonitoringLevelType]


class PipelineOutputErrorTypeDef(TypedDict):
    Message: NotRequired[str]


RecordTypeDef = TypedDict(
    "RecordTypeDef",
    {
        "Data": NotRequired[str],
        "Type": NotRequired[RecordFormatType],
    },
)


class SourceProgressTypeDef(TypedDict):
    Active: NotRequired[int]
    Total: NotRequired[int]


class StartTelemetryEvaluationForOrganizationInputTypeDef(TypedDict):
    Regions: NotRequired[Sequence[str]]
    AllRegions: NotRequired[bool]


class StartTelemetryEvaluationInputTypeDef(TypedDict):
    Regions: NotRequired[Sequence[str]]
    AllRegions: NotRequired[bool]


class StartTelemetryPipelineRefreshInputTypeDef(TypedDict):
    PipelineIdentifier: str


class StopThirdPartyTelemetryEnrichmentInputTypeDef(TypedDict):
    TelemetryEnrichmentIdentifier: str


class TagResourceInputTypeDef(TypedDict):
    ResourceARN: str
    Tags: Mapping[str, str]


class TelemetryPipelineStatusReasonTypeDef(TypedDict):
    Description: NotRequired[str]


class UntagResourceInputTypeDef(TypedDict):
    ResourceARN: str
    TagKeys: Sequence[str]


class UpdateDatasetIntegrationInputTypeDef(TypedDict):
    Arn: str
    RoleArn: str


class VPCFlowLogTagFieldSpecificationOutputTypeDef(TypedDict):
    ResourceType: VPCFlowLogTagFieldResourceTypeType
    TagKeys: list[str]


class VPCFlowLogTagFieldSpecificationTypeDef(TypedDict):
    ResourceType: VPCFlowLogTagFieldResourceTypeType
    TagKeys: Sequence[str]


class ValidationErrorTypeDef(TypedDict):
    Message: NotRequired[str]
    Reason: NotRequired[str]
    FieldMap: NotRequired[dict[str, str]]


class AdvancedEventSelectorOutputTypeDef(TypedDict):
    FieldSelectors: list[AdvancedFieldSelectorOutputTypeDef]
    Name: NotRequired[str]


class AdvancedEventSelectorTypeDef(TypedDict):
    FieldSelectors: Sequence[AdvancedFieldSelectorTypeDef]
    Name: NotRequired[str]


class ConnectorConfigurationTypeDef(TypedDict):
    Azure: NotRequired[AzureConnectorConfigurationTypeDef]


class AzureConnectorQueryResultsTypeDef(TypedDict):
    ManagementGroups: NotRequired[list[AzureManagementGroupSummaryTypeDef]]
    Subscriptions: NotRequired[list[AzureSubscriptionSummaryTypeDef]]
    ResourceTypes: NotRequired[list[str]]
    Regions: NotRequired[list[str]]
    ResourceIds: NotRequired[list[AzureResourceIdentifierSummaryTypeDef]]
    EventHubs: NotRequired[list[AzureEventHubSummaryTypeDef]]


class AzureCustomerManagedFlowLogsOutputTypeDef(TypedDict):
    StorageAccounts: list[AzureFlowLogStorageAccountScopeOutputTypeDef]


class AzureCustomerManagedFlowLogsTypeDef(TypedDict):
    StorageAccounts: Sequence[AzureFlowLogStorageAccountScopeTypeDef]


class AzureEventHubsQueryTypeDef(TypedDict):
    Scope: NotRequired[AzureQueryScopeTypeDef]
    NamespaceName: NotRequired[str]
    Region: NotRequired[str]


class AzureRegionsQueryTypeDef(TypedDict):
    Scope: NotRequired[AzureQueryScopeTypeDef]


class AzureResourceTypesQueryTypeDef(TypedDict):
    Scope: NotRequired[AzureQueryScopeTypeDef]


class AzureScopeOutputTypeDef(TypedDict):
    Subscriptions: NotRequired[AzureSubscriptionScopeOutputTypeDef]
    Regions: NotRequired[list[str]]
    ResourceTypes: NotRequired[list[str]]
    TagFilters: NotRequired[list[TagFilterOutputTypeDef]]
    Resources: NotRequired[list[AzureResourceIdScopeOutputTypeDef]]


class AzureScopeTypeDef(TypedDict):
    Subscriptions: NotRequired[AzureSubscriptionScopeTypeDef]
    Regions: NotRequired[Sequence[str]]
    ResourceTypes: NotRequired[Sequence[str]]
    TagFilters: NotRequired[Sequence[TagFilterTypeDef]]
    Resources: NotRequired[Sequence[AzureResourceIdScopeTypeDef]]


TagFilterUnionTypeDef = Union[TagFilterTypeDef, TagFilterOutputTypeDef]


class TelemetrySourceConfigurationInputTypeDef(TypedDict):
    Azure: NotRequired[AzureTelemetrySourceConfigurationInputTypeDef]


class TelemetrySourceConfigurationOutputTypeDef(TypedDict):
    Azure: NotRequired[AzureTelemetrySourceConfigurationOutputTypeDef]


class CentralizationRuleSourceOutputTypeDef(TypedDict):
    Regions: list[str]
    Scope: NotRequired[str]
    SourceLogsConfiguration: NotRequired[SourceLogsConfigurationTypeDef]
    SourceMetricsConfiguration: NotRequired[SourceMetricsConfigurationTypeDef]
    SourceProfilesConfiguration: NotRequired[SourceProfilesConfigurationTypeDef]
    SourceContextGraphConfiguration: NotRequired[dict[str, Any]]


class CentralizationRuleSourceTypeDef(TypedDict):
    Regions: Sequence[str]
    Scope: NotRequired[str]
    SourceLogsConfiguration: NotRequired[SourceLogsConfigurationTypeDef]
    SourceMetricsConfiguration: NotRequired[SourceMetricsConfigurationTypeDef]
    SourceProfilesConfiguration: NotRequired[SourceProfilesConfigurationTypeDef]
    SourceContextGraphConfiguration: NotRequired[Mapping[str, Any]]


class ConditionTypeDef(TypedDict):
    ActionCondition: NotRequired[ActionConditionTypeDef]
    LabelNameCondition: NotRequired[LabelNameConditionTypeDef]


class ConfigurationSummaryTypeDef(TypedDict):
    Sources: NotRequired[list[SourceTypeDef]]
    DataSources: NotRequired[list[DataSourceTypeDef]]
    Processors: NotRequired[list[str]]
    ProcessorCount: NotRequired[int]
    Sinks: NotRequired[list[str]]


class CreateCentralizationRuleForOrganizationOutputTypeDef(TypedDict):
    RuleArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateDatasetIntegrationOutputTypeDef(TypedDict):
    Arn: str
    RoleArn: str
    CreatedAt: datetime
    UpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class CreateS3TableIntegrationOutputTypeDef(TypedDict):
    Arn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateTelemetryPipelineOutputTypeDef(TypedDict):
    Arn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateTelemetryRuleForOrganizationOutputTypeDef(TypedDict):
    RuleArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateTelemetryRuleOutputTypeDef(TypedDict):
    RuleArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class EmptyResponseMetadataTypeDef(TypedDict):
    ResponseMetadata: ResponseMetadataTypeDef


class GetDatasetIntegrationOutputTypeDef(TypedDict):
    Arn: str
    RoleArn: str
    CreatedAt: datetime
    UpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetTelemetryEnrichmentStatusOutputTypeDef(TypedDict):
    Status: TelemetryEnrichmentStatusType
    AwsResourceExplorerManagedViewArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class ListCentralizationRulesForOrganizationOutputTypeDef(TypedDict):
    CentralizationRuleSummaries: list[CentralizationRuleSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListConnectorsOutputTypeDef(TypedDict):
    ConnectorSummaries: list[ConnectorSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListTagsForResourceOutputTypeDef(TypedDict):
    Tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class PutConnectorTelemetryManifestOutputTypeDef(TypedDict):
    Version: int
    ResponseMetadata: ResponseMetadataTypeDef


class StartTelemetryEnrichmentOutputTypeDef(TypedDict):
    Status: TelemetryEnrichmentStatusType
    AwsResourceExplorerManagedViewArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class StopTelemetryEnrichmentOutputTypeDef(TypedDict):
    Status: TelemetryEnrichmentStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class StopThirdPartyTelemetryEnrichmentOutputTypeDef(TypedDict):
    Name: str
    TelemetrySource: Literal["Azure"]
    Status: ThirdPartyTelemetryEnrichmentStatusType
    StatusReason: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateCentralizationRuleForOrganizationOutputTypeDef(TypedDict):
    RuleArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateDatasetIntegrationOutputTypeDef(TypedDict):
    Arn: str
    RoleArn: str
    CreatedAt: datetime
    UpdatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateTelemetryRuleForOrganizationOutputTypeDef(TypedDict):
    RuleArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateTelemetryRuleOutputTypeDef(TypedDict):
    RuleArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateS3TableIntegrationInputTypeDef(TypedDict):
    Encryption: EncryptionTypeDef
    RoleArn: str
    Tags: NotRequired[Mapping[str, str]]


class GetS3TableIntegrationOutputTypeDef(TypedDict):
    Arn: str
    RoleArn: str
    Status: IntegrationStatusType
    Encryption: EncryptionTypeDef
    DestinationTableBucketArn: str
    CreatedTimeStamp: int
    ResponseMetadata: ResponseMetadataTypeDef


class CreateTelemetryPipelineInputTypeDef(TypedDict):
    Name: str
    Configuration: TelemetryPipelineConfigurationTypeDef
    Tags: NotRequired[Mapping[str, str]]


class UpdateTelemetryPipelineInputTypeDef(TypedDict):
    PipelineIdentifier: str
    Configuration: TelemetryPipelineConfigurationTypeDef


class ValidateTelemetryPipelineConfigurationInputTypeDef(TypedDict):
    Configuration: TelemetryPipelineConfigurationTypeDef


class ListDatasetIntegrationsOutputTypeDef(TypedDict):
    DatasetIntegrationSummaries: list[DatasetIntegrationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DestinationLogsConfigurationTypeDef(TypedDict):
    LogsEncryptionConfiguration: NotRequired[LogsEncryptionConfigurationTypeDef]
    BackupConfiguration: NotRequired[LogsBackupConfigurationTypeDef]
    LogGroupNameConfiguration: NotRequired[LogGroupNameConfigurationTypeDef]
    TagPropagationConfiguration: NotRequired[TagPropagationConfigurationTypeDef]
    LogGroupDeletionProtection: NotRequired[Literal["ENABLED"]]


class DestinationMetricsConfigurationTypeDef(TypedDict):
    BackupConfiguration: NotRequired[MetricsBackupConfigurationTypeDef]


class DestinationProfilesConfigurationTypeDef(TypedDict):
    BackupConfiguration: NotRequired[ProfilesBackupConfigurationTypeDef]


class FieldToMatchTypeDef(TypedDict):
    SingleHeader: NotRequired[SingleHeaderTypeDef]
    UriPath: NotRequired[str]
    QueryString: NotRequired[str]
    Method: NotRequired[str]


class GetConnectorTelemetrySetupOutputTypeDef(TypedDict):
    Artifacts: list[SetupArtifactTypeDef]
    RequiredPermissionsToApply: list[str]
    Format: Literal["BICEP"]
    Provider: Literal["AZURE"]
    ManifestVersion: int
    ResponseMetadata: ResponseMetadataTypeDef


class GetTelemetryEvaluationStatusForOrganizationOutputTypeDef(TypedDict):
    Status: StatusType
    FailureReason: str
    HomeRegion: str
    RegionStatuses: list[RegionStatusTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GetTelemetryEvaluationStatusOutputTypeDef(TypedDict):
    Status: StatusType
    FailureReason: str
    HomeRegion: str
    RegionStatuses: list[RegionStatusTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ListS3TableIntegrationsOutputTypeDef(TypedDict):
    IntegrationSummaries: list[IntegrationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListCentralizationRulesForOrganizationInputPaginateTypeDef(TypedDict):
    RuleNamePrefix: NotRequired[str]
    AllRegions: NotRequired[bool]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListConnectorsInputPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDatasetIntegrationsInputPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListResourceTelemetryForOrganizationInputPaginateTypeDef(TypedDict):
    AccountIdentifiers: NotRequired[Sequence[str]]
    ResourceIdentifierPrefix: NotRequired[str]
    ResourceTypes: NotRequired[Sequence[ResourceTypeType]]
    TelemetryConfigurationState: NotRequired[Mapping[TelemetryTypeType, TelemetryStateType]]
    ResourceTags: NotRequired[Mapping[str, str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListResourceTelemetryInputPaginateTypeDef(TypedDict):
    ResourceIdentifierPrefix: NotRequired[str]
    ResourceTypes: NotRequired[Sequence[ResourceTypeType]]
    TelemetryConfigurationState: NotRequired[Mapping[TelemetryTypeType, TelemetryStateType]]
    ResourceTags: NotRequired[Mapping[str, str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListS3TableIntegrationsInputPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTelemetryPipelinesInputPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTelemetryRulesForOrganizationInputPaginateTypeDef(TypedDict):
    RuleNamePrefix: NotRequired[str]
    SourceAccountIds: NotRequired[Sequence[str]]
    SourceOrganizationUnitIds: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTelemetryRulesInputPaginateTypeDef(TypedDict):
    RuleNamePrefix: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListThirdPartyTelemetryEnrichmentsInputPaginateTypeDef(TypedDict):
    Status: NotRequired[ThirdPartyTelemetryEnrichmentStatusType]
    TelemetrySource: NotRequired[Literal["Azure"]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListResourceTelemetryForOrganizationOutputTypeDef(TypedDict):
    TelemetryConfigurations: list[TelemetryConfigurationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListResourceTelemetryOutputTypeDef(TypedDict):
    TelemetryConfigurations: list[TelemetryConfigurationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListTelemetryRulesForOrganizationOutputTypeDef(TypedDict):
    TelemetryRuleSummaries: list[TelemetryRuleSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListTelemetryRulesOutputTypeDef(TypedDict):
    TelemetryRuleSummaries: list[TelemetryRuleSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListThirdPartyTelemetryEnrichmentsOutputTypeDef(TypedDict):
    TelemetryEnrichments: list[ThirdPartyTelemetryEnrichmentSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class PipelineOutputTypeDef(TypedDict):
    Record: NotRequired[RecordTypeDef]
    Error: NotRequired[PipelineOutputErrorTypeDef]


class TestTelemetryPipelineInputTypeDef(TypedDict):
    Records: Sequence[RecordTypeDef]
    Configuration: TelemetryPipelineConfigurationTypeDef
    SignalType: NotRequired[SignalTypeType]


class VPCFlowLogParametersOutputTypeDef(TypedDict):
    LogFormat: NotRequired[str]
    TrafficType: NotRequired[str]
    MaxAggregationInterval: NotRequired[int]
    TagFieldSpecifications: NotRequired[list[VPCFlowLogTagFieldSpecificationOutputTypeDef]]


class VPCFlowLogParametersTypeDef(TypedDict):
    LogFormat: NotRequired[str]
    TrafficType: NotRequired[str]
    MaxAggregationInterval: NotRequired[int]
    TagFieldSpecifications: NotRequired[Sequence[VPCFlowLogTagFieldSpecificationTypeDef]]


class ValidateTelemetryPipelineConfigurationOutputTypeDef(TypedDict):
    Errors: list[ValidationErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class CloudtrailParametersOutputTypeDef(TypedDict):
    AdvancedEventSelectors: list[AdvancedEventSelectorOutputTypeDef]


class CloudtrailParametersTypeDef(TypedDict):
    AdvancedEventSelectors: Sequence[AdvancedEventSelectorTypeDef]


class ConnectorTypeDef(TypedDict):
    Arn: str
    Provider: Literal["AZURE"]
    ConnectorConfiguration: ConnectorConfigurationTypeDef
    RoleArn: str
    Name: NotRequired[str]
    CreatedTimeStamp: NotRequired[int]


class CreateConnectorInputTypeDef(TypedDict):
    ConnectorConfiguration: ConnectorConfigurationTypeDef
    RoleArn: str
    Name: str
    Tags: NotRequired[Mapping[str, str]]
    ClientToken: NotRequired[str]


class ConnectorQueryResultsTypeDef(TypedDict):
    Azure: NotRequired[AzureConnectorQueryResultsTypeDef]


class AzureFlowLogsInfrastructureOutputTypeDef(TypedDict):
    CustomerManaged: NotRequired[AzureCustomerManagedFlowLogsOutputTypeDef]
    AwsManaged: NotRequired[AzureAwsManagedFlowLogsTypeDef]


class AzureFlowLogsInfrastructureTypeDef(TypedDict):
    CustomerManaged: NotRequired[AzureCustomerManagedFlowLogsTypeDef]
    AwsManaged: NotRequired[AzureAwsManagedFlowLogsTypeDef]


class AzureScopeItemOutputTypeDef(TypedDict):
    TelemetryTypes: list[AzureTelemetryTypeType]
    Scope: AzureScopeOutputTypeDef


class AzureScopeItemTypeDef(TypedDict):
    TelemetryTypes: Sequence[AzureTelemetryTypeType]
    Scope: AzureScopeTypeDef


class AzureResourceIdsQueryTypeDef(TypedDict):
    Scope: NotRequired[AzureQueryScopeTypeDef]
    ResourceType: NotRequired[str]
    Region: NotRequired[str]
    TagFilters: NotRequired[Sequence[TagFilterUnionTypeDef]]


class StartThirdPartyTelemetryEnrichmentInputTypeDef(TypedDict):
    Name: str
    TelemetrySourceConfiguration: TelemetrySourceConfigurationInputTypeDef
    Tags: NotRequired[Mapping[str, str]]


class GetThirdPartyTelemetryEnrichmentOutputTypeDef(TypedDict):
    Arn: str
    Name: str
    Status: ThirdPartyTelemetryEnrichmentStatusType
    StatusReason: str
    TelemetrySourceConfiguration: TelemetrySourceConfigurationOutputTypeDef
    Tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class StartThirdPartyTelemetryEnrichmentOutputTypeDef(TypedDict):
    Arn: str
    Name: str
    Status: ThirdPartyTelemetryEnrichmentStatusType
    StatusReason: str
    TelemetrySourceConfiguration: TelemetrySourceConfigurationOutputTypeDef
    Tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class FilterOutputTypeDef(TypedDict):
    Behavior: NotRequired[FilterBehaviorType]
    Requirement: NotRequired[FilterRequirementType]
    Conditions: NotRequired[list[ConditionTypeDef]]


class FilterTypeDef(TypedDict):
    Behavior: NotRequired[FilterBehaviorType]
    Requirement: NotRequired[FilterRequirementType]
    Conditions: NotRequired[Sequence[ConditionTypeDef]]


class TelemetryPipelineSummaryTypeDef(TypedDict):
    CreatedTimeStamp: NotRequired[int]
    LastUpdateTimeStamp: NotRequired[int]
    Arn: NotRequired[str]
    Name: NotRequired[str]
    Status: NotRequired[TelemetryPipelineStatusType]
    Tags: NotRequired[dict[str, str]]
    ConfigurationSummary: NotRequired[ConfigurationSummaryTypeDef]


class TelemetryPipelineTypeDef(TypedDict):
    CreatedTimeStamp: NotRequired[int]
    LastUpdateTimeStamp: NotRequired[int]
    Arn: NotRequired[str]
    Name: NotRequired[str]
    Configuration: NotRequired[TelemetryPipelineConfigurationTypeDef]
    Status: NotRequired[TelemetryPipelineStatusType]
    StatusReason: NotRequired[TelemetryPipelineStatusReasonTypeDef]
    Tags: NotRequired[dict[str, str]]
    LastRefreshTimeStamp: NotRequired[int]
    SourceProgress: NotRequired[SourceProgressTypeDef]
    ConfigurationSummary: NotRequired[ConfigurationSummaryTypeDef]


class CentralizationRuleDestinationTypeDef(TypedDict):
    Region: str
    Account: NotRequired[str]
    DestinationLogsConfiguration: NotRequired[DestinationLogsConfigurationTypeDef]
    DestinationMetricsConfiguration: NotRequired[DestinationMetricsConfigurationTypeDef]
    DestinationProfilesConfiguration: NotRequired[DestinationProfilesConfigurationTypeDef]


class TestTelemetryPipelineOutputTypeDef(TypedDict):
    Results: list[PipelineOutputTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class CreateConnectorOutputTypeDef(TypedDict):
    Connector: ConnectorTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetConnectorOutputTypeDef(TypedDict):
    Connector: ConnectorTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListResourcesByConnectorOutputTypeDef(TypedDict):
    Results: ConnectorQueryResultsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AzureInfrastructureOutputTypeDef(TypedDict):
    SubscriptionId: NotRequired[str]
    EventHubs: NotRequired[list[AzureEventHubConfigurationTypeDef]]
    FlowLogs: NotRequired[AzureFlowLogsInfrastructureOutputTypeDef]


class AzureInfrastructureTypeDef(TypedDict):
    SubscriptionId: NotRequired[str]
    EventHubs: NotRequired[Sequence[AzureEventHubConfigurationTypeDef]]
    FlowLogs: NotRequired[AzureFlowLogsInfrastructureTypeDef]


class TelemetryManifestSourceOutputTypeDef(TypedDict):
    Azure: NotRequired[list[AzureScopeItemOutputTypeDef]]


class TelemetryManifestSourceTypeDef(TypedDict):
    Azure: NotRequired[Sequence[AzureScopeItemTypeDef]]


class AzureConnectorQueryTypeDef(TypedDict):
    ManagementGroups: NotRequired[AzureManagementGroupsQueryTypeDef]
    Subscriptions: NotRequired[AzureSubscriptionsQueryTypeDef]
    ResourceTypes: NotRequired[AzureResourceTypesQueryTypeDef]
    Regions: NotRequired[AzureRegionsQueryTypeDef]
    ResourceIds: NotRequired[AzureResourceIdsQueryTypeDef]
    EventHubs: NotRequired[AzureEventHubsQueryTypeDef]


class LoggingFilterOutputTypeDef(TypedDict):
    Filters: NotRequired[list[FilterOutputTypeDef]]
    DefaultBehavior: NotRequired[FilterBehaviorType]


class LoggingFilterTypeDef(TypedDict):
    Filters: NotRequired[Sequence[FilterTypeDef]]
    DefaultBehavior: NotRequired[FilterBehaviorType]


class ListTelemetryPipelinesOutputTypeDef(TypedDict):
    PipelineSummaries: list[TelemetryPipelineSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GetTelemetryPipelineOutputTypeDef(TypedDict):
    Pipeline: TelemetryPipelineTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CentralizationRuleOutputTypeDef(TypedDict):
    Source: CentralizationRuleSourceOutputTypeDef
    Destination: CentralizationRuleDestinationTypeDef


class CentralizationRuleTypeDef(TypedDict):
    Source: CentralizationRuleSourceTypeDef
    Destination: CentralizationRuleDestinationTypeDef


class TelemetryManifestInfrastructureOutputTypeDef(TypedDict):
    Azure: NotRequired[AzureInfrastructureOutputTypeDef]


class TelemetryManifestInfrastructureTypeDef(TypedDict):
    Azure: NotRequired[AzureInfrastructureTypeDef]


class ConnectorQueryTypeDef(TypedDict):
    Azure: NotRequired[AzureConnectorQueryTypeDef]


class WAFLoggingParametersOutputTypeDef(TypedDict):
    RedactedFields: NotRequired[list[FieldToMatchTypeDef]]
    LoggingFilter: NotRequired[LoggingFilterOutputTypeDef]
    LogType: NotRequired[Literal["WAF_LOGS"]]


class WAFLoggingParametersTypeDef(TypedDict):
    RedactedFields: NotRequired[Sequence[FieldToMatchTypeDef]]
    LoggingFilter: NotRequired[LoggingFilterTypeDef]
    LogType: NotRequired[Literal["WAF_LOGS"]]


class GetCentralizationRuleForOrganizationOutputTypeDef(TypedDict):
    RuleName: str
    RuleArn: str
    CreatorAccountId: str
    CreatedTimeStamp: int
    CreatedRegion: str
    LastUpdateTimeStamp: int
    RuleHealth: RuleHealthType
    FailureReason: CentralizationFailureReasonType
    TagPropagationStatus: TagPropagationStatusType
    TagPropagationFailureReason: TagPropagationFailureReasonType
    ContextGraphStatus: ContextGraphStatusType
    CentralizationRule: CentralizationRuleOutputTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


CentralizationRuleUnionTypeDef = Union[CentralizationRuleTypeDef, CentralizationRuleOutputTypeDef]


class TelemetryManifestOutputTypeDef(TypedDict):
    Source: TelemetryManifestSourceOutputTypeDef
    Infrastructure: NotRequired[TelemetryManifestInfrastructureOutputTypeDef]


class TelemetryManifestTypeDef(TypedDict):
    Source: TelemetryManifestSourceTypeDef
    Infrastructure: NotRequired[TelemetryManifestInfrastructureTypeDef]


class ListResourcesByConnectorInputTypeDef(TypedDict):
    ConnectorIdentifier: str
    Selector: ConnectorQueryTypeDef
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class TelemetryDestinationConfigurationOutputTypeDef(TypedDict):
    DestinationType: NotRequired[Literal["cloud-watch-logs"]]
    DestinationPattern: NotRequired[str]
    RetentionInDays: NotRequired[int]
    VPCFlowLogParameters: NotRequired[VPCFlowLogParametersOutputTypeDef]
    CloudtrailParameters: NotRequired[CloudtrailParametersOutputTypeDef]
    ELBLoadBalancerLoggingParameters: NotRequired[ELBLoadBalancerLoggingParametersTypeDef]
    WAFLoggingParameters: NotRequired[WAFLoggingParametersOutputTypeDef]
    LogDeliveryParameters: NotRequired[LogDeliveryParametersOutputTypeDef]
    MskMonitoringParameters: NotRequired[MskMonitoringParametersTypeDef]
    KmsKeyArn: NotRequired[str]


class TelemetryDestinationConfigurationTypeDef(TypedDict):
    DestinationType: NotRequired[Literal["cloud-watch-logs"]]
    DestinationPattern: NotRequired[str]
    RetentionInDays: NotRequired[int]
    VPCFlowLogParameters: NotRequired[VPCFlowLogParametersTypeDef]
    CloudtrailParameters: NotRequired[CloudtrailParametersTypeDef]
    ELBLoadBalancerLoggingParameters: NotRequired[ELBLoadBalancerLoggingParametersTypeDef]
    WAFLoggingParameters: NotRequired[WAFLoggingParametersTypeDef]
    LogDeliveryParameters: NotRequired[LogDeliveryParametersTypeDef]
    MskMonitoringParameters: NotRequired[MskMonitoringParametersTypeDef]
    KmsKeyArn: NotRequired[str]


class CreateCentralizationRuleForOrganizationInputTypeDef(TypedDict):
    RuleName: str
    Rule: CentralizationRuleUnionTypeDef
    Tags: NotRequired[Mapping[str, str]]


class UpdateCentralizationRuleForOrganizationInputTypeDef(TypedDict):
    RuleIdentifier: str
    Rule: CentralizationRuleUnionTypeDef


class GetConnectorTelemetryManifestOutputTypeDef(TypedDict):
    Manifest: TelemetryManifestOutputTypeDef
    Version: int
    LastUpdateTimeStamp: int
    ResponseMetadata: ResponseMetadataTypeDef


TelemetryManifestUnionTypeDef = Union[TelemetryManifestTypeDef, TelemetryManifestOutputTypeDef]


class TelemetryRuleOutputTypeDef(TypedDict):
    TelemetryType: TelemetryTypeType
    ResourceType: NotRequired[ResourceTypeType]
    TelemetrySourceTypes: NotRequired[list[TelemetrySourceTypeType]]
    DestinationConfiguration: NotRequired[TelemetryDestinationConfigurationOutputTypeDef]
    Scope: NotRequired[str]
    SelectionCriteria: NotRequired[str]
    AllowFieldUpdates: NotRequired[bool]
    Regions: NotRequired[list[str]]
    AllRegions: NotRequired[bool]


class TelemetryRuleTypeDef(TypedDict):
    TelemetryType: TelemetryTypeType
    ResourceType: NotRequired[ResourceTypeType]
    TelemetrySourceTypes: NotRequired[Sequence[TelemetrySourceTypeType]]
    DestinationConfiguration: NotRequired[TelemetryDestinationConfigurationTypeDef]
    Scope: NotRequired[str]
    SelectionCriteria: NotRequired[str]
    AllowFieldUpdates: NotRequired[bool]
    Regions: NotRequired[Sequence[str]]
    AllRegions: NotRequired[bool]


class PutConnectorTelemetryManifestInputTypeDef(TypedDict):
    ConnectorIdentifier: str
    Manifest: TelemetryManifestUnionTypeDef
    ExpectedVersion: NotRequired[int]
    ClientToken: NotRequired[str]


class GetTelemetryRuleForOrganizationOutputTypeDef(TypedDict):
    RuleName: str
    RuleArn: str
    CreatedTimeStamp: int
    LastUpdateTimeStamp: int
    TelemetryRule: TelemetryRuleOutputTypeDef
    HomeRegion: str
    IsReplicated: bool
    RegionStatuses: list[RegionStatusTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GetTelemetryRuleOutputTypeDef(TypedDict):
    RuleName: str
    RuleArn: str
    CreatedTimeStamp: int
    LastUpdateTimeStamp: int
    TelemetryRule: TelemetryRuleOutputTypeDef
    HomeRegion: str
    IsReplicated: bool
    RegionStatuses: list[RegionStatusTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


TelemetryRuleUnionTypeDef = Union[TelemetryRuleTypeDef, TelemetryRuleOutputTypeDef]


class CreateTelemetryRuleForOrganizationInputTypeDef(TypedDict):
    RuleName: str
    Rule: TelemetryRuleUnionTypeDef
    Tags: NotRequired[Mapping[str, str]]


class CreateTelemetryRuleInputTypeDef(TypedDict):
    RuleName: str
    Rule: TelemetryRuleUnionTypeDef
    Tags: NotRequired[Mapping[str, str]]


class UpdateTelemetryRuleForOrganizationInputTypeDef(TypedDict):
    RuleIdentifier: str
    Rule: TelemetryRuleUnionTypeDef


class UpdateTelemetryRuleInputTypeDef(TypedDict):
    RuleIdentifier: str
    Rule: TelemetryRuleUnionTypeDef
