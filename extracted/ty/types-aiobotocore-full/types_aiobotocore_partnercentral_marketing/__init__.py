"""
Main interface for partnercentral-marketing service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_marketing/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_partnercentral_marketing import (
        Client,
        ListCampaignAssetsPaginator,
        ListCampaignsPaginator,
        ListSocialConnectionsPaginator,
        PartnerCentralMarketingClient,
        SearchCampaignTemplatesPaginator,
    )

    session = get_session()
    async with session.create_client("partnercentral-marketing") as client:
        client: PartnerCentralMarketingClient
        ...


    list_campaign_assets_paginator: ListCampaignAssetsPaginator = client.get_paginator("list_campaign_assets")
    list_campaigns_paginator: ListCampaignsPaginator = client.get_paginator("list_campaigns")
    list_social_connections_paginator: ListSocialConnectionsPaginator = client.get_paginator("list_social_connections")
    search_campaign_templates_paginator: SearchCampaignTemplatesPaginator = client.get_paginator("search_campaign_templates")
    ```
"""

from .client import PartnerCentralMarketingClient
from .paginator import (
    ListCampaignAssetsPaginator,
    ListCampaignsPaginator,
    ListSocialConnectionsPaginator,
    SearchCampaignTemplatesPaginator,
)

Client = PartnerCentralMarketingClient


__all__ = (
    "Client",
    "ListCampaignAssetsPaginator",
    "ListCampaignsPaginator",
    "ListSocialConnectionsPaginator",
    "PartnerCentralMarketingClient",
    "SearchCampaignTemplatesPaginator",
)
