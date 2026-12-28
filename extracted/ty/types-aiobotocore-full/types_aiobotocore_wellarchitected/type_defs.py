"""
Type annotations for wellarchitected service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_wellarchitected.type_defs import AccountJiraConfigurationInputTypeDef

    data: AccountJiraConfigurationInputTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Union

from .literals import (
    AccountJiraIssueManagementStatusType,
    AdditionalResourceTypeType,
    AnswerReasonType,
    ApplicationTypeType,
    CheckFailureReasonType,
    CheckStatusType,
    ChoiceReasonType,
    ChoiceStatusType,
    CriticalityType,
    DefinitionTypeType,
    DifferenceStatusType,
    DiscoveryIntegrationStatusType,
    EffortType,
    FeedbackCategoryType,
    GenerationStatusType,
    GenerationTypeType,
    ImpactCategoryType,
    ImportLensStatusType,
    IntegrationStatusType,
    IssueManagementTypeType,
    LensStatusType,
    LensStatusTypeType,
    LensTypeType,
    NotificationTypeType,
    OrganizationalReportFormatType,
    OrganizationalReportStateType,
    OrganizationSharingStatusType,
    PermissionTypeType,
    PillarType,
    PreferenceStateType,
    PreferenceStatusType,
    PriorityType,
    ProfileNotificationTypeType,
    ProfileOwnerTypeType,
    ProfileTypeType,
    QuestionPriorityType,
    QuestionType,
    QuestionTypeType,
    RecommendationFeedbackTypeType,
    RecommendationItemTypeType,
    RecommendationSourceType,
    RecommendationStateType,
    RecommendationStatusType,
    RecommendationTypeType,
    RemediationTypeType,
    ReportFormatType,
    ReviewTemplateAnswerStatusType,
    ReviewTemplateUpdateStatusType,
    RiskRatingType,
    RiskType,
    ShareInvitationActionType,
    ShareResourceTypeType,
    ShareStatusType,
    TrustedAdvisorIntegrationStatusType,
    WorkloadEnvironmentType,
    WorkloadImprovementStatusType,
    WorkloadIssueManagementStatusType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AccountJiraConfigurationInputTypeDef",
    "AccountJiraConfigurationOutputTypeDef",
    "AdditionalResourcesTypeDef",
    "AgentProfileSummaryTypeDef",
    "AgentRecommendationGenerationSummaryTypeDef",
    "AgentRecommendationItemSummaryTypeDef",
    "AgentRecommendationRemediationTypeDef",
    "AgentRecommendationSummaryTypeDef",
    "AggregationConfigurationOutputTypeDef",
    "AggregationConfigurationTypeDef",
    "AggregationConfigurationUnionTypeDef",
    "AnswerSummaryTypeDef",
    "AnswerTypeDef",
    "AssociateLensesInputTypeDef",
    "AssociateProfilesInputTypeDef",
    "AutoRemediationTypeDef",
    "BestPracticeTypeDef",
    "CheckDetailTypeDef",
    "CheckSummaryTypeDef",
    "ChoiceAnswerSummaryTypeDef",
    "ChoiceAnswerTypeDef",
    "ChoiceContentTypeDef",
    "ChoiceImprovementPlanTypeDef",
    "ChoiceTypeDef",
    "ChoiceUpdateTypeDef",
    "ConsolidatedReportMetricTypeDef",
    "ContextContentOutputTypeDef",
    "ContextContentTypeDef",
    "ContextContentUnionTypeDef",
    "ContextResourceTagTypeDef",
    "ContextSummaryTypeDef",
    "CoverageSummaryTypeDef",
    "CreateAgentBasicProfileRequestTypeDef",
    "CreateAgentBasicProfileResponseTypeDef",
    "CreateAgentContextRequestTypeDef",
    "CreateAgentContextResponseTypeDef",
    "CreateAgentGoalRequestTypeDef",
    "CreateAgentGoalResponseTypeDef",
    "CreateAgentOrganizationalProfileRequestTypeDef",
    "CreateAgentOrganizationalProfileResponseTypeDef",
    "CreateAgentOrganizationalReportRequestTypeDef",
    "CreateAgentOrganizationalReportResponseTypeDef",
    "CreateAgentProfileRequestTypeDef",
    "CreateAgentProfileResponseTypeDef",
    "CreateLensShareInputTypeDef",
    "CreateLensShareOutputTypeDef",
    "CreateLensVersionInputTypeDef",
    "CreateLensVersionOutputTypeDef",
    "CreateMilestoneInputTypeDef",
    "CreateMilestoneOutputTypeDef",
    "CreateProfileInputTypeDef",
    "CreateProfileOutputTypeDef",
    "CreateProfileShareInputTypeDef",
    "CreateProfileShareOutputTypeDef",
    "CreateReviewTemplateInputTypeDef",
    "CreateReviewTemplateOutputTypeDef",
    "CreateTemplateShareInputTypeDef",
    "CreateTemplateShareOutputTypeDef",
    "CreateWorkloadInputTypeDef",
    "CreateWorkloadOutputTypeDef",
    "CreateWorkloadShareInputTypeDef",
    "CreateWorkloadShareOutputTypeDef",
    "CrossPillarBenefitTypeDef",
    "DeleteAgentContextRequestTypeDef",
    "DeleteAgentGoalRequestTypeDef",
    "DeleteAgentOrganizationalReportRequestTypeDef",
    "DeleteAgentProfilePolicyRequestTypeDef",
    "DeleteAgentProfileRequestTypeDef",
    "DeleteAgentRecommendationPolicyRequestTypeDef",
    "DeleteLensInputTypeDef",
    "DeleteLensShareInputTypeDef",
    "DeleteProfileInputTypeDef",
    "DeleteProfileShareInputTypeDef",
    "DeleteReviewTemplateInputTypeDef",
    "DeleteTemplateShareInputTypeDef",
    "DeleteWorkloadInputTypeDef",
    "DeleteWorkloadShareInputTypeDef",
    "DisassociateLensesInputTypeDef",
    "DisassociateProfilesInputTypeDef",
    "EmptyResponseMetadataTypeDef",
    "ErrorDetailsTypeDef",
    "ExportLensInputTypeDef",
    "ExportLensOutputTypeDef",
    "FailedAccountTypeDef",
    "FailedOrganizationalUnitTypeDef",
    "GetAgentContextRequestTypeDef",
    "GetAgentContextResponseTypeDef",
    "GetAgentGoalRequestTypeDef",
    "GetAgentGoalResponseTypeDef",
    "GetAgentOrganizationalReportDataRequestTypeDef",
    "GetAgentOrganizationalReportDataResponseTypeDef",
    "GetAgentOrganizationalReportRequestTypeDef",
    "GetAgentOrganizationalReportRequestWaitTypeDef",
    "GetAgentOrganizationalReportResponseTypeDef",
    "GetAgentPreferencesResponseTypeDef",
    "GetAgentProfilePolicyRequestTypeDef",
    "GetAgentProfilePolicyResponseTypeDef",
    "GetAgentProfileRequestTypeDef",
    "GetAgentProfileResponseTypeDef",
    "GetAgentRecommendationGenerationRequestTypeDef",
    "GetAgentRecommendationGenerationResponseTypeDef",
    "GetAgentRecommendationPolicyRequestTypeDef",
    "GetAgentRecommendationPolicyResponseTypeDef",
    "GetAgentRecommendationRequestTypeDef",
    "GetAgentRecommendationResponseTypeDef",
    "GetAnswerInputTypeDef",
    "GetAnswerOutputTypeDef",
    "GetConsolidatedReportInputTypeDef",
    "GetConsolidatedReportOutputTypeDef",
    "GetGlobalSettingsOutputTypeDef",
    "GetLensInputTypeDef",
    "GetLensOutputTypeDef",
    "GetLensReviewInputTypeDef",
    "GetLensReviewOutputTypeDef",
    "GetLensReviewReportInputTypeDef",
    "GetLensReviewReportOutputTypeDef",
    "GetLensVersionDifferenceInputTypeDef",
    "GetLensVersionDifferenceOutputTypeDef",
    "GetMilestoneInputTypeDef",
    "GetMilestoneOutputTypeDef",
    "GetProfileInputTypeDef",
    "GetProfileOutputTypeDef",
    "GetProfileTemplateOutputTypeDef",
    "GetReviewTemplateAnswerInputTypeDef",
    "GetReviewTemplateAnswerOutputTypeDef",
    "GetReviewTemplateInputTypeDef",
    "GetReviewTemplateLensReviewInputTypeDef",
    "GetReviewTemplateLensReviewOutputTypeDef",
    "GetReviewTemplateOutputTypeDef",
    "GetWorkloadInputTypeDef",
    "GetWorkloadOutputTypeDef",
    "GoalSummaryTypeDef",
    "ImportLensInputTypeDef",
    "ImportLensOutputTypeDef",
    "ImprovementSummaryTypeDef",
    "InsightTypeDef",
    "JiraConfigurationTypeDef",
    "JiraSelectedQuestionConfigurationOutputTypeDef",
    "JiraSelectedQuestionConfigurationTypeDef",
    "JiraSelectedQuestionConfigurationUnionTypeDef",
    "LensMetricTypeDef",
    "LensReviewReportTypeDef",
    "LensReviewSummaryTypeDef",
    "LensReviewTypeDef",
    "LensShareSummaryTypeDef",
    "LensSummaryTypeDef",
    "LensTypeDef",
    "LensUpgradeSummaryTypeDef",
    "ListAgentContextsRequestPaginateTypeDef",
    "ListAgentContextsRequestTypeDef",
    "ListAgentContextsResponseTypeDef",
    "ListAgentGoalsRequestPaginateTypeDef",
    "ListAgentGoalsRequestTypeDef",
    "ListAgentGoalsResponseTypeDef",
    "ListAgentOrganizationalReportsRequestPaginateTypeDef",
    "ListAgentOrganizationalReportsRequestTypeDef",
    "ListAgentOrganizationalReportsResponseTypeDef",
    "ListAgentProfilesRequestPaginateTypeDef",
    "ListAgentProfilesRequestTypeDef",
    "ListAgentProfilesResponseTypeDef",
    "ListAgentRecommendationGenerationsRequestPaginateTypeDef",
    "ListAgentRecommendationGenerationsRequestTypeDef",
    "ListAgentRecommendationGenerationsResponseTypeDef",
    "ListAgentRecommendationItemsRequestPaginateTypeDef",
    "ListAgentRecommendationItemsRequestTypeDef",
    "ListAgentRecommendationItemsResponseTypeDef",
    "ListAgentRecommendationsRequestPaginateTypeDef",
    "ListAgentRecommendationsRequestTypeDef",
    "ListAgentRecommendationsResponseTypeDef",
    "ListAnswersInputTypeDef",
    "ListAnswersOutputTypeDef",
    "ListCheckDetailsInputTypeDef",
    "ListCheckDetailsOutputTypeDef",
    "ListCheckSummariesInputTypeDef",
    "ListCheckSummariesOutputTypeDef",
    "ListLensReviewImprovementsInputTypeDef",
    "ListLensReviewImprovementsOutputTypeDef",
    "ListLensReviewsInputTypeDef",
    "ListLensReviewsOutputTypeDef",
    "ListLensSharesInputTypeDef",
    "ListLensSharesOutputTypeDef",
    "ListLensesInputTypeDef",
    "ListLensesOutputTypeDef",
    "ListMilestonesInputTypeDef",
    "ListMilestonesOutputTypeDef",
    "ListNotificationsInputTypeDef",
    "ListNotificationsOutputTypeDef",
    "ListProfileNotificationsInputTypeDef",
    "ListProfileNotificationsOutputTypeDef",
    "ListProfileSharesInputTypeDef",
    "ListProfileSharesOutputTypeDef",
    "ListProfilesInputTypeDef",
    "ListProfilesOutputTypeDef",
    "ListReviewTemplateAnswersInputTypeDef",
    "ListReviewTemplateAnswersOutputTypeDef",
    "ListReviewTemplatesInputTypeDef",
    "ListReviewTemplatesOutputTypeDef",
    "ListShareInvitationsInputTypeDef",
    "ListShareInvitationsOutputTypeDef",
    "ListTagsForResourceInputTypeDef",
    "ListTagsForResourceOutputTypeDef",
    "ListTemplateSharesInputTypeDef",
    "ListTemplateSharesOutputTypeDef",
    "ListWorkloadSharesInputTypeDef",
    "ListWorkloadSharesOutputTypeDef",
    "ListWorkloadsInputTypeDef",
    "ListWorkloadsOutputTypeDef",
    "MilestoneSummaryTypeDef",
    "MilestoneTypeDef",
    "NotificationSummaryTypeDef",
    "OrganizationalAccountEntryOutputTypeDef",
    "OrganizationalAccountEntryTypeDef",
    "OrganizationalAggregationConfigurationOutputTypeDef",
    "OrganizationalAggregationConfigurationTypeDef",
    "OrganizationalAggregationConfigurationUnionTypeDef",
    "OrganizationalReportFiltersOutputTypeDef",
    "OrganizationalReportFiltersTypeDef",
    "OrganizationalReportFiltersUnionTypeDef",
    "OrganizationalReportSummaryTypeDef",
    "OrganizationalUnitEntryOutputTypeDef",
    "OrganizationalUnitEntryTypeDef",
    "PaginatorConfigTypeDef",
    "PillarCountTypeDef",
    "PillarDifferenceTypeDef",
    "PillarItemOutputTypeDef",
    "PillarItemTypeDef",
    "PillarMetricTypeDef",
    "PillarReviewSummaryTypeDef",
    "PreferenceEntryTypeDef",
    "PreferenceUpdateTypeDef",
    "PriorityCountTypeDef",
    "ProfileChoiceTypeDef",
    "ProfileNotificationSummaryTypeDef",
    "ProfileQuestionTypeDef",
    "ProfileQuestionUpdateTypeDef",
    "ProfileShareSummaryTypeDef",
    "ProfileSummaryTypeDef",
    "ProfileTemplateChoiceTypeDef",
    "ProfileTemplateQuestionTypeDef",
    "ProfileTemplateTypeDef",
    "ProfileTypeDef",
    "ProgressTypeDef",
    "PutAgentPreferencesRequestTypeDef",
    "PutAgentProfilePolicyRequestTypeDef",
    "PutAgentRecommendationFeedbackRequestTypeDef",
    "PutAgentRecommendationPolicyRequestTypeDef",
    "QuestionDifferenceTypeDef",
    "QuestionMetricTypeDef",
    "RecommendationGoalTypeDef",
    "RemediationStepTypeDef",
    "RemediationSummaryTypeDef",
    "ResourceLinkTypeDef",
    "ResponseMetadataTypeDef",
    "ReviewTemplateAnswerSummaryTypeDef",
    "ReviewTemplateAnswerTypeDef",
    "ReviewTemplateLensReviewTypeDef",
    "ReviewTemplatePillarReviewSummaryTypeDef",
    "ReviewTemplateSummaryTypeDef",
    "ReviewTemplateTypeDef",
    "RoiTypeDef",
    "ScopeOutputTypeDef",
    "ScopeTypeDef",
    "ScopeUnionTypeDef",
    "SelectedPillarOutputTypeDef",
    "SelectedPillarTypeDef",
    "SendAgentOrganizationalReportDataToS3RequestTypeDef",
    "SendAgentOrganizationalReportDataToS3ResponseTypeDef",
    "ShareInvitationSummaryTypeDef",
    "ShareInvitationTypeDef",
    "StartAgentRecommendationGenerationRequestTypeDef",
    "StartAgentRecommendationGenerationResponseTypeDef",
    "TagResourceInputTypeDef",
    "TagTypeDef",
    "TemplateShareSummaryTypeDef",
    "TimeWindowOutputTypeDef",
    "TimeWindowTypeDef",
    "TimestampTypeDef",
    "TradeOffTypeDef",
    "UntagResourceInputTypeDef",
    "UpdateAgentContextRequestTypeDef",
    "UpdateAgentContextResponseTypeDef",
    "UpdateAgentGoalRequestTypeDef",
    "UpdateAgentGoalResponseTypeDef",
    "UpdateAgentOrganizationalProfileRequestTypeDef",
    "UpdateAgentOrganizationalProfileResponseTypeDef",
    "UpdateAgentProfileRequestTypeDef",
    "UpdateAgentProfileResponseTypeDef",
    "UpdateAgentRecommendationStatusRequestTypeDef",
    "UpdateAnswerInputTypeDef",
    "UpdateAnswerOutputTypeDef",
    "UpdateGlobalSettingsInputTypeDef",
    "UpdateIntegrationInputTypeDef",
    "UpdateLensReviewInputTypeDef",
    "UpdateLensReviewOutputTypeDef",
    "UpdateProfileInputTypeDef",
    "UpdateProfileOutputTypeDef",
    "UpdateReviewTemplateAnswerInputTypeDef",
    "UpdateReviewTemplateAnswerOutputTypeDef",
    "UpdateReviewTemplateInputTypeDef",
    "UpdateReviewTemplateLensReviewInputTypeDef",
    "UpdateReviewTemplateLensReviewOutputTypeDef",
    "UpdateReviewTemplateOutputTypeDef",
    "UpdateShareInvitationInputTypeDef",
    "UpdateShareInvitationOutputTypeDef",
    "UpdateWorkloadInputTypeDef",
    "UpdateWorkloadOutputTypeDef",
    "UpdateWorkloadShareInputTypeDef",
    "UpdateWorkloadShareOutputTypeDef",
    "UpgradeLensReviewInputTypeDef",
    "UpgradeProfileVersionInputTypeDef",
    "UpgradeReviewTemplateLensReviewInputTypeDef",
    "VersionDifferencesTypeDef",
    "WaiterConfigTypeDef",
    "WorkloadDiscoveryConfigOutputTypeDef",
    "WorkloadDiscoveryConfigTypeDef",
    "WorkloadDiscoveryConfigUnionTypeDef",
    "WorkloadJiraConfigurationInputTypeDef",
    "WorkloadJiraConfigurationOutputTypeDef",
    "WorkloadProfileTypeDef",
    "WorkloadShareSummaryTypeDef",
    "WorkloadShareTypeDef",
    "WorkloadSummaryTypeDef",
    "WorkloadTypeDef",
)


class AccountJiraConfigurationInputTypeDef(TypedDict):
    IssueManagementStatus: NotRequired[AccountJiraIssueManagementStatusType]
    IssueManagementType: NotRequired[IssueManagementTypeType]
    JiraProjectKey: NotRequired[str]
    IntegrationStatus: NotRequired[Literal["NOT_CONFIGURED"]]


class AccountJiraConfigurationOutputTypeDef(TypedDict):
    IntegrationStatus: NotRequired[IntegrationStatusType]
    IssueManagementStatus: NotRequired[AccountJiraIssueManagementStatusType]
    IssueManagementType: NotRequired[IssueManagementTypeType]
    Subdomain: NotRequired[str]
    JiraProjectKey: NotRequired[str]
    StatusMessage: NotRequired[str]


class ChoiceContentTypeDef(TypedDict):
    DisplayText: NotRequired[str]
    Url: NotRequired[str]


class AggregationConfigurationOutputTypeDef(TypedDict):
    accountId: str
    regions: list[str]
    accessRoleArn: str


class ErrorDetailsTypeDef(TypedDict):
    code: str
    message: str


class AutoRemediationTypeDef(TypedDict):
    deepLink: NotRequired[str]
    cliCommand: NotRequired[str]


class RemediationStepTypeDef(TypedDict):
    content: str
    title: NotRequired[str]


class ResourceLinkTypeDef(TypedDict):
    url: str
    title: NotRequired[str]


class RoiTypeDef(TypedDict):
    detail: str
    estimate: NotRequired[str]


class AggregationConfigurationTypeDef(TypedDict):
    accountId: str
    regions: Sequence[str]
    accessRoleArn: str


class ChoiceAnswerSummaryTypeDef(TypedDict):
    ChoiceId: NotRequired[str]
    Status: NotRequired[ChoiceStatusType]
    Reason: NotRequired[ChoiceReasonType]


class JiraConfigurationTypeDef(TypedDict):
    JiraIssueUrl: NotRequired[str]
    LastSyncedTime: NotRequired[datetime]


class ChoiceAnswerTypeDef(TypedDict):
    ChoiceId: NotRequired[str]
    Status: NotRequired[ChoiceStatusType]
    Reason: NotRequired[ChoiceReasonType]
    Notes: NotRequired[str]


class AssociateLensesInputTypeDef(TypedDict):
    WorkloadId: str
    LensAliases: Sequence[str]


class AssociateProfilesInputTypeDef(TypedDict):
    WorkloadId: str
    ProfileArns: Sequence[str]


class BestPracticeTypeDef(TypedDict):
    ChoiceId: NotRequired[str]
    ChoiceTitle: NotRequired[str]


class CheckDetailTypeDef(TypedDict):
    Id: NotRequired[str]
    Name: NotRequired[str]
    Description: NotRequired[str]
    Provider: NotRequired[Literal["TRUSTED_ADVISOR"]]
    LensArn: NotRequired[str]
    PillarId: NotRequired[str]
    QuestionId: NotRequired[str]
    ChoiceId: NotRequired[str]
    Status: NotRequired[CheckStatusType]
    AccountId: NotRequired[str]
    FlaggedResources: NotRequired[int]
    Reason: NotRequired[CheckFailureReasonType]
    UpdatedAt: NotRequired[datetime]


class CheckSummaryTypeDef(TypedDict):
    Id: NotRequired[str]
    Name: NotRequired[str]
    Provider: NotRequired[Literal["TRUSTED_ADVISOR"]]
    Description: NotRequired[str]
    UpdatedAt: NotRequired[datetime]
    LensArn: NotRequired[str]
    PillarId: NotRequired[str]
    QuestionId: NotRequired[str]
    ChoiceId: NotRequired[str]
    Status: NotRequired[CheckStatusType]
    AccountSummary: NotRequired[dict[CheckStatusType, int]]


class ChoiceImprovementPlanTypeDef(TypedDict):
    ChoiceId: NotRequired[str]
    DisplayText: NotRequired[str]
    ImprovementPlanUrl: NotRequired[str]


class ChoiceUpdateTypeDef(TypedDict):
    Status: ChoiceStatusType
    Reason: NotRequired[ChoiceReasonType]
    Notes: NotRequired[str]


class ContextResourceTagTypeDef(TypedDict):
    key: str
    value: str


class FailedAccountTypeDef(TypedDict):
    accountId: str
    reason: str


class FailedOrganizationalUnitTypeDef(TypedDict):
    organizationalUnitId: str
    reason: str


class PillarCountTypeDef(TypedDict):
    pillar: PillarType
    count: int


class PriorityCountTypeDef(TypedDict):
    priority: PriorityType
    count: int


class TagTypeDef(TypedDict):
    key: str
    value: str


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class CreateAgentGoalRequestTypeDef(TypedDict):
    profileArn: str
    pillars: Sequence[PillarType]
    title: str
    clientToken: NotRequired[str]
    description: NotRequired[str]


GoalSummaryTypeDef = TypedDict(
    "GoalSummaryTypeDef",
    {
        "id": str,
        "profileArn": str,
        "pillars": list[PillarType],
        "title": str,
        "createdBy": str,
        "createdAt": datetime,
        "description": NotRequired[str],
        "lastModifiedBy": NotRequired[str],
        "lastModifiedAt": NotRequired[datetime],
    },
)


class CreateLensShareInputTypeDef(TypedDict):
    LensAlias: str
    SharedWith: str
    ClientRequestToken: str


class CreateLensVersionInputTypeDef(TypedDict):
    LensAlias: str
    LensVersion: str
    ClientRequestToken: str
    IsMajorVersion: NotRequired[bool]


class CreateMilestoneInputTypeDef(TypedDict):
    WorkloadId: str
    MilestoneName: str
    ClientRequestToken: str


class ProfileQuestionUpdateTypeDef(TypedDict):
    QuestionId: NotRequired[str]
    SelectedChoiceIds: NotRequired[Sequence[str]]


class CreateProfileShareInputTypeDef(TypedDict):
    ProfileArn: str
    SharedWith: str
    ClientRequestToken: str


class CreateReviewTemplateInputTypeDef(TypedDict):
    TemplateName: str
    Description: str
    Lenses: Sequence[str]
    ClientRequestToken: str
    Notes: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class CreateTemplateShareInputTypeDef(TypedDict):
    TemplateArn: str
    SharedWith: str
    ClientRequestToken: str


class WorkloadJiraConfigurationInputTypeDef(TypedDict):
    IssueManagementStatus: NotRequired[WorkloadIssueManagementStatusType]
    IssueManagementType: NotRequired[IssueManagementTypeType]
    JiraProjectKey: NotRequired[str]


class CreateWorkloadShareInputTypeDef(TypedDict):
    WorkloadId: str
    SharedWith: str
    PermissionType: PermissionTypeType
    ClientRequestToken: str


class CrossPillarBenefitTypeDef(TypedDict):
    pillar: PillarType
    title: str
    description: str
    impact: ImpactCategoryType


DeleteAgentContextRequestTypeDef = TypedDict(
    "DeleteAgentContextRequestTypeDef",
    {
        "profileArn": str,
        "id": str,
    },
)
DeleteAgentGoalRequestTypeDef = TypedDict(
    "DeleteAgentGoalRequestTypeDef",
    {
        "profileArn": str,
        "id": str,
    },
)


class DeleteAgentOrganizationalReportRequestTypeDef(TypedDict):
    reportId: str


class DeleteAgentProfilePolicyRequestTypeDef(TypedDict):
    profileArn: str


class DeleteAgentProfileRequestTypeDef(TypedDict):
    profileArn: str


class DeleteAgentRecommendationPolicyRequestTypeDef(TypedDict):
    recommendationArn: str


class DeleteLensInputTypeDef(TypedDict):
    LensAlias: str
    ClientRequestToken: str
    LensStatus: LensStatusTypeType


class DeleteLensShareInputTypeDef(TypedDict):
    ShareId: str
    LensAlias: str
    ClientRequestToken: str


class DeleteProfileInputTypeDef(TypedDict):
    ProfileArn: str
    ClientRequestToken: str


class DeleteProfileShareInputTypeDef(TypedDict):
    ShareId: str
    ProfileArn: str
    ClientRequestToken: str


class DeleteReviewTemplateInputTypeDef(TypedDict):
    TemplateArn: str
    ClientRequestToken: str


class DeleteTemplateShareInputTypeDef(TypedDict):
    ShareId: str
    TemplateArn: str
    ClientRequestToken: str


class DeleteWorkloadInputTypeDef(TypedDict):
    WorkloadId: str
    ClientRequestToken: str


class DeleteWorkloadShareInputTypeDef(TypedDict):
    ShareId: str
    WorkloadId: str
    ClientRequestToken: str


class DisassociateLensesInputTypeDef(TypedDict):
    WorkloadId: str
    LensAliases: Sequence[str]


class DisassociateProfilesInputTypeDef(TypedDict):
    WorkloadId: str
    ProfileArns: Sequence[str]


class ExportLensInputTypeDef(TypedDict):
    LensAlias: str
    LensVersion: NotRequired[str]


GetAgentContextRequestTypeDef = TypedDict(
    "GetAgentContextRequestTypeDef",
    {
        "profileArn": str,
        "id": str,
    },
)
GetAgentGoalRequestTypeDef = TypedDict(
    "GetAgentGoalRequestTypeDef",
    {
        "profileArn": str,
        "id": str,
    },
)
GetAgentOrganizationalReportDataRequestTypeDef = TypedDict(
    "GetAgentOrganizationalReportDataRequestTypeDef",
    {
        "reportId": str,
        "format": OrganizationalReportFormatType,
    },
)


class GetAgentOrganizationalReportRequestTypeDef(TypedDict):
    reportId: str


class WaiterConfigTypeDef(TypedDict):
    Delay: NotRequired[int]
    MaxAttempts: NotRequired[int]


class PreferenceEntryTypeDef(TypedDict):
    key: Literal["ORG_INTEGRATION"]
    status: PreferenceStatusType
    detail: NotRequired[str]


class GetAgentProfilePolicyRequestTypeDef(TypedDict):
    profileArn: str


class GetAgentProfileRequestTypeDef(TypedDict):
    profileArn: str


class GetAgentRecommendationGenerationRequestTypeDef(TypedDict):
    profileArn: str
    generationId: str


class ProgressTypeDef(TypedDict):
    stepsCompleted: int
    totalSteps: int
    completionPercentage: float


class GetAgentRecommendationPolicyRequestTypeDef(TypedDict):
    recommendationArn: str


class GetAgentRecommendationRequestTypeDef(TypedDict):
    recommendationArn: str
    remediationType: NotRequired[RemediationTypeType]


class InsightTypeDef(TypedDict):
    usagePattern: str
    signalsDetected: NotRequired[str]


class RecommendationGoalTypeDef(TypedDict):
    title: str


class RemediationSummaryTypeDef(TypedDict):
    recommendation: str
    steps: list[str]


class TradeOffTypeDef(TypedDict):
    pillar: PillarType
    title: str
    description: str
    risk: RiskRatingType
    mitigation: str
    riskExplanation: NotRequired[str]


class GetAnswerInputTypeDef(TypedDict):
    WorkloadId: str
    LensAlias: str
    QuestionId: str
    MilestoneNumber: NotRequired[int]


class GetConsolidatedReportInputTypeDef(TypedDict):
    Format: ReportFormatType
    IncludeSharedResources: NotRequired[bool]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class GetLensInputTypeDef(TypedDict):
    LensAlias: str
    LensVersion: NotRequired[str]


class LensTypeDef(TypedDict):
    LensArn: NotRequired[str]
    LensVersion: NotRequired[str]
    Name: NotRequired[str]
    Description: NotRequired[str]
    Owner: NotRequired[str]
    ShareInvitationId: NotRequired[str]
    Tags: NotRequired[dict[str, str]]


class GetLensReviewInputTypeDef(TypedDict):
    WorkloadId: str
    LensAlias: str
    MilestoneNumber: NotRequired[int]


class GetLensReviewReportInputTypeDef(TypedDict):
    WorkloadId: str
    LensAlias: str
    MilestoneNumber: NotRequired[int]


class LensReviewReportTypeDef(TypedDict):
    LensAlias: NotRequired[str]
    LensArn: NotRequired[str]
    Base64String: NotRequired[str]


class GetLensVersionDifferenceInputTypeDef(TypedDict):
    LensAlias: str
    BaseLensVersion: NotRequired[str]
    TargetLensVersion: NotRequired[str]


class GetMilestoneInputTypeDef(TypedDict):
    WorkloadId: str
    MilestoneNumber: int


class GetProfileInputTypeDef(TypedDict):
    ProfileArn: str
    ProfileVersion: NotRequired[str]


class GetReviewTemplateAnswerInputTypeDef(TypedDict):
    TemplateArn: str
    LensAlias: str
    QuestionId: str


class GetReviewTemplateInputTypeDef(TypedDict):
    TemplateArn: str


class GetReviewTemplateLensReviewInputTypeDef(TypedDict):
    TemplateArn: str
    LensAlias: str


class ReviewTemplateTypeDef(TypedDict):
    Description: NotRequired[str]
    Lenses: NotRequired[list[str]]
    Notes: NotRequired[str]
    QuestionCounts: NotRequired[dict[QuestionType, int]]
    Owner: NotRequired[str]
    UpdatedAt: NotRequired[datetime]
    TemplateArn: NotRequired[str]
    TemplateName: NotRequired[str]
    Tags: NotRequired[dict[str, str]]
    UpdateStatus: NotRequired[ReviewTemplateUpdateStatusType]
    ShareInvitationId: NotRequired[str]


class GetWorkloadInputTypeDef(TypedDict):
    WorkloadId: str


class ImportLensInputTypeDef(TypedDict):
    JSONString: str
    ClientRequestToken: str
    LensAlias: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]


class SelectedPillarOutputTypeDef(TypedDict):
    PillarId: NotRequired[str]
    SelectedQuestionIds: NotRequired[list[str]]


class SelectedPillarTypeDef(TypedDict):
    PillarId: NotRequired[str]
    SelectedQuestionIds: NotRequired[Sequence[str]]


class WorkloadProfileTypeDef(TypedDict):
    ProfileArn: NotRequired[str]
    ProfileVersion: NotRequired[str]


class PillarReviewSummaryTypeDef(TypedDict):
    PillarId: NotRequired[str]
    PillarName: NotRequired[str]
    Notes: NotRequired[str]
    RiskCounts: NotRequired[dict[RiskType, int]]
    PrioritizedRiskCounts: NotRequired[dict[RiskType, int]]


class LensShareSummaryTypeDef(TypedDict):
    ShareId: NotRequired[str]
    SharedWith: NotRequired[str]
    Status: NotRequired[ShareStatusType]
    StatusMessage: NotRequired[str]


class LensSummaryTypeDef(TypedDict):
    LensArn: NotRequired[str]
    LensAlias: NotRequired[str]
    LensName: NotRequired[str]
    LensType: NotRequired[LensTypeType]
    Description: NotRequired[str]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]
    LensVersion: NotRequired[str]
    Owner: NotRequired[str]
    LensStatus: NotRequired[LensStatusType]


class LensUpgradeSummaryTypeDef(TypedDict):
    WorkloadId: NotRequired[str]
    WorkloadName: NotRequired[str]
    LensAlias: NotRequired[str]
    LensArn: NotRequired[str]
    CurrentLensVersion: NotRequired[str]
    LatestLensVersion: NotRequired[str]
    ResourceArn: NotRequired[str]
    ResourceName: NotRequired[str]


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListAgentContextsRequestTypeDef(TypedDict):
    profileArn: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListAgentGoalsRequestTypeDef(TypedDict):
    profileArn: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListAgentOrganizationalReportsRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    state: NotRequired[OrganizationalReportStateType]


class OrganizationalReportSummaryTypeDef(TypedDict):
    reportId: str
    ownerAccountId: str
    organizationId: str
    state: OrganizationalReportStateType
    createdAt: datetime
    label: NotRequired[str]


class ListAgentProfilesRequestTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListAgentRecommendationGenerationsRequestTypeDef(TypedDict):
    profileArn: str
    recommendationType: NotRequired[RecommendationTypeType]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


ListAgentRecommendationItemsRequestTypeDef = TypedDict(
    "ListAgentRecommendationItemsRequestTypeDef",
    {
        "recommendationArn": str,
        "type": NotRequired[RecommendationItemTypeType],
        "maxResults": NotRequired[int],
        "nextToken": NotRequired[str],
    },
)


class ListAgentRecommendationsRequestTypeDef(TypedDict):
    profileArn: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    state: NotRequired[RecommendationStateType]
    pillar: NotRequired[PillarType]


class ListAnswersInputTypeDef(TypedDict):
    WorkloadId: str
    LensAlias: str
    PillarId: NotRequired[str]
    MilestoneNumber: NotRequired[int]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    QuestionPriority: NotRequired[QuestionPriorityType]


class ListCheckDetailsInputTypeDef(TypedDict):
    WorkloadId: str
    LensArn: str
    PillarId: str
    QuestionId: str
    ChoiceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListCheckSummariesInputTypeDef(TypedDict):
    WorkloadId: str
    LensArn: str
    PillarId: str
    QuestionId: str
    ChoiceId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListLensReviewImprovementsInputTypeDef(TypedDict):
    WorkloadId: str
    LensAlias: str
    PillarId: NotRequired[str]
    MilestoneNumber: NotRequired[int]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    QuestionPriority: NotRequired[QuestionPriorityType]


class ListLensReviewsInputTypeDef(TypedDict):
    WorkloadId: str
    MilestoneNumber: NotRequired[int]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListLensSharesInputTypeDef(TypedDict):
    LensAlias: str
    SharedWithPrefix: NotRequired[str]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    Status: NotRequired[ShareStatusType]


class ListLensesInputTypeDef(TypedDict):
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    LensType: NotRequired[LensTypeType]
    LensStatus: NotRequired[LensStatusTypeType]
    LensName: NotRequired[str]


class ListMilestonesInputTypeDef(TypedDict):
    WorkloadId: str
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListNotificationsInputTypeDef(TypedDict):
    WorkloadId: NotRequired[str]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    ResourceArn: NotRequired[str]


class ListProfileNotificationsInputTypeDef(TypedDict):
    WorkloadId: NotRequired[str]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


ProfileNotificationSummaryTypeDef = TypedDict(
    "ProfileNotificationSummaryTypeDef",
    {
        "CurrentProfileVersion": NotRequired[str],
        "LatestProfileVersion": NotRequired[str],
        "Type": NotRequired[ProfileNotificationTypeType],
        "ProfileArn": NotRequired[str],
        "ProfileName": NotRequired[str],
        "WorkloadId": NotRequired[str],
        "WorkloadName": NotRequired[str],
    },
)


class ListProfileSharesInputTypeDef(TypedDict):
    ProfileArn: str
    SharedWithPrefix: NotRequired[str]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    Status: NotRequired[ShareStatusType]


class ProfileShareSummaryTypeDef(TypedDict):
    ShareId: NotRequired[str]
    SharedWith: NotRequired[str]
    Status: NotRequired[ShareStatusType]
    StatusMessage: NotRequired[str]


class ListProfilesInputTypeDef(TypedDict):
    ProfileNamePrefix: NotRequired[str]
    ProfileOwnerType: NotRequired[ProfileOwnerTypeType]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ProfileSummaryTypeDef(TypedDict):
    ProfileArn: NotRequired[str]
    ProfileVersion: NotRequired[str]
    ProfileName: NotRequired[str]
    ProfileDescription: NotRequired[str]
    Owner: NotRequired[str]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


class ListReviewTemplateAnswersInputTypeDef(TypedDict):
    TemplateArn: str
    LensAlias: str
    PillarId: NotRequired[str]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ListReviewTemplatesInputTypeDef(TypedDict):
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class ReviewTemplateSummaryTypeDef(TypedDict):
    Description: NotRequired[str]
    Lenses: NotRequired[list[str]]
    Owner: NotRequired[str]
    UpdatedAt: NotRequired[datetime]
    TemplateArn: NotRequired[str]
    TemplateName: NotRequired[str]
    UpdateStatus: NotRequired[ReviewTemplateUpdateStatusType]


class ListShareInvitationsInputTypeDef(TypedDict):
    WorkloadNamePrefix: NotRequired[str]
    LensNamePrefix: NotRequired[str]
    ShareResourceType: NotRequired[ShareResourceTypeType]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    ProfileNamePrefix: NotRequired[str]
    TemplateNamePrefix: NotRequired[str]


class ShareInvitationSummaryTypeDef(TypedDict):
    ShareInvitationId: NotRequired[str]
    SharedBy: NotRequired[str]
    SharedWith: NotRequired[str]
    PermissionType: NotRequired[PermissionTypeType]
    ShareResourceType: NotRequired[ShareResourceTypeType]
    WorkloadName: NotRequired[str]
    WorkloadId: NotRequired[str]
    LensName: NotRequired[str]
    LensArn: NotRequired[str]
    ProfileName: NotRequired[str]
    ProfileArn: NotRequired[str]
    TemplateName: NotRequired[str]
    TemplateArn: NotRequired[str]


class ListTagsForResourceInputTypeDef(TypedDict):
    WorkloadArn: str


class ListTemplateSharesInputTypeDef(TypedDict):
    TemplateArn: str
    SharedWithPrefix: NotRequired[str]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    Status: NotRequired[ShareStatusType]


class TemplateShareSummaryTypeDef(TypedDict):
    ShareId: NotRequired[str]
    SharedWith: NotRequired[str]
    Status: NotRequired[ShareStatusType]
    StatusMessage: NotRequired[str]


class ListWorkloadSharesInputTypeDef(TypedDict):
    WorkloadId: str
    SharedWithPrefix: NotRequired[str]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]
    Status: NotRequired[ShareStatusType]


class WorkloadShareSummaryTypeDef(TypedDict):
    ShareId: NotRequired[str]
    SharedWith: NotRequired[str]
    PermissionType: NotRequired[PermissionTypeType]
    Status: NotRequired[ShareStatusType]
    StatusMessage: NotRequired[str]


class ListWorkloadsInputTypeDef(TypedDict):
    WorkloadNamePrefix: NotRequired[str]
    NextToken: NotRequired[str]
    MaxResults: NotRequired[int]


class OrganizationalAccountEntryOutputTypeDef(TypedDict):
    accountId: str
    regions: list[str]


class OrganizationalAccountEntryTypeDef(TypedDict):
    accountId: str
    regions: Sequence[str]


class OrganizationalUnitEntryOutputTypeDef(TypedDict):
    organizationalUnitId: str
    regions: list[str]


class OrganizationalUnitEntryTypeDef(TypedDict):
    organizationalUnitId: str
    regions: Sequence[str]


TimeWindowOutputTypeDef = TypedDict(
    "TimeWindowOutputTypeDef",
    {
        "from": NotRequired[datetime],
        "to": NotRequired[datetime],
    },
)


class QuestionDifferenceTypeDef(TypedDict):
    QuestionId: NotRequired[str]
    QuestionTitle: NotRequired[str]
    DifferenceStatus: NotRequired[DifferenceStatusType]


class PillarItemOutputTypeDef(TypedDict):
    pillar: PillarType
    ids: list[str]


class PillarItemTypeDef(TypedDict):
    pillar: PillarType
    ids: Sequence[str]


class PreferenceUpdateTypeDef(TypedDict):
    key: Literal["ORG_INTEGRATION"]
    state: PreferenceStateType


class ProfileChoiceTypeDef(TypedDict):
    ChoiceId: NotRequired[str]
    ChoiceTitle: NotRequired[str]
    ChoiceDescription: NotRequired[str]


class ProfileTemplateChoiceTypeDef(TypedDict):
    ChoiceId: NotRequired[str]
    ChoiceTitle: NotRequired[str]
    ChoiceDescription: NotRequired[str]


class PutAgentProfilePolicyRequestTypeDef(TypedDict):
    profileArn: str
    policy: str


PutAgentRecommendationFeedbackRequestTypeDef = TypedDict(
    "PutAgentRecommendationFeedbackRequestTypeDef",
    {
        "recommendationArn": str,
        "type": RecommendationFeedbackTypeType,
        "feedbackCategory": NotRequired[FeedbackCategoryType],
        "comments": NotRequired[str],
    },
)


class PutAgentRecommendationPolicyRequestTypeDef(TypedDict):
    recommendationArn: str
    policy: str


class ReviewTemplatePillarReviewSummaryTypeDef(TypedDict):
    PillarId: NotRequired[str]
    PillarName: NotRequired[str]
    Notes: NotRequired[str]
    QuestionCounts: NotRequired[dict[QuestionType, int]]


SendAgentOrganizationalReportDataToS3RequestTypeDef = TypedDict(
    "SendAgentOrganizationalReportDataToS3RequestTypeDef",
    {
        "reportId": str,
        "format": OrganizationalReportFormatType,
        "bucketArn": str,
        "objectKey": str,
    },
)


class ShareInvitationTypeDef(TypedDict):
    ShareInvitationId: NotRequired[str]
    ShareResourceType: NotRequired[ShareResourceTypeType]
    WorkloadId: NotRequired[str]
    LensAlias: NotRequired[str]
    LensArn: NotRequired[str]
    ProfileArn: NotRequired[str]
    TemplateArn: NotRequired[str]


class TagResourceInputTypeDef(TypedDict):
    WorkloadArn: str
    Tags: Mapping[str, str]


TimestampTypeDef = Union[datetime, str]


class UntagResourceInputTypeDef(TypedDict):
    WorkloadArn: str
    TagKeys: Sequence[str]


UpdateAgentGoalRequestTypeDef = TypedDict(
    "UpdateAgentGoalRequestTypeDef",
    {
        "profileArn": str,
        "id": str,
        "clientToken": NotRequired[str],
        "pillars": NotRequired[Sequence[PillarType]],
        "title": NotRequired[str],
        "description": NotRequired[str],
    },
)


class UpdateAgentRecommendationStatusRequestTypeDef(TypedDict):
    recommendationArn: str
    status: RecommendationStatusType
    updateReason: NotRequired[str]


class UpdateIntegrationInputTypeDef(TypedDict):
    WorkloadId: str
    ClientRequestToken: str
    IntegratingService: Literal["JIRA"]


class UpdateReviewTemplateInputTypeDef(TypedDict):
    TemplateArn: str
    TemplateName: NotRequired[str]
    Description: NotRequired[str]
    Notes: NotRequired[str]
    LensesToAssociate: NotRequired[Sequence[str]]
    LensesToDisassociate: NotRequired[Sequence[str]]


class UpdateReviewTemplateLensReviewInputTypeDef(TypedDict):
    TemplateArn: str
    LensAlias: str
    LensNotes: NotRequired[str]
    PillarNotes: NotRequired[Mapping[str, str]]


class UpdateShareInvitationInputTypeDef(TypedDict):
    ShareInvitationId: str
    ShareInvitationAction: ShareInvitationActionType


class UpdateWorkloadShareInputTypeDef(TypedDict):
    ShareId: str
    WorkloadId: str
    PermissionType: PermissionTypeType


class WorkloadShareTypeDef(TypedDict):
    ShareId: NotRequired[str]
    SharedBy: NotRequired[str]
    SharedWith: NotRequired[str]
    PermissionType: NotRequired[PermissionTypeType]
    Status: NotRequired[ShareStatusType]
    WorkloadName: NotRequired[str]
    WorkloadId: NotRequired[str]


class UpgradeLensReviewInputTypeDef(TypedDict):
    WorkloadId: str
    LensAlias: str
    MilestoneName: str
    ClientRequestToken: NotRequired[str]


class UpgradeProfileVersionInputTypeDef(TypedDict):
    WorkloadId: str
    ProfileArn: str
    MilestoneName: NotRequired[str]
    ClientRequestToken: NotRequired[str]


class UpgradeReviewTemplateLensReviewInputTypeDef(TypedDict):
    TemplateArn: str
    LensAlias: str
    ClientRequestToken: NotRequired[str]


class WorkloadDiscoveryConfigOutputTypeDef(TypedDict):
    TrustedAdvisorIntegrationStatus: NotRequired[TrustedAdvisorIntegrationStatusType]
    WorkloadResourceDefinition: NotRequired[list[DefinitionTypeType]]


class WorkloadDiscoveryConfigTypeDef(TypedDict):
    TrustedAdvisorIntegrationStatus: NotRequired[TrustedAdvisorIntegrationStatusType]
    WorkloadResourceDefinition: NotRequired[Sequence[DefinitionTypeType]]


class WorkloadJiraConfigurationOutputTypeDef(TypedDict):
    IssueManagementStatus: NotRequired[WorkloadIssueManagementStatusType]
    IssueManagementType: NotRequired[IssueManagementTypeType]
    JiraProjectKey: NotRequired[str]
    StatusMessage: NotRequired[str]


class UpdateGlobalSettingsInputTypeDef(TypedDict):
    OrganizationSharingStatus: NotRequired[OrganizationSharingStatusType]
    DiscoveryIntegrationStatus: NotRequired[DiscoveryIntegrationStatusType]
    JiraConfiguration: NotRequired[AccountJiraConfigurationInputTypeDef]


AdditionalResourcesTypeDef = TypedDict(
    "AdditionalResourcesTypeDef",
    {
        "Type": NotRequired[AdditionalResourceTypeType],
        "Content": NotRequired[list[ChoiceContentTypeDef]],
    },
)
AgentRecommendationGenerationSummaryTypeDef = TypedDict(
    "AgentRecommendationGenerationSummaryTypeDef",
    {
        "id": str,
        "profileArn": str,
        "status": GenerationStatusType,
        "createdBy": str,
        "createdAt": datetime,
        "name": NotRequired[str],
        "estimatedCompletionTime": NotRequired[datetime],
        "lastModifiedBy": NotRequired[str],
        "lastModifiedAt": NotRequired[datetime],
        "generationType": NotRequired[GenerationTypeType],
        "generationRecommendationTypes": NotRequired[list[RecommendationTypeType]],
        "startedAt": NotRequired[datetime],
        "endedAt": NotRequired[datetime],
        "errorDetails": NotRequired[ErrorDetailsTypeDef],
    },
)
AgentRecommendationItemSummaryTypeDef = TypedDict(
    "AgentRecommendationItemSummaryTypeDef",
    {
        "id": str,
        "recommendationArn": str,
        "type": RecommendationItemTypeType,
        "metadata": dict[str, Any],
        "createdBy": str,
        "createdAt": datetime,
        "lastModifiedBy": NotRequired[str],
        "lastModifiedAt": NotRequired[datetime],
        "autoRemediation": NotRequired[AutoRemediationTypeDef],
    },
)
AgentRecommendationRemediationTypeDef = TypedDict(
    "AgentRecommendationRemediationTypeDef",
    {
        "recommendationArn": str,
        "type": RemediationTypeType,
        "steps": list[RemediationStepTypeDef],
        "createdBy": str,
        "createdAt": datetime,
        "resourceLinks": NotRequired[list[ResourceLinkTypeDef]],
        "lastModifiedBy": NotRequired[str],
        "lastModifiedAt": NotRequired[datetime],
    },
)
AgentRecommendationSummaryTypeDef = TypedDict(
    "AgentRecommendationSummaryTypeDef",
    {
        "recommendationArn": str,
        "profileArn": str,
        "title": str,
        "description": str,
        "type": RecommendationTypeType,
        "pillar": PillarType,
        "priority": PriorityType,
        "effort": EffortType,
        "status": RecommendationStatusType,
        "state": RecommendationStateType,
        "impact": ImpactCategoryType,
        "roi": RoiTypeDef,
        "createdBy": str,
        "createdAt": datetime,
        "generationId": NotRequired[str],
        "updateReason": NotRequired[str],
        "numberOfResources": NotRequired[int],
        "awsServices": NotRequired[list[str]],
        "businessUnits": NotRequired[list[str]],
        "applications": NotRequired[list[str]],
        "lastModifiedBy": NotRequired[str],
        "lastModifiedAt": NotRequired[datetime],
    },
)
AggregationConfigurationUnionTypeDef = Union[
    AggregationConfigurationTypeDef, AggregationConfigurationOutputTypeDef
]


class QuestionMetricTypeDef(TypedDict):
    QuestionId: NotRequired[str]
    Risk: NotRequired[RiskType]
    BestPractices: NotRequired[list[BestPracticeTypeDef]]


class ImprovementSummaryTypeDef(TypedDict):
    QuestionId: NotRequired[str]
    PillarId: NotRequired[str]
    QuestionTitle: NotRequired[str]
    Risk: NotRequired[RiskType]
    ImprovementPlanUrl: NotRequired[str]
    ImprovementPlans: NotRequired[list[ChoiceImprovementPlanTypeDef]]
    JiraConfiguration: NotRequired[JiraConfigurationTypeDef]


class UpdateAnswerInputTypeDef(TypedDict):
    WorkloadId: str
    LensAlias: str
    QuestionId: str
    SelectedChoices: NotRequired[Sequence[str]]
    ChoiceUpdates: NotRequired[Mapping[str, ChoiceUpdateTypeDef]]
    Notes: NotRequired[str]
    IsApplicable: NotRequired[bool]
    Reason: NotRequired[AnswerReasonType]


class UpdateReviewTemplateAnswerInputTypeDef(TypedDict):
    TemplateArn: str
    LensAlias: str
    QuestionId: str
    SelectedChoices: NotRequired[Sequence[str]]
    ChoiceUpdates: NotRequired[Mapping[str, ChoiceUpdateTypeDef]]
    Notes: NotRequired[str]
    IsApplicable: NotRequired[bool]
    Reason: NotRequired[AnswerReasonType]


class ContextContentOutputTypeDef(TypedDict):
    accountIds: NotRequired[list[str]]
    regions: NotRequired[list[str]]
    awsServices: NotRequired[list[str]]
    resourceTypes: NotRequired[list[str]]
    resourceTags: NotRequired[list[ContextResourceTagTypeDef]]
    organizationalUnitIds: NotRequired[list[str]]
    applicationOverview: NotRequired[str]
    industry: NotRequired[str]
    applicationType: NotRequired[ApplicationTypeType]
    criticality: NotRequired[CriticalityType]
    architectureOverview: NotRequired[str]
    additionalContext: NotRequired[str]


class ContextContentTypeDef(TypedDict):
    accountIds: NotRequired[Sequence[str]]
    regions: NotRequired[Sequence[str]]
    awsServices: NotRequired[Sequence[str]]
    resourceTypes: NotRequired[Sequence[str]]
    resourceTags: NotRequired[Sequence[ContextResourceTagTypeDef]]
    organizationalUnitIds: NotRequired[Sequence[str]]
    applicationOverview: NotRequired[str]
    industry: NotRequired[str]
    applicationType: NotRequired[ApplicationTypeType]
    criticality: NotRequired[CriticalityType]
    architectureOverview: NotRequired[str]
    additionalContext: NotRequired[str]


class CoverageSummaryTypeDef(TypedDict):
    totalAccountsInScope: int
    accountsWithProfile: int
    accountsWithoutProfile: int
    failedAccountCount: int
    totalProfiles: int
    totalRecommendations: int
    recommendationCountByPillar: NotRequired[list[PillarCountTypeDef]]
    recommendationCountByPriority: NotRequired[list[PriorityCountTypeDef]]
    failedAccounts: NotRequired[list[FailedAccountTypeDef]]
    failedOrganizationalUnits: NotRequired[list[FailedOrganizationalUnitTypeDef]]


class CreateAgentBasicProfileRequestTypeDef(TypedDict):
    tags: NotRequired[Sequence[TagTypeDef]]


class CreateAgentBasicProfileResponseTypeDef(TypedDict):
    createdBy: str
    createdAt: datetime
    lastModifiedBy: str
    lastModifiedAt: datetime
    arn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAgentOrganizationalReportResponseTypeDef(TypedDict):
    reportId: str
    state: OrganizationalReportStateType
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAgentProfileResponseTypeDef(TypedDict):
    name: str
    displayName: str
    description: str
    businessOverview: str
    pillars: list[PillarType]
    deletionProtection: bool
    executionRoleArn: str
    aggregationConfiguration: list[AggregationConfigurationOutputTypeDef]
    arn: str
    eligibleForScheduledGeneration: bool
    eligibleForArchitectureGeneration: bool
    fieldErrors: dict[str, str]
    tags: list[TagTypeDef]
    createdBy: str
    createdAt: datetime
    lastModifiedBy: str
    lastModifiedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class CreateLensShareOutputTypeDef(TypedDict):
    ShareId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateLensVersionOutputTypeDef(TypedDict):
    LensArn: str
    LensVersion: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateMilestoneOutputTypeDef(TypedDict):
    WorkloadId: str
    MilestoneNumber: int
    ResponseMetadata: ResponseMetadataTypeDef


class CreateProfileOutputTypeDef(TypedDict):
    ProfileArn: str
    ProfileVersion: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateProfileShareOutputTypeDef(TypedDict):
    ShareId: str
    ProfileArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateReviewTemplateOutputTypeDef(TypedDict):
    TemplateArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateTemplateShareOutputTypeDef(TypedDict):
    TemplateArn: str
    ShareId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateWorkloadOutputTypeDef(TypedDict):
    WorkloadId: str
    WorkloadArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateWorkloadShareOutputTypeDef(TypedDict):
    WorkloadId: str
    ShareId: str
    ResponseMetadata: ResponseMetadataTypeDef


class EmptyResponseMetadataTypeDef(TypedDict):
    ResponseMetadata: ResponseMetadataTypeDef


class ExportLensOutputTypeDef(TypedDict):
    LensJSON: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetAgentOrganizationalReportDataResponseTypeDef(TypedDict):
    downloadUrl: str
    expiresAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetAgentProfilePolicyResponseTypeDef(TypedDict):
    profileArn: str
    policy: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetAgentRecommendationPolicyResponseTypeDef(TypedDict):
    recommendationArn: str
    policy: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetGlobalSettingsOutputTypeDef(TypedDict):
    OrganizationSharingStatus: OrganizationSharingStatusType
    DiscoveryIntegrationStatus: DiscoveryIntegrationStatusType
    JiraConfiguration: AccountJiraConfigurationOutputTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ImportLensOutputTypeDef(TypedDict):
    LensArn: str
    Status: ImportLensStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class ListCheckDetailsOutputTypeDef(TypedDict):
    CheckDetails: list[CheckDetailTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListCheckSummariesOutputTypeDef(TypedDict):
    CheckSummaries: list[CheckSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListTagsForResourceOutputTypeDef(TypedDict):
    Tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class SendAgentOrganizationalReportDataToS3ResponseTypeDef(TypedDict):
    deliveredTo: str
    ResponseMetadata: ResponseMetadataTypeDef


StartAgentRecommendationGenerationResponseTypeDef = TypedDict(
    "StartAgentRecommendationGenerationResponseTypeDef",
    {
        "id": str,
        "profileArn": str,
        "name": str,
        "status": GenerationStatusType,
        "estimatedCompletionTime": datetime,
        "createdBy": str,
        "createdAt": datetime,
        "lastModifiedBy": str,
        "lastModifiedAt": datetime,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class UpdateAgentProfileResponseTypeDef(TypedDict):
    name: str
    displayName: str
    description: str
    businessOverview: str
    pillars: list[PillarType]
    deletionProtection: bool
    executionRoleArn: str
    aggregationConfiguration: list[AggregationConfigurationOutputTypeDef]
    arn: str
    eligibleForScheduledGeneration: bool
    eligibleForArchitectureGeneration: bool
    fieldErrors: dict[str, str]
    createdBy: str
    createdAt: datetime
    lastModifiedBy: str
    lastModifiedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAgentGoalResponseTypeDef(TypedDict):
    goal: GoalSummaryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetAgentGoalResponseTypeDef(TypedDict):
    goal: GoalSummaryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListAgentGoalsResponseTypeDef(TypedDict):
    items: list[GoalSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class UpdateAgentGoalResponseTypeDef(TypedDict):
    goal: GoalSummaryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateProfileInputTypeDef(TypedDict):
    ProfileName: str
    ProfileDescription: str
    ProfileQuestions: Sequence[ProfileQuestionUpdateTypeDef]
    ClientRequestToken: str
    Tags: NotRequired[Mapping[str, str]]


class UpdateProfileInputTypeDef(TypedDict):
    ProfileArn: str
    ProfileDescription: NotRequired[str]
    ProfileQuestions: NotRequired[Sequence[ProfileQuestionUpdateTypeDef]]


class GetAgentOrganizationalReportRequestWaitTypeDef(TypedDict):
    reportId: str
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class GetAgentPreferencesResponseTypeDef(TypedDict):
    preferences: list[PreferenceEntryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GetLensOutputTypeDef(TypedDict):
    Lens: LensTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetLensReviewReportOutputTypeDef(TypedDict):
    WorkloadId: str
    MilestoneNumber: int
    LensReviewReport: LensReviewReportTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetReviewTemplateOutputTypeDef(TypedDict):
    ReviewTemplate: ReviewTemplateTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateReviewTemplateOutputTypeDef(TypedDict):
    ReviewTemplate: ReviewTemplateTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class JiraSelectedQuestionConfigurationOutputTypeDef(TypedDict):
    SelectedPillars: NotRequired[list[SelectedPillarOutputTypeDef]]


class JiraSelectedQuestionConfigurationTypeDef(TypedDict):
    SelectedPillars: NotRequired[Sequence[SelectedPillarTypeDef]]


class LensReviewSummaryTypeDef(TypedDict):
    LensAlias: NotRequired[str]
    LensArn: NotRequired[str]
    LensVersion: NotRequired[str]
    LensName: NotRequired[str]
    LensStatus: NotRequired[LensStatusType]
    UpdatedAt: NotRequired[datetime]
    RiskCounts: NotRequired[dict[RiskType, int]]
    Profiles: NotRequired[list[WorkloadProfileTypeDef]]
    PrioritizedRiskCounts: NotRequired[dict[RiskType, int]]


class WorkloadSummaryTypeDef(TypedDict):
    WorkloadId: NotRequired[str]
    WorkloadArn: NotRequired[str]
    WorkloadName: NotRequired[str]
    Owner: NotRequired[str]
    UpdatedAt: NotRequired[datetime]
    Lenses: NotRequired[list[str]]
    RiskCounts: NotRequired[dict[RiskType, int]]
    ImprovementStatus: NotRequired[WorkloadImprovementStatusType]
    Profiles: NotRequired[list[WorkloadProfileTypeDef]]
    PrioritizedRiskCounts: NotRequired[dict[RiskType, int]]


class ListLensSharesOutputTypeDef(TypedDict):
    LensShareSummaries: list[LensShareSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListLensesOutputTypeDef(TypedDict):
    LensSummaries: list[LensSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


NotificationSummaryTypeDef = TypedDict(
    "NotificationSummaryTypeDef",
    {
        "Type": NotRequired[NotificationTypeType],
        "LensUpgradeSummary": NotRequired[LensUpgradeSummaryTypeDef],
    },
)


class ListAgentContextsRequestPaginateTypeDef(TypedDict):
    profileArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAgentGoalsRequestPaginateTypeDef(TypedDict):
    profileArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAgentOrganizationalReportsRequestPaginateTypeDef(TypedDict):
    state: NotRequired[OrganizationalReportStateType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAgentProfilesRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAgentRecommendationGenerationsRequestPaginateTypeDef(TypedDict):
    profileArn: str
    recommendationType: NotRequired[RecommendationTypeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


ListAgentRecommendationItemsRequestPaginateTypeDef = TypedDict(
    "ListAgentRecommendationItemsRequestPaginateTypeDef",
    {
        "recommendationArn": str,
        "type": NotRequired[RecommendationItemTypeType],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)


class ListAgentRecommendationsRequestPaginateTypeDef(TypedDict):
    profileArn: str
    state: NotRequired[RecommendationStateType]
    pillar: NotRequired[PillarType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAgentOrganizationalReportsResponseTypeDef(TypedDict):
    items: list[OrganizationalReportSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListProfileNotificationsOutputTypeDef(TypedDict):
    NotificationSummaries: list[ProfileNotificationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListProfileSharesOutputTypeDef(TypedDict):
    ProfileShareSummaries: list[ProfileShareSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListProfilesOutputTypeDef(TypedDict):
    ProfileSummaries: list[ProfileSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListReviewTemplatesOutputTypeDef(TypedDict):
    ReviewTemplates: list[ReviewTemplateSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListShareInvitationsOutputTypeDef(TypedDict):
    ShareInvitationSummaries: list[ShareInvitationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListTemplateSharesOutputTypeDef(TypedDict):
    TemplateArn: str
    TemplateShareSummaries: list[TemplateShareSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListWorkloadSharesOutputTypeDef(TypedDict):
    WorkloadId: str
    WorkloadShareSummaries: list[WorkloadShareSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class OrganizationalAggregationConfigurationOutputTypeDef(TypedDict):
    organizationalUnits: NotRequired[list[OrganizationalUnitEntryOutputTypeDef]]
    accounts: NotRequired[list[OrganizationalAccountEntryOutputTypeDef]]


class OrganizationalAggregationConfigurationTypeDef(TypedDict):
    organizationalUnits: NotRequired[Sequence[OrganizationalUnitEntryTypeDef]]
    accounts: NotRequired[Sequence[OrganizationalAccountEntryTypeDef]]


class OrganizationalReportFiltersOutputTypeDef(TypedDict):
    accountIds: NotRequired[list[str]]
    organizationalUnitIds: NotRequired[list[str]]
    pillars: NotRequired[list[PillarType]]
    recommendationTypes: NotRequired[list[RecommendationTypeType]]
    statuses: NotRequired[list[RecommendationStatusType]]
    priorities: NotRequired[list[PriorityType]]
    createdAtRange: NotRequired[TimeWindowOutputTypeDef]
    updatedAtRange: NotRequired[TimeWindowOutputTypeDef]


class PillarDifferenceTypeDef(TypedDict):
    PillarId: NotRequired[str]
    PillarName: NotRequired[str]
    DifferenceStatus: NotRequired[DifferenceStatusType]
    QuestionDifferences: NotRequired[list[QuestionDifferenceTypeDef]]


class ScopeOutputTypeDef(TypedDict):
    pillars: list[PillarType]
    goalIds: NotRequired[list[str]]
    items: NotRequired[list[PillarItemOutputTypeDef]]


class ScopeTypeDef(TypedDict):
    pillars: Sequence[PillarType]
    goalIds: NotRequired[Sequence[str]]
    items: NotRequired[Sequence[PillarItemTypeDef]]


class PutAgentPreferencesRequestTypeDef(TypedDict):
    preferences: Sequence[PreferenceUpdateTypeDef]


class ProfileQuestionTypeDef(TypedDict):
    QuestionId: NotRequired[str]
    QuestionTitle: NotRequired[str]
    QuestionDescription: NotRequired[str]
    QuestionChoices: NotRequired[list[ProfileChoiceTypeDef]]
    SelectedChoiceIds: NotRequired[list[str]]
    MinSelectedChoices: NotRequired[int]
    MaxSelectedChoices: NotRequired[int]


class ProfileTemplateQuestionTypeDef(TypedDict):
    QuestionId: NotRequired[str]
    QuestionTitle: NotRequired[str]
    QuestionDescription: NotRequired[str]
    QuestionChoices: NotRequired[list[ProfileTemplateChoiceTypeDef]]
    MinSelectedChoices: NotRequired[int]
    MaxSelectedChoices: NotRequired[int]


class ReviewTemplateLensReviewTypeDef(TypedDict):
    LensAlias: NotRequired[str]
    LensArn: NotRequired[str]
    LensVersion: NotRequired[str]
    LensName: NotRequired[str]
    LensStatus: NotRequired[LensStatusType]
    PillarReviewSummaries: NotRequired[list[ReviewTemplatePillarReviewSummaryTypeDef]]
    UpdatedAt: NotRequired[datetime]
    Notes: NotRequired[str]
    QuestionCounts: NotRequired[dict[QuestionType, int]]
    NextToken: NotRequired[str]


class UpdateShareInvitationOutputTypeDef(TypedDict):
    ShareInvitation: ShareInvitationTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


TimeWindowTypeDef = TypedDict(
    "TimeWindowTypeDef",
    {
        "from": NotRequired[TimestampTypeDef],
        "to": NotRequired[TimestampTypeDef],
    },
)


class UpdateWorkloadShareOutputTypeDef(TypedDict):
    WorkloadId: str
    WorkloadShare: WorkloadShareTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


WorkloadDiscoveryConfigUnionTypeDef = Union[
    WorkloadDiscoveryConfigTypeDef, WorkloadDiscoveryConfigOutputTypeDef
]


class WorkloadTypeDef(TypedDict):
    WorkloadId: NotRequired[str]
    WorkloadArn: NotRequired[str]
    WorkloadName: NotRequired[str]
    Description: NotRequired[str]
    Environment: NotRequired[WorkloadEnvironmentType]
    UpdatedAt: NotRequired[datetime]
    AccountIds: NotRequired[list[str]]
    AwsRegions: NotRequired[list[str]]
    NonAwsRegions: NotRequired[list[str]]
    ArchitecturalDesign: NotRequired[str]
    ReviewOwner: NotRequired[str]
    ReviewRestrictionDate: NotRequired[datetime]
    IsReviewOwnerUpdateAcknowledged: NotRequired[bool]
    IndustryType: NotRequired[str]
    Industry: NotRequired[str]
    Notes: NotRequired[str]
    ImprovementStatus: NotRequired[WorkloadImprovementStatusType]
    RiskCounts: NotRequired[dict[RiskType, int]]
    PillarPriorities: NotRequired[list[str]]
    Lenses: NotRequired[list[str]]
    Owner: NotRequired[str]
    ShareInvitationId: NotRequired[str]
    Tags: NotRequired[dict[str, str]]
    DiscoveryConfig: NotRequired[WorkloadDiscoveryConfigOutputTypeDef]
    Applications: NotRequired[list[str]]
    Profiles: NotRequired[list[WorkloadProfileTypeDef]]
    PrioritizedRiskCounts: NotRequired[dict[RiskType, int]]
    JiraConfiguration: NotRequired[WorkloadJiraConfigurationOutputTypeDef]


class ChoiceTypeDef(TypedDict):
    ChoiceId: NotRequired[str]
    Title: NotRequired[str]
    Description: NotRequired[str]
    HelpfulResource: NotRequired[ChoiceContentTypeDef]
    ImprovementPlan: NotRequired[ChoiceContentTypeDef]
    AdditionalResources: NotRequired[list[AdditionalResourcesTypeDef]]


class ListAgentRecommendationGenerationsResponseTypeDef(TypedDict):
    items: list[AgentRecommendationGenerationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListAgentRecommendationItemsResponseTypeDef(TypedDict):
    items: list[AgentRecommendationItemSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


GetAgentRecommendationResponseTypeDef = TypedDict(
    "GetAgentRecommendationResponseTypeDef",
    {
        "recommendationArn": str,
        "profileArn": str,
        "generationId": str,
        "title": str,
        "description": str,
        "type": RecommendationTypeType,
        "pillar": PillarType,
        "priority": PriorityType,
        "effort": EffortType,
        "status": RecommendationStatusType,
        "state": RecommendationStateType,
        "updateReason": str,
        "impact": ImpactCategoryType,
        "roi": RoiTypeDef,
        "numberOfResources": int,
        "awsServices": list[str],
        "businessUnits": list[str],
        "applications": list[str],
        "impactDetails": list[str],
        "insights": list[InsightTypeDef],
        "highlights": list[str],
        "remediationSummary": RemediationSummaryTypeDef,
        "crossPillarBenefits": list[CrossPillarBenefitTypeDef],
        "tradeOffs": list[TradeOffTypeDef],
        "sources": list[RecommendationSourceType],
        "goals": list[RecommendationGoalTypeDef],
        "tags": list[TagTypeDef],
        "createdBy": str,
        "createdAt": datetime,
        "lastModifiedBy": str,
        "lastModifiedAt": datetime,
        "remediations": list[AgentRecommendationRemediationTypeDef],
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class ListAgentRecommendationsResponseTypeDef(TypedDict):
    items: list[AgentRecommendationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateAgentProfileRequestTypeDef(TypedDict):
    name: str
    pillars: Sequence[PillarType]
    executionRoleArn: str
    aggregationConfiguration: Sequence[AggregationConfigurationUnionTypeDef]
    displayName: NotRequired[str]
    description: NotRequired[str]
    businessOverview: NotRequired[str]
    deletionProtection: NotRequired[bool]
    clientToken: NotRequired[str]
    tags: NotRequired[Sequence[TagTypeDef]]


class UpdateAgentProfileRequestTypeDef(TypedDict):
    profileArn: str
    clientToken: NotRequired[str]
    displayName: NotRequired[str]
    description: NotRequired[str]
    executionRoleArn: NotRequired[str]
    aggregationConfiguration: NotRequired[Sequence[AggregationConfigurationUnionTypeDef]]
    businessOverview: NotRequired[str]
    pillars: NotRequired[Sequence[PillarType]]
    deletionProtection: NotRequired[bool]


class PillarMetricTypeDef(TypedDict):
    PillarId: NotRequired[str]
    RiskCounts: NotRequired[dict[RiskType, int]]
    Questions: NotRequired[list[QuestionMetricTypeDef]]


class ListLensReviewImprovementsOutputTypeDef(TypedDict):
    WorkloadId: str
    MilestoneNumber: int
    LensAlias: str
    LensArn: str
    ImprovementSummaries: list[ImprovementSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


ContextSummaryTypeDef = TypedDict(
    "ContextSummaryTypeDef",
    {
        "id": str,
        "profileArn": str,
        "title": str,
        "contextType": Literal["APPLICATION"],
        "content": ContextContentOutputTypeDef,
        "createdBy": str,
        "createdAt": datetime,
        "applicationType": NotRequired[ApplicationTypeType],
        "criticality": NotRequired[CriticalityType],
        "lastModifiedBy": NotRequired[str],
        "lastModifiedAt": NotRequired[datetime],
    },
)
ContextContentUnionTypeDef = Union[ContextContentTypeDef, ContextContentOutputTypeDef]


class LensReviewTypeDef(TypedDict):
    LensAlias: NotRequired[str]
    LensArn: NotRequired[str]
    LensVersion: NotRequired[str]
    LensName: NotRequired[str]
    LensStatus: NotRequired[LensStatusType]
    PillarReviewSummaries: NotRequired[list[PillarReviewSummaryTypeDef]]
    JiraConfiguration: NotRequired[JiraSelectedQuestionConfigurationOutputTypeDef]
    UpdatedAt: NotRequired[datetime]
    Notes: NotRequired[str]
    RiskCounts: NotRequired[dict[RiskType, int]]
    NextToken: NotRequired[str]
    Profiles: NotRequired[list[WorkloadProfileTypeDef]]
    PrioritizedRiskCounts: NotRequired[dict[RiskType, int]]


JiraSelectedQuestionConfigurationUnionTypeDef = Union[
    JiraSelectedQuestionConfigurationTypeDef, JiraSelectedQuestionConfigurationOutputTypeDef
]


class ListLensReviewsOutputTypeDef(TypedDict):
    WorkloadId: str
    MilestoneNumber: int
    LensReviewSummaries: list[LensReviewSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListWorkloadsOutputTypeDef(TypedDict):
    WorkloadSummaries: list[WorkloadSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class MilestoneSummaryTypeDef(TypedDict):
    MilestoneNumber: NotRequired[int]
    MilestoneName: NotRequired[str]
    RecordedAt: NotRequired[datetime]
    WorkloadSummary: NotRequired[WorkloadSummaryTypeDef]


class ListNotificationsOutputTypeDef(TypedDict):
    NotificationSummaries: list[NotificationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class AgentProfileSummaryTypeDef(TypedDict):
    name: str
    arn: str
    createdBy: str
    createdAt: datetime
    displayName: NotRequired[str]
    description: NotRequired[str]
    businessOverview: NotRequired[str]
    pillars: NotRequired[list[PillarType]]
    deletionProtection: NotRequired[bool]
    profileType: NotRequired[ProfileTypeType]
    executionRoleArn: NotRequired[str]
    aggregationConfiguration: NotRequired[list[AggregationConfigurationOutputTypeDef]]
    eligibleForScheduledGeneration: NotRequired[bool]
    eligibleForArchitectureGeneration: NotRequired[bool]
    fieldErrors: NotRequired[dict[str, str]]
    lastModifiedBy: NotRequired[str]
    lastModifiedAt: NotRequired[datetime]
    organizationalAggregationConfiguration: NotRequired[
        OrganizationalAggregationConfigurationOutputTypeDef
    ]


class CreateAgentOrganizationalProfileResponseTypeDef(TypedDict):
    name: str
    displayName: str
    description: str
    businessOverview: str
    pillars: list[PillarType]
    deletionProtection: bool
    organizationId: str
    organizationalAggregationConfiguration: OrganizationalAggregationConfigurationOutputTypeDef
    arn: str
    eligibleForScheduledGeneration: bool
    eligibleForArchitectureGeneration: bool
    fieldErrors: dict[str, str]
    tags: list[TagTypeDef]
    createdBy: str
    createdAt: datetime
    lastModifiedBy: str
    lastModifiedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetAgentProfileResponseTypeDef(TypedDict):
    name: str
    displayName: str
    description: str
    businessOverview: str
    pillars: list[PillarType]
    deletionProtection: bool
    profileType: ProfileTypeType
    executionRoleArn: str
    aggregationConfiguration: list[AggregationConfigurationOutputTypeDef]
    arn: str
    eligibleForScheduledGeneration: bool
    eligibleForArchitectureGeneration: bool
    fieldErrors: dict[str, str]
    tags: list[TagTypeDef]
    createdBy: str
    createdAt: datetime
    lastModifiedBy: str
    lastModifiedAt: datetime
    organizationalAggregationConfiguration: OrganizationalAggregationConfigurationOutputTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateAgentOrganizationalProfileResponseTypeDef(TypedDict):
    name: str
    displayName: str
    description: str
    businessOverview: str
    pillars: list[PillarType]
    deletionProtection: bool
    organizationId: str
    organizationalAggregationConfiguration: OrganizationalAggregationConfigurationOutputTypeDef
    arn: str
    eligibleForScheduledGeneration: bool
    eligibleForArchitectureGeneration: bool
    fieldErrors: dict[str, str]
    createdBy: str
    createdAt: datetime
    lastModifiedBy: str
    lastModifiedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


OrganizationalAggregationConfigurationUnionTypeDef = Union[
    OrganizationalAggregationConfigurationTypeDef,
    OrganizationalAggregationConfigurationOutputTypeDef,
]


class GetAgentOrganizationalReportResponseTypeDef(TypedDict):
    reportId: str
    ownerAccountId: str
    organizationId: str
    label: str
    state: OrganizationalReportStateType
    createdAt: datetime
    filters: OrganizationalReportFiltersOutputTypeDef
    coverageSummary: CoverageSummaryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class VersionDifferencesTypeDef(TypedDict):
    PillarDifferences: NotRequired[list[PillarDifferenceTypeDef]]


GetAgentRecommendationGenerationResponseTypeDef = TypedDict(
    "GetAgentRecommendationGenerationResponseTypeDef",
    {
        "id": str,
        "profileArn": str,
        "name": str,
        "status": GenerationStatusType,
        "estimatedCompletionTime": datetime,
        "createdBy": str,
        "createdAt": datetime,
        "lastModifiedBy": str,
        "lastModifiedAt": datetime,
        "generationType": GenerationTypeType,
        "generationRecommendationTypes": list[RecommendationTypeType],
        "startedAt": datetime,
        "endedAt": datetime,
        "errorDetails": ErrorDetailsTypeDef,
        "additionalContext": dict[str, Any],
        "scope": ScopeOutputTypeDef,
        "progress": ProgressTypeDef,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
ScopeUnionTypeDef = Union[ScopeTypeDef, ScopeOutputTypeDef]


class ProfileTypeDef(TypedDict):
    ProfileArn: NotRequired[str]
    ProfileVersion: NotRequired[str]
    ProfileName: NotRequired[str]
    ProfileDescription: NotRequired[str]
    ProfileQuestions: NotRequired[list[ProfileQuestionTypeDef]]
    Owner: NotRequired[str]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]
    ShareInvitationId: NotRequired[str]
    Tags: NotRequired[dict[str, str]]


class ProfileTemplateTypeDef(TypedDict):
    TemplateName: NotRequired[str]
    TemplateQuestions: NotRequired[list[ProfileTemplateQuestionTypeDef]]
    CreatedAt: NotRequired[datetime]
    UpdatedAt: NotRequired[datetime]


class GetReviewTemplateLensReviewOutputTypeDef(TypedDict):
    TemplateArn: str
    LensReview: ReviewTemplateLensReviewTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateReviewTemplateLensReviewOutputTypeDef(TypedDict):
    TemplateArn: str
    LensReview: ReviewTemplateLensReviewTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class OrganizationalReportFiltersTypeDef(TypedDict):
    accountIds: NotRequired[Sequence[str]]
    organizationalUnitIds: NotRequired[Sequence[str]]
    pillars: NotRequired[Sequence[PillarType]]
    recommendationTypes: NotRequired[Sequence[RecommendationTypeType]]
    statuses: NotRequired[Sequence[RecommendationStatusType]]
    priorities: NotRequired[Sequence[PriorityType]]
    createdAtRange: NotRequired[TimeWindowTypeDef]
    updatedAtRange: NotRequired[TimeWindowTypeDef]


class CreateWorkloadInputTypeDef(TypedDict):
    WorkloadName: str
    Description: str
    Environment: WorkloadEnvironmentType
    Lenses: Sequence[str]
    ClientRequestToken: str
    AccountIds: NotRequired[Sequence[str]]
    AwsRegions: NotRequired[Sequence[str]]
    NonAwsRegions: NotRequired[Sequence[str]]
    PillarPriorities: NotRequired[Sequence[str]]
    ArchitecturalDesign: NotRequired[str]
    ReviewOwner: NotRequired[str]
    IndustryType: NotRequired[str]
    Industry: NotRequired[str]
    Notes: NotRequired[str]
    Tags: NotRequired[Mapping[str, str]]
    DiscoveryConfig: NotRequired[WorkloadDiscoveryConfigUnionTypeDef]
    Applications: NotRequired[Sequence[str]]
    ProfileArns: NotRequired[Sequence[str]]
    ReviewTemplateArns: NotRequired[Sequence[str]]
    JiraConfiguration: NotRequired[WorkloadJiraConfigurationInputTypeDef]


class UpdateWorkloadInputTypeDef(TypedDict):
    WorkloadId: str
    WorkloadName: NotRequired[str]
    Description: NotRequired[str]
    Environment: NotRequired[WorkloadEnvironmentType]
    AccountIds: NotRequired[Sequence[str]]
    AwsRegions: NotRequired[Sequence[str]]
    NonAwsRegions: NotRequired[Sequence[str]]
    PillarPriorities: NotRequired[Sequence[str]]
    ArchitecturalDesign: NotRequired[str]
    ReviewOwner: NotRequired[str]
    IsReviewOwnerUpdateAcknowledged: NotRequired[bool]
    IndustryType: NotRequired[str]
    Industry: NotRequired[str]
    Notes: NotRequired[str]
    ImprovementStatus: NotRequired[WorkloadImprovementStatusType]
    DiscoveryConfig: NotRequired[WorkloadDiscoveryConfigUnionTypeDef]
    Applications: NotRequired[Sequence[str]]
    JiraConfiguration: NotRequired[WorkloadJiraConfigurationInputTypeDef]


class GetWorkloadOutputTypeDef(TypedDict):
    Workload: WorkloadTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class MilestoneTypeDef(TypedDict):
    MilestoneNumber: NotRequired[int]
    MilestoneName: NotRequired[str]
    RecordedAt: NotRequired[datetime]
    Workload: NotRequired[WorkloadTypeDef]


class UpdateWorkloadOutputTypeDef(TypedDict):
    Workload: WorkloadTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


AnswerSummaryTypeDef = TypedDict(
    "AnswerSummaryTypeDef",
    {
        "QuestionId": NotRequired[str],
        "PillarId": NotRequired[str],
        "QuestionTitle": NotRequired[str],
        "Choices": NotRequired[list[ChoiceTypeDef]],
        "SelectedChoices": NotRequired[list[str]],
        "ChoiceAnswerSummaries": NotRequired[list[ChoiceAnswerSummaryTypeDef]],
        "IsApplicable": NotRequired[bool],
        "Risk": NotRequired[RiskType],
        "Reason": NotRequired[AnswerReasonType],
        "QuestionType": NotRequired[QuestionTypeType],
        "JiraConfiguration": NotRequired[JiraConfigurationTypeDef],
    },
)


class AnswerTypeDef(TypedDict):
    QuestionId: NotRequired[str]
    PillarId: NotRequired[str]
    QuestionTitle: NotRequired[str]
    QuestionDescription: NotRequired[str]
    ImprovementPlanUrl: NotRequired[str]
    HelpfulResourceUrl: NotRequired[str]
    HelpfulResourceDisplayText: NotRequired[str]
    Choices: NotRequired[list[ChoiceTypeDef]]
    SelectedChoices: NotRequired[list[str]]
    ChoiceAnswers: NotRequired[list[ChoiceAnswerTypeDef]]
    IsApplicable: NotRequired[bool]
    Risk: NotRequired[RiskType]
    Notes: NotRequired[str]
    Reason: NotRequired[AnswerReasonType]
    JiraConfiguration: NotRequired[JiraConfigurationTypeDef]


ReviewTemplateAnswerSummaryTypeDef = TypedDict(
    "ReviewTemplateAnswerSummaryTypeDef",
    {
        "QuestionId": NotRequired[str],
        "PillarId": NotRequired[str],
        "QuestionTitle": NotRequired[str],
        "Choices": NotRequired[list[ChoiceTypeDef]],
        "SelectedChoices": NotRequired[list[str]],
        "ChoiceAnswerSummaries": NotRequired[list[ChoiceAnswerSummaryTypeDef]],
        "IsApplicable": NotRequired[bool],
        "AnswerStatus": NotRequired[ReviewTemplateAnswerStatusType],
        "Reason": NotRequired[AnswerReasonType],
        "QuestionType": NotRequired[QuestionTypeType],
    },
)


class ReviewTemplateAnswerTypeDef(TypedDict):
    QuestionId: NotRequired[str]
    PillarId: NotRequired[str]
    QuestionTitle: NotRequired[str]
    QuestionDescription: NotRequired[str]
    ImprovementPlanUrl: NotRequired[str]
    HelpfulResourceUrl: NotRequired[str]
    HelpfulResourceDisplayText: NotRequired[str]
    Choices: NotRequired[list[ChoiceTypeDef]]
    SelectedChoices: NotRequired[list[str]]
    ChoiceAnswers: NotRequired[list[ChoiceAnswerTypeDef]]
    IsApplicable: NotRequired[bool]
    AnswerStatus: NotRequired[ReviewTemplateAnswerStatusType]
    Notes: NotRequired[str]
    Reason: NotRequired[AnswerReasonType]


class LensMetricTypeDef(TypedDict):
    LensArn: NotRequired[str]
    Pillars: NotRequired[list[PillarMetricTypeDef]]
    RiskCounts: NotRequired[dict[RiskType, int]]


class CreateAgentContextResponseTypeDef(TypedDict):
    context: ContextSummaryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetAgentContextResponseTypeDef(TypedDict):
    context: ContextSummaryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListAgentContextsResponseTypeDef(TypedDict):
    items: list[ContextSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class UpdateAgentContextResponseTypeDef(TypedDict):
    context: ContextSummaryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateAgentContextRequestTypeDef(TypedDict):
    profileArn: str
    title: str
    contextType: Literal["APPLICATION"]
    content: ContextContentUnionTypeDef
    clientToken: NotRequired[str]


UpdateAgentContextRequestTypeDef = TypedDict(
    "UpdateAgentContextRequestTypeDef",
    {
        "profileArn": str,
        "id": str,
        "clientToken": NotRequired[str],
        "title": NotRequired[str],
        "content": NotRequired[ContextContentUnionTypeDef],
    },
)


class GetLensReviewOutputTypeDef(TypedDict):
    WorkloadId: str
    MilestoneNumber: int
    LensReview: LensReviewTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateLensReviewOutputTypeDef(TypedDict):
    WorkloadId: str
    LensReview: LensReviewTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateLensReviewInputTypeDef(TypedDict):
    WorkloadId: str
    LensAlias: str
    LensNotes: NotRequired[str]
    PillarNotes: NotRequired[Mapping[str, str]]
    JiraConfiguration: NotRequired[JiraSelectedQuestionConfigurationUnionTypeDef]


class ListMilestonesOutputTypeDef(TypedDict):
    WorkloadId: str
    MilestoneSummaries: list[MilestoneSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class ListAgentProfilesResponseTypeDef(TypedDict):
    items: list[AgentProfileSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateAgentOrganizationalProfileRequestTypeDef(TypedDict):
    name: str
    pillars: Sequence[PillarType]
    displayName: NotRequired[str]
    description: NotRequired[str]
    businessOverview: NotRequired[str]
    deletionProtection: NotRequired[bool]
    clientToken: NotRequired[str]
    organizationalAggregationConfiguration: NotRequired[
        OrganizationalAggregationConfigurationUnionTypeDef
    ]
    tags: NotRequired[Sequence[TagTypeDef]]


class UpdateAgentOrganizationalProfileRequestTypeDef(TypedDict):
    profileArn: str
    clientToken: NotRequired[str]
    displayName: NotRequired[str]
    description: NotRequired[str]
    businessOverview: NotRequired[str]
    pillars: NotRequired[Sequence[PillarType]]
    deletionProtection: NotRequired[bool]
    organizationalAggregationConfiguration: NotRequired[
        OrganizationalAggregationConfigurationUnionTypeDef
    ]


class GetLensVersionDifferenceOutputTypeDef(TypedDict):
    LensAlias: str
    LensArn: str
    BaseLensVersion: str
    TargetLensVersion: str
    LatestLensVersion: str
    VersionDifferences: VersionDifferencesTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


StartAgentRecommendationGenerationRequestTypeDef = TypedDict(
    "StartAgentRecommendationGenerationRequestTypeDef",
    {
        "profileArn": str,
        "types": Sequence[RecommendationTypeType],
        "name": NotRequired[str],
        "additionalContext": NotRequired[Mapping[str, Any]],
        "scope": NotRequired[ScopeUnionTypeDef],
    },
)


class GetProfileOutputTypeDef(TypedDict):
    Profile: ProfileTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateProfileOutputTypeDef(TypedDict):
    Profile: ProfileTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetProfileTemplateOutputTypeDef(TypedDict):
    ProfileTemplate: ProfileTemplateTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


OrganizationalReportFiltersUnionTypeDef = Union[
    OrganizationalReportFiltersTypeDef, OrganizationalReportFiltersOutputTypeDef
]


class GetMilestoneOutputTypeDef(TypedDict):
    WorkloadId: str
    Milestone: MilestoneTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListAnswersOutputTypeDef(TypedDict):
    WorkloadId: str
    MilestoneNumber: int
    LensAlias: str
    LensArn: str
    AnswerSummaries: list[AnswerSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GetAnswerOutputTypeDef(TypedDict):
    WorkloadId: str
    MilestoneNumber: int
    LensAlias: str
    LensArn: str
    Answer: AnswerTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateAnswerOutputTypeDef(TypedDict):
    WorkloadId: str
    LensAlias: str
    LensArn: str
    Answer: AnswerTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListReviewTemplateAnswersOutputTypeDef(TypedDict):
    TemplateArn: str
    LensAlias: str
    AnswerSummaries: list[ReviewTemplateAnswerSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]


class GetReviewTemplateAnswerOutputTypeDef(TypedDict):
    TemplateArn: str
    LensAlias: str
    Answer: ReviewTemplateAnswerTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateReviewTemplateAnswerOutputTypeDef(TypedDict):
    TemplateArn: str
    LensAlias: str
    Answer: ReviewTemplateAnswerTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ConsolidatedReportMetricTypeDef(TypedDict):
    MetricType: NotRequired[Literal["WORKLOAD"]]
    RiskCounts: NotRequired[dict[RiskType, int]]
    WorkloadId: NotRequired[str]
    WorkloadName: NotRequired[str]
    WorkloadArn: NotRequired[str]
    UpdatedAt: NotRequired[datetime]
    Lenses: NotRequired[list[LensMetricTypeDef]]
    LensesAppliedCount: NotRequired[int]


class CreateAgentOrganizationalReportRequestTypeDef(TypedDict):
    clientToken: NotRequired[str]
    label: NotRequired[str]
    filters: NotRequired[OrganizationalReportFiltersUnionTypeDef]


class GetConsolidatedReportOutputTypeDef(TypedDict):
    Metrics: list[ConsolidatedReportMetricTypeDef]
    Base64String: str
    ResponseMetadata: ResponseMetadataTypeDef
    NextToken: NotRequired[str]
