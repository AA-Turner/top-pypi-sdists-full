"""
Main interface for s3tables service.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_s3tables/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_s3tables import (
        Client,
        ListNamespacesPaginator,
        ListStorageLensConfigurationsPaginator,
        ListTableBucketsPaginator,
        ListTableMigrationsPaginator,
        ListTablesPaginator,
        S3TablesClient,
    )

    session = Session()
    client: S3TablesClient = session.client("s3tables")

    list_namespaces_paginator: ListNamespacesPaginator = client.get_paginator("list_namespaces")
    list_storage_lens_configurations_paginator: ListStorageLensConfigurationsPaginator = client.get_paginator("list_storage_lens_configurations")
    list_table_buckets_paginator: ListTableBucketsPaginator = client.get_paginator("list_table_buckets")
    list_table_migrations_paginator: ListTableMigrationsPaginator = client.get_paginator("list_table_migrations")
    list_tables_paginator: ListTablesPaginator = client.get_paginator("list_tables")
    ```
"""

from .client import S3TablesClient
from .paginator import (
    ListNamespacesPaginator,
    ListStorageLensConfigurationsPaginator,
    ListTableBucketsPaginator,
    ListTableMigrationsPaginator,
    ListTablesPaginator,
)

Client = S3TablesClient


__all__ = (
    "Client",
    "ListNamespacesPaginator",
    "ListStorageLensConfigurationsPaginator",
    "ListTableBucketsPaginator",
    "ListTableMigrationsPaginator",
    "ListTablesPaginator",
    "S3TablesClient",
)
