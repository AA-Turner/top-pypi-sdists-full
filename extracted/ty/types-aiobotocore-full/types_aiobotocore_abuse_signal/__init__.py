"""
Main interface for abuse-signal service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_abuse_signal/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_abuse_signal import (
        AbuseSignalClient,
        Client,
        ListAbuseReportStatusesPaginator,
        ReportProcessingWaiter,
    )

    session = get_session()
    async with session.create_client("abuse-signal") as client:
        client: AbuseSignalClient
        ...


    report_processing_waiter: ReportProcessingWaiter = client.get_waiter("report_processing")

    list_abuse_report_statuses_paginator: ListAbuseReportStatusesPaginator = client.get_paginator("list_abuse_report_statuses")
    ```
"""

from .client import AbuseSignalClient
from .paginator import ListAbuseReportStatusesPaginator
from .waiter import ReportProcessingWaiter

Client = AbuseSignalClient


__all__ = (
    "AbuseSignalClient",
    "Client",
    "ListAbuseReportStatusesPaginator",
    "ReportProcessingWaiter",
)
