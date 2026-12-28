"""
Type annotations for apiportal service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_apiportal/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_apiportal.client import APIPortalClient
    from types_aiobotocore_apiportal.paginator import (
        ListApiInventoryItemsPaginator,
        ListDiscoveryStatusesPaginator,
        ListManagedApiEventsPaginator,
        ListManagedApisPaginator,
        ListPortalsPaginator,
        ListProductApiPagesPaginator,
        ListProductPagesPaginator,
        ListProductsPaginator,
    )

    session = get_session()
    with session.create_client("apiportal") as client:
        client: APIPortalClient

        list_api_inventory_items_paginator: ListApiInventoryItemsPaginator = client.get_paginator("list_api_inventory_items")
        list_discovery_statuses_paginator: ListDiscoveryStatusesPaginator = client.get_paginator("list_discovery_statuses")
        list_managed_api_events_paginator: ListManagedApiEventsPaginator = client.get_paginator("list_managed_api_events")
        list_managed_apis_paginator: ListManagedApisPaginator = client.get_paginator("list_managed_apis")
        list_portals_paginator: ListPortalsPaginator = client.get_paginator("list_portals")
        list_product_api_pages_paginator: ListProductApiPagesPaginator = client.get_paginator("list_product_api_pages")
        list_product_pages_paginator: ListProductPagesPaginator = client.get_paginator("list_product_pages")
        list_products_paginator: ListProductsPaginator = client.get_paginator("list_products")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    ListApiInventoryItemsRequestPaginateTypeDef,
    ListApiInventoryItemsResponseTypeDef,
    ListDiscoveryStatusesRequestPaginateTypeDef,
    ListDiscoveryStatusesResponseTypeDef,
    ListManagedApiEventsRequestPaginateTypeDef,
    ListManagedApiEventsResponseTypeDef,
    ListManagedApisRequestPaginateTypeDef,
    ListManagedApisResponseTypeDef,
    ListPortalsRequestPaginateTypeDef,
    ListPortalsResponseTypeDef,
    ListProductApiPagesRequestPaginateTypeDef,
    ListProductApiPagesResponseTypeDef,
    ListProductPagesRequestPaginateTypeDef,
    ListProductPagesResponseTypeDef,
    ListProductsRequestPaginateTypeDef,
    ListProductsResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "ListApiInventoryItemsPaginator",
    "ListDiscoveryStatusesPaginator",
    "ListManagedApiEventsPaginator",
    "ListManagedApisPaginator",
    "ListPortalsPaginator",
    "ListProductApiPagesPaginator",
    "ListProductPagesPaginator",
    "ListProductsPaginator",
)


if TYPE_CHECKING:
    _ListApiInventoryItemsPaginatorBase = AioPaginator[ListApiInventoryItemsResponseTypeDef]
else:
    _ListApiInventoryItemsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListApiInventoryItemsPaginator(_ListApiInventoryItemsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/apiportal/paginator/ListApiInventoryItems.html#APIPortal.Paginator.ListApiInventoryItems)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_apiportal/paginators/#listapiinventoryitemspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListApiInventoryItemsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListApiInventoryItemsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/apiportal/paginator/ListApiInventoryItems.html#APIPortal.Paginator.ListApiInventoryItems.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_apiportal/paginators/#listapiinventoryitemspaginator)
        """


if TYPE_CHECKING:
    _ListDiscoveryStatusesPaginatorBase = AioPaginator[ListDiscoveryStatusesResponseTypeDef]
else:
    _ListDiscoveryStatusesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListDiscoveryStatusesPaginator(_ListDiscoveryStatusesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/apiportal/paginator/ListDiscoveryStatuses.html#APIPortal.Paginator.ListDiscoveryStatuses)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_apiportal/paginators/#listdiscoverystatusespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDiscoveryStatusesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListDiscoveryStatusesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/apiportal/paginator/ListDiscoveryStatuses.html#APIPortal.Paginator.ListDiscoveryStatuses.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_apiportal/paginators/#listdiscoverystatusespaginator)
        """


if TYPE_CHECKING:
    _ListManagedApiEventsPaginatorBase = AioPaginator[ListManagedApiEventsResponseTypeDef]
else:
    _ListManagedApiEventsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListManagedApiEventsPaginator(_ListManagedApiEventsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/apiportal/paginator/ListManagedApiEvents.html#APIPortal.Paginator.ListManagedApiEvents)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_apiportal/paginators/#listmanagedapieventspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListManagedApiEventsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListManagedApiEventsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/apiportal/paginator/ListManagedApiEvents.html#APIPortal.Paginator.ListManagedApiEvents.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_apiportal/paginators/#listmanagedapieventspaginator)
        """


if TYPE_CHECKING:
    _ListManagedApisPaginatorBase = AioPaginator[ListManagedApisResponseTypeDef]
else:
    _ListManagedApisPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListManagedApisPaginator(_ListManagedApisPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/apiportal/paginator/ListManagedApis.html#APIPortal.Paginator.ListManagedApis)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_apiportal/paginators/#listmanagedapispaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListManagedApisRequestPaginateTypeDef]
    ) -> AioPageIterator[ListManagedApisResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/apiportal/paginator/ListManagedApis.html#APIPortal.Paginator.ListManagedApis.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_apiportal/paginators/#listmanagedapispaginator)
        """


if TYPE_CHECKING:
    _ListPortalsPaginatorBase = AioPaginator[ListPortalsResponseTypeDef]
else:
    _ListPortalsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListPortalsPaginator(_ListPortalsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/apiportal/paginator/ListPortals.html#APIPortal.Paginator.ListPortals)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_apiportal/paginators/#listportalspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPortalsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListPortalsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/apiportal/paginator/ListPortals.html#APIPortal.Paginator.ListPortals.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_apiportal/paginators/#listportalspaginator)
        """


if TYPE_CHECKING:
    _ListProductApiPagesPaginatorBase = AioPaginator[ListProductApiPagesResponseTypeDef]
else:
    _ListProductApiPagesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListProductApiPagesPaginator(_ListProductApiPagesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/apiportal/paginator/ListProductApiPages.html#APIPortal.Paginator.ListProductApiPages)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_apiportal/paginators/#listproductapipagespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListProductApiPagesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListProductApiPagesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/apiportal/paginator/ListProductApiPages.html#APIPortal.Paginator.ListProductApiPages.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_apiportal/paginators/#listproductapipagespaginator)
        """


if TYPE_CHECKING:
    _ListProductPagesPaginatorBase = AioPaginator[ListProductPagesResponseTypeDef]
else:
    _ListProductPagesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListProductPagesPaginator(_ListProductPagesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/apiportal/paginator/ListProductPages.html#APIPortal.Paginator.ListProductPages)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_apiportal/paginators/#listproductpagespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListProductPagesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListProductPagesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/apiportal/paginator/ListProductPages.html#APIPortal.Paginator.ListProductPages.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_apiportal/paginators/#listproductpagespaginator)
        """


if TYPE_CHECKING:
    _ListProductsPaginatorBase = AioPaginator[ListProductsResponseTypeDef]
else:
    _ListProductsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListProductsPaginator(_ListProductsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/apiportal/paginator/ListProducts.html#APIPortal.Paginator.ListProducts)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_apiportal/paginators/#listproductspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListProductsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListProductsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/apiportal/paginator/ListProducts.html#APIPortal.Paginator.ListProducts.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_apiportal/paginators/#listproductspaginator)
        """
