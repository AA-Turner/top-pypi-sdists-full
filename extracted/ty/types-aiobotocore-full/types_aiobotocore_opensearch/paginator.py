"""
Type annotations for opensearch service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearch/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_opensearch.client import OpenSearchServiceClient
    from types_aiobotocore_opensearch.paginator import (
        ListApplicationsPaginator,
        ListIngestionJobsPaginator,
        ListIngestionStreamsPaginator,
    )

    session = get_session()
    with session.create_client("opensearch") as client:
        client: OpenSearchServiceClient

        list_applications_paginator: ListApplicationsPaginator = client.get_paginator("list_applications")
        list_ingestion_jobs_paginator: ListIngestionJobsPaginator = client.get_paginator("list_ingestion_jobs")
        list_ingestion_streams_paginator: ListIngestionStreamsPaginator = client.get_paginator("list_ingestion_streams")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    ListApplicationsRequestPaginateTypeDef,
    ListApplicationsResponseTypeDef,
    ListIngestionJobsRequestPaginateTypeDef,
    ListIngestionJobsResponseTypeDef,
    ListIngestionStreamsRequestPaginateTypeDef,
    ListIngestionStreamsResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "ListApplicationsPaginator",
    "ListIngestionJobsPaginator",
    "ListIngestionStreamsPaginator",
)


if TYPE_CHECKING:
    _ListApplicationsPaginatorBase = AioPaginator[ListApplicationsResponseTypeDef]
else:
    _ListApplicationsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListApplicationsPaginator(_ListApplicationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearch/paginator/ListApplications.html#OpenSearchService.Paginator.ListApplications)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearch/paginators/#listapplicationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListApplicationsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListApplicationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearch/paginator/ListApplications.html#OpenSearchService.Paginator.ListApplications.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearch/paginators/#listapplicationspaginator)
        """


if TYPE_CHECKING:
    _ListIngestionJobsPaginatorBase = AioPaginator[ListIngestionJobsResponseTypeDef]
else:
    _ListIngestionJobsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListIngestionJobsPaginator(_ListIngestionJobsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearch/paginator/ListIngestionJobs.html#OpenSearchService.Paginator.ListIngestionJobs)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearch/paginators/#listingestionjobspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListIngestionJobsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListIngestionJobsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearch/paginator/ListIngestionJobs.html#OpenSearchService.Paginator.ListIngestionJobs.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearch/paginators/#listingestionjobspaginator)
        """


if TYPE_CHECKING:
    _ListIngestionStreamsPaginatorBase = AioPaginator[ListIngestionStreamsResponseTypeDef]
else:
    _ListIngestionStreamsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListIngestionStreamsPaginator(_ListIngestionStreamsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearch/paginator/ListIngestionStreams.html#OpenSearchService.Paginator.ListIngestionStreams)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearch/paginators/#listingestionstreamspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListIngestionStreamsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListIngestionStreamsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearch/paginator/ListIngestionStreams.html#OpenSearchService.Paginator.ListIngestionStreams.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearch/paginators/#listingestionstreamspaginator)
        """
