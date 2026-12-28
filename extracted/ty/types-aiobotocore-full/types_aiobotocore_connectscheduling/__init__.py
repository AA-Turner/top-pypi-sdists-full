"""
Main interface for connectscheduling service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_connectscheduling/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_connectscheduling import (
        Client,
        ConnectSchedulingClient,
    )

    session = get_session()
    async with session.create_client("connectscheduling") as client:
        client: ConnectSchedulingClient
        ...

    ```
"""

from .client import ConnectSchedulingClient

Client = ConnectSchedulingClient


__all__ = ("Client", "ConnectSchedulingClient")
