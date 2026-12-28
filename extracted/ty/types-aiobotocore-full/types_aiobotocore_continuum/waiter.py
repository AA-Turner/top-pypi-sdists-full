"""
Type annotations for continuum service client waiters.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/waiters/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_continuum.client import ContinuumClient
    from types_aiobotocore_continuum.waiter import (
        CodeScanSucceededWaiter,
    )

    session = get_session()
    async with session.create_client("continuum") as client:
        client: ContinuumClient

        code_scan_succeeded_waiter: CodeScanSucceededWaiter = client.get_waiter("code_scan_succeeded")
    ```
"""

from __future__ import annotations

import sys

from aiobotocore.waiter import AIOWaiter

from .type_defs import GetCodeScanInputWaitTypeDef

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = ("CodeScanSucceededWaiter",)


class CodeScanSucceededWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/waiter/CodeScanSucceeded.html#Continuum.Waiter.CodeScanSucceeded)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/waiters/#codescansucceededwaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetCodeScanInputWaitTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/continuum/waiter/CodeScanSucceeded.html#Continuum.Waiter.CodeScanSucceeded.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_continuum/waiters/#codescansucceededwaiter)
        """
