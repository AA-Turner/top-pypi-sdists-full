"""
Main interface for coda service.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_coda/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_coda import (
        CODAClient,
        Client,
        ListAccessGroupsPaginator,
        ListCapabilitiesPaginator,
        ListCapabilityGrantsPaginator,
        ListDelegationsPaginator,
        ListLinkedAccountsPaginator,
        ListPackagesPaginator,
    )

    session = Session()
    client: CODAClient = session.client("coda")

    list_access_groups_paginator: ListAccessGroupsPaginator = client.get_paginator("list_access_groups")
    list_capabilities_paginator: ListCapabilitiesPaginator = client.get_paginator("list_capabilities")
    list_capability_grants_paginator: ListCapabilityGrantsPaginator = client.get_paginator("list_capability_grants")
    list_delegations_paginator: ListDelegationsPaginator = client.get_paginator("list_delegations")
    list_linked_accounts_paginator: ListLinkedAccountsPaginator = client.get_paginator("list_linked_accounts")
    list_packages_paginator: ListPackagesPaginator = client.get_paginator("list_packages")
    ```
"""

from .client import CODAClient
from .paginator import (
    ListAccessGroupsPaginator,
    ListCapabilitiesPaginator,
    ListCapabilityGrantsPaginator,
    ListDelegationsPaginator,
    ListLinkedAccountsPaginator,
    ListPackagesPaginator,
)

Client = CODAClient


__all__ = (
    "CODAClient",
    "Client",
    "ListAccessGroupsPaginator",
    "ListCapabilitiesPaginator",
    "ListCapabilityGrantsPaginator",
    "ListDelegationsPaginator",
    "ListLinkedAccountsPaginator",
    "ListPackagesPaginator",
)
