"""
Type annotations for abuse-signal service client waiters.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_abuse_signal/waiters/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_abuse_signal.client import AbuseSignalClient
    from types_aiobotocore_abuse_signal.waiter import (
        ReportProcessingWaiter,
    )

    session = get_session()
    async with session.create_client("abuse-signal") as client:
        client: AbuseSignalClient

        report_processing_waiter: ReportProcessingWaiter = client.get_waiter("report_processing")
    ```
"""

from __future__ import annotations

import sys

from aiobotocore.waiter import AIOWaiter

from .type_defs import GetAbuseReportStatusRequestWaitTypeDef

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = ("ReportProcessingWaiter",)


class ReportProcessingWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/abuse-signal/waiter/ReportProcessing.html#AbuseSignal.Waiter.ReportProcessing)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_abuse_signal/waiters/#reportprocessingwaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetAbuseReportStatusRequestWaitTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/abuse-signal/waiter/ReportProcessing.html#AbuseSignal.Waiter.ReportProcessing.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_abuse_signal/waiters/#reportprocessingwaiter)
        """
