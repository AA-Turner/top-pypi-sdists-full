"""
Type annotations for assurance service client paginators.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session

    from types_boto3_assurance.client import AssuranceClient
    from types_boto3_assurance.paginator import (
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

    session = Session()
    client: AssuranceClient = session.client("assurance")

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

from botocore.paginate import PageIterator, Paginator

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
    _GetChatMessagesPaginatorBase = Paginator[GetChatMessagesOutputTypeDef]
else:
    _GetChatMessagesPaginatorBase = Paginator  # type: ignore[assignment]


class GetChatMessagesPaginator(_GetChatMessagesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/GetChatMessages.html#Assurance.Paginator.GetChatMessages)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#getchatmessagespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetChatMessagesInputPaginateTypeDef]
    ) -> PageIterator[GetChatMessagesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/GetChatMessages.html#Assurance.Paginator.GetChatMessages.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#getchatmessagespaginator)
        """


if TYPE_CHECKING:
    _GetResourceActivitiesQueryResultsPaginatorBase = Paginator[
        GetResourceActivitiesQueryResultsOutputTypeDef
    ]
else:
    _GetResourceActivitiesQueryResultsPaginatorBase = Paginator  # type: ignore[assignment]


class GetResourceActivitiesQueryResultsPaginator(_GetResourceActivitiesQueryResultsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/GetResourceActivitiesQueryResults.html#Assurance.Paginator.GetResourceActivitiesQueryResults)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#getresourceactivitiesqueryresultspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetResourceActivitiesQueryResultsInputPaginateTypeDef]
    ) -> PageIterator[GetResourceActivitiesQueryResultsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/GetResourceActivitiesQueryResults.html#Assurance.Paginator.GetResourceActivitiesQueryResults.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#getresourceactivitiesqueryresultspaginator)
        """


if TYPE_CHECKING:
    _ListAssessmentAnnotationsPaginatorBase = Paginator[ListAssessmentAnnotationsOutputTypeDef]
else:
    _ListAssessmentAnnotationsPaginatorBase = Paginator  # type: ignore[assignment]


class ListAssessmentAnnotationsPaginator(_ListAssessmentAnnotationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListAssessmentAnnotations.html#Assurance.Paginator.ListAssessmentAnnotations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listassessmentannotationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAssessmentAnnotationsInputPaginateTypeDef]
    ) -> PageIterator[ListAssessmentAnnotationsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListAssessmentAnnotations.html#Assurance.Paginator.ListAssessmentAnnotations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listassessmentannotationspaginator)
        """


if TYPE_CHECKING:
    _ListAssessmentJournalRecordsPaginatorBase = Paginator[
        ListAssessmentJournalRecordsOutputTypeDef
    ]
else:
    _ListAssessmentJournalRecordsPaginatorBase = Paginator  # type: ignore[assignment]


class ListAssessmentJournalRecordsPaginator(_ListAssessmentJournalRecordsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListAssessmentJournalRecords.html#Assurance.Paginator.ListAssessmentJournalRecords)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listassessmentjournalrecordspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAssessmentJournalRecordsInputPaginateTypeDef]
    ) -> PageIterator[ListAssessmentJournalRecordsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListAssessmentJournalRecords.html#Assurance.Paginator.ListAssessmentJournalRecords.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listassessmentjournalrecordspaginator)
        """


if TYPE_CHECKING:
    _ListAssessmentOutcomesPaginatorBase = Paginator[ListAssessmentOutcomesOutputTypeDef]
else:
    _ListAssessmentOutcomesPaginatorBase = Paginator  # type: ignore[assignment]


class ListAssessmentOutcomesPaginator(_ListAssessmentOutcomesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListAssessmentOutcomes.html#Assurance.Paginator.ListAssessmentOutcomes)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listassessmentoutcomespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAssessmentOutcomesInputPaginateTypeDef]
    ) -> PageIterator[ListAssessmentOutcomesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListAssessmentOutcomes.html#Assurance.Paginator.ListAssessmentOutcomes.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listassessmentoutcomespaginator)
        """


if TYPE_CHECKING:
    _ListAssessmentsPaginatorBase = Paginator[ListAssessmentsOutputTypeDef]
else:
    _ListAssessmentsPaginatorBase = Paginator  # type: ignore[assignment]


class ListAssessmentsPaginator(_ListAssessmentsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListAssessments.html#Assurance.Paginator.ListAssessments)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listassessmentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAssessmentsInputPaginateTypeDef]
    ) -> PageIterator[ListAssessmentsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListAssessments.html#Assurance.Paginator.ListAssessments.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listassessmentspaginator)
        """


if TYPE_CHECKING:
    _ListChatSessionsPaginatorBase = Paginator[ListChatSessionsOutputTypeDef]
else:
    _ListChatSessionsPaginatorBase = Paginator  # type: ignore[assignment]


class ListChatSessionsPaginator(_ListChatSessionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListChatSessions.html#Assurance.Paginator.ListChatSessions)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listchatsessionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListChatSessionsInputPaginateTypeDef]
    ) -> PageIterator[ListChatSessionsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListChatSessions.html#Assurance.Paginator.ListChatSessions.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listchatsessionspaginator)
        """


if TYPE_CHECKING:
    _ListCommentsPaginatorBase = Paginator[ListCommentsOutputTypeDef]
else:
    _ListCommentsPaginatorBase = Paginator  # type: ignore[assignment]


class ListCommentsPaginator(_ListCommentsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListComments.html#Assurance.Paginator.ListComments)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listcommentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCommentsInputPaginateTypeDef]
    ) -> PageIterator[ListCommentsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListComments.html#Assurance.Paginator.ListComments.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listcommentspaginator)
        """


if TYPE_CHECKING:
    _ListConnectionItemsPaginatorBase = Paginator[ListConnectionItemsOutputTypeDef]
else:
    _ListConnectionItemsPaginatorBase = Paginator  # type: ignore[assignment]


class ListConnectionItemsPaginator(_ListConnectionItemsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListConnectionItems.html#Assurance.Paginator.ListConnectionItems)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listconnectionitemspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListConnectionItemsInputPaginateTypeDef]
    ) -> PageIterator[ListConnectionItemsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListConnectionItems.html#Assurance.Paginator.ListConnectionItems.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listconnectionitemspaginator)
        """


if TYPE_CHECKING:
    _ListControlGroupsPaginatorBase = Paginator[ListControlGroupsOutputTypeDef]
else:
    _ListControlGroupsPaginatorBase = Paginator  # type: ignore[assignment]


class ListControlGroupsPaginator(_ListControlGroupsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListControlGroups.html#Assurance.Paginator.ListControlGroups)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listcontrolgroupspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListControlGroupsInputPaginateTypeDef]
    ) -> PageIterator[ListControlGroupsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListControlGroups.html#Assurance.Paginator.ListControlGroups.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listcontrolgroupspaginator)
        """


if TYPE_CHECKING:
    _ListControlResourcesPaginatorBase = Paginator[ListControlResourcesOutputTypeDef]
else:
    _ListControlResourcesPaginatorBase = Paginator  # type: ignore[assignment]


class ListControlResourcesPaginator(_ListControlResourcesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListControlResources.html#Assurance.Paginator.ListControlResources)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listcontrolresourcespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListControlResourcesInputPaginateTypeDef]
    ) -> PageIterator[ListControlResourcesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListControlResources.html#Assurance.Paginator.ListControlResources.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listcontrolresourcespaginator)
        """


if TYPE_CHECKING:
    _ListControlsPaginatorBase = Paginator[ListControlsOutputTypeDef]
else:
    _ListControlsPaginatorBase = Paginator  # type: ignore[assignment]


class ListControlsPaginator(_ListControlsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListControls.html#Assurance.Paginator.ListControls)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listcontrolspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListControlsInputPaginateTypeDef]
    ) -> PageIterator[ListControlsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListControls.html#Assurance.Paginator.ListControls.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listcontrolspaginator)
        """


if TYPE_CHECKING:
    _ListDiscoveredResourcesPaginatorBase = Paginator[ListDiscoveredResourcesOutputTypeDef]
else:
    _ListDiscoveredResourcesPaginatorBase = Paginator  # type: ignore[assignment]


class ListDiscoveredResourcesPaginator(_ListDiscoveredResourcesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListDiscoveredResources.html#Assurance.Paginator.ListDiscoveredResources)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listdiscoveredresourcespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDiscoveredResourcesInputPaginateTypeDef]
    ) -> PageIterator[ListDiscoveredResourcesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListDiscoveredResources.html#Assurance.Paginator.ListDiscoveredResources.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listdiscoveredresourcespaginator)
        """


if TYPE_CHECKING:
    _ListEnabledFrameworksPaginatorBase = Paginator[ListEnabledFrameworksOutputTypeDef]
else:
    _ListEnabledFrameworksPaginatorBase = Paginator  # type: ignore[assignment]


class ListEnabledFrameworksPaginator(_ListEnabledFrameworksPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListEnabledFrameworks.html#Assurance.Paginator.ListEnabledFrameworks)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listenabledframeworkspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEnabledFrameworksInputPaginateTypeDef]
    ) -> PageIterator[ListEnabledFrameworksOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListEnabledFrameworks.html#Assurance.Paginator.ListEnabledFrameworks.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listenabledframeworkspaginator)
        """


if TYPE_CHECKING:
    _ListEnvironmentConnectionsPaginatorBase = Paginator[ListEnvironmentConnectionsOutputTypeDef]
else:
    _ListEnvironmentConnectionsPaginatorBase = Paginator  # type: ignore[assignment]


class ListEnvironmentConnectionsPaginator(_ListEnvironmentConnectionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListEnvironmentConnections.html#Assurance.Paginator.ListEnvironmentConnections)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listenvironmentconnectionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEnvironmentConnectionsInputPaginateTypeDef]
    ) -> PageIterator[ListEnvironmentConnectionsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListEnvironmentConnections.html#Assurance.Paginator.ListEnvironmentConnections.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listenvironmentconnectionspaginator)
        """


if TYPE_CHECKING:
    _ListEnvironmentsPaginatorBase = Paginator[ListEnvironmentsOutputTypeDef]
else:
    _ListEnvironmentsPaginatorBase = Paginator  # type: ignore[assignment]


class ListEnvironmentsPaginator(_ListEnvironmentsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListEnvironments.html#Assurance.Paginator.ListEnvironments)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listenvironmentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEnvironmentsInputPaginateTypeDef]
    ) -> PageIterator[ListEnvironmentsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListEnvironments.html#Assurance.Paginator.ListEnvironments.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listenvironmentspaginator)
        """


if TYPE_CHECKING:
    _ListEvidenceAnnotationsPaginatorBase = Paginator[ListEvidenceAnnotationsOutputTypeDef]
else:
    _ListEvidenceAnnotationsPaginatorBase = Paginator  # type: ignore[assignment]


class ListEvidenceAnnotationsPaginator(_ListEvidenceAnnotationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListEvidenceAnnotations.html#Assurance.Paginator.ListEvidenceAnnotations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listevidenceannotationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEvidenceAnnotationsInputPaginateTypeDef]
    ) -> PageIterator[ListEvidenceAnnotationsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListEvidenceAnnotations.html#Assurance.Paginator.ListEvidenceAnnotations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listevidenceannotationspaginator)
        """


if TYPE_CHECKING:
    _ListEvidencePaginatorBase = Paginator[ListEvidenceOutputTypeDef]
else:
    _ListEvidencePaginatorBase = Paginator  # type: ignore[assignment]


class ListEvidencePaginator(_ListEvidencePaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListEvidence.html#Assurance.Paginator.ListEvidence)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listevidencepaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEvidenceInputPaginateTypeDef]
    ) -> PageIterator[ListEvidenceOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListEvidence.html#Assurance.Paginator.ListEvidence.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listevidencepaginator)
        """


if TYPE_CHECKING:
    _ListFrameworksPaginatorBase = Paginator[ListFrameworksOutputTypeDef]
else:
    _ListFrameworksPaginatorBase = Paginator  # type: ignore[assignment]


class ListFrameworksPaginator(_ListFrameworksPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListFrameworks.html#Assurance.Paginator.ListFrameworks)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listframeworkspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListFrameworksInputPaginateTypeDef]
    ) -> PageIterator[ListFrameworksOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListFrameworks.html#Assurance.Paginator.ListFrameworks.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listframeworkspaginator)
        """


if TYPE_CHECKING:
    _ListInboundInvitationsPaginatorBase = Paginator[ListInboundInvitationsOutputTypeDef]
else:
    _ListInboundInvitationsPaginatorBase = Paginator  # type: ignore[assignment]


class ListInboundInvitationsPaginator(_ListInboundInvitationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListInboundInvitations.html#Assurance.Paginator.ListInboundInvitations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listinboundinvitationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListInboundInvitationsInputPaginateTypeDef]
    ) -> PageIterator[ListInboundInvitationsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListInboundInvitations.html#Assurance.Paginator.ListInboundInvitations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listinboundinvitationspaginator)
        """


if TYPE_CHECKING:
    _ListOutboundInvitationsPaginatorBase = Paginator[ListOutboundInvitationsOutputTypeDef]
else:
    _ListOutboundInvitationsPaginatorBase = Paginator  # type: ignore[assignment]


class ListOutboundInvitationsPaginator(_ListOutboundInvitationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListOutboundInvitations.html#Assurance.Paginator.ListOutboundInvitations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listoutboundinvitationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListOutboundInvitationsInputPaginateTypeDef]
    ) -> PageIterator[ListOutboundInvitationsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListOutboundInvitations.html#Assurance.Paginator.ListOutboundInvitations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listoutboundinvitationspaginator)
        """


if TYPE_CHECKING:
    _ListPermissionSetAssignmentsPaginatorBase = Paginator[
        ListPermissionSetAssignmentsOutputTypeDef
    ]
else:
    _ListPermissionSetAssignmentsPaginatorBase = Paginator  # type: ignore[assignment]


class ListPermissionSetAssignmentsPaginator(_ListPermissionSetAssignmentsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListPermissionSetAssignments.html#Assurance.Paginator.ListPermissionSetAssignments)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listpermissionsetassignmentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPermissionSetAssignmentsInputPaginateTypeDef]
    ) -> PageIterator[ListPermissionSetAssignmentsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListPermissionSetAssignments.html#Assurance.Paginator.ListPermissionSetAssignments.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listpermissionsetassignmentspaginator)
        """


if TYPE_CHECKING:
    _ListPermissionSetsPaginatorBase = Paginator[ListPermissionSetsOutputTypeDef]
else:
    _ListPermissionSetsPaginatorBase = Paginator  # type: ignore[assignment]


class ListPermissionSetsPaginator(_ListPermissionSetsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListPermissionSets.html#Assurance.Paginator.ListPermissionSets)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listpermissionsetspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPermissionSetsInputPaginateTypeDef]
    ) -> PageIterator[ListPermissionSetsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListPermissionSets.html#Assurance.Paginator.ListPermissionSets.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listpermissionsetspaginator)
        """


if TYPE_CHECKING:
    _ListProjectsPaginatorBase = Paginator[ListProjectsOutputTypeDef]
else:
    _ListProjectsPaginatorBase = Paginator  # type: ignore[assignment]


class ListProjectsPaginator(_ListProjectsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListProjects.html#Assurance.Paginator.ListProjects)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listprojectspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListProjectsInputPaginateTypeDef]
    ) -> PageIterator[ListProjectsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListProjects.html#Assurance.Paginator.ListProjects.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listprojectspaginator)
        """


if TYPE_CHECKING:
    _ListTaskHistoryPaginatorBase = Paginator[ListTaskHistoryOutputTypeDef]
else:
    _ListTaskHistoryPaginatorBase = Paginator  # type: ignore[assignment]


class ListTaskHistoryPaginator(_ListTaskHistoryPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListTaskHistory.html#Assurance.Paginator.ListTaskHistory)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listtaskhistorypaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListTaskHistoryInputPaginateTypeDef]
    ) -> PageIterator[ListTaskHistoryOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListTaskHistory.html#Assurance.Paginator.ListTaskHistory.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listtaskhistorypaginator)
        """


if TYPE_CHECKING:
    _ListTasksPaginatorBase = Paginator[ListTasksOutputTypeDef]
else:
    _ListTasksPaginatorBase = Paginator  # type: ignore[assignment]


class ListTasksPaginator(_ListTasksPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListTasks.html#Assurance.Paginator.ListTasks)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listtaskspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListTasksInputPaginateTypeDef]
    ) -> PageIterator[ListTasksOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/assurance/paginator/ListTasks.html#Assurance.Paginator.ListTasks.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_assurance/paginators/#listtaskspaginator)
        """
