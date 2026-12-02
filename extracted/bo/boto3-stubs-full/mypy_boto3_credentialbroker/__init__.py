"""
Main interface for credentialbroker service.

[Documentation](https://youtype.github.io/boto3_stubs_docs/mypy_boto3_credentialbroker/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from mypy_boto3_credentialbroker import (
        Client,
        CredentialBrokerClient,
    )

    session = Session()
    client: CredentialBrokerClient = session.client("credentialbroker")
    ```
"""

from .client import CredentialBrokerClient

Client = CredentialBrokerClient


__all__ = ("Client", "CredentialBrokerClient")
