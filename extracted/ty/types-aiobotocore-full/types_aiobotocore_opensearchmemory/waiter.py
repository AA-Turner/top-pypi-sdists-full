"""
Type annotations for opensearchmemory service client waiters.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchmemory/waiters/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_opensearchmemory.client import OpenSearchMemoryClient
    from types_aiobotocore_opensearchmemory.waiter import (
        SpaceActiveWaiter,
        SpaceDeletedWaiter,
    )

    session = get_session()
    async with session.create_client("opensearchmemory") as client:
        client: OpenSearchMemoryClient

        space_active_waiter: SpaceActiveWaiter = client.get_waiter("space_active")
        space_deleted_waiter: SpaceDeletedWaiter = client.get_waiter("space_deleted")
    ```
"""

from __future__ import annotations

import sys

from aiobotocore.waiter import AIOWaiter

from .type_defs import GetSpaceRequestWaitExtraTypeDef, GetSpaceRequestWaitTypeDef

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = ("SpaceActiveWaiter", "SpaceDeletedWaiter")


class SpaceActiveWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearchmemory/waiter/SpaceActive.html#OpenSearchMemory.Waiter.SpaceActive)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchmemory/waiters/#spaceactivewaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetSpaceRequestWaitTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearchmemory/waiter/SpaceActive.html#OpenSearchMemory.Waiter.SpaceActive.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchmemory/waiters/#spaceactivewaiter)
        """


class SpaceDeletedWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearchmemory/waiter/SpaceDeleted.html#OpenSearchMemory.Waiter.SpaceDeleted)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchmemory/waiters/#spacedeletedwaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetSpaceRequestWaitExtraTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearchmemory/waiter/SpaceDeleted.html#OpenSearchMemory.Waiter.SpaceDeleted.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchmemory/waiters/#spacedeletedwaiter)
        """
