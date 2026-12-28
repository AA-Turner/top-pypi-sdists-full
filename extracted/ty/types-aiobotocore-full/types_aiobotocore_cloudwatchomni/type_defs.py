"""
Type annotations for cloudwatchomni service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudwatchomni/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_cloudwatchomni.type_defs import AccessGrantPrincipalAttributeTypeDef

    data: AccessGrantPrincipalAttributeTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Union

from .literals import (
    AccessGrantPermissionType,
    AccessGrantPrincipalTypeType,
    AccessGrantTypeType,
    AccessProfileTypeType,
    AlertSortFieldType,
    AlertSortOrderType,
    AlertStateType,
    AnomalySignalTypeType,
    AssumeStatusType,
    AuthTypeType,
    CaseExecutionStatusType,
    CaseStatusReasonType,
    CaseStatusType,
    ComparatorType,
    DatasetSourceTypeType,
    DeltaModeType,
    EdgeTypeType,
    EncryptionStrategyType,
    ExperimentRunSourceType,
    ExperimentRunStatusReasonType,
    ExperimentRunStatusType,
    IdentityProviderType,
    IntegrationStatusType,
    IntegrationTypeType,
    IntelligenceNotificationTargetTypeType,
    MetricAggregationTemporalityType,
    MetricMonotonicityType,
    NodeCategoryType,
    NodeTypeType,
    NotificationStatusType,
    NotificationTargetTypeType,
    ObservationSeverityType,
    ObservationStatusType,
    OrganizationCredentialTypeType,
    OrganizationGrantPrincipalTypeType,
    PrincipalTypeType,
    ProducerKindType,
    QueryLanguageType,
    QueryStatusType,
    RatingScaleType,
    RelatedChangeTypeType,
    RuleSourceType,
    RunRoleType,
    ScopeType,
    ScoreDirectionType,
    ScoringErrorCodeType,
    SeverityType,
    SignalType,
    SignalTypeType,
    SloBudgetUnitType,
    SloCalendarUnitType,
    SloSortFieldType,
    SloSortOrderType,
    SloStateType,
    SloWeekDayType,
    SourceType,
    SpaceDataAccessRoleManagedPolicyType,
    SpaceStatusType,
    TelemetryTypeType,
    ThresholdModeType,
    TraceAttributeNameType,
    TraceMetricNameType,
    TraceStatsStatusReasonType,
    TraceStatsStatusType,
    TruncatedFieldType,
    VerdictReasonCodeType,
    VerdictType,
    ViewTypeType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AccessGrantPrincipalAttributeTypeDef",
    "AccessGrantPrincipalOutputTypeDef",
    "AccessGrantPrincipalTypeDef",
    "AccessGrantPrincipalUnionTypeDef",
    "AccessGrantSummaryTypeDef",
    "AccessGrantTypeDef",
    "AccessProfileSummaryTypeDef",
    "AccessProfileTypeDef",
    "AgentCoreEvaluationRoleTypeDef",
    "AgentCoreRuntimeDefinitionTypeDef",
    "AgentCoreRuntimeTargetTypeDef",
    "AlertConditionTypeDef",
    "AlertEvaluationTypeDef",
    "AlertFilterCriteriaTypeDef",
    "AlertRuleQueryTypeDef",
    "AlertStateDataTypeDef",
    "AlertStateInfoTypeDef",
    "AlertSummaryTypeDef",
    "AlertTypeDef",
    "AnomalyTypeDef",
    "ApiKeyCredentialTypeDef",
    "AutoInvestigationEntryTypeDef",
    "AwsCredentialsTypeDef",
    "BatchEvaluationProgressTypeDef",
    "BatchGetOmniSloReportInputTypeDef",
    "BatchGetOmniSloReportOutputTypeDef",
    "CaseCriterionOutputTypeDef",
    "CaseCriterionTypeDef",
    "CaseCriterionUnionTypeDef",
    "CaseEvaluatorResultTypeDef",
    "CaseTurnTypeDef",
    "CaseWriteResultTypeDef",
    "CompleteExperimentRunInputTypeDef",
    "CompleteExperimentRunOutputTypeDef",
    "ContributorSummaryTypeDef",
    "ControlBoundTypeDef",
    "ControlSourceTypeDef",
    "CreateAccessGrantInputTypeDef",
    "CreateAccessGrantOutputTypeDef",
    "CreateAccessProfileInputTypeDef",
    "CreateAccessProfileOutputTypeDef",
    "CreateAlertInputTypeDef",
    "CreateAlertOutputTypeDef",
    "CreateDomainAccessGrantForOrganizationInputTypeDef",
    "CreateDomainAccessGrantForOrganizationOutputTypeDef",
    "CreateDomainForOrganizationInputTypeDef",
    "CreateDomainForOrganizationOutputTypeDef",
    "CreateDomainInputTypeDef",
    "CreateDomainOutputTypeDef",
    "CreateExperimentInputTypeDef",
    "CreateExperimentOutputTypeDef",
    "CreateIntegrationInputTypeDef",
    "CreateIntegrationOutputTypeDef",
    "CreateLookupRequestTypeDef",
    "CreateLookupResponseTypeDef",
    "CreateOmniDashboardInputTypeDef",
    "CreateOmniDashboardOutputTypeDef",
    "CreateOmniSloInputTypeDef",
    "CreateOmniSloOutputTypeDef",
    "CreateOneTimeDeepLinkCodeInputTypeDef",
    "CreateOneTimeDeepLinkCodeOutputTypeDef",
    "CreateProvisioningRolesForOrganizationInputTypeDef",
    "CreateProvisioningRolesForOrganizationOutputTypeDef",
    "CreateSpaceInputTypeDef",
    "CreateSpaceOutputTypeDef",
    "CreateViewRequestTypeDef",
    "CreateViewResponseTypeDef",
    "CustomTargetTypeDef",
    "DataAccessTargetTypeDef",
    "DatasetExperimentConfigOutputTypeDef",
    "DatasetExperimentConfigTypeDef",
    "DatasetIntegrationRoleTypeDef",
    "DeleteAccessGrantInputTypeDef",
    "DeleteAccessProfileInputTypeDef",
    "DeleteAlertInputTypeDef",
    "DeleteDomainAccessGrantForOrganizationInputTypeDef",
    "DeleteDomainForOrganizationInputTypeDef",
    "DeleteDomainInputTypeDef",
    "DeleteExperimentInputTypeDef",
    "DeleteExperimentRunInputTypeDef",
    "DeleteIntegrationInputTypeDef",
    "DeleteLookupRequestTypeDef",
    "DeleteOmniDashboardInputTypeDef",
    "DeleteOmniSloInputTypeDef",
    "DeleteSpaceInputTypeDef",
    "DeleteViewRequestTypeDef",
    "DomainSummaryTypeDef",
    "DomainTypeDef",
    "EdgeFiltersTypeDef",
    "EdgePropertiesTypeDef",
    "EdgeTrafficStatsTypeDef",
    "EdgeTypeDef",
    "EncryptionConfigurationTypeDef",
    "EvaluatorCountTypeDef",
    "EvaluatorCriterionOutputTypeDef",
    "EvaluatorCriterionTypeDef",
    "EvaluatorCriterionUnionTypeDef",
    "EvaluatorMetricTypeDef",
    "EvaluatorRefTypeDef",
    "EvidenceDetailsTypeDef",
    "EvidenceMeasurementTypeDef",
    "EvidenceTypeDef",
    "ExperimentCaseResultTypeDef",
    "ExperimentCaseSummaryTypeDef",
    "ExperimentConfigOutputTypeDef",
    "ExperimentConfigTypeDef",
    "ExperimentConfigUnionTypeDef",
    "ExperimentDetailsTypeDef",
    "ExperimentEvaluatorTypeDef",
    "ExperimentProducerTypeDef",
    "ExperimentRuleOutputTypeDef",
    "ExperimentRuleTypeDef",
    "ExperimentRuleUnionTypeDef",
    "ExperimentRunDatasetTypeDef",
    "ExperimentRunDetailsTypeDef",
    "ExperimentRunSummaryTypeDef",
    "ExperimentSummaryTypeDef",
    "ExperimentTargetOutputTypeDef",
    "ExperimentTargetTypeDef",
    "ExperimentTargetUnionTypeDef",
    "FieldPaginatorTypeDef",
    "FieldTypeDef",
    "GateBoundTypeDef",
    "GetAccessGrantInputTypeDef",
    "GetAccessGrantOutputTypeDef",
    "GetAccessProfileInputTypeDef",
    "GetAccessProfileOutputTypeDef",
    "GetAlertInputTypeDef",
    "GetAlertOutputTypeDef",
    "GetContextGraphInputPaginateTypeDef",
    "GetContextGraphInputTypeDef",
    "GetContextGraphOutputTypeDef",
    "GetDomainAccessGrantForOrganizationInputTypeDef",
    "GetDomainAccessGrantForOrganizationOutputTypeDef",
    "GetDomainForOrganizationInputTypeDef",
    "GetDomainForOrganizationOutputTypeDef",
    "GetDomainInputTypeDef",
    "GetDomainOutputTypeDef",
    "GetExperimentInputTypeDef",
    "GetExperimentOutputTypeDef",
    "GetExperimentRunInputTypeDef",
    "GetExperimentRunOutputTypeDef",
    "GetIntegrationInputTypeDef",
    "GetIntegrationOutputTypeDef",
    "GetIntelligenceConfigurationOutputTypeDef",
    "GetLookupDataRequestTypeDef",
    "GetLookupDataResponseTypeDef",
    "GetLookupRequestTypeDef",
    "GetLookupResponseTypeDef",
    "GetOmniDashboardInputTypeDef",
    "GetOmniDashboardOutputTypeDef",
    "GetOmniSloInputTypeDef",
    "GetOmniSloOutputTypeDef",
    "GetSpaceCredentialsForOrganizationInputTypeDef",
    "GetSpaceCredentialsForOrganizationOutputTypeDef",
    "GetSpaceDataAccessInputTypeDef",
    "GetSpaceDataAccessOutputTypeDef",
    "GetSpaceInputTypeDef",
    "GetSpaceOutputTypeDef",
    "GetTelemetryQueryResultsRequestPaginateTypeDef",
    "GetTelemetryQueryResultsRequestTypeDef",
    "GetTelemetryQueryResultsResponseTypeDef",
    "GetViewRequestTypeDef",
    "GetViewResponseTypeDef",
    "HttpsEndpointDefinitionTypeDef",
    "HttpsEndpointTargetTypeDef",
    "IdentityCenterConfigurationTypeDef",
    "IdentityCenterCrossRegionConfigurationTypeDef",
    "IdentityProviderConfigurationTypeDef",
    "IntegrationCredentialTypeDef",
    "IntegrationIdentifierTypeDef",
    "IntegrationTypeDef",
    "IntelligenceNotificationFilterOutputTypeDef",
    "IntelligenceNotificationFilterTypeDef",
    "IntelligenceNotificationFilterUnionTypeDef",
    "IntelligenceNotificationTargetEntryOutputTypeDef",
    "IntelligenceNotificationTargetEntryTypeDef",
    "IntelligenceNotificationTargetEntryUnionTypeDef",
    "IntelligenceNotificationTargetOutputTypeDef",
    "IntelligenceNotificationTargetTypeDef",
    "IntelligenceNotificationTargetUnionTypeDef",
    "IntelligenceTimeRangeTypeDef",
    "KeyFilterTypeDef",
    "LatestPassedFilterTypeDef",
    "ListAccessGrantsInputPaginateTypeDef",
    "ListAccessGrantsInputTypeDef",
    "ListAccessGrantsOutputTypeDef",
    "ListAccessProfilesInputPaginateTypeDef",
    "ListAccessProfilesInputTypeDef",
    "ListAccessProfilesOutputTypeDef",
    "ListAlertsInputPaginateTypeDef",
    "ListAlertsInputTypeDef",
    "ListAlertsOutputTypeDef",
    "ListAnomaliesInputPaginateTypeDef",
    "ListAnomaliesInputTypeDef",
    "ListAnomaliesOutputTypeDef",
    "ListDomainAccessGrantsForOrganizationInputPaginateTypeDef",
    "ListDomainAccessGrantsForOrganizationInputTypeDef",
    "ListDomainAccessGrantsForOrganizationOutputTypeDef",
    "ListDomainsInputPaginateTypeDef",
    "ListDomainsInputTypeDef",
    "ListDomainsOutputTypeDef",
    "ListExperimentRunsInputPaginateTypeDef",
    "ListExperimentRunsInputTypeDef",
    "ListExperimentRunsOutputTypeDef",
    "ListExperimentsInputPaginateTypeDef",
    "ListExperimentsInputTypeDef",
    "ListExperimentsOutputTypeDef",
    "ListIntegrationsInputPaginateTypeDef",
    "ListIntegrationsInputTypeDef",
    "ListIntegrationsOutputTypeDef",
    "ListLookupsRequestPaginateTypeDef",
    "ListLookupsRequestTypeDef",
    "ListLookupsResponseTypeDef",
    "ListObservationsInputPaginateTypeDef",
    "ListObservationsInputTypeDef",
    "ListObservationsOutputTypeDef",
    "ListOmniDashboardsInputPaginateTypeDef",
    "ListOmniDashboardsInputTypeDef",
    "ListOmniDashboardsOutputTypeDef",
    "ListOmniSlosInputPaginateTypeDef",
    "ListOmniSlosInputTypeDef",
    "ListOmniSlosOutputTypeDef",
    "ListSpacesForOrganizationInputPaginateTypeDef",
    "ListSpacesForOrganizationInputTypeDef",
    "ListSpacesForOrganizationOutputTypeDef",
    "ListSpacesInputPaginateTypeDef",
    "ListSpacesInputTypeDef",
    "ListSpacesOutputTypeDef",
    "ListTelemetryFieldsRequestPaginateTypeDef",
    "ListTelemetryFieldsRequestTypeDef",
    "ListTelemetryFieldsResponsePaginatorTypeDef",
    "ListTelemetryFieldsResponseTypeDef",
    "ListTelemetryQuerySessionsRequestPaginateTypeDef",
    "ListTelemetryQuerySessionsRequestTypeDef",
    "ListTelemetryQuerySessionsResponseTypeDef",
    "ListViewsRequestPaginateTypeDef",
    "ListViewsRequestTypeDef",
    "ListViewsResponseTypeDef",
    "LogEvidenceDetailsTypeDef",
    "LogMetadataTypeDef",
    "LookupSummaryTypeDef",
    "MetadataTypeDef",
    "MetricCountDropTypeDef",
    "MetricEvidenceDetailsTypeDef",
    "MetricMetadataTypeDef",
    "MetricSemanticsTypeDef",
    "MetricSignalLossTypeDef",
    "MetricSignalOnsetTypeDef",
    "NoDataTypeDef",
    "NodeFiltersTypeDef",
    "NodePropertiesTypeDef",
    "NodeSemanticsTypeDef",
    "NodeTypeDef",
    "NotificationRuleOutputTypeDef",
    "NotificationRuleTypeDef",
    "NotificationRuleUnionTypeDef",
    "NotificationTargetOutputTypeDef",
    "NotificationTargetTypeDef",
    "NotificationTargetUnionTypeDef",
    "NotificationTriggerOutputTypeDef",
    "NotificationTriggerTypeDef",
    "NotificationTriggerUnionTypeDef",
    "OAuthClientCredentialTypeDef",
    "OAuthCodeCredentialTypeDef",
    "ObservationFiltersTypeDef",
    "ObservationNodeTypeDef",
    "ObservationTypeDef",
    "OmniDashboardSummaryTypeDef",
    "OmniDashboardTypeDef",
    "OmniSloSummaryTypeDef",
    "OmniSloTypeDef",
    "OrganizationAccessGrantPrincipalOutputTypeDef",
    "OrganizationAccessGrantPrincipalTypeDef",
    "OrganizationAccessGrantPrincipalUnionTypeDef",
    "OrganizationAccessGrantSummaryTypeDef",
    "OrganizationAccessGrantTypeDef",
    "OrganizationDomainTypeDef",
    "PaginatorConfigTypeDef",
    "PartialResultsTypeDef",
    "PrincipalSearchResultTypeDef",
    "ProfileMetadataTypeDef",
    "ProvisioningRoleTypeDef",
    "PutExperimentRunResultsInputTypeDef",
    "PutExperimentRunResultsOutputTypeDef",
    "PutIntelligenceConfigurationInputTypeDef",
    "PutIntelligenceConfigurationOutputTypeDef",
    "QueryStatisticsTypeDef",
    "RelatedChangeTypeDef",
    "ReportedRunInfoTypeDef",
    "ResourceScopeOutputTypeDef",
    "ResourceScopeTypeDef",
    "ResourceScopeUnionTypeDef",
    "ResponseMetadataTypeDef",
    "RowScopeOutputTypeDef",
    "RowScopeTypeDef",
    "RowScopeUnionTypeDef",
    "RuleThresholdOutputTypeDef",
    "RuleThresholdTypeDef",
    "RuleThresholdUnionTypeDef",
    "RuleTypeDef",
    "RunGateOutputTypeDef",
    "RunGateTypeDef",
    "RunGateUnionTypeDef",
    "RunMetricOutputTypeDef",
    "RunMetricTypeDef",
    "RunMetricUnionTypeDef",
    "RunTraceStatsTypeDef",
    "ScopedActionsOutputTypeDef",
    "ScopedActionsTypeDef",
    "ScopedActionsUnionTypeDef",
    "ScoringErrorTypeDef",
    "SearchPrincipalsInputPaginateTypeDef",
    "SearchPrincipalsInputTypeDef",
    "SearchPrincipalsOutputTypeDef",
    "SessionSummaryTypeDef",
    "SliEventsTypeDef",
    "SliPeriodConditionTypeDef",
    "SliPeriodsTypeDef",
    "SliTypeDef",
    "SloAlertConditionTypeDef",
    "SloBurnRateConditionTypeDef",
    "SloCalendarWindowTypeDef",
    "SloErrorBudgetConditionTypeDef",
    "SloErrorBudgetTypeDef",
    "SloFilterCriteriaTypeDef",
    "SloObjectiveTypeDef",
    "SloReportBurnRateInputTypeDef",
    "SloReportBurnRateTypeDef",
    "SloReportErrorTypeDef",
    "SloReportStateTypeDef",
    "SloReportTypeDef",
    "SloRollingWindowTypeDef",
    "SloRuleTypeDef",
    "SloServiceAttributesTypeDef",
    "SloStateInfoTypeDef",
    "SloStateTransitionMeasurementTypeDef",
    "SloTimeWindowTypeDef",
    "SpaceCredentialRequestContextTypeDef",
    "SpaceDataAccessRoleConfigurationTypeDef",
    "SpaceDataAccessRoleTypeDef",
    "SpaceIdentityCenterConfigurationTypeDef",
    "SpaceSummaryTypeDef",
    "SpaceTypeDef",
    "StartExperimentRunInputTypeDef",
    "StartExperimentRunOutputTypeDef",
    "StartTelemetryQueryRequestTypeDef",
    "StartTelemetryQueryResponseTypeDef",
    "StartTelemetryQuerySessionRequestTypeDef",
    "StartTelemetryQuerySessionResponseTypeDef",
    "StopExperimentRunInputTypeDef",
    "StopExperimentRunOutputTypeDef",
    "StopTelemetryQueryRequestTypeDef",
    "StopTelemetryQuerySessionRequestTypeDef",
    "SubmitFeedbackInputTypeDef",
    "TargetConfigTypeDef",
    "TargetDefinitionOutputTypeDef",
    "TargetDefinitionTypeDef",
    "TelemetryRuleTypeDef",
    "TelemetrySampleTypeDef",
    "TimestampTypeDef",
    "TopContributorTypeDef",
    "TraceAttributeStatsTypeDef",
    "TraceAttributeValueTypeDef",
    "TraceEvidenceDetailsTypeDef",
    "TraceMetadataTypeDef",
    "TraceMetricStatsTypeDef",
    "UpdateAccessProfileInputTypeDef",
    "UpdateAccessProfileOutputTypeDef",
    "UpdateAlertInputTypeDef",
    "UpdateDomainForOrganizationInputTypeDef",
    "UpdateDomainForOrganizationOutputTypeDef",
    "UpdateDomainInputTypeDef",
    "UpdateDomainOutputTypeDef",
    "UpdateExperimentInputTypeDef",
    "UpdateExperimentOutputTypeDef",
    "UpdateIntegrationInputTypeDef",
    "UpdateIntegrationOutputTypeDef",
    "UpdateLookupRequestTypeDef",
    "UpdateLookupResponseTypeDef",
    "UpdateOmniDashboardInputTypeDef",
    "UpdateOmniDashboardOutputTypeDef",
    "UpdateOmniSloInputTypeDef",
    "UpdateSpaceInputTypeDef",
    "UpdateSpaceOutputTypeDef",
    "UpdateViewRequestTypeDef",
    "UpdateViewResponseTypeDef",
    "VerdictCheckTypeDef",
    "ViewSummaryTypeDef",
)


class AccessGrantPrincipalAttributeTypeDef(TypedDict):
    key: str
    value: str


class AccessProfileSummaryTypeDef(TypedDict):
    profileId: str
    arn: str
    name: str
    description: NotRequired[str]
    profileType: NotRequired[AccessProfileTypeType]


class AccessProfileTypeDef(TypedDict):
    profileId: str
    spaceId: str
    arn: str
    name: str
    createdAt: datetime
    updatedAt: datetime
    description: NotRequired[str]
    assumeStatus: NotRequired[AssumeStatusType]
    profileType: NotRequired[AccessProfileTypeType]


class AgentCoreEvaluationRoleTypeDef(TypedDict):
    arn: str


class AgentCoreRuntimeDefinitionTypeDef(TypedDict):
    runtimeArn: str


class AgentCoreRuntimeTargetTypeDef(TypedDict):
    endpointArn: str
    requestTemplate: NotRequired[str]
    version: NotRequired[str]


class AlertConditionTypeDef(TypedDict):
    thresholdMode: NotRequired[ThresholdModeType]
    thresholdField: NotRequired[str]
    comparator: NotRequired[ComparatorType]
    warningThreshold: NotRequired[float]
    criticalThreshold: NotRequired[float]


class AlertEvaluationTypeDef(TypedDict):
    intervalSeconds: int
    pendingDurationSeconds: NotRequired[int]
    recoveryDurationSeconds: NotRequired[int]


class AlertFilterCriteriaTypeDef(TypedDict):
    names: NotRequired[Sequence[str]]
    namePrefix: NotRequired[str]
    ids: NotRequired[Sequence[str]]
    stateValue: NotRequired[Sequence[AlertStateType]]
    notificationsEnabled: NotRequired[bool]
    sloIds: NotRequired[Sequence[str]]


class AlertRuleQueryTypeDef(TypedDict):
    language: QueryLanguageType
    expression: str


class AlertStateDataTypeDef(TypedDict):
    thresholdBreached: NotRequired[float]


class ContributorSummaryTypeDef(TypedDict):
    warningCount: NotRequired[int]
    criticalCount: NotRequired[int]


class ApiKeyCredentialTypeDef(TypedDict):
    apiKeyValue: str


class AutoInvestigationEntryTypeDef(TypedDict):
    integrationArn: str
    minimumSeverity: NotRequired[ObservationSeverityType]


class AwsCredentialsTypeDef(TypedDict):
    accessKeyId: str
    secretAccessKey: str
    sessionToken: str
    expiration: datetime


class BatchEvaluationProgressTypeDef(TypedDict):
    batchEvaluationArn: NotRequired[str]
    totalSessions: NotRequired[int]
    sessionsCompleted: NotRequired[int]
    sessionsInProgress: NotRequired[int]
    sessionsFailed: NotRequired[int]
    sessionsIgnored: NotRequired[int]


class SloReportBurnRateInputTypeDef(TypedDict):
    windowMinutes: NotRequired[int]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class SloReportErrorTypeDef(TypedDict):
    sloId: str
    errorCode: Literal["NOT_FOUND"]
    message: str


class ScoringErrorTypeDef(TypedDict):
    code: ScoringErrorCodeType


CaseTurnTypeDef = TypedDict(
    "CaseTurnTypeDef",
    {
        "traceId": NotRequired[str],
        "input": NotRequired[str],
        "output": NotRequired[str],
        "truncated": NotRequired[Sequence[TruncatedFieldType]],
    },
)


class CaseWriteResultTypeDef(TypedDict):
    caseId: str
    status: CaseStatusType
    statusReason: NotRequired[CaseStatusReasonType]


class CompleteExperimentRunInputTypeDef(TypedDict):
    experimentId: str
    runId: str


class ControlBoundTypeDef(TypedDict):
    minDelta: float
    mode: DeltaModeType


class LatestPassedFilterTypeDef(TypedDict):
    endpointArn: NotRequired[str]


class CreateAccessProfileInputTypeDef(TypedDict):
    spaceId: str
    name: str
    description: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]
    clientToken: NotRequired[str]


class IntegrationTypeDef(TypedDict):
    integrationId: str
    integrationType: IntegrationTypeType
    name: str
    status: IntegrationStatusType
    integrationArn: NotRequired[str]
    authType: NotRequired[AuthTypeType]
    credentialArn: NotRequired[str]
    roleArn: NotRequired[str]
    integrationAttributes: NotRequired[dict[str, str]]
    authorizationUrl: NotRequired[str]
    errorMessage: NotRequired[str]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]
    scope: NotRequired[ScopeType]


class CreateLookupRequestTypeDef(TypedDict):
    name: str
    description: NotRequired[str]
    body: NotRequired[str]
    queryId: NotRequired[str]
    kmsKeyArn: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]
    clientToken: NotRequired[str]


class CreateOmniDashboardInputTypeDef(TypedDict):
    spaceId: str
    name: str
    body: str
    description: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]
    clientToken: NotRequired[str]


class OmniDashboardTypeDef(TypedDict):
    dashboardId: str
    arn: str
    name: str
    body: str
    createdBy: str
    createdAt: datetime
    updatedAt: datetime
    description: NotRequired[str]
    tags: NotRequired[dict[str, str]]


class SloServiceAttributesTypeDef(TypedDict):
    serviceName: str
    serviceNamespace: NotRequired[str]
    cloudProvider: NotRequired[str]
    cloudAccountId: NotRequired[str]
    cloudRegion: NotRequired[str]
    deploymentEnvironmentName: NotRequired[str]


class CreateOneTimeDeepLinkCodeInputTypeDef(TypedDict):
    domainId: str
    ttlSeconds: NotRequired[int]
    redirectUrl: NotRequired[str]


class SpaceDataAccessRoleConfigurationTypeDef(TypedDict):
    includePolicies: NotRequired[Sequence[SpaceDataAccessRoleManagedPolicyType]]


class DatasetIntegrationRoleTypeDef(TypedDict):
    arn: str


class ProvisioningRoleTypeDef(TypedDict):
    arn: str


class SpaceDataAccessRoleTypeDef(TypedDict):
    arn: str


class EncryptionConfigurationTypeDef(TypedDict):
    encryptionStrategy: EncryptionStrategyType
    kmsKeyArn: NotRequired[str]


class SpaceIdentityCenterConfigurationTypeDef(TypedDict):
    region: str


class CreateViewRequestTypeDef(TypedDict):
    name: str
    definition: str
    description: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]
    clientToken: NotRequired[str]


class CustomTargetTypeDef(TypedDict):
    version: NotRequired[str]
    endpoint: NotRequired[str]


class DataAccessTargetTypeDef(TypedDict):
    actions: Sequence[str]


class DatasetExperimentConfigOutputTypeDef(TypedDict):
    executionRoleArn: str
    resultsLogGroup: str
    traceLogGroups: NotRequired[list[str]]
    collectTraceStats: NotRequired[bool]


class DatasetExperimentConfigTypeDef(TypedDict):
    executionRoleArn: str
    resultsLogGroup: str
    traceLogGroups: NotRequired[Sequence[str]]
    collectTraceStats: NotRequired[bool]


class DeleteAccessGrantInputTypeDef(TypedDict):
    grantId: str


class DeleteAccessProfileInputTypeDef(TypedDict):
    spaceId: str
    profileId: str


class DeleteAlertInputTypeDef(TypedDict):
    spaceId: str
    alertId: str


class DeleteDomainAccessGrantForOrganizationInputTypeDef(TypedDict):
    grantId: str


class DeleteDomainForOrganizationInputTypeDef(TypedDict):
    domainId: str


class DeleteDomainInputTypeDef(TypedDict):
    domainId: str


class DeleteExperimentInputTypeDef(TypedDict):
    experimentId: str


class DeleteExperimentRunInputTypeDef(TypedDict):
    experimentId: str
    runId: str


class IntegrationIdentifierTypeDef(TypedDict):
    integrationId: NotRequired[str]
    integrationArn: NotRequired[str]
    integrationName: NotRequired[str]


class DeleteLookupRequestTypeDef(TypedDict):
    identifier: str


class DeleteOmniDashboardInputTypeDef(TypedDict):
    spaceId: str
    dashboardId: str


class DeleteOmniSloInputTypeDef(TypedDict):
    spaceId: str
    sloId: str
    force: NotRequired[bool]


class DeleteSpaceInputTypeDef(TypedDict):
    spaceId: str


class DeleteViewRequestTypeDef(TypedDict):
    name: str


class DomainSummaryTypeDef(TypedDict):
    domainId: str
    createdAt: datetime
    updatedAt: datetime
    status: Literal["ACTIVE"]
    domainArn: NotRequired[str]
    name: NotRequired[str]
    identityCenterInstanceArn: NotRequired[str]
    region: NotRequired[str]


class KeyFilterTypeDef(TypedDict):
    key: str
    values: NotRequired[Sequence[str]]


EdgeTrafficStatsTypeDef = TypedDict(
    "EdgeTrafficStatsTypeDef",
    {
        "bytes": NotRequired[int],
        "packets": NotRequired[int],
        "flows": NotRequired[int],
        "sentBytes": NotRequired[int],
        "receivedBytes": NotRequired[int],
    },
)


class EvaluatorCountTypeDef(TypedDict):
    evaluatorId: str
    count: int


class RuleThresholdOutputTypeDef(TypedDict):
    minScore: NotRequired[float]
    maxScore: NotRequired[float]
    passLabels: NotRequired[list[str]]


EvaluatorMetricTypeDef = TypedDict(
    "EvaluatorMetricTypeDef",
    {
        "evaluatorId": str,
        "average": NotRequired[float],
        "min": NotRequired[float],
        "max": NotRequired[float],
        "labelCounts": NotRequired[dict[str, int]],
        "scoredCount": NotRequired[int],
        "passedCount": NotRequired[int],
    },
)


class EvaluatorRefTypeDef(TypedDict):
    evaluatorId: str


class LogEvidenceDetailsTypeDef(TypedDict):
    statusClass: NotRequired[str]
    statusCodeField: NotRequired[str]


class TraceEvidenceDetailsTypeDef(TypedDict):
    errorCount: NotRequired[int]
    alarmedTools: NotRequired[list[str]]
    alarmedToolsOmitted: NotRequired[int]


class EvidenceMeasurementTypeDef(TypedDict):
    quantity: NotRequired[str]
    statistic: NotRequired[str]
    unit: NotRequired[str]
    transform: NotRequired[str]
    currentValue: NotRequired[float]
    expectedValue: NotRequired[float]
    expectedLower: NotRequired[float]
    expectedUpper: NotRequired[float]
    threshold: NotRequired[float]
    sampleCount: NotRequired[int]
    periodMinutes: NotRequired[int]
    baselineIsNew: NotRequired[bool]


class TelemetrySampleTypeDef(TypedDict):
    message: str
    recordedAt: NotRequired[datetime]


class TopContributorTypeDef(TypedDict):
    dimension: NotRequired[str]
    name: NotRequired[str]
    share: NotRequired[float]


class ExperimentCaseSummaryTypeDef(TypedDict):
    casesTotal: NotRequired[int]
    casesReported: NotRequired[int]
    casesDone: NotRequired[int]
    passed: NotRequired[int]
    failed: NotRequired[int]
    completed: NotRequired[int]
    targetError: NotRequired[int]
    timedOut: NotRequired[int]
    notScored: NotRequired[int]
    notRun: NotRequired[int]
    passRate: NotRequired[float]
    notScoredRate: NotRequired[float]


class ExperimentEvaluatorTypeDef(TypedDict):
    evaluatorId: str
    ratingScale: NotRequired[RatingScaleType]
    scoreDirection: NotRequired[ScoreDirectionType]


class ExperimentProducerTypeDef(TypedDict):
    kind: ProducerKindType
    name: str
    version: NotRequired[str]
    externalId: NotRequired[str]


ExperimentRunDatasetTypeDef = TypedDict(
    "ExperimentRunDatasetTypeDef",
    {
        "source": DatasetSourceTypeType,
        "id": NotRequired[str],
        "name": NotRequired[str],
        "version": NotRequired[str],
        "caseCount": NotRequired[int],
        "contentHash": NotRequired[str],
    },
)


class FieldPaginatorTypeDef(TypedDict):
    name: str
    children: NotRequired[list[dict[str, Any]]]


class FieldTypeDef(TypedDict):
    name: str
    children: NotRequired[list[dict[str, Any]]]


class GetAccessGrantInputTypeDef(TypedDict):
    grantId: str


class GetAccessProfileInputTypeDef(TypedDict):
    spaceId: str
    profileId: str


class GetAlertInputTypeDef(TypedDict):
    spaceId: str
    alertId: str


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


TimestampTypeDef = Union[datetime, str]


class GetDomainAccessGrantForOrganizationInputTypeDef(TypedDict):
    grantId: str


class GetDomainForOrganizationInputTypeDef(TypedDict):
    domainId: str


class GetDomainInputTypeDef(TypedDict):
    domainId: str


class GetExperimentInputTypeDef(TypedDict):
    experimentId: str


class GetExperimentRunInputTypeDef(TypedDict):
    experimentId: str
    runId: str


class GetLookupDataRequestTypeDef(TypedDict):
    identifier: str


class GetLookupRequestTypeDef(TypedDict):
    identifier: str


class GetOmniDashboardInputTypeDef(TypedDict):
    spaceId: str
    dashboardId: str


class GetOmniSloInputTypeDef(TypedDict):
    spaceId: str
    sloId: str


class SpaceCredentialRequestContextTypeDef(TypedDict):
    spaceId: NotRequired[str]
    domainId: NotRequired[str]
    targetAccountId: NotRequired[str]


class GetSpaceInputTypeDef(TypedDict):
    spaceId: str


class GetTelemetryQueryResultsRequestTypeDef(TypedDict):
    queryId: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class GetViewRequestTypeDef(TypedDict):
    name: str


class HttpsEndpointDefinitionTypeDef(TypedDict):
    baseUrl: str


class HttpsEndpointTargetTypeDef(TypedDict):
    url: NotRequired[str]
    version: NotRequired[str]


class IdentityCenterCrossRegionConfigurationTypeDef(TypedDict):
    enabled: bool


class OAuthClientCredentialTypeDef(TypedDict):
    clientId: str
    clientSecret: str
    providerId: NotRequired[str]


class OAuthCodeCredentialTypeDef(TypedDict):
    authCode: str


class IntelligenceNotificationFilterOutputTypeDef(TypedDict):
    services: NotRequired[list[str]]
    minimumSeverity: NotRequired[ObservationSeverityType]


class IntelligenceNotificationFilterTypeDef(TypedDict):
    services: NotRequired[Sequence[str]]
    minimumSeverity: NotRequired[ObservationSeverityType]


IntelligenceNotificationTargetOutputTypeDef = TypedDict(
    "IntelligenceNotificationTargetOutputTypeDef",
    {
        "type": IntelligenceNotificationTargetTypeType,
        "arn": str,
        "metadata": NotRequired[dict[str, str]],
    },
)
IntelligenceNotificationTargetTypeDef = TypedDict(
    "IntelligenceNotificationTargetTypeDef",
    {
        "type": IntelligenceNotificationTargetTypeType,
        "arn": str,
        "metadata": NotRequired[Mapping[str, str]],
    },
)


class ListAccessGrantsInputTypeDef(TypedDict):
    domainId: NotRequired[str]
    spaceId: NotRequired[str]
    principalId: NotRequired[str]
    principalType: NotRequired[AccessGrantPrincipalTypeType]
    permission: NotRequired[AccessGrantPermissionType]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListAccessProfilesInputTypeDef(TypedDict):
    spaceId: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListDomainAccessGrantsForOrganizationInputTypeDef(TypedDict):
    domainId: NotRequired[str]
    principalId: NotRequired[str]
    principalType: NotRequired[OrganizationGrantPrincipalTypeType]
    permission: NotRequired[Literal["ADMIN"]]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListDomainsInputTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListExperimentRunsInputTypeDef(TypedDict):
    experimentId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListIntegrationsInputTypeDef(TypedDict):
    integrationType: NotRequired[IntegrationTypeType]
    status: NotRequired[IntegrationStatusType]
    name: NotRequired[str]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListLookupsRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class LookupSummaryTypeDef(TypedDict):
    name: str
    arn: str
    columns: list[str]
    rowCount: int
    sizeBytes: int
    createdAt: datetime
    updatedAt: datetime
    description: NotRequired[str]


class ListOmniDashboardsInputTypeDef(TypedDict):
    spaceId: str
    namePrefix: NotRequired[str]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class OmniDashboardSummaryTypeDef(TypedDict):
    dashboardId: str
    arn: str
    name: str
    createdBy: str
    createdAt: datetime
    updatedAt: datetime
    description: NotRequired[str]
    tags: NotRequired[dict[str, str]]


class SloFilterCriteriaTypeDef(TypedDict):
    namePrefix: NotRequired[str]
    names: NotRequired[Sequence[str]]
    ids: NotRequired[Sequence[str]]
    stateValue: NotRequired[Sequence[SloStateType]]


class ListSpacesForOrganizationInputTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class SpaceSummaryTypeDef(TypedDict):
    spaceId: str
    name: str
    spaceArn: str
    region: str
    ownerAccountId: str
    status: SpaceStatusType
    createdAt: datetime
    updatedAt: datetime
    domainArn: NotRequired[str]
    statusReason: NotRequired[str]


class ListSpacesInputTypeDef(TypedDict):
    domainId: NotRequired[str]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListTelemetryQuerySessionsRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class SessionSummaryTypeDef(TypedDict):
    sessionId: str
    createdAt: NotRequired[datetime]
    lastActivityAt: NotRequired[datetime]
    sessionName: NotRequired[str]


ListViewsRequestTypeDef = TypedDict(
    "ListViewsRequestTypeDef",
    {
        "type": NotRequired[ViewTypeType],
        "maxResults": NotRequired[int],
        "nextToken": NotRequired[str],
    },
)
ViewSummaryTypeDef = TypedDict(
    "ViewSummaryTypeDef",
    {
        "name": str,
        "type": ViewTypeType,
        "createdAt": datetime,
        "updatedAt": datetime,
        "description": NotRequired[str],
    },
)


class LogMetadataTypeDef(TypedDict):
    attributes: NotRequired[dict[str, str]]


class NodeSemanticsTypeDef(TypedDict):
    purpose: NotRequired[str]
    language: NotRequired[str]
    framework: NotRequired[str]
    kind: NotRequired[str]
    repository: NotRequired[str]


class ProfileMetadataTypeDef(TypedDict):
    attributes: NotRequired[dict[str, str]]


class TraceMetadataTypeDef(TypedDict):
    attributes: NotRequired[dict[str, str]]


class MetricCountDropTypeDef(TypedDict):
    zeroCount: NotRequired[int]
    tailProbability: NotRequired[float]


class MetricSignalLossTypeDef(TypedDict):
    lastReportedAt: NotRequired[datetime]
    missingMinutes: NotRequired[int]
    lastValue: NotRequired[float]


class MetricSignalOnsetTypeDef(TypedDict):
    firstValue: NotRequired[float]
    absentMinutes: NotRequired[int]


class MetricSemanticsTypeDef(TypedDict):
    description: NotRequired[str]
    unit: NotRequired[str]


class NoDataTypeDef(TypedDict):
    treatAs: AlertStateType


class NodePropertiesTypeDef(TypedDict):
    region: NotRequired[str]
    cloudProvider: NotRequired[str]
    sourceAccountId: NotRequired[str]
    namespace: NotRequired[str]
    category: NotRequired[NodeCategoryType]
    stage: NotRequired[str]


NotificationTargetOutputTypeDef = TypedDict(
    "NotificationTargetOutputTypeDef",
    {
        "type": NotificationTargetTypeType,
        "arn": str,
        "metadata": NotRequired[dict[str, str]],
    },
)


class NotificationTriggerOutputTypeDef(TypedDict):
    stateValues: NotRequired[list[AlertStateType]]


NotificationTargetTypeDef = TypedDict(
    "NotificationTargetTypeDef",
    {
        "type": NotificationTargetTypeType,
        "arn": str,
        "metadata": NotRequired[Mapping[str, str]],
    },
)


class NotificationTriggerTypeDef(TypedDict):
    stateValues: NotRequired[Sequence[AlertStateType]]


class ObservationNodeTypeDef(TypedDict):
    name: str
    nodeType: NodeTypeType
    accountId: str
    region: str
    cloudProvider: str
    sourceAccountId: NotRequired[str]
    nodeId: NotRequired[str]


class PartialResultsTypeDef(TypedDict):
    partialResultsDetected: NotRequired[bool]


class PrincipalSearchResultTypeDef(TypedDict):
    principalId: str
    principalType: PrincipalTypeType
    displayName: str
    userName: NotRequired[str]
    description: NotRequired[str]


RowScopeOutputTypeDef = TypedDict(
    "RowScopeOutputTypeDef",
    {
        "field": str,
        "operator": Literal["IN"],
        "values": list[str],
    },
)
RowScopeTypeDef = TypedDict(
    "RowScopeTypeDef",
    {
        "field": str,
        "operator": Literal["IN"],
        "values": Sequence[str],
    },
)


class RuleThresholdTypeDef(TypedDict):
    minScore: NotRequired[float]
    maxScore: NotRequired[float]
    passLabels: NotRequired[Sequence[str]]


class TraceMetricStatsTypeDef(TypedDict):
    name: TraceMetricNameType
    version: int
    count: int
    mean: NotRequired[float]
    p50: NotRequired[float]
    p90: NotRequired[float]


class SearchPrincipalsInputTypeDef(TypedDict):
    domainId: str
    searchQuery: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class SliPeriodConditionTypeDef(TypedDict):
    comparator: ComparatorType
    threshold: float


class SloBurnRateConditionTypeDef(TypedDict):
    windowMinutes: int
    shortWindowMinutes: NotRequired[int]
    warningThreshold: NotRequired[float]
    criticalThreshold: NotRequired[float]


class SloErrorBudgetConditionTypeDef(TypedDict):
    warningThreshold: NotRequired[float]
    criticalThreshold: NotRequired[float]


class SloCalendarWindowTypeDef(TypedDict):
    unit: SloCalendarUnitType
    weekStartDay: NotRequired[SloWeekDayType]
    timeZone: NotRequired[str]


class SloErrorBudgetTypeDef(TypedDict):
    unit: SloBudgetUnitType
    total: NotRequired[float]
    consumed: NotRequired[float]


class SloReportBurnRateTypeDef(TypedDict):
    windowMinutes: int
    value: NotRequired[float]
    estimatedExhaustionTime: NotRequired[datetime]


class SloReportStateTypeDef(TypedDict):
    value: SloStateType
    noDataReason: NotRequired[str]
    transitionedAt: NotRequired[datetime]


class SloRollingWindowTypeDef(TypedDict):
    days: int


class StartTelemetryQueryRequestTypeDef(TypedDict):
    queryString: str
    sessionId: str


class StartTelemetryQuerySessionRequestTypeDef(TypedDict):
    sessionName: NotRequired[str]


class StopExperimentRunInputTypeDef(TypedDict):
    experimentId: str
    runId: str
    detail: NotRequired[str]


class StopTelemetryQueryRequestTypeDef(TypedDict):
    queryId: str


class StopTelemetryQuerySessionRequestTypeDef(TypedDict):
    sessionId: str


class SubmitFeedbackInputTypeDef(TypedDict):
    text: str


class TraceAttributeValueTypeDef(TypedDict):
    value: str
    cases: int


class UpdateAccessProfileInputTypeDef(TypedDict):
    spaceId: str
    profileId: str
    name: NotRequired[str]
    description: NotRequired[str]


class UpdateLookupRequestTypeDef(TypedDict):
    identifier: str
    description: NotRequired[str]
    body: NotRequired[str]
    queryId: NotRequired[str]
    kmsKeyArn: NotRequired[str]


class UpdateOmniDashboardInputTypeDef(TypedDict):
    spaceId: str
    dashboardId: str
    body: NotRequired[str]
    name: NotRequired[str]
    description: NotRequired[str]


class UpdateViewRequestTypeDef(TypedDict):
    name: str
    definition: NotRequired[str]
    description: NotRequired[str]


class AccessGrantPrincipalOutputTypeDef(TypedDict):
    principalType: AccessGrantPrincipalTypeType
    principalId: NotRequired[str]
    principalAttributes: NotRequired[list[AccessGrantPrincipalAttributeTypeDef]]


class AccessGrantPrincipalTypeDef(TypedDict):
    principalType: AccessGrantPrincipalTypeType
    principalId: NotRequired[str]
    principalAttributes: NotRequired[Sequence[AccessGrantPrincipalAttributeTypeDef]]


class OrganizationAccessGrantPrincipalOutputTypeDef(TypedDict):
    principalType: OrganizationGrantPrincipalTypeType
    principalId: NotRequired[str]
    principalAttributes: NotRequired[list[AccessGrantPrincipalAttributeTypeDef]]


class OrganizationAccessGrantPrincipalTypeDef(TypedDict):
    principalType: OrganizationGrantPrincipalTypeType
    principalId: NotRequired[str]
    principalAttributes: NotRequired[Sequence[AccessGrantPrincipalAttributeTypeDef]]


class ListAlertsInputTypeDef(TypedDict):
    spaceId: str
    filterCriteria: NotRequired[AlertFilterCriteriaTypeDef]
    sortBy: NotRequired[AlertSortFieldType]
    sortOrder: NotRequired[AlertSortOrderType]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class SliEventsTypeDef(TypedDict):
    total: AlertRuleQueryTypeDef
    bad: NotRequired[AlertRuleQueryTypeDef]
    good: NotRequired[AlertRuleQueryTypeDef]


class AlertStateInfoTypeDef(TypedDict):
    value: AlertStateType
    transitionedAt: NotRequired[datetime]
    contributorSummary: NotRequired[ContributorSummaryTypeDef]
    data: NotRequired[AlertStateDataTypeDef]


class BatchGetOmniSloReportInputTypeDef(TypedDict):
    spaceId: str
    sloIds: Sequence[str]
    burnRate: NotRequired[SloReportBurnRateInputTypeDef]


class CreateAccessProfileOutputTypeDef(TypedDict):
    accessProfile: AccessProfileTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateLookupResponseTypeDef(TypedDict):
    arn: str
    createdAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class CreateOneTimeDeepLinkCodeOutputTypeDef(TypedDict):
    code: str
    deepLinkUrl: str
    expiresAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


CreateViewResponseTypeDef = TypedDict(
    "CreateViewResponseTypeDef",
    {
        "name": str,
        "type": ViewTypeType,
        "description": str,
        "definition": str,
        "createdAt": datetime,
        "updatedAt": datetime,
        "arn": str,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class GetAccessProfileOutputTypeDef(TypedDict):
    accessProfile: AccessProfileTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetLookupDataResponseTypeDef(TypedDict):
    rows: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetLookupResponseTypeDef(TypedDict):
    name: str
    arn: str
    description: str
    columns: list[str]
    rowCount: int
    sizeBytes: int
    kmsKeyArn: str
    createdAt: datetime
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetSpaceCredentialsForOrganizationOutputTypeDef(TypedDict):
    credentials: AwsCredentialsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetSpaceDataAccessOutputTypeDef(TypedDict):
    credentials: AwsCredentialsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


GetViewResponseTypeDef = TypedDict(
    "GetViewResponseTypeDef",
    {
        "name": str,
        "type": ViewTypeType,
        "description": str,
        "definition": str,
        "createdAt": datetime,
        "updatedAt": datetime,
        "arn": str,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class ListAccessProfilesOutputTypeDef(TypedDict):
    items: list[AccessProfileSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class StartTelemetryQueryResponseTypeDef(TypedDict):
    queryId: str
    sessionId: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartTelemetryQuerySessionResponseTypeDef(TypedDict):
    sessionId: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateAccessProfileOutputTypeDef(TypedDict):
    accessProfile: AccessProfileTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateLookupResponseTypeDef(TypedDict):
    arn: str
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


UpdateViewResponseTypeDef = TypedDict(
    "UpdateViewResponseTypeDef",
    {
        "name": str,
        "type": ViewTypeType,
        "description": str,
        "definition": str,
        "createdAt": datetime,
        "updatedAt": datetime,
        "arn": str,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class CaseEvaluatorResultTypeDef(TypedDict):
    evaluatorId: str
    score: NotRequired[float]
    label: NotRequired[str]
    explanation: NotRequired[str]
    explanationTruncated: NotRequired[bool]
    error: NotRequired[ScoringErrorTypeDef]


class PutExperimentRunResultsOutputTypeDef(TypedDict):
    experimentId: str
    runId: str
    caseWrites: list[CaseWriteResultTypeDef]
    runCreated: bool
    ResponseMetadata: ResponseMetadataTypeDef


GateBoundTypeDef = TypedDict(
    "GateBoundTypeDef",
    {
        "min": NotRequired[float],
        "max": NotRequired[float],
        "vsControl": NotRequired[ControlBoundTypeDef],
    },
)


class CreateIntegrationOutputTypeDef(TypedDict):
    integration: IntegrationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetIntegrationOutputTypeDef(TypedDict):
    integration: IntegrationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListIntegrationsOutputTypeDef(TypedDict):
    items: list[IntegrationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class UpdateIntegrationOutputTypeDef(TypedDict):
    integration: IntegrationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateOmniDashboardOutputTypeDef(TypedDict):
    omniDashboard: OmniDashboardTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetOmniDashboardOutputTypeDef(TypedDict):
    omniDashboard: OmniDashboardTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateOmniDashboardOutputTypeDef(TypedDict):
    omniDashboard: OmniDashboardTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateProvisioningRolesForOrganizationInputTypeDef(TypedDict):
    domainId: str
    targetAccountId: str
    spaceDataAccessRoleConfiguration: NotRequired[SpaceDataAccessRoleConfigurationTypeDef]
    agentCoreEvaluationRoleConfiguration: NotRequired[Mapping[str, Any]]
    clientToken: NotRequired[str]


class CreateProvisioningRolesForOrganizationOutputTypeDef(TypedDict):
    provisioningRole: ProvisioningRoleTypeDef
    spaceDataAccessRole: SpaceDataAccessRoleTypeDef
    datasetIntegrationRole: DatasetIntegrationRoleTypeDef
    agentCoreEvaluationRole: AgentCoreEvaluationRoleTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateSpaceInputTypeDef(TypedDict):
    name: str
    domainId: str
    dataAccessRoleArn: str
    identityCenterConfiguration: NotRequired[SpaceIdentityCenterConfigurationTypeDef]
    agentCoreEvaluationRoleArn: NotRequired[str]
    encryptionConfiguration: NotRequired[EncryptionConfigurationTypeDef]
    tags: NotRequired[Mapping[str, str]]
    clientToken: NotRequired[str]


class SpaceTypeDef(TypedDict):
    spaceId: str
    name: str
    spaceArn: str
    region: str
    ownerAccountId: str
    dataAccessRoleArn: str
    createdAt: datetime
    updatedAt: datetime
    status: SpaceStatusType
    domainArn: NotRequired[str]
    identityCenterConfiguration: NotRequired[SpaceIdentityCenterConfigurationTypeDef]
    agentCoreEvaluationRoleArn: NotRequired[str]
    statusReason: NotRequired[str]
    encryptionConfiguration: NotRequired[EncryptionConfigurationTypeDef]


class UpdateSpaceInputTypeDef(TypedDict):
    spaceId: str
    identityCenterConfiguration: NotRequired[SpaceIdentityCenterConfigurationTypeDef]
    name: NotRequired[str]
    agentCoreEvaluationRoleArn: NotRequired[str]
    encryptionConfiguration: NotRequired[EncryptionConfigurationTypeDef]


class GetSpaceDataAccessInputTypeDef(TypedDict):
    spaceId: str
    targetScopes: Sequence[DataAccessTargetTypeDef]
    durationSeconds: NotRequired[int]
    auditContext: NotRequired[Mapping[str, str]]


class ExperimentConfigOutputTypeDef(TypedDict):
    dataset: NotRequired[DatasetExperimentConfigOutputTypeDef]


class ExperimentConfigTypeDef(TypedDict):
    dataset: NotRequired[DatasetExperimentConfigTypeDef]


class DeleteIntegrationInputTypeDef(TypedDict):
    identifier: IntegrationIdentifierTypeDef


class GetIntegrationInputTypeDef(TypedDict):
    identifier: IntegrationIdentifierTypeDef


class ListDomainsOutputTypeDef(TypedDict):
    items: list[DomainSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


EdgeFiltersTypeDef = TypedDict(
    "EdgeFiltersTypeDef",
    {
        "edgeId": NotRequired[str],
        "from": NotRequired[str],
        "to": NotRequired[str],
        "edgeType": NotRequired[EdgeTypeType],
        "operations": NotRequired[Sequence[str]],
        "telemetryAttributes": NotRequired[Sequence[KeyFilterTypeDef]],
        "sources": NotRequired[Sequence[SourceType]],
    },
)


class NodeFiltersTypeDef(TypedDict):
    nodeId: NotRequired[str]
    nodeType: NotRequired[NodeTypeType]
    name: NotRequired[str]
    tags: NotRequired[Sequence[KeyFilterTypeDef]]
    telemetryAttributes: NotRequired[Sequence[KeyFilterTypeDef]]
    region: NotRequired[Sequence[str]]
    cloudProvider: NotRequired[Sequence[str]]
    sourceAccountId: NotRequired[Sequence[str]]
    namespace: NotRequired[Sequence[str]]
    category: NotRequired[Sequence[NodeCategoryType]]
    stage: NotRequired[Sequence[str]]
    sources: NotRequired[Sequence[SourceType]]


class EdgePropertiesTypeDef(TypedDict):
    protocol: NotRequired[str]
    sourcePort: NotRequired[str]
    destinationPort: NotRequired[str]
    blocked: NotRequired[bool]
    errorCode: NotRequired[str]
    httpStatusCode: NotRequired[str]
    httpMethod: NotRequired[str]
    serviceInitiated: NotRequired[bool]
    trafficStats: NotRequired[EdgeTrafficStatsTypeDef]


class EvaluatorCriterionOutputTypeDef(TypedDict):
    evaluatorId: str
    threshold: RuleThresholdOutputTypeDef


class RunMetricOutputTypeDef(TypedDict):
    passRate: NotRequired[dict[str, Any]]
    notScoredRate: NotRequired[dict[str, Any]]
    evaluatorAverage: NotRequired[EvaluatorRefTypeDef]
    regressedCases: NotRequired[dict[str, Any]]
    fixedCases: NotRequired[dict[str, Any]]
    regressedScores: NotRequired[dict[str, Any]]
    unpairedCaseRate: NotRequired[dict[str, Any]]


class RunMetricTypeDef(TypedDict):
    passRate: NotRequired[Mapping[str, Any]]
    notScoredRate: NotRequired[Mapping[str, Any]]
    evaluatorAverage: NotRequired[EvaluatorRefTypeDef]
    regressedCases: NotRequired[Mapping[str, Any]]
    fixedCases: NotRequired[Mapping[str, Any]]
    regressedScores: NotRequired[Mapping[str, Any]]
    unpairedCaseRate: NotRequired[Mapping[str, Any]]


class ListTelemetryFieldsResponsePaginatorTypeDef(TypedDict):
    fields: list[FieldPaginatorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListTelemetryFieldsResponseTypeDef(TypedDict):
    fields: list[FieldTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class GetTelemetryQueryResultsRequestPaginateTypeDef(TypedDict):
    queryId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAccessGrantsInputPaginateTypeDef(TypedDict):
    domainId: NotRequired[str]
    spaceId: NotRequired[str]
    principalId: NotRequired[str]
    principalType: NotRequired[AccessGrantPrincipalTypeType]
    permission: NotRequired[AccessGrantPermissionType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAccessProfilesInputPaginateTypeDef(TypedDict):
    spaceId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAlertsInputPaginateTypeDef(TypedDict):
    spaceId: str
    filterCriteria: NotRequired[AlertFilterCriteriaTypeDef]
    sortBy: NotRequired[AlertSortFieldType]
    sortOrder: NotRequired[AlertSortOrderType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDomainAccessGrantsForOrganizationInputPaginateTypeDef(TypedDict):
    domainId: NotRequired[str]
    principalId: NotRequired[str]
    principalType: NotRequired[OrganizationGrantPrincipalTypeType]
    permission: NotRequired[Literal["ADMIN"]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDomainsInputPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListExperimentRunsInputPaginateTypeDef(TypedDict):
    experimentId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListIntegrationsInputPaginateTypeDef(TypedDict):
    integrationType: NotRequired[IntegrationTypeType]
    status: NotRequired[IntegrationStatusType]
    name: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListLookupsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListOmniDashboardsInputPaginateTypeDef(TypedDict):
    spaceId: str
    namePrefix: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSpacesForOrganizationInputPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListSpacesInputPaginateTypeDef(TypedDict):
    domainId: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTelemetryQuerySessionsRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


ListViewsRequestPaginateTypeDef = TypedDict(
    "ListViewsRequestPaginateTypeDef",
    {
        "type": NotRequired[ViewTypeType],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)


class SearchPrincipalsInputPaginateTypeDef(TypedDict):
    domainId: str
    searchQuery: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class IntelligenceTimeRangeTypeDef(TypedDict):
    start: NotRequired[TimestampTypeDef]
    end: NotRequired[TimestampTypeDef]


class ListExperimentsInputPaginateTypeDef(TypedDict):
    experimentType: NotRequired[Literal["DATASET"]]
    targetServiceName: NotRequired[str]
    createdAfter: NotRequired[TimestampTypeDef]
    createdBefore: NotRequired[TimestampTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListExperimentsInputTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    experimentType: NotRequired[Literal["DATASET"]]
    targetServiceName: NotRequired[str]
    createdAfter: NotRequired[TimestampTypeDef]
    createdBefore: NotRequired[TimestampTypeDef]


class ListTelemetryFieldsRequestPaginateTypeDef(TypedDict):
    dataSetName: str
    telemetryType: NotRequired[TelemetryTypeType]
    startTime: NotRequired[TimestampTypeDef]
    endTime: NotRequired[TimestampTypeDef]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTelemetryFieldsRequestTypeDef(TypedDict):
    dataSetName: str
    telemetryType: NotRequired[TelemetryTypeType]
    startTime: NotRequired[TimestampTypeDef]
    endTime: NotRequired[TimestampTypeDef]
    nextToken: NotRequired[str]


class GetSpaceCredentialsForOrganizationInputTypeDef(TypedDict):
    context: SpaceCredentialRequestContextTypeDef
    credentialType: OrganizationCredentialTypeType


class TargetDefinitionOutputTypeDef(TypedDict):
    agentCoreRuntime: NotRequired[AgentCoreRuntimeDefinitionTypeDef]
    httpsEndpoint: NotRequired[HttpsEndpointDefinitionTypeDef]
    custom: NotRequired[dict[str, Any]]


class TargetDefinitionTypeDef(TypedDict):
    agentCoreRuntime: NotRequired[AgentCoreRuntimeDefinitionTypeDef]
    httpsEndpoint: NotRequired[HttpsEndpointDefinitionTypeDef]
    custom: NotRequired[Mapping[str, Any]]


class TargetConfigTypeDef(TypedDict):
    agentCoreRuntime: NotRequired[AgentCoreRuntimeTargetTypeDef]
    httpsEndpoint: NotRequired[HttpsEndpointTargetTypeDef]
    custom: NotRequired[CustomTargetTypeDef]


class IdentityCenterConfigurationTypeDef(TypedDict):
    identityCenterInstanceArn: NotRequired[str]
    crossRegionConfiguration: NotRequired[IdentityCenterCrossRegionConfigurationTypeDef]


class IntegrationCredentialTypeDef(TypedDict):
    oauthCodeCredential: NotRequired[OAuthCodeCredentialTypeDef]
    oauthClientCredential: NotRequired[OAuthClientCredentialTypeDef]
    apiKeyCredential: NotRequired[ApiKeyCredentialTypeDef]


IntelligenceNotificationFilterUnionTypeDef = Union[
    IntelligenceNotificationFilterTypeDef, IntelligenceNotificationFilterOutputTypeDef
]
IntelligenceNotificationTargetEntryOutputTypeDef = TypedDict(
    "IntelligenceNotificationTargetEntryOutputTypeDef",
    {
        "target": IntelligenceNotificationTargetOutputTypeDef,
        "targetId": NotRequired[str],
        "filter": NotRequired[IntelligenceNotificationFilterOutputTypeDef],
    },
)
IntelligenceNotificationTargetUnionTypeDef = Union[
    IntelligenceNotificationTargetTypeDef, IntelligenceNotificationTargetOutputTypeDef
]


class ListLookupsResponseTypeDef(TypedDict):
    items: list[LookupSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListOmniDashboardsOutputTypeDef(TypedDict):
    items: list[OmniDashboardSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListOmniSlosInputPaginateTypeDef(TypedDict):
    spaceId: str
    filterCriteria: NotRequired[SloFilterCriteriaTypeDef]
    sortBy: NotRequired[SloSortFieldType]
    sortOrder: NotRequired[SloSortOrderType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListOmniSlosInputTypeDef(TypedDict):
    spaceId: str
    filterCriteria: NotRequired[SloFilterCriteriaTypeDef]
    sortBy: NotRequired[SloSortFieldType]
    sortOrder: NotRequired[SloSortOrderType]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ListSpacesForOrganizationOutputTypeDef(TypedDict):
    items: list[SpaceSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListSpacesOutputTypeDef(TypedDict):
    items: list[SpaceSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListTelemetryQuerySessionsResponseTypeDef(TypedDict):
    sessions: list[SessionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListViewsResponseTypeDef(TypedDict):
    items: list[ViewSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class MetricEvidenceDetailsTypeDef(TypedDict):
    signalLoss: NotRequired[MetricSignalLossTypeDef]
    signalOnset: NotRequired[MetricSignalOnsetTypeDef]
    countDrop: NotRequired[MetricCountDropTypeDef]


class MetricMetadataTypeDef(TypedDict):
    name: NotRequired[str]
    preferredStat: NotRequired[str]
    metricType: NotRequired[str]
    attributes: NotRequired[dict[str, str]]
    semantics: NotRequired[MetricSemanticsTypeDef]
    aggregationTemporality: NotRequired[MetricAggregationTemporalityType]
    monotonicity: NotRequired[MetricMonotonicityType]
    operations: NotRequired[list[str]]


class TelemetryRuleTypeDef(TypedDict):
    query: NotRequired[AlertRuleQueryTypeDef]
    condition: NotRequired[AlertConditionTypeDef]
    evaluation: NotRequired[AlertEvaluationTypeDef]
    noData: NotRequired[NoDataTypeDef]


class NotificationRuleOutputTypeDef(TypedDict):
    trigger: NotificationTriggerOutputTypeDef
    target: NotificationTargetOutputTypeDef


NotificationTargetUnionTypeDef = Union[NotificationTargetTypeDef, NotificationTargetOutputTypeDef]
NotificationTriggerUnionTypeDef = Union[
    NotificationTriggerTypeDef, NotificationTriggerOutputTypeDef
]
RelatedChangeTypeDef = TypedDict(
    "RelatedChangeTypeDef",
    {
        "changeId": str,
        "changedAt": datetime,
        "type": RelatedChangeTypeType,
        "source": str,
        "summary": str,
        "node": ObservationNodeTypeDef,
    },
)


class QueryStatisticsTypeDef(TypedDict):
    bytesScanned: NotRequired[float]
    percentComplete: NotRequired[int]
    recordsScanned: NotRequired[int]
    recordsMatched: NotRequired[int]
    partialResults: NotRequired[PartialResultsTypeDef]


class SearchPrincipalsOutputTypeDef(TypedDict):
    results: list[PrincipalSearchResultTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ResourceScopeOutputTypeDef(TypedDict):
    resourceType: str
    resourceArns: NotRequired[list[str]]
    tags: NotRequired[dict[str, str]]
    signalTypes: NotRequired[list[SignalTypeType]]
    rowScopeGroups: NotRequired[list[list[RowScopeOutputTypeDef]]]


RowScopeUnionTypeDef = Union[RowScopeTypeDef, RowScopeOutputTypeDef]
RuleThresholdUnionTypeDef = Union[RuleThresholdTypeDef, RuleThresholdOutputTypeDef]


class SliPeriodsTypeDef(TypedDict):
    query: AlertRuleQueryTypeDef
    periodMinutes: NotRequired[int]
    good: NotRequired[SliPeriodConditionTypeDef]
    bad: NotRequired[SliPeriodConditionTypeDef]


class SloAlertConditionTypeDef(TypedDict):
    burnRate: NotRequired[SloBurnRateConditionTypeDef]
    errorBudget: NotRequired[SloErrorBudgetConditionTypeDef]


class SloStateTransitionMeasurementTypeDef(TypedDict):
    attainment: NotRequired[float]
    errorBudgetConsumedRatio: NotRequired[float]
    errorBudget: NotRequired[SloErrorBudgetTypeDef]


class SloReportTypeDef(TypedDict):
    sloId: str
    state: SloReportStateTypeDef
    measuredAt: datetime
    attainment: NotRequired[float]
    errorBudgetConsumedRatio: NotRequired[float]
    burnRate: NotRequired[SloReportBurnRateTypeDef]


class SloTimeWindowTypeDef(TypedDict):
    rolling: NotRequired[SloRollingWindowTypeDef]
    calendar: NotRequired[SloCalendarWindowTypeDef]


class TraceAttributeStatsTypeDef(TypedDict):
    name: TraceAttributeNameType
    version: int
    distinct: int
    valuesHash: str
    values: list[TraceAttributeValueTypeDef]


class AccessGrantSummaryTypeDef(TypedDict):
    grantId: str
    grantArn: str
    domainId: str
    principal: AccessGrantPrincipalOutputTypeDef
    permission: AccessGrantPermissionType
    grantType: AccessGrantTypeType
    spaceId: str
    name: NotRequired[str]


AccessGrantPrincipalUnionTypeDef = Union[
    AccessGrantPrincipalTypeDef, AccessGrantPrincipalOutputTypeDef
]


class OrganizationAccessGrantSummaryTypeDef(TypedDict):
    grantId: str
    grantArn: str
    domainId: str
    principal: OrganizationAccessGrantPrincipalOutputTypeDef
    permission: Literal["ADMIN"]
    grantType: AccessGrantTypeType
    createdAt: datetime
    updatedAt: datetime
    name: NotRequired[str]


class OrganizationAccessGrantTypeDef(TypedDict):
    grantId: str
    grantArn: str
    domainId: str
    principal: OrganizationAccessGrantPrincipalOutputTypeDef
    permission: Literal["ADMIN"]
    grantType: AccessGrantTypeType
    createdBy: str
    createdAt: datetime
    updatedAt: datetime
    name: NotRequired[str]


OrganizationAccessGrantPrincipalUnionTypeDef = Union[
    OrganizationAccessGrantPrincipalTypeDef, OrganizationAccessGrantPrincipalOutputTypeDef
]


class AlertSummaryTypeDef(TypedDict):
    name: str
    state: AlertStateInfoTypeDef
    createdAt: datetime
    updatedAt: datetime
    alertArn: str
    alertId: NotRequired[str]
    spaceId: NotRequired[str]
    sloId: NotRequired[str]
    profileId: NotRequired[str]
    notificationStatus: NotRequired[NotificationStatusType]


class ExperimentCaseResultTypeDef(TypedDict):
    caseId: str
    executionStatus: CaseExecutionStatusType
    sessionId: NotRequired[str]
    statusReason: NotRequired[CaseStatusReasonType]
    turns: NotRequired[Sequence[CaseTurnTypeDef]]
    evaluators: NotRequired[Sequence[CaseEvaluatorResultTypeDef]]


class CreateSpaceOutputTypeDef(TypedDict):
    space: SpaceTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetSpaceOutputTypeDef(TypedDict):
    space: SpaceTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateSpaceOutputTypeDef(TypedDict):
    space: SpaceTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


ExperimentConfigUnionTypeDef = Union[ExperimentConfigTypeDef, ExperimentConfigOutputTypeDef]


class GetContextGraphInputPaginateTypeDef(TypedDict):
    startTime: TimestampTypeDef
    endTime: TimestampTypeDef
    nodeFilters: NotRequired[NodeFiltersTypeDef]
    edgeFilters: NotRequired[EdgeFiltersTypeDef]
    depth: NotRequired[int]
    maxEdgesPerNode: NotRequired[int]
    includeMetadata: NotRequired[bool]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetContextGraphInputTypeDef(TypedDict):
    startTime: TimestampTypeDef
    endTime: TimestampTypeDef
    nodeFilters: NotRequired[NodeFiltersTypeDef]
    edgeFilters: NotRequired[EdgeFiltersTypeDef]
    depth: NotRequired[int]
    maxResults: NotRequired[int]
    maxEdgesPerNode: NotRequired[int]
    includeMetadata: NotRequired[bool]
    nextToken: NotRequired[str]


class CaseCriterionOutputTypeDef(TypedDict):
    evaluator: NotRequired[EvaluatorCriterionOutputTypeDef]


class RunGateOutputTypeDef(TypedDict):
    metric: RunMetricOutputTypeDef
    bound: NotRequired[GateBoundTypeDef]


class VerdictCheckTypeDef(TypedDict):
    metric: RunMetricOutputTypeDef
    passed: bool
    decisive: bool
    bound: NotRequired[GateBoundTypeDef]
    observed: NotRequired[float]
    controlObserved: NotRequired[float]
    delta: NotRequired[float]
    observedByEvaluator: NotRequired[list[EvaluatorCountTypeDef]]


RunMetricUnionTypeDef = Union[RunMetricTypeDef, RunMetricOutputTypeDef]


class ListAnomaliesInputPaginateTypeDef(TypedDict):
    timeRange: NotRequired[IntelligenceTimeRangeTypeDef]
    services: NotRequired[Sequence[str]]
    signalTypes: NotRequired[Sequence[AnomalySignalTypeType]]
    severity: NotRequired[SeverityType]
    sourceAccountId: NotRequired[Sequence[str]]
    anomalyIds: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAnomaliesInputTypeDef(TypedDict):
    timeRange: NotRequired[IntelligenceTimeRangeTypeDef]
    services: NotRequired[Sequence[str]]
    signalTypes: NotRequired[Sequence[AnomalySignalTypeType]]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    severity: NotRequired[SeverityType]
    sourceAccountId: NotRequired[Sequence[str]]
    anomalyIds: NotRequired[Sequence[str]]


class ObservationFiltersTypeDef(TypedDict):
    status: NotRequired[Sequence[ObservationStatusType]]
    severity: NotRequired[Sequence[ObservationSeverityType]]
    services: NotRequired[Sequence[str]]
    timeRange: NotRequired[IntelligenceTimeRangeTypeDef]


class ExperimentTargetOutputTypeDef(TypedDict):
    serviceName: str
    environment: str
    definition: TargetDefinitionOutputTypeDef
    name: NotRequired[str]


class ExperimentTargetTypeDef(TypedDict):
    serviceName: str
    environment: str
    definition: TargetDefinitionTypeDef
    name: NotRequired[str]


class ControlSourceTypeDef(TypedDict):
    target: NotRequired[TargetConfigTypeDef]
    runId: NotRequired[str]
    latestPassed: NotRequired[LatestPassedFilterTypeDef]


class IdentityProviderConfigurationTypeDef(TypedDict):
    identityCenterConfiguration: NotRequired[IdentityCenterConfigurationTypeDef]


class CreateIntegrationInputTypeDef(TypedDict):
    integrationType: IntegrationTypeType
    name: str
    credential: NotRequired[IntegrationCredentialTypeDef]
    integrationAttributes: NotRequired[Mapping[str, str]]
    roleArn: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]
    clientToken: NotRequired[str]


class UpdateIntegrationInputTypeDef(TypedDict):
    identifier: IntegrationIdentifierTypeDef
    credential: NotRequired[IntegrationCredentialTypeDef]
    integrationAttributes: NotRequired[Mapping[str, str]]
    roleArn: NotRequired[str]


class GetIntelligenceConfigurationOutputTypeDef(TypedDict):
    accountId: str
    intelligenceEnabled: bool
    kmsKeyArn: str
    updatedAt: datetime
    createdAt: datetime
    notificationTargets: list[IntelligenceNotificationTargetEntryOutputTypeDef]
    autoInvestigations: list[AutoInvestigationEntryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class PutIntelligenceConfigurationOutputTypeDef(TypedDict):
    accountId: str
    intelligenceEnabled: bool
    kmsKeyArn: str
    updatedAt: datetime
    createdAt: datetime
    notificationTargets: list[IntelligenceNotificationTargetEntryOutputTypeDef]
    autoInvestigations: list[AutoInvestigationEntryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


IntelligenceNotificationTargetEntryTypeDef = TypedDict(
    "IntelligenceNotificationTargetEntryTypeDef",
    {
        "target": IntelligenceNotificationTargetUnionTypeDef,
        "targetId": NotRequired[str],
        "filter": NotRequired[IntelligenceNotificationFilterUnionTypeDef],
    },
)


class EvidenceDetailsTypeDef(TypedDict):
    log: NotRequired[LogEvidenceDetailsTypeDef]
    metric: NotRequired[MetricEvidenceDetailsTypeDef]
    trace: NotRequired[TraceEvidenceDetailsTypeDef]


class MetadataTypeDef(TypedDict):
    metrics: NotRequired[list[MetricMetadataTypeDef]]
    semantics: NotRequired[NodeSemanticsTypeDef]
    logs: NotRequired[list[LogMetadataTypeDef]]
    traces: NotRequired[list[TraceMetadataTypeDef]]
    profiles: NotRequired[list[ProfileMetadataTypeDef]]


class NotificationRuleTypeDef(TypedDict):
    trigger: NotificationTriggerUnionTypeDef
    target: NotificationTargetUnionTypeDef


class ObservationTypeDef(TypedDict):
    observationId: str
    accountId: str
    title: str
    summary: str
    severity: ObservationSeverityType
    status: ObservationStatusType
    reasoning: str
    anomalies: list[str]
    createdAt: datetime
    updatedAt: datetime
    affectedNodes: NotRequired[list[ObservationNodeTypeDef]]
    relatedChanges: NotRequired[list[RelatedChangeTypeDef]]


class GetTelemetryQueryResultsResponseTypeDef(TypedDict):
    status: QueryStatusType
    rows: list[dict[str, str]]
    statistics: QueryStatisticsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ScopedActionsOutputTypeDef(TypedDict):
    actions: list[str]
    resources: NotRequired[list[ResourceScopeOutputTypeDef]]
    contextConditions: NotRequired[dict[str, list[str]]]


class ResourceScopeTypeDef(TypedDict):
    resourceType: str
    resourceArns: NotRequired[Sequence[str]]
    tags: NotRequired[Mapping[str, str]]
    signalTypes: NotRequired[Sequence[SignalTypeType]]
    rowScopeGroups: NotRequired[Sequence[Sequence[RowScopeUnionTypeDef]]]


class EvaluatorCriterionTypeDef(TypedDict):
    evaluatorId: str
    threshold: RuleThresholdUnionTypeDef


class SliTypeDef(TypedDict):
    events: NotRequired[SliEventsTypeDef]
    periods: NotRequired[SliPeriodsTypeDef]


class SloRuleTypeDef(TypedDict):
    sloId: NotRequired[str]
    condition: NotRequired[SloAlertConditionTypeDef]
    evaluation: NotRequired[AlertEvaluationTypeDef]
    noData: NotRequired[NoDataTypeDef]


class SloStateInfoTypeDef(TypedDict):
    value: SloStateType
    noDataReason: NotRequired[str]
    transitionedAt: NotRequired[datetime]
    stateTransitionMeasurement: NotRequired[SloStateTransitionMeasurementTypeDef]


class BatchGetOmniSloReportOutputTypeDef(TypedDict):
    reports: list[SloReportTypeDef]
    errors: list[SloReportErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class SloObjectiveTypeDef(TypedDict):
    target: float
    timeWindow: SloTimeWindowTypeDef
    warningBudgetConsumedRatio: NotRequired[float]


class RunTraceStatsTypeDef(TypedDict):
    status: TraceStatsStatusType
    statusReason: NotRequired[TraceStatsStatusReasonType]
    casesRead: NotRequired[int]
    sampled: NotRequired[bool]
    casesWithSpans: NotRequired[int]
    attributes: NotRequired[list[TraceAttributeStatsTypeDef]]
    metrics: NotRequired[list[TraceMetricStatsTypeDef]]
    computedAt: NotRequired[datetime]


class ListAccessGrantsOutputTypeDef(TypedDict):
    items: list[AccessGrantSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListDomainAccessGrantsForOrganizationOutputTypeDef(TypedDict):
    items: list[OrganizationAccessGrantSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateDomainAccessGrantForOrganizationOutputTypeDef(TypedDict):
    accessGrant: OrganizationAccessGrantTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetDomainAccessGrantForOrganizationOutputTypeDef(TypedDict):
    accessGrant: OrganizationAccessGrantTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateDomainAccessGrantForOrganizationInputTypeDef(TypedDict):
    domainId: str
    name: str
    principal: OrganizationAccessGrantPrincipalUnionTypeDef
    permission: Literal["ADMIN"]
    tags: NotRequired[Mapping[str, str]]
    clientToken: NotRequired[str]


class ListAlertsOutputTypeDef(TypedDict):
    items: list[AlertSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class UpdateExperimentInputTypeDef(TypedDict):
    experimentId: str
    name: NotRequired[str]
    description: NotRequired[str]
    experimentConfig: NotRequired[ExperimentConfigUnionTypeDef]
    baselineRunId: NotRequired[str]


class ExperimentRuleOutputTypeDef(TypedDict):
    source: RuleSourceType
    gates: list[RunGateOutputTypeDef]
    name: NotRequired[str]
    caseCriteria: NotRequired[list[CaseCriterionOutputTypeDef]]
    contentHash: NotRequired[str]


class RunGateTypeDef(TypedDict):
    metric: RunMetricUnionTypeDef
    bound: NotRequired[GateBoundTypeDef]


class ListObservationsInputPaginateTypeDef(TypedDict):
    filters: NotRequired[ObservationFiltersTypeDef]
    observationIds: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListObservationsInputTypeDef(TypedDict):
    filters: NotRequired[ObservationFiltersTypeDef]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    observationIds: NotRequired[Sequence[str]]


ExperimentTargetUnionTypeDef = Union[ExperimentTargetTypeDef, ExperimentTargetOutputTypeDef]


class CreateDomainForOrganizationInputTypeDef(TypedDict):
    name: str
    identityProviders: Sequence[IdentityProviderType]
    domainAccessRoleArn: str
    identityProviderConfiguration: NotRequired[IdentityProviderConfigurationTypeDef]
    tags: NotRequired[Mapping[str, str]]
    clientToken: NotRequired[str]


class CreateDomainInputTypeDef(TypedDict):
    name: str
    identityProviders: Sequence[IdentityProviderType]
    identityProviderConfiguration: NotRequired[IdentityProviderConfigurationTypeDef]
    tags: NotRequired[Mapping[str, str]]
    clientToken: NotRequired[str]


class DomainTypeDef(TypedDict):
    domainId: str
    domainArn: str
    identityProviders: list[IdentityProviderType]
    domainEndpointUrl: str
    region: str
    createdAt: datetime
    updatedAt: datetime
    status: Literal["ACTIVE"]
    name: NotRequired[str]
    identityProviderConfiguration: NotRequired[IdentityProviderConfigurationTypeDef]
    customEndpointUrls: NotRequired[list[str]]
    identityCenterApplicationArn: NotRequired[str]


class OrganizationDomainTypeDef(TypedDict):
    domainId: str
    domainArn: str
    domainEndpointUrl: str
    organizationId: str
    ownerAccountId: str
    identityProviders: list[IdentityProviderType]
    region: str
    status: Literal["ACTIVE"]
    createdAt: datetime
    updatedAt: datetime
    name: NotRequired[str]
    customEndpointUrls: NotRequired[list[str]]
    identityProviderConfiguration: NotRequired[IdentityProviderConfigurationTypeDef]
    identityCenterApplicationArn: NotRequired[str]
    domainAccessRoleArn: NotRequired[str]


class UpdateDomainForOrganizationInputTypeDef(TypedDict):
    domainId: str
    name: NotRequired[str]
    identityProviders: NotRequired[Sequence[IdentityProviderType]]
    identityProviderConfiguration: NotRequired[IdentityProviderConfigurationTypeDef]


class UpdateDomainInputTypeDef(TypedDict):
    domainId: str
    name: NotRequired[str]
    identityProviders: NotRequired[Sequence[IdentityProviderType]]
    identityProviderConfiguration: NotRequired[IdentityProviderConfigurationTypeDef]


IntelligenceNotificationTargetEntryUnionTypeDef = Union[
    IntelligenceNotificationTargetEntryTypeDef, IntelligenceNotificationTargetEntryOutputTypeDef
]


class EvidenceTypeDef(TypedDict):
    startedAt: NotRequired[datetime]
    endedAt: NotRequired[datetime]
    measurement: NotRequired[EvidenceMeasurementTypeDef]
    detector: NotRequired[str]
    source: NotRequired[str]
    sampledFraction: NotRequired[float]
    topContributors: NotRequired[list[TopContributorTypeDef]]
    omittedContributors: NotRequired[int]
    telemetrySamples: NotRequired[list[TelemetrySampleTypeDef]]
    signalDetails: NotRequired[EvidenceDetailsTypeDef]


EdgeTypeDef = TypedDict(
    "EdgeTypeDef",
    {
        "edgeId": NotRequired[str],
        "from": NotRequired[str],
        "to": NotRequired[str],
        "edgeType": NotRequired[EdgeTypeType],
        "operations": NotRequired[list[str]],
        "edgeProperties": NotRequired[EdgePropertiesTypeDef],
        "telemetryAttributes": NotRequired[dict[str, str]],
        "signalTypes": NotRequired[list[SignalType]],
        "sources": NotRequired[list[SourceType]],
        "metadata": NotRequired[MetadataTypeDef],
        "firstObservedAt": NotRequired[datetime],
        "lastObservedAt": NotRequired[datetime],
    },
)
NotificationRuleUnionTypeDef = Union[NotificationRuleTypeDef, NotificationRuleOutputTypeDef]


class ListObservationsOutputTypeDef(TypedDict):
    items: list[ObservationTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class AccessGrantTypeDef(TypedDict):
    grantId: str
    grantArn: str
    accountId: str
    domainId: str
    principal: AccessGrantPrincipalOutputTypeDef
    permission: AccessGrantPermissionType
    grantType: AccessGrantTypeType
    createdBy: str
    createdAt: datetime
    updatedAt: datetime
    spaceId: str
    name: NotRequired[str]
    scopedActions: NotRequired[list[ScopedActionsOutputTypeDef]]


ResourceScopeUnionTypeDef = Union[ResourceScopeTypeDef, ResourceScopeOutputTypeDef]
EvaluatorCriterionUnionTypeDef = Union[EvaluatorCriterionTypeDef, EvaluatorCriterionOutputTypeDef]


class RuleTypeDef(TypedDict):
    telemetryRule: NotRequired[TelemetryRuleTypeDef]
    sloRule: NotRequired[SloRuleTypeDef]


class CreateOmniSloInputTypeDef(TypedDict):
    spaceId: str
    name: str
    serviceAttributes: SloServiceAttributesTypeDef
    sli: SliTypeDef
    objective: SloObjectiveTypeDef
    description: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]
    clientToken: NotRequired[str]


class OmniSloSummaryTypeDef(TypedDict):
    name: str
    sloId: str
    spaceId: str
    updatedAt: datetime
    sloArn: str
    serviceAttributes: NotRequired[SloServiceAttributesTypeDef]
    objective: NotRequired[SloObjectiveTypeDef]
    state: NotRequired[SloStateInfoTypeDef]


class OmniSloTypeDef(TypedDict):
    name: str
    sloId: str
    accountId: str
    spaceId: str
    sli: SliTypeDef
    objective: SloObjectiveTypeDef
    revision: int
    updatedAt: datetime
    sloArn: str
    description: NotRequired[str]
    serviceAttributes: NotRequired[SloServiceAttributesTypeDef]
    state: NotRequired[SloStateInfoTypeDef]


class UpdateOmniSloInputTypeDef(TypedDict):
    spaceId: str
    sloId: str
    name: NotRequired[str]
    description: NotRequired[str]
    serviceAttributes: NotRequired[SloServiceAttributesTypeDef]
    sli: NotRequired[SliTypeDef]
    objective: NotRequired[SloObjectiveTypeDef]


class ExperimentRunSummaryTypeDef(TypedDict):
    runId: str
    source: ExperimentRunSourceType
    status: ExperimentRunStatusType
    role: RunRoleType
    createdAt: datetime
    statusReason: NotRequired[ExperimentRunStatusReasonType]
    producerKind: NotRequired[ProducerKindType]
    targetVersion: NotRequired[str]
    datasetSource: NotRequired[DatasetSourceTypeType]
    datasetId: NotRequired[str]
    datasetName: NotRequired[str]
    datasetVersion: NotRequired[str]
    ruleName: NotRequired[str]
    ruleContentHash: NotRequired[str]
    metadata: NotRequired[dict[str, str]]
    description: NotRequired[str]
    traceStats: NotRequired[RunTraceStatsTypeDef]
    verdict: NotRequired[VerdictType]
    verdictReasonCode: NotRequired[VerdictReasonCodeType]
    verdictReason: NotRequired[str]
    passRate: NotRequired[float]
    controlPassRate: NotRequired[float]
    controlRunId: NotRequired[str]
    casesTotal: NotRequired[int]
    passed: NotRequired[int]
    completedAt: NotRequired[datetime]


class ExperimentRunDetailsTypeDef(TypedDict):
    experimentId: str
    runId: str
    source: ExperimentRunSourceType
    status: ExperimentRunStatusType
    producerPrincipal: str
    target: TargetConfigTypeDef
    role: RunRoleType
    createdAt: datetime
    updatedAt: datetime
    statusReason: NotRequired[ExperimentRunStatusReasonType]
    statusDetail: NotRequired[str]
    producer: NotRequired[ExperimentProducerTypeDef]
    control: NotRequired[ControlSourceTypeDef]
    controlRunId: NotRequired[str]
    targetRunId: NotRequired[str]
    dataset: NotRequired[ExperimentRunDatasetTypeDef]
    evaluators: NotRequired[list[ExperimentEvaluatorTypeDef]]
    rule: NotRequired[ExperimentRuleOutputTypeDef]
    metadata: NotRequired[dict[str, str]]
    description: NotRequired[str]
    traceStats: NotRequired[RunTraceStatsTypeDef]
    batchEvaluation: NotRequired[BatchEvaluationProgressTypeDef]
    summary: NotRequired[ExperimentCaseSummaryTypeDef]
    metrics: NotRequired[list[EvaluatorMetricTypeDef]]
    caseRecordsWritten: NotRequired[int]
    verdict: NotRequired[VerdictType]
    verdictReasonCode: NotRequired[VerdictReasonCodeType]
    verdictReason: NotRequired[str]
    checks: NotRequired[list[VerdictCheckTypeDef]]
    startedAt: NotRequired[datetime]
    completedAt: NotRequired[datetime]


RunGateUnionTypeDef = Union[RunGateTypeDef, RunGateOutputTypeDef]


class CreateExperimentInputTypeDef(TypedDict):
    target: ExperimentTargetUnionTypeDef
    experimentType: Literal["DATASET"]
    experimentConfig: ExperimentConfigUnionTypeDef
    clientToken: NotRequired[str]
    name: NotRequired[str]
    description: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class CreateDomainOutputTypeDef(TypedDict):
    domain: DomainTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetDomainOutputTypeDef(TypedDict):
    domain: DomainTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateDomainOutputTypeDef(TypedDict):
    domain: DomainTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateDomainForOrganizationOutputTypeDef(TypedDict):
    organizationDomain: OrganizationDomainTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetDomainForOrganizationOutputTypeDef(TypedDict):
    organizationDomain: OrganizationDomainTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateDomainForOrganizationOutputTypeDef(TypedDict):
    organizationDomain: OrganizationDomainTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PutIntelligenceConfigurationInputTypeDef(TypedDict):
    intelligenceEnabled: NotRequired[bool]
    kmsKeyArn: NotRequired[str]
    removeKmsKey: NotRequired[bool]
    clientToken: NotRequired[str]
    notificationTargets: NotRequired[Sequence[IntelligenceNotificationTargetEntryUnionTypeDef]]
    autoInvestigations: NotRequired[Sequence[AutoInvestigationEntryTypeDef]]


class AnomalyTypeDef(TypedDict):
    anomalyId: str
    service: str
    signalType: AnomalySignalTypeType
    anomalyType: NotRequired[str]
    severity: NotRequired[SeverityType]
    description: NotRequired[str]
    lastSeenAt: NotRequired[datetime]
    firstSeenAt: NotRequired[datetime]
    details: NotRequired[dict[str, str]]
    title: NotRequired[str]
    occurrenceCount: NotRequired[int]
    sourceAccountId: NotRequired[str]
    sourceRegion: NotRequired[str]
    nodeId: NotRequired[str]
    nodeType: NotRequired[NodeTypeType]
    cloudProvider: NotRequired[str]
    evidenceSamples: NotRequired[list[EvidenceTypeDef]]


class NodeTypeDef(TypedDict):
    nodeId: NotRequired[str]
    nodeType: NotRequired[NodeTypeType]
    name: NotRequired[str]
    alternateNames: NotRequired[list[str]]
    tags: NotRequired[dict[str, str]]
    nodeProperties: NotRequired[NodePropertiesTypeDef]
    telemetryAttributes: NotRequired[dict[str, str]]
    operationDetails: NotRequired[dict[str, list[dict[str, str]]]]
    signalTypes: NotRequired[list[SignalType]]
    sources: NotRequired[list[SourceType]]
    metadata: NotRequired[MetadataTypeDef]
    firstObservedAt: NotRequired[datetime]
    lastObservedAt: NotRequired[datetime]
    edges: NotRequired[list[EdgeTypeDef]]


class CreateAccessGrantOutputTypeDef(TypedDict):
    accessGrant: AccessGrantTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetAccessGrantOutputTypeDef(TypedDict):
    accessGrant: AccessGrantTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ScopedActionsTypeDef(TypedDict):
    actions: Sequence[str]
    resources: NotRequired[Sequence[ResourceScopeUnionTypeDef]]
    contextConditions: NotRequired[Mapping[str, Sequence[str]]]


class CaseCriterionTypeDef(TypedDict):
    evaluator: NotRequired[EvaluatorCriterionUnionTypeDef]


class AlertTypeDef(TypedDict):
    name: str
    accountId: str
    rule: RuleTypeDef
    createdAt: datetime
    updatedAt: datetime
    alertArn: str
    alertId: NotRequired[str]
    description: NotRequired[str]
    spaceId: NotRequired[str]
    profileId: NotRequired[str]
    notificationStatus: NotRequired[NotificationStatusType]
    state: NotRequired[AlertStateInfoTypeDef]
    notificationRules: NotRequired[list[NotificationRuleOutputTypeDef]]


class CreateAlertInputTypeDef(TypedDict):
    spaceId: str
    profileId: str
    name: str
    rule: RuleTypeDef
    description: NotRequired[str]
    notificationsEnabled: NotRequired[bool]
    tags: NotRequired[Mapping[str, str]]
    notificationRules: NotRequired[Sequence[NotificationRuleUnionTypeDef]]
    clientToken: NotRequired[str]


class UpdateAlertInputTypeDef(TypedDict):
    spaceId: str
    alertId: str
    profileId: NotRequired[str]
    name: NotRequired[str]
    description: NotRequired[str]
    rule: NotRequired[RuleTypeDef]
    notificationsEnabled: NotRequired[bool]
    notificationRules: NotRequired[Sequence[NotificationRuleUnionTypeDef]]


class ListOmniSlosOutputTypeDef(TypedDict):
    items: list[OmniSloSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateOmniSloOutputTypeDef(TypedDict):
    slo: OmniSloTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetOmniSloOutputTypeDef(TypedDict):
    slo: OmniSloTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ExperimentDetailsTypeDef(TypedDict):
    experimentId: str
    experimentArn: str
    target: ExperimentTargetOutputTypeDef
    experimentType: Literal["DATASET"]
    experimentConfig: ExperimentConfigOutputTypeDef
    runCount: int
    targetRunCount: int
    createdAt: datetime
    updatedAt: datetime
    name: NotRequired[str]
    description: NotRequired[str]
    latestRun: NotRequired[ExperimentRunSummaryTypeDef]
    baselineRunId: NotRequired[str]


class ExperimentSummaryTypeDef(TypedDict):
    experimentId: str
    experimentArn: str
    target: ExperimentTargetOutputTypeDef
    experimentType: Literal["DATASET"]
    experimentConfig: ExperimentConfigOutputTypeDef
    runCount: int
    targetRunCount: int
    createdAt: datetime
    name: NotRequired[str]
    latestRun: NotRequired[ExperimentRunSummaryTypeDef]
    baselineRunId: NotRequired[str]


class ListExperimentRunsOutputTypeDef(TypedDict):
    items: list[ExperimentRunSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CompleteExperimentRunOutputTypeDef(TypedDict):
    run: ExperimentRunDetailsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetExperimentRunOutputTypeDef(TypedDict):
    run: ExperimentRunDetailsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class StartExperimentRunOutputTypeDef(TypedDict):
    run: ExperimentRunDetailsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class StopExperimentRunOutputTypeDef(TypedDict):
    run: ExperimentRunDetailsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListAnomaliesOutputTypeDef(TypedDict):
    items: list[AnomalyTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class GetContextGraphOutputTypeDef(TypedDict):
    nodes: list[NodeTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


ScopedActionsUnionTypeDef = Union[ScopedActionsTypeDef, ScopedActionsOutputTypeDef]
CaseCriterionUnionTypeDef = Union[CaseCriterionTypeDef, CaseCriterionOutputTypeDef]


class CreateAlertOutputTypeDef(TypedDict):
    alertArn: str
    alert: AlertTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetAlertOutputTypeDef(TypedDict):
    alert: AlertTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateExperimentOutputTypeDef(TypedDict):
    experiment: ExperimentDetailsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetExperimentOutputTypeDef(TypedDict):
    experiment: ExperimentDetailsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateExperimentOutputTypeDef(TypedDict):
    experiment: ExperimentDetailsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListExperimentsOutputTypeDef(TypedDict):
    items: list[ExperimentSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateAccessGrantInputTypeDef(TypedDict):
    domainId: str
    spaceId: str
    name: str
    principal: AccessGrantPrincipalUnionTypeDef
    permission: AccessGrantPermissionType
    scopedActions: NotRequired[Sequence[ScopedActionsUnionTypeDef]]
    tags: NotRequired[Mapping[str, str]]
    clientToken: NotRequired[str]


class ExperimentRuleTypeDef(TypedDict):
    source: RuleSourceType
    gates: Sequence[RunGateUnionTypeDef]
    name: NotRequired[str]
    caseCriteria: NotRequired[Sequence[CaseCriterionUnionTypeDef]]
    contentHash: NotRequired[str]


ExperimentRuleUnionTypeDef = Union[ExperimentRuleTypeDef, ExperimentRuleOutputTypeDef]


class ReportedRunInfoTypeDef(TypedDict):
    producer: ExperimentProducerTypeDef
    dataset: ExperimentRunDatasetTypeDef
    rule: NotRequired[ExperimentRuleUnionTypeDef]
    control: NotRequired[ControlSourceTypeDef]
    evaluators: NotRequired[Sequence[ExperimentEvaluatorTypeDef]]
    target: NotRequired[TargetConfigTypeDef]
    metadata: NotRequired[Mapping[str, str]]
    description: NotRequired[str]
    startedAt: NotRequired[TimestampTypeDef]


class StartExperimentRunInputTypeDef(TypedDict):
    experimentId: str
    evaluators: Sequence[ExperimentEvaluatorTypeDef]
    target: TargetConfigTypeDef
    dataset: ExperimentRunDatasetTypeDef
    clientToken: NotRequired[str]
    rule: NotRequired[ExperimentRuleUnionTypeDef]
    control: NotRequired[ControlSourceTypeDef]
    metadata: NotRequired[Mapping[str, str]]
    description: NotRequired[str]


class PutExperimentRunResultsInputTypeDef(TypedDict):
    experimentId: str
    runId: str
    results: Sequence[ExperimentCaseResultTypeDef]
    clientToken: NotRequired[str]
    run: NotRequired[ReportedRunInfoTypeDef]
