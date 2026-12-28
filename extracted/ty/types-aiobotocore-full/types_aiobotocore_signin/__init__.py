"""
Main interface for signin service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_signin import (
        Client,
        ListResourcePermissionStatementsPaginator,
        ListSessionsPaginator,
        SignInServiceClient,
    )

    session = get_session()
    async with session.create_client("signin") as client:
        client: SignInServiceClient
        ...


    list_resource_permission_statements_paginator: ListResourcePermissionStatementsPaginator = client.get_paginator("list_resource_permission_statements")
    list_sessions_paginator: ListSessionsPaginator = client.get_paginator("list_sessions")
    ```
"""

from .client import SignInServiceClient
from .paginator import ListResourcePermissionStatementsPaginator, ListSessionsPaginator

Client = SignInServiceClient


__all__ = (
    "Client",
    "ListResourcePermissionStatementsPaginator",
    "ListSessionsPaginator",
    "SignInServiceClient",
)
