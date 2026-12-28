"""
Type annotations for marketplace-reporting service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_marketplace_reporting/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_marketplace_reporting.client import MarketplaceReportingServiceClient
    from types_aiobotocore_marketplace_reporting.paginator import (
        ListDataSubscriptionsPaginator,
    )

    session = get_session()
    with session.create_client("marketplace-reporting") as client:
        client: MarketplaceReportingServiceClient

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
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/marketplace-reporting/paginator/ListDataSubscriptions.html#MarketplaceReportingService.Paginator.ListDataSubscriptions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_marketplace_reporting/paginators/#listdatasubscriptionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDataSubscriptionsInputPaginateTypeDef]
    ) -> AioPageIterator[ListDataSubscriptionsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/marketplace-reporting/paginator/ListDataSubscriptions.html#MarketplaceReportingService.Paginator.ListDataSubscriptions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_marketplace_reporting/paginators/#listdatasubscriptionspaginator)
        """
