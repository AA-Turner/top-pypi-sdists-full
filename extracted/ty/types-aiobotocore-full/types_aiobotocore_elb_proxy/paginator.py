"""
Type annotations for elb-proxy service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_elb_proxy/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_elb_proxy.client import ELBProxyClient
    from types_aiobotocore_elb_proxy.paginator import (
        ListCertificateAssociationsPaginator,
        ListProxiesPaginator,
        ListProxyUpdatesPaginator,
        ListProxyVersionsPaginator,
    )

    session = get_session()
    with session.create_client("elb-proxy") as client:
        client: ELBProxyClient

        list_certificate_associations_paginator: ListCertificateAssociationsPaginator = client.get_paginator("list_certificate_associations")
        list_proxies_paginator: ListProxiesPaginator = client.get_paginator("list_proxies")
        list_proxy_updates_paginator: ListProxyUpdatesPaginator = client.get_paginator("list_proxy_updates")
        list_proxy_versions_paginator: ListProxyVersionsPaginator = client.get_paginator("list_proxy_versions")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    ListCertificateAssociationsRequestPaginateTypeDef,
    ListCertificateAssociationsResponseTypeDef,
    ListProxiesRequestPaginateTypeDef,
    ListProxiesResponseTypeDef,
    ListProxyUpdatesRequestPaginateTypeDef,
    ListProxyUpdatesResponseTypeDef,
    ListProxyVersionsRequestPaginateTypeDef,
    ListProxyVersionsResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "ListCertificateAssociationsPaginator",
    "ListProxiesPaginator",
    "ListProxyUpdatesPaginator",
    "ListProxyVersionsPaginator",
)


if TYPE_CHECKING:
    _ListCertificateAssociationsPaginatorBase = AioPaginator[
        ListCertificateAssociationsResponseTypeDef
    ]
else:
    _ListCertificateAssociationsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListCertificateAssociationsPaginator(_ListCertificateAssociationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/elb-proxy/paginator/ListCertificateAssociations.html#ELBProxy.Paginator.ListCertificateAssociations)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_elb_proxy/paginators/#listcertificateassociationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCertificateAssociationsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListCertificateAssociationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/elb-proxy/paginator/ListCertificateAssociations.html#ELBProxy.Paginator.ListCertificateAssociations.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_elb_proxy/paginators/#listcertificateassociationspaginator)
        """


if TYPE_CHECKING:
    _ListProxiesPaginatorBase = AioPaginator[ListProxiesResponseTypeDef]
else:
    _ListProxiesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListProxiesPaginator(_ListProxiesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/elb-proxy/paginator/ListProxies.html#ELBProxy.Paginator.ListProxies)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_elb_proxy/paginators/#listproxiespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListProxiesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListProxiesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/elb-proxy/paginator/ListProxies.html#ELBProxy.Paginator.ListProxies.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_elb_proxy/paginators/#listproxiespaginator)
        """


if TYPE_CHECKING:
    _ListProxyUpdatesPaginatorBase = AioPaginator[ListProxyUpdatesResponseTypeDef]
else:
    _ListProxyUpdatesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListProxyUpdatesPaginator(_ListProxyUpdatesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/elb-proxy/paginator/ListProxyUpdates.html#ELBProxy.Paginator.ListProxyUpdates)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_elb_proxy/paginators/#listproxyupdatespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListProxyUpdatesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListProxyUpdatesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/elb-proxy/paginator/ListProxyUpdates.html#ELBProxy.Paginator.ListProxyUpdates.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_elb_proxy/paginators/#listproxyupdatespaginator)
        """


if TYPE_CHECKING:
    _ListProxyVersionsPaginatorBase = AioPaginator[ListProxyVersionsResponseTypeDef]
else:
    _ListProxyVersionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListProxyVersionsPaginator(_ListProxyVersionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/elb-proxy/paginator/ListProxyVersions.html#ELBProxy.Paginator.ListProxyVersions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_elb_proxy/paginators/#listproxyversionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListProxyVersionsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListProxyVersionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/elb-proxy/paginator/ListProxyVersions.html#ELBProxy.Paginator.ListProxyVersions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_elb_proxy/paginators/#listproxyversionspaginator)
        """
