"""
Type annotations for opensearchserverless service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchserverless/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_opensearchserverless.client import OpenSearchServiceServerlessClient
    from types_aiobotocore_opensearchserverless.paginator import (
        ListIngestionJobsPaginator,
        ListIngestionStreamsPaginator,
    )

    session = get_session()
    with session.create_client("opensearchserverless") as client:
        client: OpenSearchServiceServerlessClient

        list_ingestion_jobs_paginator: ListIngestionJobsPaginator = client.get_paginator("list_ingestion_jobs")
        list_ingestion_streams_paginator: ListIngestionStreamsPaginator = client.get_paginator("list_ingestion_streams")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    ListIngestionJobsRequestPaginateTypeDef,
    ListIngestionJobsResponseTypeDef,
    ListIngestionStreamsRequestPaginateTypeDef,
    ListIngestionStreamsResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = ("ListIngestionJobsPaginator", "ListIngestionStreamsPaginator")


if TYPE_CHECKING:
    _ListIngestionJobsPaginatorBase = AioPaginator[ListIngestionJobsResponseTypeDef]
else:
    _ListIngestionJobsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListIngestionJobsPaginator(_ListIngestionJobsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearchserverless/paginator/ListIngestionJobs.html#OpenSearchServiceServerless.Paginator.ListIngestionJobs)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchserverless/paginators/#listingestionjobspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListIngestionJobsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListIngestionJobsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearchserverless/paginator/ListIngestionJobs.html#OpenSearchServiceServerless.Paginator.ListIngestionJobs.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchserverless/paginators/#listingestionjobspaginator)
        """


if TYPE_CHECKING:
    _ListIngestionStreamsPaginatorBase = AioPaginator[ListIngestionStreamsResponseTypeDef]
else:
    _ListIngestionStreamsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListIngestionStreamsPaginator(_ListIngestionStreamsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearchserverless/paginator/ListIngestionStreams.html#OpenSearchServiceServerless.Paginator.ListIngestionStreams)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchserverless/paginators/#listingestionstreamspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListIngestionStreamsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListIngestionStreamsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearchserverless/paginator/ListIngestionStreams.html#OpenSearchServiceServerless.Paginator.ListIngestionStreams.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchserverless/paginators/#listingestionstreamspaginator)
        """
