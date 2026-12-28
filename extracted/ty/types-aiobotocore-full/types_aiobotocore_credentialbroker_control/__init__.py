"""
Main interface for credentialbroker-control service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_credentialbroker_control import (
        Client,
        CredentialBrokerControlClient,
        CredentialProviderDeletedWaiter,
        CredentialProviderPoolDeletedWaiter,
        CredentialProviderPoolReadyWaiter,
        CredentialProviderReadyWaiter,
        ListCredentialProviderPoolsPaginator,
        ListCredentialProvidersPaginator,
    )

    session = get_session()
    async with session.create_client("credentialbroker-control") as client:
        client: CredentialBrokerControlClient
        ...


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
