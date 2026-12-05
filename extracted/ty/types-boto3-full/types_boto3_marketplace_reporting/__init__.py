"""
Main interface for marketplace-reporting service.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_marketplace_reporting/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_marketplace_reporting import (
        Client,
        ListDataSubscriptionsPaginator,
        MarketplaceReportingServiceClient,
    )

    session = Session()
    client: MarketplaceReportingServiceClient = session.client("marketplace-reporting")

    list_data_subscriptions_paginator: ListDataSubscriptionsPaginator = client.get_paginator("list_data_subscriptions")
    ```
"""

from .client import MarketplaceReportingServiceClient
from .paginator import ListDataSubscriptionsPaginator

Client = MarketplaceReportingServiceClient


__all__ = ("Client", "ListDataSubscriptionsPaginator", "MarketplaceReportingServiceClient")
