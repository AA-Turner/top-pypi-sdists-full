"""
Type annotations for inspector2 service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_inspector2/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_inspector2.type_defs import SeverityCountsTypeDef

    data: SeverityCountsTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import IO, Any, Union

from aiobotocore.response import StreamingBody

from .literals import (
    AccountSortByType,
    AggregationFindingTypeType,
    AggregationResourceTypeType,
    AggregationTypeType,
    AmiConfigurationStatusType,
    AmiScanDurationType,
    AmiScanModeType,
    AmiSortByType,
    ArchitectureType,
    AssociationResultStatusCodeType,
    AwsEcrContainerSortByType,
    CisFindingStatusType,
    CisReportFormatType,
    CisReportStatusType,
    CisResultStatusType,
    CisRuleStatusType,
    CisScanConfigurationsSortByType,
    CisScanResultDetailsSortByType,
    CisScanResultsAggregatedByChecksSortByType,
    CisScanResultsAggregatedByTargetResourceSortByType,
    CisScanStatusType,
    CisSecurityLevelType,
    CisSortOrderType,
    CisStringComparisonType,
    CisTargetStatusReasonType,
    CisTargetStatusType,
    CloudProviderType,
    CodeRepositoryProviderTypeType,
    CodeRepositorySortByType,
    CodeScanStatusType,
    CodeSnippetErrorCodeType,
    ConfigurationLevelType,
    ConnectorCloudProviderType,
    ConnectorHealthStatusType,
    ConnectorTypeType,
    ContainerImagePullDateRescanDurationType,
    ContainerImageRescanDurationType,
    ContainerImageSortByType,
    ContinuousIntegrationScanEventType,
    CoverageResourceTypeType,
    CoverageStringComparisonType,
    DayType,
    DelegatedAdminStatusType,
    Ec2DeepInspectionStatusType,
    Ec2InstanceSortByType,
    Ec2PlatformType,
    Ec2ScanModeStatusType,
    Ec2ScanModeType,
    EcrPullDateRescanDurationType,
    EcrPullDateRescanModeType,
    EcrRescanDurationStatusType,
    EcrRescanDurationType,
    EcrScanFrequencyType,
    EnablementStatusType,
    ErrorCodeType,
    ExploitAvailableType,
    ExternalReportStatusType,
    FilterActionType,
    FindingDetailsErrorCodeType,
    FindingStatusType,
    FindingTypeSortByType,
    FindingTypeType,
    FixAvailableType,
    FreeTrialInfoErrorCodeType,
    FreeTrialStatusType,
    FreeTrialTypeType,
    GroupKeyType,
    ImageLayerSortByType,
    IntegrationStatusType,
    IntegrationTypeType,
    LambdaFunctionSortByType,
    LambdaLayerSortByType,
    ListCisScansDetailLevelType,
    ListCisScansSortByType,
    MachineImagePlatformType,
    NetworkProtocolType,
    OnDemandScanStatusReasonType,
    OnDemandScanStatusType,
    OperationType,
    PackageManagerType,
    PackageSortByType,
    PackageTypeType,
    PeriodicScanFrequencyType,
    ProviderType,
    PurlQualifierKeyType,
    RelationshipStatusType,
    ReportFormatType,
    ReportingErrorCodeType,
    RepositorySortByType,
    ResourceScanTypeType,
    ResourceStringComparisonType,
    ResourceTypeType,
    RuleSetCategoryType,
    RuntimeReachabilityComparisonType,
    RuntimeReachabilityReasonType,
    RuntimeReachabilityType,
    RuntimeType,
    SbomReportFormatType,
    ScanModeType,
    ScanSourceType,
    ScanStatusCodeType,
    ScanStatusReasonType,
    ScanTypeType,
    ScopeStateType,
    ScopeTypeType,
    ServerlessFunctionSortByType,
    ServiceType,
    SeverityType,
    SortFieldType,
    SortOrderType,
    StatusType,
    StopCisSessionStatusType,
    StringComparisonType,
    TitleSortByType,
    UsageTypeType,
    VmInstanceSortByType,
    VmPlatformType,
    VMScannerStatusType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AccountAggregationResponseTypeDef",
    "AccountAggregationTypeDef",
    "AccountStateTypeDef",
    "AccountTypeDef",
    "AggregationRequestTypeDef",
    "AggregationResponseTypeDef",
    "AmiAggregationResponseTypeDef",
    "AmiAggregationTypeDef",
    "AmiConfigurationStateTypeDef",
    "AmiConfigurationTypeDef",
    "AmiScanModeConfigurationOutputTypeDef",
    "AmiScanModeConfigurationTypeDef",
    "AmiScanModeConfigurationUnionTypeDef",
    "AmiTagFilterTypeDef",
    "AssociateConfigurationRequestTypeDef",
    "AssociateMemberRequestTypeDef",
    "AssociateMemberResponseTypeDef",
    "AtigDataTypeDef",
    "AutoEnableTypeDef",
    "AwsConfigConnectorArnFilterTypeDef",
    "AwsEc2InstanceDetailsTypeDef",
    "AwsEcrContainerAggregationResponseTypeDef",
    "AwsEcrContainerAggregationTypeDef",
    "AwsEcrContainerImageDetailsTypeDef",
    "AwsEcsMetadataDetailsTypeDef",
    "AwsEksMetadataDetailsTypeDef",
    "AwsEksWorkloadInfoTypeDef",
    "AwsLambdaFunctionDetailsTypeDef",
    "AzureProviderDetailCreateTypeDef",
    "AzureProviderDetailUpdateTypeDef",
    "AzureScopeConfigurationInputTypeDef",
    "AzureScopeConfigurationTypeDef",
    "BatchAssociateCodeSecurityScanConfigurationRequestTypeDef",
    "BatchAssociateCodeSecurityScanConfigurationResponseTypeDef",
    "BatchDisassociateCodeSecurityScanConfigurationRequestTypeDef",
    "BatchDisassociateCodeSecurityScanConfigurationResponseTypeDef",
    "BatchGetAccountStatusRequestTypeDef",
    "BatchGetAccountStatusResponseTypeDef",
    "BatchGetCodeSnippetRequestTypeDef",
    "BatchGetCodeSnippetResponseTypeDef",
    "BatchGetFindingDetailsRequestTypeDef",
    "BatchGetFindingDetailsResponseTypeDef",
    "BatchGetFreeTrialInfoRequestTypeDef",
    "BatchGetFreeTrialInfoResponseTypeDef",
    "BatchGetMemberEc2DeepInspectionStatusRequestTypeDef",
    "BatchGetMemberEc2DeepInspectionStatusResponseTypeDef",
    "BatchUpdateMemberEc2DeepInspectionStatusRequestTypeDef",
    "BatchUpdateMemberEc2DeepInspectionStatusResponseTypeDef",
    "BlobTypeDef",
    "CancelFindingsReportRequestTypeDef",
    "CancelFindingsReportResponseTypeDef",
    "CancelSbomExportRequestTypeDef",
    "CancelSbomExportResponseTypeDef",
    "CisCheckAggregationTypeDef",
    "CisDateFilterTypeDef",
    "CisFindingStatusFilterTypeDef",
    "CisNumberFilterTypeDef",
    "CisResultStatusFilterTypeDef",
    "CisScanConfigurationTypeDef",
    "CisScanResultDetailsFilterCriteriaTypeDef",
    "CisScanResultDetailsTypeDef",
    "CisScanResultsAggregatedByChecksFilterCriteriaTypeDef",
    "CisScanResultsAggregatedByTargetResourceFilterCriteriaTypeDef",
    "CisScanStatusFilterTypeDef",
    "CisScanTypeDef",
    "CisSecurityLevelFilterTypeDef",
    "CisSessionMessageTypeDef",
    "CisStringFilterTypeDef",
    "CisTargetResourceAggregationTypeDef",
    "CisTargetStatusFilterTypeDef",
    "CisTargetStatusReasonFilterTypeDef",
    "CisTargetsTypeDef",
    "CisaDataTypeDef",
    "ClusterDetailsTypeDef",
    "ClusterForImageFilterCriteriaTypeDef",
    "ClusterInformationTypeDef",
    "ClusterMetadataTypeDef",
    "CodeFilePathTypeDef",
    "CodeLineTypeDef",
    "CodeRepositoryAggregationResponseTypeDef",
    "CodeRepositoryAggregationTypeDef",
    "CodeRepositoryDetailsTypeDef",
    "CodeRepositoryMetadataTypeDef",
    "CodeRepositoryOnDemandScanTypeDef",
    "CodeSecurityIntegrationSummaryTypeDef",
    "CodeSecurityIntegrationVpcConfigurationOutputTypeDef",
    "CodeSecurityIntegrationVpcConfigurationTypeDef",
    "CodeSecurityIntegrationVpcConfigurationUnionTypeDef",
    "CodeSecurityResourceTypeDef",
    "CodeSecurityScanConfigurationAssociationSummaryTypeDef",
    "CodeSecurityScanConfigurationOutputTypeDef",
    "CodeSecurityScanConfigurationSummaryTypeDef",
    "CodeSecurityScanConfigurationTypeDef",
    "CodeSecurityScanConfigurationUnionTypeDef",
    "CodeSnippetErrorTypeDef",
    "CodeSnippetResultTypeDef",
    "CodeVulnerabilityDetailsTypeDef",
    "ComputePlatformTypeDef",
    "ConnectorArnFilterTypeDef",
    "ConnectorContainerImageScanConfigurationTypeDef",
    "ConnectorFilterCriteriaTypeDef",
    "ConnectorHealthTypeDef",
    "ConnectorScanConfigurationItemTypeDef",
    "ConnectorScanConfigurationTypeDef",
    "ConnectorTypeDef",
    "ConnectorTypeFilterTypeDef",
    "ContainerImageAggregationResponseTypeDef",
    "ContainerImageAggregationTypeDef",
    "ContainerImageMetadataTypeDef",
    "ContainerRegistryMetadataTypeDef",
    "ContainerRepositoryMetadataTypeDef",
    "ContinuousIntegrationScanConfigurationOutputTypeDef",
    "ContinuousIntegrationScanConfigurationTypeDef",
    "CountsTypeDef",
    "CoverageDateFilterTypeDef",
    "CoverageFilterCriteriaTypeDef",
    "CoverageMapFilterTypeDef",
    "CoverageNumberFilterTypeDef",
    "CoverageStringFilterTypeDef",
    "CoveredResourceTypeDef",
    "CreateCisScanConfigurationRequestTypeDef",
    "CreateCisScanConfigurationResponseTypeDef",
    "CreateCisTargetsTypeDef",
    "CreateCodeSecurityIntegrationRequestTypeDef",
    "CreateCodeSecurityIntegrationResponseTypeDef",
    "CreateCodeSecurityScanConfigurationRequestTypeDef",
    "CreateCodeSecurityScanConfigurationResponseTypeDef",
    "CreateConnectorRequestTypeDef",
    "CreateConnectorResponseTypeDef",
    "CreateFilterRequestTypeDef",
    "CreateFilterResponseTypeDef",
    "CreateFindingsReportRequestTypeDef",
    "CreateFindingsReportResponseTypeDef",
    "CreateGitHubEnterpriseIntegrationDetailTypeDef",
    "CreateGitLabSelfManagedIntegrationDetailTypeDef",
    "CreateIntegrationDetailTypeDef",
    "CreateSbomExportRequestTypeDef",
    "CreateSbomExportResponseTypeDef",
    "Cvss2TypeDef",
    "Cvss3TypeDef",
    "Cvss4TypeDef",
    "CvssScoreAdjustmentTypeDef",
    "CvssScoreDetailsTypeDef",
    "CvssScoreTypeDef",
    "DailyScheduleTypeDef",
    "DateFilterOutputTypeDef",
    "DateFilterTypeDef",
    "DateFilterUnionTypeDef",
    "DelegatedAdminAccountTypeDef",
    "DelegatedAdminTypeDef",
    "DeleteCisScanConfigurationRequestTypeDef",
    "DeleteCisScanConfigurationResponseTypeDef",
    "DeleteCodeSecurityIntegrationRequestTypeDef",
    "DeleteCodeSecurityIntegrationResponseTypeDef",
    "DeleteCodeSecurityScanConfigurationRequestTypeDef",
    "DeleteCodeSecurityScanConfigurationResponseTypeDef",
    "DeleteConnectorRequestTypeDef",
    "DeleteFilterRequestTypeDef",
    "DeleteFilterResponseTypeDef",
    "DescribeOrganizationConfigurationResponseTypeDef",
    "DestinationTypeDef",
    "DisableDelegatedAdminAccountRequestTypeDef",
    "DisableDelegatedAdminAccountResponseTypeDef",
    "DisableRequestTypeDef",
    "DisableResponseTypeDef",
    "DisassociateConfigurationRequestTypeDef",
    "DisassociateMemberRequestTypeDef",
    "DisassociateMemberResponseTypeDef",
    "Ec2ConfigurationStateTypeDef",
    "Ec2ConfigurationTypeDef",
    "Ec2InstanceAggregationResponseTypeDef",
    "Ec2InstanceAggregationTypeDef",
    "Ec2MetadataTypeDef",
    "Ec2ScanModeStateTypeDef",
    "EcrConfigurationStateTypeDef",
    "EcrConfigurationTypeDef",
    "EcrContainerImageMetadataTypeDef",
    "EcrRepositoryMetadataTypeDef",
    "EcrRescanDurationStateTypeDef",
    "EnableDelegatedAdminAccountRequestTypeDef",
    "EnableDelegatedAdminAccountResponseTypeDef",
    "EnableRequestTypeDef",
    "EnableResponseTypeDef",
    "EpssDetailsTypeDef",
    "EpssTypeDef",
    "EvidenceTypeDef",
    "ExploitObservedTypeDef",
    "ExploitabilityDetailsTypeDef",
    "FailedAccountTypeDef",
    "FailedAssociationResultTypeDef",
    "FailedMemberAccountEc2DeepInspectionStatusStateTypeDef",
    "FilterCriteriaOutputTypeDef",
    "FilterCriteriaTypeDef",
    "FilterCriteriaUnionTypeDef",
    "FilterTypeDef",
    "FindingDetailTypeDef",
    "FindingDetailsErrorTypeDef",
    "FindingTypeAggregationResponseTypeDef",
    "FindingTypeAggregationTypeDef",
    "FindingTypeDef",
    "FreeTrialAccountInfoTypeDef",
    "FreeTrialInfoErrorTypeDef",
    "FreeTrialInfoTypeDef",
    "GcpCapabilityScopeInputTypeDef",
    "GcpCapabilityScopeTypeDef",
    "GcpProviderDetailCreateTypeDef",
    "GcpProviderDetailUpdateTypeDef",
    "GcpScopeConfigurationInputTypeDef",
    "GcpScopeConfigurationTypeDef",
    "GetCisScanReportRequestTypeDef",
    "GetCisScanReportResponseTypeDef",
    "GetCisScanResultDetailsRequestPaginateTypeDef",
    "GetCisScanResultDetailsRequestTypeDef",
    "GetCisScanResultDetailsResponseTypeDef",
    "GetClustersForImageRequestPaginateTypeDef",
    "GetClustersForImageRequestTypeDef",
    "GetClustersForImageResponseTypeDef",
    "GetCodeSecurityIntegrationRequestTypeDef",
    "GetCodeSecurityIntegrationResponseTypeDef",
    "GetCodeSecurityScanConfigurationRequestTypeDef",
    "GetCodeSecurityScanConfigurationResponseTypeDef",
    "GetCodeSecurityScanRequestTypeDef",
    "GetCodeSecurityScanResponseTypeDef",
    "GetConfigurationRequestTypeDef",
    "GetConfigurationResponseTypeDef",
    "GetDelegatedAdminAccountResponseTypeDef",
    "GetEc2DeepInspectionConfigurationResponseTypeDef",
    "GetEncryptionKeyRequestTypeDef",
    "GetEncryptionKeyResponseTypeDef",
    "GetFindingsReportStatusRequestTypeDef",
    "GetFindingsReportStatusResponseTypeDef",
    "GetMemberRequestTypeDef",
    "GetMemberResponseTypeDef",
    "GetOnDemandScanStatusRequestTypeDef",
    "GetOnDemandScanStatusResponseTypeDef",
    "GetSbomExportRequestTypeDef",
    "GetSbomExportResponseTypeDef",
    "GitHubEnterpriseServerAppRegistrationDetailTypeDef",
    "ImageLayerAggregationResponseTypeDef",
    "ImageLayerAggregationTypeDef",
    "ImageTypeDef",
    "InspectorScoreDetailsTypeDef",
    "LambdaFunctionAggregationResponseTypeDef",
    "LambdaFunctionAggregationTypeDef",
    "LambdaFunctionMetadataTypeDef",
    "LambdaLayerAggregationResponseTypeDef",
    "LambdaLayerAggregationTypeDef",
    "LambdaVpcConfigTypeDef",
    "ListAccountPermissionsRequestPaginateTypeDef",
    "ListAccountPermissionsRequestTypeDef",
    "ListAccountPermissionsResponseTypeDef",
    "ListCisScanConfigurationsFilterCriteriaTypeDef",
    "ListCisScanConfigurationsRequestPaginateTypeDef",
    "ListCisScanConfigurationsRequestTypeDef",
    "ListCisScanConfigurationsResponseTypeDef",
    "ListCisScanResultsAggregatedByChecksRequestPaginateTypeDef",
    "ListCisScanResultsAggregatedByChecksRequestTypeDef",
    "ListCisScanResultsAggregatedByChecksResponseTypeDef",
    "ListCisScanResultsAggregatedByTargetResourceRequestPaginateTypeDef",
    "ListCisScanResultsAggregatedByTargetResourceRequestTypeDef",
    "ListCisScanResultsAggregatedByTargetResourceResponseTypeDef",
    "ListCisScansFilterCriteriaTypeDef",
    "ListCisScansRequestPaginateTypeDef",
    "ListCisScansRequestTypeDef",
    "ListCisScansResponseTypeDef",
    "ListCodeSecurityIntegrationsRequestTypeDef",
    "ListCodeSecurityIntegrationsResponseTypeDef",
    "ListCodeSecurityScanConfigurationAssociationsRequestTypeDef",
    "ListCodeSecurityScanConfigurationAssociationsResponseTypeDef",
    "ListCodeSecurityScanConfigurationsRequestTypeDef",
    "ListCodeSecurityScanConfigurationsResponseTypeDef",
    "ListConnectorScanConfigurationsRequestPaginateTypeDef",
    "ListConnectorScanConfigurationsRequestTypeDef",
    "ListConnectorScanConfigurationsResponseTypeDef",
    "ListConnectorsRequestPaginateTypeDef",
    "ListConnectorsRequestTypeDef",
    "ListConnectorsRequestWaitExtraExtraTypeDef",
    "ListConnectorsRequestWaitExtraTypeDef",
    "ListConnectorsRequestWaitTypeDef",
    "ListConnectorsResponseTypeDef",
    "ListCoverageRequestPaginateTypeDef",
    "ListCoverageRequestTypeDef",
    "ListCoverageResponseTypeDef",
    "ListCoverageStatisticsRequestPaginateTypeDef",
    "ListCoverageStatisticsRequestTypeDef",
    "ListCoverageStatisticsResponseTypeDef",
    "ListDelegatedAdminAccountsRequestPaginateTypeDef",
    "ListDelegatedAdminAccountsRequestTypeDef",
    "ListDelegatedAdminAccountsResponseTypeDef",
    "ListFiltersRequestPaginateTypeDef",
    "ListFiltersRequestTypeDef",
    "ListFiltersResponseTypeDef",
    "ListFindingAggregationsRequestPaginateTypeDef",
    "ListFindingAggregationsRequestTypeDef",
    "ListFindingAggregationsResponseTypeDef",
    "ListFindingsRequestPaginateTypeDef",
    "ListFindingsRequestTypeDef",
    "ListFindingsResponseTypeDef",
    "ListMembersRequestPaginateTypeDef",
    "ListMembersRequestTypeDef",
    "ListMembersResponseTypeDef",
    "ListOnDemandScansRequestPaginateTypeDef",
    "ListOnDemandScansRequestTypeDef",
    "ListOnDemandScansResponseTypeDef",
    "ListTagsForResourceRequestTypeDef",
    "ListTagsForResourceResponseTypeDef",
    "ListUsageTotalsRequestPaginateTypeDef",
    "ListUsageTotalsRequestTypeDef",
    "ListUsageTotalsResponseTypeDef",
    "MachineImageDetailsTypeDef",
    "MachineImageMetadataTypeDef",
    "MapFilterTypeDef",
    "MemberAccountEc2DeepInspectionStatusStateTypeDef",
    "MemberAccountEc2DeepInspectionStatusTypeDef",
    "MemberTypeDef",
    "MonthlyScheduleTypeDef",
    "NetworkPathTypeDef",
    "NetworkReachabilityDetailsTypeDef",
    "NumberFilterTypeDef",
    "OnDemandScanTypeDef",
    "PackageAggregationResponseTypeDef",
    "PackageAggregationTypeDef",
    "PackageFilterTypeDef",
    "PackageVulnerabilityDetailsTypeDef",
    "PaginatorConfigTypeDef",
    "PeriodicScanConfigurationTypeDef",
    "PermissionTypeDef",
    "PortRangeFilterTypeDef",
    "PortRangeTypeDef",
    "ProjectCodeSecurityScanConfigurationTypeDef",
    "ProjectContinuousIntegrationScanConfigurationTypeDef",
    "ProjectPeriodicScanConfigurationTypeDef",
    "ProviderDetailCreateTypeDef",
    "ProviderDetailUpdateTypeDef",
    "ProviderFilterTypeDef",
    "PurlQualifierFilterTypeDef",
    "RecommendationTypeDef",
    "RemediationTypeDef",
    "RepositoryAggregationResponseTypeDef",
    "RepositoryAggregationTypeDef",
    "ResetEncryptionKeyRequestTypeDef",
    "ResourceDetailsTypeDef",
    "ResourceFilterCriteriaOutputTypeDef",
    "ResourceFilterCriteriaTypeDef",
    "ResourceFilterCriteriaUnionTypeDef",
    "ResourceMapFilterTypeDef",
    "ResourceScanMetadataTypeDef",
    "ResourceStateTypeDef",
    "ResourceStatusTypeDef",
    "ResourceStringFilterTypeDef",
    "ResourceTypeDef",
    "ResponseMetadataTypeDef",
    "RuntimeReachabilityFilterTypeDef",
    "RuntimeReachabilityReasonFilterTypeDef",
    "ScanStatusTypeDef",
    "ScheduleOutputTypeDef",
    "ScheduleTypeDef",
    "ScheduleUnionTypeDef",
    "ScopeConfigurationInputTypeDef",
    "ScopeConfigurationTypeDef",
    "ScopeSettingsTypeDef",
    "SearchVulnerabilitiesFilterCriteriaTypeDef",
    "SearchVulnerabilitiesRequestPaginateTypeDef",
    "SearchVulnerabilitiesRequestTypeDef",
    "SearchVulnerabilitiesResponseTypeDef",
    "SendCisSessionHealthRequestTypeDef",
    "SendCisSessionTelemetryRequestTypeDef",
    "ServerlessFunctionAggregationResponseTypeDef",
    "ServerlessFunctionAggregationTypeDef",
    "ServerlessFunctionMetadataTypeDef",
    "ServerlessFunctionTypeDef",
    "SeverityCountsTypeDef",
    "SortCriteriaTypeDef",
    "StartCisSessionMessageTypeDef",
    "StartCisSessionRequestTypeDef",
    "StartCodeSecurityScanRequestTypeDef",
    "StartCodeSecurityScanResponseTypeDef",
    "StartOnDemandScanRequestTypeDef",
    "StartOnDemandScanResponseTypeDef",
    "StateTypeDef",
    "StatusCountsTypeDef",
    "StepTypeDef",
    "StopCisMessageProgressTypeDef",
    "StopCisSessionMessageTypeDef",
    "StopCisSessionRequestTypeDef",
    "StringFilterTypeDef",
    "SuccessfulAssociationResultTypeDef",
    "SuggestedFixTypeDef",
    "TagFilterTypeDef",
    "TagResourceRequestTypeDef",
    "TimeTypeDef",
    "TimestampTypeDef",
    "TitleAggregationResponseTypeDef",
    "TitleAggregationTypeDef",
    "UntagResourceRequestTypeDef",
    "UpdateCisScanConfigurationRequestTypeDef",
    "UpdateCisScanConfigurationResponseTypeDef",
    "UpdateCisTargetsTypeDef",
    "UpdateCodeSecurityIntegrationRequestTypeDef",
    "UpdateCodeSecurityIntegrationResponseTypeDef",
    "UpdateCodeSecurityScanConfigurationRequestTypeDef",
    "UpdateCodeSecurityScanConfigurationResponseTypeDef",
    "UpdateConfigurationInheritanceTypeDef",
    "UpdateConfigurationRequestTypeDef",
    "UpdateConnectorRequestTypeDef",
    "UpdateConnectorResponseTypeDef",
    "UpdateConnectorScanConfigurationRequestTypeDef",
    "UpdateEc2DeepInspectionConfigurationRequestTypeDef",
    "UpdateEc2DeepInspectionConfigurationResponseTypeDef",
    "UpdateEncryptionKeyRequestTypeDef",
    "UpdateFilterRequestTypeDef",
    "UpdateFilterResponseTypeDef",
    "UpdateGitHubEnterpriseServerAppInstallationDetailTypeDef",
    "UpdateGitHubEnterpriseServerIntegrationDetailTypeDef",
    "UpdateGitHubIntegrationDetailTypeDef",
    "UpdateGitLabSelfManagedIntegrationDetailTypeDef",
    "UpdateIntegrationDetailsTypeDef",
    "UpdateOrgEc2DeepInspectionConfigurationRequestTypeDef",
    "UpdateOrganizationConfigurationRequestTypeDef",
    "UpdateOrganizationConfigurationResponseTypeDef",
    "UsageTotalTypeDef",
    "UsageTypeDef",
    "VMScannerStateTypeDef",
    "VmInstanceAggregationResponseTypeDef",
    "VmInstanceAggregationTypeDef",
    "VmInstanceMetadataTypeDef",
    "VmTypeDef",
    "VulnerabilityTypeDef",
    "VulnerablePackageTypeDef",
    "WaiterConfigTypeDef",
    "WeeklyScheduleOutputTypeDef",
    "WeeklyScheduleTypeDef",
)

SeverityCountsTypeDef = TypedDict(
    "SeverityCountsTypeDef",
    {
        "all": NotRequired[int],
        "medium": NotRequired[int],
        "high": NotRequired[int],
        "critical": NotRequired[int],
        "low": NotRequired[int],
        "informational": NotRequired[int],
        "untriaged": NotRequired[int],
    },
)


class AccountAggregationTypeDef(TypedDict):
    findingType: NotRequired[AggregationFindingTypeType]
    resourceType: NotRequired[AggregationResourceTypeType]
    sortOrder: NotRequired[SortOrderType]
    sortBy: NotRequired[AccountSortByType]


class StateTypeDef(TypedDict):
    status: StatusType
    errorCode: ErrorCodeType
    errorMessage: str


ResourceStatusTypeDef = TypedDict(
    "ResourceStatusTypeDef",
    {
        "ec2": StatusType,
        "ecr": StatusType,
        "lambda": NotRequired[StatusType],
        "lambdaCode": NotRequired[StatusType],
        "codeRepository": NotRequired[StatusType],
        "ami": NotRequired[StatusType],
    },
)


class FindingTypeAggregationTypeDef(TypedDict):
    findingType: NotRequired[AggregationFindingTypeType]
    resourceType: NotRequired[AggregationResourceTypeType]
    sortOrder: NotRequired[SortOrderType]
    sortBy: NotRequired[FindingTypeSortByType]


class StringFilterTypeDef(TypedDict):
    comparison: StringComparisonType
    value: str


class AmiTagFilterTypeDef(TypedDict):
    key: str
    value: NotRequired[str]


class CodeSecurityResourceTypeDef(TypedDict):
    projectId: NotRequired[str]


class AssociateMemberRequestTypeDef(TypedDict):
    accountId: str


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class AtigDataTypeDef(TypedDict):
    firstSeen: NotRequired[datetime]
    lastSeen: NotRequired[datetime]
    targets: NotRequired[list[str]]
    ttps: NotRequired[list[str]]


AutoEnableTypeDef = TypedDict(
    "AutoEnableTypeDef",
    {
        "ec2": bool,
        "ecr": bool,
        "lambda": NotRequired[bool],
        "lambdaCode": NotRequired[bool],
        "codeRepository": NotRequired[bool],
        "ami": NotRequired[bool],
    },
)


class AwsConfigConnectorArnFilterTypeDef(TypedDict):
    comparison: Literal["EQUALS"]
    value: str


AwsEc2InstanceDetailsTypeDef = TypedDict(
    "AwsEc2InstanceDetailsTypeDef",
    {
        "type": NotRequired[str],
        "imageId": NotRequired[str],
        "ipV4Addresses": NotRequired[list[str]],
        "ipV6Addresses": NotRequired[list[str]],
        "keyName": NotRequired[str],
        "iamInstanceProfileArn": NotRequired[str],
        "vpcId": NotRequired[str],
        "subnetId": NotRequired[str],
        "launchedAt": NotRequired[datetime],
        "platform": NotRequired[str],
    },
)


class NumberFilterTypeDef(TypedDict):
    upperInclusive: NotRequired[float]
    lowerInclusive: NotRequired[float]


class AwsEcrContainerImageDetailsTypeDef(TypedDict):
    repositoryName: str
    imageHash: str
    registry: str
    imageTags: NotRequired[list[str]]
    pushedAt: NotRequired[datetime]
    author: NotRequired[str]
    architecture: NotRequired[str]
    platform: NotRequired[str]
    lastInUseAt: NotRequired[datetime]
    inUseCount: NotRequired[int]


class AwsEcsMetadataDetailsTypeDef(TypedDict):
    detailsGroup: str
    taskDefinitionArn: str


AwsEksWorkloadInfoTypeDef = TypedDict(
    "AwsEksWorkloadInfoTypeDef",
    {
        "name": str,
        "type": str,
    },
)


class LambdaVpcConfigTypeDef(TypedDict):
    subnetIds: NotRequired[list[str]]
    securityGroupIds: NotRequired[list[str]]
    vpcId: NotRequired[str]


class ScopeConfigurationInputTypeDef(TypedDict):
    scopeType: ScopeTypeType
    scopeValues: NotRequired[Sequence[str]]


class ScopeConfigurationTypeDef(TypedDict):
    scopeType: ScopeTypeType
    scopeValues: NotRequired[list[str]]
    state: NotRequired[ScopeStateType]
    stateReason: NotRequired[str]


class BatchGetAccountStatusRequestTypeDef(TypedDict):
    accountIds: NotRequired[Sequence[str]]


class BatchGetCodeSnippetRequestTypeDef(TypedDict):
    findingArns: Sequence[str]


class CodeSnippetErrorTypeDef(TypedDict):
    findingArn: str
    errorCode: CodeSnippetErrorCodeType
    errorMessage: str


class BatchGetFindingDetailsRequestTypeDef(TypedDict):
    findingArns: Sequence[str]


class FindingDetailsErrorTypeDef(TypedDict):
    findingArn: str
    errorCode: FindingDetailsErrorCodeType
    errorMessage: str


class BatchGetFreeTrialInfoRequestTypeDef(TypedDict):
    accountIds: Sequence[str]


class FreeTrialInfoErrorTypeDef(TypedDict):
    accountId: str
    code: FreeTrialInfoErrorCodeType
    message: str


class BatchGetMemberEc2DeepInspectionStatusRequestTypeDef(TypedDict):
    accountIds: NotRequired[Sequence[str]]


class FailedMemberAccountEc2DeepInspectionStatusStateTypeDef(TypedDict):
    accountId: str
    ec2ScanStatus: NotRequired[StatusType]
    errorMessage: NotRequired[str]


class MemberAccountEc2DeepInspectionStatusStateTypeDef(TypedDict):
    accountId: str
    status: NotRequired[Ec2DeepInspectionStatusType]
    errorMessage: NotRequired[str]


class MemberAccountEc2DeepInspectionStatusTypeDef(TypedDict):
    accountId: str
    activateDeepInspection: bool


BlobTypeDef = Union[str, bytes, IO[Any], StreamingBody]


class CancelFindingsReportRequestTypeDef(TypedDict):
    reportId: str


class CancelSbomExportRequestTypeDef(TypedDict):
    reportId: str


class StatusCountsTypeDef(TypedDict):
    failed: NotRequired[int]
    skipped: NotRequired[int]
    passed: NotRequired[int]


TimestampTypeDef = Union[datetime, str]


class CisFindingStatusFilterTypeDef(TypedDict):
    comparison: Literal["EQUALS"]
    value: CisFindingStatusType


class CisNumberFilterTypeDef(TypedDict):
    upperInclusive: NotRequired[int]
    lowerInclusive: NotRequired[int]


class CisResultStatusFilterTypeDef(TypedDict):
    comparison: Literal["EQUALS"]
    value: CisResultStatusType


class CisTargetsTypeDef(TypedDict):
    accountIds: NotRequired[list[str]]
    targetResourceTags: NotRequired[dict[str, list[str]]]


class CisSecurityLevelFilterTypeDef(TypedDict):
    comparison: Literal["EQUALS"]
    value: CisSecurityLevelType


class CisStringFilterTypeDef(TypedDict):
    comparison: CisStringComparisonType
    value: str


class CisScanResultDetailsTypeDef(TypedDict):
    scanArn: str
    accountId: NotRequired[str]
    targetResourceId: NotRequired[str]
    platform: NotRequired[str]
    status: NotRequired[CisFindingStatusType]
    statusReason: NotRequired[str]
    checkId: NotRequired[str]
    title: NotRequired[str]
    checkDescription: NotRequired[str]
    remediation: NotRequired[str]
    level: NotRequired[CisSecurityLevelType]
    findingArn: NotRequired[str]


class CisTargetStatusFilterTypeDef(TypedDict):
    comparison: Literal["EQUALS"]
    value: CisTargetStatusType


class CisTargetStatusReasonFilterTypeDef(TypedDict):
    comparison: Literal["EQUALS"]
    value: CisTargetStatusReasonType


class TagFilterTypeDef(TypedDict):
    comparison: Literal["EQUALS"]
    key: str
    value: str


class CisScanStatusFilterTypeDef(TypedDict):
    comparison: Literal["EQUALS"]
    value: CisScanStatusType


class CisaDataTypeDef(TypedDict):
    dateAdded: NotRequired[datetime]
    dateDue: NotRequired[datetime]
    action: NotRequired[str]


class ClusterForImageFilterCriteriaTypeDef(TypedDict):
    resourceId: str


class CodeFilePathTypeDef(TypedDict):
    fileName: str
    filePath: str
    startLine: int
    endLine: int


class CodeLineTypeDef(TypedDict):
    content: str
    lineNumber: int


class CodeRepositoryDetailsTypeDef(TypedDict):
    projectName: NotRequired[str]
    integrationArn: NotRequired[str]
    providerType: NotRequired[CodeRepositoryProviderTypeType]


class ScanStatusTypeDef(TypedDict):
    statusCode: ScanStatusCodeType
    reason: ScanStatusReasonType


CodeSecurityIntegrationSummaryTypeDef = TypedDict(
    "CodeSecurityIntegrationSummaryTypeDef",
    {
        "integrationArn": str,
        "name": str,
        "type": IntegrationTypeType,
        "status": IntegrationStatusType,
        "statusReason": str,
        "createdOn": datetime,
        "lastUpdateOn": datetime,
    },
)


class CodeSecurityIntegrationVpcConfigurationOutputTypeDef(TypedDict):
    vpcId: str
    vpcEndpointId: str
    codeConnectionsHostArn: NotRequired[str]
    subnetIds: NotRequired[list[str]]
    securityGroups: NotRequired[list[str]]
    tlsCertificate: NotRequired[str]


class CodeSecurityIntegrationVpcConfigurationTypeDef(TypedDict):
    vpcId: str
    vpcEndpointId: str
    codeConnectionsHostArn: NotRequired[str]
    subnetIds: NotRequired[Sequence[str]]
    securityGroups: NotRequired[Sequence[str]]
    tlsCertificate: NotRequired[str]


class ContinuousIntegrationScanConfigurationOutputTypeDef(TypedDict):
    supportedEvents: list[ContinuousIntegrationScanEventType]


class PeriodicScanConfigurationTypeDef(TypedDict):
    frequency: NotRequired[PeriodicScanFrequencyType]
    frequencyExpression: NotRequired[str]


class ScopeSettingsTypeDef(TypedDict):
    projectSelectionScope: NotRequired[Literal["ALL"]]


class ContinuousIntegrationScanConfigurationTypeDef(TypedDict):
    supportedEvents: Sequence[ContinuousIntegrationScanEventType]


class SuggestedFixTypeDef(TypedDict):
    description: NotRequired[str]
    code: NotRequired[str]


class ComputePlatformTypeDef(TypedDict):
    vendor: NotRequired[str]
    product: NotRequired[str]
    version: NotRequired[str]


class ConnectorArnFilterTypeDef(TypedDict):
    comparison: Literal["EQUALS"]
    value: str


class ConnectorContainerImageScanConfigurationTypeDef(TypedDict):
    pushDuration: NotRequired[ContainerImageRescanDurationType]
    pullDuration: NotRequired[ContainerImagePullDateRescanDurationType]


class ConnectorTypeFilterTypeDef(TypedDict):
    comparison: Literal["EQUALS"]
    value: ConnectorTypeType


class ProviderFilterTypeDef(TypedDict):
    comparison: Literal["EQUALS"]
    value: ConnectorCloudProviderType


class ConnectorHealthTypeDef(TypedDict):
    connectorStatus: ConnectorHealthStatusType
    lastCheckedAt: datetime
    message: NotRequired[str]


class ContainerImageMetadataTypeDef(TypedDict):
    imageTags: NotRequired[list[str]]
    imagePulledAt: NotRequired[datetime]
    lastInUseAt: NotRequired[datetime]
    inUseCount: NotRequired[int]


class ContainerRegistryMetadataTypeDef(TypedDict):
    name: NotRequired[str]


class ContainerRepositoryMetadataTypeDef(TypedDict):
    name: NotRequired[str]
    scanFrequency: NotRequired[str]


class CountsTypeDef(TypedDict):
    count: NotRequired[int]
    groupKey: NotRequired[GroupKeyType]


class CoverageMapFilterTypeDef(TypedDict):
    comparison: Literal["EQUALS"]
    key: str
    value: NotRequired[str]


class CoverageNumberFilterTypeDef(TypedDict):
    upperInclusive: NotRequired[int]
    lowerInclusive: NotRequired[int]


class CoverageStringFilterTypeDef(TypedDict):
    comparison: CoverageStringComparisonType
    value: str


class CreateCisTargetsTypeDef(TypedDict):
    accountIds: Sequence[str]
    targetResourceTags: Mapping[str, Sequence[str]]


class DestinationTypeDef(TypedDict):
    bucketName: str
    kmsKeyArn: str
    keyPrefix: NotRequired[str]
    expectedBucketOwner: NotRequired[str]


class Cvss2TypeDef(TypedDict):
    baseScore: NotRequired[float]
    scoringVector: NotRequired[str]


class Cvss3TypeDef(TypedDict):
    baseScore: NotRequired[float]
    scoringVector: NotRequired[str]


class Cvss4TypeDef(TypedDict):
    baseScore: NotRequired[float]
    scoringVector: NotRequired[str]


class CvssScoreAdjustmentTypeDef(TypedDict):
    metric: str
    reason: str


class CvssScoreTypeDef(TypedDict):
    baseScore: float
    scoringVector: str
    version: str
    source: str


class TimeTypeDef(TypedDict):
    timeOfDay: str
    timezone: str


class DateFilterOutputTypeDef(TypedDict):
    startInclusive: NotRequired[datetime]
    endInclusive: NotRequired[datetime]


class DelegatedAdminAccountTypeDef(TypedDict):
    accountId: NotRequired[str]
    status: NotRequired[DelegatedAdminStatusType]


class DelegatedAdminTypeDef(TypedDict):
    accountId: NotRequired[str]
    relationshipStatus: NotRequired[RelationshipStatusType]


class DeleteCisScanConfigurationRequestTypeDef(TypedDict):
    scanConfigurationArn: str


class DeleteCodeSecurityIntegrationRequestTypeDef(TypedDict):
    integrationArn: str


class DeleteCodeSecurityScanConfigurationRequestTypeDef(TypedDict):
    scanConfigurationArn: str


class DeleteConnectorRequestTypeDef(TypedDict):
    connectorArn: str


class DeleteFilterRequestTypeDef(TypedDict):
    arn: str


class DisableDelegatedAdminAccountRequestTypeDef(TypedDict):
    delegatedAdminAccountId: str


class DisableRequestTypeDef(TypedDict):
    accountIds: NotRequired[Sequence[str]]
    resourceTypes: NotRequired[Sequence[ResourceScanTypeType]]


class DisassociateMemberRequestTypeDef(TypedDict):
    accountId: str


class Ec2ScanModeStateTypeDef(TypedDict):
    scanMode: NotRequired[Ec2ScanModeType]
    scanModeStatus: NotRequired[Ec2ScanModeStatusType]


class VMScannerStateTypeDef(TypedDict):
    activated: NotRequired[bool]
    activatedAt: NotRequired[datetime]
    status: NotRequired[VMScannerStatusType]


class Ec2ConfigurationTypeDef(TypedDict):
    scanMode: Ec2ScanModeType
    activateVMScanner: NotRequired[bool]


class MapFilterTypeDef(TypedDict):
    comparison: Literal["EQUALS"]
    key: str
    value: NotRequired[str]


class Ec2MetadataTypeDef(TypedDict):
    tags: NotRequired[dict[str, str]]
    amiId: NotRequired[str]
    platform: NotRequired[Ec2PlatformType]


class EcrRescanDurationStateTypeDef(TypedDict):
    rescanDuration: NotRequired[EcrRescanDurationType]
    status: NotRequired[EcrRescanDurationStatusType]
    updatedAt: NotRequired[datetime]
    pullDateRescanDuration: NotRequired[EcrPullDateRescanDurationType]
    pullDateRescanMode: NotRequired[EcrPullDateRescanModeType]


class EcrConfigurationTypeDef(TypedDict):
    rescanDuration: EcrRescanDurationType
    pullDateRescanDuration: NotRequired[EcrPullDateRescanDurationType]
    pullDateRescanMode: NotRequired[EcrPullDateRescanModeType]


class EcrContainerImageMetadataTypeDef(TypedDict):
    tags: NotRequired[list[str]]
    imagePulledAt: NotRequired[datetime]
    lastInUseAt: NotRequired[datetime]
    inUseCount: NotRequired[int]


class EcrRepositoryMetadataTypeDef(TypedDict):
    name: NotRequired[str]
    scanFrequency: NotRequired[EcrScanFrequencyType]


class EnableDelegatedAdminAccountRequestTypeDef(TypedDict):
    delegatedAdminAccountId: str
    clientToken: NotRequired[str]


class EnableRequestTypeDef(TypedDict):
    resourceTypes: Sequence[ResourceScanTypeType]
    accountIds: NotRequired[Sequence[str]]
    clientToken: NotRequired[str]


class EpssDetailsTypeDef(TypedDict):
    score: NotRequired[float]


class EpssTypeDef(TypedDict):
    score: NotRequired[float]


class EvidenceTypeDef(TypedDict):
    evidenceRule: NotRequired[str]
    evidenceDetail: NotRequired[str]
    severity: NotRequired[str]


class ExploitObservedTypeDef(TypedDict):
    lastSeen: NotRequired[datetime]
    firstSeen: NotRequired[datetime]


class ExploitabilityDetailsTypeDef(TypedDict):
    lastKnownExploitAt: NotRequired[datetime]


class PortRangeFilterTypeDef(TypedDict):
    beginInclusive: NotRequired[int]
    endInclusive: NotRequired[int]


FreeTrialInfoTypeDef = TypedDict(
    "FreeTrialInfoTypeDef",
    {
        "type": FreeTrialTypeType,
        "start": datetime,
        "end": datetime,
        "status": FreeTrialStatusType,
        "cloudProvider": NotRequired[CloudProviderType],
    },
)


class GcpCapabilityScopeInputTypeDef(TypedDict):
    scopeType: ScopeTypeType
    scopeValues: NotRequired[Sequence[str]]


class GcpCapabilityScopeTypeDef(TypedDict):
    scopeType: ScopeTypeType
    scopeValues: NotRequired[list[str]]
    state: NotRequired[ScopeStateType]
    stateReason: NotRequired[str]


class GetCisScanReportRequestTypeDef(TypedDict):
    scanArn: str
    targetAccounts: NotRequired[Sequence[str]]
    reportFormat: NotRequired[CisReportFormatType]


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class GetCodeSecurityIntegrationRequestTypeDef(TypedDict):
    integrationArn: str
    tags: NotRequired[Mapping[str, str]]


class GetCodeSecurityScanConfigurationRequestTypeDef(TypedDict):
    scanConfigurationArn: str


class GetConfigurationRequestTypeDef(TypedDict):
    accountId: NotRequired[str]


class GetEncryptionKeyRequestTypeDef(TypedDict):
    scanType: ScanTypeType
    resourceType: ResourceTypeType


class GetFindingsReportStatusRequestTypeDef(TypedDict):
    reportId: NotRequired[str]


class GetMemberRequestTypeDef(TypedDict):
    accountId: str


class MemberTypeDef(TypedDict):
    accountId: NotRequired[str]
    relationshipStatus: NotRequired[RelationshipStatusType]
    delegatedAdminAccountId: NotRequired[str]
    updatedAt: NotRequired[datetime]


class GetOnDemandScanStatusRequestTypeDef(TypedDict):
    resourceId: str
    scanId: str
    resourceType: Literal["AMI"]


class GetSbomExportRequestTypeDef(TypedDict):
    reportId: str


class GitHubEnterpriseServerAppRegistrationDetailTypeDef(TypedDict):
    manifestCode: str


class ImageTypeDef(TypedDict):
    repositoryName: NotRequired[str]
    registry: NotRequired[str]
    imageTags: NotRequired[list[str]]
    imageDigest: NotRequired[str]
    pushedAt: NotRequired[datetime]
    architecture: NotRequired[str]
    author: NotRequired[str]
    inUseCount: NotRequired[int]
    lastInUseAt: NotRequired[datetime]
    platform: NotRequired[str]


class LambdaFunctionMetadataTypeDef(TypedDict):
    functionTags: NotRequired[dict[str, str]]
    layers: NotRequired[list[str]]
    functionName: NotRequired[str]
    runtime: NotRequired[RuntimeType]


class ListAccountPermissionsRequestTypeDef(TypedDict):
    service: NotRequired[ServiceType]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class PermissionTypeDef(TypedDict):
    service: ServiceType
    operation: OperationType


class ListCodeSecurityIntegrationsRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListCodeSecurityScanConfigurationAssociationsRequestTypeDef(TypedDict):
    scanConfigurationArn: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListCodeSecurityScanConfigurationsRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListConnectorScanConfigurationsRequestTypeDef(TypedDict):
    awsConfigConnectorArns: NotRequired[Sequence[str]]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class WaiterConfigTypeDef(TypedDict):
    Delay: NotRequired[int]
    MaxAttempts: NotRequired[int]


class ListDelegatedAdminAccountsRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListFiltersRequestTypeDef(TypedDict):
    arns: NotRequired[Sequence[str]]
    action: NotRequired[FilterActionType]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class SortCriteriaTypeDef(TypedDict):
    field: SortFieldType
    sortOrder: SortOrderType


class ListMembersRequestTypeDef(TypedDict):
    onlyAssociated: NotRequired[bool]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListOnDemandScansRequestTypeDef(TypedDict):
    resourceId: str
    resourceType: Literal["AMI"]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class OnDemandScanTypeDef(TypedDict):
    scanId: str
    resourceId: str
    resourceType: Literal["AMI"]
    scanStatus: OnDemandScanStatusType
    startedAt: datetime
    scanStatusReason: NotRequired[OnDemandScanStatusReasonType]
    completedAt: NotRequired[datetime]


class ListTagsForResourceRequestTypeDef(TypedDict):
    resourceArn: str


class ListUsageTotalsRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    accountIds: NotRequired[Sequence[str]]


class MachineImageDetailsTypeDef(TypedDict):
    machineImageId: str
    name: NotRequired[str]
    ownerAccountId: NotRequired[str]
    platform: NotRequired[str]
    architecture: NotRequired[ArchitectureType]
    creationDate: NotRequired[datetime]
    state: NotRequired[str]
    isPublic: NotRequired[bool]
    rootDeviceType: NotRequired[str]
    virtualizationType: NotRequired[str]
    sourceResourceId: NotRequired[str]


class MachineImageMetadataTypeDef(TypedDict):
    tags: NotRequired[dict[str, str]]
    platform: NotRequired[MachineImagePlatformType]


class StepTypeDef(TypedDict):
    componentId: str
    componentType: str
    componentArn: NotRequired[str]


class PortRangeTypeDef(TypedDict):
    begin: int
    end: int


class PurlQualifierFilterTypeDef(TypedDict):
    comparison: Literal["EQUALS"]
    key: PurlQualifierKeyType
    value: NotRequired[str]


class RuntimeReachabilityFilterTypeDef(TypedDict):
    comparison: RuntimeReachabilityComparisonType
    value: RuntimeReachabilityType


class RuntimeReachabilityReasonFilterTypeDef(TypedDict):
    comparison: RuntimeReachabilityComparisonType
    value: RuntimeReachabilityReasonType


class VulnerablePackageTypeDef(TypedDict):
    name: str
    version: str
    sourceLayerHash: NotRequired[str]
    epoch: NotRequired[int]
    release: NotRequired[str]
    arch: NotRequired[str]
    packageManager: NotRequired[PackageManagerType]
    filePath: NotRequired[str]
    fixedInVersion: NotRequired[str]
    remediation: NotRequired[str]
    sourceLambdaLayerArn: NotRequired[str]
    runtimeReachability: NotRequired[RuntimeReachabilityType]
    runtimeReachabilityReason: NotRequired[RuntimeReachabilityReasonType]
    purl: NotRequired[str]


class ProjectContinuousIntegrationScanConfigurationTypeDef(TypedDict):
    supportedEvent: NotRequired[ContinuousIntegrationScanEventType]
    ruleSetCategories: NotRequired[list[RuleSetCategoryType]]


class ProjectPeriodicScanConfigurationTypeDef(TypedDict):
    frequencyExpression: NotRequired[str]
    ruleSetCategories: NotRequired[list[RuleSetCategoryType]]


class RecommendationTypeDef(TypedDict):
    text: NotRequired[str]
    Url: NotRequired[str]


class ResetEncryptionKeyRequestTypeDef(TypedDict):
    scanType: ScanTypeType
    resourceType: ResourceTypeType


class ServerlessFunctionTypeDef(TypedDict):
    serverlessFunctionName: NotRequired[str]
    runtime: NotRequired[str]
    version: NotRequired[str]
    codeDigest: NotRequired[str]
    lastModifiedAt: NotRequired[datetime]
    networkId: NotRequired[str]
    subnetIds: NotRequired[list[str]]
    securityGroupIds: NotRequired[list[str]]
    executionRole: NotRequired[str]
    packageType: NotRequired[PackageTypeType]
    architectures: NotRequired[list[ArchitectureType]]
    layers: NotRequired[list[str]]


VmTypeDef = TypedDict(
    "VmTypeDef",
    {
        "type": NotRequired[str],
        "vmName": NotRequired[str],
        "vmImageReference": NotRequired[str],
        "ipV4Addresses": NotRequired[list[str]],
        "ipV6Addresses": NotRequired[list[str]],
        "networkId": NotRequired[str],
        "subnetIds": NotRequired[list[str]],
        "securityGroupIds": NotRequired[list[str]],
        "launchedAt": NotRequired[datetime],
        "platform": NotRequired[str],
        "executionRole": NotRequired[str],
        "keyName": NotRequired[str],
    },
)


class ResourceMapFilterTypeDef(TypedDict):
    comparison: Literal["EQUALS"]
    key: str
    value: NotRequired[str]


class ResourceStringFilterTypeDef(TypedDict):
    comparison: ResourceStringComparisonType
    value: str


class ServerlessFunctionMetadataTypeDef(TypedDict):
    serverlessFunctionName: NotRequired[str]
    runtime: NotRequired[str]
    functionTags: NotRequired[dict[str, str]]


class VmInstanceMetadataTypeDef(TypedDict):
    tags: NotRequired[dict[str, str]]
    platform: NotRequired[VmPlatformType]
    inventoryHash: NotRequired[str]
    vmImageReference: NotRequired[str]


class SearchVulnerabilitiesFilterCriteriaTypeDef(TypedDict):
    vulnerabilityIds: Sequence[str]


class SendCisSessionHealthRequestTypeDef(TypedDict):
    scanJobId: str
    sessionToken: str


class StartCisSessionMessageTypeDef(TypedDict):
    sessionToken: str


class StartOnDemandScanRequestTypeDef(TypedDict):
    resourceId: str
    resourceType: Literal["AMI"]
    clientToken: NotRequired[str]


class StopCisMessageProgressTypeDef(TypedDict):
    totalChecks: NotRequired[int]
    successfulChecks: NotRequired[int]
    failedChecks: NotRequired[int]
    notEvaluatedChecks: NotRequired[int]
    unknownChecks: NotRequired[int]
    notApplicableChecks: NotRequired[int]
    informationalChecks: NotRequired[int]
    errorChecks: NotRequired[int]


class TagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tags: Mapping[str, str]


class UntagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tagKeys: Sequence[str]


class UpdateCisTargetsTypeDef(TypedDict):
    accountIds: NotRequired[Sequence[str]]
    targetResourceTags: NotRequired[Mapping[str, Sequence[str]]]


class UpdateConfigurationInheritanceTypeDef(TypedDict):
    ec2Configuration: NotRequired[Literal["INHERIT_FROM_ADMIN"]]
    ecrConfiguration: NotRequired[Literal["INHERIT_FROM_ADMIN"]]
    amiConfiguration: NotRequired[Literal["INHERIT_FROM_ADMIN"]]


class UpdateEc2DeepInspectionConfigurationRequestTypeDef(TypedDict):
    activateDeepInspection: NotRequired[bool]
    packagePaths: NotRequired[Sequence[str]]


class UpdateEncryptionKeyRequestTypeDef(TypedDict):
    kmsKeyId: str
    scanType: ScanTypeType
    resourceType: ResourceTypeType


class UpdateGitHubEnterpriseServerAppInstallationDetailTypeDef(TypedDict):
    code: str
    installationId: str
    stateToken: NotRequired[str]


class UpdateGitHubIntegrationDetailTypeDef(TypedDict):
    code: str
    installationId: str
    stateToken: NotRequired[str]


class UpdateGitLabSelfManagedIntegrationDetailTypeDef(TypedDict):
    authCode: str
    stateToken: NotRequired[str]


class UpdateOrgEc2DeepInspectionConfigurationRequestTypeDef(TypedDict):
    orgPackagePaths: Sequence[str]


UsageTypeDef = TypedDict(
    "UsageTypeDef",
    {
        "type": NotRequired[UsageTypeType],
        "total": NotRequired[float],
        "estimatedMonthlyCost": NotRequired[float],
        "currency": NotRequired[Literal["USD"]],
        "cloudProvider": NotRequired[CloudProviderType],
    },
)


class AccountAggregationResponseTypeDef(TypedDict):
    accountId: NotRequired[str]
    severityCounts: NotRequired[SeverityCountsTypeDef]
    exploitAvailableCount: NotRequired[int]
    fixAvailableCount: NotRequired[int]


class AmiAggregationResponseTypeDef(TypedDict):
    ami: str
    accountId: NotRequired[str]
    cloudProvider: NotRequired[ProviderType]
    cloudPartition: NotRequired[str]
    cloudRegion: NotRequired[str]
    cloudOrgId: NotRequired[str]
    cloudAccountId: NotRequired[str]
    severityCounts: NotRequired[SeverityCountsTypeDef]
    affectedInstances: NotRequired[int]
    scanSource: NotRequired[ScanSourceType]


class AwsEcrContainerAggregationResponseTypeDef(TypedDict):
    resourceId: str
    imageSha: NotRequired[str]
    repository: NotRequired[str]
    architecture: NotRequired[str]
    imageTags: NotRequired[list[str]]
    accountId: NotRequired[str]
    severityCounts: NotRequired[SeverityCountsTypeDef]
    lastInUseAt: NotRequired[datetime]
    inUseCount: NotRequired[int]


class CodeRepositoryAggregationResponseTypeDef(TypedDict):
    projectNames: str
    providerType: NotRequired[str]
    severityCounts: NotRequired[SeverityCountsTypeDef]
    exploitAvailableActiveFindingsCount: NotRequired[int]
    fixAvailableActiveFindingsCount: NotRequired[int]
    accountId: NotRequired[str]
    resourceId: NotRequired[str]


class ContainerImageAggregationResponseTypeDef(TypedDict):
    resourceId: str
    cloudProvider: NotRequired[ProviderType]
    cloudAccountId: NotRequired[str]
    cloudPartition: NotRequired[str]
    cloudRegion: NotRequired[str]
    cloudOrgId: NotRequired[str]
    imageDigest: NotRequired[str]
    repository: NotRequired[str]
    registry: NotRequired[str]
    architecture: NotRequired[str]
    imageTags: NotRequired[list[str]]
    accountId: NotRequired[str]
    severityCounts: NotRequired[SeverityCountsTypeDef]
    lastInUseAt: NotRequired[datetime]
    inUseCount: NotRequired[int]
    exploitAvailableActiveFindingsCount: NotRequired[int]
    fixAvailableActiveFindingsCount: NotRequired[int]


class Ec2InstanceAggregationResponseTypeDef(TypedDict):
    instanceId: str
    ami: NotRequired[str]
    operatingSystem: NotRequired[str]
    instanceTags: NotRequired[dict[str, str]]
    accountId: NotRequired[str]
    severityCounts: NotRequired[SeverityCountsTypeDef]
    networkFindings: NotRequired[int]


class FindingTypeAggregationResponseTypeDef(TypedDict):
    accountId: NotRequired[str]
    severityCounts: NotRequired[SeverityCountsTypeDef]
    exploitAvailableCount: NotRequired[int]
    fixAvailableCount: NotRequired[int]
    cloudProvider: NotRequired[str]
    cloudAccountId: NotRequired[str]
    cloudOrgId: NotRequired[str]
    cloudRegion: NotRequired[str]
    cloudPartition: NotRequired[str]


class ImageLayerAggregationResponseTypeDef(TypedDict):
    repository: str
    resourceId: str
    layerHash: str
    accountId: str
    cloudProvider: NotRequired[str]
    cloudAccountId: NotRequired[str]
    cloudOrgId: NotRequired[str]
    cloudRegion: NotRequired[str]
    cloudPartition: NotRequired[str]
    severityCounts: NotRequired[SeverityCountsTypeDef]


class LambdaFunctionAggregationResponseTypeDef(TypedDict):
    resourceId: str
    functionName: NotRequired[str]
    runtime: NotRequired[str]
    lambdaTags: NotRequired[dict[str, str]]
    accountId: NotRequired[str]
    severityCounts: NotRequired[SeverityCountsTypeDef]
    lastModifiedAt: NotRequired[datetime]


class LambdaLayerAggregationResponseTypeDef(TypedDict):
    functionName: str
    resourceId: str
    layerArn: str
    accountId: str
    severityCounts: NotRequired[SeverityCountsTypeDef]


class PackageAggregationResponseTypeDef(TypedDict):
    packageName: str
    accountId: NotRequired[str]
    severityCounts: NotRequired[SeverityCountsTypeDef]


class RepositoryAggregationResponseTypeDef(TypedDict):
    repository: str
    accountId: NotRequired[str]
    cloudProvider: NotRequired[ProviderType]
    cloudPartition: NotRequired[str]
    cloudRegion: NotRequired[str]
    cloudOrgId: NotRequired[str]
    cloudAccountId: NotRequired[str]
    severityCounts: NotRequired[SeverityCountsTypeDef]
    affectedImages: NotRequired[int]


class ServerlessFunctionAggregationResponseTypeDef(TypedDict):
    resourceId: str
    cloudProvider: NotRequired[ProviderType]
    cloudAccountId: NotRequired[str]
    cloudPartition: NotRequired[str]
    cloudRegion: NotRequired[str]
    cloudOrgId: NotRequired[str]
    functionName: NotRequired[str]
    runtime: NotRequired[str]
    tags: NotRequired[dict[str, str]]
    accountId: NotRequired[str]
    severityCounts: NotRequired[SeverityCountsTypeDef]
    lastModifiedAt: NotRequired[datetime]
    exploitAvailableActiveFindingsCount: NotRequired[int]
    fixAvailableActiveFindingsCount: NotRequired[int]


class TitleAggregationResponseTypeDef(TypedDict):
    title: str
    vulnerabilityId: NotRequired[str]
    accountId: NotRequired[str]
    severityCounts: NotRequired[SeverityCountsTypeDef]


class VmInstanceAggregationResponseTypeDef(TypedDict):
    resourceId: str
    cloudProvider: NotRequired[ProviderType]
    cloudAccountId: NotRequired[str]
    cloudPartition: NotRequired[str]
    cloudRegion: NotRequired[str]
    cloudOrgId: NotRequired[str]
    vmImageReference: NotRequired[str]
    operatingSystem: NotRequired[str]
    tags: NotRequired[dict[str, str]]
    accountId: NotRequired[str]
    severityCounts: NotRequired[SeverityCountsTypeDef]
    networkFindings: NotRequired[int]
    exploitAvailableActiveFindingsCount: NotRequired[int]
    fixAvailableActiveFindingsCount: NotRequired[int]


ResourceStateTypeDef = TypedDict(
    "ResourceStateTypeDef",
    {
        "ec2": StateTypeDef,
        "ecr": StateTypeDef,
        "lambda": NotRequired[StateTypeDef],
        "lambdaCode": NotRequired[StateTypeDef],
        "codeRepository": NotRequired[StateTypeDef],
        "ami": NotRequired[StateTypeDef],
    },
)


class AccountTypeDef(TypedDict):
    accountId: str
    status: StatusType
    resourceStatus: ResourceStatusTypeDef


class FailedAccountTypeDef(TypedDict):
    accountId: str
    errorCode: ErrorCodeType
    errorMessage: str
    status: NotRequired[StatusType]
    resourceStatus: NotRequired[ResourceStatusTypeDef]


class AmiAggregationTypeDef(TypedDict):
    amis: NotRequired[Sequence[StringFilterTypeDef]]
    sortOrder: NotRequired[SortOrderType]
    sortBy: NotRequired[AmiSortByType]
    scanSources: NotRequired[Sequence[ScanSourceType]]


class CodeRepositoryAggregationTypeDef(TypedDict):
    projectNames: NotRequired[Sequence[StringFilterTypeDef]]
    providerTypes: NotRequired[Sequence[StringFilterTypeDef]]
    sortOrder: NotRequired[SortOrderType]
    sortBy: NotRequired[CodeRepositorySortByType]
    resourceIds: NotRequired[Sequence[StringFilterTypeDef]]


class ImageLayerAggregationTypeDef(TypedDict):
    repositories: NotRequired[Sequence[StringFilterTypeDef]]
    resourceIds: NotRequired[Sequence[StringFilterTypeDef]]
    layerHashes: NotRequired[Sequence[StringFilterTypeDef]]
    cloudProviders: NotRequired[Sequence[StringFilterTypeDef]]
    cloudAccountIds: NotRequired[Sequence[StringFilterTypeDef]]
    cloudOrgIds: NotRequired[Sequence[StringFilterTypeDef]]
    cloudRegions: NotRequired[Sequence[StringFilterTypeDef]]
    cloudPartitions: NotRequired[Sequence[StringFilterTypeDef]]
    sortOrder: NotRequired[SortOrderType]
    sortBy: NotRequired[ImageLayerSortByType]


class LambdaLayerAggregationTypeDef(TypedDict):
    functionNames: NotRequired[Sequence[StringFilterTypeDef]]
    resourceIds: NotRequired[Sequence[StringFilterTypeDef]]
    layerArns: NotRequired[Sequence[StringFilterTypeDef]]
    sortOrder: NotRequired[SortOrderType]
    sortBy: NotRequired[LambdaLayerSortByType]


class PackageAggregationTypeDef(TypedDict):
    packageNames: NotRequired[Sequence[StringFilterTypeDef]]
    sortOrder: NotRequired[SortOrderType]
    sortBy: NotRequired[PackageSortByType]


class RepositoryAggregationTypeDef(TypedDict):
    repositories: NotRequired[Sequence[StringFilterTypeDef]]
    sortOrder: NotRequired[SortOrderType]
    sortBy: NotRequired[RepositorySortByType]


class TitleAggregationTypeDef(TypedDict):
    titles: NotRequired[Sequence[StringFilterTypeDef]]
    vulnerabilityIds: NotRequired[Sequence[StringFilterTypeDef]]
    resourceType: NotRequired[AggregationResourceTypeType]
    findingType: NotRequired[AggregationFindingTypeType]
    sortOrder: NotRequired[SortOrderType]
    sortBy: NotRequired[TitleSortByType]


class AmiScanModeConfigurationOutputTypeDef(TypedDict):
    scanMode: AmiScanModeType
    tags: NotRequired[list[AmiTagFilterTypeDef]]
    excludeCopiedAmis: NotRequired[bool]
    excludeBackupDlmAmis: NotRequired[bool]


class AmiScanModeConfigurationTypeDef(TypedDict):
    scanMode: AmiScanModeType
    tags: NotRequired[Sequence[AmiTagFilterTypeDef]]
    excludeCopiedAmis: NotRequired[bool]
    excludeBackupDlmAmis: NotRequired[bool]


class AssociateConfigurationRequestTypeDef(TypedDict):
    scanConfigurationArn: str
    resource: CodeSecurityResourceTypeDef


class CodeSecurityScanConfigurationAssociationSummaryTypeDef(TypedDict):
    resource: NotRequired[CodeSecurityResourceTypeDef]


class DisassociateConfigurationRequestTypeDef(TypedDict):
    scanConfigurationArn: str
    resource: CodeSecurityResourceTypeDef


class FailedAssociationResultTypeDef(TypedDict):
    scanConfigurationArn: NotRequired[str]
    resource: NotRequired[CodeSecurityResourceTypeDef]
    statusCode: NotRequired[AssociationResultStatusCodeType]
    statusMessage: NotRequired[str]


class GetCodeSecurityScanRequestTypeDef(TypedDict):
    resource: CodeSecurityResourceTypeDef
    scanId: str


class StartCodeSecurityScanRequestTypeDef(TypedDict):
    resource: CodeSecurityResourceTypeDef
    clientToken: NotRequired[str]


class SuccessfulAssociationResultTypeDef(TypedDict):
    scanConfigurationArn: NotRequired[str]
    resource: NotRequired[CodeSecurityResourceTypeDef]


class AssociateMemberResponseTypeDef(TypedDict):
    accountId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CancelFindingsReportResponseTypeDef(TypedDict):
    reportId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CancelSbomExportResponseTypeDef(TypedDict):
    reportId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateCisScanConfigurationResponseTypeDef(TypedDict):
    scanConfigurationArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateCodeSecurityIntegrationResponseTypeDef(TypedDict):
    integrationArn: str
    status: IntegrationStatusType
    authorizationUrl: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateCodeSecurityScanConfigurationResponseTypeDef(TypedDict):
    scanConfigurationArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateConnectorResponseTypeDef(TypedDict):
    connectorArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateFilterResponseTypeDef(TypedDict):
    arn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateFindingsReportResponseTypeDef(TypedDict):
    reportId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateSbomExportResponseTypeDef(TypedDict):
    reportId: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteCisScanConfigurationResponseTypeDef(TypedDict):
    scanConfigurationArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteCodeSecurityIntegrationResponseTypeDef(TypedDict):
    integrationArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteCodeSecurityScanConfigurationResponseTypeDef(TypedDict):
    scanConfigurationArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteFilterResponseTypeDef(TypedDict):
    arn: str
    ResponseMetadata: ResponseMetadataTypeDef


class DisableDelegatedAdminAccountResponseTypeDef(TypedDict):
    delegatedAdminAccountId: str
    ResponseMetadata: ResponseMetadataTypeDef


class DisassociateMemberResponseTypeDef(TypedDict):
    accountId: str
    ResponseMetadata: ResponseMetadataTypeDef


class EnableDelegatedAdminAccountResponseTypeDef(TypedDict):
    delegatedAdminAccountId: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetCisScanReportResponseTypeDef(TypedDict):
    url: str
    status: CisReportStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class GetCodeSecurityScanResponseTypeDef(TypedDict):
    scanId: str
    resource: CodeSecurityResourceTypeDef
    accountId: str
    status: CodeScanStatusType
    statusReason: str
    createdAt: datetime
    updatedAt: datetime
    lastCommitId: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetEc2DeepInspectionConfigurationResponseTypeDef(TypedDict):
    packagePaths: list[str]
    orgPackagePaths: list[str]
    status: Ec2DeepInspectionStatusType
    errorMessage: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetEncryptionKeyResponseTypeDef(TypedDict):
    kmsKeyId: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetOnDemandScanStatusResponseTypeDef(TypedDict):
    scanId: str
    resourceId: str
    resourceType: Literal["AMI"]
    scanStatus: OnDemandScanStatusType
    scanStatusReason: OnDemandScanStatusReasonType
    startedAt: datetime
    completedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class ListTagsForResourceResponseTypeDef(TypedDict):
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class StartCodeSecurityScanResponseTypeDef(TypedDict):
    scanId: str
    status: CodeScanStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class StartOnDemandScanResponseTypeDef(TypedDict):
    scanId: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateCisScanConfigurationResponseTypeDef(TypedDict):
    scanConfigurationArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateCodeSecurityIntegrationResponseTypeDef(TypedDict):
    integrationArn: str
    status: IntegrationStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateCodeSecurityScanConfigurationResponseTypeDef(TypedDict):
    scanConfigurationArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateConnectorResponseTypeDef(TypedDict):
    connectorArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateEc2DeepInspectionConfigurationResponseTypeDef(TypedDict):
    packagePaths: list[str]
    orgPackagePaths: list[str]
    status: Ec2DeepInspectionStatusType
    errorMessage: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateFilterResponseTypeDef(TypedDict):
    arn: str
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeOrganizationConfigurationResponseTypeDef(TypedDict):
    autoEnable: AutoEnableTypeDef
    maxAccountLimitReached: bool
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateOrganizationConfigurationRequestTypeDef(TypedDict):
    autoEnable: AutoEnableTypeDef


class UpdateOrganizationConfigurationResponseTypeDef(TypedDict):
    autoEnable: AutoEnableTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class AwsEksMetadataDetailsTypeDef(TypedDict):
    namespace: NotRequired[str]
    workloadInfoList: NotRequired[list[AwsEksWorkloadInfoTypeDef]]


class AwsLambdaFunctionDetailsTypeDef(TypedDict):
    functionName: str
    runtime: RuntimeType
    codeSha256: str
    version: str
    executionRoleArn: str
    layers: NotRequired[list[str]]
    vpcConfig: NotRequired[LambdaVpcConfigTypeDef]
    packageType: NotRequired[PackageTypeType]
    architectures: NotRequired[list[ArchitectureType]]
    lastModifiedAt: NotRequired[datetime]


class AzureScopeConfigurationInputTypeDef(TypedDict):
    vmScanning: NotRequired[ScopeConfigurationInputTypeDef]
    containerImageScanning: NotRequired[ScopeConfigurationInputTypeDef]
    serverlessScanning: NotRequired[ScopeConfigurationInputTypeDef]


class AzureScopeConfigurationTypeDef(TypedDict):
    vmScanning: NotRequired[ScopeConfigurationTypeDef]
    containerImageScanning: NotRequired[ScopeConfigurationTypeDef]
    serverlessScanning: NotRequired[ScopeConfigurationTypeDef]


class BatchGetMemberEc2DeepInspectionStatusResponseTypeDef(TypedDict):
    accountIds: list[MemberAccountEc2DeepInspectionStatusStateTypeDef]
    failedAccountIds: list[FailedMemberAccountEc2DeepInspectionStatusStateTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class BatchUpdateMemberEc2DeepInspectionStatusResponseTypeDef(TypedDict):
    accountIds: list[MemberAccountEc2DeepInspectionStatusStateTypeDef]
    failedAccountIds: list[FailedMemberAccountEc2DeepInspectionStatusStateTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class BatchUpdateMemberEc2DeepInspectionStatusRequestTypeDef(TypedDict):
    accountIds: Sequence[MemberAccountEc2DeepInspectionStatusTypeDef]


class CisSessionMessageTypeDef(TypedDict):
    ruleId: str
    status: CisRuleStatusType
    cisRuleDetails: BlobTypeDef


class CisCheckAggregationTypeDef(TypedDict):
    scanArn: str
    checkId: NotRequired[str]
    title: NotRequired[str]
    checkDescription: NotRequired[str]
    level: NotRequired[CisSecurityLevelType]
    accountId: NotRequired[str]
    statusCounts: NotRequired[StatusCountsTypeDef]
    platform: NotRequired[str]


class CisTargetResourceAggregationTypeDef(TypedDict):
    scanArn: str
    targetResourceId: NotRequired[str]
    accountId: NotRequired[str]
    targetResourceTags: NotRequired[dict[str, list[str]]]
    statusCounts: NotRequired[StatusCountsTypeDef]
    platform: NotRequired[str]
    targetStatus: NotRequired[CisTargetStatusType]
    targetStatusReason: NotRequired[CisTargetStatusReasonType]


class CisDateFilterTypeDef(TypedDict):
    earliestScanStartTime: NotRequired[TimestampTypeDef]
    latestScanStartTime: NotRequired[TimestampTypeDef]


class CoverageDateFilterTypeDef(TypedDict):
    startInclusive: NotRequired[TimestampTypeDef]
    endInclusive: NotRequired[TimestampTypeDef]


class DateFilterTypeDef(TypedDict):
    startInclusive: NotRequired[TimestampTypeDef]
    endInclusive: NotRequired[TimestampTypeDef]


class CisScanTypeDef(TypedDict):
    scanArn: str
    scanConfigurationArn: str
    status: NotRequired[CisScanStatusType]
    scanName: NotRequired[str]
    scanDate: NotRequired[datetime]
    failedChecks: NotRequired[int]
    totalChecks: NotRequired[int]
    targets: NotRequired[CisTargetsTypeDef]
    scheduledBy: NotRequired[str]
    securityLevel: NotRequired[CisSecurityLevelType]


class CisScanResultDetailsFilterCriteriaTypeDef(TypedDict):
    findingStatusFilters: NotRequired[Sequence[CisFindingStatusFilterTypeDef]]
    checkIdFilters: NotRequired[Sequence[CisStringFilterTypeDef]]
    titleFilters: NotRequired[Sequence[CisStringFilterTypeDef]]
    securityLevelFilters: NotRequired[Sequence[CisSecurityLevelFilterTypeDef]]
    findingArnFilters: NotRequired[Sequence[CisStringFilterTypeDef]]


class CisScanResultsAggregatedByChecksFilterCriteriaTypeDef(TypedDict):
    accountIdFilters: NotRequired[Sequence[CisStringFilterTypeDef]]
    checkIdFilters: NotRequired[Sequence[CisStringFilterTypeDef]]
    titleFilters: NotRequired[Sequence[CisStringFilterTypeDef]]
    platformFilters: NotRequired[Sequence[CisStringFilterTypeDef]]
    failedResourcesFilters: NotRequired[Sequence[CisNumberFilterTypeDef]]
    securityLevelFilters: NotRequired[Sequence[CisSecurityLevelFilterTypeDef]]


class GetCisScanResultDetailsResponseTypeDef(TypedDict):
    scanResultDetails: list[CisScanResultDetailsTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CisScanResultsAggregatedByTargetResourceFilterCriteriaTypeDef(TypedDict):
    accountIdFilters: NotRequired[Sequence[CisStringFilterTypeDef]]
    statusFilters: NotRequired[Sequence[CisResultStatusFilterTypeDef]]
    checkIdFilters: NotRequired[Sequence[CisStringFilterTypeDef]]
    targetResourceIdFilters: NotRequired[Sequence[CisStringFilterTypeDef]]
    targetResourceTagFilters: NotRequired[Sequence[TagFilterTypeDef]]
    platformFilters: NotRequired[Sequence[CisStringFilterTypeDef]]
    targetStatusFilters: NotRequired[Sequence[CisTargetStatusFilterTypeDef]]
    targetStatusReasonFilters: NotRequired[Sequence[CisTargetStatusReasonFilterTypeDef]]
    failedChecksFilters: NotRequired[Sequence[CisNumberFilterTypeDef]]


class ListCisScanConfigurationsFilterCriteriaTypeDef(TypedDict):
    scanNameFilters: NotRequired[Sequence[CisStringFilterTypeDef]]
    targetResourceTagFilters: NotRequired[Sequence[TagFilterTypeDef]]
    scanConfigurationArnFilters: NotRequired[Sequence[CisStringFilterTypeDef]]


GetClustersForImageRequestTypeDef = TypedDict(
    "GetClustersForImageRequestTypeDef",
    {
        "filter": ClusterForImageFilterCriteriaTypeDef,
        "maxResults": NotRequired[int],
        "nextToken": NotRequired[str],
    },
)


class CodeVulnerabilityDetailsTypeDef(TypedDict):
    filePath: CodeFilePathTypeDef
    detectorId: str
    detectorName: str
    cwes: list[str]
    detectorTags: NotRequired[list[str]]
    referenceUrls: NotRequired[list[str]]
    ruleId: NotRequired[str]
    sourceLambdaLayerArn: NotRequired[str]


class CodeRepositoryOnDemandScanTypeDef(TypedDict):
    lastScannedCommitId: NotRequired[str]
    lastScanAt: NotRequired[datetime]
    scanStatus: NotRequired[ScanStatusTypeDef]


class ListCodeSecurityIntegrationsResponseTypeDef(TypedDict):
    integrations: list[CodeSecurityIntegrationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


GetCodeSecurityIntegrationResponseTypeDef = TypedDict(
    "GetCodeSecurityIntegrationResponseTypeDef",
    {
        "integrationArn": str,
        "name": str,
        "type": IntegrationTypeType,
        "status": IntegrationStatusType,
        "statusReason": str,
        "createdOn": datetime,
        "lastUpdateOn": datetime,
        "authorizationUrl": str,
        "vpcConfiguration": CodeSecurityIntegrationVpcConfigurationOutputTypeDef,
        "instanceUrl": str,
        "tags": dict[str, str],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
CodeSecurityIntegrationVpcConfigurationUnionTypeDef = Union[
    CodeSecurityIntegrationVpcConfigurationTypeDef,
    CodeSecurityIntegrationVpcConfigurationOutputTypeDef,
]


class CodeSecurityScanConfigurationOutputTypeDef(TypedDict):
    ruleSetCategories: list[RuleSetCategoryType]
    periodicScanConfiguration: NotRequired[PeriodicScanConfigurationTypeDef]
    continuousIntegrationScanConfiguration: NotRequired[
        ContinuousIntegrationScanConfigurationOutputTypeDef
    ]


class CodeSecurityScanConfigurationSummaryTypeDef(TypedDict):
    scanConfigurationArn: str
    name: str
    ownerAccountId: str
    ruleSetCategories: list[RuleSetCategoryType]
    periodicScanFrequency: NotRequired[PeriodicScanFrequencyType]
    frequencyExpression: NotRequired[str]
    continuousIntegrationScanSupportedEvents: NotRequired[list[ContinuousIntegrationScanEventType]]
    scopeSettings: NotRequired[ScopeSettingsTypeDef]


class CodeSecurityScanConfigurationTypeDef(TypedDict):
    ruleSetCategories: Sequence[RuleSetCategoryType]
    periodicScanConfiguration: NotRequired[PeriodicScanConfigurationTypeDef]
    continuousIntegrationScanConfiguration: NotRequired[
        ContinuousIntegrationScanConfigurationTypeDef
    ]


class CodeSnippetResultTypeDef(TypedDict):
    findingArn: NotRequired[str]
    startLine: NotRequired[int]
    endLine: NotRequired[int]
    codeSnippet: NotRequired[list[CodeLineTypeDef]]
    suggestedFixes: NotRequired[list[SuggestedFixTypeDef]]


class ConnectorScanConfigurationTypeDef(TypedDict):
    containerImageScanning: NotRequired[ConnectorContainerImageScanConfigurationTypeDef]


class ConnectorFilterCriteriaTypeDef(TypedDict):
    connectorArns: NotRequired[Sequence[ConnectorArnFilterTypeDef]]
    accounts: NotRequired[Sequence[StringFilterTypeDef]]
    awsConfigConnectorArns: NotRequired[Sequence[AwsConfigConnectorArnFilterTypeDef]]
    connectorType: NotRequired[Sequence[ConnectorTypeFilterTypeDef]]
    provider: NotRequired[Sequence[ProviderFilterTypeDef]]


class ListCoverageStatisticsResponseTypeDef(TypedDict):
    countsByGroup: list[CountsTypeDef]
    totalCounts: int
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CvssScoreDetailsTypeDef(TypedDict):
    scoreSource: str
    version: str
    score: float
    scoringVector: str
    cvssSource: NotRequired[str]
    adjustments: NotRequired[list[CvssScoreAdjustmentTypeDef]]


class DailyScheduleTypeDef(TypedDict):
    startTime: TimeTypeDef


class MonthlyScheduleTypeDef(TypedDict):
    startTime: TimeTypeDef
    day: DayType


class WeeklyScheduleOutputTypeDef(TypedDict):
    startTime: TimeTypeDef
    days: list[DayType]


class WeeklyScheduleTypeDef(TypedDict):
    startTime: TimeTypeDef
    days: Sequence[DayType]


class ListDelegatedAdminAccountsResponseTypeDef(TypedDict):
    delegatedAdminAccounts: list[DelegatedAdminAccountTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class GetDelegatedAdminAccountResponseTypeDef(TypedDict):
    delegatedAdmin: DelegatedAdminTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class Ec2ConfigurationStateTypeDef(TypedDict):
    scanModeState: NotRequired[Ec2ScanModeStateTypeDef]
    vmScannerState: NotRequired[VMScannerStateTypeDef]


class Ec2InstanceAggregationTypeDef(TypedDict):
    amis: NotRequired[Sequence[StringFilterTypeDef]]
    operatingSystems: NotRequired[Sequence[StringFilterTypeDef]]
    instanceIds: NotRequired[Sequence[StringFilterTypeDef]]
    instanceTags: NotRequired[Sequence[MapFilterTypeDef]]
    sortOrder: NotRequired[SortOrderType]
    sortBy: NotRequired[Ec2InstanceSortByType]


class LambdaFunctionAggregationTypeDef(TypedDict):
    resourceIds: NotRequired[Sequence[StringFilterTypeDef]]
    functionNames: NotRequired[Sequence[StringFilterTypeDef]]
    runtimes: NotRequired[Sequence[StringFilterTypeDef]]
    functionTags: NotRequired[Sequence[MapFilterTypeDef]]
    sortOrder: NotRequired[SortOrderType]
    sortBy: NotRequired[LambdaFunctionSortByType]


class ServerlessFunctionAggregationTypeDef(TypedDict):
    resourceIds: NotRequired[Sequence[StringFilterTypeDef]]
    functionNames: NotRequired[Sequence[StringFilterTypeDef]]
    runtimes: NotRequired[Sequence[StringFilterTypeDef]]
    functionTags: NotRequired[Sequence[MapFilterTypeDef]]
    cloudProviders: NotRequired[Sequence[StringFilterTypeDef]]
    cloudPartitions: NotRequired[Sequence[StringFilterTypeDef]]
    cloudRegions: NotRequired[Sequence[StringFilterTypeDef]]
    cloudOrgIds: NotRequired[Sequence[StringFilterTypeDef]]
    cloudAccountIds: NotRequired[Sequence[StringFilterTypeDef]]
    sortOrder: NotRequired[SortOrderType]
    sortBy: NotRequired[ServerlessFunctionSortByType]


class VmInstanceAggregationTypeDef(TypedDict):
    resourceIds: NotRequired[Sequence[StringFilterTypeDef]]
    operatingSystems: NotRequired[Sequence[StringFilterTypeDef]]
    instanceTags: NotRequired[Sequence[MapFilterTypeDef]]
    vmImageReferences: NotRequired[Sequence[StringFilterTypeDef]]
    cloudProviders: NotRequired[Sequence[StringFilterTypeDef]]
    cloudPartitions: NotRequired[Sequence[StringFilterTypeDef]]
    cloudRegions: NotRequired[Sequence[StringFilterTypeDef]]
    cloudOrgIds: NotRequired[Sequence[StringFilterTypeDef]]
    cloudAccountIds: NotRequired[Sequence[StringFilterTypeDef]]
    sortOrder: NotRequired[SortOrderType]
    sortBy: NotRequired[VmInstanceSortByType]


class EcrConfigurationStateTypeDef(TypedDict):
    rescanDurationState: NotRequired[EcrRescanDurationStateTypeDef]


class FindingDetailTypeDef(TypedDict):
    findingArn: NotRequired[str]
    cisaData: NotRequired[CisaDataTypeDef]
    riskScore: NotRequired[int]
    evidences: NotRequired[list[EvidenceTypeDef]]
    ttps: NotRequired[list[str]]
    tools: NotRequired[list[str]]
    exploitObserved: NotRequired[ExploitObservedTypeDef]
    referenceUrls: NotRequired[list[str]]
    cwes: NotRequired[list[str]]
    epssScore: NotRequired[float]


VulnerabilityTypeDef = TypedDict(
    "VulnerabilityTypeDef",
    {
        "id": str,
        "cwes": NotRequired[list[str]],
        "cisaData": NotRequired[CisaDataTypeDef],
        "source": NotRequired[Literal["NVD"]],
        "description": NotRequired[str],
        "atigData": NotRequired[AtigDataTypeDef],
        "vendorSeverity": NotRequired[str],
        "cvss4": NotRequired[Cvss4TypeDef],
        "cvss3": NotRequired[Cvss3TypeDef],
        "relatedVulnerabilities": NotRequired[list[str]],
        "cvss2": NotRequired[Cvss2TypeDef],
        "vendorCreatedAt": NotRequired[datetime],
        "vendorUpdatedAt": NotRequired[datetime],
        "sourceUrl": NotRequired[str],
        "referenceUrls": NotRequired[list[str]],
        "exploitObserved": NotRequired[ExploitObservedTypeDef],
        "detectionPlatforms": NotRequired[list[str]],
        "epss": NotRequired[EpssTypeDef],
    },
)


class FreeTrialAccountInfoTypeDef(TypedDict):
    accountId: str
    freeTrialInfo: list[FreeTrialInfoTypeDef]


class GcpScopeConfigurationInputTypeDef(TypedDict):
    vmScanning: NotRequired[GcpCapabilityScopeInputTypeDef]
    containerImageScanning: NotRequired[GcpCapabilityScopeInputTypeDef]
    serverlessScanning: NotRequired[GcpCapabilityScopeInputTypeDef]


class GcpScopeConfigurationTypeDef(TypedDict):
    vmScanning: NotRequired[GcpCapabilityScopeTypeDef]
    containerImageScanning: NotRequired[GcpCapabilityScopeTypeDef]
    serverlessScanning: NotRequired[GcpCapabilityScopeTypeDef]


GetClustersForImageRequestPaginateTypeDef = TypedDict(
    "GetClustersForImageRequestPaginateTypeDef",
    {
        "filter": ClusterForImageFilterCriteriaTypeDef,
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)


class ListAccountPermissionsRequestPaginateTypeDef(TypedDict):
    service: NotRequired[ServiceType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListConnectorScanConfigurationsRequestPaginateTypeDef(TypedDict):
    awsConfigConnectorArns: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDelegatedAdminAccountsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListFiltersRequestPaginateTypeDef(TypedDict):
    arns: NotRequired[Sequence[str]]
    action: NotRequired[FilterActionType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListMembersRequestPaginateTypeDef(TypedDict):
    onlyAssociated: NotRequired[bool]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListOnDemandScansRequestPaginateTypeDef(TypedDict):
    resourceId: str
    resourceType: Literal["AMI"]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListUsageTotalsRequestPaginateTypeDef(TypedDict):
    accountIds: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetMemberResponseTypeDef(TypedDict):
    member: MemberTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListMembersResponseTypeDef(TypedDict):
    members: list[MemberTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListAccountPermissionsResponseTypeDef(TypedDict):
    permissions: list[PermissionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListOnDemandScansResponseTypeDef(TypedDict):
    items: list[OnDemandScanTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class NetworkPathTypeDef(TypedDict):
    steps: NotRequired[list[StepTypeDef]]


class PackageFilterTypeDef(TypedDict):
    name: NotRequired[StringFilterTypeDef]
    version: NotRequired[StringFilterTypeDef]
    epoch: NotRequired[NumberFilterTypeDef]
    release: NotRequired[StringFilterTypeDef]
    architecture: NotRequired[StringFilterTypeDef]
    sourceLayerHash: NotRequired[StringFilterTypeDef]
    sourceLambdaLayerArn: NotRequired[StringFilterTypeDef]
    filePath: NotRequired[StringFilterTypeDef]
    runtimeReachability: NotRequired[RuntimeReachabilityFilterTypeDef]
    runtimeReachabilityReason: NotRequired[RuntimeReachabilityReasonFilterTypeDef]
    purlQualifier: NotRequired[PurlQualifierFilterTypeDef]


class PackageVulnerabilityDetailsTypeDef(TypedDict):
    vulnerabilityId: str
    source: str
    vulnerablePackages: NotRequired[list[VulnerablePackageTypeDef]]
    cvss: NotRequired[list[CvssScoreTypeDef]]
    relatedVulnerabilities: NotRequired[list[str]]
    sourceUrl: NotRequired[str]
    vendorSeverity: NotRequired[str]
    vendorCreatedAt: NotRequired[datetime]
    vendorUpdatedAt: NotRequired[datetime]
    referenceUrls: NotRequired[list[str]]


class ProjectCodeSecurityScanConfigurationTypeDef(TypedDict):
    periodicScanConfigurations: NotRequired[list[ProjectPeriodicScanConfigurationTypeDef]]
    continuousIntegrationScanConfigurations: NotRequired[
        list[ProjectContinuousIntegrationScanConfigurationTypeDef]
    ]


class RemediationTypeDef(TypedDict):
    recommendation: NotRequired[RecommendationTypeDef]


class ResourceFilterCriteriaOutputTypeDef(TypedDict):
    accountId: NotRequired[list[ResourceStringFilterTypeDef]]
    resourceId: NotRequired[list[ResourceStringFilterTypeDef]]
    resourceType: NotRequired[list[ResourceStringFilterTypeDef]]
    ecrRepositoryName: NotRequired[list[ResourceStringFilterTypeDef]]
    lambdaFunctionName: NotRequired[list[ResourceStringFilterTypeDef]]
    ecrImageTags: NotRequired[list[ResourceStringFilterTypeDef]]
    ec2InstanceTags: NotRequired[list[ResourceMapFilterTypeDef]]
    lambdaFunctionTags: NotRequired[list[ResourceMapFilterTypeDef]]
    cloudProvider: NotRequired[list[ResourceStringFilterTypeDef]]
    cloudProviderAccountId: NotRequired[list[ResourceStringFilterTypeDef]]
    cloudProviderOrgId: NotRequired[list[ResourceStringFilterTypeDef]]
    cloudProviderRegion: NotRequired[list[ResourceStringFilterTypeDef]]
    cloudVmInstanceTags: NotRequired[list[ResourceMapFilterTypeDef]]
    cloudContainerImageTags: NotRequired[list[ResourceStringFilterTypeDef]]
    cloudContainerRepositoryName: NotRequired[list[ResourceStringFilterTypeDef]]
    cloudContainerRegistryName: NotRequired[list[ResourceStringFilterTypeDef]]
    cloudServerlessFunctionName: NotRequired[list[ResourceStringFilterTypeDef]]
    cloudServerlessFunctionRuntime: NotRequired[list[ResourceStringFilterTypeDef]]
    cloudServerlessFunctionTags: NotRequired[list[ResourceMapFilterTypeDef]]


class ResourceFilterCriteriaTypeDef(TypedDict):
    accountId: NotRequired[Sequence[ResourceStringFilterTypeDef]]
    resourceId: NotRequired[Sequence[ResourceStringFilterTypeDef]]
    resourceType: NotRequired[Sequence[ResourceStringFilterTypeDef]]
    ecrRepositoryName: NotRequired[Sequence[ResourceStringFilterTypeDef]]
    lambdaFunctionName: NotRequired[Sequence[ResourceStringFilterTypeDef]]
    ecrImageTags: NotRequired[Sequence[ResourceStringFilterTypeDef]]
    ec2InstanceTags: NotRequired[Sequence[ResourceMapFilterTypeDef]]
    lambdaFunctionTags: NotRequired[Sequence[ResourceMapFilterTypeDef]]
    cloudProvider: NotRequired[Sequence[ResourceStringFilterTypeDef]]
    cloudProviderAccountId: NotRequired[Sequence[ResourceStringFilterTypeDef]]
    cloudProviderOrgId: NotRequired[Sequence[ResourceStringFilterTypeDef]]
    cloudProviderRegion: NotRequired[Sequence[ResourceStringFilterTypeDef]]
    cloudVmInstanceTags: NotRequired[Sequence[ResourceMapFilterTypeDef]]
    cloudContainerImageTags: NotRequired[Sequence[ResourceStringFilterTypeDef]]
    cloudContainerRepositoryName: NotRequired[Sequence[ResourceStringFilterTypeDef]]
    cloudContainerRegistryName: NotRequired[Sequence[ResourceStringFilterTypeDef]]
    cloudServerlessFunctionName: NotRequired[Sequence[ResourceStringFilterTypeDef]]
    cloudServerlessFunctionRuntime: NotRequired[Sequence[ResourceStringFilterTypeDef]]
    cloudServerlessFunctionTags: NotRequired[Sequence[ResourceMapFilterTypeDef]]


class SearchVulnerabilitiesRequestPaginateTypeDef(TypedDict):
    filterCriteria: SearchVulnerabilitiesFilterCriteriaTypeDef
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class SearchVulnerabilitiesRequestTypeDef(TypedDict):
    filterCriteria: SearchVulnerabilitiesFilterCriteriaTypeDef
    nextToken: NotRequired[str]


class StartCisSessionRequestTypeDef(TypedDict):
    scanJobId: str
    message: StartCisSessionMessageTypeDef


class StopCisSessionMessageTypeDef(TypedDict):
    status: StopCisSessionStatusType
    progress: StopCisMessageProgressTypeDef
    reason: NotRequired[str]
    computePlatform: NotRequired[ComputePlatformTypeDef]
    benchmarkVersion: NotRequired[str]
    benchmarkProfile: NotRequired[str]


class UpdateGitHubEnterpriseServerIntegrationDetailTypeDef(TypedDict):
    appInstallation: NotRequired[UpdateGitHubEnterpriseServerAppInstallationDetailTypeDef]
    appRegistration: NotRequired[GitHubEnterpriseServerAppRegistrationDetailTypeDef]


class UsageTotalTypeDef(TypedDict):
    accountId: NotRequired[str]
    usage: NotRequired[list[UsageTypeDef]]


class AggregationResponseTypeDef(TypedDict):
    accountAggregation: NotRequired[AccountAggregationResponseTypeDef]
    amiAggregation: NotRequired[AmiAggregationResponseTypeDef]
    awsEcrContainerAggregation: NotRequired[AwsEcrContainerAggregationResponseTypeDef]
    ec2InstanceAggregation: NotRequired[Ec2InstanceAggregationResponseTypeDef]
    findingTypeAggregation: NotRequired[FindingTypeAggregationResponseTypeDef]
    imageLayerAggregation: NotRequired[ImageLayerAggregationResponseTypeDef]
    packageAggregation: NotRequired[PackageAggregationResponseTypeDef]
    repositoryAggregation: NotRequired[RepositoryAggregationResponseTypeDef]
    titleAggregation: NotRequired[TitleAggregationResponseTypeDef]
    lambdaLayerAggregation: NotRequired[LambdaLayerAggregationResponseTypeDef]
    lambdaFunctionAggregation: NotRequired[LambdaFunctionAggregationResponseTypeDef]
    codeRepositoryAggregation: NotRequired[CodeRepositoryAggregationResponseTypeDef]
    vmInstanceAggregation: NotRequired[VmInstanceAggregationResponseTypeDef]
    containerImageAggregation: NotRequired[ContainerImageAggregationResponseTypeDef]
    serverlessFunctionAggregation: NotRequired[ServerlessFunctionAggregationResponseTypeDef]


class AccountStateTypeDef(TypedDict):
    accountId: str
    state: StateTypeDef
    resourceState: ResourceStateTypeDef


class DisableResponseTypeDef(TypedDict):
    accounts: list[AccountTypeDef]
    failedAccounts: list[FailedAccountTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class EnableResponseTypeDef(TypedDict):
    accounts: list[AccountTypeDef]
    failedAccounts: list[FailedAccountTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class AmiConfigurationStateTypeDef(TypedDict):
    lastLaunchedWithin: NotRequired[AmiScanDurationType]
    createdWithin: NotRequired[AmiScanDurationType]
    scanModeConfiguration: NotRequired[AmiScanModeConfigurationOutputTypeDef]
    status: NotRequired[AmiConfigurationStatusType]
    updatedAt: NotRequired[datetime]


AmiScanModeConfigurationUnionTypeDef = Union[
    AmiScanModeConfigurationTypeDef, AmiScanModeConfigurationOutputTypeDef
]


class BatchAssociateCodeSecurityScanConfigurationRequestTypeDef(TypedDict):
    associateConfigurationRequests: Sequence[AssociateConfigurationRequestTypeDef]


class ListCodeSecurityScanConfigurationAssociationsResponseTypeDef(TypedDict):
    associations: list[CodeSecurityScanConfigurationAssociationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class BatchDisassociateCodeSecurityScanConfigurationRequestTypeDef(TypedDict):
    disassociateConfigurationRequests: Sequence[DisassociateConfigurationRequestTypeDef]


class BatchAssociateCodeSecurityScanConfigurationResponseTypeDef(TypedDict):
    failedAssociations: list[FailedAssociationResultTypeDef]
    successfulAssociations: list[SuccessfulAssociationResultTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class BatchDisassociateCodeSecurityScanConfigurationResponseTypeDef(TypedDict):
    failedAssociations: list[FailedAssociationResultTypeDef]
    successfulAssociations: list[SuccessfulAssociationResultTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ClusterMetadataTypeDef(TypedDict):
    awsEcsMetadataDetails: NotRequired[AwsEcsMetadataDetailsTypeDef]
    awsEksMetadataDetails: NotRequired[AwsEksMetadataDetailsTypeDef]


class ResourceDetailsTypeDef(TypedDict):
    awsEc2Instance: NotRequired[AwsEc2InstanceDetailsTypeDef]
    awsEcrContainerImage: NotRequired[AwsEcrContainerImageDetailsTypeDef]
    awsLambdaFunction: NotRequired[AwsLambdaFunctionDetailsTypeDef]
    codeRepository: NotRequired[CodeRepositoryDetailsTypeDef]
    machineImage: NotRequired[MachineImageDetailsTypeDef]
    vm: NotRequired[VmTypeDef]
    image: NotRequired[ImageTypeDef]
    serverlessFunction: NotRequired[ServerlessFunctionTypeDef]


class AzureProviderDetailCreateTypeDef(TypedDict):
    awsConfigConnectorArn: str
    scopeConfiguration: AzureScopeConfigurationInputTypeDef
    azureRegions: Sequence[str]
    autoInstallVMScanner: NotRequired[bool]


class AzureProviderDetailUpdateTypeDef(TypedDict):
    azureRegions: NotRequired[Sequence[str]]
    scopeConfiguration: NotRequired[AzureScopeConfigurationInputTypeDef]
    autoInstallVMScanner: NotRequired[bool]


class SendCisSessionTelemetryRequestTypeDef(TypedDict):
    scanJobId: str
    sessionToken: str
    messages: Sequence[CisSessionMessageTypeDef]


class ListCisScanResultsAggregatedByChecksResponseTypeDef(TypedDict):
    checkAggregations: list[CisCheckAggregationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListCisScanResultsAggregatedByTargetResourceResponseTypeDef(TypedDict):
    targetResourceAggregations: list[CisTargetResourceAggregationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListCisScansFilterCriteriaTypeDef(TypedDict):
    scanNameFilters: NotRequired[Sequence[CisStringFilterTypeDef]]
    targetResourceTagFilters: NotRequired[Sequence[TagFilterTypeDef]]
    targetResourceIdFilters: NotRequired[Sequence[CisStringFilterTypeDef]]
    scanStatusFilters: NotRequired[Sequence[CisScanStatusFilterTypeDef]]
    scanAtFilters: NotRequired[Sequence[CisDateFilterTypeDef]]
    scanConfigurationArnFilters: NotRequired[Sequence[CisStringFilterTypeDef]]
    scanArnFilters: NotRequired[Sequence[CisStringFilterTypeDef]]
    scheduledByFilters: NotRequired[Sequence[CisStringFilterTypeDef]]
    failedChecksFilters: NotRequired[Sequence[CisNumberFilterTypeDef]]
    targetAccountIdFilters: NotRequired[Sequence[CisStringFilterTypeDef]]


class CoverageFilterCriteriaTypeDef(TypedDict):
    scanStatusCode: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    scanStatusReason: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    accountId: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    resourceId: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    resourceType: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    scanType: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    ecrRepositoryName: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    ecrImageTags: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    ec2InstanceTags: NotRequired[Sequence[CoverageMapFilterTypeDef]]
    lambdaFunctionName: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    lambdaFunctionTags: NotRequired[Sequence[CoverageMapFilterTypeDef]]
    lambdaFunctionRuntime: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    machineImageTags: NotRequired[Sequence[CoverageMapFilterTypeDef]]
    lastScannedAt: NotRequired[Sequence[CoverageDateFilterTypeDef]]
    scanMode: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    imagePulledAt: NotRequired[Sequence[CoverageDateFilterTypeDef]]
    ecrImageLastInUseAt: NotRequired[Sequence[CoverageDateFilterTypeDef]]
    ecrImageInUseCount: NotRequired[Sequence[CoverageNumberFilterTypeDef]]
    codeRepositoryProjectName: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    codeRepositoryProviderType: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    codeRepositoryProviderTypeVisibility: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    lastScannedCommitId: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    cloudProvider: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    cloudProviderAccountId: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    cloudProviderRegion: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    cloudVmInstanceTags: NotRequired[Sequence[CoverageMapFilterTypeDef]]
    cloudContainerImageTags: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    cloudContainerRepositoryName: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    cloudContainerRegistryName: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    cloudServerlessFunctionName: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    cloudServerlessFunctionRuntime: NotRequired[Sequence[CoverageStringFilterTypeDef]]
    cloudServerlessFunctionTags: NotRequired[Sequence[CoverageMapFilterTypeDef]]
    cloudProviderOrgId: NotRequired[Sequence[CoverageStringFilterTypeDef]]


class AwsEcrContainerAggregationTypeDef(TypedDict):
    resourceIds: NotRequired[Sequence[StringFilterTypeDef]]
    imageShas: NotRequired[Sequence[StringFilterTypeDef]]
    repositories: NotRequired[Sequence[StringFilterTypeDef]]
    architectures: NotRequired[Sequence[StringFilterTypeDef]]
    imageTags: NotRequired[Sequence[StringFilterTypeDef]]
    sortOrder: NotRequired[SortOrderType]
    sortBy: NotRequired[AwsEcrContainerSortByType]
    lastInUseAt: NotRequired[Sequence[DateFilterTypeDef]]
    inUseCount: NotRequired[Sequence[NumberFilterTypeDef]]


DateFilterUnionTypeDef = Union[DateFilterTypeDef, DateFilterOutputTypeDef]


class ListCisScansResponseTypeDef(TypedDict):
    scans: list[CisScanTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class GetCisScanResultDetailsRequestPaginateTypeDef(TypedDict):
    scanArn: str
    targetResourceId: str
    accountId: str
    filterCriteria: NotRequired[CisScanResultDetailsFilterCriteriaTypeDef]
    sortBy: NotRequired[CisScanResultDetailsSortByType]
    sortOrder: NotRequired[CisSortOrderType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetCisScanResultDetailsRequestTypeDef(TypedDict):
    scanArn: str
    targetResourceId: str
    accountId: str
    filterCriteria: NotRequired[CisScanResultDetailsFilterCriteriaTypeDef]
    sortBy: NotRequired[CisScanResultDetailsSortByType]
    sortOrder: NotRequired[CisSortOrderType]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListCisScanResultsAggregatedByChecksRequestPaginateTypeDef(TypedDict):
    scanArn: str
    filterCriteria: NotRequired[CisScanResultsAggregatedByChecksFilterCriteriaTypeDef]
    sortBy: NotRequired[CisScanResultsAggregatedByChecksSortByType]
    sortOrder: NotRequired[CisSortOrderType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCisScanResultsAggregatedByChecksRequestTypeDef(TypedDict):
    scanArn: str
    filterCriteria: NotRequired[CisScanResultsAggregatedByChecksFilterCriteriaTypeDef]
    sortBy: NotRequired[CisScanResultsAggregatedByChecksSortByType]
    sortOrder: NotRequired[CisSortOrderType]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListCisScanResultsAggregatedByTargetResourceRequestPaginateTypeDef(TypedDict):
    scanArn: str
    filterCriteria: NotRequired[CisScanResultsAggregatedByTargetResourceFilterCriteriaTypeDef]
    sortBy: NotRequired[CisScanResultsAggregatedByTargetResourceSortByType]
    sortOrder: NotRequired[CisSortOrderType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCisScanResultsAggregatedByTargetResourceRequestTypeDef(TypedDict):
    scanArn: str
    filterCriteria: NotRequired[CisScanResultsAggregatedByTargetResourceFilterCriteriaTypeDef]
    sortBy: NotRequired[CisScanResultsAggregatedByTargetResourceSortByType]
    sortOrder: NotRequired[CisSortOrderType]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListCisScanConfigurationsRequestPaginateTypeDef(TypedDict):
    filterCriteria: NotRequired[ListCisScanConfigurationsFilterCriteriaTypeDef]
    sortBy: NotRequired[CisScanConfigurationsSortByType]
    sortOrder: NotRequired[CisSortOrderType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCisScanConfigurationsRequestTypeDef(TypedDict):
    filterCriteria: NotRequired[ListCisScanConfigurationsFilterCriteriaTypeDef]
    sortBy: NotRequired[CisScanConfigurationsSortByType]
    sortOrder: NotRequired[CisSortOrderType]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class CreateGitHubEnterpriseIntegrationDetailTypeDef(TypedDict):
    instanceUrl: str
    vpcConfiguration: NotRequired[CodeSecurityIntegrationVpcConfigurationUnionTypeDef]


class CreateGitLabSelfManagedIntegrationDetailTypeDef(TypedDict):
    instanceUrl: str
    accessToken: str
    vpcConfiguration: NotRequired[CodeSecurityIntegrationVpcConfigurationUnionTypeDef]


class GetCodeSecurityScanConfigurationResponseTypeDef(TypedDict):
    scanConfigurationArn: str
    name: str
    configuration: CodeSecurityScanConfigurationOutputTypeDef
    level: ConfigurationLevelType
    scopeSettings: ScopeSettingsTypeDef
    createdAt: datetime
    lastUpdatedAt: datetime
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class ListCodeSecurityScanConfigurationsResponseTypeDef(TypedDict):
    configurations: list[CodeSecurityScanConfigurationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


CodeSecurityScanConfigurationUnionTypeDef = Union[
    CodeSecurityScanConfigurationTypeDef, CodeSecurityScanConfigurationOutputTypeDef
]


class BatchGetCodeSnippetResponseTypeDef(TypedDict):
    codeSnippetResults: list[CodeSnippetResultTypeDef]
    errors: list[CodeSnippetErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ConnectorScanConfigurationItemTypeDef(TypedDict):
    awsConfigConnectorArn: str
    connectorArns: list[str]
    scanConfiguration: ConnectorScanConfigurationTypeDef


class UpdateConnectorScanConfigurationRequestTypeDef(TypedDict):
    awsConfigConnectorArn: str
    scanConfiguration: ConnectorScanConfigurationTypeDef


class ListConnectorsRequestPaginateTypeDef(TypedDict):
    filterCriteria: NotRequired[ConnectorFilterCriteriaTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListConnectorsRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    filterCriteria: NotRequired[ConnectorFilterCriteriaTypeDef]


class ListConnectorsRequestWaitExtraExtraTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    filterCriteria: NotRequired[ConnectorFilterCriteriaTypeDef]
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class ListConnectorsRequestWaitExtraTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    filterCriteria: NotRequired[ConnectorFilterCriteriaTypeDef]
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class ListConnectorsRequestWaitTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    filterCriteria: NotRequired[ConnectorFilterCriteriaTypeDef]
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class InspectorScoreDetailsTypeDef(TypedDict):
    adjustedCvss: NotRequired[CvssScoreDetailsTypeDef]


class ScheduleOutputTypeDef(TypedDict):
    oneTime: NotRequired[dict[str, Any]]
    daily: NotRequired[DailyScheduleTypeDef]
    weekly: NotRequired[WeeklyScheduleOutputTypeDef]
    monthly: NotRequired[MonthlyScheduleTypeDef]


class ScheduleTypeDef(TypedDict):
    oneTime: NotRequired[Mapping[str, Any]]
    daily: NotRequired[DailyScheduleTypeDef]
    weekly: NotRequired[WeeklyScheduleTypeDef]
    monthly: NotRequired[MonthlyScheduleTypeDef]


class BatchGetFindingDetailsResponseTypeDef(TypedDict):
    findingDetails: list[FindingDetailTypeDef]
    errors: list[FindingDetailsErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class SearchVulnerabilitiesResponseTypeDef(TypedDict):
    vulnerabilities: list[VulnerabilityTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class BatchGetFreeTrialInfoResponseTypeDef(TypedDict):
    accounts: list[FreeTrialAccountInfoTypeDef]
    failedAccounts: list[FreeTrialInfoErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GcpProviderDetailCreateTypeDef(TypedDict):
    awsConfigConnectorArn: str
    scopeConfiguration: GcpScopeConfigurationInputTypeDef
    gcpRegions: Sequence[str]
    autoInstallVMScanner: NotRequired[bool]


class GcpProviderDetailUpdateTypeDef(TypedDict):
    gcpRegions: NotRequired[Sequence[str]]
    scopeConfiguration: NotRequired[GcpScopeConfigurationInputTypeDef]
    autoInstallVMScanner: NotRequired[bool]


class ConnectorTypeDef(TypedDict):
    connectorArn: str
    provider: ConnectorCloudProviderType
    createdAt: datetime
    updatedAt: datetime
    name: NotRequired[str]
    description: NotRequired[str]
    enablementStatus: NotRequired[EnablementStatusType]
    enablementStatusReason: NotRequired[str]
    health: NotRequired[ConnectorHealthTypeDef]
    azureRegions: NotRequired[list[str]]
    awsConfigConnectorArn: NotRequired[str]
    scopeConfiguration: NotRequired[AzureScopeConfigurationTypeDef]
    tags: NotRequired[dict[str, str]]
    autoInstallVMScanner: NotRequired[bool]
    gcpRegions: NotRequired[list[str]]
    gcpScopeConfiguration: NotRequired[GcpScopeConfigurationTypeDef]


class NetworkReachabilityDetailsTypeDef(TypedDict):
    openPortRange: PortRangeTypeDef
    protocol: NetworkProtocolType
    networkPath: NetworkPathTypeDef


class FilterCriteriaOutputTypeDef(TypedDict):
    findingArn: NotRequired[list[StringFilterTypeDef]]
    awsAccountId: NotRequired[list[StringFilterTypeDef]]
    findingType: NotRequired[list[StringFilterTypeDef]]
    severity: NotRequired[list[StringFilterTypeDef]]
    firstObservedAt: NotRequired[list[DateFilterOutputTypeDef]]
    lastObservedAt: NotRequired[list[DateFilterOutputTypeDef]]
    updatedAt: NotRequired[list[DateFilterOutputTypeDef]]
    findingStatus: NotRequired[list[StringFilterTypeDef]]
    title: NotRequired[list[StringFilterTypeDef]]
    inspectorScore: NotRequired[list[NumberFilterTypeDef]]
    resourceType: NotRequired[list[StringFilterTypeDef]]
    resourceId: NotRequired[list[StringFilterTypeDef]]
    resourceTags: NotRequired[list[MapFilterTypeDef]]
    ec2InstanceImageId: NotRequired[list[StringFilterTypeDef]]
    ec2InstanceVpcId: NotRequired[list[StringFilterTypeDef]]
    ec2InstanceSubnetId: NotRequired[list[StringFilterTypeDef]]
    ecrImagePushedAt: NotRequired[list[DateFilterOutputTypeDef]]
    ecrImageArchitecture: NotRequired[list[StringFilterTypeDef]]
    ecrImageRegistry: NotRequired[list[StringFilterTypeDef]]
    ecrImageRepositoryName: NotRequired[list[StringFilterTypeDef]]
    ecrImageTags: NotRequired[list[StringFilterTypeDef]]
    ecrImageHash: NotRequired[list[StringFilterTypeDef]]
    ecrImageLastInUseAt: NotRequired[list[DateFilterOutputTypeDef]]
    ecrImageInUseCount: NotRequired[list[NumberFilterTypeDef]]
    portRange: NotRequired[list[PortRangeFilterTypeDef]]
    networkProtocol: NotRequired[list[StringFilterTypeDef]]
    componentId: NotRequired[list[StringFilterTypeDef]]
    componentType: NotRequired[list[StringFilterTypeDef]]
    vulnerabilityId: NotRequired[list[StringFilterTypeDef]]
    vulnerabilitySource: NotRequired[list[StringFilterTypeDef]]
    vendorSeverity: NotRequired[list[StringFilterTypeDef]]
    vulnerablePackages: NotRequired[list[PackageFilterTypeDef]]
    relatedVulnerabilities: NotRequired[list[StringFilterTypeDef]]
    fixAvailable: NotRequired[list[StringFilterTypeDef]]
    lambdaFunctionName: NotRequired[list[StringFilterTypeDef]]
    lambdaFunctionLayers: NotRequired[list[StringFilterTypeDef]]
    lambdaFunctionRuntime: NotRequired[list[StringFilterTypeDef]]
    lambdaFunctionLastModifiedAt: NotRequired[list[DateFilterOutputTypeDef]]
    lambdaFunctionExecutionRoleArn: NotRequired[list[StringFilterTypeDef]]
    exploitAvailable: NotRequired[list[StringFilterTypeDef]]
    codeVulnerabilityDetectorName: NotRequired[list[StringFilterTypeDef]]
    codeVulnerabilityDetectorTags: NotRequired[list[StringFilterTypeDef]]
    codeVulnerabilityFilePath: NotRequired[list[StringFilterTypeDef]]
    epssScore: NotRequired[list[NumberFilterTypeDef]]
    codeRepositoryProjectName: NotRequired[list[StringFilterTypeDef]]
    codeRepositoryProviderType: NotRequired[list[StringFilterTypeDef]]
    machineImageId: NotRequired[list[StringFilterTypeDef]]
    machineImageName: NotRequired[list[StringFilterTypeDef]]
    machineImageOwnerAccountId: NotRequired[list[StringFilterTypeDef]]
    machineImagePlatform: NotRequired[list[StringFilterTypeDef]]
    cloudProvider: NotRequired[list[StringFilterTypeDef]]
    cloudProviderRegion: NotRequired[list[StringFilterTypeDef]]
    cloudProviderAccountId: NotRequired[list[StringFilterTypeDef]]
    cloudProviderOrgId: NotRequired[list[StringFilterTypeDef]]
    cloudVmImageReference: NotRequired[list[StringFilterTypeDef]]
    cloudVmNetworkId: NotRequired[list[StringFilterTypeDef]]
    cloudVmSubnetIds: NotRequired[list[StringFilterTypeDef]]
    cloudImageRepositoryName: NotRequired[list[StringFilterTypeDef]]
    cloudImageRegistry: NotRequired[list[StringFilterTypeDef]]
    cloudImageDigest: NotRequired[list[StringFilterTypeDef]]
    cloudImageTags: NotRequired[list[StringFilterTypeDef]]
    cloudImagePushedAt: NotRequired[list[DateFilterOutputTypeDef]]
    cloudImageArchitecture: NotRequired[list[StringFilterTypeDef]]
    cloudImageLastInUseAt: NotRequired[list[DateFilterOutputTypeDef]]
    cloudImageInUseCount: NotRequired[list[NumberFilterTypeDef]]
    cloudServerlessFunctionName: NotRequired[list[StringFilterTypeDef]]
    cloudServerlessFunctionRuntime: NotRequired[list[StringFilterTypeDef]]
    cloudServerlessFunctionLastModifiedAt: NotRequired[list[DateFilterOutputTypeDef]]
    cloudServerlessFunctionExecutionRole: NotRequired[list[StringFilterTypeDef]]


class FilterCriteriaTypeDef(TypedDict):
    findingArn: NotRequired[Sequence[StringFilterTypeDef]]
    awsAccountId: NotRequired[Sequence[StringFilterTypeDef]]
    findingType: NotRequired[Sequence[StringFilterTypeDef]]
    severity: NotRequired[Sequence[StringFilterTypeDef]]
    firstObservedAt: NotRequired[Sequence[DateFilterTypeDef]]
    lastObservedAt: NotRequired[Sequence[DateFilterTypeDef]]
    updatedAt: NotRequired[Sequence[DateFilterTypeDef]]
    findingStatus: NotRequired[Sequence[StringFilterTypeDef]]
    title: NotRequired[Sequence[StringFilterTypeDef]]
    inspectorScore: NotRequired[Sequence[NumberFilterTypeDef]]
    resourceType: NotRequired[Sequence[StringFilterTypeDef]]
    resourceId: NotRequired[Sequence[StringFilterTypeDef]]
    resourceTags: NotRequired[Sequence[MapFilterTypeDef]]
    ec2InstanceImageId: NotRequired[Sequence[StringFilterTypeDef]]
    ec2InstanceVpcId: NotRequired[Sequence[StringFilterTypeDef]]
    ec2InstanceSubnetId: NotRequired[Sequence[StringFilterTypeDef]]
    ecrImagePushedAt: NotRequired[Sequence[DateFilterTypeDef]]
    ecrImageArchitecture: NotRequired[Sequence[StringFilterTypeDef]]
    ecrImageRegistry: NotRequired[Sequence[StringFilterTypeDef]]
    ecrImageRepositoryName: NotRequired[Sequence[StringFilterTypeDef]]
    ecrImageTags: NotRequired[Sequence[StringFilterTypeDef]]
    ecrImageHash: NotRequired[Sequence[StringFilterTypeDef]]
    ecrImageLastInUseAt: NotRequired[Sequence[DateFilterTypeDef]]
    ecrImageInUseCount: NotRequired[Sequence[NumberFilterTypeDef]]
    portRange: NotRequired[Sequence[PortRangeFilterTypeDef]]
    networkProtocol: NotRequired[Sequence[StringFilterTypeDef]]
    componentId: NotRequired[Sequence[StringFilterTypeDef]]
    componentType: NotRequired[Sequence[StringFilterTypeDef]]
    vulnerabilityId: NotRequired[Sequence[StringFilterTypeDef]]
    vulnerabilitySource: NotRequired[Sequence[StringFilterTypeDef]]
    vendorSeverity: NotRequired[Sequence[StringFilterTypeDef]]
    vulnerablePackages: NotRequired[Sequence[PackageFilterTypeDef]]
    relatedVulnerabilities: NotRequired[Sequence[StringFilterTypeDef]]
    fixAvailable: NotRequired[Sequence[StringFilterTypeDef]]
    lambdaFunctionName: NotRequired[Sequence[StringFilterTypeDef]]
    lambdaFunctionLayers: NotRequired[Sequence[StringFilterTypeDef]]
    lambdaFunctionRuntime: NotRequired[Sequence[StringFilterTypeDef]]
    lambdaFunctionLastModifiedAt: NotRequired[Sequence[DateFilterTypeDef]]
    lambdaFunctionExecutionRoleArn: NotRequired[Sequence[StringFilterTypeDef]]
    exploitAvailable: NotRequired[Sequence[StringFilterTypeDef]]
    codeVulnerabilityDetectorName: NotRequired[Sequence[StringFilterTypeDef]]
    codeVulnerabilityDetectorTags: NotRequired[Sequence[StringFilterTypeDef]]
    codeVulnerabilityFilePath: NotRequired[Sequence[StringFilterTypeDef]]
    epssScore: NotRequired[Sequence[NumberFilterTypeDef]]
    codeRepositoryProjectName: NotRequired[Sequence[StringFilterTypeDef]]
    codeRepositoryProviderType: NotRequired[Sequence[StringFilterTypeDef]]
    machineImageId: NotRequired[Sequence[StringFilterTypeDef]]
    machineImageName: NotRequired[Sequence[StringFilterTypeDef]]
    machineImageOwnerAccountId: NotRequired[Sequence[StringFilterTypeDef]]
    machineImagePlatform: NotRequired[Sequence[StringFilterTypeDef]]
    cloudProvider: NotRequired[Sequence[StringFilterTypeDef]]
    cloudProviderRegion: NotRequired[Sequence[StringFilterTypeDef]]
    cloudProviderAccountId: NotRequired[Sequence[StringFilterTypeDef]]
    cloudProviderOrgId: NotRequired[Sequence[StringFilterTypeDef]]
    cloudVmImageReference: NotRequired[Sequence[StringFilterTypeDef]]
    cloudVmNetworkId: NotRequired[Sequence[StringFilterTypeDef]]
    cloudVmSubnetIds: NotRequired[Sequence[StringFilterTypeDef]]
    cloudImageRepositoryName: NotRequired[Sequence[StringFilterTypeDef]]
    cloudImageRegistry: NotRequired[Sequence[StringFilterTypeDef]]
    cloudImageDigest: NotRequired[Sequence[StringFilterTypeDef]]
    cloudImageTags: NotRequired[Sequence[StringFilterTypeDef]]
    cloudImagePushedAt: NotRequired[Sequence[DateFilterTypeDef]]
    cloudImageArchitecture: NotRequired[Sequence[StringFilterTypeDef]]
    cloudImageLastInUseAt: NotRequired[Sequence[DateFilterTypeDef]]
    cloudImageInUseCount: NotRequired[Sequence[NumberFilterTypeDef]]
    cloudServerlessFunctionName: NotRequired[Sequence[StringFilterTypeDef]]
    cloudServerlessFunctionRuntime: NotRequired[Sequence[StringFilterTypeDef]]
    cloudServerlessFunctionLastModifiedAt: NotRequired[Sequence[DateFilterTypeDef]]
    cloudServerlessFunctionExecutionRole: NotRequired[Sequence[StringFilterTypeDef]]


class CodeRepositoryMetadataTypeDef(TypedDict):
    projectName: str
    providerType: str
    providerTypeVisibility: str
    integrationArn: NotRequired[str]
    lastScannedCommitId: NotRequired[str]
    scanConfiguration: NotRequired[ProjectCodeSecurityScanConfigurationTypeDef]
    onDemandScan: NotRequired[CodeRepositoryOnDemandScanTypeDef]


GetSbomExportResponseTypeDef = TypedDict(
    "GetSbomExportResponseTypeDef",
    {
        "reportId": str,
        "format": SbomReportFormatType,
        "status": ExternalReportStatusType,
        "errorCode": ReportingErrorCodeType,
        "errorMessage": str,
        "s3Destination": DestinationTypeDef,
        "filterCriteria": ResourceFilterCriteriaOutputTypeDef,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
ResourceFilterCriteriaUnionTypeDef = Union[
    ResourceFilterCriteriaTypeDef, ResourceFilterCriteriaOutputTypeDef
]


class StopCisSessionRequestTypeDef(TypedDict):
    scanJobId: str
    sessionToken: str
    message: StopCisSessionMessageTypeDef


class UpdateIntegrationDetailsTypeDef(TypedDict):
    gitlabSelfManaged: NotRequired[UpdateGitLabSelfManagedIntegrationDetailTypeDef]
    github: NotRequired[UpdateGitHubIntegrationDetailTypeDef]
    githubEnterpriseServer: NotRequired[UpdateGitHubEnterpriseServerIntegrationDetailTypeDef]


class ListUsageTotalsResponseTypeDef(TypedDict):
    totals: list[UsageTotalTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListFindingAggregationsResponseTypeDef(TypedDict):
    aggregationType: AggregationTypeType
    responses: list[AggregationResponseTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class BatchGetAccountStatusResponseTypeDef(TypedDict):
    accounts: list[AccountStateTypeDef]
    failedAccounts: list[FailedAccountTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GetConfigurationResponseTypeDef(TypedDict):
    ecrConfiguration: EcrConfigurationStateTypeDef
    ec2Configuration: Ec2ConfigurationStateTypeDef
    amiConfiguration: AmiConfigurationStateTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class AmiConfigurationTypeDef(TypedDict):
    scanModeConfiguration: AmiScanModeConfigurationUnionTypeDef
    lastLaunchedWithin: NotRequired[AmiScanDurationType]
    createdWithin: NotRequired[AmiScanDurationType]


class ClusterDetailsTypeDef(TypedDict):
    lastInUse: datetime
    clusterMetadata: ClusterMetadataTypeDef
    runningUnitCount: NotRequired[int]
    stoppedUnitCount: NotRequired[int]


ResourceTypeDef = TypedDict(
    "ResourceTypeDef",
    {
        "type": ResourceTypeType,
        "id": str,
        "partition": NotRequired[str],
        "region": NotRequired[str],
        "tags": NotRequired[dict[str, str]],
        "details": NotRequired[ResourceDetailsTypeDef],
        "provider": NotRequired[ProviderType],
        "providerAccountId": NotRequired[str],
        "providerOrgId": NotRequired[str],
    },
)


class ListCisScansRequestPaginateTypeDef(TypedDict):
    filterCriteria: NotRequired[ListCisScansFilterCriteriaTypeDef]
    detailLevel: NotRequired[ListCisScansDetailLevelType]
    sortBy: NotRequired[ListCisScansSortByType]
    sortOrder: NotRequired[CisSortOrderType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCisScansRequestTypeDef(TypedDict):
    filterCriteria: NotRequired[ListCisScansFilterCriteriaTypeDef]
    detailLevel: NotRequired[ListCisScansDetailLevelType]
    sortBy: NotRequired[ListCisScansSortByType]
    sortOrder: NotRequired[CisSortOrderType]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListCoverageRequestPaginateTypeDef(TypedDict):
    filterCriteria: NotRequired[CoverageFilterCriteriaTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCoverageRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    filterCriteria: NotRequired[CoverageFilterCriteriaTypeDef]


class ListCoverageStatisticsRequestPaginateTypeDef(TypedDict):
    filterCriteria: NotRequired[CoverageFilterCriteriaTypeDef]
    groupBy: NotRequired[GroupKeyType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCoverageStatisticsRequestTypeDef(TypedDict):
    filterCriteria: NotRequired[CoverageFilterCriteriaTypeDef]
    groupBy: NotRequired[GroupKeyType]
    nextToken: NotRequired[str]


class ContainerImageAggregationTypeDef(TypedDict):
    resourceIds: NotRequired[Sequence[StringFilterTypeDef]]
    imageDigests: NotRequired[Sequence[StringFilterTypeDef]]
    repositories: NotRequired[Sequence[StringFilterTypeDef]]
    registries: NotRequired[Sequence[StringFilterTypeDef]]
    architectures: NotRequired[Sequence[StringFilterTypeDef]]
    imageTags: NotRequired[Sequence[StringFilterTypeDef]]
    cloudProviders: NotRequired[Sequence[StringFilterTypeDef]]
    cloudPartitions: NotRequired[Sequence[StringFilterTypeDef]]
    cloudRegions: NotRequired[Sequence[StringFilterTypeDef]]
    cloudOrgIds: NotRequired[Sequence[StringFilterTypeDef]]
    cloudAccountIds: NotRequired[Sequence[StringFilterTypeDef]]
    lastInUseAt: NotRequired[Sequence[DateFilterUnionTypeDef]]
    inUseCount: NotRequired[Sequence[NumberFilterTypeDef]]
    sortOrder: NotRequired[SortOrderType]
    sortBy: NotRequired[ContainerImageSortByType]


class CreateIntegrationDetailTypeDef(TypedDict):
    gitlabSelfManaged: NotRequired[CreateGitLabSelfManagedIntegrationDetailTypeDef]
    githubEnterprise: NotRequired[CreateGitHubEnterpriseIntegrationDetailTypeDef]


class CreateCodeSecurityScanConfigurationRequestTypeDef(TypedDict):
    name: str
    level: ConfigurationLevelType
    configuration: CodeSecurityScanConfigurationUnionTypeDef
    scopeSettings: NotRequired[ScopeSettingsTypeDef]
    tags: NotRequired[Mapping[str, str]]


class UpdateCodeSecurityScanConfigurationRequestTypeDef(TypedDict):
    scanConfigurationArn: str
    configuration: CodeSecurityScanConfigurationUnionTypeDef


class ListConnectorScanConfigurationsResponseTypeDef(TypedDict):
    scanConfigurations: list[ConnectorScanConfigurationItemTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CisScanConfigurationTypeDef(TypedDict):
    scanConfigurationArn: str
    ownerId: NotRequired[str]
    scanName: NotRequired[str]
    securityLevel: NotRequired[CisSecurityLevelType]
    schedule: NotRequired[ScheduleOutputTypeDef]
    targets: NotRequired[CisTargetsTypeDef]
    tags: NotRequired[dict[str, str]]


ScheduleUnionTypeDef = Union[ScheduleTypeDef, ScheduleOutputTypeDef]


class ProviderDetailCreateTypeDef(TypedDict):
    azure: NotRequired[AzureProviderDetailCreateTypeDef]
    gcp: NotRequired[GcpProviderDetailCreateTypeDef]


class ProviderDetailUpdateTypeDef(TypedDict):
    azure: NotRequired[AzureProviderDetailUpdateTypeDef]
    gcp: NotRequired[GcpProviderDetailUpdateTypeDef]


class ListConnectorsResponseTypeDef(TypedDict):
    items: list[ConnectorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class FilterTypeDef(TypedDict):
    arn: str
    ownerId: str
    name: str
    criteria: FilterCriteriaOutputTypeDef
    action: FilterActionType
    createdAt: datetime
    updatedAt: datetime
    description: NotRequired[str]
    reason: NotRequired[str]
    tags: NotRequired[dict[str, str]]


class GetFindingsReportStatusResponseTypeDef(TypedDict):
    reportId: str
    status: ExternalReportStatusType
    errorCode: ReportingErrorCodeType
    errorMessage: str
    destination: DestinationTypeDef
    filterCriteria: FilterCriteriaOutputTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


FilterCriteriaUnionTypeDef = Union[FilterCriteriaTypeDef, FilterCriteriaOutputTypeDef]


class ResourceScanMetadataTypeDef(TypedDict):
    ecrRepository: NotRequired[EcrRepositoryMetadataTypeDef]
    ecrImage: NotRequired[EcrContainerImageMetadataTypeDef]
    ec2: NotRequired[Ec2MetadataTypeDef]
    lambdaFunction: NotRequired[LambdaFunctionMetadataTypeDef]
    codeRepository: NotRequired[CodeRepositoryMetadataTypeDef]
    vmInstance: NotRequired[VmInstanceMetadataTypeDef]
    containerImage: NotRequired[ContainerImageMetadataTypeDef]
    containerRepository: NotRequired[ContainerRepositoryMetadataTypeDef]
    containerRegistry: NotRequired[ContainerRegistryMetadataTypeDef]
    serverlessFunction: NotRequired[ServerlessFunctionMetadataTypeDef]
    machineImage: NotRequired[MachineImageMetadataTypeDef]


class CreateSbomExportRequestTypeDef(TypedDict):
    reportFormat: SbomReportFormatType
    s3Destination: DestinationTypeDef
    resourceFilterCriteria: NotRequired[ResourceFilterCriteriaUnionTypeDef]


class UpdateCodeSecurityIntegrationRequestTypeDef(TypedDict):
    integrationArn: str
    details: UpdateIntegrationDetailsTypeDef


class UpdateConfigurationRequestTypeDef(TypedDict):
    accountId: NotRequired[str]
    ecrConfiguration: NotRequired[EcrConfigurationTypeDef]
    ec2Configuration: NotRequired[Ec2ConfigurationTypeDef]
    amiConfiguration: NotRequired[AmiConfigurationTypeDef]
    updateConfigurationInheritance: NotRequired[UpdateConfigurationInheritanceTypeDef]


class ClusterInformationTypeDef(TypedDict):
    clusterArn: str
    clusterDetails: NotRequired[list[ClusterDetailsTypeDef]]


FindingTypeDef = TypedDict(
    "FindingTypeDef",
    {
        "findingArn": str,
        "awsAccountId": str,
        "type": FindingTypeType,
        "description": str,
        "remediation": RemediationTypeDef,
        "severity": SeverityType,
        "firstObservedAt": datetime,
        "lastObservedAt": datetime,
        "status": FindingStatusType,
        "resources": list[ResourceTypeDef],
        "title": NotRequired[str],
        "updatedAt": NotRequired[datetime],
        "inspectorScore": NotRequired[float],
        "inspectorScoreDetails": NotRequired[InspectorScoreDetailsTypeDef],
        "networkReachabilityDetails": NotRequired[NetworkReachabilityDetailsTypeDef],
        "packageVulnerabilityDetails": NotRequired[PackageVulnerabilityDetailsTypeDef],
        "fixAvailable": NotRequired[FixAvailableType],
        "exploitAvailable": NotRequired[ExploitAvailableType],
        "exploitabilityDetails": NotRequired[ExploitabilityDetailsTypeDef],
        "codeVulnerabilityDetails": NotRequired[CodeVulnerabilityDetailsTypeDef],
        "epss": NotRequired[EpssDetailsTypeDef],
    },
)


class AggregationRequestTypeDef(TypedDict):
    accountAggregation: NotRequired[AccountAggregationTypeDef]
    amiAggregation: NotRequired[AmiAggregationTypeDef]
    awsEcrContainerAggregation: NotRequired[AwsEcrContainerAggregationTypeDef]
    ec2InstanceAggregation: NotRequired[Ec2InstanceAggregationTypeDef]
    findingTypeAggregation: NotRequired[FindingTypeAggregationTypeDef]
    imageLayerAggregation: NotRequired[ImageLayerAggregationTypeDef]
    packageAggregation: NotRequired[PackageAggregationTypeDef]
    repositoryAggregation: NotRequired[RepositoryAggregationTypeDef]
    titleAggregation: NotRequired[TitleAggregationTypeDef]
    lambdaLayerAggregation: NotRequired[LambdaLayerAggregationTypeDef]
    lambdaFunctionAggregation: NotRequired[LambdaFunctionAggregationTypeDef]
    codeRepositoryAggregation: NotRequired[CodeRepositoryAggregationTypeDef]
    vmInstanceAggregation: NotRequired[VmInstanceAggregationTypeDef]
    containerImageAggregation: NotRequired[ContainerImageAggregationTypeDef]
    serverlessFunctionAggregation: NotRequired[ServerlessFunctionAggregationTypeDef]


CreateCodeSecurityIntegrationRequestTypeDef = TypedDict(
    "CreateCodeSecurityIntegrationRequestTypeDef",
    {
        "name": str,
        "type": IntegrationTypeType,
        "details": NotRequired[CreateIntegrationDetailTypeDef],
        "tags": NotRequired[Mapping[str, str]],
    },
)


class ListCisScanConfigurationsResponseTypeDef(TypedDict):
    scanConfigurations: list[CisScanConfigurationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateCisScanConfigurationRequestTypeDef(TypedDict):
    scanName: str
    securityLevel: CisSecurityLevelType
    schedule: ScheduleUnionTypeDef
    targets: CreateCisTargetsTypeDef
    tags: NotRequired[Mapping[str, str]]


class UpdateCisScanConfigurationRequestTypeDef(TypedDict):
    scanConfigurationArn: str
    scanName: NotRequired[str]
    securityLevel: NotRequired[CisSecurityLevelType]
    schedule: NotRequired[ScheduleUnionTypeDef]
    targets: NotRequired[UpdateCisTargetsTypeDef]


class CreateConnectorRequestTypeDef(TypedDict):
    name: str
    provider: ConnectorCloudProviderType
    providerDetail: ProviderDetailCreateTypeDef
    clientToken: NotRequired[str]
    description: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class UpdateConnectorRequestTypeDef(TypedDict):
    connectorArn: str
    description: NotRequired[str]
    providerDetail: NotRequired[ProviderDetailUpdateTypeDef]


class ListFiltersResponseTypeDef(TypedDict):
    filters: list[FilterTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateFilterRequestTypeDef(TypedDict):
    action: FilterActionType
    filterCriteria: FilterCriteriaUnionTypeDef
    name: str
    description: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]
    reason: NotRequired[str]


class CreateFindingsReportRequestTypeDef(TypedDict):
    reportFormat: ReportFormatType
    s3Destination: DestinationTypeDef
    filterCriteria: NotRequired[FilterCriteriaUnionTypeDef]


class ListFindingsRequestPaginateTypeDef(TypedDict):
    filterCriteria: NotRequired[FilterCriteriaUnionTypeDef]
    sortCriteria: NotRequired[SortCriteriaTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListFindingsRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    filterCriteria: NotRequired[FilterCriteriaUnionTypeDef]
    sortCriteria: NotRequired[SortCriteriaTypeDef]


class UpdateFilterRequestTypeDef(TypedDict):
    filterArn: str
    action: NotRequired[FilterActionType]
    description: NotRequired[str]
    filterCriteria: NotRequired[FilterCriteriaUnionTypeDef]
    name: NotRequired[str]
    reason: NotRequired[str]


class CoveredResourceTypeDef(TypedDict):
    resourceType: CoverageResourceTypeType
    resourceId: str
    accountId: str
    scanType: ScanTypeType
    scanStatus: NotRequired[ScanStatusTypeDef]
    resourceMetadata: NotRequired[ResourceScanMetadataTypeDef]
    lastScannedAt: NotRequired[datetime]
    scanMode: NotRequired[ScanModeType]
    provider: NotRequired[ProviderType]
    providerAccountId: NotRequired[str]
    providerOrgId: NotRequired[str]
    providerRegion: NotRequired[str]
    providerPartition: NotRequired[str]


class GetClustersForImageResponseTypeDef(TypedDict):
    cluster: list[ClusterInformationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListFindingsResponseTypeDef(TypedDict):
    findings: list[FindingTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListFindingAggregationsRequestPaginateTypeDef(TypedDict):
    aggregationType: AggregationTypeType
    accountIds: NotRequired[Sequence[StringFilterTypeDef]]
    aggregationRequest: NotRequired[AggregationRequestTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListFindingAggregationsRequestTypeDef(TypedDict):
    aggregationType: AggregationTypeType
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]
    accountIds: NotRequired[Sequence[StringFilterTypeDef]]
    aggregationRequest: NotRequired[AggregationRequestTypeDef]


class ListCoverageResponseTypeDef(TypedDict):
    coveredResources: list[CoveredResourceTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]
