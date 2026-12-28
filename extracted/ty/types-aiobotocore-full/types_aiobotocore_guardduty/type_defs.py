"""
Type annotations for guardduty service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_guardduty/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_guardduty.type_defs import AcceptAdministratorInvitationRequestTypeDef

    data: AcceptAdministratorInvitationRequestTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Union

from .literals import (
    ActionPriorityType,
    AdminStatusType,
    AnalysisTypeType,
    AssociationModeType,
    AttackPhaseNameType,
    AutoEnableMembersType,
    ClusterStatusType,
    ConfidenceLevelType,
    ConfidenceType,
    ContentPolicyFilterActionType,
    ContentPolicyFilterTypeType,
    CorrelationReasonType,
    CoverageFilterCriterionKeyType,
    CoverageSortKeyType,
    CoverageStatisticsTypeType,
    CoverageStatusType,
    CriterionKeyType,
    DataSourceStatusType,
    DataSourceType,
    DefenseTacticType,
    DetectionRuleConfigurationStatusType,
    DetectionRuleDataSourceType,
    DetectionRuleFilterConditionType,
    DetectionRuleSeverityType,
    DetectionSourceType,
    DetectorFeatureResultType,
    DetectorFeatureType,
    DetectorStatusType,
    DispositionType,
    DistributionDimensionType,
    EbsSnapshotPreservationType,
    EcsClusterStatusType,
    EcsLaunchTypeType,
    FeatureAdditionalConfigurationType,
    FeatureStatusType,
    FeedbackType,
    FetchCriterionConditionType,
    FetchTypeType,
    FetchVerdictType,
    FilterActionType,
    FilterFieldNameType,
    FindingPublishingFrequencyType,
    FindingResourceTypeType,
    FreeTrialFeatureResultType,
    GroupByTypeType,
    GuardrailActionType,
    GuardrailSourceType,
    IndicatorTypeType,
    InvestigationDetectorFeatureType,
    InvestigationFilterCriterionKeyType,
    InvestigationIndicatorTypeType,
    InvestigationResourceTypeType,
    InvestigationSortFieldType,
    InvestigationStatusType,
    InvestigationTypeType,
    IpSetFormatType,
    IpSetStatusType,
    KubernetesResourcesTypesType,
    ListMalwareScansCriterionKeyType,
    MalwareProtectionPlanStatusType,
    MalwareProtectionPlanTaggingActionStatusType,
    MalwareProtectionResourceTypeType,
    MalwareProtectionScanStatusType,
    MalwareProtectionScanTypeType,
    ManagementTypeType,
    MfaStatusType,
    NetworkDirectionType,
    ObservationTypeType,
    OrderByType,
    OrgFeatureAdditionalConfigurationType,
    OrgFeatureStatusType,
    OrgFeatureType,
    ProfileSubtypeType,
    ProfileTypeType,
    PublicAccessStatusType,
    PublicAclIgnoreBehaviorType,
    PublicBucketRestrictBehaviorType,
    PublishingStatusType,
    RecommendationCategoryType,
    RecordTypeType,
    ResourceTypeType,
    RiskLevelType,
    ScanCategoryType,
    ScanResultStatusType,
    ScanResultType,
    ScanStatusReasonType,
    ScanStatusType,
    ScanTypeType,
    SignalTypeType,
    SummaryFormatType,
    ThreatConfidenceType,
    ThreatEntitySetFormatType,
    ThreatEntitySetStatusType,
    ThreatIntelSetFormatType,
    ThreatIntelSetStatusType,
    TimeGranularityType,
    TriggerTypeType,
    TrustedEntitySetFormatType,
    TrustedEntitySetStatusType,
    UsageFeatureType,
    UsageStatisticTypeType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AcceptAdministratorInvitationRequestTypeDef",
    "AcceptInvitationRequestTypeDef",
    "AccessControlListTypeDef",
    "AccessKeyDetailsTypeDef",
    "AccessKeyTypeDef",
    "AccountAffectedResourceTypeDef",
    "AccountAnalysisTypeDef",
    "AccountDetailTypeDef",
    "AccountFreeTrialInfoTypeDef",
    "AccountLevelPermissionsTypeDef",
    "AccountOverviewTypeDef",
    "AccountStatisticsTypeDef",
    "AccountSummaryTypeDef",
    "AccountTypeDef",
    "ActionTypeDef",
    "ActivityTypeDef",
    "ActivityWindowTypeDef",
    "ActorProcessTypeDef",
    "ActorTypeDef",
    "AdditionalInfoTypeDef",
    "AddonDetailsTypeDef",
    "AdminAccountTypeDef",
    "AdministratorTypeDef",
    "AffectedResourceTypeDef",
    "AgentDetailsTypeDef",
    "AnalysisRecordTypeDef",
    "AnomalyObjectTypeDef",
    "AnomalyTypeDef",
    "AnomalyUnusualTypeDef",
    "ApiCallTypeDef",
    "ArchiveDistributionTypeDef",
    "ArchiveFindingsRequestTypeDef",
    "AssociationDetailTypeDef",
    "AssociationSummaryTypeDef",
    "AttackPhaseTypeDef",
    "AttackTypeDef",
    "AutonomousSystemTypeDef",
    "AutoscalingAutoScalingGroupTypeDef",
    "AwsApiCallActionTypeDef",
    "BaselineTypeDef",
    "BedrockGuardrailDetailsTypeDef",
    "BedrockGuardrailResourceTypeDef",
    "BedrockGuardrailTypeDef",
    "BlockPublicAccessTypeDef",
    "BucketLevelPermissionsTypeDef",
    "BucketPolicyTypeDef",
    "CityTypeDef",
    "CloudDetailsTypeDef",
    "CloudTrailConfigurationResultTypeDef",
    "CloudformationStackTypeDef",
    "ConditionOutputTypeDef",
    "ConditionTypeDef",
    "ContainerFindingResourceTypeDef",
    "ContainerInstanceDetailsTypeDef",
    "ContainerTypeDef",
    "ContentPolicyFilterTypeDef",
    "ContinuousScanDetailsTypeDef",
    "CorrelatedFindingTypeDef",
    "CountermeasureActionTypeDef",
    "CountermeasureTypeDef",
    "CountryTypeDef",
    "CoverageEc2InstanceDetailsTypeDef",
    "CoverageEcsClusterDetailsTypeDef",
    "CoverageEksClusterDetailsTypeDef",
    "CoverageFilterConditionTypeDef",
    "CoverageFilterCriteriaTypeDef",
    "CoverageFilterCriterionTypeDef",
    "CoverageResourceDetailsTypeDef",
    "CoverageResourceTypeDef",
    "CoverageSortCriteriaTypeDef",
    "CoverageStatisticsTypeDef",
    "CreateCustomDetectionRuleAssociationRequestTypeDef",
    "CreateCustomDetectionRuleAssociationResponseTypeDef",
    "CreateCustomDetectionRuleOrgConfigurationRequestTypeDef",
    "CreateDetectorRequestTypeDef",
    "CreateDetectorResponseTypeDef",
    "CreateFilterRequestTypeDef",
    "CreateFilterResponseTypeDef",
    "CreateIPSetRequestTypeDef",
    "CreateIPSetResponseTypeDef",
    "CreateInvestigationRequestTypeDef",
    "CreateInvestigationResponseTypeDef",
    "CreateMalwareProtectionPlanRequestTypeDef",
    "CreateMalwareProtectionPlanResponseTypeDef",
    "CreateMembersRequestTypeDef",
    "CreateMembersResponseTypeDef",
    "CreateProtectedResourceOutputTypeDef",
    "CreateProtectedResourceTypeDef",
    "CreateProtectedResourceUnionTypeDef",
    "CreatePublishingDestinationRequestTypeDef",
    "CreatePublishingDestinationResponseTypeDef",
    "CreateS3BucketResourceOutputTypeDef",
    "CreateS3BucketResourceTypeDef",
    "CreateSampleFindingsRequestTypeDef",
    "CreateThreatEntitySetRequestTypeDef",
    "CreateThreatEntitySetResponseTypeDef",
    "CreateThreatIntelSetRequestTypeDef",
    "CreateThreatIntelSetResponseTypeDef",
    "CreateTrustedEntitySetRequestTypeDef",
    "CreateTrustedEntitySetResponseTypeDef",
    "DNSLogsConfigurationResultTypeDef",
    "DataSourceConfigurationsResultTypeDef",
    "DataSourceConfigurationsTypeDef",
    "DataSourceFreeTrialTypeDef",
    "DataSourcesFreeTrialTypeDef",
    "DateStatisticsTypeDef",
    "DeclineInvitationsRequestTypeDef",
    "DeclineInvitationsResponseTypeDef",
    "DefaultServerSideEncryptionTypeDef",
    "DeleteCustomDetectionRuleAssociationRequestTypeDef",
    "DeleteCustomDetectionRuleOrgConfigurationRequestTypeDef",
    "DeleteDetectorRequestTypeDef",
    "DeleteFilterRequestTypeDef",
    "DeleteIPSetRequestTypeDef",
    "DeleteInvitationsRequestTypeDef",
    "DeleteInvitationsResponseTypeDef",
    "DeleteMalwareProtectionPlanRequestTypeDef",
    "DeleteMembersRequestTypeDef",
    "DeleteMembersResponseTypeDef",
    "DeletePublishingDestinationRequestTypeDef",
    "DeleteThreatEntitySetRequestTypeDef",
    "DeleteThreatIntelSetRequestTypeDef",
    "DeleteTrustedEntitySetRequestTypeDef",
    "DescribeMalwareScansRequestPaginateTypeDef",
    "DescribeMalwareScansRequestTypeDef",
    "DescribeMalwareScansResponseTypeDef",
    "DescribeOrganizationConfigurationRequestTypeDef",
    "DescribeOrganizationConfigurationResponseTypeDef",
    "DescribePublishingDestinationRequestTypeDef",
    "DescribePublishingDestinationResponseTypeDef",
    "DestinationPropertiesTypeDef",
    "DestinationTypeDef",
    "DetectionCoverageTypeDef",
    "DetectionRuleEc2RequirementsTypeDef",
    "DetectionRuleEcsFargateRequirementsTypeDef",
    "DetectionRuleEksRequirementsTypeDef",
    "DetectionRuleFilterTypeDef",
    "DetectionRuleOrgConfigurationSummaryTypeDef",
    "DetectionRuleOrgConfigurationTypeDef",
    "DetectionRuleRuntimeMonitoringDetailsTypeDef",
    "DetectionRuleRuntimePlatformsTypeDef",
    "DetectionTypeDef",
    "DetectorAdditionalConfigurationResultTypeDef",
    "DetectorAdditionalConfigurationTypeDef",
    "DetectorFeatureConfigurationResultTypeDef",
    "DetectorFeatureConfigurationTypeDef",
    "DisableOrganizationAdminAccountRequestTypeDef",
    "DisassociateFromAdministratorAccountRequestTypeDef",
    "DisassociateFromMasterAccountRequestTypeDef",
    "DisassociateMembersRequestTypeDef",
    "DisassociateMembersResponseTypeDef",
    "DistributionTypeDef",
    "DnsContextTypeDef",
    "DnsRequestActionTypeDef",
    "DomainDetailsTypeDef",
    "EbsSnapshotDetailsTypeDef",
    "EbsSnapshotTypeDef",
    "EbsVolumeDetailsTypeDef",
    "EbsVolumeScanDetailsTypeDef",
    "EbsVolumesResultTypeDef",
    "Ec2ImageDetailsTypeDef",
    "Ec2ImageTypeDef",
    "Ec2InstanceTypeDef",
    "Ec2LaunchTemplateTypeDef",
    "Ec2NetworkInterfaceTypeDef",
    "Ec2VpcTypeDef",
    "EcsClusterDetailsTypeDef",
    "EcsClusterTypeDef",
    "EcsTaskDetailsTypeDef",
    "EcsTaskTypeDef",
    "EksClusterDetailsTypeDef",
    "EksClusterTypeDef",
    "EmptyResponseMetadataTypeDef",
    "EnableOrganizationAdminAccountRequestTypeDef",
    "EnrichmentTypeDef",
    "EvidenceTypeDef",
    "FargateDetailsTypeDef",
    "FetchCriterionTypeDef",
    "FetchQueryTypeDef",
    "FetchRecordTypeDef",
    "FetchResultTypeDef",
    "FetchTimeWindowTypeDef",
    "FilterConditionTypeDef",
    "FilterCriteriaTypeDef",
    "FilterCriterionTypeDef",
    "FindingCriteriaOutputTypeDef",
    "FindingCriteriaTypeDef",
    "FindingCriteriaUnionTypeDef",
    "FindingDetailTypeDef",
    "FindingReferenceTypeDef",
    "FindingStatisticsTypeDef",
    "FindingTypeClassificationTypeDef",
    "FindingTypeCountTypeDef",
    "FindingTypeDef",
    "FindingTypeDocumentationTypeDef",
    "FindingTypeStatisticsTypeDef",
    "FindingsSummaryTypeDef",
    "FlowLogsConfigurationResultTypeDef",
    "FreeTrialFeatureConfigurationResultTypeDef",
    "GeoLocationTypeDef",
    "GetAdministratorAccountRequestTypeDef",
    "GetAdministratorAccountResponseTypeDef",
    "GetCoverageStatisticsRequestTypeDef",
    "GetCoverageStatisticsResponseTypeDef",
    "GetCustomDetectionRuleAssociationRequestTypeDef",
    "GetCustomDetectionRuleAssociationResponseTypeDef",
    "GetCustomDetectionRuleOrgConfigurationRequestTypeDef",
    "GetCustomDetectionRuleOrgConfigurationResponseTypeDef",
    "GetCustomDetectionRuleRequestTypeDef",
    "GetCustomDetectionRuleResponseTypeDef",
    "GetDetectorRequestTypeDef",
    "GetDetectorResponseTypeDef",
    "GetFilterRequestTypeDef",
    "GetFilterResponseTypeDef",
    "GetFindingsRequestTypeDef",
    "GetFindingsResponseTypeDef",
    "GetFindingsStatisticsRequestTypeDef",
    "GetFindingsStatisticsResponseTypeDef",
    "GetIPSetRequestTypeDef",
    "GetIPSetResponseTypeDef",
    "GetInvestigationRequestTypeDef",
    "GetInvestigationResponseTypeDef",
    "GetInvitationsCountResponseTypeDef",
    "GetMalwareProtectionPlanRequestTypeDef",
    "GetMalwareProtectionPlanResponseTypeDef",
    "GetMalwareScanRequestTypeDef",
    "GetMalwareScanResponseTypeDef",
    "GetMalwareScanResultDetailsTypeDef",
    "GetMalwareScanSettingsRequestTypeDef",
    "GetMalwareScanSettingsResponseTypeDef",
    "GetMasterAccountRequestTypeDef",
    "GetMasterAccountResponseTypeDef",
    "GetMemberDetectorsRequestTypeDef",
    "GetMemberDetectorsResponseTypeDef",
    "GetMembersRequestTypeDef",
    "GetMembersResponseTypeDef",
    "GetOrganizationStatisticsResponseTypeDef",
    "GetRemainingFreeTrialDaysRequestTypeDef",
    "GetRemainingFreeTrialDaysResponseTypeDef",
    "GetThreatEntitySetRequestTypeDef",
    "GetThreatEntitySetResponseTypeDef",
    "GetThreatIntelSetRequestTypeDef",
    "GetThreatIntelSetResponseTypeDef",
    "GetTrustedEntitySetRequestTypeDef",
    "GetTrustedEntitySetResponseTypeDef",
    "GetUsageStatisticsRequestTypeDef",
    "GetUsageStatisticsResponseTypeDef",
    "HighestSeverityThreatDetailsTypeDef",
    "HostPathTypeDef",
    "IamInstanceProfileTypeDef",
    "IamInstanceProfileV2TypeDef",
    "ImpersonatedUserTypeDef",
    "IncrementalScanDetailsTypeDef",
    "IndicatorTypeDef",
    "InstanceDetailsTypeDef",
    "InvestigationAccountAnalysisTypeDef",
    "InvestigationActorTypeDef",
    "InvestigationDetectorFeatureConfigurationTypeDef",
    "InvestigationEc2InstanceTypeDef",
    "InvestigationEcsClusterTypeDef",
    "InvestigationEksClusterTypeDef",
    "InvestigationFilterConditionTypeDef",
    "InvestigationFilterCriteriaTypeDef",
    "InvestigationIndicatorTypeDef",
    "InvestigationKubernetesWorkloadTypeDef",
    "InvestigationMalwareScanTypeDef",
    "InvestigationMetadataTypeDef",
    "InvestigationRecordTypeDef",
    "InvestigationResourceDataTypeDef",
    "InvestigationResourceTypeDef",
    "InvestigationScopeTypeDef",
    "InvestigationSortCriteriaTypeDef",
    "InvestigationSummaryDataTypeDef",
    "InvestigationSummaryTypeDef",
    "InvestigationThreatAssessmentTypeDef",
    "InvestigationTypeDef",
    "InvitationTypeDef",
    "InviteMembersRequestTypeDef",
    "InviteMembersResponseTypeDef",
    "ItemDetailsTypeDef",
    "ItemPathTypeDef",
    "KeyObservationsTypeDef",
    "KubernetesActivityTypeDef",
    "KubernetesAnomalyTypeDef",
    "KubernetesApiCallActionTypeDef",
    "KubernetesApiCallTypeDef",
    "KubernetesAuditLogsConfigurationResultTypeDef",
    "KubernetesAuditLogsConfigurationTypeDef",
    "KubernetesConfigurationResultTypeDef",
    "KubernetesConfigurationTypeDef",
    "KubernetesDataSourceFreeTrialTypeDef",
    "KubernetesDetailsTypeDef",
    "KubernetesPermissionCheckedDetailsTypeDef",
    "KubernetesPolicyViolationTypeDef",
    "KubernetesRoleBindingDetailsTypeDef",
    "KubernetesRoleDetailsTypeDef",
    "KubernetesUserDetailsTypeDef",
    "KubernetesWorkloadDetailsTypeDef",
    "KubernetesWorkloadTypeDef",
    "LambdaDetailsTypeDef",
    "LambdaFunctionTypeDef",
    "LineageObjectTypeDef",
    "ListCoverageRequestPaginateTypeDef",
    "ListCoverageRequestTypeDef",
    "ListCoverageResponseTypeDef",
    "ListCustomDetectionRuleAssociationsRequestPaginateTypeDef",
    "ListCustomDetectionRuleAssociationsRequestTypeDef",
    "ListCustomDetectionRuleAssociationsResponseTypeDef",
    "ListCustomDetectionRuleOrgConfigurationsRequestPaginateTypeDef",
    "ListCustomDetectionRuleOrgConfigurationsRequestTypeDef",
    "ListCustomDetectionRuleOrgConfigurationsResponseTypeDef",
    "ListCustomDetectionRulesRequestPaginateTypeDef",
    "ListCustomDetectionRulesRequestTypeDef",
    "ListCustomDetectionRulesResponseTypeDef",
    "ListDetectorsRequestPaginateTypeDef",
    "ListDetectorsRequestTypeDef",
    "ListDetectorsResponseTypeDef",
    "ListFiltersRequestPaginateTypeDef",
    "ListFiltersRequestTypeDef",
    "ListFiltersResponseTypeDef",
    "ListFindingsRequestPaginateTypeDef",
    "ListFindingsRequestTypeDef",
    "ListFindingsResponseTypeDef",
    "ListIPSetsRequestPaginateTypeDef",
    "ListIPSetsRequestTypeDef",
    "ListIPSetsResponseTypeDef",
    "ListInvestigationRecordsRequestPaginateTypeDef",
    "ListInvestigationRecordsRequestTypeDef",
    "ListInvestigationRecordsResponseTypeDef",
    "ListInvestigationsRequestPaginateTypeDef",
    "ListInvestigationsRequestTypeDef",
    "ListInvestigationsResponseTypeDef",
    "ListInvitationsRequestPaginateTypeDef",
    "ListInvitationsRequestTypeDef",
    "ListInvitationsResponseTypeDef",
    "ListMalwareProtectionPlansRequestTypeDef",
    "ListMalwareProtectionPlansResponseTypeDef",
    "ListMalwareScansFilterCriteriaTypeDef",
    "ListMalwareScansFilterCriterionTypeDef",
    "ListMalwareScansRequestPaginateTypeDef",
    "ListMalwareScansRequestTypeDef",
    "ListMalwareScansResponseTypeDef",
    "ListMembersRequestPaginateTypeDef",
    "ListMembersRequestTypeDef",
    "ListMembersResponseTypeDef",
    "ListOrganizationAdminAccountsRequestPaginateTypeDef",
    "ListOrganizationAdminAccountsRequestTypeDef",
    "ListOrganizationAdminAccountsResponseTypeDef",
    "ListPublishingDestinationsRequestTypeDef",
    "ListPublishingDestinationsResponseTypeDef",
    "ListTagsForResourceRequestTypeDef",
    "ListTagsForResourceResponseTypeDef",
    "ListThreatEntitySetsRequestPaginateTypeDef",
    "ListThreatEntitySetsRequestTypeDef",
    "ListThreatEntitySetsResponseTypeDef",
    "ListThreatIntelSetsRequestPaginateTypeDef",
    "ListThreatIntelSetsRequestTypeDef",
    "ListThreatIntelSetsResponseTypeDef",
    "ListTrustedEntitySetsRequestPaginateTypeDef",
    "ListTrustedEntitySetsRequestTypeDef",
    "ListTrustedEntitySetsResponseTypeDef",
    "LocalIpDetailsTypeDef",
    "LocalPortDetailsTypeDef",
    "LoginAttributeTypeDef",
    "MalwareProtectionConfigurationResultTypeDef",
    "MalwareProtectionConfigurationTypeDef",
    "MalwareProtectionDataSourceFreeTrialTypeDef",
    "MalwareProtectionFindingsScanConfigurationTypeDef",
    "MalwareProtectionPlanActionsTypeDef",
    "MalwareProtectionPlanStatusReasonTypeDef",
    "MalwareProtectionPlanSummaryTypeDef",
    "MalwareProtectionPlanTaggingActionTypeDef",
    "MalwareScanDetailsTypeDef",
    "MalwareScanTypeDef",
    "MalwareThreatTypeDef",
    "MasterTypeDef",
    "MemberAccountRankingTypeDef",
    "MemberAdditionalConfigurationResultTypeDef",
    "MemberAdditionalConfigurationTypeDef",
    "MemberDataSourceConfigurationTypeDef",
    "MemberFeaturesConfigurationResultTypeDef",
    "MemberFeaturesConfigurationTypeDef",
    "MemberTypeDef",
    "MetadataRecordTypeDef",
    "ModelDetailTypeDef",
    "NetworkActivityTypeDef",
    "NetworkAnomalyTypeDef",
    "NetworkConnectionActionTypeDef",
    "NetworkConnectionTypeDef",
    "NetworkCountsTypeDef",
    "NetworkEndpointTypeDef",
    "NetworkGeoLocationTypeDef",
    "NetworkInterfaceTypeDef",
    "NetworkPortsTypeDef",
    "NetworkTrafficTypeDef",
    "ObservationRecordTypeDef",
    "ObservationsTypeDef",
    "ObservedFindingTypeTypeDef",
    "OrganizationAdditionalConfigurationResultTypeDef",
    "OrganizationAdditionalConfigurationTypeDef",
    "OrganizationAnalysisTypeDef",
    "OrganizationDataSourceConfigurationsResultTypeDef",
    "OrganizationDataSourceConfigurationsTypeDef",
    "OrganizationDetailsTypeDef",
    "OrganizationEbsVolumesResultTypeDef",
    "OrganizationEbsVolumesTypeDef",
    "OrganizationFeatureConfigurationResultTypeDef",
    "OrganizationFeatureConfigurationTypeDef",
    "OrganizationFeatureStatisticsAdditionalConfigurationTypeDef",
    "OrganizationFeatureStatisticsTypeDef",
    "OrganizationFindingsSummaryTypeDef",
    "OrganizationKubernetesAuditLogsConfigurationResultTypeDef",
    "OrganizationKubernetesAuditLogsConfigurationTypeDef",
    "OrganizationKubernetesConfigurationResultTypeDef",
    "OrganizationKubernetesConfigurationTypeDef",
    "OrganizationMalwareProtectionConfigurationResultTypeDef",
    "OrganizationMalwareProtectionConfigurationTypeDef",
    "OrganizationS3LogsConfigurationResultTypeDef",
    "OrganizationS3LogsConfigurationTypeDef",
    "OrganizationScanEc2InstanceWithFindingsResultTypeDef",
    "OrganizationScanEc2InstanceWithFindingsTypeDef",
    "OrganizationStatisticsTypeDef",
    "OrganizationTypeDef",
    "OwnerTypeDef",
    "PaginatorConfigTypeDef",
    "PermissionConfigurationTypeDef",
    "PortProbeActionTypeDef",
    "PortProbeDetailTypeDef",
    "PrivateIpAddressDetailsTypeDef",
    "ProcessDetailsTypeDef",
    "ProcessTypeDef",
    "ProductCodeTypeDef",
    "ProductTypeDef",
    "ProtectionPlanTypeDef",
    "PublicAccessConfigurationTypeDef",
    "PublicAccessTypeDef",
    "QueryTimeWindowTypeDef",
    "RdsDbInstanceDetailsTypeDef",
    "RdsDbInstanceTypeDef",
    "RdsDbUserDetailsTypeDef",
    "RdsDbUserTypeDef",
    "RdsLimitlessDbDetailsTypeDef",
    "RdsLoginActivityTypeDef",
    "RdsLoginAttemptActionTypeDef",
    "RecommendationTypeDef",
    "RecoveryPointDetailsTypeDef",
    "RecoveryPointTypeDef",
    "RelatedFindingsTypeDef",
    "RemoteAccountDetailsTypeDef",
    "RemoteIpDetailsTypeDef",
    "RemotePortDetailsTypeDef",
    "RepresentativeFindingTypeDef",
    "ReputationTypeDef",
    "ResourceDataTypeDef",
    "ResourceDetailsTypeDef",
    "ResourceDistributionTypeDef",
    "ResourceStatisticsTypeDef",
    "ResourceTypeDef",
    "ResourceV2TypeDef",
    "ResponseMetadataTypeDef",
    "RuleDefinitionTypeDef",
    "RuleDetailTypeDef",
    "RuleSummaryTypeDef",
    "RuntimeContextTypeDef",
    "RuntimeDetailsTypeDef",
    "RuntimeSignalsTypeDef",
    "S3ActivityTypeDef",
    "S3AnalysisTypeDef",
    "S3BucketDetailTypeDef",
    "S3BucketTypeDef",
    "S3LogsConfigurationResultTypeDef",
    "S3LogsConfigurationTypeDef",
    "S3ObjectDetailTypeDef",
    "S3ObjectForSendObjectMalwareScanTypeDef",
    "S3ObjectTypeDef",
    "ScanConditionOutputTypeDef",
    "ScanConditionPairTypeDef",
    "ScanConditionTypeDef",
    "ScanConfigurationContinuousScanDetailsTypeDef",
    "ScanConfigurationRecoveryPointTypeDef",
    "ScanConfigurationTypeDef",
    "ScanDetectionsTypeDef",
    "ScanEc2InstanceWithFindingsResultTypeDef",
    "ScanEc2InstanceWithFindingsTypeDef",
    "ScanFilePathTypeDef",
    "ScanResourceCriteriaOutputTypeDef",
    "ScanResourceCriteriaTypeDef",
    "ScanResourceCriteriaUnionTypeDef",
    "ScanResultDetailsTypeDef",
    "ScanResultThreatTypeDef",
    "ScanThreatNameTypeDef",
    "ScanTypeDef",
    "ScannedItemCountTypeDef",
    "ScannedResourceDetailsTypeDef",
    "ScannedResourceTypeDef",
    "SecurityContextTypeDef",
    "SecurityGroupTypeDef",
    "SendObjectMalwareScanRequestTypeDef",
    "SequenceTypeDef",
    "ServiceAdditionalInfoTypeDef",
    "ServiceTypeDef",
    "SessionTypeDef",
    "SeverityBreakdownTypeDef",
    "SeverityStatisticsTypeDef",
    "SharedBehaviorTypeDef",
    "SharedResourceTypeDef",
    "SignalGroupTypeDef",
    "SignalTypeDef",
    "SortCriteriaTypeDef",
    "StartMalwareScanConfigurationTypeDef",
    "StartMalwareScanRequestTypeDef",
    "StartMalwareScanResponseTypeDef",
    "StartMonitoringMembersRequestTypeDef",
    "StartMonitoringMembersResponseTypeDef",
    "StopMonitoringMembersRequestTypeDef",
    "StopMonitoringMembersResponseTypeDef",
    "SupportingDataTypeDef",
    "TacticCoverageTypeDef",
    "TagResourceRequestTypeDef",
    "TagTypeDef",
    "TechniqueCoverageTypeDef",
    "ThreatAssessmentTypeDef",
    "ThreatDetectedByNameTypeDef",
    "ThreatIntelligenceDetailTypeDef",
    "ThreatReferenceTypeDef",
    "ThreatTypeDef",
    "ThreatsDetectedItemCountTypeDef",
    "TimeWindowGroupTypeDef",
    "TimestampTypeDef",
    "TotalTypeDef",
    "TrendTypeDef",
    "TriggerDetailsTypeDef",
    "TypeDistributionTypeDef",
    "UnarchiveFindingsRequestTypeDef",
    "UnprocessedAccountTypeDef",
    "UnprocessedDataSourcesResultTypeDef",
    "UntagResourceRequestTypeDef",
    "UpdateCustomDetectionRuleAssociationRequestTypeDef",
    "UpdateCustomDetectionRuleOrgConfigurationRequestTypeDef",
    "UpdateDetectorRequestTypeDef",
    "UpdateFilterRequestTypeDef",
    "UpdateFilterResponseTypeDef",
    "UpdateFindingsFeedbackRequestTypeDef",
    "UpdateIPSetRequestTypeDef",
    "UpdateMalwareProtectionPlanRequestTypeDef",
    "UpdateMalwareScanSettingsRequestTypeDef",
    "UpdateMemberDetectorsRequestTypeDef",
    "UpdateMemberDetectorsResponseTypeDef",
    "UpdateOrganizationConfigurationRequestTypeDef",
    "UpdateProtectedResourceTypeDef",
    "UpdatePublishingDestinationRequestTypeDef",
    "UpdateS3BucketResourceTypeDef",
    "UpdateThreatEntitySetRequestTypeDef",
    "UpdateThreatIntelSetRequestTypeDef",
    "UpdateTrustedEntitySetRequestTypeDef",
    "UsageAccountResultTypeDef",
    "UsageCriteriaTypeDef",
    "UsageDataSourceResultTypeDef",
    "UsageFeatureResultTypeDef",
    "UsageResourceResultTypeDef",
    "UsageStatisticsTypeDef",
    "UsageTopAccountResultTypeDef",
    "UsageTopAccountsResultTypeDef",
    "UserTypeDef",
    "VolumeDetailTypeDef",
    "VolumeMountTypeDef",
    "VolumeTypeDef",
    "VpcConfigTypeDef",
)


class AcceptAdministratorInvitationRequestTypeDef(TypedDict):
    DetectorId: str
    AdministratorId: str
    InvitationId: str


class AcceptInvitationRequestTypeDef(TypedDict):
    DetectorId: str
    MasterId: str
    InvitationId: str


class AccessControlListTypeDef(TypedDict):
    AllowsPublicReadAccess: NotRequired[bool]
    AllowsPublicWriteAccess: NotRequired[bool]


class AccessKeyDetailsTypeDef(TypedDict):
    AccessKeyId: NotRequired[str]
    PrincipalId: NotRequired[str]
    UserName: NotRequired[str]
    UserType: NotRequired[str]


class AccessKeyTypeDef(TypedDict):
    PrincipalId: NotRequired[str]
    UserName: NotRequired[str]
    UserType: NotRequired[str]


AccountAffectedResourceTypeDef = TypedDict(
    "AccountAffectedResourceTypeDef",
    {
        "Identifier": NotRequired[str],
        "Type": NotRequired[InvestigationResourceTypeType],
        "FindingCount": NotRequired[int],
    },
)


class AccountDetailTypeDef(TypedDict):
    AccountId: str
    Email: str


class FreeTrialFeatureConfigurationResultTypeDef(TypedDict):
    Name: NotRequired[FreeTrialFeatureResultType]
    FreeTrialDaysRemaining: NotRequired[int]


class BlockPublicAccessTypeDef(TypedDict):
    IgnorePublicAcls: NotRequired[bool]
    RestrictPublicBuckets: NotRequired[bool]
    BlockPublicAcls: NotRequired[bool]
    BlockPublicPolicy: NotRequired[bool]


class MemberAccountRankingTypeDef(TypedDict):
    Rank: NotRequired[int]
    AccountId: NotRequired[str]
    FindingCount: NotRequired[int]
    RiskLevel: NotRequired[RiskLevelType]
    RiskRationale: NotRequired[str]


class AccountStatisticsTypeDef(TypedDict):
    AccountId: NotRequired[str]
    LastGeneratedAt: NotRequired[datetime]
    TotalFindings: NotRequired[int]


class AccountSummaryTypeDef(TypedDict):
    AccountId: NotRequired[str]
    FindingCount: NotRequired[int]


class AccountTypeDef(TypedDict):
    Uid: str
    Name: NotRequired[str]


DnsRequestActionTypeDef = TypedDict(
    "DnsRequestActionTypeDef",
    {
        "Domain": NotRequired[str],
        "Protocol": NotRequired[str],
        "Blocked": NotRequired[bool],
        "DomainWithSuffix": NotRequired[str],
        "VpcOwnerAccountId": NotRequired[str],
    },
)


class KubernetesPermissionCheckedDetailsTypeDef(TypedDict):
    Verb: NotRequired[str]
    Resource: NotRequired[str]
    Namespace: NotRequired[str]
    Allowed: NotRequired[bool]


class KubernetesRoleBindingDetailsTypeDef(TypedDict):
    Kind: NotRequired[str]
    Name: NotRequired[str]
    Uid: NotRequired[str]
    RoleRefName: NotRequired[str]
    RoleRefKind: NotRequired[str]


class KubernetesRoleDetailsTypeDef(TypedDict):
    Kind: NotRequired[str]
    Name: NotRequired[str]
    Uid: NotRequired[str]


class ApiCallTypeDef(TypedDict):
    Operation: NotRequired[str]
    Service: NotRequired[str]
    Error: NotRequired[str]
    UserAgent: NotRequired[str]


class ActivityWindowTypeDef(TypedDict):
    FirstSeenAt: NotRequired[datetime]
    LastSeenAt: NotRequired[datetime]


class ActorProcessTypeDef(TypedDict):
    Name: str
    Path: str
    Sha256: NotRequired[str]


class SessionTypeDef(TypedDict):
    Uid: NotRequired[str]
    MfaStatus: NotRequired[MfaStatusType]
    CreatedTime: NotRequired[datetime]
    Issuer: NotRequired[str]


class AdditionalInfoTypeDef(TypedDict):
    VersionId: NotRequired[str]
    DeviceName: NotRequired[str]


class AddonDetailsTypeDef(TypedDict):
    AddonVersion: NotRequired[str]
    AddonStatus: NotRequired[str]


class AdminAccountTypeDef(TypedDict):
    AdminAccountId: NotRequired[str]
    AdminStatus: NotRequired[AdminStatusType]


class AdministratorTypeDef(TypedDict):
    AccountId: NotRequired[str]
    InvitationId: NotRequired[str]
    RelationshipStatus: NotRequired[str]
    InvitedAt: NotRequired[str]


AffectedResourceTypeDef = TypedDict(
    "AffectedResourceTypeDef",
    {
        "Identifier": NotRequired[str],
        "Type": NotRequired[InvestigationResourceTypeType],
        "Arn": NotRequired[str],
    },
)


class AgentDetailsTypeDef(TypedDict):
    Version: NotRequired[str]


InvestigationIndicatorTypeDef = TypedDict(
    "InvestigationIndicatorTypeDef",
    {
        "Value": str,
        "Type": NotRequired[InvestigationIndicatorTypeType],
    },
)


class KubernetesPolicyViolationTypeDef(TypedDict):
    ViolationType: NotRequired[str]
    AffectedResource: NotRequired[str]
    Subject: NotRequired[str]
    GrantedAccess: NotRequired[str]
    ExposureVector: NotRequired[str]
    MisconfigurationImpact: NotRequired[str]


class S3AnalysisTypeDef(TypedDict):
    FindingSubtype: NotRequired[str]
    EffectivePermission: NotRequired[str]
    BlockPublicAccessSettings: NotRequired[str]
    Exposure: NotRequired[str]
    UserAgent: NotRequired[str]
    UserAgentClassification: NotRequired[str]
    SourceIp: NotRequired[str]
    IpReputation: NotRequired[str]
    ActorAssessment: NotRequired[str]
    S3ApiActivity: NotRequired[str]
    SourceContext: NotRequired[str]
    AuthorizationAssessment: NotRequired[str]


ObservationsTypeDef = TypedDict(
    "ObservationsTypeDef",
    {
        "Text": NotRequired[list[str]],
        "Number": NotRequired[list[int]],
    },
)


class ArchiveDistributionTypeDef(TypedDict):
    ArchivedCount: NotRequired[int]
    UnarchivedCount: NotRequired[int]
    ArchivedPercentage: NotRequired[float]
    UnarchivedPercentage: NotRequired[float]


class ArchiveFindingsRequestTypeDef(TypedDict):
    DetectorId: str
    FindingIds: Sequence[str]


class AssociationDetailTypeDef(TypedDict):
    AssociationId: str
    Arn: str
    RuleId: str
    AccountId: str
    Mode: AssociationModeType
    CreatedAt: datetime
    UpdatedAt: datetime
    ExpiresAt: NotRequired[datetime]


class AssociationSummaryTypeDef(TypedDict):
    AssociationId: str
    Arn: str
    RuleId: str
    Mode: AssociationModeType
    CreatedAt: datetime
    UpdatedAt: datetime
    ExpiresAt: NotRequired[datetime]


class FindingReferenceTypeDef(TypedDict):
    FindingType: NotRequired[str]
    Uid: NotRequired[str]


class ThreatReferenceTypeDef(TypedDict):
    Name: NotRequired[str]
    Uid: NotRequired[str]


class AutonomousSystemTypeDef(TypedDict):
    Name: str
    Number: int


class AutoscalingAutoScalingGroupTypeDef(TypedDict):
    Ec2InstanceUids: NotRequired[list[str]]


class DomainDetailsTypeDef(TypedDict):
    Domain: NotRequired[str]


class RemoteAccountDetailsTypeDef(TypedDict):
    AccountId: NotRequired[str]
    Affiliated: NotRequired[bool]
    AwsServiceName: NotRequired[str]


class FindingTypeClassificationTypeDef(TypedDict):
    FindingType: NotRequired[str]
    Classification: NotRequired[str]
    Count: NotRequired[int]
    Percentage: NotRequired[float]
    Description: NotRequired[str]


class BedrockGuardrailTypeDef(TypedDict):
    Arn: NotRequired[str]
    Version: NotRequired[str]


ContentPolicyFilterTypeDef = TypedDict(
    "ContentPolicyFilterTypeDef",
    {
        "Type": NotRequired[ContentPolicyFilterTypeType],
        "Confidence": NotRequired[ConfidenceLevelType],
        "Action": NotRequired[ContentPolicyFilterActionType],
    },
)


class BedrockGuardrailResourceTypeDef(TypedDict):
    Version: NotRequired[str]
    GuardrailAction: NotRequired[GuardrailActionType]
    GuardrailSource: NotRequired[GuardrailSourceType]


class BucketPolicyTypeDef(TypedDict):
    AllowsPublicReadAccess: NotRequired[bool]
    AllowsPublicWriteAccess: NotRequired[bool]


class CityTypeDef(TypedDict):
    CityName: NotRequired[str]


class CloudDetailsTypeDef(TypedDict):
    Provider: Literal["AWS"]
    Region: str
    Account: str


class CloudTrailConfigurationResultTypeDef(TypedDict):
    Status: DataSourceStatusType


class CloudformationStackTypeDef(TypedDict):
    Ec2InstanceUids: NotRequired[list[str]]


class ConditionOutputTypeDef(TypedDict):
    Eq: NotRequired[list[str]]
    Neq: NotRequired[list[str]]
    Gt: NotRequired[int]
    Gte: NotRequired[int]
    Lt: NotRequired[int]
    Lte: NotRequired[int]
    Equals: NotRequired[list[str]]
    NotEquals: NotRequired[list[str]]
    GreaterThan: NotRequired[int]
    GreaterThanOrEqual: NotRequired[int]
    LessThan: NotRequired[int]
    LessThanOrEqual: NotRequired[int]
    Matches: NotRequired[list[str]]
    NotMatches: NotRequired[list[str]]


class ConditionTypeDef(TypedDict):
    Eq: NotRequired[Sequence[str]]
    Neq: NotRequired[Sequence[str]]
    Gt: NotRequired[int]
    Gte: NotRequired[int]
    Lt: NotRequired[int]
    Lte: NotRequired[int]
    Equals: NotRequired[Sequence[str]]
    NotEquals: NotRequired[Sequence[str]]
    GreaterThan: NotRequired[int]
    GreaterThanOrEqual: NotRequired[int]
    LessThan: NotRequired[int]
    LessThanOrEqual: NotRequired[int]
    Matches: NotRequired[Sequence[str]]
    NotMatches: NotRequired[Sequence[str]]


class ContainerFindingResourceTypeDef(TypedDict):
    Image: str
    ImageUid: NotRequired[str]


class ContainerInstanceDetailsTypeDef(TypedDict):
    CoveredContainerInstances: NotRequired[int]
    CompatibleContainerInstances: NotRequired[int]


class SecurityContextTypeDef(TypedDict):
    Privileged: NotRequired[bool]
    AllowPrivilegeEscalation: NotRequired[bool]


class VolumeMountTypeDef(TypedDict):
    Name: NotRequired[str]
    MountPath: NotRequired[str]


TimestampTypeDef = Union[datetime, str]


class SharedBehaviorTypeDef(TypedDict):
    Path: NotRequired[str]
    Value: NotRequired[str]


class SharedResourceTypeDef(TypedDict):
    ResourceType: NotRequired[str]
    Identifier: NotRequired[str]


class CountryTypeDef(TypedDict):
    CountryCode: NotRequired[str]
    CountryName: NotRequired[str]


class FargateDetailsTypeDef(TypedDict):
    Issues: NotRequired[list[str]]
    ManagementType: NotRequired[ManagementTypeType]


class CoverageFilterConditionTypeDef(TypedDict):
    Equals: NotRequired[Sequence[str]]
    NotEquals: NotRequired[Sequence[str]]


class CoverageSortCriteriaTypeDef(TypedDict):
    AttributeName: NotRequired[CoverageSortKeyType]
    OrderBy: NotRequired[OrderByType]


class CoverageStatisticsTypeDef(TypedDict):
    CountByResourceType: NotRequired[dict[ResourceTypeType, int]]
    CountByCoverageStatus: NotRequired[dict[CoverageStatusType, int]]


class CreateCustomDetectionRuleAssociationRequestTypeDef(TypedDict):
    RuleId: str
    Mode: AssociationModeType
    ClientToken: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class CreateCustomDetectionRuleOrgConfigurationRequestTypeDef(TypedDict):
    RuleId: str
    Mode: AssociationModeType
    IncludeAccountIds: NotRequired[Sequence[str]]
    ExcludeAccountIds: NotRequired[Sequence[str]]
    ClientToken: NotRequired[str]


class CreateIPSetRequestTypeDef(TypedDict):
    DetectorId: str
    Name: str
    Format: IpSetFormatType
    Location: str
    Activate: bool
    ClientToken: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]
    ExpectedBucketOwner: NotRequired[str]


class CreateInvestigationRequestTypeDef(TypedDict):
    DetectorId: str
    TriggerPrompt: str
    ClientToken: NotRequired[str]


class UnprocessedAccountTypeDef(TypedDict):
    AccountId: str
    Result: str


class CreateS3BucketResourceOutputTypeDef(TypedDict):
    BucketName: NotRequired[str]
    ObjectPrefixes: NotRequired[list[str]]


class CreateS3BucketResourceTypeDef(TypedDict):
    BucketName: NotRequired[str]
    ObjectPrefixes: NotRequired[Sequence[str]]


class DestinationPropertiesTypeDef(TypedDict):
    DestinationArn: NotRequired[str]
    KmsKeyArn: NotRequired[str]
    ExpectedBucketOwner: NotRequired[str]


class CreateSampleFindingsRequestTypeDef(TypedDict):
    DetectorId: str
    FindingTypes: NotRequired[Sequence[str]]


class CreateThreatEntitySetRequestTypeDef(TypedDict):
    DetectorId: str
    Name: str
    Format: ThreatEntitySetFormatType
    Location: str
    Activate: bool
    ExpectedBucketOwner: NotRequired[str]
    ClientToken: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class CreateThreatIntelSetRequestTypeDef(TypedDict):
    DetectorId: str
    Name: str
    Format: ThreatIntelSetFormatType
    Location: str
    Activate: bool
    ClientToken: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]
    ExpectedBucketOwner: NotRequired[str]


class CreateTrustedEntitySetRequestTypeDef(TypedDict):
    DetectorId: str
    Name: str
    Format: TrustedEntitySetFormatType
    Location: str
    Activate: bool
    ExpectedBucketOwner: NotRequired[str]
    ClientToken: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class DNSLogsConfigurationResultTypeDef(TypedDict):
    Status: DataSourceStatusType


class FlowLogsConfigurationResultTypeDef(TypedDict):
    Status: DataSourceStatusType


class S3LogsConfigurationResultTypeDef(TypedDict):
    Status: DataSourceStatusType


class S3LogsConfigurationTypeDef(TypedDict):
    Enable: bool


class DataSourceFreeTrialTypeDef(TypedDict):
    FreeTrialDaysRemaining: NotRequired[int]


class DateStatisticsTypeDef(TypedDict):
    Date: NotRequired[datetime]
    LastGeneratedAt: NotRequired[datetime]
    Severity: NotRequired[float]
    TotalFindings: NotRequired[int]


class DeclineInvitationsRequestTypeDef(TypedDict):
    AccountIds: Sequence[str]


class DefaultServerSideEncryptionTypeDef(TypedDict):
    EncryptionType: NotRequired[str]
    KmsMasterKeyArn: NotRequired[str]


class DeleteCustomDetectionRuleAssociationRequestTypeDef(TypedDict):
    RuleId: str
    AssociationId: str


class DeleteCustomDetectionRuleOrgConfigurationRequestTypeDef(TypedDict):
    RuleId: str
    Mode: AssociationModeType


class DeleteDetectorRequestTypeDef(TypedDict):
    DetectorId: str


class DeleteFilterRequestTypeDef(TypedDict):
    DetectorId: str
    FilterName: str


class DeleteIPSetRequestTypeDef(TypedDict):
    DetectorId: str
    IpSetId: str


class DeleteInvitationsRequestTypeDef(TypedDict):
    AccountIds: Sequence[str]


class DeleteMalwareProtectionPlanRequestTypeDef(TypedDict):
    MalwareProtectionPlanId: str


class DeleteMembersRequestTypeDef(TypedDict):
    DetectorId: str
    AccountIds: Sequence[str]


class DeletePublishingDestinationRequestTypeDef(TypedDict):
    DetectorId: str
    DestinationId: str


class DeleteThreatEntitySetRequestTypeDef(TypedDict):
    DetectorId: str
    ThreatEntitySetId: str


class DeleteThreatIntelSetRequestTypeDef(TypedDict):
    DetectorId: str
    ThreatIntelSetId: str


class DeleteTrustedEntitySetRequestTypeDef(TypedDict):
    DetectorId: str
    TrustedEntitySetId: str


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class SortCriteriaTypeDef(TypedDict):
    AttributeName: NotRequired[str]
    OrderBy: NotRequired[OrderByType]


class DescribeOrganizationConfigurationRequestTypeDef(TypedDict):
    DetectorId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class DescribePublishingDestinationRequestTypeDef(TypedDict):
    DetectorId: str
    DestinationId: str


class DestinationTypeDef(TypedDict):
    DestinationId: str
    DestinationType: Literal["S3"]
    Status: PublishingStatusType


class ProtectionPlanTypeDef(TypedDict):
    Name: NotRequired[InvestigationDetectorFeatureType]
    Status: NotRequired[FeatureStatusType]


class DetectionRuleEc2RequirementsTypeDef(TypedDict):
    MinAgentVersion: NotRequired[str]


class DetectionRuleEcsFargateRequirementsTypeDef(TypedDict):
    MinAgentVersion: NotRequired[str]


class DetectionRuleEksRequirementsTypeDef(TypedDict):
    MinAgentVersion: NotRequired[str]


class DetectionRuleFilterTypeDef(TypedDict):
    Name: FilterFieldNameType
    Values: Sequence[str]
    Condition: NotRequired[DetectionRuleFilterConditionType]


class DetectionRuleOrgConfigurationSummaryTypeDef(TypedDict):
    RuleId: str
    Mode: AssociationModeType
    Status: DetectionRuleConfigurationStatusType
    CreatedAt: datetime
    UpdatedAt: datetime
    StatusReason: NotRequired[str]
    ExpiresAt: NotRequired[datetime]


class DetectionRuleOrgConfigurationTypeDef(TypedDict):
    RuleId: str
    Mode: AssociationModeType
    Status: DetectionRuleConfigurationStatusType
    IncludeAccountIds: list[str]
    ExcludeAccountIds: list[str]
    CreatedAt: datetime
    UpdatedAt: datetime
    StatusReason: NotRequired[str]
    ExpiresAt: NotRequired[datetime]


class DetectorAdditionalConfigurationResultTypeDef(TypedDict):
    Name: NotRequired[FeatureAdditionalConfigurationType]
    Status: NotRequired[FeatureStatusType]
    UpdatedAt: NotRequired[datetime]
    ManagedBy: NotRequired[Literal["GUARDDUTY_POLICY"]]


class DetectorAdditionalConfigurationTypeDef(TypedDict):
    Name: NotRequired[FeatureAdditionalConfigurationType]
    Status: NotRequired[FeatureStatusType]


class DisableOrganizationAdminAccountRequestTypeDef(TypedDict):
    AdminAccountId: str


class DisassociateFromAdministratorAccountRequestTypeDef(TypedDict):
    DetectorId: str


class DisassociateFromMasterAccountRequestTypeDef(TypedDict):
    DetectorId: str


class DisassociateMembersRequestTypeDef(TypedDict):
    DetectorId: str
    AccountIds: Sequence[str]


class FindingTypeCountTypeDef(TypedDict):
    FindingType: NotRequired[str]
    Count: NotRequired[int]


class ResourceDistributionTypeDef(TypedDict):
    ResourceType: NotRequired[str]
    Identifier: NotRequired[str]
    Count: NotRequired[int]


class SeverityBreakdownTypeDef(TypedDict):
    Critical: NotRequired[int]
    High: NotRequired[int]
    Medium: NotRequired[int]
    Low: NotRequired[int]
    Info: NotRequired[int]


class TypeDistributionTypeDef(TypedDict):
    FindingType: NotRequired[str]
    Count: NotRequired[int]
    Percentage: NotRequired[float]
    DominantSeverity: NotRequired[str]


class DnsContextTypeDef(TypedDict):
    DomainSuffix: NotRequired[str]
    OtherDomains: NotRequired[str]
    ResolverHistory: NotRequired[str]


class EbsSnapshotDetailsTypeDef(TypedDict):
    SnapshotArn: NotRequired[str]


class EbsSnapshotTypeDef(TypedDict):
    DeviceName: NotRequired[str]


class VolumeDetailTypeDef(TypedDict):
    VolumeArn: NotRequired[str]
    VolumeType: NotRequired[str]
    DeviceName: NotRequired[str]
    VolumeSizeInGB: NotRequired[int]
    EncryptionType: NotRequired[str]
    SnapshotArn: NotRequired[str]
    KmsKeyArn: NotRequired[str]


class EbsVolumesResultTypeDef(TypedDict):
    Status: NotRequired[DataSourceStatusType]
    Reason: NotRequired[str]


class Ec2ImageDetailsTypeDef(TypedDict):
    ImageArn: NotRequired[str]


class Ec2ImageTypeDef(TypedDict):
    Ec2InstanceUids: NotRequired[list[str]]


class IamInstanceProfileTypeDef(TypedDict):
    Arn: NotRequired[str]
    Id: NotRequired[str]


class ProductCodeTypeDef(TypedDict):
    Code: NotRequired[str]
    ProductType: NotRequired[str]


class Ec2LaunchTemplateTypeDef(TypedDict):
    Ec2InstanceUids: NotRequired[list[str]]
    Version: NotRequired[str]


class PrivateIpAddressDetailsTypeDef(TypedDict):
    PrivateDnsName: NotRequired[str]
    PrivateIpAddress: NotRequired[str]


class SecurityGroupTypeDef(TypedDict):
    GroupId: NotRequired[str]
    GroupName: NotRequired[str]


class Ec2VpcTypeDef(TypedDict):
    Ec2InstanceUids: NotRequired[list[str]]


class TagTypeDef(TypedDict):
    Key: NotRequired[str]
    Value: NotRequired[str]


class EcsClusterTypeDef(TypedDict):
    Status: NotRequired[EcsClusterStatusType]
    Ec2InstanceUids: NotRequired[list[str]]


class EcsTaskTypeDef(TypedDict):
    CreatedAt: NotRequired[datetime]
    TaskDefinitionArn: NotRequired[str]
    LaunchType: NotRequired[EcsLaunchTypeType]
    ContainerUids: NotRequired[list[str]]


class EksClusterTypeDef(TypedDict):
    Arn: NotRequired[str]
    CreatedAt: NotRequired[datetime]
    Status: NotRequired[ClusterStatusType]
    VpcId: NotRequired[str]
    Ec2InstanceUids: NotRequired[list[str]]


class EnableOrganizationAdminAccountRequestTypeDef(TypedDict):
    AdminAccountId: str


class EnrichmentTypeDef(TypedDict):
    CountryName: NotRequired[str]
    AsnOrg: NotRequired[str]
    ThreatListName: NotRequired[str]
    ThreatName: NotRequired[str]


class ThreatIntelligenceDetailTypeDef(TypedDict):
    ThreatListName: NotRequired[str]
    ThreatNames: NotRequired[list[str]]
    ThreatFileSha256: NotRequired[str]


class FetchCriterionTypeDef(TypedDict):
    Field: str
    Condition: FetchCriterionConditionType
    Values: NotRequired[list[str]]


class FetchTimeWindowTypeDef(TypedDict):
    StartedAt: NotRequired[datetime]
    DurationInMinutes: NotRequired[int]


class FindingTypeDocumentationTypeDef(TypedDict):
    Description: NotRequired[str]
    Severity: NotRequired[str]
    Feature: NotRequired[str]
    FullDescription: NotRequired[str]
    Remediation: NotRequired[str]
    LearnMoreLinks: NotRequired[list[str]]


class InvestigationDetectorFeatureConfigurationTypeDef(TypedDict):
    Name: NotRequired[InvestigationDetectorFeatureType]
    Status: NotRequired[FeatureStatusType]
    UpdatedAt: NotRequired[datetime]


class FilterConditionTypeDef(TypedDict):
    EqualsValue: NotRequired[str]
    GreaterThan: NotRequired[int]
    LessThan: NotRequired[int]


class FindingTypeStatisticsTypeDef(TypedDict):
    FindingType: NotRequired[str]
    LastGeneratedAt: NotRequired[datetime]
    TotalFindings: NotRequired[int]


class ResourceStatisticsTypeDef(TypedDict):
    AccountId: NotRequired[str]
    LastGeneratedAt: NotRequired[datetime]
    ResourceId: NotRequired[str]
    ResourceType: NotRequired[str]
    TotalFindings: NotRequired[int]


class SeverityStatisticsTypeDef(TypedDict):
    LastGeneratedAt: NotRequired[datetime]
    Severity: NotRequired[float]
    TotalFindings: NotRequired[int]


class TimeWindowGroupTypeDef(TypedDict):
    StartTime: NotRequired[datetime]
    EndTime: NotRequired[datetime]
    FindingCount: NotRequired[int]


class GeoLocationTypeDef(TypedDict):
    Lat: NotRequired[float]
    Lon: NotRequired[float]


class GetAdministratorAccountRequestTypeDef(TypedDict):
    DetectorId: str


class GetCustomDetectionRuleAssociationRequestTypeDef(TypedDict):
    RuleId: str
    AssociationId: str


class GetCustomDetectionRuleOrgConfigurationRequestTypeDef(TypedDict):
    RuleId: str
    Mode: AssociationModeType


class GetCustomDetectionRuleRequestTypeDef(TypedDict):
    RuleId: str


class GetDetectorRequestTypeDef(TypedDict):
    DetectorId: str


class GetFilterRequestTypeDef(TypedDict):
    DetectorId: str
    FilterName: str


class GetIPSetRequestTypeDef(TypedDict):
    DetectorId: str
    IpSetId: str


class GetInvestigationRequestTypeDef(TypedDict):
    DetectorId: str
    InvestigationId: str
    SummaryFormat: NotRequired[SummaryFormatType]


class GetMalwareProtectionPlanRequestTypeDef(TypedDict):
    MalwareProtectionPlanId: str


class MalwareProtectionPlanStatusReasonTypeDef(TypedDict):
    Code: NotRequired[str]
    Message: NotRequired[str]


class GetMalwareScanRequestTypeDef(TypedDict):
    ScanId: str


class GetMalwareScanSettingsRequestTypeDef(TypedDict):
    DetectorId: str


class GetMasterAccountRequestTypeDef(TypedDict):
    DetectorId: str


class MasterTypeDef(TypedDict):
    AccountId: NotRequired[str]
    InvitationId: NotRequired[str]
    RelationshipStatus: NotRequired[str]
    InvitedAt: NotRequired[str]


class GetMemberDetectorsRequestTypeDef(TypedDict):
    DetectorId: str
    AccountIds: Sequence[str]


class GetMembersRequestTypeDef(TypedDict):
    DetectorId: str
    AccountIds: Sequence[str]


class MemberTypeDef(TypedDict):
    AccountId: str
    MasterId: str
    Email: str
    RelationshipStatus: str
    UpdatedAt: str
    DetectorId: NotRequired[str]
    InvitedAt: NotRequired[str]
    AdministratorId: NotRequired[str]


class GetRemainingFreeTrialDaysRequestTypeDef(TypedDict):
    DetectorId: str
    AccountIds: Sequence[str]


class GetThreatEntitySetRequestTypeDef(TypedDict):
    DetectorId: str
    ThreatEntitySetId: str


class GetThreatIntelSetRequestTypeDef(TypedDict):
    DetectorId: str
    ThreatIntelSetId: str


class GetTrustedEntitySetRequestTypeDef(TypedDict):
    DetectorId: str
    TrustedEntitySetId: str


class UsageCriteriaTypeDef(TypedDict):
    AccountIds: NotRequired[Sequence[str]]
    DataSources: NotRequired[Sequence[DataSourceType]]
    Resources: NotRequired[Sequence[str]]
    Features: NotRequired[Sequence[UsageFeatureType]]


class HighestSeverityThreatDetailsTypeDef(TypedDict):
    Severity: NotRequired[str]
    ThreatName: NotRequired[str]
    Count: NotRequired[int]


class HostPathTypeDef(TypedDict):
    Path: NotRequired[str]


class IamInstanceProfileV2TypeDef(TypedDict):
    Ec2InstanceUids: NotRequired[list[str]]


class ImpersonatedUserTypeDef(TypedDict):
    Username: NotRequired[str]
    Groups: NotRequired[list[str]]


class IncrementalScanDetailsTypeDef(TypedDict):
    BaselineResourceArn: str


class IndicatorTypeDef(TypedDict):
    Key: IndicatorTypeType
    Values: NotRequired[list[str]]
    Title: NotRequired[str]


class InvestigationActorTypeDef(TypedDict):
    AccessKeyId: NotRequired[str]
    PrincipalId: NotRequired[str]
    UserName: NotRequired[str]
    UserType: NotRequired[str]
    UserAgent: NotRequired[str]


class InvestigationEc2InstanceTypeDef(TypedDict):
    InstanceId: NotRequired[str]
    InstanceType: NotRequired[str]
    InstanceState: NotRequired[str]
    AvailabilityZone: NotRequired[str]
    PrivateIpAddress: NotRequired[str]
    PublicIp: NotRequired[str]
    VpcId: NotRequired[str]
    SubnetId: NotRequired[str]
    ImageId: NotRequired[str]
    LaunchedAt: NotRequired[datetime]


class InvestigationEcsClusterTypeDef(TypedDict):
    Name: NotRequired[str]
    Arn: NotRequired[str]
    Status: NotRequired[str]


class InvestigationEksClusterTypeDef(TypedDict):
    Name: NotRequired[str]
    Arn: NotRequired[str]
    Status: NotRequired[str]
    VpcId: NotRequired[str]


class InvestigationFilterConditionTypeDef(TypedDict):
    Equals: NotRequired[Sequence[str]]
    NotEquals: NotRequired[Sequence[str]]


class InvestigationKubernetesWorkloadTypeDef(TypedDict):
    WorkloadType: NotRequired[str]
    WorkloadName: NotRequired[str]
    Containers: NotRequired[str]
    Volumes: NotRequired[str]
    SecurityContext: NotRequired[str]


class MalwareThreatTypeDef(TypedDict):
    Name: NotRequired[str]
    Severity: NotRequired[str]
    InfectedFileCount: NotRequired[int]
    SampleFiles: NotRequired[str]


class ProductTypeDef(TypedDict):
    Name: str
    Feature: NotRequired[str]


class LambdaFunctionTypeDef(TypedDict):
    FunctionName: NotRequired[str]
    FunctionArn: NotRequired[str]
    FunctionVersion: NotRequired[str]
    Role: NotRequired[str]
    Description: NotRequired[str]
    RevisionId: NotRequired[str]
    UpdatedAt: NotRequired[datetime]
    VpcConfigurationSummary: NotRequired[str]


class RdsDbInstanceTypeDef(TypedDict):
    DbInstanceIdentifier: NotRequired[str]
    DbClusterIdentifier: NotRequired[str]
    DbInstanceArn: NotRequired[str]
    DbiResourceId: NotRequired[str]
    Engine: NotRequired[str]
    EngineVersion: NotRequired[str]


class RdsDbUserTypeDef(TypedDict):
    User: NotRequired[str]
    Application: NotRequired[str]
    Database: NotRequired[str]
    AuthMethod: NotRequired[str]
    Ssl: NotRequired[str]


class QueryTimeWindowTypeDef(TypedDict):
    StartTime: NotRequired[datetime]
    EndTime: NotRequired[datetime]


class InvestigationSortCriteriaTypeDef(TypedDict):
    AttributeName: NotRequired[InvestigationSortFieldType]
    OrderBy: NotRequired[OrderByType]


class KeyObservationsTypeDef(TypedDict):
    Title: NotRequired[str]
    Narrative: NotRequired[str]
    Observations: NotRequired[list[str]]


class RecommendationTypeDef(TypedDict):
    Title: NotRequired[str]
    Rationale: NotRequired[str]
    Category: NotRequired[RecommendationCategoryType]
    Priority: NotRequired[ActionPriorityType]
    CliCommands: NotRequired[list[str]]


class InvestigationSummaryTypeDef(TypedDict):
    InvestigationId: NotRequired[str]
    Status: NotRequired[InvestigationStatusType]
    TriggerPrompt: NotRequired[str]
    RiskLevel: NotRequired[RiskLevelType]
    Confidence: NotRequired[ConfidenceType]
    Title: NotRequired[str]
    InvestigationType: NotRequired[InvestigationTypeType]
    FindingId: NotRequired[str]
    AccountId: NotRequired[str]
    AdminAccountId: NotRequired[str]
    StartTime: NotRequired[datetime]
    EndTime: NotRequired[datetime]


class ReputationTypeDef(TypedDict):
    FindingTimeDisposition: NotRequired[str]
    CurrentDisposition: NotRequired[str]
    ReputationComparison: NotRequired[str]


class InvitationTypeDef(TypedDict):
    AccountId: NotRequired[str]
    InvitationId: NotRequired[str]
    RelationshipStatus: NotRequired[str]
    InvitedAt: NotRequired[str]


class InviteMembersRequestTypeDef(TypedDict):
    DetectorId: str
    AccountIds: Sequence[str]
    DisableEmailNotification: NotRequired[bool]
    Message: NotRequired[str]


class ItemPathTypeDef(TypedDict):
    NestedItemPath: NotRequired[str]
    Hash: NotRequired[str]


class KubernetesAnomalyTypeDef(TypedDict):
    UnusualBehavior: NotRequired[str]
    BaselineContext: NotRequired[str]
    AnomalyScore: NotRequired[str]
    TrainingPeriod: NotRequired[str]


class KubernetesApiCallTypeDef(TypedDict):
    ClusterName: NotRequired[str]
    Username: NotRequired[str]
    UserGroups: NotRequired[str]
    UserId: NotRequired[str]
    Verb: NotRequired[str]
    ResourceType: NotRequired[str]
    ResourceName: NotRequired[str]
    Namespace: NotRequired[str]
    RequestUri: NotRequired[str]
    StatusCode: NotRequired[int]
    SourceIps: NotRequired[str]
    UserAgent: NotRequired[str]
    EventCount: NotRequired[int]


class KubernetesAuditLogsConfigurationResultTypeDef(TypedDict):
    Status: DataSourceStatusType


class KubernetesAuditLogsConfigurationTypeDef(TypedDict):
    Enable: bool


class KubernetesWorkloadTypeDef(TypedDict):
    ContainerUids: NotRequired[list[str]]
    Namespace: NotRequired[str]
    KubernetesResourcesTypes: NotRequired[KubernetesResourcesTypesType]


class LineageObjectTypeDef(TypedDict):
    StartTime: NotRequired[datetime]
    NamespacePid: NotRequired[int]
    UserId: NotRequired[int]
    Name: NotRequired[str]
    Pid: NotRequired[int]
    Uuid: NotRequired[str]
    ExecutablePath: NotRequired[str]
    Euid: NotRequired[int]
    ParentUuid: NotRequired[str]


class ListCustomDetectionRuleAssociationsRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    RuleId: NotRequired[str]
    Mode: NotRequired[AssociationModeType]


class ListCustomDetectionRuleOrgConfigurationsRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    Status: NotRequired[DetectionRuleConfigurationStatusType]


class RuleSummaryTypeDef(TypedDict):
    RuleId: str
    Arn: str
    Name: str
    Description: str
    Severity: DetectionRuleSeverityType
    DataSource: DetectionRuleDataSourceType
    Tactic: str
    Technique: str
    Service: str
    CreatedAt: datetime
    Language: NotRequired[Literal["SQL"]]
    Schema: NotRequired[Literal["CloudTrail"]]
    UpdatedAt: NotRequired[datetime]


class ListDetectorsRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListFiltersRequestTypeDef(TypedDict):
    DetectorId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListIPSetsRequestTypeDef(TypedDict):
    DetectorId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListInvestigationRecordsRequestTypeDef(TypedDict):
    DetectorId: str
    InvestigationId: str
    RecordTypes: NotRequired[Sequence[RecordTypeType]]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListInvitationsRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListMalwareProtectionPlansRequestTypeDef(TypedDict):
    NextToken: NotRequired[str]


class MalwareProtectionPlanSummaryTypeDef(TypedDict):
    MalwareProtectionPlanId: NotRequired[str]


class MalwareScanTypeDef(TypedDict):
    ResourceArn: NotRequired[str]
    ResourceType: NotRequired[MalwareProtectionResourceTypeType]
    ScanId: NotRequired[str]
    ScanStatus: NotRequired[MalwareProtectionScanStatusType]
    ScanResultStatus: NotRequired[ScanResultStatusType]
    ScanType: NotRequired[MalwareProtectionScanTypeType]
    ScanStartedAt: NotRequired[datetime]
    ScanCompletedAt: NotRequired[datetime]


class ListMembersRequestTypeDef(TypedDict):
    DetectorId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    OnlyAssociated: NotRequired[str]


class ListOrganizationAdminAccountsRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListPublishingDestinationsRequestTypeDef(TypedDict):
    DetectorId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListTagsForResourceRequestTypeDef(TypedDict):
    ResourceArn: str


class ListThreatEntitySetsRequestTypeDef(TypedDict):
    DetectorId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListThreatIntelSetsRequestTypeDef(TypedDict):
    DetectorId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class ListTrustedEntitySetsRequestTypeDef(TypedDict):
    DetectorId: str
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class LocalIpDetailsTypeDef(TypedDict):
    IpAddressV4: NotRequired[str]
    IpAddressV6: NotRequired[str]


class LocalPortDetailsTypeDef(TypedDict):
    Port: NotRequired[int]
    PortName: NotRequired[str]


class LoginAttributeTypeDef(TypedDict):
    User: NotRequired[str]
    Application: NotRequired[str]
    FailedLoginAttempts: NotRequired[int]
    SuccessfulLoginAttempts: NotRequired[int]


class ScanEc2InstanceWithFindingsTypeDef(TypedDict):
    EbsVolumes: NotRequired[bool]


class MalwareProtectionPlanTaggingActionTypeDef(TypedDict):
    Status: NotRequired[MalwareProtectionPlanTaggingActionStatusType]


class MemberAdditionalConfigurationResultTypeDef(TypedDict):
    Name: NotRequired[OrgFeatureAdditionalConfigurationType]
    Status: NotRequired[FeatureStatusType]
    UpdatedAt: NotRequired[datetime]
    ManagedBy: NotRequired[Literal["GUARDDUTY_POLICY"]]


class MemberAdditionalConfigurationTypeDef(TypedDict):
    Name: NotRequired[OrgFeatureAdditionalConfigurationType]
    Status: NotRequired[FeatureStatusType]


class MetadataRecordTypeDef(TypedDict):
    TotalTimeMilliseconds: NotRequired[int]


class ModelDetailTypeDef(TypedDict):
    ModelId: NotRequired[str]


class NetworkAnomalyTypeDef(TypedDict):
    BaselineBytes: NotRequired[str]
    Deviation: NotRequired[str]
    ProfileAgeDays: NotRequired[int]
    RemoteService: NotRequired[str]
    RemoteRegion: NotRequired[str]
    Duration: NotRequired[str]
    ResetRatio: NotRequired[str]
    TargetHostCount: NotRequired[int]


class NetworkCountsTypeDef(TypedDict):
    RequestCount: NotRequired[int]
    TotalAttempts: NotRequired[int]
    SuspiciousAttempts: NotRequired[int]
    ResetAttempts: NotRequired[int]


class NetworkPortsTypeDef(TypedDict):
    TargetPort: NotRequired[str]
    RemotePort: NotRequired[str]
    ResolverPort: NotRequired[str]
    Ports: NotRequired[str]
    PortsUsed: NotRequired[str]
    PortCount: NotRequired[int]


class NetworkTrafficTypeDef(TypedDict):
    BytesSent: NotRequired[int]
    BytesReceived: NotRequired[int]


class RemotePortDetailsTypeDef(TypedDict):
    Port: NotRequired[int]
    PortName: NotRequired[str]


class NetworkConnectionTypeDef(TypedDict):
    Direction: NetworkDirectionType


class NetworkGeoLocationTypeDef(TypedDict):
    City: str
    Country: str
    Latitude: float
    Longitude: float


class RepresentativeFindingTypeDef(TypedDict):
    ResourceType: NotRequired[str]
    Identifier: NotRequired[str]
    FindingId: NotRequired[str]
    FindingCount: NotRequired[int]
    RiskLevel: NotRequired[RiskLevelType]
    RiskRationale: NotRequired[str]


class OrganizationAdditionalConfigurationResultTypeDef(TypedDict):
    Name: NotRequired[OrgFeatureAdditionalConfigurationType]
    AutoEnable: NotRequired[OrgFeatureStatusType]


class OrganizationAdditionalConfigurationTypeDef(TypedDict):
    Name: NotRequired[OrgFeatureAdditionalConfigurationType]
    AutoEnable: NotRequired[OrgFeatureStatusType]


class OrganizationS3LogsConfigurationResultTypeDef(TypedDict):
    AutoEnable: bool


class OrganizationS3LogsConfigurationTypeDef(TypedDict):
    AutoEnable: bool


class OrganizationEbsVolumesResultTypeDef(TypedDict):
    AutoEnable: NotRequired[bool]


class OrganizationEbsVolumesTypeDef(TypedDict):
    AutoEnable: NotRequired[bool]


class OrganizationFeatureStatisticsAdditionalConfigurationTypeDef(TypedDict):
    Name: NotRequired[OrgFeatureAdditionalConfigurationType]
    EnabledAccountsCount: NotRequired[int]


class OrganizationKubernetesAuditLogsConfigurationResultTypeDef(TypedDict):
    AutoEnable: bool


class OrganizationKubernetesAuditLogsConfigurationTypeDef(TypedDict):
    AutoEnable: bool


class OrganizationTypeDef(TypedDict):
    Asn: NotRequired[str]
    AsnOrg: NotRequired[str]
    Isp: NotRequired[str]
    Org: NotRequired[str]


class OwnerTypeDef(TypedDict):
    Id: NotRequired[str]


class PublicAccessConfigurationTypeDef(TypedDict):
    PublicAclAccess: NotRequired[PublicAccessStatusType]
    PublicPolicyAccess: NotRequired[PublicAccessStatusType]
    PublicAclIgnoreBehavior: NotRequired[PublicAclIgnoreBehaviorType]
    PublicBucketRestrictBehavior: NotRequired[PublicBucketRestrictBehaviorType]


class RdsDbUserDetailsTypeDef(TypedDict):
    User: NotRequired[str]
    Application: NotRequired[str]
    Database: NotRequired[str]
    Ssl: NotRequired[str]
    AuthMethod: NotRequired[str]


class ScanConfigurationContinuousScanDetailsTypeDef(TypedDict):
    EndTime: datetime
    StartTime: NotRequired[datetime]


class S3ObjectTypeDef(TypedDict):
    ETag: NotRequired[str]
    Key: NotRequired[str]
    VersionId: NotRequired[str]


class ResourceDetailsTypeDef(TypedDict):
    InstanceArn: NotRequired[str]


class RuleDefinitionTypeDef(TypedDict):
    Expression: str


class SignalGroupTypeDef(TypedDict):
    FindingType: NotRequired[str]
    Severity: NotRequired[float]
    Count: NotRequired[int]


class S3ObjectDetailTypeDef(TypedDict):
    ObjectArn: NotRequired[str]
    Key: NotRequired[str]
    ETag: NotRequired[str]
    Hash: NotRequired[str]
    VersionId: NotRequired[str]


class S3ObjectForSendObjectMalwareScanTypeDef(TypedDict):
    Bucket: NotRequired[str]
    Key: NotRequired[str]
    VersionId: NotRequired[str]


class ScanConditionPairTypeDef(TypedDict):
    Key: str
    Value: NotRequired[str]


class TriggerDetailsTypeDef(TypedDict):
    GuardDutyFindingId: NotRequired[str]
    Description: NotRequired[str]
    TriggerType: NotRequired[TriggerTypeType]


class ScannedItemCountTypeDef(TypedDict):
    TotalGb: NotRequired[int]
    Files: NotRequired[int]
    Volumes: NotRequired[int]


class ThreatsDetectedItemCountTypeDef(TypedDict):
    Files: NotRequired[int]


class ScanFilePathTypeDef(TypedDict):
    FilePath: NotRequired[str]
    VolumeArn: NotRequired[str]
    Hash: NotRequired[str]
    FileName: NotRequired[str]


class ScanResultDetailsTypeDef(TypedDict):
    ScanResult: NotRequired[ScanResultType]


ServiceAdditionalInfoTypeDef = TypedDict(
    "ServiceAdditionalInfoTypeDef",
    {
        "Value": NotRequired[str],
        "Type": NotRequired[str],
    },
)


class StartMonitoringMembersRequestTypeDef(TypedDict):
    DetectorId: str
    AccountIds: Sequence[str]


class StopMonitoringMembersRequestTypeDef(TypedDict):
    DetectorId: str
    AccountIds: Sequence[str]


class TagResourceRequestTypeDef(TypedDict):
    ResourceArn: str
    Tags: Mapping[str, str]


class TotalTypeDef(TypedDict):
    Amount: NotRequired[str]
    Unit: NotRequired[str]


class UnarchiveFindingsRequestTypeDef(TypedDict):
    DetectorId: str
    FindingIds: Sequence[str]


class UntagResourceRequestTypeDef(TypedDict):
    ResourceArn: str
    TagKeys: Sequence[str]


class UpdateCustomDetectionRuleAssociationRequestTypeDef(TypedDict):
    RuleId: str
    AssociationId: str
    Mode: AssociationModeType


class UpdateCustomDetectionRuleOrgConfigurationRequestTypeDef(TypedDict):
    RuleId: str
    Mode: AssociationModeType
    IncludeAccountIds: NotRequired[Sequence[str]]
    ExcludeAccountIds: NotRequired[Sequence[str]]


class UpdateFindingsFeedbackRequestTypeDef(TypedDict):
    DetectorId: str
    FindingIds: Sequence[str]
    Feedback: FeedbackType
    Comments: NotRequired[str]


class UpdateIPSetRequestTypeDef(TypedDict):
    DetectorId: str
    IpSetId: str
    Name: NotRequired[str]
    Location: NotRequired[str]
    Activate: NotRequired[bool]
    ExpectedBucketOwner: NotRequired[str]


class UpdateS3BucketResourceTypeDef(TypedDict):
    ObjectPrefixes: NotRequired[Sequence[str]]


class UpdateThreatEntitySetRequestTypeDef(TypedDict):
    DetectorId: str
    ThreatEntitySetId: str
    Name: NotRequired[str]
    Location: NotRequired[str]
    ExpectedBucketOwner: NotRequired[str]
    Activate: NotRequired[bool]


class UpdateThreatIntelSetRequestTypeDef(TypedDict):
    DetectorId: str
    ThreatIntelSetId: str
    Name: NotRequired[str]
    Location: NotRequired[str]
    Activate: NotRequired[bool]
    ExpectedBucketOwner: NotRequired[str]


class UpdateTrustedEntitySetRequestTypeDef(TypedDict):
    DetectorId: str
    TrustedEntitySetId: str
    Name: NotRequired[str]
    Location: NotRequired[str]
    ExpectedBucketOwner: NotRequired[str]
    Activate: NotRequired[bool]


class CreateMembersRequestTypeDef(TypedDict):
    DetectorId: str
    AccountDetails: Sequence[AccountDetailTypeDef]


class AccountLevelPermissionsTypeDef(TypedDict):
    BlockPublicAccess: NotRequired[BlockPublicAccessTypeDef]


class AccountOverviewTypeDef(TypedDict):
    AccountId: NotRequired[str]
    AccountStatus: NotRequired[str]
    DetectorId: NotRequired[str]
    Region: NotRequired[str]
    DelegatedAdminAccountId: NotRequired[str]
    TotalMemberAccounts: NotRequired[int]
    TotalFindings: NotRequired[int]
    AffectedAccountCount: NotRequired[int]
    AccountRankings: NotRequired[list[MemberAccountRankingTypeDef]]


UserTypeDef = TypedDict(
    "UserTypeDef",
    {
        "Name": str,
        "Uid": str,
        "Type": str,
        "CredentialUid": NotRequired[str],
        "Account": NotRequired[AccountTypeDef],
    },
)
ActivityTypeDef = TypedDict(
    "ActivityTypeDef",
    {
        "Type": Literal["API_CALL"],
        "Api": NotRequired[ApiCallTypeDef],
    },
)


class FindingDetailTypeDef(TypedDict):
    FindingId: NotRequired[str]
    FindingType: NotRequired[str]
    Severity: NotRequired[str]
    AccountId: NotRequired[str]
    Region: NotRequired[str]
    ActivityWindow: NotRequired[ActivityWindowTypeDef]


class ItemDetailsTypeDef(TypedDict):
    ResourceArn: NotRequired[str]
    ItemPath: NotRequired[str]
    Hash: NotRequired[str]
    AdditionalInfo: NotRequired[AdditionalInfoTypeDef]


class CoverageEksClusterDetailsTypeDef(TypedDict):
    ClusterName: NotRequired[str]
    CoveredNodes: NotRequired[int]
    CompatibleNodes: NotRequired[int]
    AddonDetails: NotRequired[AddonDetailsTypeDef]
    ManagementType: NotRequired[ManagementTypeType]


class CountermeasureActionTypeDef(TypedDict):
    Title: NotRequired[str]
    Description: NotRequired[str]
    Priority: NotRequired[ActionPriorityType]
    DefenseTechnique: NotRequired[str]
    Mitigates: NotRequired[list[str]]
    CliCommands: NotRequired[list[str]]
    DispositionId: NotRequired[int]
    Disposition: NotRequired[DispositionType]
    AffectedResources: NotRequired[list[AffectedResourceTypeDef]]


class CoverageEc2InstanceDetailsTypeDef(TypedDict):
    InstanceId: NotRequired[str]
    InstanceType: NotRequired[str]
    ClusterArn: NotRequired[str]
    AgentDetails: NotRequired[AgentDetailsTypeDef]
    ManagementType: NotRequired[ManagementTypeType]


class AnomalyObjectTypeDef(TypedDict):
    ProfileType: NotRequired[ProfileTypeType]
    ProfileSubtype: NotRequired[ProfileSubtypeType]
    Observations: NotRequired[ObservationsTypeDef]


class ProcessTypeDef(TypedDict):
    Uuid: str
    Name: NotRequired[str]
    Path: NotRequired[str]
    ParentUuid: NotRequired[str]
    Findings: NotRequired[list[FindingReferenceTypeDef]]


class AttackTypeDef(TypedDict):
    Tactic: NotRequired[ThreatReferenceTypeDef]
    Technique: NotRequired[ThreatReferenceTypeDef]
    Findings: NotRequired[list[FindingReferenceTypeDef]]
    Version: NotRequired[str]


class TechniqueCoverageTypeDef(TypedDict):
    Technique: NotRequired[ThreatReferenceTypeDef]
    FindingCount: NotRequired[int]
    FindingTypes: NotRequired[list[str]]


class BaselineTypeDef(TypedDict):
    TotalFindings: NotRequired[int]
    BaselineFindings: NotRequired[list[FindingTypeClassificationTypeDef]]
    AnomalousFindings: NotRequired[list[FindingTypeClassificationTypeDef]]


class BedrockGuardrailDetailsTypeDef(TypedDict):
    GuardrailArn: NotRequired[str]
    GuardrailVersion: NotRequired[str]
    Guardrails: NotRequired[list[BedrockGuardrailTypeDef]]
    GuardrailAction: NotRequired[GuardrailActionType]
    GuardrailSource: NotRequired[GuardrailSourceType]
    ContentPolicyFilters: NotRequired[list[ContentPolicyFilterTypeDef]]


class BucketLevelPermissionsTypeDef(TypedDict):
    AccessControlList: NotRequired[AccessControlListTypeDef]
    BucketPolicy: NotRequired[BucketPolicyTypeDef]
    BlockPublicAccess: NotRequired[BlockPublicAccessTypeDef]


class FindingCriteriaOutputTypeDef(TypedDict):
    Criterion: NotRequired[dict[str, ConditionOutputTypeDef]]


class FindingCriteriaTypeDef(TypedDict):
    Criterion: NotRequired[Mapping[str, ConditionTypeDef]]


class ContainerTypeDef(TypedDict):
    ContainerRuntime: NotRequired[str]
    Id: NotRequired[str]
    Name: NotRequired[str]
    Image: NotRequired[str]
    ImagePrefix: NotRequired[str]
    VolumeMounts: NotRequired[list[VolumeMountTypeDef]]
    SecurityContext: NotRequired[SecurityContextTypeDef]


class ContinuousScanDetailsTypeDef(TypedDict):
    EndTime: TimestampTypeDef
    StartTime: NotRequired[TimestampTypeDef]


class CorrelatedFindingTypeDef(TypedDict):
    FindingType: NotRequired[str]
    Count: NotRequired[int]
    SeverityMax: NotRequired[float]
    CorrelationReasons: NotRequired[list[CorrelationReasonType]]
    FindingIds: NotRequired[list[str]]
    SharedResources: NotRequired[list[SharedResourceTypeDef]]
    SharedBehaviors: NotRequired[list[SharedBehaviorTypeDef]]


class ObservedFindingTypeTypeDef(TypedDict):
    FindingType: NotRequired[str]
    Count: NotRequired[int]
    SeverityMax: NotRequired[float]
    SharedResources: NotRequired[list[SharedResourceTypeDef]]


class CoverageEcsClusterDetailsTypeDef(TypedDict):
    ClusterName: NotRequired[str]
    FargateDetails: NotRequired[FargateDetailsTypeDef]
    ContainerInstanceDetails: NotRequired[ContainerInstanceDetailsTypeDef]


class CoverageFilterCriterionTypeDef(TypedDict):
    CriterionKey: NotRequired[CoverageFilterCriterionKeyType]
    FilterCondition: NotRequired[CoverageFilterConditionTypeDef]


class CreateCustomDetectionRuleAssociationResponseTypeDef(TypedDict):
    RuleAssociation: AssociationDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateFilterResponseTypeDef(TypedDict):
    Name: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateIPSetResponseTypeDef(TypedDict):
    IpSetId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateInvestigationResponseTypeDef(TypedDict):
    InvestigationId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateMalwareProtectionPlanResponseTypeDef(TypedDict):
    MalwareProtectionPlanId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreatePublishingDestinationResponseTypeDef(TypedDict):
    DestinationId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateThreatEntitySetResponseTypeDef(TypedDict):
    ThreatEntitySetId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateThreatIntelSetResponseTypeDef(TypedDict):
    ThreatIntelSetId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateTrustedEntitySetResponseTypeDef(TypedDict):
    TrustedEntitySetId: str
    ResponseMetadata: ResponseMetadataTypeDef


class EmptyResponseMetadataTypeDef(TypedDict):
    ResponseMetadata: ResponseMetadataTypeDef


class GetAdministratorAccountResponseTypeDef(TypedDict):
    Administrator: AdministratorTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetCoverageStatisticsResponseTypeDef(TypedDict):
    CoverageStatistics: CoverageStatisticsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetCustomDetectionRuleAssociationResponseTypeDef(TypedDict):
    RuleAssociation: AssociationDetailTypeDef
    Tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class GetIPSetResponseTypeDef(TypedDict):
    Name: str
    Format: IpSetFormatType
    Location: str
    Status: IpSetStatusType
    Tags: dict[str, str]
    ExpectedBucketOwner: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetInvitationsCountResponseTypeDef(TypedDict):
    InvitationsCount: int
    ResponseMetadata: ResponseMetadataTypeDef


class GetThreatEntitySetResponseTypeDef(TypedDict):
    Name: str
    Format: ThreatEntitySetFormatType
    Location: str
    ExpectedBucketOwner: str
    Status: ThreatEntitySetStatusType
    Tags: dict[str, str]
    CreatedAt: datetime
    UpdatedAt: datetime
    ErrorDetails: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetThreatIntelSetResponseTypeDef(TypedDict):
    Name: str
    Format: ThreatIntelSetFormatType
    Location: str
    Status: ThreatIntelSetStatusType
    Tags: dict[str, str]
    ExpectedBucketOwner: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetTrustedEntitySetResponseTypeDef(TypedDict):
    Name: str
    Format: TrustedEntitySetFormatType
    Location: str
    ExpectedBucketOwner: str
    Status: TrustedEntitySetStatusType
    Tags: dict[str, str]
    CreatedAt: datetime
    UpdatedAt: datetime
    ErrorDetails: str
    ResponseMetadata: ResponseMetadataTypeDef


class ListCustomDetectionRuleAssociationsResponseTypeDef(TypedDict):
    RuleAssociations: list[AssociationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListDetectorsResponseTypeDef(TypedDict):
    DetectorIds: list[str]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListFiltersResponseTypeDef(TypedDict):
    FilterNames: list[str]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListFindingsResponseTypeDef(TypedDict):
    FindingIds: list[str]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListIPSetsResponseTypeDef(TypedDict):
    IpSetIds: list[str]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListOrganizationAdminAccountsResponseTypeDef(TypedDict):
    AdminAccounts: list[AdminAccountTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListTagsForResourceResponseTypeDef(TypedDict):
    Tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class ListThreatEntitySetsResponseTypeDef(TypedDict):
    ThreatEntitySetIds: list[str]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListThreatIntelSetsResponseTypeDef(TypedDict):
    ThreatIntelSetIds: list[str]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListTrustedEntitySetsResponseTypeDef(TypedDict):
    TrustedEntitySetIds: list[str]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class StartMalwareScanResponseTypeDef(TypedDict):
    ScanId: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateFilterResponseTypeDef(TypedDict):
    Name: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateMembersResponseTypeDef(TypedDict):
    UnprocessedAccounts: list[UnprocessedAccountTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DeclineInvitationsResponseTypeDef(TypedDict):
    UnprocessedAccounts: list[UnprocessedAccountTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteInvitationsResponseTypeDef(TypedDict):
    UnprocessedAccounts: list[UnprocessedAccountTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteMembersResponseTypeDef(TypedDict):
    UnprocessedAccounts: list[UnprocessedAccountTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class DisassociateMembersResponseTypeDef(TypedDict):
    UnprocessedAccounts: list[UnprocessedAccountTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class InviteMembersResponseTypeDef(TypedDict):
    UnprocessedAccounts: list[UnprocessedAccountTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class StartMonitoringMembersResponseTypeDef(TypedDict):
    UnprocessedAccounts: list[UnprocessedAccountTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class StopMonitoringMembersResponseTypeDef(TypedDict):
    UnprocessedAccounts: list[UnprocessedAccountTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateMemberDetectorsResponseTypeDef(TypedDict):
    UnprocessedAccounts: list[UnprocessedAccountTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class CreateProtectedResourceOutputTypeDef(TypedDict):
    S3Bucket: NotRequired[CreateS3BucketResourceOutputTypeDef]


class CreateProtectedResourceTypeDef(TypedDict):
    S3Bucket: NotRequired[CreateS3BucketResourceTypeDef]


class CreatePublishingDestinationRequestTypeDef(TypedDict):
    DetectorId: str
    DestinationType: Literal["S3"]
    DestinationProperties: DestinationPropertiesTypeDef
    ClientToken: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class DescribePublishingDestinationResponseTypeDef(TypedDict):
    DestinationId: str
    DestinationType: Literal["S3"]
    Status: PublishingStatusType
    PublishingFailureStartTimestamp: int
    DestinationProperties: DestinationPropertiesTypeDef
    Tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class UpdatePublishingDestinationRequestTypeDef(TypedDict):
    DetectorId: str
    DestinationId: str
    DestinationProperties: NotRequired[DestinationPropertiesTypeDef]


class KubernetesDataSourceFreeTrialTypeDef(TypedDict):
    AuditLogs: NotRequired[DataSourceFreeTrialTypeDef]


class MalwareProtectionDataSourceFreeTrialTypeDef(TypedDict):
    ScanEc2InstanceWithFindings: NotRequired[DataSourceFreeTrialTypeDef]


class ListCustomDetectionRuleAssociationsRequestPaginateTypeDef(TypedDict):
    RuleId: NotRequired[str]
    Mode: NotRequired[AssociationModeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCustomDetectionRuleOrgConfigurationsRequestPaginateTypeDef(TypedDict):
    Status: NotRequired[DetectionRuleConfigurationStatusType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDetectorsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListFiltersRequestPaginateTypeDef(TypedDict):
    DetectorId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListIPSetsRequestPaginateTypeDef(TypedDict):
    DetectorId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListInvestigationRecordsRequestPaginateTypeDef(TypedDict):
    DetectorId: str
    InvestigationId: str
    RecordTypes: NotRequired[Sequence[RecordTypeType]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListInvitationsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListMembersRequestPaginateTypeDef(TypedDict):
    DetectorId: str
    OnlyAssociated: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListOrganizationAdminAccountsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListThreatEntitySetsRequestPaginateTypeDef(TypedDict):
    DetectorId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListThreatIntelSetsRequestPaginateTypeDef(TypedDict):
    DetectorId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTrustedEntitySetsRequestPaginateTypeDef(TypedDict):
    DetectorId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetFindingsRequestTypeDef(TypedDict):
    DetectorId: str
    FindingIds: Sequence[str]
    SortCriteria: NotRequired[SortCriteriaTypeDef]


class ListPublishingDestinationsResponseTypeDef(TypedDict):
    Destinations: list[DestinationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class DetectionCoverageTypeDef(TypedDict):
    ProtectionPlans: NotRequired[list[ProtectionPlanTypeDef]]
    FoundationalDataSources: NotRequired[list[InvestigationDetectorFeatureType]]
    CoverageGaps: NotRequired[str]
    KeyObservation: NotRequired[str]


class DetectionRuleRuntimePlatformsTypeDef(TypedDict):
    Eks: NotRequired[DetectionRuleEksRequirementsTypeDef]
    Ec2: NotRequired[DetectionRuleEc2RequirementsTypeDef]
    EcsFargate: NotRequired[DetectionRuleEcsFargateRequirementsTypeDef]


class ListCustomDetectionRulesRequestPaginateTypeDef(TypedDict):
    Filters: NotRequired[Sequence[DetectionRuleFilterTypeDef]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCustomDetectionRulesRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    Filters: NotRequired[Sequence[DetectionRuleFilterTypeDef]]


class ListCustomDetectionRuleOrgConfigurationsResponseTypeDef(TypedDict):
    Configurations: list[DetectionRuleOrgConfigurationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GetCustomDetectionRuleOrgConfigurationResponseTypeDef(TypedDict):
    Configuration: DetectionRuleOrgConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DetectorFeatureConfigurationResultTypeDef(TypedDict):
    Name: NotRequired[DetectorFeatureResultType]
    Status: NotRequired[FeatureStatusType]
    UpdatedAt: NotRequired[datetime]
    AdditionalConfiguration: NotRequired[list[DetectorAdditionalConfigurationResultTypeDef]]
    ManagedBy: NotRequired[Literal["GUARDDUTY_POLICY"]]


class DetectorFeatureConfigurationTypeDef(TypedDict):
    Name: NotRequired[DetectorFeatureType]
    Status: NotRequired[FeatureStatusType]
    AdditionalConfiguration: NotRequired[Sequence[DetectorAdditionalConfigurationTypeDef]]


class EbsVolumeDetailsTypeDef(TypedDict):
    ScannedVolumeDetails: NotRequired[list[VolumeDetailTypeDef]]
    SkippedVolumeDetails: NotRequired[list[VolumeDetailTypeDef]]


class ScannedResourceDetailsTypeDef(TypedDict):
    EbsVolume: NotRequired[VolumeDetailTypeDef]
    EbsSnapshot: NotRequired[EbsSnapshotTypeDef]


class ScanEc2InstanceWithFindingsResultTypeDef(TypedDict):
    EbsVolumes: NotRequired[EbsVolumesResultTypeDef]


class Ec2InstanceTypeDef(TypedDict):
    AvailabilityZone: NotRequired[str]
    ImageDescription: NotRequired[str]
    InstanceState: NotRequired[str]
    IamInstanceProfile: NotRequired[IamInstanceProfileTypeDef]
    InstanceType: NotRequired[str]
    OutpostArn: NotRequired[str]
    Platform: NotRequired[str]
    ProductCodes: NotRequired[list[ProductCodeTypeDef]]
    Ec2NetworkInterfaceUids: NotRequired[list[str]]


class Ec2NetworkInterfaceTypeDef(TypedDict):
    Ipv6Addresses: NotRequired[list[str]]
    PrivateIpAddresses: NotRequired[list[PrivateIpAddressDetailsTypeDef]]
    PublicIp: NotRequired[str]
    SecurityGroups: NotRequired[list[SecurityGroupTypeDef]]
    SubNetId: NotRequired[str]
    VpcId: NotRequired[str]


class NetworkInterfaceTypeDef(TypedDict):
    Ipv6Addresses: NotRequired[list[str]]
    NetworkInterfaceId: NotRequired[str]
    PrivateDnsName: NotRequired[str]
    PrivateIpAddress: NotRequired[str]
    PrivateIpAddresses: NotRequired[list[PrivateIpAddressDetailsTypeDef]]
    PublicDnsName: NotRequired[str]
    PublicIp: NotRequired[str]
    SecurityGroups: NotRequired[list[SecurityGroupTypeDef]]
    SubnetId: NotRequired[str]
    VpcId: NotRequired[str]


class VpcConfigTypeDef(TypedDict):
    SubnetIds: NotRequired[list[str]]
    VpcId: NotRequired[str]
    SecurityGroups: NotRequired[list[SecurityGroupTypeDef]]


class EksClusterDetailsTypeDef(TypedDict):
    Name: NotRequired[str]
    Arn: NotRequired[str]
    VpcId: NotRequired[str]
    Status: NotRequired[str]
    Tags: NotRequired[list[TagTypeDef]]
    CreatedAt: NotRequired[datetime]


class RdsDbInstanceDetailsTypeDef(TypedDict):
    DbInstanceIdentifier: NotRequired[str]
    Engine: NotRequired[str]
    EngineVersion: NotRequired[str]
    DbClusterIdentifier: NotRequired[str]
    DbInstanceArn: NotRequired[str]
    DbiResourceId: NotRequired[str]
    Tags: NotRequired[list[TagTypeDef]]


class RdsLimitlessDbDetailsTypeDef(TypedDict):
    DbShardGroupIdentifier: NotRequired[str]
    DbShardGroupResourceId: NotRequired[str]
    DbShardGroupArn: NotRequired[str]
    Engine: NotRequired[str]
    EngineVersion: NotRequired[str]
    DbClusterIdentifier: NotRequired[str]
    Tags: NotRequired[list[TagTypeDef]]


class RdsLoginActivityTypeDef(TypedDict):
    Outcome: NotRequired[str]
    Rate: NotRequired[str]
    AnomalyContext: NotRequired[str]
    LoginCount: NotRequired[int]
    ActivityWindow: NotRequired[ActivityWindowTypeDef]
    Enrichment: NotRequired[EnrichmentTypeDef]


class EvidenceTypeDef(TypedDict):
    ThreatIntelligenceDetails: NotRequired[list[ThreatIntelligenceDetailTypeDef]]


class FetchQueryTypeDef(TypedDict):
    Criteria: NotRequired[list[FetchCriterionTypeDef]]
    TimeWindow: NotRequired[FetchTimeWindowTypeDef]
    RowLimit: NotRequired[int]
    AccountId: NotRequired[str]
    Indicator: NotRequired[str]
    IndicatorType: NotRequired[InvestigationIndicatorTypeType]
    FindingType: NotRequired[str]
    FindingId: NotRequired[str]


class FetchResultTypeDef(TypedDict):
    ItemIds: NotRequired[list[str]]
    TotalCount: NotRequired[int]
    Features: NotRequired[list[InvestigationDetectorFeatureConfigurationTypeDef]]
    Verdict: NotRequired[FetchVerdictType]
    Documentation: NotRequired[FindingTypeDocumentationTypeDef]


class FilterCriterionTypeDef(TypedDict):
    CriterionKey: NotRequired[CriterionKeyType]
    FilterCondition: NotRequired[FilterConditionTypeDef]


class ListMalwareScansFilterCriterionTypeDef(TypedDict):
    ListMalwareScansCriterionKey: NotRequired[ListMalwareScansCriterionKeyType]
    FilterCondition: NotRequired[FilterConditionTypeDef]


class FindingStatisticsTypeDef(TypedDict):
    CountBySeverity: NotRequired[dict[str, int]]
    GroupedByAccount: NotRequired[list[AccountStatisticsTypeDef]]
    GroupedByDate: NotRequired[list[DateStatisticsTypeDef]]
    GroupedByFindingType: NotRequired[list[FindingTypeStatisticsTypeDef]]
    GroupedByResource: NotRequired[list[ResourceStatisticsTypeDef]]
    GroupedBySeverity: NotRequired[list[SeverityStatisticsTypeDef]]


class FindingsSummaryTypeDef(TypedDict):
    TotalFindings: NotRequired[int]
    SeverityBreakdown: NotRequired[SeverityBreakdownTypeDef]
    TopFindingTypes: NotRequired[list[FindingTypeCountTypeDef]]
    ByTimeWindow: NotRequired[list[TimeWindowGroupTypeDef]]


class OrganizationFindingsSummaryTypeDef(TypedDict):
    TotalFindings: NotRequired[int]
    SeverityBreakdown: NotRequired[SeverityBreakdownTypeDef]
    TopFindingTypes: NotRequired[list[FindingTypeCountTypeDef]]
    ByTimeWindow: NotRequired[list[TimeWindowGroupTypeDef]]
    TotalAccountCount: NotRequired[int]
    AffectedAccountCount: NotRequired[int]


class TrendTypeDef(TypedDict):
    Granularity: NotRequired[TimeGranularityType]
    StartedAt: NotRequired[datetime]
    EndedAt: NotRequired[datetime]
    TotalFindings: NotRequired[int]
    ByTimeWindow: NotRequired[list[TimeWindowGroupTypeDef]]


class GetMasterAccountResponseTypeDef(TypedDict):
    Master: MasterTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetMembersResponseTypeDef(TypedDict):
    Members: list[MemberTypeDef]
    UnprocessedAccounts: list[UnprocessedAccountTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ListMembersResponseTypeDef(TypedDict):
    Members: list[MemberTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GetUsageStatisticsRequestTypeDef(TypedDict):
    DetectorId: str
    UsageStatisticType: UsageStatisticTypeType
    UsageCriteria: UsageCriteriaTypeDef
    Unit: NotRequired[str]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class VolumeTypeDef(TypedDict):
    Name: NotRequired[str]
    HostPath: NotRequired[HostPathTypeDef]


class KubernetesUserDetailsTypeDef(TypedDict):
    Username: NotRequired[str]
    Uid: NotRequired[str]
    Groups: NotRequired[list[str]]
    SessionName: NotRequired[list[str]]
    ImpersonatedUser: NotRequired[ImpersonatedUserTypeDef]


class MalwareProtectionFindingsScanConfigurationTypeDef(TypedDict):
    TriggerType: NotRequired[TriggerTypeType]
    IncrementalScanDetails: NotRequired[IncrementalScanDetailsTypeDef]


class S3ActivityTypeDef(TypedDict):
    Api: NotRequired[str]
    AffectedBucket: NotRequired[str]
    OtherS3Activity: NotRequired[str]
    NonS3Activity: NotRequired[str]
    SessionAssessment: NotRequired[str]
    EventCount: NotRequired[int]
    Actor: NotRequired[InvestigationActorTypeDef]
    SourceIp: NotRequired[str]
    Enrichment: NotRequired[EnrichmentTypeDef]
    ActivityWindow: NotRequired[ActivityWindowTypeDef]


class InvestigationFilterCriteriaTypeDef(TypedDict):
    Criterion: NotRequired[
        Mapping[InvestigationFilterCriterionKeyType, InvestigationFilterConditionTypeDef]
    ]


class InvestigationMalwareScanTypeDef(TypedDict):
    ScanId: NotRequired[str]
    ScanType: NotRequired[MalwareProtectionScanTypeType]
    ScanCategory: NotRequired[ScanCategoryType]
    TriggerFindingId: NotRequired[str]
    EngineSources: NotRequired[str]
    ScanStartedAt: NotRequired[datetime]
    ScanCompletedAt: NotRequired[datetime]
    FilesScanned: NotRequired[int]
    GigabytesScanned: NotRequired[float]
    VolumesScanned: NotRequired[int]
    InfectedFileCount: NotRequired[int]
    ResourceType: NotRequired[str]
    ResourceIdentifier: NotRequired[str]
    HighestSeverity: NotRequired[str]
    HighestSeverityThreatName: NotRequired[str]
    UniqueThreatCount: NotRequired[int]
    TotalInfectedItems: NotRequired[int]
    Threats: NotRequired[list[MalwareThreatTypeDef]]


class InvestigationMetadataTypeDef(TypedDict):
    Version: str
    Product: ProductTypeDef


class InvestigationResourceDataTypeDef(TypedDict):
    Ec2Instance: NotRequired[InvestigationEc2InstanceTypeDef]
    LambdaFunction: NotRequired[LambdaFunctionTypeDef]
    RdsDbInstance: NotRequired[RdsDbInstanceTypeDef]
    RdsDbUser: NotRequired[RdsDbUserTypeDef]
    EksCluster: NotRequired[InvestigationEksClusterTypeDef]
    EcsCluster: NotRequired[InvestigationEcsClusterTypeDef]


class InvestigationScopeTypeDef(TypedDict):
    InvestigationType: NotRequired[InvestigationTypeType]
    FindingId: NotRequired[str]
    AccountId: NotRequired[str]
    AdminAccountId: NotRequired[str]
    QueryTimeWindow: NotRequired[QueryTimeWindowTypeDef]


class ListInvestigationsResponseTypeDef(TypedDict):
    Investigations: list[InvestigationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class InvestigationThreatAssessmentTypeDef(TypedDict):
    Reputation: NotRequired[ReputationTypeDef]
    ThreatConfidence: NotRequired[ThreatConfidenceType]
    Classification: NotRequired[str]
    Assessment: NotRequired[str]
    AuthenticationContext: NotRequired[str]
    RdsControlPlaneActivity: NotRequired[str]
    IpAccountActivity: NotRequired[str]
    CredentialCompromise: NotRequired[str]


class ListInvitationsResponseTypeDef(TypedDict):
    Invitations: list[InvitationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class KubernetesActivityTypeDef(TypedDict):
    ApiCall: NotRequired[KubernetesApiCallTypeDef]
    Anomaly: NotRequired[KubernetesAnomalyTypeDef]
    Workload: NotRequired[InvestigationKubernetesWorkloadTypeDef]
    Enrichment: NotRequired[EnrichmentTypeDef]


class KubernetesConfigurationResultTypeDef(TypedDict):
    AuditLogs: KubernetesAuditLogsConfigurationResultTypeDef


class KubernetesConfigurationTypeDef(TypedDict):
    AuditLogs: KubernetesAuditLogsConfigurationTypeDef


class ProcessDetailsTypeDef(TypedDict):
    Name: NotRequired[str]
    ExecutablePath: NotRequired[str]
    ExecutableSha256: NotRequired[str]
    NamespacePid: NotRequired[int]
    Pwd: NotRequired[str]
    Pid: NotRequired[int]
    StartTime: NotRequired[datetime]
    Uuid: NotRequired[str]
    ParentUuid: NotRequired[str]
    User: NotRequired[str]
    UserId: NotRequired[int]
    Euid: NotRequired[int]
    Lineage: NotRequired[list[LineageObjectTypeDef]]


class ListCustomDetectionRulesResponseTypeDef(TypedDict):
    Rules: list[RuleSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListMalwareProtectionPlansResponseTypeDef(TypedDict):
    MalwareProtectionPlans: list[MalwareProtectionPlanSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListMalwareScansResponseTypeDef(TypedDict):
    Scans: list[MalwareScanTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class MalwareProtectionConfigurationTypeDef(TypedDict):
    ScanEc2InstanceWithFindings: NotRequired[ScanEc2InstanceWithFindingsTypeDef]


class MalwareProtectionPlanActionsTypeDef(TypedDict):
    Tagging: NotRequired[MalwareProtectionPlanTaggingActionTypeDef]


class MemberFeaturesConfigurationResultTypeDef(TypedDict):
    Name: NotRequired[OrgFeatureType]
    Status: NotRequired[FeatureStatusType]
    UpdatedAt: NotRequired[datetime]
    AdditionalConfiguration: NotRequired[list[MemberAdditionalConfigurationResultTypeDef]]
    ManagedBy: NotRequired[Literal["GUARDDUTY_POLICY"]]


class MemberFeaturesConfigurationTypeDef(TypedDict):
    Name: NotRequired[OrgFeatureType]
    Status: NotRequired[FeatureStatusType]
    AdditionalConfiguration: NotRequired[Sequence[MemberAdditionalConfigurationTypeDef]]


NetworkActivityTypeDef = TypedDict(
    "NetworkActivityTypeDef",
    {
        "Protocol": NotRequired[str],
        "Direction": NotRequired[str],
        "Method": NotRequired[str],
        "Blocked": NotRequired[str],
        "Platform": NotRequired[str],
        "Ports": NotRequired[NetworkPortsTypeDef],
        "Traffic": NotRequired[NetworkTrafficTypeDef],
        "Anomaly": NotRequired[NetworkAnomalyTypeDef],
        "Dns": NotRequired[DnsContextTypeDef],
        "Counts": NotRequired[NetworkCountsTypeDef],
        "Enrichment": NotRequired[EnrichmentTypeDef],
    },
)


class NetworkEndpointTypeDef(TypedDict):
    Id: str
    Ip: NotRequired[str]
    Domain: NotRequired[str]
    Port: NotRequired[int]
    Location: NotRequired[NetworkGeoLocationTypeDef]
    AutonomousSystem: NotRequired[AutonomousSystemTypeDef]
    Connection: NotRequired[NetworkConnectionTypeDef]


class OrganizationFeatureConfigurationResultTypeDef(TypedDict):
    Name: NotRequired[OrgFeatureType]
    AutoEnable: NotRequired[OrgFeatureStatusType]
    AdditionalConfiguration: NotRequired[list[OrganizationAdditionalConfigurationResultTypeDef]]


class OrganizationFeatureConfigurationTypeDef(TypedDict):
    Name: NotRequired[OrgFeatureType]
    AutoEnable: NotRequired[OrgFeatureStatusType]
    AdditionalConfiguration: NotRequired[Sequence[OrganizationAdditionalConfigurationTypeDef]]


class OrganizationScanEc2InstanceWithFindingsResultTypeDef(TypedDict):
    EbsVolumes: NotRequired[OrganizationEbsVolumesResultTypeDef]


class OrganizationScanEc2InstanceWithFindingsTypeDef(TypedDict):
    EbsVolumes: NotRequired[OrganizationEbsVolumesTypeDef]


class OrganizationFeatureStatisticsTypeDef(TypedDict):
    Name: NotRequired[OrgFeatureType]
    EnabledAccountsCount: NotRequired[int]
    AdditionalConfiguration: NotRequired[
        list[OrganizationFeatureStatisticsAdditionalConfigurationTypeDef]
    ]


class OrganizationKubernetesConfigurationResultTypeDef(TypedDict):
    AuditLogs: OrganizationKubernetesAuditLogsConfigurationResultTypeDef


class OrganizationKubernetesConfigurationTypeDef(TypedDict):
    AuditLogs: OrganizationKubernetesAuditLogsConfigurationTypeDef


class RemoteIpDetailsTypeDef(TypedDict):
    City: NotRequired[CityTypeDef]
    Country: NotRequired[CountryTypeDef]
    GeoLocation: NotRequired[GeoLocationTypeDef]
    IpAddressV4: NotRequired[str]
    IpAddressV6: NotRequired[str]
    Organization: NotRequired[OrganizationTypeDef]


class S3BucketTypeDef(TypedDict):
    OwnerId: NotRequired[str]
    CreatedAt: NotRequired[datetime]
    EncryptionType: NotRequired[str]
    EncryptionKeyArn: NotRequired[str]
    EffectivePermission: NotRequired[str]
    PublicReadAccess: NotRequired[PublicAccessStatusType]
    PublicWriteAccess: NotRequired[PublicAccessStatusType]
    AccountPublicAccess: NotRequired[PublicAccessConfigurationTypeDef]
    BucketPublicAccess: NotRequired[PublicAccessConfigurationTypeDef]
    S3ObjectUids: NotRequired[list[str]]


class RecoveryPointDetailsTypeDef(TypedDict):
    RecoveryPointArn: NotRequired[str]
    BackupVaultName: NotRequired[str]
    ContinuousScanDetails: NotRequired[ScanConfigurationContinuousScanDetailsTypeDef]


class ScanConfigurationRecoveryPointTypeDef(TypedDict):
    BackupVaultName: NotRequired[str]
    ContinuousScanDetails: NotRequired[ScanConfigurationContinuousScanDetailsTypeDef]


class RuntimeSignalsTypeDef(TypedDict):
    SignalGroups: NotRequired[list[SignalGroupTypeDef]]
    KeyObservation: NotRequired[str]


class SendObjectMalwareScanRequestTypeDef(TypedDict):
    S3Object: NotRequired[S3ObjectForSendObjectMalwareScanTypeDef]


class ScanConditionOutputTypeDef(TypedDict):
    MapEquals: list[ScanConditionPairTypeDef]


class ScanConditionTypeDef(TypedDict):
    MapEquals: Sequence[ScanConditionPairTypeDef]


class ScanThreatNameTypeDef(TypedDict):
    Name: NotRequired[str]
    Severity: NotRequired[str]
    ItemCount: NotRequired[int]
    FilePaths: NotRequired[list[ScanFilePathTypeDef]]


class ScanTypeDef(TypedDict):
    DetectorId: NotRequired[str]
    AdminDetectorId: NotRequired[str]
    ScanId: NotRequired[str]
    ScanStatus: NotRequired[ScanStatusType]
    FailureReason: NotRequired[str]
    ScanStartTime: NotRequired[datetime]
    ScanEndTime: NotRequired[datetime]
    TriggerDetails: NotRequired[TriggerDetailsTypeDef]
    ResourceDetails: NotRequired[ResourceDetailsTypeDef]
    ScanResultDetails: NotRequired[ScanResultDetailsTypeDef]
    AccountId: NotRequired[str]
    TotalBytes: NotRequired[int]
    FileCount: NotRequired[int]
    AttachedVolumes: NotRequired[list[VolumeDetailTypeDef]]
    ScanType: NotRequired[ScanTypeType]


class UsageAccountResultTypeDef(TypedDict):
    AccountId: NotRequired[str]
    Total: NotRequired[TotalTypeDef]


class UsageDataSourceResultTypeDef(TypedDict):
    DataSource: NotRequired[DataSourceType]
    Total: NotRequired[TotalTypeDef]


class UsageFeatureResultTypeDef(TypedDict):
    Feature: NotRequired[UsageFeatureType]
    Total: NotRequired[TotalTypeDef]


class UsageResourceResultTypeDef(TypedDict):
    Resource: NotRequired[str]
    Total: NotRequired[TotalTypeDef]


class UsageTopAccountResultTypeDef(TypedDict):
    AccountId: NotRequired[str]
    Total: NotRequired[TotalTypeDef]


class UpdateProtectedResourceTypeDef(TypedDict):
    S3Bucket: NotRequired[UpdateS3BucketResourceTypeDef]


class ActorTypeDef(TypedDict):
    Id: str
    User: NotRequired[UserTypeDef]
    Session: NotRequired[SessionTypeDef]
    Process: NotRequired[ActorProcessTypeDef]


SignalTypeDef = TypedDict(
    "SignalTypeDef",
    {
        "Uid": str,
        "Type": SignalTypeType,
        "Name": str,
        "CreatedAt": datetime,
        "UpdatedAt": datetime,
        "FirstSeenAt": datetime,
        "LastSeenAt": datetime,
        "Count": int,
        "Description": NotRequired[str],
        "Severity": NotRequired[float],
        "ResourceUids": NotRequired[list[str]],
        "ActorIds": NotRequired[list[str]],
        "EndpointIds": NotRequired[list[str]],
        "SignalIndicators": NotRequired[list[IndicatorTypeDef]],
        "Activities": NotRequired[list[ActivityTypeDef]],
    },
)


class ScanResultThreatTypeDef(TypedDict):
    Name: NotRequired[str]
    Source: NotRequired[DetectionSourceType]
    Count: NotRequired[int]
    Hash: NotRequired[str]
    ItemDetails: NotRequired[list[ItemDetailsTypeDef]]


class ThreatTypeDef(TypedDict):
    Name: NotRequired[str]
    Source: NotRequired[str]
    ItemPaths: NotRequired[list[ItemPathTypeDef]]
    Count: NotRequired[int]
    Hash: NotRequired[str]
    ItemDetails: NotRequired[list[ItemDetailsTypeDef]]


class CountermeasureTypeDef(TypedDict):
    DefenseTactic: NotRequired[DefenseTacticType]
    Actions: NotRequired[list[CountermeasureActionTypeDef]]
    Description: NotRequired[str]


class AnomalyUnusualTypeDef(TypedDict):
    Behavior: NotRequired[dict[str, dict[str, AnomalyObjectTypeDef]]]


class AttackPhaseTypeDef(TypedDict):
    Phase: NotRequired[AttackPhaseNameType]
    Description: NotRequired[str]
    Attacks: NotRequired[list[AttackTypeDef]]


class TacticCoverageTypeDef(TypedDict):
    Phase: NotRequired[AttackPhaseNameType]
    FindingCount: NotRequired[int]
    FindingTypes: NotRequired[list[str]]
    Techniques: NotRequired[list[TechniqueCoverageTypeDef]]


class PermissionConfigurationTypeDef(TypedDict):
    BucketLevelPermissions: NotRequired[BucketLevelPermissionsTypeDef]
    AccountLevelPermissions: NotRequired[AccountLevelPermissionsTypeDef]


class GetFilterResponseTypeDef(TypedDict):
    Name: str
    Description: str
    Action: FilterActionType
    Rank: int
    FindingCriteria: FindingCriteriaOutputTypeDef
    Tags: dict[str, str]
    CreatedAt: datetime
    UpdatedAt: datetime
    Version: int
    ResponseMetadata: ResponseMetadataTypeDef


FindingCriteriaUnionTypeDef = Union[FindingCriteriaTypeDef, FindingCriteriaOutputTypeDef]


class RecoveryPointTypeDef(TypedDict):
    BackupVaultName: str
    ContinuousScanDetails: NotRequired[ContinuousScanDetailsTypeDef]


class RelatedFindingsTypeDef(TypedDict):
    Correlated: NotRequired[list[CorrelatedFindingTypeDef]]
    Observed: NotRequired[list[ObservedFindingTypeTypeDef]]


class CoverageResourceDetailsTypeDef(TypedDict):
    EksClusterDetails: NotRequired[CoverageEksClusterDetailsTypeDef]
    EcsClusterDetails: NotRequired[CoverageEcsClusterDetailsTypeDef]
    Ec2InstanceDetails: NotRequired[CoverageEc2InstanceDetailsTypeDef]
    ResourceType: NotRequired[ResourceTypeType]


class CoverageFilterCriteriaTypeDef(TypedDict):
    FilterCriterion: NotRequired[Sequence[CoverageFilterCriterionTypeDef]]


CreateProtectedResourceUnionTypeDef = Union[
    CreateProtectedResourceTypeDef, CreateProtectedResourceOutputTypeDef
]


class DataSourcesFreeTrialTypeDef(TypedDict):
    CloudTrail: NotRequired[DataSourceFreeTrialTypeDef]
    DnsLogs: NotRequired[DataSourceFreeTrialTypeDef]
    FlowLogs: NotRequired[DataSourceFreeTrialTypeDef]
    S3Logs: NotRequired[DataSourceFreeTrialTypeDef]
    Kubernetes: NotRequired[KubernetesDataSourceFreeTrialTypeDef]
    MalwareProtection: NotRequired[MalwareProtectionDataSourceFreeTrialTypeDef]


class DetectionRuleRuntimeMonitoringDetailsTypeDef(TypedDict):
    Platforms: NotRequired[DetectionRuleRuntimePlatformsTypeDef]


class ScannedResourceTypeDef(TypedDict):
    ScannedResourceArn: NotRequired[str]
    ScannedResourceType: NotRequired[MalwareProtectionResourceTypeType]
    ScannedResourceStatus: NotRequired[MalwareProtectionScanStatusType]
    ScanStatusReason: NotRequired[ScanStatusReasonType]
    ResourceDetails: NotRequired[ScannedResourceDetailsTypeDef]


class MalwareProtectionConfigurationResultTypeDef(TypedDict):
    ScanEc2InstanceWithFindings: NotRequired[ScanEc2InstanceWithFindingsResultTypeDef]
    ServiceRole: NotRequired[str]


class InstanceDetailsTypeDef(TypedDict):
    AvailabilityZone: NotRequired[str]
    IamInstanceProfile: NotRequired[IamInstanceProfileTypeDef]
    ImageDescription: NotRequired[str]
    ImageId: NotRequired[str]
    InstanceId: NotRequired[str]
    InstanceState: NotRequired[str]
    InstanceType: NotRequired[str]
    OutpostArn: NotRequired[str]
    LaunchTime: NotRequired[str]
    NetworkInterfaces: NotRequired[list[NetworkInterfaceTypeDef]]
    Platform: NotRequired[str]
    ProductCodes: NotRequired[list[ProductCodeTypeDef]]
    Tags: NotRequired[list[TagTypeDef]]


class LambdaDetailsTypeDef(TypedDict):
    FunctionArn: NotRequired[str]
    FunctionName: NotRequired[str]
    Description: NotRequired[str]
    LastModifiedAt: NotRequired[datetime]
    RevisionId: NotRequired[str]
    FunctionVersion: NotRequired[str]
    Role: NotRequired[str]
    VpcConfig: NotRequired[VpcConfigTypeDef]
    Tags: NotRequired[list[TagTypeDef]]


class FetchRecordTypeDef(TypedDict):
    FetchType: FetchTypeType
    Query: NotRequired[FetchQueryTypeDef]
    Result: NotRequired[FetchResultTypeDef]


class FilterCriteriaTypeDef(TypedDict):
    FilterCriterion: NotRequired[Sequence[FilterCriterionTypeDef]]


class ListMalwareScansFilterCriteriaTypeDef(TypedDict):
    ListMalwareScansFilterCriterion: NotRequired[Sequence[ListMalwareScansFilterCriterionTypeDef]]


class GetFindingsStatisticsResponseTypeDef(TypedDict):
    FindingStatistics: FindingStatisticsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class OrganizationAnalysisTypeDef(TypedDict):
    FindingsSummary: NotRequired[OrganizationFindingsSummaryTypeDef]
    AccountBreakdown: NotRequired[list[AccountSummaryTypeDef]]


class InvestigationAccountAnalysisTypeDef(TypedDict):
    Trend: NotRequired[TrendTypeDef]
    Baseline: NotRequired[BaselineTypeDef]


class EcsTaskDetailsTypeDef(TypedDict):
    Arn: NotRequired[str]
    DefinitionArn: NotRequired[str]
    Version: NotRequired[str]
    TaskCreatedAt: NotRequired[datetime]
    StartedAt: NotRequired[datetime]
    StartedBy: NotRequired[str]
    Tags: NotRequired[list[TagTypeDef]]
    Volumes: NotRequired[list[VolumeTypeDef]]
    Containers: NotRequired[list[ContainerTypeDef]]
    Group: NotRequired[str]
    LaunchType: NotRequired[str]


KubernetesWorkloadDetailsTypeDef = TypedDict(
    "KubernetesWorkloadDetailsTypeDef",
    {
        "Name": NotRequired[str],
        "Type": NotRequired[str],
        "Uid": NotRequired[str],
        "Namespace": NotRequired[str],
        "HostNetwork": NotRequired[bool],
        "ServiceAccountName": NotRequired[str],
        "Containers": NotRequired[list[ContainerTypeDef]],
        "Volumes": NotRequired[list[VolumeTypeDef]],
        "HostIPC": NotRequired[bool],
        "HostPID": NotRequired[bool],
    },
)


class ListInvestigationsRequestPaginateTypeDef(TypedDict):
    DetectorId: str
    FilterCriteria: NotRequired[InvestigationFilterCriteriaTypeDef]
    SortCriteria: NotRequired[InvestigationSortCriteriaTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListInvestigationsRequestTypeDef(TypedDict):
    DetectorId: str
    FilterCriteria: NotRequired[InvestigationFilterCriteriaTypeDef]
    SortCriteria: NotRequired[InvestigationSortCriteriaTypeDef]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class InvestigationResourceTypeDef(TypedDict):
    Uid: str
    ResourceType: InvestigationResourceTypeType
    Name: NotRequired[str]
    Data: NotRequired[InvestigationResourceDataTypeDef]


RuntimeContextTypeDef = TypedDict(
    "RuntimeContextTypeDef",
    {
        "ModifyingProcess": NotRequired[ProcessDetailsTypeDef],
        "ModifiedAt": NotRequired[datetime],
        "ScriptPath": NotRequired[str],
        "LibraryPath": NotRequired[str],
        "LdPreloadValue": NotRequired[str],
        "SocketPath": NotRequired[str],
        "RuncBinaryPath": NotRequired[str],
        "ReleaseAgentPath": NotRequired[str],
        "MountSource": NotRequired[str],
        "MountTarget": NotRequired[str],
        "FileSystemType": NotRequired[str],
        "Flags": NotRequired[list[str]],
        "ModuleName": NotRequired[str],
        "ModuleFilePath": NotRequired[str],
        "ModuleSha256": NotRequired[str],
        "ShellHistoryFilePath": NotRequired[str],
        "TargetProcess": NotRequired[ProcessDetailsTypeDef],
        "AddressFamily": NotRequired[str],
        "IanaProtocolNumber": NotRequired[int],
        "MemoryRegions": NotRequired[list[str]],
        "ToolName": NotRequired[str],
        "ToolCategory": NotRequired[str],
        "ServiceName": NotRequired[str],
        "CommandLineExample": NotRequired[str],
        "ThreatFilePath": NotRequired[str],
        "FileOperation": NotRequired[str],
        "FilePath": NotRequired[str],
        "RelatedFilePaths": NotRequired[list[str]],
    },
)


class DataSourceConfigurationsTypeDef(TypedDict):
    S3Logs: NotRequired[S3LogsConfigurationTypeDef]
    Kubernetes: NotRequired[KubernetesConfigurationTypeDef]
    MalwareProtection: NotRequired[MalwareProtectionConfigurationTypeDef]


class GetMalwareProtectionPlanResponseTypeDef(TypedDict):
    Arn: str
    Role: str
    ProtectedResource: CreateProtectedResourceOutputTypeDef
    Actions: MalwareProtectionPlanActionsTypeDef
    CreatedAt: datetime
    Status: MalwareProtectionPlanStatusType
    StatusReasons: list[MalwareProtectionPlanStatusReasonTypeDef]
    Tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class OrganizationMalwareProtectionConfigurationResultTypeDef(TypedDict):
    ScanEc2InstanceWithFindings: NotRequired[OrganizationScanEc2InstanceWithFindingsResultTypeDef]


class OrganizationMalwareProtectionConfigurationTypeDef(TypedDict):
    ScanEc2InstanceWithFindings: NotRequired[OrganizationScanEc2InstanceWithFindingsTypeDef]


class OrganizationStatisticsTypeDef(TypedDict):
    TotalAccountsCount: NotRequired[int]
    MemberAccountsCount: NotRequired[int]
    ActiveAccountsCount: NotRequired[int]
    EnabledAccountsCount: NotRequired[int]
    CountByFeature: NotRequired[list[OrganizationFeatureStatisticsTypeDef]]


AwsApiCallActionTypeDef = TypedDict(
    "AwsApiCallActionTypeDef",
    {
        "Api": NotRequired[str],
        "CallerType": NotRequired[str],
        "DomainDetails": NotRequired[DomainDetailsTypeDef],
        "ErrorCode": NotRequired[str],
        "UserAgent": NotRequired[str],
        "RemoteIpDetails": NotRequired[RemoteIpDetailsTypeDef],
        "ServiceName": NotRequired[str],
        "RemoteAccountDetails": NotRequired[RemoteAccountDetailsTypeDef],
        "AffectedResources": NotRequired[dict[str, str]],
    },
)


class KubernetesApiCallActionTypeDef(TypedDict):
    RequestUri: NotRequired[str]
    Verb: NotRequired[str]
    Resource: NotRequired[str]
    Subresource: NotRequired[str]
    Namespace: NotRequired[str]
    ResourceName: NotRequired[str]
    SourceIps: NotRequired[list[str]]
    UserAgent: NotRequired[str]
    RemoteIpDetails: NotRequired[RemoteIpDetailsTypeDef]
    StatusCode: NotRequired[int]
    Parameters: NotRequired[str]


NetworkConnectionActionTypeDef = TypedDict(
    "NetworkConnectionActionTypeDef",
    {
        "Blocked": NotRequired[bool],
        "ConnectionDirection": NotRequired[str],
        "LocalPortDetails": NotRequired[LocalPortDetailsTypeDef],
        "Protocol": NotRequired[str],
        "LocalIpDetails": NotRequired[LocalIpDetailsTypeDef],
        "LocalNetworkInterface": NotRequired[str],
        "RemoteIpDetails": NotRequired[RemoteIpDetailsTypeDef],
        "RemotePortDetails": NotRequired[RemotePortDetailsTypeDef],
    },
)


class PortProbeDetailTypeDef(TypedDict):
    LocalPortDetails: NotRequired[LocalPortDetailsTypeDef]
    LocalIpDetails: NotRequired[LocalIpDetailsTypeDef]
    RemoteIpDetails: NotRequired[RemoteIpDetailsTypeDef]


class RdsLoginAttemptActionTypeDef(TypedDict):
    RemoteIpDetails: NotRequired[RemoteIpDetailsTypeDef]
    LoginAttributes: NotRequired[list[LoginAttributeTypeDef]]


ResourceDataTypeDef = TypedDict(
    "ResourceDataTypeDef",
    {
        "S3Bucket": NotRequired[S3BucketTypeDef],
        "Ec2Instance": NotRequired[Ec2InstanceTypeDef],
        "AccessKey": NotRequired[AccessKeyTypeDef],
        "Ec2NetworkInterface": NotRequired[Ec2NetworkInterfaceTypeDef],
        "S3Object": NotRequired[S3ObjectTypeDef],
        "EksCluster": NotRequired[EksClusterTypeDef],
        "KubernetesWorkload": NotRequired[KubernetesWorkloadTypeDef],
        "Container": NotRequired[ContainerFindingResourceTypeDef],
        "EcsCluster": NotRequired[EcsClusterTypeDef],
        "EcsTask": NotRequired[EcsTaskTypeDef],
        "IamInstanceProfile": NotRequired[IamInstanceProfileV2TypeDef],
        "AutoscalingAutoScalingGroup": NotRequired[AutoscalingAutoScalingGroupTypeDef],
        "Ec2LaunchTemplate": NotRequired[Ec2LaunchTemplateTypeDef],
        "Ec2Vpc": NotRequired[Ec2VpcTypeDef],
        "Ec2Image": NotRequired[Ec2ImageTypeDef],
        "CloudformationStack": NotRequired[CloudformationStackTypeDef],
        "BedrockGuardrail": NotRequired[BedrockGuardrailResourceTypeDef],
    },
)


class ScanConfigurationTypeDef(TypedDict):
    Role: NotRequired[str]
    TriggerDetails: NotRequired[TriggerDetailsTypeDef]
    IncrementalScanDetails: NotRequired[IncrementalScanDetailsTypeDef]
    RecoveryPoint: NotRequired[ScanConfigurationRecoveryPointTypeDef]


class ScanResourceCriteriaOutputTypeDef(TypedDict):
    Include: NotRequired[dict[Literal["EC2_INSTANCE_TAG"], ScanConditionOutputTypeDef]]
    Exclude: NotRequired[dict[Literal["EC2_INSTANCE_TAG"], ScanConditionOutputTypeDef]]


class ScanResourceCriteriaTypeDef(TypedDict):
    Include: NotRequired[Mapping[Literal["EC2_INSTANCE_TAG"], ScanConditionTypeDef]]
    Exclude: NotRequired[Mapping[Literal["EC2_INSTANCE_TAG"], ScanConditionTypeDef]]


class ThreatDetectedByNameTypeDef(TypedDict):
    ItemCount: NotRequired[int]
    UniqueThreatNameCount: NotRequired[int]
    Shortened: NotRequired[bool]
    ThreatNames: NotRequired[list[ScanThreatNameTypeDef]]


class DescribeMalwareScansResponseTypeDef(TypedDict):
    Scans: list[ScanTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class UsageTopAccountsResultTypeDef(TypedDict):
    Feature: NotRequired[UsageFeatureType]
    Accounts: NotRequired[list[UsageTopAccountResultTypeDef]]


class UpdateMalwareProtectionPlanRequestTypeDef(TypedDict):
    MalwareProtectionPlanId: str
    Role: NotRequired[str]
    Actions: NotRequired[MalwareProtectionPlanActionsTypeDef]
    ProtectedResource: NotRequired[UpdateProtectedResourceTypeDef]


class GetMalwareScanResultDetailsTypeDef(TypedDict):
    ScanResultStatus: NotRequired[ScanResultStatusType]
    SkippedFileCount: NotRequired[int]
    FailedFileCount: NotRequired[int]
    ThreatFoundFileCount: NotRequired[int]
    TotalFileCount: NotRequired[int]
    TotalBytes: NotRequired[int]
    UniqueThreatCount: NotRequired[int]
    Threats: NotRequired[list[ScanResultThreatTypeDef]]


class MalwareScanDetailsTypeDef(TypedDict):
    Threats: NotRequired[list[ThreatTypeDef]]
    ScanId: NotRequired[str]
    ScanType: NotRequired[MalwareProtectionScanTypeType]
    ScanCategory: NotRequired[ScanCategoryType]
    ScanConfiguration: NotRequired[MalwareProtectionFindingsScanConfigurationTypeDef]
    UniqueThreatCount: NotRequired[int]


class AnomalyTypeDef(TypedDict):
    Profiles: NotRequired[dict[str, dict[str, list[AnomalyObjectTypeDef]]]]
    Unusual: NotRequired[AnomalyUnusualTypeDef]


class ThreatAssessmentTypeDef(TypedDict):
    AttackProgression: NotRequired[list[AttackPhaseTypeDef]]
    ThreatActorProfile: NotRequired[str]


class AccountAnalysisTypeDef(TypedDict):
    FindingsSummary: NotRequired[FindingsSummaryTypeDef]
    TacticCoverage: NotRequired[list[TacticCoverageTypeDef]]
    AffectedResources: NotRequired[list[AccountAffectedResourceTypeDef]]


class DistributionTypeDef(TypedDict):
    Dimension: DistributionDimensionType
    TotalFindings: NotRequired[int]
    SeverityBreakdown: NotRequired[SeverityBreakdownTypeDef]
    FindingTypes: NotRequired[list[TypeDistributionTypeDef]]
    TopFindingTypes: NotRequired[list[FindingTypeCountTypeDef]]
    Resources: NotRequired[list[ResourceDistributionTypeDef]]
    AttackVectors: NotRequired[list[TacticCoverageTypeDef]]
    Archive: NotRequired[ArchiveDistributionTypeDef]


class PublicAccessTypeDef(TypedDict):
    PermissionConfiguration: NotRequired[PermissionConfigurationTypeDef]
    EffectivePermission: NotRequired[str]


class CreateFilterRequestTypeDef(TypedDict):
    DetectorId: str
    Name: str
    FindingCriteria: FindingCriteriaUnionTypeDef
    Description: NotRequired[str]
    Action: NotRequired[FilterActionType]
    Rank: NotRequired[int]
    ClientToken: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class GetFindingsStatisticsRequestTypeDef(TypedDict):
    DetectorId: str
    FindingStatisticTypes: NotRequired[Sequence[Literal["COUNT_BY_SEVERITY"]]]
    FindingCriteria: NotRequired[FindingCriteriaUnionTypeDef]
    GroupBy: NotRequired[GroupByTypeType]
    OrderBy: NotRequired[OrderByType]
    MaxResults: NotRequired[int]


class ListFindingsRequestPaginateTypeDef(TypedDict):
    DetectorId: str
    FindingCriteria: NotRequired[FindingCriteriaUnionTypeDef]
    SortCriteria: NotRequired[SortCriteriaTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListFindingsRequestTypeDef(TypedDict):
    DetectorId: str
    FindingCriteria: NotRequired[FindingCriteriaUnionTypeDef]
    SortCriteria: NotRequired[SortCriteriaTypeDef]
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]


class UpdateFilterRequestTypeDef(TypedDict):
    DetectorId: str
    FilterName: str
    Description: NotRequired[str]
    Action: NotRequired[FilterActionType]
    Rank: NotRequired[int]
    FindingCriteria: NotRequired[FindingCriteriaUnionTypeDef]


class StartMalwareScanConfigurationTypeDef(TypedDict):
    Role: str
    IncrementalScanDetails: NotRequired[IncrementalScanDetailsTypeDef]
    RecoveryPoint: NotRequired[RecoveryPointTypeDef]


class CoverageResourceTypeDef(TypedDict):
    ResourceId: NotRequired[str]
    DetectorId: NotRequired[str]
    AccountId: NotRequired[str]
    ResourceDetails: NotRequired[CoverageResourceDetailsTypeDef]
    CoverageStatus: NotRequired[CoverageStatusType]
    Issue: NotRequired[str]
    UpdatedAt: NotRequired[datetime]


class GetCoverageStatisticsRequestTypeDef(TypedDict):
    DetectorId: str
    StatisticsType: Sequence[CoverageStatisticsTypeType]
    FilterCriteria: NotRequired[CoverageFilterCriteriaTypeDef]


class ListCoverageRequestPaginateTypeDef(TypedDict):
    DetectorId: str
    FilterCriteria: NotRequired[CoverageFilterCriteriaTypeDef]
    SortCriteria: NotRequired[CoverageSortCriteriaTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCoverageRequestTypeDef(TypedDict):
    DetectorId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    FilterCriteria: NotRequired[CoverageFilterCriteriaTypeDef]
    SortCriteria: NotRequired[CoverageSortCriteriaTypeDef]


class CreateMalwareProtectionPlanRequestTypeDef(TypedDict):
    Role: str
    ProtectedResource: CreateProtectedResourceUnionTypeDef
    ClientToken: NotRequired[str]
    Actions: NotRequired[MalwareProtectionPlanActionsTypeDef]
    Tags: NotRequired[Mapping[str, str]]


class AccountFreeTrialInfoTypeDef(TypedDict):
    AccountId: NotRequired[str]
    DataSources: NotRequired[DataSourcesFreeTrialTypeDef]
    Features: NotRequired[list[FreeTrialFeatureConfigurationResultTypeDef]]


class RuleDetailTypeDef(TypedDict):
    RuleId: str
    Arn: str
    Name: str
    Description: str
    Severity: DetectionRuleSeverityType
    DataSource: DetectionRuleDataSourceType
    Tactic: str
    Technique: str
    Service: str
    Definition: RuleDefinitionTypeDef
    CreatedAt: datetime
    Language: NotRequired[Literal["SQL"]]
    Schema: NotRequired[Literal["CloudTrail"]]
    RuntimeMonitoringDetails: NotRequired[DetectionRuleRuntimeMonitoringDetailsTypeDef]
    UpdatedAt: NotRequired[datetime]


class DataSourceConfigurationsResultTypeDef(TypedDict):
    CloudTrail: CloudTrailConfigurationResultTypeDef
    DNSLogs: DNSLogsConfigurationResultTypeDef
    FlowLogs: FlowLogsConfigurationResultTypeDef
    S3Logs: S3LogsConfigurationResultTypeDef
    Kubernetes: NotRequired[KubernetesConfigurationResultTypeDef]
    MalwareProtection: NotRequired[MalwareProtectionConfigurationResultTypeDef]


class UnprocessedDataSourcesResultTypeDef(TypedDict):
    MalwareProtection: NotRequired[MalwareProtectionConfigurationResultTypeDef]


class DescribeMalwareScansRequestPaginateTypeDef(TypedDict):
    DetectorId: str
    FilterCriteria: NotRequired[FilterCriteriaTypeDef]
    SortCriteria: NotRequired[SortCriteriaTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeMalwareScansRequestTypeDef(TypedDict):
    DetectorId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    FilterCriteria: NotRequired[FilterCriteriaTypeDef]
    SortCriteria: NotRequired[SortCriteriaTypeDef]


class ListMalwareScansRequestPaginateTypeDef(TypedDict):
    FilterCriteria: NotRequired[ListMalwareScansFilterCriteriaTypeDef]
    SortCriteria: NotRequired[SortCriteriaTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListMalwareScansRequestTypeDef(TypedDict):
    MaxResults: NotRequired[int]
    NextToken: NotRequired[str]
    FilterCriteria: NotRequired[ListMalwareScansFilterCriteriaTypeDef]
    SortCriteria: NotRequired[SortCriteriaTypeDef]


class AnalysisRecordTypeDef(TypedDict):
    AnalysisType: AnalysisTypeType
    ThreatAssessment: NotRequired[InvestigationThreatAssessmentTypeDef]
    KubernetesPolicyViolation: NotRequired[KubernetesPolicyViolationTypeDef]
    S3Analysis: NotRequired[S3AnalysisTypeDef]
    Processes: NotRequired[list[ProcessTypeDef]]
    AccountAnalysis: NotRequired[InvestigationAccountAnalysisTypeDef]
    Indicators: NotRequired[list[InvestigationIndicatorTypeDef]]


class EcsClusterDetailsTypeDef(TypedDict):
    Name: NotRequired[str]
    Arn: NotRequired[str]
    Status: NotRequired[str]
    ActiveServicesCount: NotRequired[int]
    RegisteredContainerInstancesCount: NotRequired[int]
    RunningTasksCount: NotRequired[int]
    Tags: NotRequired[list[TagTypeDef]]
    TaskDetails: NotRequired[EcsTaskDetailsTypeDef]


class KubernetesDetailsTypeDef(TypedDict):
    KubernetesUserDetails: NotRequired[KubernetesUserDetailsTypeDef]
    KubernetesWorkloadDetails: NotRequired[KubernetesWorkloadDetailsTypeDef]


class RuntimeDetailsTypeDef(TypedDict):
    Process: NotRequired[ProcessDetailsTypeDef]
    Context: NotRequired[RuntimeContextTypeDef]


class CreateDetectorRequestTypeDef(TypedDict):
    Enable: bool
    ClientToken: NotRequired[str]
    FindingPublishingFrequency: NotRequired[FindingPublishingFrequencyType]
    DataSources: NotRequired[DataSourceConfigurationsTypeDef]
    Tags: NotRequired[Mapping[str, str]]
    Features: NotRequired[Sequence[DetectorFeatureConfigurationTypeDef]]


class UpdateDetectorRequestTypeDef(TypedDict):
    DetectorId: str
    Enable: NotRequired[bool]
    FindingPublishingFrequency: NotRequired[FindingPublishingFrequencyType]
    DataSources: NotRequired[DataSourceConfigurationsTypeDef]
    Features: NotRequired[Sequence[DetectorFeatureConfigurationTypeDef]]


class UpdateMemberDetectorsRequestTypeDef(TypedDict):
    DetectorId: str
    AccountIds: Sequence[str]
    DataSources: NotRequired[DataSourceConfigurationsTypeDef]
    Features: NotRequired[Sequence[MemberFeaturesConfigurationTypeDef]]


class OrganizationDataSourceConfigurationsResultTypeDef(TypedDict):
    S3Logs: OrganizationS3LogsConfigurationResultTypeDef
    Kubernetes: NotRequired[OrganizationKubernetesConfigurationResultTypeDef]
    MalwareProtection: NotRequired[OrganizationMalwareProtectionConfigurationResultTypeDef]


class OrganizationDataSourceConfigurationsTypeDef(TypedDict):
    S3Logs: NotRequired[OrganizationS3LogsConfigurationTypeDef]
    Kubernetes: NotRequired[OrganizationKubernetesConfigurationTypeDef]
    MalwareProtection: NotRequired[OrganizationMalwareProtectionConfigurationTypeDef]


class OrganizationDetailsTypeDef(TypedDict):
    UpdatedAt: NotRequired[datetime]
    OrganizationStatistics: NotRequired[OrganizationStatisticsTypeDef]


class PortProbeActionTypeDef(TypedDict):
    Blocked: NotRequired[bool]
    PortProbeDetails: NotRequired[list[PortProbeDetailTypeDef]]


class ResourceV2TypeDef(TypedDict):
    Uid: str
    ResourceType: FindingResourceTypeType
    Name: NotRequired[str]
    AccountId: NotRequired[str]
    Region: NotRequired[str]
    Service: NotRequired[str]
    CloudPartition: NotRequired[str]
    Tags: NotRequired[list[TagTypeDef]]
    Data: NotRequired[ResourceDataTypeDef]


class GetMalwareScanSettingsResponseTypeDef(TypedDict):
    ScanResourceCriteria: ScanResourceCriteriaOutputTypeDef
    EbsSnapshotPreservation: EbsSnapshotPreservationType
    ResponseMetadata: ResponseMetadataTypeDef


ScanResourceCriteriaUnionTypeDef = Union[
    ScanResourceCriteriaTypeDef, ScanResourceCriteriaOutputTypeDef
]


class ScanDetectionsTypeDef(TypedDict):
    ScannedItemCount: NotRequired[ScannedItemCountTypeDef]
    ThreatsDetectedItemCount: NotRequired[ThreatsDetectedItemCountTypeDef]
    HighestSeverityThreatDetails: NotRequired[HighestSeverityThreatDetailsTypeDef]
    ThreatDetectedByName: NotRequired[ThreatDetectedByNameTypeDef]


class UsageStatisticsTypeDef(TypedDict):
    SumByAccount: NotRequired[list[UsageAccountResultTypeDef]]
    TopAccountsByFeature: NotRequired[list[UsageTopAccountsResultTypeDef]]
    SumByDataSource: NotRequired[list[UsageDataSourceResultTypeDef]]
    SumByResource: NotRequired[list[UsageResourceResultTypeDef]]
    TopResources: NotRequired[list[UsageResourceResultTypeDef]]
    SumByFeature: NotRequired[list[UsageFeatureResultTypeDef]]


class GetMalwareScanResponseTypeDef(TypedDict):
    ScanId: str
    DetectorId: str
    AdminDetectorId: str
    ResourceArn: str
    ResourceType: MalwareProtectionResourceTypeType
    ScannedResourcesCount: int
    SkippedResourcesCount: int
    FailedResourcesCount: int
    ScannedResources: list[ScannedResourceTypeDef]
    ScanConfiguration: ScanConfigurationTypeDef
    ScanCategory: ScanCategoryType
    ScanStatus: MalwareProtectionScanStatusType
    ScanStatusReason: ScanStatusReasonType
    ScanType: MalwareProtectionScanTypeType
    ScanStartedAt: datetime
    ScanCompletedAt: datetime
    ScanResultDetails: GetMalwareScanResultDetailsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class InvestigationSummaryDataTypeDef(TypedDict):
    FindingType: NotRequired[str]
    ThreatAssessment: NotRequired[ThreatAssessmentTypeDef]
    Countermeasures: NotRequired[list[CountermeasureTypeDef]]
    AccountAnalysis: NotRequired[AccountAnalysisTypeDef]
    OrganizationAnalysis: NotRequired[OrganizationAnalysisTypeDef]
    KeyObservations: NotRequired[KeyObservationsTypeDef]
    Recommendations: NotRequired[list[RecommendationTypeDef]]


class ObservationRecordTypeDef(TypedDict):
    ObservationType: ObservationTypeType
    FindingDetail: NotRequired[FindingDetailTypeDef]
    Resource: NotRequired[InvestigationResourceTypeDef]
    NetworkActivity: NotRequired[NetworkActivityTypeDef]
    RdsLoginActivity: NotRequired[RdsLoginActivityTypeDef]
    S3Activity: NotRequired[S3ActivityTypeDef]
    KubernetesActivity: NotRequired[KubernetesActivityTypeDef]
    MalwareScan: NotRequired[InvestigationMalwareScanTypeDef]
    RelatedFindings: NotRequired[RelatedFindingsTypeDef]
    DetectionCoverage: NotRequired[DetectionCoverageTypeDef]
    AccountOverview: NotRequired[AccountOverviewTypeDef]
    Recommendations: NotRequired[list[RecommendationTypeDef]]
    RuntimeSignals: NotRequired[RuntimeSignalsTypeDef]
    Distribution: NotRequired[DistributionTypeDef]
    RepresentativeResources: NotRequired[list[RepresentativeFindingTypeDef]]
    Indicators: NotRequired[list[InvestigationIndicatorTypeDef]]


S3BucketDetailTypeDef = TypedDict(
    "S3BucketDetailTypeDef",
    {
        "Arn": NotRequired[str],
        "Name": NotRequired[str],
        "Type": NotRequired[str],
        "CreatedAt": NotRequired[datetime],
        "Owner": NotRequired[OwnerTypeDef],
        "Tags": NotRequired[list[TagTypeDef]],
        "DefaultServerSideEncryption": NotRequired[DefaultServerSideEncryptionTypeDef],
        "PublicAccess": NotRequired[PublicAccessTypeDef],
        "S3ObjectDetails": NotRequired[list[S3ObjectDetailTypeDef]],
    },
)


class StartMalwareScanRequestTypeDef(TypedDict):
    ResourceArn: str
    ClientToken: NotRequired[str]
    ScanConfiguration: NotRequired[StartMalwareScanConfigurationTypeDef]


class ListCoverageResponseTypeDef(TypedDict):
    Resources: list[CoverageResourceTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GetRemainingFreeTrialDaysResponseTypeDef(TypedDict):
    Accounts: list[AccountFreeTrialInfoTypeDef]
    UnprocessedAccounts: list[UnprocessedAccountTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GetCustomDetectionRuleResponseTypeDef(TypedDict):
    Rule: RuleDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetDetectorResponseTypeDef(TypedDict):
    CreatedAt: str
    FindingPublishingFrequency: FindingPublishingFrequencyType
    ServiceRole: str
    Status: DetectorStatusType
    UpdatedAt: str
    DataSources: DataSourceConfigurationsResultTypeDef
    Tags: dict[str, str]
    Features: list[DetectorFeatureConfigurationResultTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class MemberDataSourceConfigurationTypeDef(TypedDict):
    AccountId: str
    DataSources: DataSourceConfigurationsResultTypeDef
    Features: NotRequired[list[MemberFeaturesConfigurationResultTypeDef]]


class CreateDetectorResponseTypeDef(TypedDict):
    DetectorId: str
    UnprocessedDataSources: UnprocessedDataSourcesResultTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeOrganizationConfigurationResponseTypeDef(TypedDict):
    AutoEnable: bool
    MemberAccountLimitReached: bool
    DataSources: OrganizationDataSourceConfigurationsResultTypeDef
    Features: list[OrganizationFeatureConfigurationResultTypeDef]
    AutoEnableOrganizationMembers: AutoEnableMembersType
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class UpdateOrganizationConfigurationRequestTypeDef(TypedDict):
    DetectorId: str
    AutoEnable: NotRequired[bool]
    DataSources: NotRequired[OrganizationDataSourceConfigurationsTypeDef]
    Features: NotRequired[Sequence[OrganizationFeatureConfigurationTypeDef]]
    AutoEnableOrganizationMembers: NotRequired[AutoEnableMembersType]


class GetOrganizationStatisticsResponseTypeDef(TypedDict):
    OrganizationDetails: OrganizationDetailsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ActionTypeDef(TypedDict):
    ActionType: NotRequired[str]
    AwsApiCallAction: NotRequired[AwsApiCallActionTypeDef]
    DnsRequestAction: NotRequired[DnsRequestActionTypeDef]
    NetworkConnectionAction: NotRequired[NetworkConnectionActionTypeDef]
    PortProbeAction: NotRequired[PortProbeActionTypeDef]
    KubernetesApiCallAction: NotRequired[KubernetesApiCallActionTypeDef]
    KubernetesPermissionCheckedDetails: NotRequired[KubernetesPermissionCheckedDetailsTypeDef]
    KubernetesRoleBindingDetails: NotRequired[KubernetesRoleBindingDetailsTypeDef]
    KubernetesRoleDetails: NotRequired[KubernetesRoleDetailsTypeDef]
    RdsLoginAttemptAction: NotRequired[RdsLoginAttemptActionTypeDef]


class SequenceTypeDef(TypedDict):
    Uid: str
    Description: str
    Signals: list[SignalTypeDef]
    Actors: NotRequired[list[ActorTypeDef]]
    Resources: NotRequired[list[ResourceV2TypeDef]]
    Endpoints: NotRequired[list[NetworkEndpointTypeDef]]
    SequenceIndicators: NotRequired[list[IndicatorTypeDef]]
    AdditionalSequenceTypes: NotRequired[list[str]]


class UpdateMalwareScanSettingsRequestTypeDef(TypedDict):
    DetectorId: str
    ScanResourceCriteria: NotRequired[ScanResourceCriteriaUnionTypeDef]
    EbsSnapshotPreservation: NotRequired[EbsSnapshotPreservationType]


class EbsVolumeScanDetailsTypeDef(TypedDict):
    ScanId: NotRequired[str]
    ScanStartedAt: NotRequired[datetime]
    ScanCompletedAt: NotRequired[datetime]
    TriggerFindingId: NotRequired[str]
    Sources: NotRequired[list[str]]
    ScanDetections: NotRequired[ScanDetectionsTypeDef]
    ScanType: NotRequired[ScanTypeType]


class GetUsageStatisticsResponseTypeDef(TypedDict):
    UsageStatistics: UsageStatisticsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class InvestigationTypeDef(TypedDict):
    InvestigationId: str
    Status: InvestigationStatusType
    TriggerPrompt: str
    TriggeredBy: str
    Metadata: NotRequired[InvestigationMetadataTypeDef]
    Cloud: NotRequired[CloudDetailsTypeDef]
    RiskLevel: NotRequired[RiskLevelType]
    Risk: NotRequired[str]
    Confidence: NotRequired[ConfidenceType]
    Summary: NotRequired[str]
    SummaryData: NotRequired[InvestigationSummaryDataTypeDef]
    Scope: NotRequired[InvestigationScopeTypeDef]
    StartTime: NotRequired[datetime]
    EndTime: NotRequired[datetime]
    Error: NotRequired[str]


class SupportingDataTypeDef(TypedDict):
    Fetch: NotRequired[FetchRecordTypeDef]
    Analysis: NotRequired[AnalysisRecordTypeDef]
    Observation: NotRequired[ObservationRecordTypeDef]
    Metadata: NotRequired[MetadataRecordTypeDef]


class ResourceTypeDef(TypedDict):
    AccessKeyDetails: NotRequired[AccessKeyDetailsTypeDef]
    S3BucketDetails: NotRequired[list[S3BucketDetailTypeDef]]
    InstanceDetails: NotRequired[InstanceDetailsTypeDef]
    EksClusterDetails: NotRequired[EksClusterDetailsTypeDef]
    KubernetesDetails: NotRequired[KubernetesDetailsTypeDef]
    ResourceType: NotRequired[str]
    EbsVolumeDetails: NotRequired[EbsVolumeDetailsTypeDef]
    EcsClusterDetails: NotRequired[EcsClusterDetailsTypeDef]
    ContainerDetails: NotRequired[ContainerTypeDef]
    LambdaDetails: NotRequired[LambdaDetailsTypeDef]
    RdsDbInstanceDetails: NotRequired[RdsDbInstanceDetailsTypeDef]
    RdsLimitlessDbDetails: NotRequired[RdsLimitlessDbDetailsTypeDef]
    RdsDbUserDetails: NotRequired[RdsDbUserDetailsTypeDef]
    EbsSnapshotDetails: NotRequired[EbsSnapshotDetailsTypeDef]
    Ec2ImageDetails: NotRequired[Ec2ImageDetailsTypeDef]
    RecoveryPointDetails: NotRequired[RecoveryPointDetailsTypeDef]
    BedrockGuardrailDetails: NotRequired[BedrockGuardrailDetailsTypeDef]
    ModelDetails: NotRequired[list[ModelDetailTypeDef]]


class GetMemberDetectorsResponseTypeDef(TypedDict):
    MemberDataSourceConfigurations: list[MemberDataSourceConfigurationTypeDef]
    UnprocessedAccounts: list[UnprocessedAccountTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


DetectionTypeDef = TypedDict(
    "DetectionTypeDef",
    {
        "Anomaly": NotRequired[AnomalyTypeDef],
        "Sequence": NotRequired[SequenceTypeDef],
    },
)


class GetInvestigationResponseTypeDef(TypedDict):
    Investigation: InvestigationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


InvestigationRecordTypeDef = TypedDict(
    "InvestigationRecordTypeDef",
    {
        "RecordId": str,
        "Type": RecordTypeType,
        "Title": str,
        "CreatedAt": datetime,
        "Narrative": NotRequired[str],
        "SupportingData": NotRequired[SupportingDataTypeDef],
    },
)
ServiceTypeDef = TypedDict(
    "ServiceTypeDef",
    {
        "Action": NotRequired[ActionTypeDef],
        "Evidence": NotRequired[EvidenceTypeDef],
        "Archived": NotRequired[bool],
        "Count": NotRequired[int],
        "DetectorId": NotRequired[str],
        "EventFirstSeen": NotRequired[str],
        "EventLastSeen": NotRequired[str],
        "ResourceRole": NotRequired[str],
        "ServiceName": NotRequired[str],
        "UserFeedback": NotRequired[str],
        "AdditionalInfo": NotRequired[ServiceAdditionalInfoTypeDef],
        "FeatureName": NotRequired[str],
        "EbsVolumeScanDetails": NotRequired[EbsVolumeScanDetailsTypeDef],
        "RuntimeDetails": NotRequired[RuntimeDetailsTypeDef],
        "Detection": NotRequired[DetectionTypeDef],
        "MalwareScanDetails": NotRequired[MalwareScanDetailsTypeDef],
    },
)


class ListInvestigationRecordsResponseTypeDef(TypedDict):
    InvestigationId: str
    Status: InvestigationStatusType
    Records: list[InvestigationRecordTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


FindingTypeDef = TypedDict(
    "FindingTypeDef",
    {
        "AccountId": str,
        "Arn": str,
        "CreatedAt": str,
        "Id": str,
        "Region": str,
        "Resource": ResourceTypeDef,
        "SchemaVersion": str,
        "Severity": float,
        "Type": str,
        "UpdatedAt": str,
        "Confidence": NotRequired[float],
        "Description": NotRequired[str],
        "Partition": NotRequired[str],
        "Service": NotRequired[ServiceTypeDef],
        "Title": NotRequired[str],
        "AssociatedAttackSequenceArn": NotRequired[str],
        "CustomDetectionRuleName": NotRequired[str],
    },
)


class GetFindingsResponseTypeDef(TypedDict):
    Findings: list[FindingTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
