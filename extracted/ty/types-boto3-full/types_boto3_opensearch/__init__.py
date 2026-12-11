"""
Main interface for opensearch service.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_opensearch/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_opensearch import (
        Client,
        ListApplicationsPaginator,
        ListIngestionJobsPaginator,
        ListIngestionStreamsPaginator,
        OpenSearchServiceClient,
    )

    session = Session()
    client: OpenSearchServiceClient = session.client("opensearch")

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
