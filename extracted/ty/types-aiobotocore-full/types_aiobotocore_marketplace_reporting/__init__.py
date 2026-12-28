"""
Main interface for marketplace-reporting service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_marketplace_reporting/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_marketplace_reporting import (
        Client,
        ListDataSubscriptionsPaginator,
        MarketplaceReportingServiceClient,
    )

    session = get_session()
    async with session.create_client("marketplace-reporting") as client:
        client: MarketplaceReportingServiceClient
        ...


    list_data_subscriptions_paginator: ListDataSubscriptionsPaginator = client.get_paginator("list_data_subscriptions")
    ```
"""

from .client import MarketplaceReportingServiceClient
from .paginator import ListDataSubscriptionsPaginator

Client = MarketplaceReportingServiceClient


__all__ = ("Client", "ListDataSubscriptionsPaginator", "MarketplaceReportingServiceClient")
