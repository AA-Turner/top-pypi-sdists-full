"""
Main interface for credentialbroker-control service.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_credentialbroker_control import (
        Client,
        CredentialBrokerControlClient,
        CredentialProviderDeletedWaiter,
        CredentialProviderPoolDeletedWaiter,
        CredentialProviderPoolReadyWaiter,
        CredentialProviderReadyWaiter,
        ListCredentialProviderPoolsPaginator,
        ListCredentialProvidersPaginator,
    )

    session = Session()
    client: CredentialBrokerControlClient = session.client("credentialbroker-control")

    credential_provider_deleted_waiter: CredentialProviderDeletedWaiter = client.get_waiter("credential_provider_deleted")
    credential_provider_pool_deleted_waiter: CredentialProviderPoolDeletedWaiter = client.get_waiter("credential_provider_pool_deleted")
    credential_provider_pool_ready_waiter: CredentialProviderPoolReadyWaiter = client.get_waiter("credential_provider_pool_ready")
    credential_provider_ready_waiter: CredentialProviderReadyWaiter = client.get_waiter("credential_provider_ready")

    list_credential_provider_pools_paginator: ListCredentialProviderPoolsPaginator = client.get_paginator("list_credential_provider_pools")
    list_credential_providers_paginator: ListCredentialProvidersPaginator = client.get_paginator("list_credential_providers")
    ```
"""

from .client import CredentialBrokerControlClient
from .paginator import ListCredentialProviderPoolsPaginator, ListCredentialProvidersPaginator
from .waiter import (
    CredentialProviderDeletedWaiter,
    CredentialProviderPoolDeletedWaiter,
    CredentialProviderPoolReadyWaiter,
    CredentialProviderReadyWaiter,
)

Client = CredentialBrokerControlClient


__all__ = (
    "Client",
    "CredentialBrokerControlClient",
    "CredentialProviderDeletedWaiter",
    "CredentialProviderPoolDeletedWaiter",
    "CredentialProviderPoolReadyWaiter",
    "CredentialProviderReadyWaiter",
    "ListCredentialProviderPoolsPaginator",
    "ListCredentialProvidersPaginator",
)
