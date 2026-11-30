"""
Main interface for appmonetization service.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_appmonetization/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_appmonetization import (
        AppMonetizationClient,
        Client,
        GetMetricUsagePaginator,
        GetSubscriptionHistoryPaginator,
        ListAppsPaginator,
        ListMetricsPaginator,
        ListOneTimePricesPaginator,
        ListPlansPaginator,
        ListSubscriptionsPaginator,
        ListThirdPartyCostsPaginator,
    )

    session = Session()
    client: AppMonetizationClient = session.client("appmonetization")

    get_metric_usage_paginator: GetMetricUsagePaginator = client.get_paginator("get_metric_usage")
    get_subscription_history_paginator: GetSubscriptionHistoryPaginator = client.get_paginator("get_subscription_history")
    list_apps_paginator: ListAppsPaginator = client.get_paginator("list_apps")
    list_metrics_paginator: ListMetricsPaginator = client.get_paginator("list_metrics")
    list_one_time_prices_paginator: ListOneTimePricesPaginator = client.get_paginator("list_one_time_prices")
    list_plans_paginator: ListPlansPaginator = client.get_paginator("list_plans")
    list_subscriptions_paginator: ListSubscriptionsPaginator = client.get_paginator("list_subscriptions")
    list_third_party_costs_paginator: ListThirdPartyCostsPaginator = client.get_paginator("list_third_party_costs")
    ```
"""

from .client import AppMonetizationClient
from .paginator import (
    GetMetricUsagePaginator,
    GetSubscriptionHistoryPaginator,
    ListAppsPaginator,
    ListMetricsPaginator,
    ListOneTimePricesPaginator,
    ListPlansPaginator,
    ListSubscriptionsPaginator,
    ListThirdPartyCostsPaginator,
)

Client = AppMonetizationClient


__all__ = (
    "AppMonetizationClient",
    "Client",
    "GetMetricUsagePaginator",
    "GetSubscriptionHistoryPaginator",
    "ListAppsPaginator",
    "ListMetricsPaginator",
    "ListOneTimePricesPaginator",
    "ListPlansPaginator",
    "ListSubscriptionsPaginator",
    "ListThirdPartyCostsPaginator",
)
