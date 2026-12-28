"""
Type annotations for abuse-signal service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_abuse_signal/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_abuse_signal.client import AbuseSignalClient
    from types_aiobotocore_abuse_signal.paginator import (
        ListAbuseReportStatusesPaginator,
    )

    session = get_session()
    with session.create_client("abuse-signal") as client:
        client: AbuseSignalClient

        list_abuse_report_statuses_paginator: ListAbuseReportStatusesPaginator = client.get_paginator("list_abuse_report_statuses")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    ListAbuseReportStatusesRequestPaginateTypeDef,
    ListAbuseReportStatusesResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = ("ListAbuseReportStatusesPaginator",)


if TYPE_CHECKING:
    _ListAbuseReportStatusesPaginatorBase = AioPaginator[ListAbuseReportStatusesResponseTypeDef]
else:
    _ListAbuseReportStatusesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAbuseReportStatusesPaginator(_ListAbuseReportStatusesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/abuse-signal/paginator/ListAbuseReportStatuses.html#AbuseSignal.Paginator.ListAbuseReportStatuses)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_abuse_signal/paginators/#listabusereportstatusespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAbuseReportStatusesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListAbuseReportStatusesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/abuse-signal/paginator/ListAbuseReportStatuses.html#AbuseSignal.Paginator.ListAbuseReportStatuses.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_abuse_signal/paginators/#listabusereportstatusespaginator)
        """
