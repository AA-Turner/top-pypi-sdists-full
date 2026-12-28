"""
Type annotations for partnercentral-analytics service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_analytics/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_partnercentral_analytics.client import PartnerCentralAnalyticsClient
    from types_aiobotocore_partnercentral_analytics.paginator import (
        ListDataSubscriptionsPaginator,
    )

    session = get_session()
    with session.create_client("partnercentral-analytics") as client:
        client: PartnerCentralAnalyticsClient

        list_data_subscriptions_paginator: ListDataSubscriptionsPaginator = client.get_paginator("list_data_subscriptions")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import ListDataSubscriptionsInputPaginateTypeDef, ListDataSubscriptionsOutputTypeDef

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = ("ListDataSubscriptionsPaginator",)


if TYPE_CHECKING:
    _ListDataSubscriptionsPaginatorBase = AioPaginator[ListDataSubscriptionsOutputTypeDef]
else:
    _ListDataSubscriptionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListDataSubscriptionsPaginator(_ListDataSubscriptionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-analytics/paginator/ListDataSubscriptions.html#PartnerCentralAnalytics.Paginator.ListDataSubscriptions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_analytics/paginators/#listdatasubscriptionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDataSubscriptionsInputPaginateTypeDef]
    ) -> AioPageIterator[ListDataSubscriptionsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/partnercentral-analytics/paginator/ListDataSubscriptions.html#PartnerCentralAnalytics.Paginator.ListDataSubscriptions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_analytics/paginators/#listdatasubscriptionspaginator)
        """
