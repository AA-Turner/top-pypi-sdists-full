"""
Main interface for appconfigcloudextension service.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_appconfigcloudextension/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_appconfigcloudextension import (
        AppConfigCloudExtensionClient,
        Client,
    )

    session = Session()
    client: AppConfigCloudExtensionClient = session.client("appconfigcloudextension")
    ```
"""

from .client import AppConfigCloudExtensionClient

Client = AppConfigCloudExtensionClient


__all__ = ("AppConfigCloudExtensionClient", "Client")
