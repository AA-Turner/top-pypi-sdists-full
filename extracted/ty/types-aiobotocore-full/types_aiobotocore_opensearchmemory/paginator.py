"""
Type annotations for opensearchmemory service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchmemory/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_opensearchmemory.client import OpenSearchMemoryClient
    from types_aiobotocore_opensearchmemory.paginator import (
        ListEventsPaginator,
        ListMemoriesPaginator,
        ListSpacesPaginator,
        SearchEventsPaginator,
        SearchMemoriesPaginator,
    )

    session = get_session()
    with session.create_client("opensearchmemory") as client:
        client: OpenSearchMemoryClient

        list_events_paginator: ListEventsPaginator = client.get_paginator("list_events")
        list_memories_paginator: ListMemoriesPaginator = client.get_paginator("list_memories")
        list_spaces_paginator: ListSpacesPaginator = client.get_paginator("list_spaces")
        search_events_paginator: SearchEventsPaginator = client.get_paginator("search_events")
        search_memories_paginator: SearchMemoriesPaginator = client.get_paginator("search_memories")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    ListEventsInputPaginateTypeDef,
    ListEventsOutputTypeDef,
    ListMemoriesInputPaginateTypeDef,
    ListMemoriesOutputTypeDef,
    ListSpacesRequestPaginateTypeDef,
    ListSpacesResponseTypeDef,
    SearchEventsInputPaginateTypeDef,
    SearchEventsOutputTypeDef,
    SearchMemoriesInputPaginateTypeDef,
    SearchMemoriesOutputTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "ListEventsPaginator",
    "ListMemoriesPaginator",
    "ListSpacesPaginator",
    "SearchEventsPaginator",
    "SearchMemoriesPaginator",
)


if TYPE_CHECKING:
    _ListEventsPaginatorBase = AioPaginator[ListEventsOutputTypeDef]
else:
    _ListEventsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListEventsPaginator(_ListEventsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearchmemory/paginator/ListEvents.html#OpenSearchMemory.Paginator.ListEvents)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchmemory/paginators/#listeventspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListEventsInputPaginateTypeDef]
    ) -> AioPageIterator[ListEventsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearchmemory/paginator/ListEvents.html#OpenSearchMemory.Paginator.ListEvents.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchmemory/paginators/#listeventspaginator)
        """


if TYPE_CHECKING:
    _ListMemoriesPaginatorBase = AioPaginator[ListMemoriesOutputTypeDef]
else:
    _ListMemoriesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListMemoriesPaginator(_ListMemoriesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearchmemory/paginator/ListMemories.html#OpenSearchMemory.Paginator.ListMemories)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchmemory/paginators/#listmemoriespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListMemoriesInputPaginateTypeDef]
    ) -> AioPageIterator[ListMemoriesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearchmemory/paginator/ListMemories.html#OpenSearchMemory.Paginator.ListMemories.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchmemory/paginators/#listmemoriespaginator)
        """


if TYPE_CHECKING:
    _ListSpacesPaginatorBase = AioPaginator[ListSpacesResponseTypeDef]
else:
    _ListSpacesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListSpacesPaginator(_ListSpacesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearchmemory/paginator/ListSpaces.html#OpenSearchMemory.Paginator.ListSpaces)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchmemory/paginators/#listspacespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSpacesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListSpacesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearchmemory/paginator/ListSpaces.html#OpenSearchMemory.Paginator.ListSpaces.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchmemory/paginators/#listspacespaginator)
        """


if TYPE_CHECKING:
    _SearchEventsPaginatorBase = AioPaginator[SearchEventsOutputTypeDef]
else:
    _SearchEventsPaginatorBase = AioPaginator  # type: ignore[assignment]


class SearchEventsPaginator(_SearchEventsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearchmemory/paginator/SearchEvents.html#OpenSearchMemory.Paginator.SearchEvents)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchmemory/paginators/#searcheventspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[SearchEventsInputPaginateTypeDef]
    ) -> AioPageIterator[SearchEventsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearchmemory/paginator/SearchEvents.html#OpenSearchMemory.Paginator.SearchEvents.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchmemory/paginators/#searcheventspaginator)
        """


if TYPE_CHECKING:
    _SearchMemoriesPaginatorBase = AioPaginator[SearchMemoriesOutputTypeDef]
else:
    _SearchMemoriesPaginatorBase = AioPaginator  # type: ignore[assignment]


class SearchMemoriesPaginator(_SearchMemoriesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearchmemory/paginator/SearchMemories.html#OpenSearchMemory.Paginator.SearchMemories)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchmemory/paginators/#searchmemoriespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[SearchMemoriesInputPaginateTypeDef]
    ) -> AioPageIterator[SearchMemoriesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/opensearchmemory/paginator/SearchMemories.html#OpenSearchMemory.Paginator.SearchMemories.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchmemory/paginators/#searchmemoriespaginator)
        """
