"""
Type annotations for assurance service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_assurance.type_defs import AcceptInvitationInputTypeDef

    data: AcceptInvitationInputTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Sequence
from datetime import datetime
from typing import IO, Any, Union

from aiobotocore.eventstream import AioEventStream
from aiobotocore.response import StreamingBody

from .literals import (
    ActivityAggregationLevelType,
    AggregationLevelType,
    AssessmentFilterNameType,
    AssessmentModeType,
    AssessmentOutcomePeriodType,
    AssessmentOutcomeStatType,
    AssessmentPhaseType,
    AssessmentStatusType,
    AssessmentTriggerType,
    ChatAuthorType,
    ComplianceStatusType,
    ConnectionItemKindType,
    ConnectionStatusType,
    ConnectionTypeType,
    ControlTypeType,
    CoverageStatusType,
    EnabledFrameworkFilterNameType,
    EnvironmentScopeType,
    EvidenceFilterNameType,
    EvidencePurposeType,
    EvidenceStatusType,
    ExportFailureReasonType,
    ExportStatusType,
    FrameworkTypeType,
    InvitationStatusType,
    JournalRecordTypeType,
    LinkModeType,
    LinkSourceType,
    PrincipalTypeType,
    ReleaseStatusType,
    RequirementComplianceStatusType,
    ResourceAccessTypeType,
    ResourceActivitiesQueryStatusType,
    ScopeTypeType,
    StatusOverrideTypeType,
    TaskFilterNameType,
    TaskPriorityType,
    TaskStatusType,
    WorkflowTypeType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "AcceptInvitationInputTypeDef",
    "AcceptInvitationOutputTypeDef",
    "AccountOutcomeTypeDef",
    "ActionCallDetailTypeDef",
    "AnnotationSummaryTypeDef",
    "AssessmentFilterTypeDef",
    "AssessmentJournalRecordTypeDef",
    "AssessmentOutcomeDataPointTypeDef",
    "AssessmentOutcomeEntryTypeDef",
    "AssessmentSummaryTypeDef",
    "AssignPermissionSetInputTypeDef",
    "AssignPermissionSetOutputTypeDef",
    "AssignmentScopeTypeDef",
    "BatchGetCommentErrorTypeDef",
    "BatchGetCommentInputTypeDef",
    "BatchGetCommentOutputTypeDef",
    "BatchGetControlErrorTypeDef",
    "BatchGetControlInputTypeDef",
    "BatchGetControlOutputTypeDef",
    "BatchGetTaskErrorTypeDef",
    "BatchGetTaskInputTypeDef",
    "BatchGetTaskOutputTypeDef",
    "BlobTypeDef",
    "ChatChunkEventTypeDef",
    "ChatErrorEventTypeDef",
    "ChatEventStreamTypeDef",
    "ChatInputTypeDef",
    "ChatMessageTypeDef",
    "ChatOutputTypeDef",
    "ChatSessionSummaryTypeDef",
    "ChatToolCallEventTypeDef",
    "CommentFilterTypeDef",
    "CommentKeyTypeDef",
    "CommentSummaryTypeDef",
    "CommentTypeDef",
    "ConnectionFilterTypeDef",
    "ConnectionItemTypeDef",
    "ConnectionProviderConfigTypeDef",
    "ConnectionProviderKeyTypeDef",
    "ControlGroupSummaryTypeDef",
    "ControlGroupTypeDef",
    "ControlKeyTypeDef",
    "ControlReferenceDetailTypeDef",
    "ControlReferenceTypeDef",
    "ControlSummaryTypeDef",
    "ControlTypeDef",
    "CreateCommentInputTypeDef",
    "CreateCommentOutputTypeDef",
    "CreateControlGroupInputTypeDef",
    "CreateControlInputTypeDef",
    "CreateEnvironmentConnectionInputTypeDef",
    "CreateEnvironmentConnectionOutputTypeDef",
    "CreateEnvironmentInputTypeDef",
    "CreateEnvironmentOutputTypeDef",
    "CreateFrameworkInputTypeDef",
    "CreateFrameworkOutputTypeDef",
    "CreateInvitationInputTypeDef",
    "CreateInvitationOutputTypeDef",
    "CreatePermissionSetInputTypeDef",
    "CreatePermissionSetOutputTypeDef",
    "CreateProjectInputTypeDef",
    "CreateProjectOutputTypeDef",
    "DeleteCommentInputTypeDef",
    "DeleteControlGroupInputTypeDef",
    "DeleteControlInputTypeDef",
    "DeleteEnvironmentConnectionInputTypeDef",
    "DeleteEnvironmentInputTypeDef",
    "DeleteEvidenceInputTypeDef",
    "DeleteFrameworkInputTypeDef",
    "DeleteInvitationInputTypeDef",
    "DeletePermissionSetInputTypeDef",
    "DeleteProjectInputTypeDef",
    "DeleteProjectOutputTypeDef",
    "DeregisterOrganizationDelegatedAdminInputTypeDef",
    "DeregisterOrganizationDelegatedAdminOutputTypeDef",
    "DisableFrameworkInputTypeDef",
    "DisableFrameworkOutputTypeDef",
    "DiscoveredResourceTypeDef",
    "EnableFrameworkInputTypeDef",
    "EnableFrameworkOutputTypeDef",
    "EnabledFrameworkFilterTypeDef",
    "EnabledFrameworkSummaryTypeDef",
    "EnvironmentConnectionSummaryTypeDef",
    "EnvironmentLookupTypeDef",
    "EnvironmentSummaryTypeDef",
    "EnvironmentTypeDef",
    "EvidenceFilterTypeDef",
    "EvidenceSummaryTypeDef",
    "FrameworkSummaryTypeDef",
    "FrameworkTypeDef",
    "GetAnnotationInputTypeDef",
    "GetAnnotationOutputTypeDef",
    "GetAssessmentInputTypeDef",
    "GetAssessmentOutputTypeDef",
    "GetAssessmentReportContentInputTypeDef",
    "GetAssessmentReportContentOutputTypeDef",
    "GetAssessmentReportExportInputTypeDef",
    "GetAssessmentReportExportOutputTypeDef",
    "GetChatMessagesInputPaginateTypeDef",
    "GetChatMessagesInputTypeDef",
    "GetChatMessagesOutputTypeDef",
    "GetCommentInputTypeDef",
    "GetCommentOutputTypeDef",
    "GetControlGroupInputTypeDef",
    "GetControlGroupOutputTypeDef",
    "GetControlInputTypeDef",
    "GetControlOutputTypeDef",
    "GetControlStatusInputTypeDef",
    "GetControlStatusOutputTypeDef",
    "GetEnvironmentInputTypeDef",
    "GetEnvironmentOutputTypeDef",
    "GetEvidenceContentInputTypeDef",
    "GetEvidenceContentOutputTypeDef",
    "GetEvidenceInputTypeDef",
    "GetEvidenceOutputTypeDef",
    "GetFrameworkInputTypeDef",
    "GetFrameworkOutputTypeDef",
    "GetInvitationInputTypeDef",
    "GetInvitationOutputTypeDef",
    "GetPermissionSetInputTypeDef",
    "GetPermissionSetOutputTypeDef",
    "GetProjectInputTypeDef",
    "GetProjectOutputTypeDef",
    "GetResourceActivitiesQueryResultsInputPaginateTypeDef",
    "GetResourceActivitiesQueryResultsInputTypeDef",
    "GetResourceActivitiesQueryResultsOutputTypeDef",
    "GetTaskInputTypeDef",
    "GetTaskOutputTypeDef",
    "GitHubConnectionConfigTypeDef",
    "GitHubConnectionDetailsTypeDef",
    "GitHubConnectionKeyTypeDef",
    "IdentityStoreConfigTypeDef",
    "IdentityStoreInfoTypeDef",
    "IdentityStoreUpdateTypeDef",
    "InboundInvitationSummaryTypeDef",
    "InvitationSummaryTypeDef",
    "ListAssessmentAnnotationsInputPaginateTypeDef",
    "ListAssessmentAnnotationsInputTypeDef",
    "ListAssessmentAnnotationsOutputTypeDef",
    "ListAssessmentJournalRecordsInputPaginateTypeDef",
    "ListAssessmentJournalRecordsInputTypeDef",
    "ListAssessmentJournalRecordsOutputTypeDef",
    "ListAssessmentOutcomesInputPaginateTypeDef",
    "ListAssessmentOutcomesInputTypeDef",
    "ListAssessmentOutcomesOutputTypeDef",
    "ListAssessmentsInputPaginateTypeDef",
    "ListAssessmentsInputTypeDef",
    "ListAssessmentsOutputTypeDef",
    "ListChatSessionsInputPaginateTypeDef",
    "ListChatSessionsInputTypeDef",
    "ListChatSessionsOutputTypeDef",
    "ListCommentsInputPaginateTypeDef",
    "ListCommentsInputTypeDef",
    "ListCommentsOutputTypeDef",
    "ListConnectionItemsInputPaginateTypeDef",
    "ListConnectionItemsInputTypeDef",
    "ListConnectionItemsOutputTypeDef",
    "ListControlGroupsInputPaginateTypeDef",
    "ListControlGroupsInputTypeDef",
    "ListControlGroupsOutputTypeDef",
    "ListControlResourcesInputPaginateTypeDef",
    "ListControlResourcesInputTypeDef",
    "ListControlResourcesOutputTypeDef",
    "ListControlsInputPaginateTypeDef",
    "ListControlsInputTypeDef",
    "ListControlsOutputTypeDef",
    "ListDiscoveredResourcesInputPaginateTypeDef",
    "ListDiscoveredResourcesInputTypeDef",
    "ListDiscoveredResourcesOutputTypeDef",
    "ListEnabledFrameworksInputPaginateTypeDef",
    "ListEnabledFrameworksInputTypeDef",
    "ListEnabledFrameworksOutputTypeDef",
    "ListEnvironmentConnectionsInputPaginateTypeDef",
    "ListEnvironmentConnectionsInputTypeDef",
    "ListEnvironmentConnectionsOutputTypeDef",
    "ListEnvironmentsInputPaginateTypeDef",
    "ListEnvironmentsInputTypeDef",
    "ListEnvironmentsOutputTypeDef",
    "ListEvidenceAnnotationsInputPaginateTypeDef",
    "ListEvidenceAnnotationsInputTypeDef",
    "ListEvidenceAnnotationsOutputTypeDef",
    "ListEvidenceInputPaginateTypeDef",
    "ListEvidenceInputTypeDef",
    "ListEvidenceOutputTypeDef",
    "ListFrameworksInputPaginateTypeDef",
    "ListFrameworksInputTypeDef",
    "ListFrameworksOutputTypeDef",
    "ListInboundInvitationsInputPaginateTypeDef",
    "ListInboundInvitationsInputTypeDef",
    "ListInboundInvitationsOutputTypeDef",
    "ListOutboundInvitationsInputPaginateTypeDef",
    "ListOutboundInvitationsInputTypeDef",
    "ListOutboundInvitationsOutputTypeDef",
    "ListPermissionSetAssignmentsInputPaginateTypeDef",
    "ListPermissionSetAssignmentsInputTypeDef",
    "ListPermissionSetAssignmentsOutputTypeDef",
    "ListPermissionSetsInputPaginateTypeDef",
    "ListPermissionSetsInputTypeDef",
    "ListPermissionSetsOutputTypeDef",
    "ListProjectsInputPaginateTypeDef",
    "ListProjectsInputTypeDef",
    "ListProjectsOutputTypeDef",
    "ListTagsForResourceInputTypeDef",
    "ListTagsForResourceOutputTypeDef",
    "ListTaskHistoryInputPaginateTypeDef",
    "ListTaskHistoryInputTypeDef",
    "ListTaskHistoryOutputTypeDef",
    "ListTasksInputPaginateTypeDef",
    "ListTasksInputTypeDef",
    "ListTasksOutputTypeDef",
    "OrganizationSummaryTypeDef",
    "OrganizationalUnitIdsUpdateTypeDef",
    "PaginatorConfigTypeDef",
    "PermissionSetAssignmentTypeDef",
    "PermissionSetDetailTypeDef",
    "PermissionSetSummaryTypeDef",
    "ProjectSummaryTypeDef",
    "PublishFrameworkInputTypeDef",
    "PublishFrameworkOutputTypeDef",
    "PutControlStatusOverrideInputTypeDef",
    "PutControlStatusOverrideOutputTypeDef",
    "PutEvidenceInputTypeDef",
    "PutEvidenceOutputTypeDef",
    "RegisterOrganizationDelegatedAdminInputTypeDef",
    "RegisterOrganizationDelegatedAdminOutputTypeDef",
    "RejectInvitationInputTypeDef",
    "RequirementStatusTypeDef",
    "RequirementTypeDef",
    "ResourceActivitiesEntryTypeDef",
    "ResourceActivitiesFilterTypeDef",
    "ResourceCallDetailTypeDef",
    "ResponseMetadataTypeDef",
    "RevokePermissionSetInputTypeDef",
    "S3ConnectionConfigTypeDef",
    "S3ConnectionDetailsTypeDef",
    "S3ConnectionKeyTypeDef",
    "SessionDetailTypeDef",
    "SharePointConnectionConfigTypeDef",
    "SharePointConnectionDetailsTypeDef",
    "SharePointConnectionKeyTypeDef",
    "StartAssessmentInputTypeDef",
    "StartAssessmentOutputTypeDef",
    "StartAssessmentReportExportInputTypeDef",
    "StartAssessmentReportExportOutputTypeDef",
    "StartResourceActivitiesQueryInputTypeDef",
    "StartResourceActivitiesQueryOutputTypeDef",
    "StatusOverrideTypeDef",
    "TagResourceInputTypeDef",
    "TagTypeDef",
    "TaskFilterTypeDef",
    "TaskHistoryEntryTypeDef",
    "TaskKeyTypeDef",
    "TaskSummaryTypeDef",
    "TaskTypeDef",
    "TimestampTypeDef",
    "UntagResourceInputTypeDef",
    "UpdateCommentInputTypeDef",
    "UpdateControlGroupInputTypeDef",
    "UpdateControlInputTypeDef",
    "UpdateEnvironmentInputTypeDef",
    "UpdateEvidenceInputTypeDef",
    "UpdateFrameworkInputTypeDef",
    "UpdateFrameworkOutputTypeDef",
    "UpdatePermissionSetInputTypeDef",
    "UpdateProjectInputTypeDef",
    "UpdateProjectOutputTypeDef",
    "UpdateTaskInputTypeDef",
    "UpdateTaskOutputTypeDef",
)


class AcceptInvitationInputTypeDef(TypedDict):
    environmentArn: str


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class AccountOutcomeTypeDef(TypedDict):
    accountId: NotRequired[str]
    outcomePercentage: NotRequired[float]
    findingsSummary: NotRequired[str]


class ActionCallDetailTypeDef(TypedDict):
    service: str
    api: str
    successCount: int
    failureCount: int


class AnnotationSummaryTypeDef(TypedDict):
    environment: str
    evidenceId: str
    evidenceVersion: int
    project: str
    framework: str
    frameworkVersion: str
    controlId: str
    assessmentId: str


class AssessmentFilterTypeDef(TypedDict):
    name: AssessmentFilterNameType
    values: Sequence[str]


class AssessmentJournalRecordTypeDef(TypedDict):
    recordId: str
    recordType: NotRequired[JournalRecordTypeType]
    phase: NotRequired[AssessmentPhaseType]
    createdAt: NotRequired[datetime]
    content: NotRequired[str]
    invocationId: NotRequired[str]


class AssessmentOutcomeEntryTypeDef(TypedDict):
    controlId: NotRequired[str]
    outcomePercentage: NotRequired[float]


class AssessmentSummaryTypeDef(TypedDict):
    assessmentId: str
    framework: str
    frameworkVersion: str
    controlId: str
    project: str
    createdAt: datetime
    status: NotRequired[AssessmentStatusType]
    outcomePercentage: NotRequired[float]
    updatedAt: NotRequired[datetime]
    trigger: NotRequired[AssessmentTriggerType]


AssignmentScopeTypeDef = TypedDict(
    "AssignmentScopeTypeDef",
    {
        "type": ScopeTypeType,
        "id": str,
    },
)


class CommentKeyTypeDef(TypedDict):
    framework: str
    frameworkVersion: str
    controlId: str
    commentId: str


class CommentTypeDef(TypedDict):
    environment: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: str
    commentId: str
    content: str
    taskId: NotRequired[str]
    addedBy: NotRequired[str]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


class ControlKeyTypeDef(TypedDict):
    framework: str
    frameworkVersion: str
    controlId: str


class TaskKeyTypeDef(TypedDict):
    framework: str
    frameworkVersion: str
    controlId: str
    taskId: str


class TaskTypeDef(TypedDict):
    environment: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: str
    taskId: str
    title: str
    status: TaskStatusType
    description: NotRequired[str]
    createdBy: NotRequired[str]
    dueAt: NotRequired[datetime]
    priority: NotRequired[TaskPriorityType]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


BlobTypeDef = Union[str, bytes, IO[Any], StreamingBody]


class ChatChunkEventTypeDef(TypedDict):
    message: NotRequired[str]


class ChatErrorEventTypeDef(TypedDict):
    message: NotRequired[str]


class ChatToolCallEventTypeDef(TypedDict):
    message: NotRequired[str]
    eventDescription: NotRequired[str]


class ChatInputTypeDef(TypedDict):
    message: str
    environmentArn: str
    sessionId: NotRequired[str]
    expectedSequenceNumber: NotRequired[int]


class ChatMessageTypeDef(TypedDict):
    author: ChatAuthorType
    content: str
    createdAt: datetime
    sequenceNumber: int


class ChatSessionSummaryTypeDef(TypedDict):
    sessionId: str
    lastMessageAt: datetime
    sequenceNumber: int


class CommentFilterTypeDef(TypedDict):
    name: Literal["task-id"]
    values: Sequence[str]


class CommentSummaryTypeDef(TypedDict):
    environment: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: str
    commentId: str
    taskId: NotRequired[str]


class ConnectionFilterTypeDef(TypedDict):
    name: Literal["connection-type"]
    values: Sequence[str]


ConnectionItemTypeDef = TypedDict(
    "ConnectionItemTypeDef",
    {
        "id": str,
        "kind": ConnectionItemKindType,
        "name": str,
        "url": NotRequired[str],
        "sizeBytes": NotRequired[int],
        "updatedAt": NotRequired[datetime],
    },
)


class GitHubConnectionConfigTypeDef(TypedDict):
    account: NotRequired[str]


class S3ConnectionConfigTypeDef(TypedDict):
    sourceUri: str
    expectedBucketOwner: NotRequired[str]


class SharePointConnectionConfigTypeDef(TypedDict):
    sites: Sequence[str]
    tenantId: NotRequired[str]


class GitHubConnectionKeyTypeDef(TypedDict):
    account: str


class S3ConnectionKeyTypeDef(TypedDict):
    sourceUri: str


class SharePointConnectionKeyTypeDef(TypedDict):
    tenantId: str


ControlGroupSummaryTypeDef = TypedDict(
    "ControlGroupSummaryTypeDef",
    {
        "type": ControlTypeType,
        "controlId": str,
        "title": str,
        "framework": NotRequired[str],
        "frameworkVersion": NotRequired[str],
        "description": NotRequired[str],
        "status": NotRequired[ReleaseStatusType],
    },
)
ControlGroupTypeDef = TypedDict(
    "ControlGroupTypeDef",
    {
        "type": ControlTypeType,
        "framework": NotRequired[str],
        "controlId": NotRequired[str],
        "frameworkVersion": NotRequired[str],
        "title": NotRequired[str],
        "description": NotRequired[str],
        "status": NotRequired[ReleaseStatusType],
    },
)


class ControlReferenceDetailTypeDef(TypedDict):
    framework: str
    frameworkVersion: str
    controlId: str
    linkSource: NotRequired[LinkSourceType]


class ControlReferenceTypeDef(TypedDict):
    framework: str
    frameworkVersion: str
    controlId: str


ControlSummaryTypeDef = TypedDict(
    "ControlSummaryTypeDef",
    {
        "type": ControlTypeType,
        "controlId": NotRequired[str],
        "title": NotRequired[str],
        "description": NotRequired[str],
        "workflowType": NotRequired[WorkflowTypeType],
        "status": NotRequired[ReleaseStatusType],
    },
)
RequirementTypeDef = TypedDict(
    "RequirementTypeDef",
    {
        "id": str,
        "description": str,
    },
)


class CreateCommentInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: str
    taskId: NotRequired[str]
    content: NotRequired[str]


class CreateControlGroupInputTypeDef(TypedDict):
    environmentArn: str
    framework: str
    frameworkVersion: str
    controlId: str
    title: str
    description: NotRequired[str]
    displayOrder: NotRequired[int]


class IdentityStoreConfigTypeDef(TypedDict):
    instanceArn: str
    identityCenterRole: str


class TagTypeDef(TypedDict):
    key: str
    value: str


class CreateFrameworkInputTypeDef(TypedDict):
    environmentArn: str
    framework: str
    frameworkVersion: str
    title: NotRequired[str]
    description: NotRequired[str]


FrameworkTypeDef = TypedDict(
    "FrameworkTypeDef",
    {
        "type": FrameworkTypeType,
        "frameworkName": NotRequired[str],
        "environment": NotRequired[str],
        "frameworkVersion": NotRequired[str],
        "title": NotRequired[str],
        "description": NotRequired[str],
        "status": NotRequired[ReleaseStatusType],
        "createdAt": NotRequired[datetime],
        "updatedAt": NotRequired[datetime],
    },
)


class CreateInvitationInputTypeDef(TypedDict):
    environmentArn: str
    inviteeAccountId: str


class CreatePermissionSetInputTypeDef(TypedDict):
    environmentArn: str
    name: str
    permissions: Sequence[str]
    description: NotRequired[str]


class CreateProjectInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    resourceFilters: NotRequired[Sequence[str]]


class DeleteCommentInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: str
    commentId: str


class DeleteControlGroupInputTypeDef(TypedDict):
    environmentArn: str
    framework: str
    frameworkVersion: str
    controlId: str


class DeleteControlInputTypeDef(TypedDict):
    environmentArn: str
    framework: str
    frameworkVersion: str
    controlId: str


class DeleteEnvironmentInputTypeDef(TypedDict):
    environmentArn: str


class DeleteEvidenceInputTypeDef(TypedDict):
    environmentArn: str
    evidenceId: str
    project: str


class DeleteFrameworkInputTypeDef(TypedDict):
    environmentArn: str
    framework: str
    frameworkVersion: str


class DeleteInvitationInputTypeDef(TypedDict):
    environmentArn: str
    inviteeAccountId: str


class DeletePermissionSetInputTypeDef(TypedDict):
    environmentArn: str
    permissionSetId: str


class DeleteProjectInputTypeDef(TypedDict):
    environmentArn: str
    project: str


class DeregisterOrganizationDelegatedAdminInputTypeDef(TypedDict):
    accountId: str


class DisableFrameworkInputTypeDef(TypedDict):
    environmentArn: str
    framework: str
    frameworkVersion: str
    project: str


class DiscoveredResourceTypeDef(TypedDict):
    resourceIdentifier: str
    resourceType: str
    accountId: NotRequired[str]
    region: NotRequired[str]


class EnableFrameworkInputTypeDef(TypedDict):
    environmentArn: str
    framework: str
    project: str
    frameworkVersion: NotRequired[str]
    assessmentMode: NotRequired[AssessmentModeType]


class EnabledFrameworkFilterTypeDef(TypedDict):
    name: EnabledFrameworkFilterNameType
    values: Sequence[str]


EnabledFrameworkSummaryTypeDef = TypedDict(
    "EnabledFrameworkSummaryTypeDef",
    {
        "framework": NotRequired[str],
        "frameworkVersion": NotRequired[str],
        "assessmentMode": NotRequired[AssessmentModeType],
        "project": NotRequired[str],
        "type": NotRequired[FrameworkTypeType],
        "createdAt": NotRequired[datetime],
        "updatedAt": NotRequired[datetime],
    },
)


class GitHubConnectionDetailsTypeDef(TypedDict):
    account: str


class S3ConnectionDetailsTypeDef(TypedDict):
    sourceUri: str
    expectedBucketOwner: NotRequired[str]


class SharePointConnectionDetailsTypeDef(TypedDict):
    tenantId: str
    siteUrl: NotRequired[str]
    sites: NotRequired[list[str]]


class EnvironmentLookupTypeDef(TypedDict):
    environmentArn: NotRequired[str]
    domain: NotRequired[str]


class EnvironmentSummaryTypeDef(TypedDict):
    environmentId: str
    environmentName: str
    environmentArn: str
    status: Literal["CREATED"]


class IdentityStoreInfoTypeDef(TypedDict):
    applicationArn: NotRequired[str]
    instanceArn: NotRequired[str]
    region: NotRequired[str]
    identityCenterRole: NotRequired[str]


class EvidenceFilterTypeDef(TypedDict):
    name: EvidenceFilterNameType
    values: Sequence[str]


FrameworkSummaryTypeDef = TypedDict(
    "FrameworkSummaryTypeDef",
    {
        "type": FrameworkTypeType,
        "framework": NotRequired[str],
        "environment": NotRequired[str],
        "frameworkVersion": NotRequired[str],
        "title": NotRequired[str],
        "status": NotRequired[ReleaseStatusType],
    },
)


class GetAnnotationInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: str
    assessmentId: str
    evidenceId: str
    evidenceVersion: int


class GetAssessmentInputTypeDef(TypedDict):
    environmentArn: str
    framework: str
    frameworkVersion: str
    controlId: str
    project: str
    assessmentId: str


class GetAssessmentReportContentInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    exportId: str


class GetAssessmentReportExportInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    exportId: str


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class GetChatMessagesInputTypeDef(TypedDict):
    environmentArn: str
    sessionId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class GetCommentInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: str
    commentId: str


class GetControlGroupInputTypeDef(TypedDict):
    environmentArn: str
    framework: str
    controlId: str
    frameworkVersion: str


class GetControlInputTypeDef(TypedDict):
    environmentArn: str
    framework: str
    controlId: str
    frameworkVersion: str


class GetControlStatusInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: str


StatusOverrideTypeDef = TypedDict(
    "StatusOverrideTypeDef",
    {
        "type": StatusOverrideTypeType,
        "justification": str,
        "declaredBy": str,
        "declaredAt": datetime,
    },
)


class GetEvidenceContentInputTypeDef(TypedDict):
    environmentArn: str
    evidenceId: str
    project: str
    evidenceVersion: NotRequired[int]


class GetEvidenceInputTypeDef(TypedDict):
    environmentArn: str
    evidenceId: str
    project: str
    evidenceVersion: NotRequired[int]


class GetFrameworkInputTypeDef(TypedDict):
    framework: str
    environmentArn: str
    frameworkVersion: str


class GetInvitationInputTypeDef(TypedDict):
    environmentArn: str
    inviteeAccountId: NotRequired[str]


class GetPermissionSetInputTypeDef(TypedDict):
    environmentArn: str
    permissionSetId: str


class PermissionSetDetailTypeDef(TypedDict):
    permissionSetId: str
    name: str
    permissions: list[str]
    createdAt: datetime
    description: NotRequired[str]
    updatedAt: NotRequired[datetime]


class GetProjectInputTypeDef(TypedDict):
    environmentArn: str
    project: str


class GetResourceActivitiesQueryResultsInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    queryId: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class GetTaskInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: str
    taskId: str


class InboundInvitationSummaryTypeDef(TypedDict):
    environmentArn: str
    status: InvitationStatusType
    expiresAt: NotRequired[datetime]


class InvitationSummaryTypeDef(TypedDict):
    inviteeAccountId: str
    status: InvitationStatusType
    expiresAt: NotRequired[datetime]


class ListAssessmentAnnotationsInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: str
    assessmentId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListAssessmentJournalRecordsInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: str
    assessmentId: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


TimestampTypeDef = Union[datetime, str]


class ListChatSessionsInputTypeDef(TypedDict):
    environmentArn: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListControlGroupsInputTypeDef(TypedDict):
    environmentArn: str
    framework: str
    frameworkVersion: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListControlResourcesInputTypeDef(TypedDict):
    environmentArn: str
    framework: str
    frameworkVersion: str
    controlId: str
    project: NotRequired[str]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListControlsInputTypeDef(TypedDict):
    environmentArn: str
    framework: str
    frameworkVersion: str
    controlGroupId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListDiscoveredResourcesInputTypeDef(TypedDict):
    environmentArn: str
    project: NotRequired[str]
    accountId: NotRequired[str]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListEnvironmentsInputTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListEvidenceAnnotationsInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    evidenceId: str
    evidenceVersion: int
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


ListFrameworksInputTypeDef = TypedDict(
    "ListFrameworksInputTypeDef",
    {
        "environmentArn": str,
        "type": NotRequired[FrameworkTypeType],
        "maxResults": NotRequired[int],
        "nextToken": NotRequired[str],
    },
)


class ListInboundInvitationsInputTypeDef(TypedDict):
    status: NotRequired[InvitationStatusType]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListOutboundInvitationsInputTypeDef(TypedDict):
    environmentArn: str
    status: NotRequired[InvitationStatusType]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListPermissionSetAssignmentsInputTypeDef(TypedDict):
    environmentArn: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class PermissionSetAssignmentTypeDef(TypedDict):
    assignmentId: str
    principalType: PrincipalTypeType
    principalId: str
    permissionSetId: str
    createdAt: datetime
    scopeType: NotRequired[ScopeTypeType]
    scopeId: NotRequired[str]


class ListPermissionSetsInputTypeDef(TypedDict):
    environmentArn: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class PermissionSetSummaryTypeDef(TypedDict):
    permissionSetId: str
    name: str
    permissionCount: int


class ListProjectsInputTypeDef(TypedDict):
    environmentArn: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ProjectSummaryTypeDef(TypedDict):
    project: str


class ListTagsForResourceInputTypeDef(TypedDict):
    resourceArn: str


class ListTaskHistoryInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: str
    taskId: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class TaskHistoryEntryTypeDef(TypedDict):
    comment: str
    modifiedBy: str
    updatedAt: datetime


class TaskFilterTypeDef(TypedDict):
    name: TaskFilterNameType
    values: Sequence[str]


class TaskSummaryTypeDef(TypedDict):
    environment: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: str
    taskId: str
    title: str
    status: TaskStatusType
    createdBy: NotRequired[str]
    assessmentId: NotRequired[str]
    dueAt: NotRequired[datetime]
    priority: NotRequired[TaskPriorityType]


class OrganizationalUnitIdsUpdateTypeDef(TypedDict):
    organizationalUnitIds: NotRequired[Sequence[str]]
    cleared: NotRequired[bool]


class PublishFrameworkInputTypeDef(TypedDict):
    environmentArn: str
    framework: str
    frameworkVersion: str


PutControlStatusOverrideInputTypeDef = TypedDict(
    "PutControlStatusOverrideInputTypeDef",
    {
        "environmentArn": str,
        "project": str,
        "framework": str,
        "frameworkVersion": str,
        "controlId": str,
        "type": StatusOverrideTypeType,
        "requirementId": NotRequired[str],
        "justification": NotRequired[str],
    },
)


class RegisterOrganizationDelegatedAdminInputTypeDef(TypedDict):
    accountId: str


class RejectInvitationInputTypeDef(TypedDict):
    environmentArn: str


class ResourceCallDetailTypeDef(TypedDict):
    arn: str
    accessType: ResourceAccessTypeType
    successCount: int
    failureCount: int
    resourceType: NotRequired[str]


class SessionDetailTypeDef(TypedDict):
    sessionId: str


class ResourceActivitiesFilterTypeDef(TypedDict):
    name: Literal["sessionId"]
    values: Sequence[str]


class RevokePermissionSetInputTypeDef(TypedDict):
    environmentArn: str
    assignmentId: str


class StartAssessmentInputTypeDef(TypedDict):
    environmentArn: str
    framework: str
    frameworkVersion: str
    project: str
    controlId: NotRequired[str]
    context: NotRequired[str]


class StartAssessmentReportExportInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    framework: str
    frameworkVersion: str
    controlIds: NotRequired[Sequence[str]]


class UntagResourceInputTypeDef(TypedDict):
    resourceArn: str
    tagKeys: Sequence[str]


class UpdateCommentInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: str
    commentId: str
    content: NotRequired[str]


class UpdateControlGroupInputTypeDef(TypedDict):
    environmentArn: str
    framework: str
    frameworkVersion: str
    controlId: str
    title: NotRequired[str]
    description: NotRequired[str]
    displayOrder: NotRequired[int]


class UpdateFrameworkInputTypeDef(TypedDict):
    environmentArn: str
    framework: str
    frameworkVersion: str
    title: NotRequired[str]
    description: NotRequired[str]


class UpdatePermissionSetInputTypeDef(TypedDict):
    environmentArn: str
    permissionSetId: str
    name: NotRequired[str]
    description: NotRequired[str]
    permissions: NotRequired[Sequence[str]]


class UpdateProjectInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    resourceFilters: NotRequired[Sequence[str]]


class AcceptInvitationOutputTypeDef(TypedDict):
    status: InvitationStatusType
    ResponseMetadata: ResponseMetadataTypeDef


class AssignPermissionSetOutputTypeDef(TypedDict):
    assignmentIds: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class CreateCommentOutputTypeDef(TypedDict):
    commentId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateEnvironmentConnectionOutputTypeDef(TypedDict):
    status: ConnectionStatusType
    authorizationUrl: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateEnvironmentOutputTypeDef(TypedDict):
    environmentArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateInvitationOutputTypeDef(TypedDict):
    status: InvitationStatusType
    expiresAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class CreatePermissionSetOutputTypeDef(TypedDict):
    permissionSetId: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateProjectOutputTypeDef(TypedDict):
    project: str
    resourceFilters: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteProjectOutputTypeDef(TypedDict):
    message: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeregisterOrganizationDelegatedAdminOutputTypeDef(TypedDict):
    accountId: str
    organizationId: str
    ResponseMetadata: ResponseMetadataTypeDef


class DisableFrameworkOutputTypeDef(TypedDict):
    environment: str
    framework: str
    project: str
    ResponseMetadata: ResponseMetadataTypeDef


EnableFrameworkOutputTypeDef = TypedDict(
    "EnableFrameworkOutputTypeDef",
    {
        "environment": str,
        "framework": str,
        "frameworkVersion": str,
        "project": str,
        "type": FrameworkTypeType,
        "assessmentMode": AssessmentModeType,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)


class GetAnnotationOutputTypeDef(TypedDict):
    environmentArn: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: str
    assessmentId: str
    evidenceId: str
    evidenceVersion: int
    notes: str
    createdAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetAssessmentReportContentOutputTypeDef(TypedDict):
    content: bytes
    contentType: Literal["application/pdf"]
    ResponseMetadata: ResponseMetadataTypeDef


class GetAssessmentReportExportOutputTypeDef(TypedDict):
    exportId: str
    status: ExportStatusType
    framework: str
    frameworkVersion: str
    createdAt: datetime
    updatedAt: datetime
    controlIds: list[str]
    failureReason: ExportFailureReasonType
    failureMessage: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetEvidenceContentOutputTypeDef(TypedDict):
    content: bytes
    contentType: str
    title: str
    checksum: str
    version: int
    ResponseMetadata: ResponseMetadataTypeDef


class GetInvitationOutputTypeDef(TypedDict):
    environmentArn: str
    inviteeAccountId: str
    status: InvitationStatusType
    roleArn: str
    createdAt: datetime
    expiresAt: datetime
    updatedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class GetProjectOutputTypeDef(TypedDict):
    project: str
    resourceFilters: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class PutEvidenceOutputTypeDef(TypedDict):
    evidenceId: str
    version: int
    ResponseMetadata: ResponseMetadataTypeDef


class RegisterOrganizationDelegatedAdminOutputTypeDef(TypedDict):
    accountId: str
    organizationId: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartAssessmentOutputTypeDef(TypedDict):
    assessmentId: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartAssessmentReportExportOutputTypeDef(TypedDict):
    exportId: str
    ResponseMetadata: ResponseMetadataTypeDef


class StartResourceActivitiesQueryOutputTypeDef(TypedDict):
    queryId: str
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateProjectOutputTypeDef(TypedDict):
    project: str
    resourceFilters: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class OrganizationSummaryTypeDef(TypedDict):
    totalAccounts: NotRequired[int]
    evaluatedAccounts: NotRequired[int]
    passedCount: NotRequired[int]
    failedCount: NotRequired[int]
    partiallyPassedCount: NotRequired[int]
    notApplicableCount: NotRequired[int]
    failedRunCount: NotRequired[int]
    lowestScoringAccounts: NotRequired[list[AccountOutcomeTypeDef]]


class ListAssessmentAnnotationsOutputTypeDef(TypedDict):
    annotations: list[AnnotationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListEvidenceAnnotationsOutputTypeDef(TypedDict):
    annotations: list[AnnotationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListAssessmentsInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    filters: NotRequired[Sequence[AssessmentFilterTypeDef]]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListAssessmentJournalRecordsOutputTypeDef(TypedDict):
    records: list[AssessmentJournalRecordTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class AssessmentOutcomeDataPointTypeDef(TypedDict):
    timestamp: datetime
    outcomes: list[AssessmentOutcomeEntryTypeDef]


class ListAssessmentsOutputTypeDef(TypedDict):
    assessments: list[AssessmentSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class AssignPermissionSetInputTypeDef(TypedDict):
    environmentArn: str
    principalType: PrincipalTypeType
    principalId: str
    permissionSetId: str
    scopes: NotRequired[Sequence[AssignmentScopeTypeDef]]


class BatchGetCommentErrorTypeDef(TypedDict):
    key: CommentKeyTypeDef
    code: str
    message: str


class BatchGetCommentInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    keys: Sequence[CommentKeyTypeDef]


class GetCommentOutputTypeDef(TypedDict):
    comment: CommentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class BatchGetControlErrorTypeDef(TypedDict):
    key: ControlKeyTypeDef
    code: str
    message: str


class BatchGetControlInputTypeDef(TypedDict):
    environmentArn: str
    keys: Sequence[ControlKeyTypeDef]


class BatchGetTaskErrorTypeDef(TypedDict):
    key: TaskKeyTypeDef
    code: str
    message: str


class BatchGetTaskInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    keys: Sequence[TaskKeyTypeDef]


class GetTaskOutputTypeDef(TypedDict):
    task: TaskTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateTaskOutputTypeDef(TypedDict):
    task: TaskTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ChatEventStreamTypeDef(TypedDict):
    chunk: NotRequired[ChatChunkEventTypeDef]
    toolCall: NotRequired[ChatToolCallEventTypeDef]
    response: NotRequired[dict[str, Any]]
    error: NotRequired[ChatErrorEventTypeDef]


class GetChatMessagesOutputTypeDef(TypedDict):
    messages: list[ChatMessageTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListChatSessionsOutputTypeDef(TypedDict):
    sessions: list[ChatSessionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListCommentsInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: str
    filters: NotRequired[Sequence[CommentFilterTypeDef]]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListCommentsOutputTypeDef(TypedDict):
    comments: list[CommentSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListEnvironmentConnectionsInputTypeDef(TypedDict):
    environmentArn: str
    filters: NotRequired[Sequence[ConnectionFilterTypeDef]]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListConnectionItemsOutputTypeDef(TypedDict):
    items: list[ConnectionItemTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ConnectionProviderConfigTypeDef(TypedDict):
    s3: NotRequired[S3ConnectionConfigTypeDef]
    github: NotRequired[GitHubConnectionConfigTypeDef]
    sharepoint: NotRequired[SharePointConnectionConfigTypeDef]


class ConnectionProviderKeyTypeDef(TypedDict):
    s3: NotRequired[S3ConnectionKeyTypeDef]
    github: NotRequired[GitHubConnectionKeyTypeDef]
    sharepoint: NotRequired[SharePointConnectionKeyTypeDef]


class ListControlGroupsOutputTypeDef(TypedDict):
    controlGroups: list[ControlGroupSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class GetControlGroupOutputTypeDef(TypedDict):
    controlGroup: ControlGroupTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class EvidenceSummaryTypeDef(TypedDict):
    evidenceId: str
    version: int
    title: str
    project: NotRequired[str]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]
    status: NotRequired[EvidenceStatusType]
    linkedControls: NotRequired[list[ControlReferenceDetailTypeDef]]
    uploadedBy: NotRequired[str]
    connectionType: NotRequired[ConnectionTypeType]
    linkMode: NotRequired[LinkModeType]
    purpose: NotRequired[EvidencePurposeType]
    lastAutoAnalysisStartedAt: NotRequired[datetime]


class GetEvidenceOutputTypeDef(TypedDict):
    evidenceId: str
    version: int
    title: str
    description: str
    createdAt: datetime
    updatedAt: datetime
    status: EvidenceStatusType
    checksum: str
    reference: str
    linkedControls: list[ControlReferenceDetailTypeDef]
    uploadedBy: str
    linkMode: LinkModeType
    purpose: EvidencePurposeType
    lastAutoAnalysisStartedAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class PutEvidenceInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    content: NotRequired[BlobTypeDef]
    title: NotRequired[str]
    description: NotRequired[str]
    evidenceId: NotRequired[str]
    contentMIMEType: NotRequired[str]
    reference: NotRequired[str]
    connectionId: NotRequired[str]
    controlReferences: NotRequired[Sequence[ControlReferenceTypeDef]]
    linkMode: NotRequired[LinkModeType]
    purpose: NotRequired[EvidencePurposeType]


class UpdateEvidenceInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    evidenceId: str
    title: NotRequired[str]
    description: NotRequired[str]
    addControlReferenceLinks: NotRequired[Sequence[ControlReferenceTypeDef]]
    removeControlReferenceLinks: NotRequired[Sequence[ControlReferenceTypeDef]]
    linkMode: NotRequired[LinkModeType]


class ListControlsOutputTypeDef(TypedDict):
    controls: list[ControlSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


ControlTypeDef = TypedDict(
    "ControlTypeDef",
    {
        "type": ControlTypeType,
        "framework": NotRequired[str],
        "controlId": NotRequired[str],
        "frameworkVersion": NotRequired[str],
        "groupId": NotRequired[str],
        "title": NotRequired[str],
        "description": NotRequired[str],
        "requirements": NotRequired[list[RequirementTypeDef]],
        "controlIntents": NotRequired[list[str]],
        "workflowType": NotRequired[WorkflowTypeType],
        "status": NotRequired[ReleaseStatusType],
        "createdAt": NotRequired[datetime],
        "updatedAt": NotRequired[datetime],
    },
)


class CreateControlInputTypeDef(TypedDict):
    environmentArn: str
    framework: str
    frameworkVersion: str
    controlId: str
    parentControlId: str
    title: str
    description: NotRequired[str]
    requirements: NotRequired[Sequence[RequirementTypeDef]]
    displayOrder: NotRequired[int]
    controlIntents: NotRequired[Sequence[str]]
    workflowType: NotRequired[WorkflowTypeType]


class UpdateControlInputTypeDef(TypedDict):
    environmentArn: str
    framework: str
    frameworkVersion: str
    controlId: str
    parentControlId: NotRequired[str]
    title: NotRequired[str]
    description: NotRequired[str]
    requirements: NotRequired[Sequence[RequirementTypeDef]]
    displayOrder: NotRequired[int]
    controlIntents: NotRequired[Sequence[str]]
    workflowType: NotRequired[WorkflowTypeType]


class IdentityStoreUpdateTypeDef(TypedDict):
    config: NotRequired[IdentityStoreConfigTypeDef]
    disabled: NotRequired[bool]


class CreateEnvironmentInputTypeDef(TypedDict):
    environmentName: str
    description: NotRequired[str]
    domainPrefix: NotRequired[str]
    operatorRole: NotRequired[str]
    identityStore: NotRequired[IdentityStoreConfigTypeDef]
    kmsKeyArn: NotRequired[str]
    regions: NotRequired[Sequence[str]]
    environmentScope: NotRequired[EnvironmentScopeType]
    organizationalUnitIds: NotRequired[Sequence[str]]
    tags: NotRequired[Sequence[TagTypeDef]]


class ListTagsForResourceOutputTypeDef(TypedDict):
    tags: list[TagTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class TagResourceInputTypeDef(TypedDict):
    resourceArn: str
    tags: Sequence[TagTypeDef]


class CreateFrameworkOutputTypeDef(TypedDict):
    framework: FrameworkTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetFrameworkOutputTypeDef(TypedDict):
    framework: FrameworkTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PublishFrameworkOutputTypeDef(TypedDict):
    framework: FrameworkTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateFrameworkOutputTypeDef(TypedDict):
    framework: FrameworkTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListControlResourcesOutputTypeDef(TypedDict):
    resources: list[DiscoveredResourceTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListDiscoveredResourcesOutputTypeDef(TypedDict):
    resourceIdentifiers: list[DiscoveredResourceTypeDef]
    coverage: CoverageStatusType
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListEnabledFrameworksInputTypeDef(TypedDict):
    environmentArn: str
    project: NotRequired[str]
    filters: NotRequired[Sequence[EnabledFrameworkFilterTypeDef]]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListEnabledFrameworksOutputTypeDef(TypedDict):
    enabledFrameworks: list[EnabledFrameworkSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class EnvironmentConnectionSummaryTypeDef(TypedDict):
    connectionType: ConnectionTypeType
    status: ConnectionStatusType
    connectionId: NotRequired[str]
    s3: NotRequired[S3ConnectionDetailsTypeDef]
    github: NotRequired[GitHubConnectionDetailsTypeDef]
    sharepoint: NotRequired[SharePointConnectionDetailsTypeDef]
    createdAt: NotRequired[datetime]


class GetEnvironmentInputTypeDef(TypedDict):
    lookup: EnvironmentLookupTypeDef


class ListEnvironmentsOutputTypeDef(TypedDict):
    environments: list[EnvironmentSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class EnvironmentTypeDef(TypedDict):
    environmentId: str
    environmentArn: str
    status: Literal["CREATED"]
    environmentName: NotRequired[str]
    description: NotRequired[str]
    identityStore: NotRequired[IdentityStoreInfoTypeDef]
    domainPrefix: NotRequired[str]
    serviceRole: NotRequired[str]
    operatorRole: NotRequired[str]
    kmsKeyArn: NotRequired[str]
    regions: NotRequired[list[str]]
    environmentScope: NotRequired[EnvironmentScopeType]
    organizationalUnitIds: NotRequired[list[str]]
    evidenceLocation: NotRequired[str]
    tags: NotRequired[list[TagTypeDef]]
    createdAt: NotRequired[datetime]
    updatedAt: NotRequired[datetime]


class ListEvidenceInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    filters: NotRequired[Sequence[EvidenceFilterTypeDef]]


class ListFrameworksOutputTypeDef(TypedDict):
    frameworks: list[FrameworkSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class GetChatMessagesInputPaginateTypeDef(TypedDict):
    environmentArn: str
    sessionId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class GetResourceActivitiesQueryResultsInputPaginateTypeDef(TypedDict):
    environmentArn: str
    project: str
    queryId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAssessmentAnnotationsInputPaginateTypeDef(TypedDict):
    environmentArn: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: str
    assessmentId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAssessmentJournalRecordsInputPaginateTypeDef(TypedDict):
    environmentArn: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: str
    assessmentId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAssessmentsInputPaginateTypeDef(TypedDict):
    environmentArn: str
    project: str
    filters: NotRequired[Sequence[AssessmentFilterTypeDef]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListChatSessionsInputPaginateTypeDef(TypedDict):
    environmentArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListCommentsInputPaginateTypeDef(TypedDict):
    environmentArn: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: str
    filters: NotRequired[Sequence[CommentFilterTypeDef]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListControlGroupsInputPaginateTypeDef(TypedDict):
    environmentArn: str
    framework: str
    frameworkVersion: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListControlResourcesInputPaginateTypeDef(TypedDict):
    environmentArn: str
    framework: str
    frameworkVersion: str
    controlId: str
    project: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListControlsInputPaginateTypeDef(TypedDict):
    environmentArn: str
    framework: str
    frameworkVersion: str
    controlGroupId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDiscoveredResourcesInputPaginateTypeDef(TypedDict):
    environmentArn: str
    project: NotRequired[str]
    accountId: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListEnabledFrameworksInputPaginateTypeDef(TypedDict):
    environmentArn: str
    project: NotRequired[str]
    filters: NotRequired[Sequence[EnabledFrameworkFilterTypeDef]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListEnvironmentConnectionsInputPaginateTypeDef(TypedDict):
    environmentArn: str
    filters: NotRequired[Sequence[ConnectionFilterTypeDef]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListEnvironmentsInputPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListEvidenceAnnotationsInputPaginateTypeDef(TypedDict):
    environmentArn: str
    project: str
    evidenceId: str
    evidenceVersion: int
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListEvidenceInputPaginateTypeDef(TypedDict):
    environmentArn: str
    project: str
    filters: NotRequired[Sequence[EvidenceFilterTypeDef]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


ListFrameworksInputPaginateTypeDef = TypedDict(
    "ListFrameworksInputPaginateTypeDef",
    {
        "environmentArn": str,
        "type": NotRequired[FrameworkTypeType],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)


class ListInboundInvitationsInputPaginateTypeDef(TypedDict):
    status: NotRequired[InvitationStatusType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListOutboundInvitationsInputPaginateTypeDef(TypedDict):
    environmentArn: str
    status: NotRequired[InvitationStatusType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPermissionSetAssignmentsInputPaginateTypeDef(TypedDict):
    environmentArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPermissionSetsInputPaginateTypeDef(TypedDict):
    environmentArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListProjectsInputPaginateTypeDef(TypedDict):
    environmentArn: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTaskHistoryInputPaginateTypeDef(TypedDict):
    environmentArn: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: str
    taskId: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class PutControlStatusOverrideOutputTypeDef(TypedDict):
    statusOverride: StatusOverrideTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class RequirementStatusTypeDef(TypedDict):
    requirementId: str
    description: str
    status: RequirementComplianceStatusType
    statusOverride: NotRequired[StatusOverrideTypeDef]
    rationale: NotRequired[str]
    taskId: NotRequired[str]


class GetPermissionSetOutputTypeDef(TypedDict):
    permissionSet: PermissionSetDetailTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListInboundInvitationsOutputTypeDef(TypedDict):
    invitationSummaries: list[InboundInvitationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListOutboundInvitationsOutputTypeDef(TypedDict):
    invitationSummaries: list[InvitationSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListAssessmentOutcomesInputPaginateTypeDef(TypedDict):
    environmentArn: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: NotRequired[str]
    resourceIdentifier: NotRequired[str]
    aggregationLevel: NotRequired[AggregationLevelType]
    startTime: NotRequired[TimestampTypeDef]
    endTime: NotRequired[TimestampTypeDef]
    period: NotRequired[AssessmentOutcomePeriodType]
    statistic: NotRequired[AssessmentOutcomeStatType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListAssessmentOutcomesInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: NotRequired[str]
    resourceIdentifier: NotRequired[str]
    aggregationLevel: NotRequired[AggregationLevelType]
    startTime: NotRequired[TimestampTypeDef]
    endTime: NotRequired[TimestampTypeDef]
    period: NotRequired[AssessmentOutcomePeriodType]
    statistic: NotRequired[AssessmentOutcomeStatType]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class UpdateTaskInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    framework: str
    frameworkVersion: str
    controlId: str
    taskId: str
    assessmentId: NotRequired[str]
    status: NotRequired[TaskStatusType]
    dueAt: NotRequired[TimestampTypeDef]
    priority: NotRequired[TaskPriorityType]


class ListPermissionSetAssignmentsOutputTypeDef(TypedDict):
    assignments: list[PermissionSetAssignmentTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListPermissionSetsOutputTypeDef(TypedDict):
    permissionSets: list[PermissionSetSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListProjectsOutputTypeDef(TypedDict):
    projects: list[ProjectSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListTaskHistoryOutputTypeDef(TypedDict):
    history: list[TaskHistoryEntryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListTasksInputPaginateTypeDef(TypedDict):
    environmentArn: str
    project: str
    filters: NotRequired[Sequence[TaskFilterTypeDef]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListTasksInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    filters: NotRequired[Sequence[TaskFilterTypeDef]]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListTasksOutputTypeDef(TypedDict):
    tasks: list[TaskSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ResourceActivitiesEntryTypeDef(TypedDict):
    actionDetail: NotRequired[ActionCallDetailTypeDef]
    resourceDetail: NotRequired[ResourceCallDetailTypeDef]
    sessionDetail: NotRequired[SessionDetailTypeDef]


class StartResourceActivitiesQueryInputTypeDef(TypedDict):
    environmentArn: str
    project: str
    actorArn: str
    startTime: NotRequired[TimestampTypeDef]
    endTime: NotRequired[TimestampTypeDef]
    aggregationLevels: NotRequired[Sequence[ActivityAggregationLevelType]]
    filters: NotRequired[Sequence[ResourceActivitiesFilterTypeDef]]


class GetAssessmentOutputTypeDef(TypedDict):
    assessmentId: str
    environment: str
    framework: str
    frameworkVersion: str
    controlId: str
    project: str
    status: AssessmentStatusType
    result: str
    outcomePercentage: float
    context: str
    createdAt: datetime
    updatedAt: datetime
    organizationSummary: OrganizationSummaryTypeDef
    trigger: AssessmentTriggerType
    ResponseMetadata: ResponseMetadataTypeDef


class ListAssessmentOutcomesOutputTypeDef(TypedDict):
    assessmentOutcomes: list[AssessmentOutcomeDataPointTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class BatchGetCommentOutputTypeDef(TypedDict):
    comments: list[CommentTypeDef]
    errors: list[BatchGetCommentErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class BatchGetTaskOutputTypeDef(TypedDict):
    tasks: list[TaskTypeDef]
    errors: list[BatchGetTaskErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ChatOutputTypeDef(TypedDict):
    eventStream: AioEventStream[ChatEventStreamTypeDef]
    sessionId: str
    sequenceNumber: int
    ResponseMetadata: ResponseMetadataTypeDef


class CreateEnvironmentConnectionInputTypeDef(TypedDict):
    environmentArn: str
    providerConfig: ConnectionProviderConfigTypeDef


class DeleteEnvironmentConnectionInputTypeDef(TypedDict):
    environmentArn: str
    connectionId: NotRequired[str]
    providerConfig: NotRequired[ConnectionProviderKeyTypeDef]


class ListConnectionItemsInputPaginateTypeDef(TypedDict):
    environmentArn: str
    connectionId: NotRequired[str]
    providerConfig: NotRequired[ConnectionProviderKeyTypeDef]
    parentId: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListConnectionItemsInputTypeDef(TypedDict):
    environmentArn: str
    connectionId: NotRequired[str]
    providerConfig: NotRequired[ConnectionProviderKeyTypeDef]
    parentId: NotRequired[str]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListEvidenceOutputTypeDef(TypedDict):
    evidence: list[EvidenceSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class BatchGetControlOutputTypeDef(TypedDict):
    controls: list[ControlTypeDef]
    errors: list[BatchGetControlErrorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GetControlOutputTypeDef(TypedDict):
    control: ControlTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateEnvironmentInputTypeDef(TypedDict):
    environmentArn: str
    description: NotRequired[str]
    identityStore: NotRequired[IdentityStoreUpdateTypeDef]
    operatorRole: NotRequired[str]
    kmsKeyArn: NotRequired[str]
    regions: NotRequired[Sequence[str]]
    environmentScope: NotRequired[EnvironmentScopeType]
    organizationalUnitIds: NotRequired[OrganizationalUnitIdsUpdateTypeDef]


class ListEnvironmentConnectionsOutputTypeDef(TypedDict):
    items: list[EnvironmentConnectionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class GetEnvironmentOutputTypeDef(TypedDict):
    environment: EnvironmentTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetControlStatusOutputTypeDef(TypedDict):
    controlId: str
    controlGroupId: str
    status: ComplianceStatusType
    outcomePercentage: float
    applicableRequirementCount: int
    excludedRequirementCount: int
    statusOverride: StatusOverrideTypeDef
    lastAssessmentId: str
    lastAssessedAt: datetime
    lastAssessmentStatus: AssessmentStatusType
    requirementStatuses: list[RequirementStatusTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class GetResourceActivitiesQueryResultsOutputTypeDef(TypedDict):
    status: ResourceActivitiesQueryStatusType
    entries: list[ResourceActivitiesEntryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]
