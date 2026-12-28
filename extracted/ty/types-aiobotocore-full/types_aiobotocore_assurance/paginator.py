"""
Type annotations for assurance service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_assurance.client import AssuranceClient
    from types_aiobotocore_assurance.paginator import (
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

    session = get_session()
    with session.create_client("assurance") as client:
        client: AssuranceClient

        get_chat_messages_paginator: GetChatMessagesPaginator = client.get_paginator("get_chat_messages")
        get_resource_activities_query_results_paginator: GetResourceActivitiesQueryResultsPaginator = client.get_paginator("get_resource_activities_query_results")
        list_assessment_annotations_paginator: ListAssessmentAnnotationsPaginator = client.get_paginator("list_assessment_annotations")
        list_assessment_journal_records_paginator: ListAssessmentJournalRecordsPaginator = client.get_paginator("list_assessment_journal_records")
        list_assessment_outcomes_paginator: ListAssessmentOutcomesPaginator = client.get_paginator("list_assessment_outcomes")
        list_assessments_paginator: ListAssessmentsPaginator = client.get_paginator("list_assessments")
        list_chat_sessions_paginator: ListChatSessionsPaginator = client.get_paginator("list_chat_sessions")
        list_comments_paginator: ListCommentsPaginator = client.get_paginator("list_comments")
        list_connection_items_paginator: ListConnectionItemsPaginator = client.get_paginator("list_connection_items")
        list_control_groups_paginator: ListControlGroupsPaginator = client.get_paginator("list_control_groups")
        list_control_resources_paginator: ListControlResourcesPaginator = client.get_paginator("list_control_resources")
        list_controls_paginator: ListControlsPaginator = client.get_paginator("list_controls")
        list_discovered_resources_paginator: ListDiscoveredResourcesPaginator = client.get_paginator("list_discovered_resources")
        list_enabled_frameworks_paginator: ListEnabledFrameworksPaginator = client.get_paginator("list_enabled_frameworks")
        list_environment_connections_paginator: ListEnvironmentConnectionsPaginator = client.get_paginator("list_environment_connections")
        list_environments_paginator: ListEnvironmentsPaginator = client.get_paginator("list_environments")
        list_evidence_annotations_paginator: ListEvidenceAnnotationsPaginator = client.get_paginator("list_evidence_annotations")
        list_evidence_paginator: ListEvidencePaginator = client.get_paginator("list_evidence")
        list_frameworks_paginator: ListFrameworksPaginator = client.get_paginator("list_frameworks")
        list_inbound_invitations_paginator: ListInboundInvitationsPaginator = client.get_paginator("list_inbound_invitations")
        list_outbound_invitations_paginator: ListOutboundInvitationsPaginator = client.get_paginator("list_outbound_invitations")
        list_permission_set_assignments_paginator: ListPermissionSetAssignmentsPaginator = client.get_paginator("list_permission_set_assignments")
        list_permission_sets_paginator: ListPermissionSetsPaginator = client.get_paginator("list_permission_sets")
        list_projects_paginator: ListProjectsPaginator = client.get_paginator("list_projects")
        list_task_history_paginator: ListTaskHistoryPaginator = client.get_paginator("list_task_history")
        list_tasks_paginator: ListTasksPaginator = client.get_paginator("list_tasks")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    GetChatMessagesInputPaginateTypeDef,
    GetChatMessagesOutputTypeDef,
    GetResourceActivitiesQueryResultsInputPaginateTypeDef,
    GetResourceActivitiesQueryResultsOutputTypeDef,
    ListAssessmentAnnotationsInputPaginateTypeDef,
    ListAssessmentAnnotationsOutputTypeDef,
    ListAssessmentJournalRecordsInputPaginateTypeDef,
    ListAssessmentJournalRecordsOutputTypeDef,
    ListAssessmentOutcomesInputPaginateTypeDef,
    ListAssessmentOutcomesOutputTypeDef,
    ListAssessmentsInputPaginateTypeDef,
    ListAssessmentsOutputTypeDef,
    ListChatSessionsInputPaginateTypeDef,
    ListChatSessionsOutputTypeDef,
    ListCommentsInputPaginateTypeDef,
    ListCommentsOutputTypeDef,
    ListConnectionItemsInputPaginateTypeDef,
    ListConnectionItemsOutputTypeDef,
    ListControlGroupsInputPaginateTypeDef,
    ListControlGroupsOutputTypeDef,
    ListControlResourcesInputPaginateTypeDef,
    ListControlResourcesOutputTypeDef,
    ListControlsInputPaginateTypeDef,
    ListControlsOutputTypeDef,
    ListDiscoveredResourcesInputPaginateTypeDef,
    ListDiscoveredResourcesOutputTypeDef,
    ListEnabledFrameworksInputPaginateTypeDef,
    ListEnabledFrameworksOutputTypeDef,
    ListEnvironmentConnectionsInputPaginateTypeDef,
    ListEnvironmentConnectionsOutputTypeDef,
    ListEnvironmentsInputPaginateTypeDef,
    ListEnvironmentsOutputTypeDef,
    ListEvidenceAnnotationsInputPaginateTypeDef,
    ListEvidenceAnnotationsOutputTypeDef,
    ListEvidenceInputPaginateTypeDef,
    ListEvidenceOutputTypeDef,
    ListFrameworksInputPaginateTypeDef,
    ListFrameworksOutputTypeDef,
    ListInboundInvitationsInputPaginateTypeDef,
    ListInboundInvitationsOutputTypeDef,
    ListOutboundInvitationsInputPaginateTypeDef,
    ListOutboundInvitationsOutputTypeDef,
    ListPermissionSetAssignmentsInputPaginateTypeDef,
    ListPermissionSetAssignmentsOutputTypeDef,
    ListPermissionSetsInputPaginateTypeDef,
    ListPermissionSetsOutputTypeDef,
    ListProjectsInputPaginateTypeDef,
    ListProjectsOutputTypeDef,
    ListTaskHistoryInputPaginateTypeDef,
    ListTaskHistoryOutputTypeDef,
    ListTasksInputPaginateTypeDef,
    ListTasksOutputTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "GetChatMessagesPaginator",
    "GetResourceActivitiesQueryResultsPaginator",
    "ListAssessmentAnnotationsPaginator",
    "ListAssessmentJournalRecordsPaginator",
    "ListAssessmentOutcomesPaginator",
    "ListAssessmentsPaginator",
    "ListChatSessionsPaginator",
    "ListCommentsPaginator",
    "ListConnectionItemsPaginator",
    "ListControlGroupsPaginator",
    "ListControlResourcesPaginator",
    "ListControlsPaginator",
    "ListDiscoveredResourcesPaginator",
    "ListEnabledFrameworksPaginator",
    "ListEnvironmentConnectionsPaginator",
    "ListEnvironmentsPaginator",
    "ListEvidenceAnnotationsPaginator",
    "ListEvidencePaginator",
    "ListFrameworksPaginator",
    "ListInboundInvitationsPaginator",
    "ListOutboundInvitationsPaginator",
    "ListPermissionSetAssignmentsPaginator",
    "ListPermissionSetsPaginator",
    "ListProjectsPaginator",
    "ListTaskHistoryPaginator",
    "ListTasksPaginator",
)


if TYPE_CHECKING:
    _GetChatMessagesPaginatorBase = AioPaginator[GetChatMessagesOutputTypeDef]
else:
    _GetChatMessagesPaginatorBase = AioPaginator  # type: ignore[assignment]


class GetChatMessagesPaginator(_GetChatMessagesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/GetChatMessages.html#Assurance.Paginator.GetChatMessages)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#getchatmessagespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetChatMessagesInputPaginateTypeDef]
    ) -> AioPageIterator[GetChatMessagesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/GetChatMessages.html#Assurance.Paginator.GetChatMessages.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#getchatmessagespaginator)
        """


if TYPE_CHECKING:
    _GetResourceActivitiesQueryResultsPaginatorBase = AioPaginator[
        GetResourceActivitiesQueryResultsOutputTypeDef
    ]
else:
    _GetResourceActivitiesQueryResultsPaginatorBase = AioPaginator  # type: ignore[assignment]


class GetResourceActivitiesQueryResultsPaginator(_GetResourceActivitiesQueryResultsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/GetResourceActivitiesQueryResults.html#Assurance.Paginator.GetResourceActivitiesQueryResults)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#getresourceactivitiesqueryresultspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetResourceActivitiesQueryResultsInputPaginateTypeDef]
    ) -> AioPageIterator[GetResourceActivitiesQueryResultsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/GetResourceActivitiesQueryResults.html#Assurance.Paginator.GetResourceActivitiesQueryResults.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#getresourceactivitiesqueryresultspaginator)
        """


if TYPE_CHECKING:
    _ListAssessmentAnnotationsPaginatorBase = AioPaginator[ListAssessmentAnnotationsOutputTypeDef]
else:
    _ListAssessmentAnnotationsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAssessmentAnnotationsPaginator(_ListAssessmentAnnotationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListAssessmentAnnotations.html#Assurance.Paginator.ListAssessmentAnnotations)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listassessmentannotationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAssessmentAnnotationsInputPaginateTypeDef]
    ) -> AioPageIterator[ListAssessmentAnnotationsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListAssessmentAnnotations.html#Assurance.Paginator.ListAssessmentAnnotations.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listassessmentannotationspaginator)
        """


if TYPE_CHECKING:
    _ListAssessmentJournalRecordsPaginatorBase = AioPaginator[
        ListAssessmentJournalRecordsOutputTypeDef
    ]
else:
    _ListAssessmentJournalRecordsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAssessmentJournalRecordsPaginator(_ListAssessmentJournalRecordsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListAssessmentJournalRecords.html#Assurance.Paginator.ListAssessmentJournalRecords)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listassessmentjournalrecordspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAssessmentJournalRecordsInputPaginateTypeDef]
    ) -> AioPageIterator[ListAssessmentJournalRecordsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListAssessmentJournalRecords.html#Assurance.Paginator.ListAssessmentJournalRecords.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listassessmentjournalrecordspaginator)
        """


if TYPE_CHECKING:
    _ListAssessmentOutcomesPaginatorBase = AioPaginator[ListAssessmentOutcomesOutputTypeDef]
else:
    _ListAssessmentOutcomesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAssessmentOutcomesPaginator(_ListAssessmentOutcomesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListAssessmentOutcomes.html#Assurance.Paginator.ListAssessmentOutcomes)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listassessmentoutcomespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAssessmentOutcomesInputPaginateTypeDef]
    ) -> AioPageIterator[ListAssessmentOutcomesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListAssessmentOutcomes.html#Assurance.Paginator.ListAssessmentOutcomes.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listassessmentoutcomespaginator)
        """


if TYPE_CHECKING:
    _ListAssessmentsPaginatorBase = AioPaginator[ListAssessmentsOutputTypeDef]
else:
    _ListAssessmentsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAssessmentsPaginator(_ListAssessmentsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListAssessments.html#Assurance.Paginator.ListAssessments)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listassessmentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAssessmentsInputPaginateTypeDef]
    ) -> AioPageIterator[ListAssessmentsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListAssessments.html#Assurance.Paginator.ListAssessments.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listassessmentspaginator)
        """


if TYPE_CHECKING:
    _ListChatSessionsPaginatorBase = AioPaginator[ListChatSessionsOutputTypeDef]
else:
    _ListChatSessionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListChatSessionsPaginator(_ListChatSessionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListChatSessions.html#Assurance.Paginator.ListChatSessions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listchatsessionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListChatSessionsInputPaginateTypeDef]
    ) -> AioPageIterator[ListChatSessionsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListChatSessions.html#Assurance.Paginator.ListChatSessions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listchatsessionspaginator)
        """


if TYPE_CHECKING:
    _ListCommentsPaginatorBase = AioPaginator[ListCommentsOutputTypeDef]
else:
    _ListCommentsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListCommentsPaginator(_ListCommentsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListComments.html#Assurance.Paginator.ListComments)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listcommentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCommentsInputPaginateTypeDef]
    ) -> AioPageIterator[ListCommentsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListComments.html#Assurance.Paginator.ListComments.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listcommentspaginator)
        """


if TYPE_CHECKING:
    _ListConnectionItemsPaginatorBase = AioPaginator[ListConnectionItemsOutputTypeDef]
else:
    _ListConnectionItemsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListConnectionItemsPaginator(_ListConnectionItemsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListConnectionItems.html#Assurance.Paginator.ListConnectionItems)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listconnectionitemspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListConnectionItemsInputPaginateTypeDef]
    ) -> AioPageIterator[ListConnectionItemsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListConnectionItems.html#Assurance.Paginator.ListConnectionItems.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listconnectionitemspaginator)
        """


if TYPE_CHECKING:
    _ListControlGroupsPaginatorBase = AioPaginator[ListControlGroupsOutputTypeDef]
else:
    _ListControlGroupsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListControlGroupsPaginator(_ListControlGroupsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListControlGroups.html#Assurance.Paginator.ListControlGroups)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listcontrolgroupspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListControlGroupsInputPaginateTypeDef]
    ) -> AioPageIterator[ListControlGroupsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListControlGroups.html#Assurance.Paginator.ListControlGroups.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listcontrolgroupspaginator)
        """


if TYPE_CHECKING:
    _ListControlResourcesPaginatorBase = AioPaginator[ListControlResourcesOutputTypeDef]
else:
    _ListControlResourcesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListControlResourcesPaginator(_ListControlResourcesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListControlResources.html#Assurance.Paginator.ListControlResources)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listcontrolresourcespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListControlResourcesInputPaginateTypeDef]
    ) -> AioPageIterator[ListControlResourcesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListControlResources.html#Assurance.Paginator.ListControlResources.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listcontrolresourcespaginator)
        """


if TYPE_CHECKING:
    _ListControlsPaginatorBase = AioPaginator[ListControlsOutputTypeDef]
else:
    _ListControlsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListControlsPaginator(_ListControlsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListControls.html#Assurance.Paginator.ListControls)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listcontrolspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListControlsInputPaginateTypeDef]
    ) -> AioPageIterator[ListControlsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListControls.html#Assurance.Paginator.ListControls.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listcontrolspaginator)
        """


if TYPE_CHECKING:
    _ListDiscoveredResourcesPaginatorBase = AioPaginator[ListDiscoveredResourcesOutputTypeDef]
else:
    _ListDiscoveredResourcesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListDiscoveredResourcesPaginator(_ListDiscoveredResourcesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListDiscoveredResources.html#Assurance.Paginator.ListDiscoveredResources)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listdiscoveredresourcespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDiscoveredResourcesInputPaginateTypeDef]
    ) -> AioPageIterator[ListDiscoveredResourcesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListDiscoveredResources.html#Assurance.Paginator.ListDiscoveredResources.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listdiscoveredresourcespaginator)
        """


if TYPE_CHECKING:
    _ListEnabledFrameworksPaginatorBase = AioPaginator[ListEnabledFrameworksOutputTypeDef]
else:
    _ListEnabledFrameworksPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListEnabledFrameworksPaginator(_ListEnabledFrameworksPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListEnabledFrameworks.html#Assurance.Paginator.ListEnabledFrameworks)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listenabledframeworkspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEnabledFrameworksInputPaginateTypeDef]
    ) -> AioPageIterator[ListEnabledFrameworksOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListEnabledFrameworks.html#Assurance.Paginator.ListEnabledFrameworks.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listenabledframeworkspaginator)
        """


if TYPE_CHECKING:
    _ListEnvironmentConnectionsPaginatorBase = AioPaginator[ListEnvironmentConnectionsOutputTypeDef]
else:
    _ListEnvironmentConnectionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListEnvironmentConnectionsPaginator(_ListEnvironmentConnectionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListEnvironmentConnections.html#Assurance.Paginator.ListEnvironmentConnections)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listenvironmentconnectionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEnvironmentConnectionsInputPaginateTypeDef]
    ) -> AioPageIterator[ListEnvironmentConnectionsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListEnvironmentConnections.html#Assurance.Paginator.ListEnvironmentConnections.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listenvironmentconnectionspaginator)
        """


if TYPE_CHECKING:
    _ListEnvironmentsPaginatorBase = AioPaginator[ListEnvironmentsOutputTypeDef]
else:
    _ListEnvironmentsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListEnvironmentsPaginator(_ListEnvironmentsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListEnvironments.html#Assurance.Paginator.ListEnvironments)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listenvironmentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEnvironmentsInputPaginateTypeDef]
    ) -> AioPageIterator[ListEnvironmentsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListEnvironments.html#Assurance.Paginator.ListEnvironments.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listenvironmentspaginator)
        """


if TYPE_CHECKING:
    _ListEvidenceAnnotationsPaginatorBase = AioPaginator[ListEvidenceAnnotationsOutputTypeDef]
else:
    _ListEvidenceAnnotationsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListEvidenceAnnotationsPaginator(_ListEvidenceAnnotationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListEvidenceAnnotations.html#Assurance.Paginator.ListEvidenceAnnotations)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listevidenceannotationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEvidenceAnnotationsInputPaginateTypeDef]
    ) -> AioPageIterator[ListEvidenceAnnotationsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListEvidenceAnnotations.html#Assurance.Paginator.ListEvidenceAnnotations.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listevidenceannotationspaginator)
        """


if TYPE_CHECKING:
    _ListEvidencePaginatorBase = AioPaginator[ListEvidenceOutputTypeDef]
else:
    _ListEvidencePaginatorBase = AioPaginator  # type: ignore[assignment]


class ListEvidencePaginator(_ListEvidencePaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListEvidence.html#Assurance.Paginator.ListEvidence)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listevidencepaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEvidenceInputPaginateTypeDef]
    ) -> AioPageIterator[ListEvidenceOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListEvidence.html#Assurance.Paginator.ListEvidence.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listevidencepaginator)
        """


if TYPE_CHECKING:
    _ListFrameworksPaginatorBase = AioPaginator[ListFrameworksOutputTypeDef]
else:
    _ListFrameworksPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListFrameworksPaginator(_ListFrameworksPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListFrameworks.html#Assurance.Paginator.ListFrameworks)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listframeworkspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListFrameworksInputPaginateTypeDef]
    ) -> AioPageIterator[ListFrameworksOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListFrameworks.html#Assurance.Paginator.ListFrameworks.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listframeworkspaginator)
        """


if TYPE_CHECKING:
    _ListInboundInvitationsPaginatorBase = AioPaginator[ListInboundInvitationsOutputTypeDef]
else:
    _ListInboundInvitationsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListInboundInvitationsPaginator(_ListInboundInvitationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListInboundInvitations.html#Assurance.Paginator.ListInboundInvitations)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listinboundinvitationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListInboundInvitationsInputPaginateTypeDef]
    ) -> AioPageIterator[ListInboundInvitationsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListInboundInvitations.html#Assurance.Paginator.ListInboundInvitations.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listinboundinvitationspaginator)
        """


if TYPE_CHECKING:
    _ListOutboundInvitationsPaginatorBase = AioPaginator[ListOutboundInvitationsOutputTypeDef]
else:
    _ListOutboundInvitationsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListOutboundInvitationsPaginator(_ListOutboundInvitationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListOutboundInvitations.html#Assurance.Paginator.ListOutboundInvitations)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listoutboundinvitationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListOutboundInvitationsInputPaginateTypeDef]
    ) -> AioPageIterator[ListOutboundInvitationsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListOutboundInvitations.html#Assurance.Paginator.ListOutboundInvitations.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listoutboundinvitationspaginator)
        """


if TYPE_CHECKING:
    _ListPermissionSetAssignmentsPaginatorBase = AioPaginator[
        ListPermissionSetAssignmentsOutputTypeDef
    ]
else:
    _ListPermissionSetAssignmentsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListPermissionSetAssignmentsPaginator(_ListPermissionSetAssignmentsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListPermissionSetAssignments.html#Assurance.Paginator.ListPermissionSetAssignments)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listpermissionsetassignmentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPermissionSetAssignmentsInputPaginateTypeDef]
    ) -> AioPageIterator[ListPermissionSetAssignmentsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListPermissionSetAssignments.html#Assurance.Paginator.ListPermissionSetAssignments.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listpermissionsetassignmentspaginator)
        """


if TYPE_CHECKING:
    _ListPermissionSetsPaginatorBase = AioPaginator[ListPermissionSetsOutputTypeDef]
else:
    _ListPermissionSetsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListPermissionSetsPaginator(_ListPermissionSetsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListPermissionSets.html#Assurance.Paginator.ListPermissionSets)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listpermissionsetspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPermissionSetsInputPaginateTypeDef]
    ) -> AioPageIterator[ListPermissionSetsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListPermissionSets.html#Assurance.Paginator.ListPermissionSets.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listpermissionsetspaginator)
        """


if TYPE_CHECKING:
    _ListProjectsPaginatorBase = AioPaginator[ListProjectsOutputTypeDef]
else:
    _ListProjectsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListProjectsPaginator(_ListProjectsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListProjects.html#Assurance.Paginator.ListProjects)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listprojectspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListProjectsInputPaginateTypeDef]
    ) -> AioPageIterator[ListProjectsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListProjects.html#Assurance.Paginator.ListProjects.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listprojectspaginator)
        """


if TYPE_CHECKING:
    _ListTaskHistoryPaginatorBase = AioPaginator[ListTaskHistoryOutputTypeDef]
else:
    _ListTaskHistoryPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListTaskHistoryPaginator(_ListTaskHistoryPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListTaskHistory.html#Assurance.Paginator.ListTaskHistory)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listtaskhistorypaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListTaskHistoryInputPaginateTypeDef]
    ) -> AioPageIterator[ListTaskHistoryOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListTaskHistory.html#Assurance.Paginator.ListTaskHistory.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listtaskhistorypaginator)
        """


if TYPE_CHECKING:
    _ListTasksPaginatorBase = AioPaginator[ListTasksOutputTypeDef]
else:
    _ListTasksPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListTasksPaginator(_ListTasksPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListTasks.html#Assurance.Paginator.ListTasks)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listtaskspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListTasksInputPaginateTypeDef]
    ) -> AioPageIterator[ListTasksOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListTasks.html#Assurance.Paginator.ListTasks.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/paginators/#listtaskspaginator)
        """
