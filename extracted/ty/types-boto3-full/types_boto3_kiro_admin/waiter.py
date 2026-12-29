"""
Type annotations for kiro-admin service client waiters.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/waiters/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session

    from types_boto3_kiro_admin.client import KiroAdminClient
    from types_boto3_kiro_admin.waiter import (
        ProfileActiveWaiter,
    )

    session = Session()
    client: KiroAdminClient = session.client("kiro-admin")

    profile_active_waiter: ProfileActiveWaiter = client.get_waiter("profile_active")
    ```
"""

from __future__ import annotations

import sys

from botocore.waiter import Waiter

from .type_defs import ListProfilesRequestWaitTypeDef

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = ("ProfileActiveWaiter",)


class ProfileActiveWaiter(Waiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/waiter/ProfileActive.html#KiroAdmin.Waiter.ProfileActive)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/waiters/#profileactivewaiter)
    """

    def wait(  # type: ignore[override]
        self, **kwargs: Unpack[ListProfilesRequestWaitTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/waiter/ProfileActive.html#KiroAdmin.Waiter.ProfileActive.wait)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/waiters/#profileactivewaiter)
        """
