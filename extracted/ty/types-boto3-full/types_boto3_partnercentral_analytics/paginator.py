"""
Type annotations for partnercentral-analytics service client paginators.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_analytics/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session

    from types_boto3_partnercentral_analytics.client import PartnerCentralAnalyticsClient
    from types_boto3_partnercentral_analytics.paginator import (
        ListDataSubscriptionsPaginator,
    )

    session = Session()
    client: PartnerCentralAnalyticsClient = session.client("partnercentral-analytics")

    list_data_subscriptions_paginator: ListDataSubscriptionsPaginator = client.get_paginator("list_data_subscriptions")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from botocore.paginate import PageIterator, Paginator

from .type_defs import ListDataSubscriptionsInputPaginateTypeDef, ListDataSubscriptionsOutputTypeDef

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = ("ListDataSubscriptionsPaginator",)


if TYPE_CHECKING:
    _ListDataSubscriptionsPaginatorBase = Paginator[ListDataSubscriptionsOutputTypeDef]
else:
    _ListDataSubscriptionsPaginatorBase = Paginator  # type: ignore[assignment]


class ListDataSubscriptionsPaginator(_ListDataSubscriptionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-analytics/paginator/ListDataSubscriptions.html#PartnerCentralAnalytics.Paginator.ListDataSubscriptions)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_analytics/paginators/#listdatasubscriptionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDataSubscriptionsInputPaginateTypeDef]
    ) -> PageIterator[ListDataSubscriptionsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-analytics/paginator/ListDataSubscriptions.html#PartnerCentralAnalytics.Paginator.ListDataSubscriptions.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_partnercentral_analytics/paginators/#listdatasubscriptionspaginator)
        """
