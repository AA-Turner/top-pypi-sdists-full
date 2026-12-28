"""
Main interface for backup-external service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_backup_external/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_backup_external import (
        BackupExternalClient,
        Client,
        ListAppliancesPaginator,
        ListDisksPaginator,
        ListNodesPaginator,
        ListResourceProvidersPaginator,
        ListResourceTargetsPaginator,
    )

    session = get_session()
    async with session.create_client("backup-external") as client:
        client: BackupExternalClient
        ...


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
