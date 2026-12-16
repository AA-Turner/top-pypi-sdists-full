"""
Main interface for coda-access service.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda_access/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_coda_access import (
        CODAAccessClient,
        Client,
    )

    session = Session()
    client: CODAAccessClient = session.client("coda-access")
    ```
"""

from .client import CODAAccessClient

Client = CODAAccessClient


__all__ = ("CODAAccessClient", "Client")
