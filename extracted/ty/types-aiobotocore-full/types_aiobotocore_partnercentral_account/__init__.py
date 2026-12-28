"""
Main interface for partnercentral-account service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_account/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_partnercentral_account import (
        Client,
        ListBusinessPlanAssociationsPaginator,
        ListBusinessPlanAttachmentImportTasksPaginator,
        ListBusinessPlanAttachmentsPaginator,
        ListBusinessPlanHistoryPaginator,
        ListBusinessPlanItemsPaginator,
        ListBusinessPlanSubmissionTasksPaginator,
        ListBusinessPlansPaginator,
        ListConnectionInvitationsPaginator,
        ListConnectionsPaginator,
        ListPartnersPaginator,
        PartnerCentralAccountAPIClient,
    )

    session = get_session()
    async with session.create_client("partnercentral-account") as client:
        client: PartnerCentralAccountAPIClient
        ...


    list_business_plan_associations_paginator: ListBusinessPlanAssociationsPaginator = client.get_paginator("list_business_plan_associations")
    list_business_plan_attachment_import_tasks_paginator: ListBusinessPlanAttachmentImportTasksPaginator = client.get_paginator("list_business_plan_attachment_import_tasks")
    list_business_plan_attachments_paginator: ListBusinessPlanAttachmentsPaginator = client.get_paginator("list_business_plan_attachments")
    list_business_plan_history_paginator: ListBusinessPlanHistoryPaginator = client.get_paginator("list_business_plan_history")
    list_business_plan_items_paginator: ListBusinessPlanItemsPaginator = client.get_paginator("list_business_plan_items")
    list_business_plan_submission_tasks_paginator: ListBusinessPlanSubmissionTasksPaginator = client.get_paginator("list_business_plan_submission_tasks")
    list_business_plans_paginator: ListBusinessPlansPaginator = client.get_paginator("list_business_plans")
    list_connection_invitations_paginator: ListConnectionInvitationsPaginator = client.get_paginator("list_connection_invitations")
    list_connections_paginator: ListConnectionsPaginator = client.get_paginator("list_connections")
    list_partners_paginator: ListPartnersPaginator = client.get_paginator("list_partners")
    ```
"""

from .client import PartnerCentralAccountAPIClient
from .paginator import (
    ListBusinessPlanAssociationsPaginator,
    ListBusinessPlanAttachmentImportTasksPaginator,
    ListBusinessPlanAttachmentsPaginator,
    ListBusinessPlanHistoryPaginator,
    ListBusinessPlanItemsPaginator,
    ListBusinessPlansPaginator,
    ListBusinessPlanSubmissionTasksPaginator,
    ListConnectionInvitationsPaginator,
    ListConnectionsPaginator,
    ListPartnersPaginator,
)

Client = PartnerCentralAccountAPIClient


__all__ = (
    "Client",
    "ListBusinessPlanAssociationsPaginator",
    "ListBusinessPlanAttachmentImportTasksPaginator",
    "ListBusinessPlanAttachmentsPaginator",
    "ListBusinessPlanHistoryPaginator",
    "ListBusinessPlanItemsPaginator",
    "ListBusinessPlanSubmissionTasksPaginator",
    "ListBusinessPlansPaginator",
    "ListConnectionInvitationsPaginator",
    "ListConnectionsPaginator",
    "ListPartnersPaginator",
    "PartnerCentralAccountAPIClient",
)
