"""
Type annotations for marketplace-deployment service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_marketplace_deployment/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_marketplace_deployment.client import MarketplaceDeploymentServiceClient
    from types_aiobotocore_marketplace_deployment.paginator import (
        ListDeploymentConfigurationJobsPaginator,
    )

    session = get_session()
    with session.create_client("marketplace-deployment") as client:
        client: MarketplaceDeploymentServiceClient

        list_deployment_configuration_jobs_paginator: ListDeploymentConfigurationJobsPaginator = client.get_paginator("list_deployment_configuration_jobs")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    ListDeploymentConfigurationJobsRequestPaginateTypeDef,
    ListDeploymentConfigurationJobsResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = ("ListDeploymentConfigurationJobsPaginator",)


if TYPE_CHECKING:
    _ListDeploymentConfigurationJobsPaginatorBase = AioPaginator[
        ListDeploymentConfigurationJobsResponseTypeDef
    ]
else:
    _ListDeploymentConfigurationJobsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListDeploymentConfigurationJobsPaginator(_ListDeploymentConfigurationJobsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/marketplace-deployment/paginator/ListDeploymentConfigurationJobs.html#MarketplaceDeploymentService.Paginator.ListDeploymentConfigurationJobs)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_marketplace_deployment/paginators/#listdeploymentconfigurationjobspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDeploymentConfigurationJobsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListDeploymentConfigurationJobsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/marketplace-deployment/paginator/ListDeploymentConfigurationJobs.html#MarketplaceDeploymentService.Paginator.ListDeploymentConfigurationJobs.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_marketplace_deployment/paginators/#listdeploymentconfigurationjobspaginator)
        """
