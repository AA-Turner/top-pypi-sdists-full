"""
Type annotations for imagebuilder service client waiters.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_imagebuilder/waiters/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_imagebuilder.client import ImagebuilderClient
    from types_aiobotocore_imagebuilder.waiter import (
        ImageAvailableWaiter,
    )

    session = get_session()
    async with session.create_client("imagebuilder") as client:
        client: ImagebuilderClient

        image_available_waiter: ImageAvailableWaiter = client.get_waiter("image_available")
    ```
"""

from __future__ import annotations

import sys

from aiobotocore.waiter import AIOWaiter

from .type_defs import GetImageRequestWaitTypeDef

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = ("ImageAvailableWaiter",)


class ImageAvailableWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/imagebuilder/waiter/ImageAvailable.html#Imagebuilder.Waiter.ImageAvailable)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_imagebuilder/waiters/#imageavailablewaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetImageRequestWaitTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/imagebuilder/waiter/ImageAvailable.html#Imagebuilder.Waiter.ImageAvailable.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_imagebuilder/waiters/#imageavailablewaiter)
        """
