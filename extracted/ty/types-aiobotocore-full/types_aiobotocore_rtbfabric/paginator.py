"""
Type annotations for rtbfabric service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_rtbfabric.client import RTBFabricClient
    from types_aiobotocore_rtbfabric.paginator import (
        ListAvailableModuleVersionsPaginator,
        ListAvailableModulesPaginator,
        ListCertificateAssociationsPaginator,
        ListLinkRoutingRulesPaginator,
        ListLinksPaginator,
        ListRequesterGatewaysPaginator,
        ListResponderGatewaysPaginator,
        ListUpdatesPaginator,
    )

    session = get_session()
    with session.create_client("rtbfabric") as client:
        client: RTBFabricClient

        list_available_module_versions_paginator: ListAvailableModuleVersionsPaginator = client.get_paginator("list_available_module_versions")
        list_available_modules_paginator: ListAvailableModulesPaginator = client.get_paginator("list_available_modules")
        list_certificate_associations_paginator: ListCertificateAssociationsPaginator = client.get_paginator("list_certificate_associations")
        list_link_routing_rules_paginator: ListLinkRoutingRulesPaginator = client.get_paginator("list_link_routing_rules")
        list_links_paginator: ListLinksPaginator = client.get_paginator("list_links")
        list_requester_gateways_paginator: ListRequesterGatewaysPaginator = client.get_paginator("list_requester_gateways")
        list_responder_gateways_paginator: ListResponderGatewaysPaginator = client.get_paginator("list_responder_gateways")
        list_updates_paginator: ListUpdatesPaginator = client.get_paginator("list_updates")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    ListAvailableModulesRequestPaginateTypeDef,
    ListAvailableModulesResponseTypeDef,
    ListAvailableModuleVersionsRequestPaginateTypeDef,
    ListAvailableModuleVersionsResponseTypeDef,
    ListCertificateAssociationsRequestPaginateTypeDef,
    ListCertificateAssociationsResponseTypeDef,
    ListLinkRoutingRulesRequestPaginateTypeDef,
    ListLinkRoutingRulesResponseTypeDef,
    ListLinksRequestPaginateTypeDef,
    ListLinksResponseTypeDef,
    ListRequesterGatewaysRequestPaginateTypeDef,
    ListRequesterGatewaysResponseTypeDef,
    ListResponderGatewaysRequestPaginateTypeDef,
    ListResponderGatewaysResponseTypeDef,
    ListUpdatesRequestPaginateTypeDef,
    ListUpdatesResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "ListAvailableModuleVersionsPaginator",
    "ListAvailableModulesPaginator",
    "ListCertificateAssociationsPaginator",
    "ListLinkRoutingRulesPaginator",
    "ListLinksPaginator",
    "ListRequesterGatewaysPaginator",
    "ListResponderGatewaysPaginator",
    "ListUpdatesPaginator",
)


if TYPE_CHECKING:
    _ListAvailableModuleVersionsPaginatorBase = AioPaginator[
        ListAvailableModuleVersionsResponseTypeDef
    ]
else:
    _ListAvailableModuleVersionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAvailableModuleVersionsPaginator(_ListAvailableModuleVersionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/paginator/ListAvailableModuleVersions.html#RTBFabric.Paginator.ListAvailableModuleVersions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/paginators/#listavailablemoduleversionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAvailableModuleVersionsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListAvailableModuleVersionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/paginator/ListAvailableModuleVersions.html#RTBFabric.Paginator.ListAvailableModuleVersions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/paginators/#listavailablemoduleversionspaginator)
        """


if TYPE_CHECKING:
    _ListAvailableModulesPaginatorBase = AioPaginator[ListAvailableModulesResponseTypeDef]
else:
    _ListAvailableModulesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAvailableModulesPaginator(_ListAvailableModulesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/paginator/ListAvailableModules.html#RTBFabric.Paginator.ListAvailableModules)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/paginators/#listavailablemodulespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAvailableModulesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListAvailableModulesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/paginator/ListAvailableModules.html#RTBFabric.Paginator.ListAvailableModules.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/paginators/#listavailablemodulespaginator)
        """


if TYPE_CHECKING:
    _ListCertificateAssociationsPaginatorBase = AioPaginator[
        ListCertificateAssociationsResponseTypeDef
    ]
else:
    _ListCertificateAssociationsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListCertificateAssociationsPaginator(_ListCertificateAssociationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/paginator/ListCertificateAssociations.html#RTBFabric.Paginator.ListCertificateAssociations)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/paginators/#listcertificateassociationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCertificateAssociationsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListCertificateAssociationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/paginator/ListCertificateAssociations.html#RTBFabric.Paginator.ListCertificateAssociations.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/paginators/#listcertificateassociationspaginator)
        """


if TYPE_CHECKING:
    _ListLinkRoutingRulesPaginatorBase = AioPaginator[ListLinkRoutingRulesResponseTypeDef]
else:
    _ListLinkRoutingRulesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListLinkRoutingRulesPaginator(_ListLinkRoutingRulesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/paginator/ListLinkRoutingRules.html#RTBFabric.Paginator.ListLinkRoutingRules)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/paginators/#listlinkroutingrulespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListLinkRoutingRulesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListLinkRoutingRulesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/paginator/ListLinkRoutingRules.html#RTBFabric.Paginator.ListLinkRoutingRules.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/paginators/#listlinkroutingrulespaginator)
        """


if TYPE_CHECKING:
    _ListLinksPaginatorBase = AioPaginator[ListLinksResponseTypeDef]
else:
    _ListLinksPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListLinksPaginator(_ListLinksPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/paginator/ListLinks.html#RTBFabric.Paginator.ListLinks)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/paginators/#listlinkspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListLinksRequestPaginateTypeDef]
    ) -> AioPageIterator[ListLinksResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/paginator/ListLinks.html#RTBFabric.Paginator.ListLinks.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/paginators/#listlinkspaginator)
        """


if TYPE_CHECKING:
    _ListRequesterGatewaysPaginatorBase = AioPaginator[ListRequesterGatewaysResponseTypeDef]
else:
    _ListRequesterGatewaysPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListRequesterGatewaysPaginator(_ListRequesterGatewaysPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/paginator/ListRequesterGateways.html#RTBFabric.Paginator.ListRequesterGateways)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/paginators/#listrequestergatewayspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListRequesterGatewaysRequestPaginateTypeDef]
    ) -> AioPageIterator[ListRequesterGatewaysResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/paginator/ListRequesterGateways.html#RTBFabric.Paginator.ListRequesterGateways.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/paginators/#listrequestergatewayspaginator)
        """


if TYPE_CHECKING:
    _ListResponderGatewaysPaginatorBase = AioPaginator[ListResponderGatewaysResponseTypeDef]
else:
    _ListResponderGatewaysPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListResponderGatewaysPaginator(_ListResponderGatewaysPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/paginator/ListResponderGateways.html#RTBFabric.Paginator.ListResponderGateways)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/paginators/#listrespondergatewayspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListResponderGatewaysRequestPaginateTypeDef]
    ) -> AioPageIterator[ListResponderGatewaysResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/paginator/ListResponderGateways.html#RTBFabric.Paginator.ListResponderGateways.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/paginators/#listrespondergatewayspaginator)
        """


if TYPE_CHECKING:
    _ListUpdatesPaginatorBase = AioPaginator[ListUpdatesResponseTypeDef]
else:
    _ListUpdatesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListUpdatesPaginator(_ListUpdatesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/paginator/ListUpdates.html#RTBFabric.Paginator.ListUpdates)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/paginators/#listupdatespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListUpdatesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListUpdatesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/rtbfabric/paginator/ListUpdates.html#RTBFabric.Paginator.ListUpdates.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_rtbfabric/paginators/#listupdatespaginator)
        """
