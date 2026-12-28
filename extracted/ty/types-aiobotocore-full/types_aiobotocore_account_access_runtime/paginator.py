"""
Type annotations for account-access-runtime service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_account_access_runtime/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_account_access_runtime.client import AccountAccessRuntimeClient
    from types_aiobotocore_account_access_runtime.paginator import (
        ListRolesPaginator,
    )

    session = get_session()
    with session.create_client("account-access-runtime") as client:
        client: AccountAccessRuntimeClient

        list_roles_paginator: ListRolesPaginator = client.get_paginator("list_roles")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import ListRolesRequestPaginateTypeDef, ListRolesResponseTypeDef

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = ("ListRolesPaginator",)


if TYPE_CHECKING:
    _ListRolesPaginatorBase = AioPaginator[ListRolesResponseTypeDef]
else:
    _ListRolesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListRolesPaginator(_ListRolesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/account-access-runtime/paginator/ListRoles.html#AccountAccessRuntime.Paginator.ListRoles)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_account_access_runtime/paginators/#listrolespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListRolesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListRolesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/account-access-runtime/paginator/ListRoles.html#AccountAccessRuntime.Paginator.ListRoles.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_account_access_runtime/paginators/#listrolespaginator)
        """
