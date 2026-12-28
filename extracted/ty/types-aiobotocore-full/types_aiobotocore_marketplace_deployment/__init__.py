"""
Main interface for marketplace-deployment service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_marketplace_deployment/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_marketplace_deployment import (
        Client,
        ListDeploymentConfigurationJobsPaginator,
        MarketplaceDeploymentServiceClient,
    )

    session = get_session()
    async with session.create_client("marketplace-deployment") as client:
        client: MarketplaceDeploymentServiceClient
        ...


    list_deployment_configuration_jobs_paginator: ListDeploymentConfigurationJobsPaginator = client.get_paginator("list_deployment_configuration_jobs")
    ```
"""

from .client import MarketplaceDeploymentServiceClient
from .paginator import ListDeploymentConfigurationJobsPaginator

Client = MarketplaceDeploymentServiceClient


__all__ = (
    "Client",
    "ListDeploymentConfigurationJobsPaginator",
    "MarketplaceDeploymentServiceClient",
)
