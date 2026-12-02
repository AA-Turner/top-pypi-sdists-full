"""
Main interface for appconfigcloudextension service.

[Documentation](https://youtype.github.io/boto3_stubs_docs/mypy_boto3_appconfigcloudextension/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from mypy_boto3_appconfigcloudextension import (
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
