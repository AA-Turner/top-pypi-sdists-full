"""
Type annotations for agent-discovery service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_discovery/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_agent_discovery.client import AgentDiscoveryClient
    from types_aiobotocore_agent_discovery.paginator import (
        SearchPublicRecordsPaginator,
    )

    session = get_session()
    with session.create_client("agent-discovery") as client:
        client: AgentDiscoveryClient

        search_public_records_paginator: SearchPublicRecordsPaginator = client.get_paginator("search_public_records")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    SearchPublicRecordsRequestPaginateTypeDef,
    SearchPublicRecordsResponsePaginatorTypeDef,
    SearchPublicRecordsResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = ("SearchPublicRecordsPaginator",)


if TYPE_CHECKING:
    _SearchPublicRecordsPaginatorBase = AioPaginator[SearchPublicRecordsResponseTypeDef]
else:
    _SearchPublicRecordsPaginatorBase = AioPaginator  # type: ignore[assignment]


class SearchPublicRecordsPaginator(_SearchPublicRecordsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-discovery/paginator/SearchPublicRecords.html#AgentDiscovery.Paginator.SearchPublicRecords)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_discovery/paginators/#searchpublicrecordspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[SearchPublicRecordsRequestPaginateTypeDef]
    ) -> AioPageIterator[SearchPublicRecordsResponsePaginatorTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/agent-discovery/paginator/SearchPublicRecords.html#AgentDiscovery.Paginator.SearchPublicRecords.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_agent_discovery/paginators/#searchpublicrecordspaginator)
        """
