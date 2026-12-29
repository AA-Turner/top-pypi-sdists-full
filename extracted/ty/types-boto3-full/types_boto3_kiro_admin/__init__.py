"""
Main interface for kiro-admin service.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_kiro_admin import (
        Client,
        KiroAdminClient,
        ListAssignmentsPaginator,
        ListCreditPurchasesPaginator,
        ListGroupsPaginator,
        ListProfilesPaginator,
        ListUsageLimitsPaginator,
        ListUsersPaginator,
        ProfileActiveWaiter,
    )

    session = Session()
    client: KiroAdminClient = session.client("kiro-admin")

    profile_active_waiter: ProfileActiveWaiter = client.get_waiter("profile_active")

    list_assignments_paginator: ListAssignmentsPaginator = client.get_paginator("list_assignments")
    list_credit_purchases_paginator: ListCreditPurchasesPaginator = client.get_paginator("list_credit_purchases")
    list_groups_paginator: ListGroupsPaginator = client.get_paginator("list_groups")
    list_profiles_paginator: ListProfilesPaginator = client.get_paginator("list_profiles")
    list_usage_limits_paginator: ListUsageLimitsPaginator = client.get_paginator("list_usage_limits")
    list_users_paginator: ListUsersPaginator = client.get_paginator("list_users")
    ```
"""

from .client import KiroAdminClient
from .paginator import (
    ListAssignmentsPaginator,
    ListCreditPurchasesPaginator,
    ListGroupsPaginator,
    ListProfilesPaginator,
    ListUsageLimitsPaginator,
    ListUsersPaginator,
)
from .waiter import ProfileActiveWaiter

Client = KiroAdminClient


__all__ = (
    "Client",
    "KiroAdminClient",
    "ListAssignmentsPaginator",
    "ListCreditPurchasesPaginator",
    "ListGroupsPaginator",
    "ListProfilesPaginator",
    "ListUsageLimitsPaginator",
    "ListUsersPaginator",
    "ProfileActiveWaiter",
)
