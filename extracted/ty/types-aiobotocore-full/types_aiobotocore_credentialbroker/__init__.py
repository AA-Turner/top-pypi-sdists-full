"""
Main interface for credentialbroker service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_credentialbroker import (
        Client,
        CredentialBrokerClient,
    )

    session = get_session()
    async with session.create_client("credentialbroker") as client:
        client: CredentialBrokerClient
        ...

    ```
"""

from .client import CredentialBrokerClient

Client = CredentialBrokerClient


__all__ = ("Client", "CredentialBrokerClient")
