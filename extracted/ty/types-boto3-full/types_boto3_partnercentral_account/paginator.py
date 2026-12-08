"""
Type annotations for partnercentral-account service client paginators.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_account/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session

    from types_boto3_partnercentral_account.client import PartnerCentralAccountAPIClient
    from types_boto3_partnercentral_account.paginator import (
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
    )

    session = Session()
    client: PartnerCentralAccountAPIClient = session.client("partnercentral-account")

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

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from botocore.paginate import PageIterator, Paginator

from .type_defs import (
    ListBusinessPlanAssociationsRequestPaginateTypeDef,
    ListBusinessPlanAssociationsResponseTypeDef,
    ListBusinessPlanAttachmentImportTasksRequestPaginateTypeDef,
    ListBusinessPlanAttachmentImportTasksResponseTypeDef,
    ListBusinessPlanAttachmentsRequestPaginateTypeDef,
    ListBusinessPlanAttachmentsResponseTypeDef,
    ListBusinessPlanHistoryRequestPaginateTypeDef,
    ListBusinessPlanHistoryResponseTypeDef,
    ListBusinessPlanItemsRequestPaginateTypeDef,
    ListBusinessPlanItemsResponseTypeDef,
    ListBusinessPlansRequestPaginateTypeDef,
    ListBusinessPlansResponseTypeDef,
    ListBusinessPlanSubmissionTasksRequestPaginateTypeDef,
    ListBusinessPlanSubmissionTasksResponseTypeDef,
    ListConnectionInvitationsRequestPaginateTypeDef,
    ListConnectionInvitationsResponseTypeDef,
    ListConnectionsRequestPaginateTypeDef,
    ListConnectionsResponseTypeDef,
    ListPartnersRequestPaginateTypeDef,
    ListPartnersResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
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
)


if TYPE_CHECKING:
    _ListBusinessPlanAssociationsPaginatorBase = Paginator[
        ListBusinessPlanAssociationsResponseTypeDef
    ]
else:
    _ListBusinessPlanAssociationsPaginatorBase = Paginator  # type: ignore[assignment]


class ListBusinessPlanAssociationsPaginator(_ListBusinessPlanAssociationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/paginator/ListBusinessPlanAssociations.html#PartnerCentralAccountAPI.Paginator.ListBusinessPlanAssociations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_account/paginators/#listbusinessplanassociationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListBusinessPlanAssociationsRequestPaginateTypeDef]
    ) -> PageIterator[ListBusinessPlanAssociationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/paginator/ListBusinessPlanAssociations.html#PartnerCentralAccountAPI.Paginator.ListBusinessPlanAssociations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_account/paginators/#listbusinessplanassociationspaginator)
        """


if TYPE_CHECKING:
    _ListBusinessPlanAttachmentImportTasksPaginatorBase = Paginator[
        ListBusinessPlanAttachmentImportTasksResponseTypeDef
    ]
else:
    _ListBusinessPlanAttachmentImportTasksPaginatorBase = Paginator  # type: ignore[assignment]


class ListBusinessPlanAttachmentImportTasksPaginator(
    _ListBusinessPlanAttachmentImportTasksPaginatorBase
):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/paginator/ListBusinessPlanAttachmentImportTasks.html#PartnerCentralAccountAPI.Paginator.ListBusinessPlanAttachmentImportTasks)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_account/paginators/#listbusinessplanattachmentimporttaskspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListBusinessPlanAttachmentImportTasksRequestPaginateTypeDef]
    ) -> PageIterator[ListBusinessPlanAttachmentImportTasksResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/paginator/ListBusinessPlanAttachmentImportTasks.html#PartnerCentralAccountAPI.Paginator.ListBusinessPlanAttachmentImportTasks.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_account/paginators/#listbusinessplanattachmentimporttaskspaginator)
        """


if TYPE_CHECKING:
    _ListBusinessPlanAttachmentsPaginatorBase = Paginator[
        ListBusinessPlanAttachmentsResponseTypeDef
    ]
else:
    _ListBusinessPlanAttachmentsPaginatorBase = Paginator  # type: ignore[assignment]


class ListBusinessPlanAttachmentsPaginator(_ListBusinessPlanAttachmentsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/paginator/ListBusinessPlanAttachments.html#PartnerCentralAccountAPI.Paginator.ListBusinessPlanAttachments)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_account/paginators/#listbusinessplanattachmentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListBusinessPlanAttachmentsRequestPaginateTypeDef]
    ) -> PageIterator[ListBusinessPlanAttachmentsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/paginator/ListBusinessPlanAttachments.html#PartnerCentralAccountAPI.Paginator.ListBusinessPlanAttachments.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_account/paginators/#listbusinessplanattachmentspaginator)
        """


if TYPE_CHECKING:
    _ListBusinessPlanHistoryPaginatorBase = Paginator[ListBusinessPlanHistoryResponseTypeDef]
else:
    _ListBusinessPlanHistoryPaginatorBase = Paginator  # type: ignore[assignment]


class ListBusinessPlanHistoryPaginator(_ListBusinessPlanHistoryPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/paginator/ListBusinessPlanHistory.html#PartnerCentralAccountAPI.Paginator.ListBusinessPlanHistory)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_account/paginators/#listbusinessplanhistorypaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListBusinessPlanHistoryRequestPaginateTypeDef]
    ) -> PageIterator[ListBusinessPlanHistoryResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/paginator/ListBusinessPlanHistory.html#PartnerCentralAccountAPI.Paginator.ListBusinessPlanHistory.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_account/paginators/#listbusinessplanhistorypaginator)
        """


if TYPE_CHECKING:
    _ListBusinessPlanItemsPaginatorBase = Paginator[ListBusinessPlanItemsResponseTypeDef]
else:
    _ListBusinessPlanItemsPaginatorBase = Paginator  # type: ignore[assignment]


class ListBusinessPlanItemsPaginator(_ListBusinessPlanItemsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/paginator/ListBusinessPlanItems.html#PartnerCentralAccountAPI.Paginator.ListBusinessPlanItems)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_account/paginators/#listbusinessplanitemspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListBusinessPlanItemsRequestPaginateTypeDef]
    ) -> PageIterator[ListBusinessPlanItemsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/paginator/ListBusinessPlanItems.html#PartnerCentralAccountAPI.Paginator.ListBusinessPlanItems.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_account/paginators/#listbusinessplanitemspaginator)
        """


if TYPE_CHECKING:
    _ListBusinessPlanSubmissionTasksPaginatorBase = Paginator[
        ListBusinessPlanSubmissionTasksResponseTypeDef
    ]
else:
    _ListBusinessPlanSubmissionTasksPaginatorBase = Paginator  # type: ignore[assignment]


class ListBusinessPlanSubmissionTasksPaginator(_ListBusinessPlanSubmissionTasksPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/paginator/ListBusinessPlanSubmissionTasks.html#PartnerCentralAccountAPI.Paginator.ListBusinessPlanSubmissionTasks)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_account/paginators/#listbusinessplansubmissiontaskspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListBusinessPlanSubmissionTasksRequestPaginateTypeDef]
    ) -> PageIterator[ListBusinessPlanSubmissionTasksResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/paginator/ListBusinessPlanSubmissionTasks.html#PartnerCentralAccountAPI.Paginator.ListBusinessPlanSubmissionTasks.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_account/paginators/#listbusinessplansubmissiontaskspaginator)
        """


if TYPE_CHECKING:
    _ListBusinessPlansPaginatorBase = Paginator[ListBusinessPlansResponseTypeDef]
else:
    _ListBusinessPlansPaginatorBase = Paginator  # type: ignore[assignment]


class ListBusinessPlansPaginator(_ListBusinessPlansPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/paginator/ListBusinessPlans.html#PartnerCentralAccountAPI.Paginator.ListBusinessPlans)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_account/paginators/#listbusinessplanspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListBusinessPlansRequestPaginateTypeDef]
    ) -> PageIterator[ListBusinessPlansResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/paginator/ListBusinessPlans.html#PartnerCentralAccountAPI.Paginator.ListBusinessPlans.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_account/paginators/#listbusinessplanspaginator)
        """


if TYPE_CHECKING:
    _ListConnectionInvitationsPaginatorBase = Paginator[ListConnectionInvitationsResponseTypeDef]
else:
    _ListConnectionInvitationsPaginatorBase = Paginator  # type: ignore[assignment]


class ListConnectionInvitationsPaginator(_ListConnectionInvitationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/paginator/ListConnectionInvitations.html#PartnerCentralAccountAPI.Paginator.ListConnectionInvitations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_account/paginators/#listconnectioninvitationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListConnectionInvitationsRequestPaginateTypeDef]
    ) -> PageIterator[ListConnectionInvitationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/paginator/ListConnectionInvitations.html#PartnerCentralAccountAPI.Paginator.ListConnectionInvitations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_account/paginators/#listconnectioninvitationspaginator)
        """


if TYPE_CHECKING:
    _ListConnectionsPaginatorBase = Paginator[ListConnectionsResponseTypeDef]
else:
    _ListConnectionsPaginatorBase = Paginator  # type: ignore[assignment]


class ListConnectionsPaginator(_ListConnectionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/paginator/ListConnections.html#PartnerCentralAccountAPI.Paginator.ListConnections)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_account/paginators/#listconnectionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListConnectionsRequestPaginateTypeDef]
    ) -> PageIterator[ListConnectionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/paginator/ListConnections.html#PartnerCentralAccountAPI.Paginator.ListConnections.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_account/paginators/#listconnectionspaginator)
        """


if TYPE_CHECKING:
    _ListPartnersPaginatorBase = Paginator[ListPartnersResponseTypeDef]
else:
    _ListPartnersPaginatorBase = Paginator  # type: ignore[assignment]


class ListPartnersPaginator(_ListPartnersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/paginator/ListPartners.html#PartnerCentralAccountAPI.Paginator.ListPartners)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_account/paginators/#listpartnerspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPartnersRequestPaginateTypeDef]
    ) -> PageIterator[ListPartnersResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-account/paginator/ListPartners.html#PartnerCentralAccountAPI.Paginator.ListPartners.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_account/paginators/#listpartnerspaginator)
        """
