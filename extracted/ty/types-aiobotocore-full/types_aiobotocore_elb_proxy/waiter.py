"""
Type annotations for elb-proxy service client waiters.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_elb_proxy/waiters/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_elb_proxy.client import ELBProxyClient
    from types_aiobotocore_elb_proxy.waiter import (
        ProxyActiveWaiter,
        ProxyDeletedWaiter,
        ProxyUpdateCompleteWaiter,
    )

    session = get_session()
    async with session.create_client("elb-proxy") as client:
        client: ELBProxyClient

        proxy_active_waiter: ProxyActiveWaiter = client.get_waiter("proxy_active")
        proxy_deleted_waiter: ProxyDeletedWaiter = client.get_waiter("proxy_deleted")
        proxy_update_complete_waiter: ProxyUpdateCompleteWaiter = client.get_waiter("proxy_update_complete")
    ```
"""

from __future__ import annotations

import sys

from aiobotocore.waiter import AIOWaiter

from .type_defs import (
    GetProxyRequestWaitExtraTypeDef,
    GetProxyRequestWaitTypeDef,
    GetProxyUpdateRequestWaitTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = ("ProxyActiveWaiter", "ProxyDeletedWaiter", "ProxyUpdateCompleteWaiter")


class ProxyActiveWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/elb-proxy/waiter/ProxyActive.html#ELBProxy.Waiter.ProxyActive)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_elb_proxy/waiters/#proxyactivewaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetProxyRequestWaitTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/elb-proxy/waiter/ProxyActive.html#ELBProxy.Waiter.ProxyActive.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_elb_proxy/waiters/#proxyactivewaiter)
        """


class ProxyDeletedWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/elb-proxy/waiter/ProxyDeleted.html#ELBProxy.Waiter.ProxyDeleted)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_elb_proxy/waiters/#proxydeletedwaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetProxyRequestWaitExtraTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/elb-proxy/waiter/ProxyDeleted.html#ELBProxy.Waiter.ProxyDeleted.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_elb_proxy/waiters/#proxydeletedwaiter)
        """


class ProxyUpdateCompleteWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/elb-proxy/waiter/ProxyUpdateComplete.html#ELBProxy.Waiter.ProxyUpdateComplete)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_elb_proxy/waiters/#proxyupdatecompletewaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetProxyUpdateRequestWaitTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/elb-proxy/waiter/ProxyUpdateComplete.html#ELBProxy.Waiter.ProxyUpdateComplete.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_elb_proxy/waiters/#proxyupdatecompletewaiter)
        """
