"""
Main interface for opensearch service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_opensearch/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_opensearch import (
        Client,
        ListApplicationsPaginator,
        ListIngestionJobsPaginator,
        ListIngestionStreamsPaginator,
        OpenSearchServiceClient,
    )

    session = get_session()
    async with session.create_client("opensearch") as client:
        client: OpenSearchServiceClient
        ...


    list_applications_paginator: ListApplicationsPaginator = client.get_paginator("list_applications")
    list_ingestion_jobs_paginator: ListIngestionJobsPaginator = client.get_paginator("list_ingestion_jobs")
    list_ingestion_streams_paginator: ListIngestionStreamsPaginator = client.get_paginator("list_ingestion_streams")
    ```
"""

from .client import OpenSearchServiceClient
from .paginator import (
    ListApplicationsPaginator,
    ListIngestionJobsPaginator,
    ListIngestionStreamsPaginator,
)

Client = OpenSearchServiceClient


__all__ = (
    "Client",
    "ListApplicationsPaginator",
    "ListIngestionJobsPaginator",
    "ListIngestionStreamsPaginator",
    "OpenSearchServiceClient",
)
