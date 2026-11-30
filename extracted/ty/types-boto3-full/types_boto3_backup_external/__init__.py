"""
Main interface for backup-external service.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_backup_external import (
        BackupExternalClient,
        Client,
        ListAppliancesPaginator,
        ListDisksPaginator,
        ListNodesPaginator,
        ListResourceProvidersPaginator,
        ListResourceTargetsPaginator,
    )

    session = Session()
    client: BackupExternalClient = session.client("backup-external")

    list_appliances_paginator: ListAppliancesPaginator = client.get_paginator("list_appliances")
    list_disks_paginator: ListDisksPaginator = client.get_paginator("list_disks")
    list_nodes_paginator: ListNodesPaginator = client.get_paginator("list_nodes")
    list_resource_providers_paginator: ListResourceProvidersPaginator = client.get_paginator("list_resource_providers")
    list_resource_targets_paginator: ListResourceTargetsPaginator = client.get_paginator("list_resource_targets")
    ```
"""

from .client import BackupExternalClient
from .paginator import (
    ListAppliancesPaginator,
    ListDisksPaginator,
    ListNodesPaginator,
    ListResourceProvidersPaginator,
    ListResourceTargetsPaginator,
)

Client = BackupExternalClient


__all__ = (
    "BackupExternalClient",
    "Client",
    "ListAppliancesPaginator",
    "ListDisksPaginator",
    "ListNodesPaginator",
    "ListResourceProvidersPaginator",
    "ListResourceTargetsPaginator",
)
