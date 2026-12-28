"""
Main interface for appconfigcloudextension service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_appconfigcloudextension/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_appconfigcloudextension import (
        AppConfigCloudExtensionClient,
        Client,
    )

    session = get_session()
    async with session.create_client("appconfigcloudextension") as client:
        client: AppConfigCloudExtensionClient
        ...

    ```
"""

from .client import AppConfigCloudExtensionClient

Client = AppConfigCloudExtensionClient


__all__ = ("AppConfigCloudExtensionClient", "Client")
