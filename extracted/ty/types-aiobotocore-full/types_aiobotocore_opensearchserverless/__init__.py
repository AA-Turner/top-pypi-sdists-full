"""
Main interface for opensearchserverless service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearchserverless/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_opensearchserverless import (
        Client,
        ListIngestionJobsPaginator,
        ListIngestionStreamsPaginator,
        OpenSearchServiceServerlessClient,
    )

    session = get_session()
    async with session.create_client("opensearchserverless") as client:
        client: OpenSearchServiceServerlessClient
        ...


    list_ingestion_jobs_paginator: ListIngestionJobsPaginator = client.get_paginator("list_ingestion_jobs")
    list_ingestion_streams_paginator: ListIngestionStreamsPaginator = client.get_paginator("list_ingestion_streams")
    ```
"""

from .client import OpenSearchServiceServerlessClient
from .paginator import ListIngestionJobsPaginator, ListIngestionStreamsPaginator

Client = OpenSearchServiceServerlessClient


__all__ = (
    "Client",
    "ListIngestionJobsPaginator",
    "ListIngestionStreamsPaginator",
    "OpenSearchServiceServerlessClient",
)
