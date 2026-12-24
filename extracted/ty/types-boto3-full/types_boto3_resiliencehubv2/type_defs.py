"""
Type annotations for resiliencehubv2 service type definitions.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_resiliencehubv2/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_boto3_resiliencehubv2.type_defs import AchievabilityTypeDef

    data: AchievabilityTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Union

from .literals import (
    AccountTargetingType,
    AchievabilityStatusType,
    ActorTypeType,
    AlarmStateType,
    AssertionSourceType,
    AssessmentErrorCodeType,
    AssessmentStatusType,
    AssessmentStepType,
    DependencyCriticalityType,
    DependencyDiscoveryInputType,
    DependencyDiscoveryStatusType,
    DependencyInsightsErrorCodeType,
    DependencyInsightsStatusType,
    DevOpsAgentConfidenceType,
    DevOpsAgentConnectionStatusType,
    DevOpsAgentInvestigationStatusType,
    DevOpsAgentVerdictType,
    EksLabelSelectorOperatorType,
    EnablementStatusType,
    FailureCategoryType,
    FindingSeverityType,
    FindingStatusType,
    InputSourceTypeType,
    InsightsCategoryType,
    MultiAzDisasterRecoveryApproachType,
    MultiRegionDisasterRecoveryApproachType,
    ParameterTypeType,
    PolicyComponentType,
    PolicyDisassociationReasonType,
    PolicyEventTypeType,
    PolicyValueSourceType,
    QueryGranularityType,
    ReportGenerationErrorCodeType,
    ReportGenerationStatusType,
    ReportTypeType,
    ResourceDiscoveryErrorCodeType,
    ResourceDiscoveryRunStatusType,
    ScoreBandType,
    ScoreSignalNameType,
    ScoreSignalStatusType,
    ScoringConfigurationScopeType,
    ScoringConfigurationSourceType,
    ServiceEventTypeType,
    ServiceFunctionCriticalityType,
    ServiceFunctionSourceType,
    ServiceScoreEventTypeType,
    SortOrderType,
    StopConditionSourceType,
    SystemEventTypeType,
    TestBoundaryType,
    TestEvaluationCriteriaType,
    TestRunDependencySourceType,
    TestRunReasonCodeType,
    TestRunSourceEventErrorCodeType,
    TestRunSourceTypeType,
    TestRunStatusType,
    TestSourceOutcomeType,
    TestSourceTypeType,
    TestTemplateEvaluationCriteriaType,
    TestTemplateSourceType,
    TestTemplateTestBoundaryType,
    TopologyTypeType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AchievabilityTypeDef",
    "AlarmStateChangeDetailTypeDef",
    "AssertionCreatedMetadataTypeDef",
    "AssertionDeletedMetadataTypeDef",
    "AssertionTypeDef",
    "AssertionUpdatedMetadataTypeDef",
    "AssessmentCostTypeDef",
    "AssessmentSummaryTypeDef",
    "AssociatedSystemOutputTypeDef",
    "AssociatedSystemTypeDef",
    "AssociatedSystemUnionTypeDef",
    "AttributedResourceTypeDef",
    "AvailabilitySloTypeDef",
    "CreateAssertionRequestTypeDef",
    "CreateAssertionResponseTypeDef",
    "CreateInputSourceRequestTypeDef",
    "CreateInputSourceResponseTypeDef",
    "CreatePolicyRequestTypeDef",
    "CreatePolicyResponseTypeDef",
    "CreateReportRequestTypeDef",
    "CreateReportResponseTypeDef",
    "CreateServiceFunctionRequestTypeDef",
    "CreateServiceFunctionResourcesRequestTypeDef",
    "CreateServiceFunctionResourcesResponseTypeDef",
    "CreateServiceFunctionResponseTypeDef",
    "CreateServiceRequestTypeDef",
    "CreateServiceResponseTypeDef",
    "CreateSystemRequestTypeDef",
    "CreateSystemResponseTypeDef",
    "CreateTestRequestTypeDef",
    "CreateTestResponseTypeDef",
    "CreateTestTemplateRequestTypeDef",
    "CreateTestTemplateResponseTypeDef",
    "CreateTestTemplateVersionRequestTypeDef",
    "CreateTestTemplateVersionResponseTypeDef",
    "CreateUserJourneyRequestTypeDef",
    "CreateUserJourneyResponseTypeDef",
    "CrossAccountRoleTypeDef",
    "DataRecoveryTargetsTypeDef",
    "DeleteAssertionRequestTypeDef",
    "DeleteAssertionResponseTypeDef",
    "DeleteInputSourceRequestTypeDef",
    "DeleteInputSourceResponseTypeDef",
    "DeletePolicyRequestTypeDef",
    "DeletePolicyResponseTypeDef",
    "DeleteServiceFunctionRequestTypeDef",
    "DeleteServiceFunctionResourcesRequestTypeDef",
    "DeleteServiceFunctionResourcesResponseTypeDef",
    "DeleteServiceFunctionResponseTypeDef",
    "DeleteServiceRequestTypeDef",
    "DeleteServiceResponseTypeDef",
    "DeleteSystemRequestTypeDef",
    "DeleteSystemResponseTypeDef",
    "DeleteTestRequestTypeDef",
    "DeleteTestResponseTypeDef",
    "DeleteTestSourcesRequestTypeDef",
    "DeleteTestTemplateRequestTypeDef",
    "DeleteTestTemplateResponseTypeDef",
    "DeleteUserJourneyRequestTypeDef",
    "DeleteUserJourneyResponseTypeDef",
    "DependencyDiscoveryConfigTypeDef",
    "DependencyInsightTypeDef",
    "DependencySummaryTypeDef",
    "DevOpsAgentConfigurationTypeDef",
    "DevOpsAgentConfigurationViewTypeDef",
    "DevOpsAgentInvestigationTypeDef",
    "DisasterRecoverySourceTypeDef",
    "EdgePropertySummaryTypeDef",
    "EffectivePolicyValuesTypeDef",
    "EksLabelSelectorOutputTypeDef",
    "EksLabelSelectorRequirementOutputTypeDef",
    "EksLabelSelectorRequirementTypeDef",
    "EksLabelSelectorRequirementUnionTypeDef",
    "EksLabelSelectorTypeDef",
    "EksLabelSelectorUnionTypeDef",
    "EksSourceOutputTypeDef",
    "EksSourceTypeDef",
    "EksSourceUnionTypeDef",
    "EventActorTypeDef",
    "ExperimentDetailsTypeDef",
    "FailedReportOutputTypeDef",
    "FailureModeAssessmentRecencySignalTypeDef",
    "FailureModeAssessmentSignalsTypeDef",
    "FailureModeFindingResolutionRateDetailsTypeDef",
    "FailureModeFindingResolutionRateSignalTypeDef",
    "FailureModeFindingSeverityDetailsTypeDef",
    "FailureModeFindingSeveritySignalTypeDef",
    "FindingSummaryTypeDef",
    "FindingTypeDef",
    "GetDependencyInsightsRequestTypeDef",
    "GetDependencyInsightsResponseTypeDef",
    "GetFailureModeFindingRequestTypeDef",
    "GetFailureModeFindingResponseTypeDef",
    "GetPolicyRequestTypeDef",
    "GetPolicyResponseTypeDef",
    "GetResilienceScoreRequestTypeDef",
    "GetResilienceScoreResponseTypeDef",
    "GetScoringConfigurationResponseTypeDef",
    "GetServiceRequestTypeDef",
    "GetServiceRequestWaitExtraTypeDef",
    "GetServiceRequestWaitTypeDef",
    "GetServiceResponseTypeDef",
    "GetSystemRequestTypeDef",
    "GetSystemResponseTypeDef",
    "GetTestRequestTypeDef",
    "GetTestResponseTypeDef",
    "GetTestRunRequestTypeDef",
    "GetTestRunResponseTypeDef",
    "GetTestTemplateRequestTypeDef",
    "GetTestTemplateResponseTypeDef",
    "GetUserJourneyRequestTypeDef",
    "GetUserJourneyResponseTypeDef",
    "ImportAppRequestTypeDef",
    "ImportAppResponseTypeDef",
    "ImportPolicyRequestTypeDef",
    "ImportPolicyResponseTypeDef",
    "InfrastructureAndCodeRecommendationTypeDef",
    "InputSourceSummaryTypeDef",
    "InputSourceTypeDef",
    "ListAssertionsRequestPaginateTypeDef",
    "ListAssertionsRequestTypeDef",
    "ListAssertionsResponseTypeDef",
    "ListDependenciesRequestPaginateTypeDef",
    "ListDependenciesRequestTypeDef",
    "ListDependenciesResponseTypeDef",
    "ListFailureModeAssessmentsRequestPaginateTypeDef",
    "ListFailureModeAssessmentsRequestTypeDef",
    "ListFailureModeAssessmentsRequestWaitTypeDef",
    "ListFailureModeAssessmentsResponseTypeDef",
    "ListFailureModeFindingsRequestPaginateTypeDef",
    "ListFailureModeFindingsRequestTypeDef",
    "ListFailureModeFindingsResponseTypeDef",
    "ListInputSourcesRequestPaginateTypeDef",
    "ListInputSourcesRequestTypeDef",
    "ListInputSourcesResponseTypeDef",
    "ListPoliciesRequestPaginateTypeDef",
    "ListPoliciesRequestTypeDef",
    "ListPoliciesResponseTypeDef",
    "ListPolicyEventsRequestPaginateTypeDef",
    "ListPolicyEventsRequestTypeDef",
    "ListPolicyEventsResponseTypeDef",
    "ListReportsRequestPaginateTypeDef",
    "ListReportsRequestTypeDef",
    "ListReportsRequestWaitTypeDef",
    "ListReportsResponseTypeDef",
    "ListResolvedTestRunTargetResourcesRequestPaginateTypeDef",
    "ListResolvedTestRunTargetResourcesRequestTypeDef",
    "ListResolvedTestRunTargetResourcesResponseTypeDef",
    "ListResourcesRequestPaginateTypeDef",
    "ListResourcesRequestTypeDef",
    "ListResourcesResponseTypeDef",
    "ListServiceEventsRequestPaginateTypeDef",
    "ListServiceEventsRequestTypeDef",
    "ListServiceEventsResponseTypeDef",
    "ListServiceFunctionsRequestPaginateTypeDef",
    "ListServiceFunctionsRequestTypeDef",
    "ListServiceFunctionsResponseTypeDef",
    "ListServiceScoreEventsRequestPaginateTypeDef",
    "ListServiceScoreEventsRequestTypeDef",
    "ListServiceScoreEventsResponseTypeDef",
    "ListServiceTopologyEdgesRequestPaginateTypeDef",
    "ListServiceTopologyEdgesRequestTypeDef",
    "ListServiceTopologyEdgesResponseTypeDef",
    "ListServicesRequestPaginateTypeDef",
    "ListServicesRequestTypeDef",
    "ListServicesResponseTypeDef",
    "ListSystemEventsRequestPaginateTypeDef",
    "ListSystemEventsRequestTypeDef",
    "ListSystemEventsResponseTypeDef",
    "ListSystemsRequestPaginateTypeDef",
    "ListSystemsRequestTypeDef",
    "ListSystemsResponseTypeDef",
    "ListTagsForResourceRequestTypeDef",
    "ListTagsForResourceResponseTypeDef",
    "ListTestRunDependenciesRequestPaginateTypeDef",
    "ListTestRunDependenciesRequestTypeDef",
    "ListTestRunDependenciesResponseTypeDef",
    "ListTestRunEventsRequestPaginateTypeDef",
    "ListTestRunEventsRequestTypeDef",
    "ListTestRunEventsResponseTypeDef",
    "ListTestRunSourceEventsRequestPaginateTypeDef",
    "ListTestRunSourceEventsRequestTypeDef",
    "ListTestRunSourceEventsResponseTypeDef",
    "ListTestRunSourcesRequestPaginateTypeDef",
    "ListTestRunSourcesRequestTypeDef",
    "ListTestRunSourcesResponseTypeDef",
    "ListTestRunsRequestPaginateTypeDef",
    "ListTestRunsRequestTypeDef",
    "ListTestRunsResponseTypeDef",
    "ListTestSourcesRequestPaginateTypeDef",
    "ListTestSourcesRequestTypeDef",
    "ListTestSourcesResponseTypeDef",
    "ListTestTemplateVersionsRequestPaginateTypeDef",
    "ListTestTemplateVersionsRequestTypeDef",
    "ListTestTemplateVersionsResponseTypeDef",
    "ListTestTemplatesRequestPaginateTypeDef",
    "ListTestTemplatesRequestTypeDef",
    "ListTestTemplatesResponseTypeDef",
    "ListTestsRequestPaginateTypeDef",
    "ListTestsRequestTypeDef",
    "ListTestsResponseTypeDef",
    "ListUserJourneysRequestPaginateTypeDef",
    "ListUserJourneysRequestTypeDef",
    "ListUserJourneysResponseTypeDef",
    "LoggingConfigurationTypeDef",
    "MultiAzTargetsTypeDef",
    "MultiRegionTargetsTypeDef",
    "ObservabilityAlarmInputTypeDef",
    "ObservabilityAlarmSummaryTypeDef",
    "ObservabilityRecommendationTypeDef",
    "PaginatorConfigTypeDef",
    "PermissionModelOutputTypeDef",
    "PermissionModelTypeDef",
    "PermissionModelUnionTypeDef",
    "PolicyAchievabilitySignalTypeDef",
    "PolicyAttachedToServiceMetadataTypeDef",
    "PolicyDeletedMetadataTypeDef",
    "PolicyDetachedFromServiceMetadataTypeDef",
    "PolicyEventDetailsTypeDef",
    "PolicyEventMetadataTypeDef",
    "PolicyEventTypeDef",
    "PolicySharingRevokedMetadataTypeDef",
    "PolicySummaryTypeDef",
    "PolicyTypeDef",
    "PutScoringConfigurationRequestTypeDef",
    "PutScoringConfigurationResponseTypeDef",
    "PutTestSourcesRequestTypeDef",
    "QueryDataPointTypeDef",
    "QueryRangeTypeDef",
    "ReportGenerationResultTypeDef",
    "ReportOutputConfigurationTypeDef",
    "ReportOutputTypeDef",
    "ResilienceScoreSummaryTypeDef",
    "ResilienceScoreTypeDef",
    "ResilienceTestingSignalsTypeDef",
    "ResolvedTargetResourceTypeDef",
    "ResourceConfigurationTypeDef",
    "ResourceDiscoveryStatusTypeDef",
    "ResourceTagOutputTypeDef",
    "ResourceTagTypeDef",
    "ResourceTagUnionTypeDef",
    "ResourceTypeDef",
    "ResponseMetadataTypeDef",
    "S3ReportOutputConfigurationTypeDef",
    "S3ReportOutputTypeDef",
    "ScoreSignalDetailsTypeDef",
    "ScoreSignalTypeDef",
    "ScoreThresholdsTypeDef",
    "ScoringConfigurationTypeDef",
    "ScoringSignalsTypeDef",
    "ServiceAchievabilityUpdatedMetadataTypeDef",
    "ServiceEventDetailsTypeDef",
    "ServiceEventMetadataTypeDef",
    "ServiceEventTypeDef",
    "ServiceFunctionCreatedMetadataTypeDef",
    "ServiceFunctionDeletedMetadataTypeDef",
    "ServiceFunctionResourcesAddedMetadataTypeDef",
    "ServiceFunctionResourcesRemovedMetadataTypeDef",
    "ServiceFunctionTypeDef",
    "ServiceFunctionUpdatedMetadataTypeDef",
    "ServicePolicyAssociatedMetadataTypeDef",
    "ServicePolicyDisassociatedMetadataTypeDef",
    "ServiceReferenceChangesTypeDef",
    "ServiceReferenceTypeDef",
    "ServiceReportConfigurationOutputTypeDef",
    "ServiceReportConfigurationTypeDef",
    "ServiceReportConfigurationUnionTypeDef",
    "ServiceResourceTypeDef",
    "ServiceResourcesAssociatedMetadataTypeDef",
    "ServiceResourcesDisassociatedMetadataTypeDef",
    "ServiceScoreEventDetailsTypeDef",
    "ServiceScoreEventTypeDef",
    "ServiceSummaryTypeDef",
    "ServiceSystemAssociatedMetadataTypeDef",
    "ServiceSystemDisassociatedMetadataTypeDef",
    "ServiceTopologyEdgeSummaryTypeDef",
    "ServiceTypeDef",
    "ServiceWorkflowUpdatedMetadataTypeDef",
    "SloSourceTypeDef",
    "StartDependencyInsightsRequestTypeDef",
    "StartDependencyInsightsResponseTypeDef",
    "StartFailureModeAssessmentRequestTypeDef",
    "StartFailureModeAssessmentResponseTypeDef",
    "StartTestRunRequestTypeDef",
    "StartTestRunResponseTypeDef",
    "StopConditionTypeDef",
    "StopTestRunRequestTypeDef",
    "StopTestRunResponseTypeDef",
    "StringChangeTypeDef",
    "SuccessCriteriaAlarmInputTypeDef",
    "SuccessCriteriaAlarmSummaryTypeDef",
    "SystemEventDetailsTypeDef",
    "SystemEventMetadataTypeDef",
    "SystemEventTypeDef",
    "SystemPolicyAssociatedMetadataTypeDef",
    "SystemPolicyDisassociatedMetadataTypeDef",
    "SystemServiceAssociatedMetadataTypeDef",
    "SystemServiceDisassociatedMetadataTypeDef",
    "SystemSummaryTypeDef",
    "SystemTypeDef",
    "SystemUserJourneyCreatedMetadataTypeDef",
    "SystemUserJourneyDeletedMetadataTypeDef",
    "SystemUserJourneyUpdatedMetadataTypeDef",
    "TagResourceRequestTypeDef",
    "TargetSourceTypeDef",
    "TestActionTypeDef",
    "TestRunDependencySummaryTypeDef",
    "TestRunEffectivePolicyValuesTypeDef",
    "TestRunEventTypeDef",
    "TestRunObservabilityAlarmSummaryTypeDef",
    "TestRunPolicySnapshotTypeDef",
    "TestRunReportConfigurationTypeDef",
    "TestRunSourceEventDetailTypeDef",
    "TestRunSourceEventErrorTypeDef",
    "TestRunSourceEventTypeDef",
    "TestRunSourceSummaryTypeDef",
    "TestRunSuccessCriteriaAlarmSummaryTypeDef",
    "TestRunSuccessRateDetailsTypeDef",
    "TestRunSuccessRateSignalTypeDef",
    "TestRunSummaryTypeDef",
    "TestRunTypeDef",
    "TestSourceInputTypeDef",
    "TestSourceSummaryTypeDef",
    "TestSummaryTypeDef",
    "TestTemplateActionInputTypeDef",
    "TestTemplateParameterTypeDef",
    "TestTemplateSummaryTypeDef",
    "TestTemplateTypeDef",
    "TestTemplateVersionSummaryTypeDef",
    "TestTypeDef",
    "TestingRecommendationTypeDef",
    "TimestampTypeDef",
    "UntagResourceRequestTypeDef",
    "UpdateAssertionRequestTypeDef",
    "UpdateAssertionResponseTypeDef",
    "UpdateDependencyRequestTypeDef",
    "UpdateDependencyResponseTypeDef",
    "UpdateFailureModeFindingRequestTypeDef",
    "UpdateFailureModeFindingResponseTypeDef",
    "UpdatePolicyRequestTypeDef",
    "UpdatePolicyResponseTypeDef",
    "UpdateServiceFunctionRequestTypeDef",
    "UpdateServiceFunctionResponseTypeDef",
    "UpdateServiceRequestTypeDef",
    "UpdateServiceResponseTypeDef",
    "UpdateSystemRequestTypeDef",
    "UpdateSystemResponseTypeDef",
    "UpdateTestRequestTypeDef",
    "UpdateTestResponseTypeDef",
    "UpdateTestTemplateRequestTypeDef",
    "UpdateTestTemplateResponseTypeDef",
    "UpdateUserJourneyRequestTypeDef",
    "UpdateUserJourneyResponseTypeDef",
    "UserJourneyChangesTypeDef",
    "UserJourneySummaryTypeDef",
    "UserJourneyTypeDef",
    "WaiterConfigTypeDef",
)


class AchievabilityTypeDef(TypedDict):
    availabilitySlo: NotRequired[AchievabilityStatusType]
    multiAzRtoRpo: NotRequired[AchievabilityStatusType]
    multiRegionRtoRpo: NotRequired[AchievabilityStatusType]
    dataRecoveryTimeBetweenBackups: NotRequired[AchievabilityStatusType]


class AlarmStateChangeDetailTypeDef(TypedDict):
    state: AlarmStateType
    previousState: NotRequired[AlarmStateType]
    reason: NotRequired[str]


class AssertionCreatedMetadataTypeDef(TypedDict):
    assertionId: NotRequired[str]
    assertionName: NotRequired[str]


class AssertionDeletedMetadataTypeDef(TypedDict):
    assertionId: NotRequired[str]
    assertionName: NotRequired[str]


class AssertionTypeDef(TypedDict):
    serviceArn: str
    assertionId: str
    text: str
    source: AssertionSourceType
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


class AssertionUpdatedMetadataTypeDef(TypedDict):
    assertionId: NotRequired[str]
    assertionName: NotRequired[str]


class AssessmentCostTypeDef(TypedDict):
    amount: NotRequired[float]
    currency: NotRequired[Literal["USD"]]


class AssociatedSystemOutputTypeDef(TypedDict):
    systemArn: str
    systemName: NotRequired[str]
    userJourneyIds: NotRequired[list[str]]


class AssociatedSystemTypeDef(TypedDict):
    systemArn: str
    systemName: NotRequired[str]
    userJourneyIds: NotRequired[Sequence[str]]


class AttributedResourceTypeDef(TypedDict):
    identifier: str
    resourceType: str
    awsRegion: str
    queryCount: int
    name: NotRequired[str]


class AvailabilitySloTypeDef(TypedDict):
    target: NotRequired[float]


class CreateAssertionRequestTypeDef(TypedDict):
    serviceArn: str
    text: str
    clientToken: NotRequired[str]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class DataRecoveryTargetsTypeDef(TypedDict):
    timeBetweenBackupsInMinutes: NotRequired[int]


class MultiAzTargetsTypeDef(TypedDict):
    rtoInMinutes: NotRequired[int]
    rpoInMinutes: NotRequired[int]
    disasterRecoveryApproach: NotRequired[MultiAzDisasterRecoveryApproachType]


class MultiRegionTargetsTypeDef(TypedDict):
    rtoInMinutes: NotRequired[int]
    rpoInMinutes: NotRequired[int]
    disasterRecoveryApproach: NotRequired[MultiRegionDisasterRecoveryApproachType]


class CreateReportRequestTypeDef(TypedDict):
    serviceArn: str
    reportType: ReportTypeType
    testRunId: NotRequired[str]
    clientToken: NotRequired[str]


class CreateServiceFunctionRequestTypeDef(TypedDict):
    name: str
    serviceArn: str
    criticality: ServiceFunctionCriticalityType
    description: NotRequired[str]
    clientToken: NotRequired[str]


class CreateServiceFunctionResourcesRequestTypeDef(TypedDict):
    serviceArn: str
    serviceFunctionId: str
    resources: Sequence[str]


class ServiceFunctionTypeDef(TypedDict):
    serviceArn: str
    serviceFunctionId: str
    name: str
    criticality: ServiceFunctionCriticalityType
    description: NotRequired[str]
    resourceCount: NotRequired[int]
    source: NotRequired[ServiceFunctionSourceType]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


class DevOpsAgentConfigurationTypeDef(TypedDict):
    agentSpaceArn: NotRequired[str]


class CreateSystemRequestTypeDef(TypedDict):
    name: str
    description: NotRequired[str]
    sharingEnabled: NotRequired[bool]
    kmsKeyId: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]
    clientToken: NotRequired[str]


class SystemTypeDef(TypedDict):
    systemArn: str
    systemId: str
    name: str
    description: NotRequired[str]
    sharingEnabled: NotRequired[bool]
    tags: NotRequired[dict[str, str]]
    kmsKeyId: NotRequired[str]
    organizationId: NotRequired[str]
    ouId: NotRequired[str]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


class LoggingConfigurationTypeDef(TypedDict):
    s3BucketName: NotRequired[str]
    cloudWatchLogGroupArn: NotRequired[str]
    logSchemaVersion: NotRequired[str]


class StopConditionTypeDef(TypedDict):
    source: StopConditionSourceType
    value: str


class TestTemplateActionInputTypeDef(TypedDict):
    actionName: str
    actionId: str
    parameters: NotRequired[Mapping[str, str]]
    startAfter: NotRequired[Sequence[str]]


class CreateUserJourneyRequestTypeDef(TypedDict):
    systemArn: str
    name: str
    description: NotRequired[str]
    policyArn: NotRequired[str]
    clientToken: NotRequired[str]


class UserJourneyTypeDef(TypedDict):
    userJourneyId: str
    name: str
    description: NotRequired[str]
    policyArn: NotRequired[str]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


class CrossAccountRoleTypeDef(TypedDict):
    crossAccountRoleArn: str
    externalId: NotRequired[str]


class DeleteAssertionRequestTypeDef(TypedDict):
    serviceArn: str
    assertionId: str


class DeleteInputSourceRequestTypeDef(TypedDict):
    serviceArn: str
    inputSourceId: str


class DeletePolicyRequestTypeDef(TypedDict):
    policyArn: str


class DeleteServiceFunctionRequestTypeDef(TypedDict):
    serviceArn: str
    serviceFunctionId: str


class DeleteServiceFunctionResourcesRequestTypeDef(TypedDict):
    serviceArn: str
    serviceFunctionId: str
    resources: Sequence[str]


class DeleteServiceRequestTypeDef(TypedDict):
    serviceArn: str


class DeleteSystemRequestTypeDef(TypedDict):
    systemArn: str


class DeleteTestRequestTypeDef(TypedDict):
    testId: str
    serviceArn: str


class DeleteTestTemplateRequestTypeDef(TypedDict):
    testTemplateArn: str


class DeleteUserJourneyRequestTypeDef(TypedDict):
    systemArn: str
    userJourneyId: str


class DependencyDiscoveryConfigTypeDef(TypedDict):
    status: DependencyDiscoveryStatusType
    updatedAt: NotRequired[datetime]
    eligibleResourceCount: NotRequired[int]
    message: NotRequired[str]


class DependencyInsightTypeDef(TypedDict):
    category: InsightsCategoryType
    description: str


class DevOpsAgentConfigurationViewTypeDef(TypedDict):
    agentSpaceArn: NotRequired[str]
    agentSpaceId: NotRequired[str]
    region: NotRequired[str]
    status: NotRequired[DevOpsAgentConnectionStatusType]
    operatorAppUrl: NotRequired[str]
    connectedAt: NotRequired[datetime]
    statusReason: NotRequired[str]


class DevOpsAgentInvestigationTypeDef(TypedDict):
    verdict: NotRequired[DevOpsAgentVerdictType]
    confidence: NotRequired[DevOpsAgentConfidenceType]
    deepLink: NotRequired[str]
    status: NotRequired[DevOpsAgentInvestigationStatusType]
    summary: NotRequired[str]


class DisasterRecoverySourceTypeDef(TypedDict):
    value: NotRequired[str]
    policyName: NotRequired[str]
    source: NotRequired[PolicyValueSourceType]


class EdgePropertySummaryTypeDef(TypedDict):
    topologyType: NotRequired[TopologyTypeType]
    label: NotRequired[str]


class SloSourceTypeDef(TypedDict):
    value: NotRequired[float]
    policyName: NotRequired[str]
    source: NotRequired[PolicyValueSourceType]


class TargetSourceTypeDef(TypedDict):
    value: NotRequired[int]
    policyName: NotRequired[str]
    source: NotRequired[PolicyValueSourceType]


EksLabelSelectorRequirementOutputTypeDef = TypedDict(
    "EksLabelSelectorRequirementOutputTypeDef",
    {
        "key": str,
        "operator": EksLabelSelectorOperatorType,
        "values": NotRequired[list[str]],
    },
)
EksLabelSelectorRequirementTypeDef = TypedDict(
    "EksLabelSelectorRequirementTypeDef",
    {
        "key": str,
        "operator": EksLabelSelectorOperatorType,
        "values": NotRequired[Sequence[str]],
    },
)
EventActorTypeDef = TypedDict(
    "EventActorTypeDef",
    {
        "type": ActorTypeType,
        "principalId": str,
        "accountId": NotRequired[str],
        "userName": NotRequired[str],
    },
)


class ExperimentDetailsTypeDef(TypedDict):
    experimentArn: str
    details: NotRequired[str]


class FailedReportOutputTypeDef(TypedDict):
    errorCode: ReportGenerationErrorCodeType
    errorMessage: NotRequired[str]


class FailureModeAssessmentRecencySignalTypeDef(TypedDict):
    status: NotRequired[EnablementStatusType]
    weight: NotRequired[int]
    stalenessThresholdDays: NotRequired[int]


class FailureModeFindingResolutionRateSignalTypeDef(TypedDict):
    status: NotRequired[EnablementStatusType]
    weight: NotRequired[int]
    resolutionTargetDays: NotRequired[int]


class FailureModeFindingSeveritySignalTypeDef(TypedDict):
    status: NotRequired[EnablementStatusType]
    weight: NotRequired[int]


class PolicyAchievabilitySignalTypeDef(TypedDict):
    status: NotRequired[EnablementStatusType]
    weight: NotRequired[int]


class FailureModeFindingResolutionRateDetailsTypeDef(TypedDict):
    resolvedFindingCount: NotRequired[int]
    totalResolutionDays: NotRequired[int]
    openFindingCount: NotRequired[int]
    totalOpenDays: NotRequired[int]


class FailureModeFindingSeverityDetailsTypeDef(TypedDict):
    openHighFindingCount: NotRequired[int]
    openMediumFindingCount: NotRequired[int]
    openLowFindingCount: NotRequired[int]


class FindingSummaryTypeDef(TypedDict):
    serviceArn: NotRequired[str]
    findingId: NotRequired[str]
    name: NotRequired[str]
    description: NotRequired[str]
    failureCategory: NotRequired[FailureCategoryType]
    severity: NotRequired[FindingSeverityType]
    status: NotRequired[FindingStatusType]
    policyComponent: NotRequired[PolicyComponentType]
    updatedAt: NotRequired[datetime]
    investigationDeepLink: NotRequired[str]


class InfrastructureAndCodeRecommendationTypeDef(TypedDict):
    suggestedChanges: NotRequired[list[str]]


class ObservabilityRecommendationTypeDef(TypedDict):
    suggestedChanges: NotRequired[list[str]]


class TestingRecommendationTypeDef(TypedDict):
    suggestedChanges: NotRequired[list[str]]


class GetDependencyInsightsRequestTypeDef(TypedDict):
    serviceArn: str


class GetFailureModeFindingRequestTypeDef(TypedDict):
    findingId: str
    serviceArn: str


class GetPolicyRequestTypeDef(TypedDict):
    policyArn: str


class ScoreThresholdsTypeDef(TypedDict):
    good: NotRequired[int]
    fair: NotRequired[int]


class GetServiceRequestTypeDef(TypedDict):
    serviceArn: str


class WaiterConfigTypeDef(TypedDict):
    Delay: NotRequired[int]
    MaxAttempts: NotRequired[int]


class GetSystemRequestTypeDef(TypedDict):
    systemArn: str


class GetTestRequestTypeDef(TypedDict):
    testId: str
    serviceArn: str


class GetTestRunRequestTypeDef(TypedDict):
    testRunId: str
    serviceArn: str


class GetTestTemplateRequestTypeDef(TypedDict):
    testTemplateArn: str
    testTemplateVersion: NotRequired[str]


class GetUserJourneyRequestTypeDef(TypedDict):
    systemArn: str
    userJourneyId: str


class ResourceTagOutputTypeDef(TypedDict):
    key: str
    values: list[str]


InputSourceTypeDef = TypedDict(
    "InputSourceTypeDef",
    {
        "identifier": str,
        "type": InputSourceTypeType,
    },
)


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListAssertionsRequestTypeDef(TypedDict):
    serviceArn: str
    source: NotRequired[AssertionSourceType]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


TimestampTypeDef = Union[datetime, str]


class ListFailureModeFindingsRequestTypeDef(TypedDict):
    serviceArn: str
    severity: NotRequired[FindingSeverityType]
    failureCategory: NotRequired[FailureCategoryType]
    status: NotRequired[FindingStatusType]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


ListInputSourcesRequestTypeDef = TypedDict(
    "ListInputSourcesRequestTypeDef",
    {
        "serviceArn": str,
        "type": NotRequired[InputSourceTypeType],
        "maxResults": NotRequired[int],
        "nextToken": NotRequired[str],
    },
)


class ListPoliciesRequestTypeDef(TypedDict):
    accountId: NotRequired[str]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListReportsRequestTypeDef(TypedDict):
    serviceArn: NotRequired[str]
    reportType: NotRequired[ReportTypeType]
    testRunId: NotRequired[str]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListResolvedTestRunTargetResourcesRequestTypeDef(TypedDict):
    testRunId: str
    serviceArn: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ResolvedTargetResourceTypeDef(TypedDict):
    resourceType: str
    targetName: str
    targetInformation: dict[str, str]


class ListResourcesRequestTypeDef(TypedDict):
    serviceArn: str
    serviceFunctionId: NotRequired[str]
    awsRegion: NotRequired[str]
    resourceTypes: NotRequired[Sequence[str]]
    billable: NotRequired[bool]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListServiceFunctionsRequestTypeDef(TypedDict):
    serviceArn: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListServiceTopologyEdgesRequestTypeDef(TypedDict):
    serviceArn: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListServicesRequestTypeDef(TypedDict):
    systemArn: NotRequired[str]
    userJourneyId: NotRequired[str]
    ouId: NotRequired[str]
    accountId: NotRequired[str]
    assessmentStatus: NotRequired[AssessmentStatusType]
    policyArn: NotRequired[str]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListSystemsRequestTypeDef(TypedDict):
    ouId: NotRequired[str]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class SystemSummaryTypeDef(TypedDict):
    systemId: str
    name: str
    systemArn: NotRequired[str]
    userJourneysCount: NotRequired[int]
    servicesCount: NotRequired[int]
    organizationId: NotRequired[str]
    ouId: NotRequired[str]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


class ListTagsForResourceRequestTypeDef(TypedDict):
    resourceArn: str


class ListTestRunDependenciesRequestTypeDef(TypedDict):
    testRunId: str
    serviceArn: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class TestRunDependencySummaryTypeDef(TypedDict):
    dependencyName: str
    dnsName: str
    criticality: DependencyCriticalityType
    source: TestRunDependencySourceType
    dependencyId: NotRequired[str]
    location: NotRequired[str]
    sourceRegions: NotRequired[list[str]]
    provider: NotRequired[str]


class TestRunEventTypeDef(TypedDict):
    eventId: str
    eventType: str
    message: str
    timestamp: datetime
    attributes: NotRequired[dict[str, str]]


class ListTestRunSourceEventsRequestTypeDef(TypedDict):
    testRunId: str
    serviceArn: str
    sourceArn: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


ListTestRunSourcesRequestTypeDef = TypedDict(
    "ListTestRunSourcesRequestTypeDef",
    {
        "testRunId": str,
        "serviceArn": str,
        "type": NotRequired[TestRunSourceTypeType],
        "maxResults": NotRequired[int],
        "nextToken": NotRequired[str],
    },
)


class ListTestRunsRequestTypeDef(TypedDict):
    serviceArn: str
    testId: NotRequired[str]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class TestRunSummaryTypeDef(TypedDict):
    testRunId: str
    status: TestRunStatusType
    startedAt: datetime
    testTemplateArn: str
    endedAt: NotRequired[datetime]
    testTemplateVersion: NotRequired[str]
    serviceArn: NotRequired[str]
    errorMessage: NotRequired[str]
    reasonCode: NotRequired[TestRunReasonCodeType]
    accountTargeting: NotRequired[AccountTargetingType]


ListTestSourcesRequestTypeDef = TypedDict(
    "ListTestSourcesRequestTypeDef",
    {
        "testId": str,
        "serviceArn": str,
        "type": NotRequired[TestSourceTypeType],
        "maxResults": NotRequired[int],
        "nextToken": NotRequired[str],
    },
)


class ListTestTemplateVersionsRequestTypeDef(TypedDict):
    testTemplateArn: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class TestTemplateVersionSummaryTypeDef(TypedDict):
    testTemplateArn: str
    name: str
    description: NotRequired[str]
    versionDescription: NotRequired[str]
    versionCreatedAt: NotRequired[datetime]
    version: NotRequired[str]


class ListTestTemplatesRequestTypeDef(TypedDict):
    source: NotRequired[TestTemplateSourceType]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class TestTemplateSummaryTypeDef(TypedDict):
    testTemplateArn: str
    name: str
    description: str
    testBoundary: NotRequired[TestTemplateTestBoundaryType]
    latestVersion: NotRequired[str]
    source: NotRequired[TestTemplateSourceType]
    createdAt: NotRequired[datetime]
    sharingEnabled: NotRequired[bool]
    organizationId: NotRequired[str]


class ListTestsRequestTypeDef(TypedDict):
    serviceArn: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class TestSummaryTypeDef(TypedDict):
    testId: str
    testTemplateArn: str
    serviceArn: str
    totalTestRuns: int
    successfulTestRuns: int
    creationTime: datetime
    testTemplateVersion: NotRequired[str]


class ListUserJourneysRequestTypeDef(TypedDict):
    systemArn: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class UserJourneySummaryTypeDef(TypedDict):
    userJourneyId: str
    name: str
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


class ObservabilityAlarmInputTypeDef(TypedDict):
    alarmArn: str


class ObservabilityAlarmSummaryTypeDef(TypedDict):
    alarmArn: str
    alarmName: str
    region: str
    accountId: str
    createdAt: NotRequired[datetime]


class PolicyAttachedToServiceMetadataTypeDef(TypedDict):
    serviceArn: NotRequired[str]
    accountId: NotRequired[str]


class PolicyDeletedMetadataTypeDef(TypedDict):
    affectedServiceCount: NotRequired[int]


class PolicyDetachedFromServiceMetadataTypeDef(TypedDict):
    serviceArn: NotRequired[str]
    accountId: NotRequired[str]


class PolicySharingRevokedMetadataTypeDef(TypedDict):
    affectedServiceCount: NotRequired[int]


class QueryDataPointTypeDef(TypedDict):
    timestamp: datetime
    queryCount: int
    attributedResourceCount: NotRequired[int]


class S3ReportOutputConfigurationTypeDef(TypedDict):
    bucketPath: str
    bucketOwner: str


class S3ReportOutputTypeDef(TypedDict):
    s3ObjectKey: str


class ResilienceScoreSummaryTypeDef(TypedDict):
    score: NotRequired[float]
    band: NotRequired[ScoreBandType]


class TestRunSuccessRateSignalTypeDef(TypedDict):
    status: NotRequired[EnablementStatusType]
    weight: NotRequired[int]


class ResourceDiscoveryStatusTypeDef(TypedDict):
    status: NotRequired[ResourceDiscoveryRunStatusType]
    lastRunAt: NotRequired[datetime]
    errorCode: NotRequired[ResourceDiscoveryErrorCodeType]
    errorMessage: NotRequired[str]


class ResourceTagTypeDef(TypedDict):
    key: str
    values: Sequence[str]


class ResourceTypeDef(TypedDict):
    identifier: str
    awsRegion: NotRequired[str]
    awsAccountId: NotRequired[str]
    resourceType: NotRequired[str]
    availabilityZoneId: NotRequired[str]
    availabilityZoneName: NotRequired[str]
    containmentParentId: NotRequired[str]
    logicalResourceGroupId: NotRequired[str]


class TestRunSuccessRateDetailsTypeDef(TypedDict):
    totalTestRunCount: NotRequired[int]
    passedTestRunCount: NotRequired[int]


class ServiceAchievabilityUpdatedMetadataTypeDef(TypedDict):
    assessmentId: NotRequired[str]
    availabilitySlo: NotRequired[str]
    multiAzRtoRpo: NotRequired[str]
    multiRegionRtoRpo: NotRequired[str]
    dataRecoveryTimeBetweenBackups: NotRequired[str]


class ServiceFunctionCreatedMetadataTypeDef(TypedDict):
    serviceFunctionId: NotRequired[str]
    serviceFunctionName: NotRequired[str]


class ServiceFunctionDeletedMetadataTypeDef(TypedDict):
    serviceFunctionId: NotRequired[str]
    serviceFunctionName: NotRequired[str]


class ServiceFunctionResourcesAddedMetadataTypeDef(TypedDict):
    serviceFunctionId: NotRequired[str]
    serviceFunctionName: NotRequired[str]
    resourcesAdded: NotRequired[list[str]]


class ServiceFunctionResourcesRemovedMetadataTypeDef(TypedDict):
    serviceFunctionId: NotRequired[str]
    serviceFunctionName: NotRequired[str]
    resourcesRemoved: NotRequired[list[str]]


class ServiceFunctionUpdatedMetadataTypeDef(TypedDict):
    serviceFunctionId: NotRequired[str]
    serviceFunctionName: NotRequired[str]
    resourcesAdded: NotRequired[list[str]]
    resourcesRemoved: NotRequired[list[str]]


class ServicePolicyAssociatedMetadataTypeDef(TypedDict):
    policyName: NotRequired[str]
    policyArn: NotRequired[str]
    policyOwnerAccountId: NotRequired[str]
    policySource: NotRequired[PolicyValueSourceType]


class ServicePolicyDisassociatedMetadataTypeDef(TypedDict):
    policyName: NotRequired[str]
    policyArn: NotRequired[str]
    policyOwnerAccountId: NotRequired[str]
    policySource: NotRequired[PolicyValueSourceType]
    reason: NotRequired[PolicyDisassociationReasonType]


class ServiceResourcesAssociatedMetadataTypeDef(TypedDict):
    resourceCount: NotRequired[int]
    resourceTypes: NotRequired[list[str]]


class ServiceResourcesDisassociatedMetadataTypeDef(TypedDict):
    resourceCount: NotRequired[int]
    resourceTypes: NotRequired[list[str]]


class ServiceSystemAssociatedMetadataTypeDef(TypedDict):
    systemName: NotRequired[str]
    systemArn: NotRequired[str]


class ServiceSystemDisassociatedMetadataTypeDef(TypedDict):
    systemId: NotRequired[str]
    systemName: NotRequired[str]
    systemArn: NotRequired[str]


class ServiceWorkflowUpdatedMetadataTypeDef(TypedDict):
    serviceFunctionId: NotRequired[str]
    serviceFunctionName: NotRequired[str]


class ServiceReferenceTypeDef(TypedDict):
    serviceId: NotRequired[str]
    serviceName: NotRequired[str]


class ServiceScoreEventDetailsTypeDef(TypedDict):
    title: str
    description: NotRequired[str]


class StartDependencyInsightsRequestTypeDef(TypedDict):
    serviceArn: str
    clientToken: NotRequired[str]


class StartFailureModeAssessmentRequestTypeDef(TypedDict):
    serviceArn: str
    clientToken: NotRequired[str]


class StartTestRunRequestTypeDef(TypedDict):
    testId: str
    serviceArn: str


class StopTestRunRequestTypeDef(TypedDict):
    testRunId: str
    serviceArn: str


class StringChangeTypeDef(TypedDict):
    oldValue: NotRequired[str]
    newValue: NotRequired[str]


class SuccessCriteriaAlarmInputTypeDef(TypedDict):
    alarmArn: str


class SuccessCriteriaAlarmSummaryTypeDef(TypedDict):
    alarmArn: str
    alarmName: str
    region: str
    accountId: str
    createdAt: NotRequired[datetime]


class SystemPolicyAssociatedMetadataTypeDef(TypedDict):
    policyName: NotRequired[str]
    policyArn: NotRequired[str]


class SystemPolicyDisassociatedMetadataTypeDef(TypedDict):
    policyName: NotRequired[str]
    policyArn: NotRequired[str]


class SystemServiceAssociatedMetadataTypeDef(TypedDict):
    serviceName: NotRequired[str]
    serviceArn: NotRequired[str]
    userJourneys: NotRequired[list[str]]


class SystemServiceDisassociatedMetadataTypeDef(TypedDict):
    serviceName: NotRequired[str]
    serviceArn: NotRequired[str]
    userJourneysAffected: NotRequired[list[str]]
    comment: NotRequired[str]


class TagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tags: Mapping[str, str]


class TestActionTypeDef(TypedDict):
    actionId: str
    resourceType: str
    description: NotRequired[str]
    actionName: NotRequired[str]
    parameters: NotRequired[dict[str, str]]
    startAfter: NotRequired[list[str]]


class TestRunObservabilityAlarmSummaryTypeDef(TypedDict):
    alarmArn: str
    alarmName: str
    region: str
    accountId: str


class TestRunSourceEventErrorTypeDef(TypedDict):
    errorCode: TestRunSourceEventErrorCodeType
    errorMessage: str


class TestRunSuccessCriteriaAlarmSummaryTypeDef(TypedDict):
    alarmArn: str
    alarmName: str
    region: str
    accountId: str
    outcome: NotRequired[TestSourceOutcomeType]
    outcomeReason: NotRequired[str]


TestTemplateParameterTypeDef = TypedDict(
    "TestTemplateParameterTypeDef",
    {
        "name": str,
        "type": ParameterTypeType,
        "required": bool,
        "description": NotRequired[str],
        "defaultValue": NotRequired[str],
        "maxValues": NotRequired[int],
    },
)


class UntagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tagKeys: Sequence[str]


class UpdateAssertionRequestTypeDef(TypedDict):
    serviceArn: str
    assertionId: str
    text: NotRequired[str]


class UpdateDependencyRequestTypeDef(TypedDict):
    serviceArn: str
    dependencyId: str
    criticality: NotRequired[DependencyCriticalityType]
    comment: NotRequired[str]


class UpdateFailureModeFindingRequestTypeDef(TypedDict):
    findingId: str
    status: FindingStatusType
    serviceArn: str
    comment: NotRequired[str]


class UpdateServiceFunctionRequestTypeDef(TypedDict):
    serviceArn: str
    serviceFunctionId: str
    name: NotRequired[str]
    description: NotRequired[str]
    criticality: NotRequired[ServiceFunctionCriticalityType]


class UpdateSystemRequestTypeDef(TypedDict):
    systemArn: str
    description: NotRequired[str]
    sharingEnabled: NotRequired[bool]


class UpdateTestTemplateRequestTypeDef(TypedDict):
    testTemplateArn: str
    description: NotRequired[str]
    sharingEnabled: NotRequired[bool]


class UpdateUserJourneyRequestTypeDef(TypedDict):
    systemArn: str
    userJourneyId: str
    name: NotRequired[str]
    description: NotRequired[str]
    policyArn: NotRequired[str]


class AssessmentSummaryTypeDef(TypedDict):
    assessmentId: str
    serviceArn: str
    assessmentStatus: NotRequired[AssessmentStatusType]
    assessmentStep: NotRequired[AssessmentStepType]
    totalFindings: NotRequired[int]
    startedAt: NotRequired[datetime]
    endedAt: NotRequired[datetime]
    errorMessage: NotRequired[str]
    errorCode: NotRequired[AssessmentErrorCodeType]
    assessmentCost: NotRequired[AssessmentCostTypeDef]
    billableAssessmentUnitCount: NotRequired[int]
    achievability: NotRequired[AchievabilityTypeDef]


AssociatedSystemUnionTypeDef = Union[AssociatedSystemTypeDef, AssociatedSystemOutputTypeDef]


class ImportPolicyRequestTypeDef(TypedDict):
    v1PolicyArn: str
    kmsKeyId: NotRequired[str]
    availabilitySlo: NotRequired[AvailabilitySloTypeDef]
    multiAzDisasterRecoveryApproach: NotRequired[MultiAzDisasterRecoveryApproachType]
    multiRegionDisasterRecoveryApproach: NotRequired[MultiRegionDisasterRecoveryApproachType]
    tags: NotRequired[Mapping[str, str]]
    clientToken: NotRequired[str]


class CreateAssertionResponseTypeDef(TypedDict):
    assertion: AssertionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateInputSourceResponseTypeDef(TypedDict):
    serviceArn: str
    inputSourceId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateServiceFunctionResourcesResponseTypeDef(TypedDict):
    serviceArn: str
    serviceFunctionId: str
    resources: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteAssertionResponseTypeDef(TypedDict):
    assertionId: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteInputSourceResponseTypeDef(TypedDict):
    serviceArn: str
    inputSourceId: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeletePolicyResponseTypeDef(TypedDict):
    policyArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteServiceFunctionResourcesResponseTypeDef(TypedDict):
    serviceArn: str
    serviceFunctionId: str
    resources: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteServiceFunctionResponseTypeDef(TypedDict):
    serviceFunctionId: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteServiceResponseTypeDef(TypedDict):
    serviceArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteSystemResponseTypeDef(TypedDict):
    systemArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteTestResponseTypeDef(TypedDict):
    testId: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteTestTemplateResponseTypeDef(TypedDict):
    testTemplateArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteUserJourneyResponseTypeDef(TypedDict):
    userJourneyId: str
    ResponseMetadata: ResponseMetadataTypeDef


class ListAssertionsResponseTypeDef(TypedDict):
    assertions: list[AssertionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListTagsForResourceResponseTypeDef(TypedDict):
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class StartDependencyInsightsResponseTypeDef(TypedDict):
    status: DependencyInsightsStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class StartFailureModeAssessmentResponseTypeDef(TypedDict):
    assessmentId: str
    serviceArn: str
    assessmentStatus: AssessmentStatusType
    startedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class StartTestRunResponseTypeDef(TypedDict):
    testRunId: str
    status: TestRunStatusType
    experimentArns: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class StopTestRunResponseTypeDef(TypedDict):
    testRunId: str
    status: TestRunStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateAssertionResponseTypeDef(TypedDict):
    assertion: AssertionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateDependencyResponseTypeDef(TypedDict):
    dependencyId: str
    dependencyName: str
    location: str
    criticality: DependencyCriticalityType
    comment: str
    provider: str
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class CreatePolicyRequestTypeDef(TypedDict):
    name: str
    description: NotRequired[str]
    availabilitySlo: NotRequired[AvailabilitySloTypeDef]
    multiAz: NotRequired[MultiAzTargetsTypeDef]
    multiRegion: NotRequired[MultiRegionTargetsTypeDef]
    dataRecovery: NotRequired[DataRecoveryTargetsTypeDef]
    sharingEnabled: NotRequired[bool]
    kmsKeyId: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]
    clientToken: NotRequired[str]


class PolicySummaryTypeDef(TypedDict):
    policyArn: str
    name: str
    availabilitySlo: NotRequired[AvailabilitySloTypeDef]
    multiAz: NotRequired[MultiAzTargetsTypeDef]
    multiRegion: NotRequired[MultiRegionTargetsTypeDef]
    dataRecovery: NotRequired[DataRecoveryTargetsTypeDef]
    sharingEnabled: NotRequired[bool]
    organizationId: NotRequired[str]
    associatedServiceCount: NotRequired[int]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


class PolicyTypeDef(TypedDict):
    policyArn: str
    name: str
    description: NotRequired[str]
    availabilitySlo: NotRequired[AvailabilitySloTypeDef]
    multiAz: NotRequired[MultiAzTargetsTypeDef]
    multiRegion: NotRequired[MultiRegionTargetsTypeDef]
    dataRecovery: NotRequired[DataRecoveryTargetsTypeDef]
    sharingEnabled: NotRequired[bool]
    organizationId: NotRequired[str]
    kmsKeyId: NotRequired[str]
    tags: NotRequired[dict[str, str]]
    associatedServiceCount: NotRequired[int]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


class TestRunPolicySnapshotTypeDef(TypedDict):
    policyArn: NotRequired[str]
    name: NotRequired[str]
    availabilitySlo: NotRequired[AvailabilitySloTypeDef]
    multiAz: NotRequired[MultiAzTargetsTypeDef]
    multiRegion: NotRequired[MultiRegionTargetsTypeDef]
    dataRecovery: NotRequired[DataRecoveryTargetsTypeDef]


class UpdatePolicyRequestTypeDef(TypedDict):
    policyArn: str
    description: NotRequired[str]
    availabilitySlo: NotRequired[AvailabilitySloTypeDef]
    multiAz: NotRequired[MultiAzTargetsTypeDef]
    multiRegion: NotRequired[MultiRegionTargetsTypeDef]
    dataRecovery: NotRequired[DataRecoveryTargetsTypeDef]
    sharingEnabled: NotRequired[bool]


class CreateServiceFunctionResponseTypeDef(TypedDict):
    serviceFunction: ServiceFunctionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListServiceFunctionsResponseTypeDef(TypedDict):
    serviceFunctions: list[ServiceFunctionTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class UpdateServiceFunctionResponseTypeDef(TypedDict):
    serviceFunction: ServiceFunctionTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateSystemResponseTypeDef(TypedDict):
    system: SystemTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetSystemResponseTypeDef(TypedDict):
    system: SystemTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateSystemResponseTypeDef(TypedDict):
    system: SystemTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateTestRequestTypeDef(TypedDict):
    serviceArn: str
    testTemplateArn: str
    loggingConfiguration: NotRequired[LoggingConfigurationTypeDef]
    stopConditions: NotRequired[Sequence[StopConditionTypeDef]]
    roleName: NotRequired[str]
    parameters: NotRequired[Mapping[str, Sequence[str]]]
    testTemplateVersion: NotRequired[str]


class UpdateTestRequestTypeDef(TypedDict):
    testId: str
    serviceArn: str
    loggingConfiguration: NotRequired[LoggingConfigurationTypeDef]
    stopConditions: NotRequired[Sequence[StopConditionTypeDef]]
    roleName: NotRequired[str]
    parameters: NotRequired[Mapping[str, Sequence[str]]]
    testTemplateVersion: NotRequired[str]


class CreateTestTemplateRequestTypeDef(TypedDict):
    name: str
    description: str
    testBoundary: TestTemplateTestBoundaryType
    evaluationCriteria: TestTemplateEvaluationCriteriaType
    actions: Sequence[TestTemplateActionInputTypeDef]
    tags: NotRequired[Mapping[str, str]]
    sharingEnabled: NotRequired[bool]
    clientToken: NotRequired[str]


class CreateTestTemplateVersionRequestTypeDef(TypedDict):
    testTemplateArn: str
    evaluationCriteria: NotRequired[TestTemplateEvaluationCriteriaType]
    actions: NotRequired[Sequence[TestTemplateActionInputTypeDef]]
    versionDescription: NotRequired[str]
    clientToken: NotRequired[str]


class CreateUserJourneyResponseTypeDef(TypedDict):
    userJourney: UserJourneyTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetUserJourneyResponseTypeDef(TypedDict):
    userJourney: UserJourneyTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateUserJourneyResponseTypeDef(TypedDict):
    userJourney: UserJourneyTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PermissionModelOutputTypeDef(TypedDict):
    invokerRoleName: str
    crossAccountRoles: NotRequired[list[CrossAccountRoleTypeDef]]


class PermissionModelTypeDef(TypedDict):
    invokerRoleName: str
    crossAccountRoles: NotRequired[Sequence[CrossAccountRoleTypeDef]]


class GetDependencyInsightsResponseTypeDef(TypedDict):
    overview: str
    insights: list[DependencyInsightTypeDef]
    status: DependencyInsightsStatusType
    createdAt: datetime
    errorCode: DependencyInsightsErrorCodeType
    errorMessage: str
    ResponseMetadata: ResponseMetadataTypeDef


class ServiceTopologyEdgeSummaryTypeDef(TypedDict):
    sourceResourceIdentifier: str
    destinationResourceIdentifier: str
    sourceRegion: NotRequired[str]
    destinationRegion: NotRequired[str]
    sourceAccount: NotRequired[str]
    destinationAccount: NotRequired[str]
    properties: NotRequired[list[EdgePropertySummaryTypeDef]]


class EffectivePolicyValuesTypeDef(TypedDict):
    availabilitySlo: NotRequired[SloSourceTypeDef]
    multiAzRto: NotRequired[TargetSourceTypeDef]
    multiAzRpo: NotRequired[TargetSourceTypeDef]
    multiAzDrApproach: NotRequired[DisasterRecoverySourceTypeDef]
    multiRegionRto: NotRequired[TargetSourceTypeDef]
    multiRegionRpo: NotRequired[TargetSourceTypeDef]
    multiRegionDrApproach: NotRequired[DisasterRecoverySourceTypeDef]
    dataRecoveryTimeBetweenBackups: NotRequired[TargetSourceTypeDef]


class TestRunEffectivePolicyValuesTypeDef(TypedDict):
    availabilitySlo: NotRequired[SloSourceTypeDef]
    multiAzRto: NotRequired[TargetSourceTypeDef]
    multiAzRpo: NotRequired[TargetSourceTypeDef]
    multiAzDrApproach: NotRequired[DisasterRecoverySourceTypeDef]
    multiRegionRto: NotRequired[TargetSourceTypeDef]
    multiRegionRpo: NotRequired[TargetSourceTypeDef]
    multiRegionDrApproach: NotRequired[DisasterRecoverySourceTypeDef]
    dataRecoveryTimeBetweenBackups: NotRequired[TargetSourceTypeDef]


class EksLabelSelectorOutputTypeDef(TypedDict):
    matchLabels: NotRequired[dict[str, str]]
    matchExpressions: NotRequired[list[EksLabelSelectorRequirementOutputTypeDef]]


EksLabelSelectorRequirementUnionTypeDef = Union[
    EksLabelSelectorRequirementTypeDef, EksLabelSelectorRequirementOutputTypeDef
]


class FailureModeAssessmentSignalsTypeDef(TypedDict):
    failureModeFindingSeverity: NotRequired[FailureModeFindingSeveritySignalTypeDef]
    failureModeFindingResolutionRate: NotRequired[FailureModeFindingResolutionRateSignalTypeDef]
    policyAchievability: NotRequired[PolicyAchievabilitySignalTypeDef]
    failureModeAssessmentRecency: NotRequired[FailureModeAssessmentRecencySignalTypeDef]


class ListFailureModeFindingsResponseTypeDef(TypedDict):
    findingsSummary: list[FindingSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class FindingTypeDef(TypedDict):
    findingId: NotRequired[str]
    name: NotRequired[str]
    description: NotRequired[str]
    failureCategory: NotRequired[FailureCategoryType]
    status: NotRequired[FindingStatusType]
    reasoning: NotRequired[str]
    comment: NotRequired[str]
    severity: NotRequired[FindingSeverityType]
    serviceFunctions: NotRequired[list[str]]
    policyComponent: NotRequired[PolicyComponentType]
    infrastructureAndCodeRecommendations: NotRequired[
        list[InfrastructureAndCodeRecommendationTypeDef]
    ]
    observabilityRecommendations: NotRequired[list[ObservabilityRecommendationTypeDef]]
    testingRecommendations: NotRequired[list[TestingRecommendationTypeDef]]
    updatedAt: NotRequired[datetime]
    investigationDeepLink: NotRequired[str]


class GetServiceRequestWaitExtraTypeDef(TypedDict):
    serviceArn: str
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class GetServiceRequestWaitTypeDef(TypedDict):
    serviceArn: str
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class ListReportsRequestWaitTypeDef(TypedDict):
    serviceArn: NotRequired[str]
    reportType: NotRequired[ReportTypeType]
    testRunId: NotRequired[str]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class ListAssertionsRequestPaginateTypeDef(TypedDict):
    serviceArn: str
    source: NotRequired[AssertionSourceType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListFailureModeFindingsRequestPaginateTypeDef(TypedDict):
    serviceArn: str
    severity: NotRequired[FindingSeverityType]
    failureCategory: NotRequired[FailureCategoryType]
    status: NotRequired[FindingStatusType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


ListInputSourcesRequestPaginateTypeDef = TypedDict(
    "ListInputSourcesRequestPaginateTypeDef",
    {
        "serviceArn": str,
        "type": NotRequired[InputSourceTypeType],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)


class ListPoliciesRequestPaginateTypeDef(TypedDict):
    accountId: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListReportsRequestPaginateTypeDef(TypedDict):
    serviceArn: NotRequired[str]
    reportType: NotRequired[ReportTypeType]
    testRunId: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListResolvedTestRunTargetResourcesRequestPaginateTypeDef(TypedDict):
    testRunId: str
    serviceArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListResourcesRequestPaginateTypeDef(TypedDict):
    serviceArn: str
    serviceFunctionId: NotRequired[str]
    awsRegion: NotRequired[str]
    resourceTypes: NotRequired[Sequence[str]]
    billable: NotRequired[bool]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListServiceFunctionsRequestPaginateTypeDef(TypedDict):
    serviceArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListServiceTopologyEdgesRequestPaginateTypeDef(TypedDict):
    serviceArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListServicesRequestPaginateTypeDef(TypedDict):
    systemArn: NotRequired[str]
    userJourneyId: NotRequired[str]
    ouId: NotRequired[str]
    accountId: NotRequired[str]
    assessmentStatus: NotRequired[AssessmentStatusType]
    policyArn: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSystemsRequestPaginateTypeDef(TypedDict):
    ouId: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTestRunDependenciesRequestPaginateTypeDef(TypedDict):
    testRunId: str
    serviceArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTestRunSourceEventsRequestPaginateTypeDef(TypedDict):
    testRunId: str
    serviceArn: str
    sourceArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


ListTestRunSourcesRequestPaginateTypeDef = TypedDict(
    "ListTestRunSourcesRequestPaginateTypeDef",
    {
        "testRunId": str,
        "serviceArn": str,
        "type": NotRequired[TestRunSourceTypeType],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)


class ListTestRunsRequestPaginateTypeDef(TypedDict):
    serviceArn: str
    testId: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


ListTestSourcesRequestPaginateTypeDef = TypedDict(
    "ListTestSourcesRequestPaginateTypeDef",
    {
        "testId": str,
        "serviceArn": str,
        "type": NotRequired[TestSourceTypeType],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)


class ListTestTemplateVersionsRequestPaginateTypeDef(TypedDict):
    testTemplateArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTestTemplatesRequestPaginateTypeDef(TypedDict):
    source: NotRequired[TestTemplateSourceType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTestsRequestPaginateTypeDef(TypedDict):
    serviceArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListUserJourneysRequestPaginateTypeDef(TypedDict):
    systemArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDependenciesRequestPaginateTypeDef(TypedDict):
    serviceArn: NotRequired[str]
    queryRangeStartTime: NotRequired[TimestampTypeDef]
    queryRangeEndTime: NotRequired[TimestampTypeDef]
    queryRangeGranularity: NotRequired[QueryGranularityType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDependenciesRequestTypeDef(TypedDict):
    serviceArn: NotRequired[str]
    queryRangeStartTime: NotRequired[TimestampTypeDef]
    queryRangeEndTime: NotRequired[TimestampTypeDef]
    queryRangeGranularity: NotRequired[QueryGranularityType]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListFailureModeAssessmentsRequestPaginateTypeDef(TypedDict):
    serviceArn: str
    assessmentStatuses: NotRequired[Sequence[AssessmentStatusType]]
    startedAfter: NotRequired[TimestampTypeDef]
    endedBefore: NotRequired[TimestampTypeDef]
    sortBy: NotRequired[Literal["STARTED_AT"]]
    sortOrder: NotRequired[SortOrderType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListFailureModeAssessmentsRequestTypeDef(TypedDict):
    serviceArn: str
    assessmentStatuses: NotRequired[Sequence[AssessmentStatusType]]
    startedAfter: NotRequired[TimestampTypeDef]
    endedBefore: NotRequired[TimestampTypeDef]
    sortBy: NotRequired[Literal["STARTED_AT"]]
    sortOrder: NotRequired[SortOrderType]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListFailureModeAssessmentsRequestWaitTypeDef(TypedDict):
    serviceArn: str
    assessmentStatuses: NotRequired[Sequence[AssessmentStatusType]]
    startedAfter: NotRequired[TimestampTypeDef]
    endedBefore: NotRequired[TimestampTypeDef]
    sortBy: NotRequired[Literal["STARTED_AT"]]
    sortOrder: NotRequired[SortOrderType]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class ListPolicyEventsRequestPaginateTypeDef(TypedDict):
    policyArn: str
    eventTypes: NotRequired[Sequence[PolicyEventTypeType]]
    startTime: NotRequired[TimestampTypeDef]
    endTime: NotRequired[TimestampTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPolicyEventsRequestTypeDef(TypedDict):
    policyArn: str
    eventTypes: NotRequired[Sequence[PolicyEventTypeType]]
    startTime: NotRequired[TimestampTypeDef]
    endTime: NotRequired[TimestampTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListServiceEventsRequestPaginateTypeDef(TypedDict):
    serviceArn: str
    eventTypes: NotRequired[Sequence[ServiceEventTypeType]]
    startTime: NotRequired[TimestampTypeDef]
    endTime: NotRequired[TimestampTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListServiceEventsRequestTypeDef(TypedDict):
    serviceArn: str
    eventTypes: NotRequired[Sequence[ServiceEventTypeType]]
    startTime: NotRequired[TimestampTypeDef]
    endTime: NotRequired[TimestampTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListServiceScoreEventsRequestPaginateTypeDef(TypedDict):
    serviceArn: str
    startTime: NotRequired[TimestampTypeDef]
    endTime: NotRequired[TimestampTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListServiceScoreEventsRequestTypeDef(TypedDict):
    serviceArn: str
    startTime: NotRequired[TimestampTypeDef]
    endTime: NotRequired[TimestampTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListSystemEventsRequestPaginateTypeDef(TypedDict):
    systemArn: str
    eventTypes: NotRequired[Sequence[SystemEventTypeType]]
    startTime: NotRequired[TimestampTypeDef]
    endTime: NotRequired[TimestampTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSystemEventsRequestTypeDef(TypedDict):
    systemArn: str
    eventTypes: NotRequired[Sequence[SystemEventTypeType]]
    startTime: NotRequired[TimestampTypeDef]
    endTime: NotRequired[TimestampTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListTestRunEventsRequestPaginateTypeDef(TypedDict):
    testRunId: str
    serviceArn: str
    startedAt: NotRequired[TimestampTypeDef]
    endedAt: NotRequired[TimestampTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTestRunEventsRequestTypeDef(TypedDict):
    testRunId: str
    serviceArn: str
    startedAt: NotRequired[TimestampTypeDef]
    endedAt: NotRequired[TimestampTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListResolvedTestRunTargetResourcesResponseTypeDef(TypedDict):
    resolvedTargetResources: list[ResolvedTargetResourceTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListSystemsResponseTypeDef(TypedDict):
    systemSummaries: list[SystemSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListTestRunDependenciesResponseTypeDef(TypedDict):
    dependencies: list[TestRunDependencySummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListTestRunEventsResponseTypeDef(TypedDict):
    events: list[TestRunEventTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListTestRunsResponseTypeDef(TypedDict):
    testRuns: list[TestRunSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListTestTemplateVersionsResponseTypeDef(TypedDict):
    testTemplateVersions: list[TestTemplateVersionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListTestTemplatesResponseTypeDef(TypedDict):
    testTemplates: list[TestTemplateSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListTestsResponseTypeDef(TypedDict):
    tests: list[TestSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListUserJourneysResponseTypeDef(TypedDict):
    userJourneySummaries: list[UserJourneySummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class PolicyEventMetadataTypeDef(TypedDict):
    policyAttachedToService: NotRequired[PolicyAttachedToServiceMetadataTypeDef]
    policyDetachedFromService: NotRequired[PolicyDetachedFromServiceMetadataTypeDef]
    policySharingRevoked: NotRequired[PolicySharingRevokedMetadataTypeDef]
    policyDeleted: NotRequired[PolicyDeletedMetadataTypeDef]


class QueryRangeTypeDef(TypedDict):
    startTime: datetime
    endTime: datetime
    granularity: QueryGranularityType
    dataPoints: list[QueryDataPointTypeDef]


class ReportOutputConfigurationTypeDef(TypedDict):
    s3: NotRequired[S3ReportOutputConfigurationTypeDef]


class ReportOutputTypeDef(TypedDict):
    s3ReportOutput: NotRequired[S3ReportOutputTypeDef]
    failedReportOutput: NotRequired[FailedReportOutputTypeDef]


class ServiceSummaryTypeDef(TypedDict):
    serviceArn: str
    name: str
    associatedSystems: NotRequired[list[AssociatedSystemOutputTypeDef]]
    regions: NotRequired[list[str]]
    policyArn: NotRequired[str]
    assessmentStatus: NotRequired[AssessmentStatusType]
    devOpsAgentStatus: NotRequired[DevOpsAgentConnectionStatusType]
    devOpsAgentSpaceArn: NotRequired[str]
    openFindingsCount: NotRequired[int]
    resolvedFindingsCount: NotRequired[int]
    dependencyDiscovery: NotRequired[DependencyDiscoveryConfigTypeDef]
    achievability: NotRequired[AchievabilityTypeDef]
    organizationId: NotRequired[str]
    ouId: NotRequired[str]
    accountId: NotRequired[str]
    resilienceScore: NotRequired[ResilienceScoreSummaryTypeDef]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


class ResilienceTestingSignalsTypeDef(TypedDict):
    testRunSuccessRate: NotRequired[TestRunSuccessRateSignalTypeDef]


ResourceTagUnionTypeDef = Union[ResourceTagTypeDef, ResourceTagOutputTypeDef]


class ServiceResourceTypeDef(TypedDict):
    resourceIdentifier: str
    resource: ResourceTypeDef
    inputSource: NotRequired[InputSourceTypeDef]


class ScoreSignalDetailsTypeDef(TypedDict):
    failureModeFindingSeverity: NotRequired[FailureModeFindingSeverityDetailsTypeDef]
    failureModeFindingResolutionRate: NotRequired[FailureModeFindingResolutionRateDetailsTypeDef]
    testRunSuccessRate: NotRequired[TestRunSuccessRateDetailsTypeDef]


class ServiceEventMetadataTypeDef(TypedDict):
    serviceCreated: NotRequired[dict[str, Any]]
    serviceDeleted: NotRequired[dict[str, Any]]
    serviceSystemAssociated: NotRequired[ServiceSystemAssociatedMetadataTypeDef]
    serviceSystemDisassociated: NotRequired[ServiceSystemDisassociatedMetadataTypeDef]
    serviceResourcesAssociated: NotRequired[ServiceResourcesAssociatedMetadataTypeDef]
    serviceResourcesDisassociated: NotRequired[ServiceResourcesDisassociatedMetadataTypeDef]
    serviceWorkflowUpdated: NotRequired[ServiceWorkflowUpdatedMetadataTypeDef]
    serviceInputSourcesUpdated: NotRequired[dict[str, Any]]
    servicePolicyAssociated: NotRequired[ServicePolicyAssociatedMetadataTypeDef]
    servicePolicyDisassociated: NotRequired[ServicePolicyDisassociatedMetadataTypeDef]
    serviceFunctionCreated: NotRequired[ServiceFunctionCreatedMetadataTypeDef]
    serviceFunctionUpdated: NotRequired[ServiceFunctionUpdatedMetadataTypeDef]
    serviceFunctionDeleted: NotRequired[ServiceFunctionDeletedMetadataTypeDef]
    serviceFunctionResourcesAdded: NotRequired[ServiceFunctionResourcesAddedMetadataTypeDef]
    serviceFunctionResourcesRemoved: NotRequired[ServiceFunctionResourcesRemovedMetadataTypeDef]
    serviceAchievabilityUpdated: NotRequired[ServiceAchievabilityUpdatedMetadataTypeDef]
    assertionCreated: NotRequired[AssertionCreatedMetadataTypeDef]
    assertionUpdated: NotRequired[AssertionUpdatedMetadataTypeDef]
    assertionDeleted: NotRequired[AssertionDeletedMetadataTypeDef]


class ServiceReferenceChangesTypeDef(TypedDict):
    added: NotRequired[list[ServiceReferenceTypeDef]]
    removed: NotRequired[list[ServiceReferenceTypeDef]]


class SystemUserJourneyCreatedMetadataTypeDef(TypedDict):
    userJourneyName: NotRequired[str]
    associatedServices: NotRequired[list[ServiceReferenceTypeDef]]


class SystemUserJourneyDeletedMetadataTypeDef(TypedDict):
    userJourneyName: NotRequired[str]
    associatedServicesAtDeletion: NotRequired[list[ServiceReferenceTypeDef]]


class ServiceScoreEventTypeDef(TypedDict):
    eventId: str
    timestamp: datetime
    serviceArn: str
    eventType: ServiceScoreEventTypeType
    oldScore: NotRequired[float]
    newScore: NotRequired[float]
    band: NotRequired[ScoreBandType]
    eventDetails: NotRequired[ServiceScoreEventDetailsTypeDef]


class TestSourceInputTypeDef(TypedDict):
    successCriteriaAlarm: NotRequired[SuccessCriteriaAlarmInputTypeDef]
    observabilityAlarm: NotRequired[ObservabilityAlarmInputTypeDef]


class TestSourceSummaryTypeDef(TypedDict):
    successCriteriaAlarm: NotRequired[SuccessCriteriaAlarmSummaryTypeDef]
    observabilityAlarm: NotRequired[ObservabilityAlarmSummaryTypeDef]


class TestTypeDef(TypedDict):
    testId: str
    testTemplateArn: str
    serviceArn: str
    name: str
    totalTestRuns: int
    successfulTestRuns: int
    creationTime: datetime
    testTemplateVersion: NotRequired[str]
    actions: NotRequired[list[TestActionTypeDef]]
    loggingConfiguration: NotRequired[LoggingConfigurationTypeDef]
    stopConditions: NotRequired[list[StopConditionTypeDef]]
    roleName: NotRequired[str]
    parameters: NotRequired[dict[str, list[str]]]
    evaluationCriteria: NotRequired[TestEvaluationCriteriaType]
    testBoundary: NotRequired[TestBoundaryType]
    maxDurationInMinutes: NotRequired[int]


class TestRunSourceEventDetailTypeDef(TypedDict):
    alarmStateChange: NotRequired[AlarmStateChangeDetailTypeDef]
    error: NotRequired[TestRunSourceEventErrorTypeDef]


class TestRunSourceSummaryTypeDef(TypedDict):
    successCriteriaAlarm: NotRequired[TestRunSuccessCriteriaAlarmSummaryTypeDef]
    observabilityAlarm: NotRequired[TestRunObservabilityAlarmSummaryTypeDef]


class TestTemplateTypeDef(TypedDict):
    testTemplateArn: str
    name: str
    testBoundary: NotRequired[TestTemplateTestBoundaryType]
    evaluationCriteria: NotRequired[TestTemplateEvaluationCriteriaType]
    description: NotRequired[str]
    versionDescription: NotRequired[str]
    parameters: NotRequired[list[TestTemplateParameterTypeDef]]
    actions: NotRequired[list[TestActionTypeDef]]
    maxDurationInMinutes: NotRequired[int]
    version: NotRequired[str]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]
    versionCreatedAt: NotRequired[datetime]
    tags: NotRequired[dict[str, str]]
    sharingEnabled: NotRequired[bool]
    organizationId: NotRequired[str]


class ListFailureModeAssessmentsResponseTypeDef(TypedDict):
    assessmentSummaries: list[AssessmentSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ImportAppRequestTypeDef(TypedDict):
    v1AppArn: str
    policyArn: NotRequired[str]
    kmsKeyId: NotRequired[str]
    skipManuallyAddedResources: NotRequired[bool]
    associatedSystems: NotRequired[Sequence[AssociatedSystemUnionTypeDef]]
    tags: NotRequired[Mapping[str, str]]
    clientToken: NotRequired[str]


class ListPoliciesResponseTypeDef(TypedDict):
    policySummaries: list[PolicySummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreatePolicyResponseTypeDef(TypedDict):
    policy: PolicyTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetPolicyResponseTypeDef(TypedDict):
    policy: PolicyTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ImportPolicyResponseTypeDef(TypedDict):
    policy: PolicyTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdatePolicyResponseTypeDef(TypedDict):
    policy: PolicyTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


PermissionModelUnionTypeDef = Union[PermissionModelTypeDef, PermissionModelOutputTypeDef]


class ListServiceTopologyEdgesResponseTypeDef(TypedDict):
    serviceTopologyEdgeSummaries: list[ServiceTopologyEdgeSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class EksSourceOutputTypeDef(TypedDict):
    clusterArn: str
    namespaces: list[str]
    labelSelector: NotRequired[EksLabelSelectorOutputTypeDef]


class EksLabelSelectorTypeDef(TypedDict):
    matchLabels: NotRequired[Mapping[str, str]]
    matchExpressions: NotRequired[Sequence[EksLabelSelectorRequirementUnionTypeDef]]


class GetFailureModeFindingResponseTypeDef(TypedDict):
    finding: FindingTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateFailureModeFindingResponseTypeDef(TypedDict):
    finding: FindingTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PolicyEventDetailsTypeDef(TypedDict):
    title: str
    description: str
    eventMetadata: NotRequired[PolicyEventMetadataTypeDef]


class DependencySummaryTypeDef(TypedDict):
    dependencyId: str
    serviceArn: str
    dependencyName: str
    dnsName: str
    location: str
    lastDetectedTime: datetime
    sourceRegions: list[str]
    queryRange: QueryRangeTypeDef
    criticality: DependencyCriticalityType
    provider: NotRequired[str]
    comment: NotRequired[str]
    topAttributedResources: NotRequired[list[AttributedResourceTypeDef]]
    attributedResourceCount: NotRequired[int]


class ServiceReportConfigurationOutputTypeDef(TypedDict):
    reportOutputs: list[ReportOutputConfigurationTypeDef]


class ServiceReportConfigurationTypeDef(TypedDict):
    reportOutputs: Sequence[ReportOutputConfigurationTypeDef]


class TestRunReportConfigurationTypeDef(TypedDict):
    reportOutput: list[ReportOutputConfigurationTypeDef]


class ReportGenerationResultTypeDef(TypedDict):
    reportType: ReportTypeType
    status: ReportGenerationStatusType
    serviceArn: NotRequired[str]
    assessmentId: NotRequired[str]
    testRunId: NotRequired[str]
    testTemplateArn: NotRequired[str]
    createdAt: NotRequired[datetime]
    reportOutput: NotRequired[ReportOutputTypeDef]


class ListServicesResponseTypeDef(TypedDict):
    serviceSummaries: list[ServiceSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ScoringSignalsTypeDef(TypedDict):
    failureModeAssessment: NotRequired[FailureModeAssessmentSignalsTypeDef]
    resilienceTesting: NotRequired[ResilienceTestingSignalsTypeDef]


class ListResourcesResponseTypeDef(TypedDict):
    serviceFunctionId: str
    serviceResources: list[ServiceResourceTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ScoreSignalTypeDef(TypedDict):
    name: ScoreSignalNameType
    weight: int
    status: ScoreSignalStatusType
    subScore: NotRequired[float]
    details: NotRequired[ScoreSignalDetailsTypeDef]


class ServiceEventDetailsTypeDef(TypedDict):
    title: str
    description: str
    eventMetadata: NotRequired[ServiceEventMetadataTypeDef]


class UserJourneyChangesTypeDef(TypedDict):
    journeyDescription: NotRequired[StringChangeTypeDef]
    associatedServices: NotRequired[ServiceReferenceChangesTypeDef]


class ListServiceScoreEventsResponseTypeDef(TypedDict):
    events: list[ServiceScoreEventTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class DeleteTestSourcesRequestTypeDef(TypedDict):
    testId: str
    serviceArn: str
    testSources: Sequence[TestSourceInputTypeDef]


class PutTestSourcesRequestTypeDef(TypedDict):
    testId: str
    serviceArn: str
    testSources: Sequence[TestSourceInputTypeDef]


class ListTestSourcesResponseTypeDef(TypedDict):
    testSources: list[TestSourceSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateTestResponseTypeDef(TypedDict):
    test: TestTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetTestResponseTypeDef(TypedDict):
    test: TestTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateTestResponseTypeDef(TypedDict):
    test: TestTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class TestRunSourceEventTypeDef(TypedDict):
    timestamp: datetime
    sourceArn: str
    eventType: Literal["ALARM"]
    detail: TestRunSourceEventDetailTypeDef


class ListTestRunSourcesResponseTypeDef(TypedDict):
    testRunSources: list[TestRunSourceSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateTestTemplateResponseTypeDef(TypedDict):
    testTemplate: TestTemplateTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateTestTemplateVersionResponseTypeDef(TypedDict):
    testTemplate: TestTemplateTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetTestTemplateResponseTypeDef(TypedDict):
    testTemplate: TestTemplateTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateTestTemplateResponseTypeDef(TypedDict):
    testTemplate: TestTemplateTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


InputSourceSummaryTypeDef = TypedDict(
    "InputSourceSummaryTypeDef",
    {
        "inputSourceId": str,
        "type": NotRequired[InputSourceTypeType],
        "resourceTags": NotRequired[list[ResourceTagOutputTypeDef]],
        "cfnStackArn": NotRequired[str],
        "tfStateFileUrl": NotRequired[str],
        "eks": NotRequired[EksSourceOutputTypeDef],
        "designFileS3Url": NotRequired[str],
        "createdAt": NotRequired[datetime],
    },
)
EksLabelSelectorUnionTypeDef = Union[EksLabelSelectorTypeDef, EksLabelSelectorOutputTypeDef]


class PolicyEventTypeDef(TypedDict):
    eventId: str
    timestamp: datetime
    eventType: PolicyEventTypeType
    policyArn: str
    actor: EventActorTypeDef
    eventDetails: PolicyEventDetailsTypeDef


class ListDependenciesResponseTypeDef(TypedDict):
    dependencySummaries: list[DependencySummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


ServiceReportConfigurationUnionTypeDef = Union[
    ServiceReportConfigurationTypeDef, ServiceReportConfigurationOutputTypeDef
]


class CreateReportResponseTypeDef(TypedDict):
    reportGenerationResult: ReportGenerationResultTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListReportsResponseTypeDef(TypedDict):
    reportGenerationResults: list[ReportGenerationResultTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class TestRunTypeDef(TypedDict):
    testRunId: str
    testId: str
    status: TestRunStatusType
    startedAt: datetime
    testTemplateArn: str
    serviceArn: NotRequired[str]
    endedAt: NotRequired[datetime]
    experiments: NotRequired[list[ExperimentDetailsTypeDef]]
    eventCount: NotRequired[int]
    parameters: NotRequired[dict[str, list[str]]]
    maxDurationInMinutes: NotRequired[int]
    errorMessage: NotRequired[str]
    reasonCode: NotRequired[TestRunReasonCodeType]
    stopConditions: NotRequired[list[StopConditionTypeDef]]
    loggingConfiguration: NotRequired[LoggingConfigurationTypeDef]
    roleName: NotRequired[str]
    testTemplateVersion: NotRequired[str]
    reportConfiguration: NotRequired[TestRunReportConfigurationTypeDef]
    policy: NotRequired[TestRunPolicySnapshotTypeDef]
    effectivePolicyValues: NotRequired[TestRunEffectivePolicyValuesTypeDef]
    reportOutput: NotRequired[ReportGenerationResultTypeDef]
    regionSwitchPlanArn: NotRequired[str]
    regionSwitchExecutionId: NotRequired[str]
    permissionModel: NotRequired[PermissionModelOutputTypeDef]
    regions: NotRequired[list[str]]
    accountTargeting: NotRequired[AccountTargetingType]
    devOpsAgentInvestigation: NotRequired[DevOpsAgentInvestigationTypeDef]


class GetResilienceScoreRequestTypeDef(TypedDict):
    serviceArn: str
    signals: NotRequired[ScoringSignalsTypeDef]
    scoreThresholds: NotRequired[ScoreThresholdsTypeDef]


class PutScoringConfigurationRequestTypeDef(TypedDict):
    status: EnablementStatusType
    scope: ScoringConfigurationScopeType
    signals: NotRequired[ScoringSignalsTypeDef]
    scoreThresholds: NotRequired[ScoreThresholdsTypeDef]


class ScoringConfigurationTypeDef(TypedDict):
    status: EnablementStatusType
    scope: NotRequired[ScoringConfigurationScopeType]
    source: NotRequired[ScoringConfigurationSourceType]
    signals: NotRequired[ScoringSignalsTypeDef]
    scoreThresholds: NotRequired[ScoreThresholdsTypeDef]
    updatedAt: NotRequired[datetime]


class ResilienceScoreTypeDef(TypedDict):
    score: NotRequired[float]
    band: NotRequired[ScoreBandType]
    signals: NotRequired[list[ScoreSignalTypeDef]]


class ServiceEventTypeDef(TypedDict):
    eventId: str
    timestamp: datetime
    eventType: ServiceEventTypeType
    serviceArn: str
    actor: EventActorTypeDef
    eventDetails: ServiceEventDetailsTypeDef


class SystemUserJourneyUpdatedMetadataTypeDef(TypedDict):
    userJourneyName: NotRequired[str]
    changes: NotRequired[UserJourneyChangesTypeDef]


class ListTestRunSourceEventsResponseTypeDef(TypedDict):
    testRunSourceEvents: list[TestRunSourceEventTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListInputSourcesResponseTypeDef(TypedDict):
    inputSourceSummaries: list[InputSourceSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class EksSourceTypeDef(TypedDict):
    clusterArn: str
    namespaces: Sequence[str]
    labelSelector: NotRequired[EksLabelSelectorUnionTypeDef]


class ListPolicyEventsResponseTypeDef(TypedDict):
    events: list[PolicyEventTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateServiceRequestTypeDef(TypedDict):
    name: str
    regions: Sequence[str]
    permissionModel: PermissionModelUnionTypeDef
    description: NotRequired[str]
    associatedSystems: NotRequired[Sequence[AssociatedSystemUnionTypeDef]]
    policyArn: NotRequired[str]
    dependencyDiscovery: NotRequired[DependencyDiscoveryInputType]
    reportConfiguration: NotRequired[ServiceReportConfigurationUnionTypeDef]
    kmsKeyId: NotRequired[str]
    devOpsAgentConfiguration: NotRequired[DevOpsAgentConfigurationTypeDef]
    tags: NotRequired[Mapping[str, str]]
    clientToken: NotRequired[str]


class UpdateServiceRequestTypeDef(TypedDict):
    serviceArn: str
    description: NotRequired[str]
    associatedSystems: NotRequired[Sequence[AssociatedSystemUnionTypeDef]]
    policyArn: NotRequired[str]
    regions: NotRequired[Sequence[str]]
    permissionModel: NotRequired[PermissionModelUnionTypeDef]
    dependencyDiscovery: NotRequired[DependencyDiscoveryInputType]
    reportConfiguration: NotRequired[ServiceReportConfigurationUnionTypeDef]
    devOpsAgentConfiguration: NotRequired[DevOpsAgentConfigurationTypeDef]


class GetTestRunResponseTypeDef(TypedDict):
    testRun: TestRunTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetScoringConfigurationResponseTypeDef(TypedDict):
    scoringConfiguration: ScoringConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PutScoringConfigurationResponseTypeDef(TypedDict):
    scoringConfiguration: ScoringConfigurationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetResilienceScoreResponseTypeDef(TypedDict):
    serviceArn: str
    resilienceScore: ResilienceScoreTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ServiceTypeDef(TypedDict):
    serviceArn: str
    name: str
    description: NotRequired[str]
    associatedSystems: NotRequired[list[AssociatedSystemOutputTypeDef]]
    policyArn: NotRequired[str]
    regions: NotRequired[list[str]]
    permissionModel: NotRequired[PermissionModelOutputTypeDef]
    dependencyDiscovery: NotRequired[DependencyDiscoveryConfigTypeDef]
    effectivePolicyValues: NotRequired[EffectivePolicyValuesTypeDef]
    achievability: NotRequired[AchievabilityTypeDef]
    reportConfiguration: NotRequired[ServiceReportConfigurationOutputTypeDef]
    kmsKeyId: NotRequired[str]
    tags: NotRequired[dict[str, str]]
    estimatedAssessmentCost: NotRequired[AssessmentCostTypeDef]
    resourceDiscovery: NotRequired[ResourceDiscoveryStatusTypeDef]
    assessmentStatus: NotRequired[AssessmentStatusType]
    rerunAssessment: NotRequired[bool]
    openFindingsCount: NotRequired[int]
    resolvedFindingsCount: NotRequired[int]
    organizationId: NotRequired[str]
    ouId: NotRequired[str]
    accountId: NotRequired[str]
    devOpsAgentConfiguration: NotRequired[DevOpsAgentConfigurationViewTypeDef]
    resilienceScore: NotRequired[ResilienceScoreTypeDef]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


class ListServiceEventsResponseTypeDef(TypedDict):
    events: list[ServiceEventTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class SystemEventMetadataTypeDef(TypedDict):
    systemCreated: NotRequired[dict[str, Any]]
    systemDeleted: NotRequired[dict[str, Any]]
    systemUserJourneyCreated: NotRequired[SystemUserJourneyCreatedMetadataTypeDef]
    systemUserJourneyUpdated: NotRequired[SystemUserJourneyUpdatedMetadataTypeDef]
    systemUserJourneyDeleted: NotRequired[SystemUserJourneyDeletedMetadataTypeDef]
    systemServiceAssociated: NotRequired[SystemServiceAssociatedMetadataTypeDef]
    systemServiceDisassociated: NotRequired[SystemServiceDisassociatedMetadataTypeDef]
    systemPolicyAssociated: NotRequired[SystemPolicyAssociatedMetadataTypeDef]
    systemPolicyDisassociated: NotRequired[SystemPolicyDisassociatedMetadataTypeDef]


EksSourceUnionTypeDef = Union[EksSourceTypeDef, EksSourceOutputTypeDef]


class CreateServiceResponseTypeDef(TypedDict):
    service: ServiceTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetServiceResponseTypeDef(TypedDict):
    service: ServiceTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ImportAppResponseTypeDef(TypedDict):
    service: ServiceTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateServiceResponseTypeDef(TypedDict):
    service: ServiceTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class SystemEventDetailsTypeDef(TypedDict):
    title: str
    description: str
    eventMetadata: NotRequired[SystemEventMetadataTypeDef]


class ResourceConfigurationTypeDef(TypedDict):
    resourceTags: NotRequired[Sequence[ResourceTagUnionTypeDef]]
    cfnStackArn: NotRequired[str]
    tfStateFileUrl: NotRequired[str]
    eks: NotRequired[EksSourceUnionTypeDef]
    designFileS3Url: NotRequired[str]


class SystemEventTypeDef(TypedDict):
    eventId: str
    timestamp: datetime
    eventType: SystemEventTypeType
    systemArn: str
    actor: EventActorTypeDef
    eventDetails: SystemEventDetailsTypeDef


class CreateInputSourceRequestTypeDef(TypedDict):
    serviceArn: str
    resourceConfiguration: ResourceConfigurationTypeDef
    clientToken: NotRequired[str]


class ListSystemEventsResponseTypeDef(TypedDict):
    events: list[SystemEventTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]
