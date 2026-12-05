"""
Main interface for partnercentral-analytics service.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_analytics/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_partnercentral_analytics import (
        Client,
        ListDataSubscriptionsPaginator,
        PartnerCentralAnalyticsClient,
    )

    session = Session()
    client: PartnerCentralAnalyticsClient = session.client("partnercentral-analytics")

    list_data_subscriptions_paginator: ListDataSubscriptionsPaginator = client.get_paginator("list_data_subscriptions")
    ```
"""

from .client import PartnerCentralAnalyticsClient
from .paginator import ListDataSubscriptionsPaginator

Client = PartnerCentralAnalyticsClient


__all__ = ("Client", "ListDataSubscriptionsPaginator", "PartnerCentralAnalyticsClient")
