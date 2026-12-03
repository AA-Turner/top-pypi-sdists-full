"""
Type annotations for assurance service Client.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_assurance.client import AssuranceClient

    session = Session()
    client: AssuranceClient = session.client("assurance")
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from typing import Any, overload

from botocore.client import BaseClient, ClientMeta
from botocore.errorfactory import BaseClientExceptions
from botocore.exceptions import ClientError as BotocoreClientError

from .paginator import (
    GetChatMessagesPaginator,
    GetResourceActivitiesQueryResultsPaginator,
    ListAssessmentAnnotationsPaginator,
    ListAssessmentJournalRecordsPaginator,
    ListAssessmentOutcomesPaginator,
    ListAssessmentsPaginator,
    ListChatSessionsPaginator,
    ListCommentsPaginator,
    ListConnectionItemsPaginator,
    ListControlGroupsPaginator,
    ListControlResourcesPaginator,
    ListControlsPaginator,
    ListDiscoveredResourcesPaginator,
    ListEnabledFrameworksPaginator,
    ListEnvironmentConnectionsPaginator,
    ListEnvironmentsPaginator,
    ListEvidenceAnnotationsPaginator,
    ListEvidencePaginator,
    ListFrameworksPaginator,
    ListInboundInvitationsPaginator,
    ListOutboundInvitationsPaginator,
    ListPermissionSetAssignmentsPaginator,
    ListPermissionSetsPaginator,
    ListProjectsPaginator,
    ListTaskHistoryPaginator,
    ListTasksPaginator,
)
from .type_defs import (
    AcceptInvitationInputTypeDef,
    AcceptInvitationOutputTypeDef,
    AssignPermissionSetInputTypeDef,
    AssignPermissionSetOutputTypeDef,
    BatchGetCommentInputTypeDef,
    BatchGetCommentOutputTypeDef,
    BatchGetControlInputTypeDef,
    BatchGetControlOutputTypeDef,
    BatchGetTaskInputTypeDef,
    BatchGetTaskOutputTypeDef,
    ChatInputTypeDef,
    ChatOutputTypeDef,
    CreateCommentInputTypeDef,
    CreateCommentOutputTypeDef,
    CreateControlGroupInputTypeDef,
    CreateControlInputTypeDef,
    CreateEnvironmentConnectionInputTypeDef,
    CreateEnvironmentConnectionOutputTypeDef,
    CreateEnvironmentInputTypeDef,
    CreateEnvironmentOutputTypeDef,
    CreateFrameworkInputTypeDef,
    CreateFrameworkOutputTypeDef,
    CreateInvitationInputTypeDef,
    CreateInvitationOutputTypeDef,
    CreatePermissionSetInputTypeDef,
    CreatePermissionSetOutputTypeDef,
    CreateProjectInputTypeDef,
    CreateProjectOutputTypeDef,
    DeleteCommentInputTypeDef,
    DeleteControlGroupInputTypeDef,
    DeleteControlInputTypeDef,
    DeleteEnvironmentConnectionInputTypeDef,
    DeleteEnvironmentInputTypeDef,
    DeleteEvidenceInputTypeDef,
    DeleteFrameworkInputTypeDef,
    DeleteInvitationInputTypeDef,
    DeletePermissionSetInputTypeDef,
    DeleteProjectInputTypeDef,
    DeleteProjectOutputTypeDef,
    DeregisterOrganizationDelegatedAdminInputTypeDef,
    DeregisterOrganizationDelegatedAdminOutputTypeDef,
    DisableFrameworkInputTypeDef,
    DisableFrameworkOutputTypeDef,
    EnableFrameworkInputTypeDef,
    EnableFrameworkOutputTypeDef,
    GetAnnotationInputTypeDef,
    GetAnnotationOutputTypeDef,
    GetAssessmentInputTypeDef,
    GetAssessmentOutputTypeDef,
    GetAssessmentReportContentInputTypeDef,
    GetAssessmentReportContentOutputTypeDef,
    GetAssessmentReportExportInputTypeDef,
    GetAssessmentReportExportOutputTypeDef,
    GetChatMessagesInputTypeDef,
    GetChatMessagesOutputTypeDef,
    GetCommentInputTypeDef,
    GetCommentOutputTypeDef,
    GetControlGroupInputTypeDef,
    GetControlGroupOutputTypeDef,
    GetControlInputTypeDef,
    GetControlOutputTypeDef,
    GetControlStatusInputTypeDef,
    GetControlStatusOutputTypeDef,
    GetEnvironmentInputTypeDef,
    GetEnvironmentOutputTypeDef,
    GetEvidenceContentInputTypeDef,
    GetEvidenceContentOutputTypeDef,
    GetEvidenceInputTypeDef,
    GetEvidenceOutputTypeDef,
    GetFrameworkInputTypeDef,
    GetFrameworkOutputTypeDef,
    GetInvitationInputTypeDef,
    GetInvitationOutputTypeDef,
    GetPermissionSetInputTypeDef,
    GetPermissionSetOutputTypeDef,
    GetProjectInputTypeDef,
    GetProjectOutputTypeDef,
    GetResourceActivitiesQueryResultsInputTypeDef,
    GetResourceActivitiesQueryResultsOutputTypeDef,
    GetTaskInputTypeDef,
    GetTaskOutputTypeDef,
    ListAssessmentAnnotationsInputTypeDef,
    ListAssessmentAnnotationsOutputTypeDef,
    ListAssessmentJournalRecordsInputTypeDef,
    ListAssessmentJournalRecordsOutputTypeDef,
    ListAssessmentOutcomesInputTypeDef,
    ListAssessmentOutcomesOutputTypeDef,
    ListAssessmentsInputTypeDef,
    ListAssessmentsOutputTypeDef,
    ListChatSessionsInputTypeDef,
    ListChatSessionsOutputTypeDef,
    ListCommentsInputTypeDef,
    ListCommentsOutputTypeDef,
    ListConnectionItemsInputTypeDef,
    ListConnectionItemsOutputTypeDef,
    ListControlGroupsInputTypeDef,
    ListControlGroupsOutputTypeDef,
    ListControlResourcesInputTypeDef,
    ListControlResourcesOutputTypeDef,
    ListControlsInputTypeDef,
    ListControlsOutputTypeDef,
    ListDiscoveredResourcesInputTypeDef,
    ListDiscoveredResourcesOutputTypeDef,
    ListEnabledFrameworksInputTypeDef,
    ListEnabledFrameworksOutputTypeDef,
    ListEnvironmentConnectionsInputTypeDef,
    ListEnvironmentConnectionsOutputTypeDef,
    ListEnvironmentsInputTypeDef,
    ListEnvironmentsOutputTypeDef,
    ListEvidenceAnnotationsInputTypeDef,
    ListEvidenceAnnotationsOutputTypeDef,
    ListEvidenceInputTypeDef,
    ListEvidenceOutputTypeDef,
    ListFrameworksInputTypeDef,
    ListFrameworksOutputTypeDef,
    ListInboundInvitationsInputTypeDef,
    ListInboundInvitationsOutputTypeDef,
    ListOutboundInvitationsInputTypeDef,
    ListOutboundInvitationsOutputTypeDef,
    ListPermissionSetAssignmentsInputTypeDef,
    ListPermissionSetAssignmentsOutputTypeDef,
    ListPermissionSetsInputTypeDef,
    ListPermissionSetsOutputTypeDef,
    ListProjectsInputTypeDef,
    ListProjectsOutputTypeDef,
    ListTagsForResourceInputTypeDef,
    ListTagsForResourceOutputTypeDef,
    ListTaskHistoryInputTypeDef,
    ListTaskHistoryOutputTypeDef,
    ListTasksInputTypeDef,
    ListTasksOutputTypeDef,
    PublishFrameworkInputTypeDef,
    PublishFrameworkOutputTypeDef,
    PutControlStatusOverrideInputTypeDef,
    PutControlStatusOverrideOutputTypeDef,
    PutEvidenceInputTypeDef,
    PutEvidenceOutputTypeDef,
    RegisterOrganizationDelegatedAdminInputTypeDef,
    RegisterOrganizationDelegatedAdminOutputTypeDef,
    RejectInvitationInputTypeDef,
    RevokePermissionSetInputTypeDef,
    StartAssessmentInputTypeDef,
    StartAssessmentOutputTypeDef,
    StartAssessmentReportExportInputTypeDef,
    StartAssessmentReportExportOutputTypeDef,
    StartResourceActivitiesQueryInputTypeDef,
    StartResourceActivitiesQueryOutputTypeDef,
    TagResourceInputTypeDef,
    UntagResourceInputTypeDef,
    UpdateCommentInputTypeDef,
    UpdateControlGroupInputTypeDef,
    UpdateControlInputTypeDef,
    UpdateEnvironmentInputTypeDef,
    UpdateEvidenceInputTypeDef,
    UpdateFrameworkInputTypeDef,
    UpdateFrameworkOutputTypeDef,
    UpdatePermissionSetInputTypeDef,
    UpdateProjectInputTypeDef,
    UpdateProjectOutputTypeDef,
    UpdateTaskInputTypeDef,
    UpdateTaskOutputTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Literal, Unpack
else:
    from typing_extensions import Literal, Unpack


__all__ = ("AssuranceClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    IntegrityException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    ServiceQuotaExceededException: type[BotocoreClientError]
    ThrottlingException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class AssuranceClient(BaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance.html#Assurance.Client)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        AssuranceClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance.html#Assurance.Client)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/can_paginate.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#can_paginate)
        """

    def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/generate_presigned_url.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#generate_presigned_url)
        """

    def accept_invitation(
        self, **kwargs: Unpack[AcceptInvitationInputTypeDef]
    ) -> AcceptInvitationOutputTypeDef:
        """
        Accepts a pending invitation to connect your account to an environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/accept_invitation.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#accept_invitation)
        """

    def assign_permission_set(
        self, **kwargs: Unpack[AssignPermissionSetInputTypeDef]
    ) -> AssignPermissionSetOutputTypeDef:
        """
        Assigns a permission set to a principal with optional scopes.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/assign_permission_set.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#assign_permission_set)
        """

    def batch_get_comment(
        self, **kwargs: Unpack[BatchGetCommentInputTypeDef]
    ) -> BatchGetCommentOutputTypeDef:
        """
        Retrieves multiple comments in a single request.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/batch_get_comment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#batch_get_comment)
        """

    def batch_get_control(
        self, **kwargs: Unpack[BatchGetControlInputTypeDef]
    ) -> BatchGetControlOutputTypeDef:
        """
        Retrieves multiple controls in a single request.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/batch_get_control.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#batch_get_control)
        """

    def batch_get_task(
        self, **kwargs: Unpack[BatchGetTaskInputTypeDef]
    ) -> BatchGetTaskOutputTypeDef:
        """
        Retrieves multiple tasks in a single request.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/batch_get_task.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#batch_get_task)
        """

    def chat(self, **kwargs: Unpack[ChatInputTypeDef]) -> ChatOutputTypeDef:
        """
        Starts a streaming chat turn with the AWS Assurance agent.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/chat.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#chat)
        """

    def create_comment(
        self, **kwargs: Unpack[CreateCommentInputTypeDef]
    ) -> CreateCommentOutputTypeDef:
        """
        Adds a new comment to a specific control.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/create_comment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#create_comment)
        """

    def create_control(self, **kwargs: Unpack[CreateControlInputTypeDef]) -> dict[str, Any]:
        """
        Creates a leaf control, which is a control with no child controls, in a custom
        framework.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/create_control.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#create_control)
        """

    def create_control_group(
        self, **kwargs: Unpack[CreateControlGroupInputTypeDef]
    ) -> dict[str, Any]:
        """
        Creates a control group within a custom framework.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/create_control_group.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#create_control_group)
        """

    def create_environment(
        self, **kwargs: Unpack[CreateEnvironmentInputTypeDef]
    ) -> CreateEnvironmentOutputTypeDef:
        """
        Creates a new governance environment with the specified name and service role.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/create_environment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#create_environment)
        """

    def create_environment_connection(
        self, **kwargs: Unpack[CreateEnvironmentConnectionInputTypeDef]
    ) -> CreateEnvironmentConnectionOutputTypeDef:
        """
        Creates a connection between a governance environment and an evidence source.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/create_environment_connection.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#create_environment_connection)
        """

    def create_framework(
        self, **kwargs: Unpack[CreateFrameworkInputTypeDef]
    ) -> CreateFrameworkOutputTypeDef:
        """
        Creates a custom framework.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/create_framework.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#create_framework)
        """

    def create_invitation(
        self, **kwargs: Unpack[CreateInvitationInputTypeDef]
    ) -> CreateInvitationOutputTypeDef:
        """
        Creates a pending invitation for a customer account to connect to an
        environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/create_invitation.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#create_invitation)
        """

    def create_permission_set(
        self, **kwargs: Unpack[CreatePermissionSetInputTypeDef]
    ) -> CreatePermissionSetOutputTypeDef:
        """
        Creates a new permission set in the environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/create_permission_set.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#create_permission_set)
        """

    def create_project(
        self, **kwargs: Unpack[CreateProjectInputTypeDef]
    ) -> CreateProjectOutputTypeDef:
        """
        Creates a new project with a list of resources in a governance environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/create_project.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#create_project)
        """

    def delete_comment(self, **kwargs: Unpack[DeleteCommentInputTypeDef]) -> dict[str, Any]:
        """
        Deletes a specific comment by its identifying fields.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/delete_comment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#delete_comment)
        """

    def delete_control(self, **kwargs: Unpack[DeleteControlInputTypeDef]) -> dict[str, Any]:
        """
        Deletes a custom control.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/delete_control.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#delete_control)
        """

    def delete_control_group(
        self, **kwargs: Unpack[DeleteControlGroupInputTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes a control group.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/delete_control_group.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#delete_control_group)
        """

    def delete_environment(self, **kwargs: Unpack[DeleteEnvironmentInputTypeDef]) -> dict[str, Any]:
        """
        Deletes a governance environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/delete_environment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#delete_environment)
        """

    def delete_environment_connection(
        self, **kwargs: Unpack[DeleteEnvironmentConnectionInputTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes a connection from a governance environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/delete_environment_connection.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#delete_environment_connection)
        """

    def delete_evidence(self, **kwargs: Unpack[DeleteEvidenceInputTypeDef]) -> dict[str, Any]:
        """
        Removes an evidence item.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/delete_evidence.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#delete_evidence)
        """

    def delete_framework(self, **kwargs: Unpack[DeleteFrameworkInputTypeDef]) -> dict[str, Any]:
        """
        Deletes a custom framework that you no longer need.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/delete_framework.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#delete_framework)
        """

    def delete_invitation(self, **kwargs: Unpack[DeleteInvitationInputTypeDef]) -> dict[str, Any]:
        """
        Deletes an invitation or unlinks a connected account for an environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/delete_invitation.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#delete_invitation)
        """

    def delete_permission_set(
        self, **kwargs: Unpack[DeletePermissionSetInputTypeDef]
    ) -> dict[str, Any]:
        """
        Deletes a permission set.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/delete_permission_set.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#delete_permission_set)
        """

    def delete_project(
        self, **kwargs: Unpack[DeleteProjectInputTypeDef]
    ) -> DeleteProjectOutputTypeDef:
        """
        Deletes a project and all its associated resources.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/delete_project.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#delete_project)
        """

    def deregister_organization_delegated_admin(
        self, **kwargs: Unpack[DeregisterOrganizationDelegatedAdminInputTypeDef]
    ) -> DeregisterOrganizationDelegatedAdminOutputTypeDef:
        """
        Removes the delegated administrator for AWS Assurance from your organization.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/deregister_organization_delegated_admin.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#deregister_organization_delegated_admin)
        """

    def disable_framework(
        self, **kwargs: Unpack[DisableFrameworkInputTypeDef]
    ) -> DisableFrameworkOutputTypeDef:
        """
        Disables a previously enabled framework for a specific project.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/disable_framework.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#disable_framework)
        """

    def enable_framework(
        self, **kwargs: Unpack[EnableFrameworkInputTypeDef]
    ) -> EnableFrameworkOutputTypeDef:
        """
        Enables a compliance framework for a project in a governance environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/enable_framework.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#enable_framework)
        """

    def get_annotation(
        self, **kwargs: Unpack[GetAnnotationInputTypeDef]
    ) -> GetAnnotationOutputTypeDef:
        """
        Retrieves the annotation for a specific piece of evidence.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_annotation.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_annotation)
        """

    def get_assessment(
        self, **kwargs: Unpack[GetAssessmentInputTypeDef]
    ) -> GetAssessmentOutputTypeDef:
        """
        Retrieves a single assessment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_assessment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_assessment)
        """

    def get_assessment_report_content(
        self, **kwargs: Unpack[GetAssessmentReportContentInputTypeDef]
    ) -> GetAssessmentReportContentOutputTypeDef:
        """
        Returns an assessment report.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_assessment_report_content.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_assessment_report_content)
        """

    def get_assessment_report_export(
        self, **kwargs: Unpack[GetAssessmentReportExportInputTypeDef]
    ) -> GetAssessmentReportExportOutputTypeDef:
        """
        Gets the status of an assessment report export.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_assessment_report_export.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_assessment_report_export)
        """

    def get_chat_messages(
        self, **kwargs: Unpack[GetChatMessagesInputTypeDef]
    ) -> GetChatMessagesOutputTypeDef:
        """
        Gets messages for a chat session in chronological order.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_chat_messages.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_chat_messages)
        """

    def get_comment(self, **kwargs: Unpack[GetCommentInputTypeDef]) -> GetCommentOutputTypeDef:
        """
        Retrieves a specific comment by its identifying fields.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_comment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_comment)
        """

    def get_control(self, **kwargs: Unpack[GetControlInputTypeDef]) -> GetControlOutputTypeDef:
        """
        Retrieves a single leaf control within a framework version, including its
        title, description, and requirements.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_control.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_control)
        """

    def get_control_group(
        self, **kwargs: Unpack[GetControlGroupInputTypeDef]
    ) -> GetControlGroupOutputTypeDef:
        """
        Retrieves a single control group's own attributes (title, description, status)
        within a framework version.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_control_group.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_control_group)
        """

    def get_control_status(
        self, **kwargs: Unpack[GetControlStatusInputTypeDef]
    ) -> GetControlStatusOutputTypeDef:
        """
        Retrieves the effective compliance status of a control in a project.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_control_status.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_control_status)
        """

    def get_environment(
        self, **kwargs: Unpack[GetEnvironmentInputTypeDef]
    ) -> GetEnvironmentOutputTypeDef:
        """
        Retrieves a governance environment by ARN or domain.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_environment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_environment)
        """

    def get_evidence(self, **kwargs: Unpack[GetEvidenceInputTypeDef]) -> GetEvidenceOutputTypeDef:
        """
        Retrieves metadata for an evidence item.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_evidence.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_evidence)
        """

    def get_evidence_content(
        self, **kwargs: Unpack[GetEvidenceContentInputTypeDef]
    ) -> GetEvidenceContentOutputTypeDef:
        """
        Returns the content of an evidence item.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_evidence_content.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_evidence_content)
        """

    def get_framework(
        self, **kwargs: Unpack[GetFrameworkInputTypeDef]
    ) -> GetFrameworkOutputTypeDef:
        """
        Retrieves a framework resource by type and key fields.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_framework.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_framework)
        """

    def get_invitation(
        self, **kwargs: Unpack[GetInvitationInputTypeDef]
    ) -> GetInvitationOutputTypeDef:
        """
        Retrieves a single invitation, identified by <code>environmentArn</code> and
        <code>inviteeAccountId</code>.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_invitation.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_invitation)
        """

    def get_permission_set(
        self, **kwargs: Unpack[GetPermissionSetInputTypeDef]
    ) -> GetPermissionSetOutputTypeDef:
        """
        Retrieves a permission set by ID.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_permission_set.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_permission_set)
        """

    def get_project(self, **kwargs: Unpack[GetProjectInputTypeDef]) -> GetProjectOutputTypeDef:
        """
        Retrieves a project and all its associated resources.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_project.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_project)
        """

    def get_resource_activities_query_results(
        self, **kwargs: Unpack[GetResourceActivitiesQueryResultsInputTypeDef]
    ) -> GetResourceActivitiesQueryResultsOutputTypeDef:
        """
        Gets the status of a query that <code>StartResourceActivitiesQuery</code>
        started, and one page of its results.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_resource_activities_query_results.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_resource_activities_query_results)
        """

    def get_task(self, **kwargs: Unpack[GetTaskInputTypeDef]) -> GetTaskOutputTypeDef:
        """
        Retrieves a specific task by its identifying fields.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_task.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_task)
        """

    def list_assessment_annotations(
        self, **kwargs: Unpack[ListAssessmentAnnotationsInputTypeDef]
    ) -> ListAssessmentAnnotationsOutputTypeDef:
        """
        Lists the annotations on one assessment, paginated.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_assessment_annotations.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_assessment_annotations)
        """

    def list_assessment_journal_records(
        self, **kwargs: Unpack[ListAssessmentJournalRecordsInputTypeDef]
    ) -> ListAssessmentJournalRecordsOutputTypeDef:
        """
        Lists assessment journal records, paginated.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_assessment_journal_records.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_assessment_journal_records)
        """

    def list_assessment_outcomes(
        self, **kwargs: Unpack[ListAssessmentOutcomesInputTypeDef]
    ) -> ListAssessmentOutcomesOutputTypeDef:
        """
        Returns the compliance score of a framework in a project over a time range.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_assessment_outcomes.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_assessment_outcomes)
        """

    def list_assessments(
        self, **kwargs: Unpack[ListAssessmentsInputTypeDef]
    ) -> ListAssessmentsOutputTypeDef:
        """
        Lists assessments, paginated.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_assessments.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_assessments)
        """

    def list_chat_sessions(
        self, **kwargs: Unpack[ListChatSessionsInputTypeDef]
    ) -> ListChatSessionsOutputTypeDef:
        """
        Lists chat sessions for you in a governance environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_chat_sessions.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_chat_sessions)
        """

    def list_comments(
        self, **kwargs: Unpack[ListCommentsInputTypeDef]
    ) -> ListCommentsOutputTypeDef:
        """
        Lists the comments on a specific control, optionally narrowed to a task.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_comments.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_comments)
        """

    def list_connection_items(
        self, **kwargs: Unpack[ListConnectionItemsInputTypeDef]
    ) -> ListConnectionItemsOutputTypeDef:
        """
        Lists the items that a connection can access, one level at a time, to help you
        find a document without knowing its URL.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_connection_items.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_connection_items)
        """

    def list_control_groups(
        self, **kwargs: Unpack[ListControlGroupsInputTypeDef]
    ) -> ListControlGroupsOutputTypeDef:
        """
        Lists the control groups in a framework version.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_control_groups.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_control_groups)
        """

    def list_control_resources(
        self, **kwargs: Unpack[ListControlResourcesInputTypeDef]
    ) -> ListControlResourcesOutputTypeDef:
        """
        Lists the resources that are in scope for the automated evaluation of a control.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_control_resources.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_control_resources)
        """

    def list_controls(
        self, **kwargs: Unpack[ListControlsInputTypeDef]
    ) -> ListControlsOutputTypeDef:
        """
        Lists the leaf controls within a single control group in a framework version.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_controls.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_controls)
        """

    def list_discovered_resources(
        self, **kwargs: Unpack[ListDiscoveredResourcesInputTypeDef]
    ) -> ListDiscoveredResourcesOutputTypeDef:
        """
        Lists the resources that are in scope for an environment or project.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_discovered_resources.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_discovered_resources)
        """

    def list_enabled_frameworks(
        self, **kwargs: Unpack[ListEnabledFrameworksInputTypeDef]
    ) -> ListEnabledFrameworksOutputTypeDef:
        """
        Lists the frameworks enabled in a governance environment, optionally narrowed
        by <code>filters</code>.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_enabled_frameworks.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_enabled_frameworks)
        """

    def list_environment_connections(
        self, **kwargs: Unpack[ListEnvironmentConnectionsInputTypeDef]
    ) -> ListEnvironmentConnectionsOutputTypeDef:
        """
        Lists the connections for a governance environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_environment_connections.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_environment_connections)
        """

    def list_environments(
        self, **kwargs: Unpack[ListEnvironmentsInputTypeDef]
    ) -> ListEnvironmentsOutputTypeDef:
        """
        Lists your governance environments.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_environments.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_environments)
        """

    def list_evidence(
        self, **kwargs: Unpack[ListEvidenceInputTypeDef]
    ) -> ListEvidenceOutputTypeDef:
        """
        Lists evidence items (paginated).

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_evidence.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_evidence)
        """

    def list_evidence_annotations(
        self, **kwargs: Unpack[ListEvidenceAnnotationsInputTypeDef]
    ) -> ListEvidenceAnnotationsOutputTypeDef:
        """
        Lists the annotations on one version of a piece of evidence within a project,
        paginated.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_evidence_annotations.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_evidence_annotations)
        """

    def list_frameworks(
        self, **kwargs: Unpack[ListFrameworksInputTypeDef]
    ) -> ListFrameworksOutputTypeDef:
        """
        Lists frameworks by type, with optional pagination.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_frameworks.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_frameworks)
        """

    def list_inbound_invitations(
        self, **kwargs: Unpack[ListInboundInvitationsInputTypeDef]
    ) -> ListInboundInvitationsOutputTypeDef:
        """
        Lists the invitations addressed to your account, across all environments.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_inbound_invitations.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_inbound_invitations)
        """

    def list_outbound_invitations(
        self, **kwargs: Unpack[ListOutboundInvitationsInputTypeDef]
    ) -> ListOutboundInvitationsOutputTypeDef:
        """
        Lists the invitations that you extended from an environment you own.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_outbound_invitations.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_outbound_invitations)
        """

    def list_permission_set_assignments(
        self, **kwargs: Unpack[ListPermissionSetAssignmentsInputTypeDef]
    ) -> ListPermissionSetAssignmentsOutputTypeDef:
        """
        Lists permission set assignments for an environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_permission_set_assignments.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_permission_set_assignments)
        """

    def list_permission_sets(
        self, **kwargs: Unpack[ListPermissionSetsInputTypeDef]
    ) -> ListPermissionSetsOutputTypeDef:
        """
        Lists permission sets for an environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_permission_sets.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_permission_sets)
        """

    def list_projects(
        self, **kwargs: Unpack[ListProjectsInputTypeDef]
    ) -> ListProjectsOutputTypeDef:
        """
        Lists all projects within a governance environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_projects.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_projects)
        """

    def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceInputTypeDef]
    ) -> ListTagsForResourceOutputTypeDef:
        """
        Lists tags for a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_tags_for_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_tags_for_resource)
        """

    def list_task_history(
        self, **kwargs: Unpack[ListTaskHistoryInputTypeDef]
    ) -> ListTaskHistoryOutputTypeDef:
        """
        Lists task history across assessments for a given task, ordered by most recent
        first.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_task_history.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_task_history)
        """

    def list_tasks(self, **kwargs: Unpack[ListTasksInputTypeDef]) -> ListTasksOutputTypeDef:
        """
        Lists all tasks within a governance environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/list_tasks.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#list_tasks)
        """

    def publish_framework(
        self, **kwargs: Unpack[PublishFrameworkInputTypeDef]
    ) -> PublishFrameworkOutputTypeDef:
        """
        Publishes a custom framework, transitioning its status from PENDING to ACTIVE.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/publish_framework.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#publish_framework)
        """

    def put_control_status_override(
        self, **kwargs: Unpack[PutControlStatusOverrideInputTypeDef]
    ) -> PutControlStatusOverrideOutputTypeDef:
        """
        Marks a control, or one of its requirements, as not applicable to a project, or
        makes it applicable again.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/put_control_status_override.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#put_control_status_override)
        """

    def put_evidence(self, **kwargs: Unpack[PutEvidenceInputTypeDef]) -> PutEvidenceOutputTypeDef:
        """
        Adds evidence to support a compliance assessment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/put_evidence.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#put_evidence)
        """

    def register_organization_delegated_admin(
        self, **kwargs: Unpack[RegisterOrganizationDelegatedAdminInputTypeDef]
    ) -> RegisterOrganizationDelegatedAdminOutputTypeDef:
        """
        Registers a member account of your organization as the delegated administrator
        for AWS Assurance.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/register_organization_delegated_admin.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#register_organization_delegated_admin)
        """

    def reject_invitation(self, **kwargs: Unpack[RejectInvitationInputTypeDef]) -> dict[str, Any]:
        """
        Rejects (declines) a pending invitation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/reject_invitation.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#reject_invitation)
        """

    def revoke_permission_set(
        self, **kwargs: Unpack[RevokePermissionSetInputTypeDef]
    ) -> dict[str, Any]:
        """
        Revokes a permission set assignment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/revoke_permission_set.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#revoke_permission_set)
        """

    def start_assessment(
        self, **kwargs: Unpack[StartAssessmentInputTypeDef]
    ) -> StartAssessmentOutputTypeDef:
        """
        Begins a new assessment for a control or framework.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/start_assessment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#start_assessment)
        """

    def start_assessment_report_export(
        self, **kwargs: Unpack[StartAssessmentReportExportInputTypeDef]
    ) -> StartAssessmentReportExportOutputTypeDef:
        """
        Starts preparing an assessment report for a framework in a project.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/start_assessment_report_export.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#start_assessment_report_export)
        """

    def start_resource_activities_query(
        self, **kwargs: Unpack[StartResourceActivitiesQueryInputTypeDef]
    ) -> StartResourceActivitiesQueryOutputTypeDef:
        """
        Starts a query of the AWS API calls that an artificial intelligence (AI) agent
        on Amazon Bedrock AgentCore Runtime made.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/start_resource_activities_query.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#start_resource_activities_query)
        """

    def tag_resource(self, **kwargs: Unpack[TagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Adds or overwrites tags on a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/tag_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#tag_resource)
        """

    def untag_resource(self, **kwargs: Unpack[UntagResourceInputTypeDef]) -> dict[str, Any]:
        """
        Removes tags from a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/untag_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#untag_resource)
        """

    def update_comment(self, **kwargs: Unpack[UpdateCommentInputTypeDef]) -> dict[str, Any]:
        """
        Modifies the content of an existing comment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/update_comment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#update_comment)
        """

    def update_control(self, **kwargs: Unpack[UpdateControlInputTypeDef]) -> dict[str, Any]:
        """
        Updates a custom control.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/update_control.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#update_control)
        """

    def update_control_group(
        self, **kwargs: Unpack[UpdateControlGroupInputTypeDef]
    ) -> dict[str, Any]:
        """
        Updates a control group.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/update_control_group.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#update_control_group)
        """

    def update_environment(self, **kwargs: Unpack[UpdateEnvironmentInputTypeDef]) -> dict[str, Any]:
        """
        Updates a governance environment.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/update_environment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#update_environment)
        """

    def update_evidence(self, **kwargs: Unpack[UpdateEvidenceInputTypeDef]) -> dict[str, Any]:
        """
        Updates evidence metadata and manages control links (add or remove) and
        re-analysis without creating a new evidence version.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/update_evidence.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#update_evidence)
        """

    def update_framework(
        self, **kwargs: Unpack[UpdateFrameworkInputTypeDef]
    ) -> UpdateFrameworkOutputTypeDef:
        """
        Updates the title or description of a custom framework.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/update_framework.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#update_framework)
        """

    def update_permission_set(
        self, **kwargs: Unpack[UpdatePermissionSetInputTypeDef]
    ) -> dict[str, Any]:
        """
        Updates an existing permission set.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/update_permission_set.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#update_permission_set)
        """

    def update_project(
        self, **kwargs: Unpack[UpdateProjectInputTypeDef]
    ) -> UpdateProjectOutputTypeDef:
        """
        Updates an existing project.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/update_project.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#update_project)
        """

    def update_task(self, **kwargs: Unpack[UpdateTaskInputTypeDef]) -> UpdateTaskOutputTypeDef:
        """
        Updates an existing task.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/update_task.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#update_task)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["get_chat_messages"]
    ) -> GetChatMessagesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["get_resource_activities_query_results"]
    ) -> GetResourceActivitiesQueryResultsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_assessment_annotations"]
    ) -> ListAssessmentAnnotationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_assessment_journal_records"]
    ) -> ListAssessmentJournalRecordsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_assessment_outcomes"]
    ) -> ListAssessmentOutcomesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_assessments"]
    ) -> ListAssessmentsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_chat_sessions"]
    ) -> ListChatSessionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_comments"]
    ) -> ListCommentsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_connection_items"]
    ) -> ListConnectionItemsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_control_groups"]
    ) -> ListControlGroupsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_control_resources"]
    ) -> ListControlResourcesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_controls"]
    ) -> ListControlsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_discovered_resources"]
    ) -> ListDiscoveredResourcesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_enabled_frameworks"]
    ) -> ListEnabledFrameworksPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_environment_connections"]
    ) -> ListEnvironmentConnectionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_environments"]
    ) -> ListEnvironmentsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_evidence_annotations"]
    ) -> ListEvidenceAnnotationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_evidence"]
    ) -> ListEvidencePaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_frameworks"]
    ) -> ListFrameworksPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_inbound_invitations"]
    ) -> ListInboundInvitationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_outbound_invitations"]
    ) -> ListOutboundInvitationsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_permission_set_assignments"]
    ) -> ListPermissionSetAssignmentsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_permission_sets"]
    ) -> ListPermissionSetsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_projects"]
    ) -> ListProjectsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_task_history"]
    ) -> ListTaskHistoryPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_tasks"]
    ) -> ListTasksPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/client/#get_paginator)
        """
