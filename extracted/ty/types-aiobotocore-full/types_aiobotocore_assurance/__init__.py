"""
Main interface for assurance service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_assurance/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_assurance import (
        AssuranceClient,
        Client,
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
    async with session.create_client("assurance") as client:
        client: AssuranceClient
        ...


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

from .client import AssuranceClient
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

Client = AssuranceClient


__all__ = (
    "AssuranceClient",
    "Client",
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
