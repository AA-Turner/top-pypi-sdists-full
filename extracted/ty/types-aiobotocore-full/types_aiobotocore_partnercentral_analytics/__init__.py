"""
Main interface for partnercentral-analytics service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_analytics/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_partnercentral_analytics import (
        Client,
        ListDataSubscriptionsPaginator,
        PartnerCentralAnalyticsClient,
    )

    session = get_session()
    async with session.create_client("partnercentral-analytics") as client:
        client: PartnerCentralAnalyticsClient
        ...


    list_data_subscriptions_paginator: ListDataSubscriptionsPaginator = client.get_paginator("list_data_subscriptions")
    ```
"""

from .client import PartnerCentralAnalyticsClient
from .paginator import ListDataSubscriptionsPaginator

Client = PartnerCentralAnalyticsClient


__all__ = ("Client", "ListDataSubscriptionsPaginator", "PartnerCentralAnalyticsClient")
