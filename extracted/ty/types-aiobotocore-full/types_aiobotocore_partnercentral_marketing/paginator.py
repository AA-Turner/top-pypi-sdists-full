"""
Type annotations for partnercentral-marketing service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_marketing/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_partnercentral_marketing.client import PartnerCentralMarketingClient
    from types_aiobotocore_partnercentral_marketing.paginator import (
        ListCampaignAssetsPaginator,
        ListCampaignsPaginator,
        ListSocialConnectionsPaginator,
        SearchCampaignTemplatesPaginator,
    )

    session = get_session()
    with session.create_client("partnercentral-marketing") as client:
        client: PartnerCentralMarketingClient

        list_campaign_assets_paginator: ListCampaignAssetsPaginator = client.get_paginator("list_campaign_assets")
        list_campaigns_paginator: ListCampaignsPaginator = client.get_paginator("list_campaigns")
        list_social_connections_paginator: ListSocialConnectionsPaginator = client.get_paginator("list_social_connections")
        search_campaign_templates_paginator: SearchCampaignTemplatesPaginator = client.get_paginator("search_campaign_templates")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    ListCampaignAssetsRequestPaginateTypeDef,
    ListCampaignAssetsResponseTypeDef,
    ListCampaignsRequestPaginateTypeDef,
    ListCampaignsResponseTypeDef,
    ListSocialConnectionsRequestPaginateTypeDef,
    ListSocialConnectionsResponseTypeDef,
    SearchCampaignTemplatesRequestPaginateTypeDef,
    SearchCampaignTemplatesResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "ListCampaignAssetsPaginator",
    "ListCampaignsPaginator",
    "ListSocialConnectionsPaginator",
    "SearchCampaignTemplatesPaginator",
)


if TYPE_CHECKING:
    _ListCampaignAssetsPaginatorBase = AioPaginator[ListCampaignAssetsResponseTypeDef]
else:
    _ListCampaignAssetsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListCampaignAssetsPaginator(_ListCampaignAssetsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-marketing/paginator/ListCampaignAssets.html#PartnerCentralMarketing.Paginator.ListCampaignAssets)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_marketing/paginators/#listcampaignassetspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCampaignAssetsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListCampaignAssetsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-marketing/paginator/ListCampaignAssets.html#PartnerCentralMarketing.Paginator.ListCampaignAssets.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_marketing/paginators/#listcampaignassetspaginator)
        """


if TYPE_CHECKING:
    _ListCampaignsPaginatorBase = AioPaginator[ListCampaignsResponseTypeDef]
else:
    _ListCampaignsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListCampaignsPaginator(_ListCampaignsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-marketing/paginator/ListCampaigns.html#PartnerCentralMarketing.Paginator.ListCampaigns)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_marketing/paginators/#listcampaignspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCampaignsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListCampaignsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-marketing/paginator/ListCampaigns.html#PartnerCentralMarketing.Paginator.ListCampaigns.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_marketing/paginators/#listcampaignspaginator)
        """


if TYPE_CHECKING:
    _ListSocialConnectionsPaginatorBase = AioPaginator[ListSocialConnectionsResponseTypeDef]
else:
    _ListSocialConnectionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListSocialConnectionsPaginator(_ListSocialConnectionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-marketing/paginator/ListSocialConnections.html#PartnerCentralMarketing.Paginator.ListSocialConnections)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_marketing/paginators/#listsocialconnectionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSocialConnectionsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListSocialConnectionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-marketing/paginator/ListSocialConnections.html#PartnerCentralMarketing.Paginator.ListSocialConnections.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_marketing/paginators/#listsocialconnectionspaginator)
        """


if TYPE_CHECKING:
    _SearchCampaignTemplatesPaginatorBase = AioPaginator[SearchCampaignTemplatesResponseTypeDef]
else:
    _SearchCampaignTemplatesPaginatorBase = AioPaginator  # type: ignore[assignment]


class SearchCampaignTemplatesPaginator(_SearchCampaignTemplatesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-marketing/paginator/SearchCampaignTemplates.html#PartnerCentralMarketing.Paginator.SearchCampaignTemplates)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_marketing/paginators/#searchcampaigntemplatespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[SearchCampaignTemplatesRequestPaginateTypeDef]
    ) -> AioPageIterator[SearchCampaignTemplatesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-marketing/paginator/SearchCampaignTemplates.html#PartnerCentralMarketing.Paginator.SearchCampaignTemplates.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_marketing/paginators/#searchcampaigntemplatespaginator)
        """
