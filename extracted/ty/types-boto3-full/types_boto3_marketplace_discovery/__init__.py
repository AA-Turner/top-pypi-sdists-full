"""
Main interface for marketplace-discovery service.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_marketplace_discovery/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_marketplace_discovery import (
        Client,
        GetOfferTermsPaginator,
        GetPrincipalOfferTermsPaginator,
        ListFulfillmentOptionsPaginator,
        ListListingAttributesPaginator,
        ListPurchaseOptionsPaginator,
        MarketplaceDiscoveryClient,
        SearchFacetsPaginator,
        SearchListingsPaginator,
    )

    session = Session()
    client: MarketplaceDiscoveryClient = session.client("marketplace-discovery")

    get_offer_terms_paginator: GetOfferTermsPaginator = client.get_paginator("get_offer_terms")
    get_principal_offer_terms_paginator: GetPrincipalOfferTermsPaginator = client.get_paginator("get_principal_offer_terms")
    list_fulfillment_options_paginator: ListFulfillmentOptionsPaginator = client.get_paginator("list_fulfillment_options")
    list_listing_attributes_paginator: ListListingAttributesPaginator = client.get_paginator("list_listing_attributes")
    list_purchase_options_paginator: ListPurchaseOptionsPaginator = client.get_paginator("list_purchase_options")
    search_facets_paginator: SearchFacetsPaginator = client.get_paginator("search_facets")
    search_listings_paginator: SearchListingsPaginator = client.get_paginator("search_listings")
    ```
"""

from .client import MarketplaceDiscoveryClient
from .paginator import (
    GetOfferTermsPaginator,
    GetPrincipalOfferTermsPaginator,
    ListFulfillmentOptionsPaginator,
    ListListingAttributesPaginator,
    ListPurchaseOptionsPaginator,
    SearchFacetsPaginator,
    SearchListingsPaginator,
)

Client = MarketplaceDiscoveryClient


__all__ = (
    "Client",
    "GetOfferTermsPaginator",
    "GetPrincipalOfferTermsPaginator",
    "ListFulfillmentOptionsPaginator",
    "ListListingAttributesPaginator",
    "ListPurchaseOptionsPaginator",
    "MarketplaceDiscoveryClient",
    "SearchFacetsPaginator",
    "SearchListingsPaginator",
)
