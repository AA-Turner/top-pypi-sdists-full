"""
Type annotations for appmonetization service client paginators.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_appmonetization/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session

    from types_boto3_appmonetization.client import AppMonetizationClient
    from types_boto3_appmonetization.paginator import (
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

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from botocore.paginate import PageIterator, Paginator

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
    _GetMetricUsagePaginatorBase = Paginator[GetMetricUsageResponseTypeDef]
else:
    _GetMetricUsagePaginatorBase = Paginator  # type: ignore[assignment]


class GetMetricUsagePaginator(_GetMetricUsagePaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/GetMetricUsage.html#AppMonetization.Paginator.GetMetricUsage)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_appmonetization/paginators/#getmetricusagepaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetMetricUsageRequestPaginateTypeDef]
    ) -> PageIterator[GetMetricUsageResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/GetMetricUsage.html#AppMonetization.Paginator.GetMetricUsage.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_appmonetization/paginators/#getmetricusagepaginator)
        """


if TYPE_CHECKING:
    _GetSubscriptionHistoryPaginatorBase = Paginator[GetSubscriptionHistoryResponseTypeDef]
else:
    _GetSubscriptionHistoryPaginatorBase = Paginator  # type: ignore[assignment]


class GetSubscriptionHistoryPaginator(_GetSubscriptionHistoryPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/GetSubscriptionHistory.html#AppMonetization.Paginator.GetSubscriptionHistory)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_appmonetization/paginators/#getsubscriptionhistorypaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[GetSubscriptionHistoryRequestPaginateTypeDef]
    ) -> PageIterator[GetSubscriptionHistoryResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/GetSubscriptionHistory.html#AppMonetization.Paginator.GetSubscriptionHistory.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_appmonetization/paginators/#getsubscriptionhistorypaginator)
        """


if TYPE_CHECKING:
    _ListAppsPaginatorBase = Paginator[ListAppsResponseTypeDef]
else:
    _ListAppsPaginatorBase = Paginator  # type: ignore[assignment]


class ListAppsPaginator(_ListAppsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListApps.html#AppMonetization.Paginator.ListApps)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_appmonetization/paginators/#listappspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAppsRequestPaginateTypeDef]
    ) -> PageIterator[ListAppsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListApps.html#AppMonetization.Paginator.ListApps.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_appmonetization/paginators/#listappspaginator)
        """


if TYPE_CHECKING:
    _ListMetricsPaginatorBase = Paginator[ListMetricsResponseTypeDef]
else:
    _ListMetricsPaginatorBase = Paginator  # type: ignore[assignment]


class ListMetricsPaginator(_ListMetricsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListMetrics.html#AppMonetization.Paginator.ListMetrics)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_appmonetization/paginators/#listmetricspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListMetricsRequestPaginateTypeDef]
    ) -> PageIterator[ListMetricsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListMetrics.html#AppMonetization.Paginator.ListMetrics.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_appmonetization/paginators/#listmetricspaginator)
        """


if TYPE_CHECKING:
    _ListOneTimePricesPaginatorBase = Paginator[ListOneTimePricesResponseTypeDef]
else:
    _ListOneTimePricesPaginatorBase = Paginator  # type: ignore[assignment]


class ListOneTimePricesPaginator(_ListOneTimePricesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListOneTimePrices.html#AppMonetization.Paginator.ListOneTimePrices)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_appmonetization/paginators/#listonetimepricespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListOneTimePricesRequestPaginateTypeDef]
    ) -> PageIterator[ListOneTimePricesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListOneTimePrices.html#AppMonetization.Paginator.ListOneTimePrices.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_appmonetization/paginators/#listonetimepricespaginator)
        """


if TYPE_CHECKING:
    _ListPlansPaginatorBase = Paginator[ListPlansResponseTypeDef]
else:
    _ListPlansPaginatorBase = Paginator  # type: ignore[assignment]


class ListPlansPaginator(_ListPlansPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListPlans.html#AppMonetization.Paginator.ListPlans)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_appmonetization/paginators/#listplanspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPlansRequestPaginateTypeDef]
    ) -> PageIterator[ListPlansResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListPlans.html#AppMonetization.Paginator.ListPlans.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_appmonetization/paginators/#listplanspaginator)
        """


if TYPE_CHECKING:
    _ListSubscriptionsPaginatorBase = Paginator[ListSubscriptionsResponseTypeDef]
else:
    _ListSubscriptionsPaginatorBase = Paginator  # type: ignore[assignment]


class ListSubscriptionsPaginator(_ListSubscriptionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListSubscriptions.html#AppMonetization.Paginator.ListSubscriptions)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_appmonetization/paginators/#listsubscriptionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSubscriptionsRequestPaginateTypeDef]
    ) -> PageIterator[ListSubscriptionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListSubscriptions.html#AppMonetization.Paginator.ListSubscriptions.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_appmonetization/paginators/#listsubscriptionspaginator)
        """


if TYPE_CHECKING:
    _ListThirdPartyCostsPaginatorBase = Paginator[ListThirdPartyCostsResponseTypeDef]
else:
    _ListThirdPartyCostsPaginatorBase = Paginator  # type: ignore[assignment]


class ListThirdPartyCostsPaginator(_ListThirdPartyCostsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListThirdPartyCosts.html#AppMonetization.Paginator.ListThirdPartyCosts)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_appmonetization/paginators/#listthirdpartycostspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListThirdPartyCostsRequestPaginateTypeDef]
    ) -> PageIterator[ListThirdPartyCostsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/appmonetization/paginator/ListThirdPartyCosts.html#AppMonetization.Paginator.ListThirdPartyCosts.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_appmonetization/paginators/#listthirdpartycostspaginator)
        """
