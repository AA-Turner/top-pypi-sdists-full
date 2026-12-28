"""
Type annotations for polly service client waiters.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_polly/waiters/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_polly.client import PollyClient
    from types_aiobotocore_polly.waiter import (
        VoiceActiveWaiter,
    )

    session = get_session()
    async with session.create_client("polly") as client:
        client: PollyClient

        voice_active_waiter: VoiceActiveWaiter = client.get_waiter("voice_active")
    ```
"""

from __future__ import annotations

import sys

from aiobotocore.waiter import AIOWaiter

from .type_defs import GetVoiceInputWaitTypeDef

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = ("VoiceActiveWaiter",)


class VoiceActiveWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/polly/waiter/VoiceActive.html#Polly.Waiter.VoiceActive)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_polly/waiters/#voiceactivewaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetVoiceInputWaitTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/polly/waiter/VoiceActive.html#Polly.Waiter.VoiceActive.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_polly/waiters/#voiceactivewaiter)
        """
