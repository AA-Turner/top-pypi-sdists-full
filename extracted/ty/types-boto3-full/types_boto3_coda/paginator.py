"""
Type annotations for coda service client paginators.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session

    from types_boto3_coda.client import CODAClient
    from types_boto3_coda.paginator import (
        ListAccessGroupsPaginator,
        ListCapabilitiesPaginator,
        ListCapabilityGrantsPaginator,
        ListDelegationsPaginator,
        ListLinkedAccountsPaginator,
        ListPackagesPaginator,
    )

    session = Session()
    client: CODAClient = session.client("coda")

    list_access_groups_paginator: ListAccessGroupsPaginator = client.get_paginator("list_access_groups")
    list_capabilities_paginator: ListCapabilitiesPaginator = client.get_paginator("list_capabilities")
    list_capability_grants_paginator: ListCapabilityGrantsPaginator = client.get_paginator("list_capability_grants")
    list_delegations_paginator: ListDelegationsPaginator = client.get_paginator("list_delegations")
    list_linked_accounts_paginator: ListLinkedAccountsPaginator = client.get_paginator("list_linked_accounts")
    list_packages_paginator: ListPackagesPaginator = client.get_paginator("list_packages")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from botocore.paginate import PageIterator, Paginator

from .type_defs import (
    ListAccessGroupsInputPaginateTypeDef,
    ListAccessGroupsOutputTypeDef,
    ListCapabilitiesInputPaginateTypeDef,
    ListCapabilitiesOutputTypeDef,
    ListCapabilityGrantsInputPaginateTypeDef,
    ListCapabilityGrantsOutputTypeDef,
    ListDelegationsInputPaginateTypeDef,
    ListDelegationsOutputTypeDef,
    ListLinkedAccountsInputPaginateTypeDef,
    ListLinkedAccountsOutputTypeDef,
    ListPackagesInputPaginateTypeDef,
    ListPackagesOutputTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "ListAccessGroupsPaginator",
    "ListCapabilitiesPaginator",
    "ListCapabilityGrantsPaginator",
    "ListDelegationsPaginator",
    "ListLinkedAccountsPaginator",
    "ListPackagesPaginator",
)


if TYPE_CHECKING:
    _ListAccessGroupsPaginatorBase = Paginator[ListAccessGroupsOutputTypeDef]
else:
    _ListAccessGroupsPaginatorBase = Paginator  # type: ignore[assignment]


class ListAccessGroupsPaginator(_ListAccessGroupsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/paginator/ListAccessGroups.html#CODA.Paginator.ListAccessGroups)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/paginators/#listaccessgroupspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAccessGroupsInputPaginateTypeDef]
    ) -> PageIterator[ListAccessGroupsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/paginator/ListAccessGroups.html#CODA.Paginator.ListAccessGroups.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/paginators/#listaccessgroupspaginator)
        """


if TYPE_CHECKING:
    _ListCapabilitiesPaginatorBase = Paginator[ListCapabilitiesOutputTypeDef]
else:
    _ListCapabilitiesPaginatorBase = Paginator  # type: ignore[assignment]


class ListCapabilitiesPaginator(_ListCapabilitiesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/paginator/ListCapabilities.html#CODA.Paginator.ListCapabilities)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/paginators/#listcapabilitiespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCapabilitiesInputPaginateTypeDef]
    ) -> PageIterator[ListCapabilitiesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/paginator/ListCapabilities.html#CODA.Paginator.ListCapabilities.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/paginators/#listcapabilitiespaginator)
        """


if TYPE_CHECKING:
    _ListCapabilityGrantsPaginatorBase = Paginator[ListCapabilityGrantsOutputTypeDef]
else:
    _ListCapabilityGrantsPaginatorBase = Paginator  # type: ignore[assignment]


class ListCapabilityGrantsPaginator(_ListCapabilityGrantsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/paginator/ListCapabilityGrants.html#CODA.Paginator.ListCapabilityGrants)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/paginators/#listcapabilitygrantspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCapabilityGrantsInputPaginateTypeDef]
    ) -> PageIterator[ListCapabilityGrantsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/paginator/ListCapabilityGrants.html#CODA.Paginator.ListCapabilityGrants.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/paginators/#listcapabilitygrantspaginator)
        """


if TYPE_CHECKING:
    _ListDelegationsPaginatorBase = Paginator[ListDelegationsOutputTypeDef]
else:
    _ListDelegationsPaginatorBase = Paginator  # type: ignore[assignment]


class ListDelegationsPaginator(_ListDelegationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/paginator/ListDelegations.html#CODA.Paginator.ListDelegations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/paginators/#listdelegationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDelegationsInputPaginateTypeDef]
    ) -> PageIterator[ListDelegationsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/paginator/ListDelegations.html#CODA.Paginator.ListDelegations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/paginators/#listdelegationspaginator)
        """


if TYPE_CHECKING:
    _ListLinkedAccountsPaginatorBase = Paginator[ListLinkedAccountsOutputTypeDef]
else:
    _ListLinkedAccountsPaginatorBase = Paginator  # type: ignore[assignment]


class ListLinkedAccountsPaginator(_ListLinkedAccountsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/paginator/ListLinkedAccounts.html#CODA.Paginator.ListLinkedAccounts)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/paginators/#listlinkedaccountspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListLinkedAccountsInputPaginateTypeDef]
    ) -> PageIterator[ListLinkedAccountsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/paginator/ListLinkedAccounts.html#CODA.Paginator.ListLinkedAccounts.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/paginators/#listlinkedaccountspaginator)
        """


if TYPE_CHECKING:
    _ListPackagesPaginatorBase = Paginator[ListPackagesOutputTypeDef]
else:
    _ListPackagesPaginatorBase = Paginator  # type: ignore[assignment]


class ListPackagesPaginator(_ListPackagesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/paginator/ListPackages.html#CODA.Paginator.ListPackages)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/paginators/#listpackagespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPackagesInputPaginateTypeDef]
    ) -> PageIterator[ListPackagesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/coda/paginator/ListPackages.html#CODA.Paginator.ListPackages.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/paginators/#listpackagespaginator)
        """
