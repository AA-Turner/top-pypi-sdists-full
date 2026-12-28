"""
Type annotations for acm service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_acm.client import ACMClient
    from types_aiobotocore_acm.paginator import (
        ListAcmeAccountsPaginator,
        ListAcmeDomainValidationsPaginator,
        ListAcmeEndpointsPaginator,
        ListAcmeExternalAccountBindingsPaginator,
        ListCertificateDomainValidationsPaginator,
        ListCertificatesPaginator,
        ListInventoryFindingsPaginator,
        ListInventoryRelatedResourcesPaginator,
        ListInventoryUsagesPaginator,
        SearchCertificatesPaginator,
        SearchInventoryPaginator,
    )

    session = get_session()
    with session.create_client("acm") as client:
        client: ACMClient

        list_acme_accounts_paginator: ListAcmeAccountsPaginator = client.get_paginator("list_acme_accounts")
        list_acme_domain_validations_paginator: ListAcmeDomainValidationsPaginator = client.get_paginator("list_acme_domain_validations")
        list_acme_endpoints_paginator: ListAcmeEndpointsPaginator = client.get_paginator("list_acme_endpoints")
        list_acme_external_account_bindings_paginator: ListAcmeExternalAccountBindingsPaginator = client.get_paginator("list_acme_external_account_bindings")
        list_certificate_domain_validations_paginator: ListCertificateDomainValidationsPaginator = client.get_paginator("list_certificate_domain_validations")
        list_certificates_paginator: ListCertificatesPaginator = client.get_paginator("list_certificates")
        list_inventory_findings_paginator: ListInventoryFindingsPaginator = client.get_paginator("list_inventory_findings")
        list_inventory_related_resources_paginator: ListInventoryRelatedResourcesPaginator = client.get_paginator("list_inventory_related_resources")
        list_inventory_usages_paginator: ListInventoryUsagesPaginator = client.get_paginator("list_inventory_usages")
        search_certificates_paginator: SearchCertificatesPaginator = client.get_paginator("search_certificates")
        search_inventory_paginator: SearchInventoryPaginator = client.get_paginator("search_inventory")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    ListAcmeAccountsRequestPaginateTypeDef,
    ListAcmeAccountsResponseTypeDef,
    ListAcmeDomainValidationsRequestPaginateTypeDef,
    ListAcmeDomainValidationsResponseTypeDef,
    ListAcmeEndpointsRequestPaginateTypeDef,
    ListAcmeEndpointsResponseTypeDef,
    ListAcmeExternalAccountBindingsRequestPaginateTypeDef,
    ListAcmeExternalAccountBindingsResponseTypeDef,
    ListCertificateDomainValidationsRequestPaginateTypeDef,
    ListCertificateDomainValidationsResponseTypeDef,
    ListCertificatesRequestPaginateTypeDef,
    ListCertificatesResponseTypeDef,
    ListInventoryFindingsInputPaginateTypeDef,
    ListInventoryFindingsOutputTypeDef,
    ListInventoryRelatedResourcesInputPaginateTypeDef,
    ListInventoryRelatedResourcesOutputTypeDef,
    ListInventoryUsagesInputPaginateTypeDef,
    ListInventoryUsagesOutputTypeDef,
    SearchCertificatesRequestPaginateTypeDef,
    SearchCertificatesResponseTypeDef,
    SearchInventoryInputPaginateTypeDef,
    SearchInventoryOutputTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "ListAcmeAccountsPaginator",
    "ListAcmeDomainValidationsPaginator",
    "ListAcmeEndpointsPaginator",
    "ListAcmeExternalAccountBindingsPaginator",
    "ListCertificateDomainValidationsPaginator",
    "ListCertificatesPaginator",
    "ListInventoryFindingsPaginator",
    "ListInventoryRelatedResourcesPaginator",
    "ListInventoryUsagesPaginator",
    "SearchCertificatesPaginator",
    "SearchInventoryPaginator",
)


if TYPE_CHECKING:
    _ListAcmeAccountsPaginatorBase = AioPaginator[ListAcmeAccountsResponseTypeDef]
else:
    _ListAcmeAccountsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAcmeAccountsPaginator(_ListAcmeAccountsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/ListAcmeAccounts.html#ACM.Paginator.ListAcmeAccounts)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#listacmeaccountspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAcmeAccountsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListAcmeAccountsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/ListAcmeAccounts.html#ACM.Paginator.ListAcmeAccounts.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#listacmeaccountspaginator)
        """


if TYPE_CHECKING:
    _ListAcmeDomainValidationsPaginatorBase = AioPaginator[ListAcmeDomainValidationsResponseTypeDef]
else:
    _ListAcmeDomainValidationsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAcmeDomainValidationsPaginator(_ListAcmeDomainValidationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/ListAcmeDomainValidations.html#ACM.Paginator.ListAcmeDomainValidations)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#listacmedomainvalidationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAcmeDomainValidationsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListAcmeDomainValidationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/ListAcmeDomainValidations.html#ACM.Paginator.ListAcmeDomainValidations.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#listacmedomainvalidationspaginator)
        """


if TYPE_CHECKING:
    _ListAcmeEndpointsPaginatorBase = AioPaginator[ListAcmeEndpointsResponseTypeDef]
else:
    _ListAcmeEndpointsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAcmeEndpointsPaginator(_ListAcmeEndpointsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/ListAcmeEndpoints.html#ACM.Paginator.ListAcmeEndpoints)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#listacmeendpointspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAcmeEndpointsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListAcmeEndpointsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/ListAcmeEndpoints.html#ACM.Paginator.ListAcmeEndpoints.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#listacmeendpointspaginator)
        """


if TYPE_CHECKING:
    _ListAcmeExternalAccountBindingsPaginatorBase = AioPaginator[
        ListAcmeExternalAccountBindingsResponseTypeDef
    ]
else:
    _ListAcmeExternalAccountBindingsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAcmeExternalAccountBindingsPaginator(_ListAcmeExternalAccountBindingsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/ListAcmeExternalAccountBindings.html#ACM.Paginator.ListAcmeExternalAccountBindings)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#listacmeexternalaccountbindingspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAcmeExternalAccountBindingsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListAcmeExternalAccountBindingsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/ListAcmeExternalAccountBindings.html#ACM.Paginator.ListAcmeExternalAccountBindings.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#listacmeexternalaccountbindingspaginator)
        """


if TYPE_CHECKING:
    _ListCertificateDomainValidationsPaginatorBase = AioPaginator[
        ListCertificateDomainValidationsResponseTypeDef
    ]
else:
    _ListCertificateDomainValidationsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListCertificateDomainValidationsPaginator(_ListCertificateDomainValidationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/ListCertificateDomainValidations.html#ACM.Paginator.ListCertificateDomainValidations)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#listcertificatedomainvalidationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCertificateDomainValidationsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListCertificateDomainValidationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/ListCertificateDomainValidations.html#ACM.Paginator.ListCertificateDomainValidations.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#listcertificatedomainvalidationspaginator)
        """


if TYPE_CHECKING:
    _ListCertificatesPaginatorBase = AioPaginator[ListCertificatesResponseTypeDef]
else:
    _ListCertificatesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListCertificatesPaginator(_ListCertificatesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/ListCertificates.html#ACM.Paginator.ListCertificates)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#listcertificatespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCertificatesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListCertificatesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/ListCertificates.html#ACM.Paginator.ListCertificates.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#listcertificatespaginator)
        """


if TYPE_CHECKING:
    _ListInventoryFindingsPaginatorBase = AioPaginator[ListInventoryFindingsOutputTypeDef]
else:
    _ListInventoryFindingsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListInventoryFindingsPaginator(_ListInventoryFindingsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/ListInventoryFindings.html#ACM.Paginator.ListInventoryFindings)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#listinventoryfindingspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListInventoryFindingsInputPaginateTypeDef]
    ) -> AioPageIterator[ListInventoryFindingsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/ListInventoryFindings.html#ACM.Paginator.ListInventoryFindings.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#listinventoryfindingspaginator)
        """


if TYPE_CHECKING:
    _ListInventoryRelatedResourcesPaginatorBase = AioPaginator[
        ListInventoryRelatedResourcesOutputTypeDef
    ]
else:
    _ListInventoryRelatedResourcesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListInventoryRelatedResourcesPaginator(_ListInventoryRelatedResourcesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/ListInventoryRelatedResources.html#ACM.Paginator.ListInventoryRelatedResources)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#listinventoryrelatedresourcespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListInventoryRelatedResourcesInputPaginateTypeDef]
    ) -> AioPageIterator[ListInventoryRelatedResourcesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/ListInventoryRelatedResources.html#ACM.Paginator.ListInventoryRelatedResources.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#listinventoryrelatedresourcespaginator)
        """


if TYPE_CHECKING:
    _ListInventoryUsagesPaginatorBase = AioPaginator[ListInventoryUsagesOutputTypeDef]
else:
    _ListInventoryUsagesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListInventoryUsagesPaginator(_ListInventoryUsagesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/ListInventoryUsages.html#ACM.Paginator.ListInventoryUsages)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#listinventoryusagespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListInventoryUsagesInputPaginateTypeDef]
    ) -> AioPageIterator[ListInventoryUsagesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/ListInventoryUsages.html#ACM.Paginator.ListInventoryUsages.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#listinventoryusagespaginator)
        """


if TYPE_CHECKING:
    _SearchCertificatesPaginatorBase = AioPaginator[SearchCertificatesResponseTypeDef]
else:
    _SearchCertificatesPaginatorBase = AioPaginator  # type: ignore[assignment]


class SearchCertificatesPaginator(_SearchCertificatesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/SearchCertificates.html#ACM.Paginator.SearchCertificates)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#searchcertificatespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[SearchCertificatesRequestPaginateTypeDef]
    ) -> AioPageIterator[SearchCertificatesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/SearchCertificates.html#ACM.Paginator.SearchCertificates.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#searchcertificatespaginator)
        """


if TYPE_CHECKING:
    _SearchInventoryPaginatorBase = AioPaginator[SearchInventoryOutputTypeDef]
else:
    _SearchInventoryPaginatorBase = AioPaginator  # type: ignore[assignment]


class SearchInventoryPaginator(_SearchInventoryPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/SearchInventory.html#ACM.Paginator.SearchInventory)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#searchinventorypaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[SearchInventoryInputPaginateTypeDef]
    ) -> AioPageIterator[SearchInventoryOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm/paginator/SearchInventory.html#ACM.Paginator.SearchInventory.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm/paginators/#searchinventorypaginator)
        """
