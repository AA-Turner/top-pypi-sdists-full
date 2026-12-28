"""
Type annotations for lambda-core service client waiters.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_lambda_core/waiters/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_lambda_core.client import LambdaCoreClient
    from types_aiobotocore_lambda_core.waiter import (
        RuntimeAliasActiveWaiter,
        RuntimeVersionActiveWaiter,
    )

    session = get_session()
    async with session.create_client("lambda-core") as client:
        client: LambdaCoreClient

        runtime_alias_active_waiter: RuntimeAliasActiveWaiter = client.get_waiter("runtime_alias_active")
        runtime_version_active_waiter: RuntimeVersionActiveWaiter = client.get_waiter("runtime_version_active")
    ```
"""

from __future__ import annotations

import sys

from aiobotocore.waiter import AIOWaiter

from .type_defs import GetRuntimeAliasRequestWaitTypeDef, GetRuntimeVersionRequestWaitTypeDef

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = ("RuntimeAliasActiveWaiter", "RuntimeVersionActiveWaiter")


class RuntimeAliasActiveWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/lambda-core/waiter/RuntimeAliasActive.html#LambdaCore.Waiter.RuntimeAliasActive)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_lambda_core/waiters/#runtimealiasactivewaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetRuntimeAliasRequestWaitTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/lambda-core/waiter/RuntimeAliasActive.html#LambdaCore.Waiter.RuntimeAliasActive.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_lambda_core/waiters/#runtimealiasactivewaiter)
        """


class RuntimeVersionActiveWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/lambda-core/waiter/RuntimeVersionActive.html#LambdaCore.Waiter.RuntimeVersionActive)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_lambda_core/waiters/#runtimeversionactivewaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetRuntimeVersionRequestWaitTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/lambda-core/waiter/RuntimeVersionActive.html#LambdaCore.Waiter.RuntimeVersionActive.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_lambda_core/waiters/#runtimeversionactivewaiter)
        """
