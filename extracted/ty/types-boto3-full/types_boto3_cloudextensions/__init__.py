"""
Main interface for cloudextensions service.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_cloudextensions import (
        Client,
        CloudExtensionsClient,
        ListExtensionVersionsPaginator,
        ListExtensionsPaginator,
        ListProfileEntriesPaginator,
        ListProfilesPaginator,
    )

    session = Session()
    client: CloudExtensionsClient = session.client("cloudextensions")

    list_extension_versions_paginator: ListExtensionVersionsPaginator = client.get_paginator("list_extension_versions")
    list_extensions_paginator: ListExtensionsPaginator = client.get_paginator("list_extensions")
    list_profile_entries_paginator: ListProfileEntriesPaginator = client.get_paginator("list_profile_entries")
    list_profiles_paginator: ListProfilesPaginator = client.get_paginator("list_profiles")
    ```
"""

from .client import CloudExtensionsClient
from .paginator import (
    ListExtensionsPaginator,
    ListExtensionVersionsPaginator,
    ListProfileEntriesPaginator,
    ListProfilesPaginator,
)

Client = CloudExtensionsClient


__all__ = (
    "Client",
    "CloudExtensionsClient",
    "ListExtensionVersionsPaginator",
    "ListExtensionsPaginator",
    "ListProfileEntriesPaginator",
    "ListProfilesPaginator",
)
