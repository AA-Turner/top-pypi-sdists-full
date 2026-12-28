"""
Type annotations for appmonetization service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_appmonetization.client import AppMonetizationClient
    from types_aiobotocore_appmonetization.paginator import (
        GetMetricUsagePaginator,
        GetSubscriptionHistoryPaginator,
        ListAppsPaginator,
        ListMetricsPaginator,
        ListOneTimePricesPaginator,
        ListPlansPaginator,
        ListSubscriptionsPaginator,
        ListThirdPartyCostsPaginator,
    )

    session = get_session()
    with session.create_client("appmonetization") as client:
        client: AppMonetizationClient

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

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    GetMetricUsageRequestPaginateTypeDef,
    GetMetricUsageResponseTypeDef,
    GetSubscriptionHistoryRequestPaginateTypeDef,
    GetSubscriptionHistoryResponseTypeDef,
    ListAppsRequestPaginateTypeDef,
    ListAppsResponseTypeDef,
    ListMetricsRequestPaginateTypeDef,
    ListMetricsResponseTypeDef,
    ListOneTimePricesRequestPaginateTypeDef,
    ListOneTimePricesResponseTypeDef,
    ListPlansRequestPaginateTypeDef,
    ListPlansResponseTypeDef,
    ListSubscriptionsRequestPaginateTypeDef,
    ListSubscriptionsResponseTypeDef,
    ListThirdPartyCostsRequestPaginateTypeDef,
    ListThirdPartyCostsResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "GetMetricUsagePaginator",
    "GetSubscriptionHistoryPaginator",
    "ListAppsPaginator",
    "ListMetricsPaginator",
    "ListOneTimePricesPaginator",
    "ListPlansPaginator",
    "ListSubscriptionsPaginator",
    "ListThirdPartyCostsPaginator",
)


if TYPE_CHECKING:
    _GetMetricUsagePaginatorBase = AioPaginator[GetMetricUsageResponseTypeDef]
else:
    _GetMetricUsagePaginatorBase = AioPaginator  # type: ignore[assignment]


class GetMetricUsagePaginator(_GetMetricUsagePaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/GetMetricUsage.html#AppMonetization.Paginator.GetMetricUsage)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/paginators/#getmetricusagepaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetMetricUsageRequestPaginateTypeDef]
    ) -> AioPageIterator[GetMetricUsageResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/GetMetricUsage.html#AppMonetization.Paginator.GetMetricUsage.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/paginators/#getmetricusagepaginator)
        """


if TYPE_CHECKING:
    _GetSubscriptionHistoryPaginatorBase = AioPaginator[GetSubscriptionHistoryResponseTypeDef]
else:
    _GetSubscriptionHistoryPaginatorBase = AioPaginator  # type: ignore[assignment]


class GetSubscriptionHistoryPaginator(_GetSubscriptionHistoryPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/GetSubscriptionHistory.html#AppMonetization.Paginator.GetSubscriptionHistory)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/paginators/#getsubscriptionhistorypaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetSubscriptionHistoryRequestPaginateTypeDef]
    ) -> AioPageIterator[GetSubscriptionHistoryResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/GetSubscriptionHistory.html#AppMonetization.Paginator.GetSubscriptionHistory.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/paginators/#getsubscriptionhistorypaginator)
        """


if TYPE_CHECKING:
    _ListAppsPaginatorBase = AioPaginator[ListAppsResponseTypeDef]
else:
    _ListAppsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAppsPaginator(_ListAppsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListApps.html#AppMonetization.Paginator.ListApps)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/paginators/#listappspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAppsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListAppsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListApps.html#AppMonetization.Paginator.ListApps.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/paginators/#listappspaginator)
        """


if TYPE_CHECKING:
    _ListMetricsPaginatorBase = AioPaginator[ListMetricsResponseTypeDef]
else:
    _ListMetricsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListMetricsPaginator(_ListMetricsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListMetrics.html#AppMonetization.Paginator.ListMetrics)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/paginators/#listmetricspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListMetricsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListMetricsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListMetrics.html#AppMonetization.Paginator.ListMetrics.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/paginators/#listmetricspaginator)
        """


if TYPE_CHECKING:
    _ListOneTimePricesPaginatorBase = AioPaginator[ListOneTimePricesResponseTypeDef]
else:
    _ListOneTimePricesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListOneTimePricesPaginator(_ListOneTimePricesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListOneTimePrices.html#AppMonetization.Paginator.ListOneTimePrices)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/paginators/#listonetimepricespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListOneTimePricesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListOneTimePricesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListOneTimePrices.html#AppMonetization.Paginator.ListOneTimePrices.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/paginators/#listonetimepricespaginator)
        """


if TYPE_CHECKING:
    _ListPlansPaginatorBase = AioPaginator[ListPlansResponseTypeDef]
else:
    _ListPlansPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListPlansPaginator(_ListPlansPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListPlans.html#AppMonetization.Paginator.ListPlans)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/paginators/#listplanspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPlansRequestPaginateTypeDef]
    ) -> AioPageIterator[ListPlansResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListPlans.html#AppMonetization.Paginator.ListPlans.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/paginators/#listplanspaginator)
        """


if TYPE_CHECKING:
    _ListSubscriptionsPaginatorBase = AioPaginator[ListSubscriptionsResponseTypeDef]
else:
    _ListSubscriptionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListSubscriptionsPaginator(_ListSubscriptionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListSubscriptions.html#AppMonetization.Paginator.ListSubscriptions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/paginators/#listsubscriptionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSubscriptionsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListSubscriptionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListSubscriptions.html#AppMonetization.Paginator.ListSubscriptions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/paginators/#listsubscriptionspaginator)
        """


if TYPE_CHECKING:
    _ListThirdPartyCostsPaginatorBase = AioPaginator[ListThirdPartyCostsResponseTypeDef]
else:
    _ListThirdPartyCostsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListThirdPartyCostsPaginator(_ListThirdPartyCostsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListThirdPartyCosts.html#AppMonetization.Paginator.ListThirdPartyCosts)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/paginators/#listthirdpartycostspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListThirdPartyCostsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListThirdPartyCostsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListThirdPartyCosts.html#AppMonetization.Paginator.ListThirdPartyCosts.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appmonetization/paginators/#listthirdpartycostspaginator)
        """
