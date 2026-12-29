"""
Type annotations for kiro-admin service client paginators.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session

    from types_boto3_kiro_admin.client import KiroAdminClient
    from types_boto3_kiro_admin.paginator import (
        ListAssignmentsPaginator,
        ListCreditPurchasesPaginator,
        ListGroupsPaginator,
        ListProfilesPaginator,
        ListUsageLimitsPaginator,
        ListUsersPaginator,
    )

    session = Session()
    client: KiroAdminClient = session.client("kiro-admin")

    list_assignments_paginator: ListAssignmentsPaginator = client.get_paginator("list_assignments")
    list_credit_purchases_paginator: ListCreditPurchasesPaginator = client.get_paginator("list_credit_purchases")
    list_groups_paginator: ListGroupsPaginator = client.get_paginator("list_groups")
    list_profiles_paginator: ListProfilesPaginator = client.get_paginator("list_profiles")
    list_usage_limits_paginator: ListUsageLimitsPaginator = client.get_paginator("list_usage_limits")
    list_users_paginator: ListUsersPaginator = client.get_paginator("list_users")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from botocore.paginate import PageIterator, Paginator

from .type_defs import (
    ListAssignmentsRequestPaginateTypeDef,
    ListAssignmentsResponseTypeDef,
    ListCreditPurchasesRequestPaginateTypeDef,
    ListCreditPurchasesResponseTypeDef,
    ListGroupsRequestPaginateTypeDef,
    ListGroupsResponseTypeDef,
    ListProfilesRequestPaginateTypeDef,
    ListProfilesResponseTypeDef,
    ListUsageLimitsRequestPaginateTypeDef,
    ListUsageLimitsResponseTypeDef,
    ListUsersRequestPaginateTypeDef,
    ListUsersResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "ListAssignmentsPaginator",
    "ListCreditPurchasesPaginator",
    "ListGroupsPaginator",
    "ListProfilesPaginator",
    "ListUsageLimitsPaginator",
    "ListUsersPaginator",
)


if TYPE_CHECKING:
    _ListAssignmentsPaginatorBase = Paginator[ListAssignmentsResponseTypeDef]
else:
    _ListAssignmentsPaginatorBase = Paginator  # type: ignore[assignment]


class ListAssignmentsPaginator(_ListAssignmentsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/paginator/ListAssignments.html#KiroAdmin.Paginator.ListAssignments)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/paginators/#listassignmentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAssignmentsRequestPaginateTypeDef]
    ) -> PageIterator[ListAssignmentsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/paginator/ListAssignments.html#KiroAdmin.Paginator.ListAssignments.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/paginators/#listassignmentspaginator)
        """


if TYPE_CHECKING:
    _ListCreditPurchasesPaginatorBase = Paginator[ListCreditPurchasesResponseTypeDef]
else:
    _ListCreditPurchasesPaginatorBase = Paginator  # type: ignore[assignment]


class ListCreditPurchasesPaginator(_ListCreditPurchasesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/paginator/ListCreditPurchases.html#KiroAdmin.Paginator.ListCreditPurchases)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/paginators/#listcreditpurchasespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCreditPurchasesRequestPaginateTypeDef]
    ) -> PageIterator[ListCreditPurchasesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/paginator/ListCreditPurchases.html#KiroAdmin.Paginator.ListCreditPurchases.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/paginators/#listcreditpurchasespaginator)
        """


if TYPE_CHECKING:
    _ListGroupsPaginatorBase = Paginator[ListGroupsResponseTypeDef]
else:
    _ListGroupsPaginatorBase = Paginator  # type: ignore[assignment]


class ListGroupsPaginator(_ListGroupsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/paginator/ListGroups.html#KiroAdmin.Paginator.ListGroups)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/paginators/#listgroupspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListGroupsRequestPaginateTypeDef]
    ) -> PageIterator[ListGroupsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/paginator/ListGroups.html#KiroAdmin.Paginator.ListGroups.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/paginators/#listgroupspaginator)
        """


if TYPE_CHECKING:
    _ListProfilesPaginatorBase = Paginator[ListProfilesResponseTypeDef]
else:
    _ListProfilesPaginatorBase = Paginator  # type: ignore[assignment]


class ListProfilesPaginator(_ListProfilesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/paginator/ListProfiles.html#KiroAdmin.Paginator.ListProfiles)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/paginators/#listprofilespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListProfilesRequestPaginateTypeDef]
    ) -> PageIterator[ListProfilesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/paginator/ListProfiles.html#KiroAdmin.Paginator.ListProfiles.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/paginators/#listprofilespaginator)
        """


if TYPE_CHECKING:
    _ListUsageLimitsPaginatorBase = Paginator[ListUsageLimitsResponseTypeDef]
else:
    _ListUsageLimitsPaginatorBase = Paginator  # type: ignore[assignment]


class ListUsageLimitsPaginator(_ListUsageLimitsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/paginator/ListUsageLimits.html#KiroAdmin.Paginator.ListUsageLimits)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/paginators/#listusagelimitspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListUsageLimitsRequestPaginateTypeDef]
    ) -> PageIterator[ListUsageLimitsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/paginator/ListUsageLimits.html#KiroAdmin.Paginator.ListUsageLimits.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/paginators/#listusagelimitspaginator)
        """


if TYPE_CHECKING:
    _ListUsersPaginatorBase = Paginator[ListUsersResponseTypeDef]
else:
    _ListUsersPaginatorBase = Paginator  # type: ignore[assignment]


class ListUsersPaginator(_ListUsersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/paginator/ListUsers.html#KiroAdmin.Paginator.ListUsers)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/paginators/#listuserspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListUsersRequestPaginateTypeDef]
    ) -> PageIterator[ListUsersResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/paginator/ListUsers.html#KiroAdmin.Paginator.ListUsers.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/paginators/#listuserspaginator)
        """
