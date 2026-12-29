"""
Type annotations for kiro-admin service Client.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_kiro_admin.client import KiroAdminClient

    session = Session()
    client: KiroAdminClient = session.client("kiro-admin")
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from typing import Any, overload

from botocore.client import BaseClient, ClientMeta
from botocore.errorfactory import BaseClientExceptions
from botocore.exceptions import ClientError as BotocoreClientError

from .paginator import (
    ListAssignmentsPaginator,
    ListCreditPurchasesPaginator,
    ListGroupsPaginator,
    ListProfilesPaginator,
    ListUsageLimitsPaginator,
    ListUsersPaginator,
)
from .type_defs import (
    BatchDescribeGroupsRequestTypeDef,
    BatchDescribeGroupsResponseTypeDef,
    BatchDescribeUsersRequestTypeDef,
    BatchDescribeUsersResponseTypeDef,
    CreateAssignmentRequestTypeDef,
    CreateProfileRequestTypeDef,
    CreateProfileResponseTypeDef,
    DeleteAssignmentRequestTypeDef,
    DeleteProfileRequestTypeDef,
    GetPaymentModelEligibilityResponseTypeDef,
    ListAssignmentsRequestTypeDef,
    ListAssignmentsResponseTypeDef,
    ListCreditPurchasesRequestTypeDef,
    ListCreditPurchasesResponseTypeDef,
    ListGroupsRequestTypeDef,
    ListGroupsResponseTypeDef,
    ListProfilesRequestTypeDef,
    ListProfilesResponseTypeDef,
    ListUsageLimitsRequestTypeDef,
    ListUsageLimitsResponseTypeDef,
    ListUsersRequestTypeDef,
    ListUsersResponseTypeDef,
    SetUsageLimitRequestTypeDef,
    SetUsageLimitResponseTypeDef,
    UpdateAssignmentRequestTypeDef,
    UpdateProfileRequestTypeDef,
    UpdateProfileResponseTypeDef,
)
from .waiter import ProfileActiveWaiter

if sys.version_info >= (3, 12):
    from typing import Literal, Unpack
else:
    from typing_extensions import Literal, Unpack


__all__ = ("KiroAdminClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    ThrottlingException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class KiroAdminClient(BaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin.html#KiroAdmin.Client)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        KiroAdminClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin.html#KiroAdmin.Client)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/can_paginate.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#can_paginate)
        """

    def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/generate_presigned_url.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#generate_presigned_url)
        """

    def batch_describe_groups(
        self, **kwargs: Unpack[BatchDescribeGroupsRequestTypeDef]
    ) -> BatchDescribeGroupsResponseTypeDef:
        """
        Returns details for up to 50 groups in the external identity provider connected
        to your Kiro profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/batch_describe_groups.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#batch_describe_groups)
        """

    def batch_describe_users(
        self, **kwargs: Unpack[BatchDescribeUsersRequestTypeDef]
    ) -> BatchDescribeUsersResponseTypeDef:
        """
        Returns details for up to 50 users in the external identity provider connected
        to your Kiro profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/batch_describe_users.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#batch_describe_users)
        """

    def create_assignment(self, **kwargs: Unpack[CreateAssignmentRequestTypeDef]) -> dict[str, Any]:
        """
        Subscribes a user or group to a Kiro subscription tier, or adds a user or group
        to your account's credit pool.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/create_assignment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#create_assignment)
        """

    def create_profile(
        self, **kwargs: Unpack[CreateProfileRequestTypeDef]
    ) -> CreateProfileResponseTypeDef:
        """
        Creates a Kiro profile, which you can then use to give the users and groups of
        an identity source access to Kiro.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/create_profile.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#create_profile)
        """

    def delete_assignment(self, **kwargs: Unpack[DeleteAssignmentRequestTypeDef]) -> dict[str, Any]:
        """
        Unsubscribes a user or group from Kiro, or removes them from the credit pool
        when <code>subscriptionType</code> is <code>CREDIT_POOL</code>.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/delete_assignment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#delete_assignment)
        """

    def delete_profile(self, **kwargs: Unpack[DeleteProfileRequestTypeDef]) -> dict[str, Any]:
        """
        Deletes a Kiro profile, its subscriptions and credit pool, and, for a profile
        that uses IAM Identity Center, the application that Kiro created for it.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/delete_profile.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#delete_profile)
        """

    def get_payment_model_eligibility(self) -> GetPaymentModelEligibilityResponseTypeDef:
        """
        Returns whether your account uses, or would use, a prepaid or postpaid credit
        pool.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/get_payment_model_eligibility.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#get_payment_model_eligibility)
        """

    def list_assignments(
        self, **kwargs: Unpack[ListAssignmentsRequestTypeDef]
    ) -> ListAssignmentsResponseTypeDef:
        """
        Lists the users and groups subscribed to a Kiro tier, or the users and groups
        in your account's credit pool.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/list_assignments.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#list_assignments)
        """

    def list_credit_purchases(
        self, **kwargs: Unpack[ListCreditPurchasesRequestTypeDef]
    ) -> ListCreditPurchasesResponseTypeDef:
        """
        Lists the credit purchases for the credit pool.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/list_credit_purchases.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#list_credit_purchases)
        """

    def list_groups(self, **kwargs: Unpack[ListGroupsRequestTypeDef]) -> ListGroupsResponseTypeDef:
        """
        Lists the groups in the external identity provider connected to your Kiro
        profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/list_groups.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#list_groups)
        """

    def list_profiles(
        self, **kwargs: Unpack[ListProfilesRequestTypeDef]
    ) -> ListProfilesResponseTypeDef:
        """
        Lists one or more Kiro profiles that you have created.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/list_profiles.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#list_profiles)
        """

    def list_usage_limits(
        self, **kwargs: Unpack[ListUsageLimitsRequestTypeDef]
    ) -> ListUsageLimitsResponseTypeDef:
        """
        Lists the credit usage limits set for the credit pool, its groups, and its
        users.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/list_usage_limits.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#list_usage_limits)
        """

    def list_users(self, **kwargs: Unpack[ListUsersRequestTypeDef]) -> ListUsersResponseTypeDef:
        """
        Lists the users in the external identity provider connected to your Kiro
        profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/list_users.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#list_users)
        """

    def set_usage_limit(
        self, **kwargs: Unpack[SetUsageLimitRequestTypeDef]
    ) -> SetUsageLimitResponseTypeDef:
        """
        Sets or removes a credit usage limit for the credit pool, a group, or a user.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/set_usage_limit.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#set_usage_limit)
        """

    def update_assignment(self, **kwargs: Unpack[UpdateAssignmentRequestTypeDef]) -> dict[str, Any]:
        """
        Changes the Kiro subscription tier of a user or group that already has a Kiro
        subscription.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/update_assignment.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#update_assignment)
        """

    def update_profile(
        self, **kwargs: Unpack[UpdateProfileRequestTypeDef]
    ) -> UpdateProfileResponseTypeDef:
        """
        Updates the name, description, code reference configuration, or encryption key
        of a Kiro profile.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/update_profile.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#update_profile)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_assignments"]
    ) -> ListAssignmentsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_credit_purchases"]
    ) -> ListCreditPurchasesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_groups"]
    ) -> ListGroupsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_profiles"]
    ) -> ListProfilesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_usage_limits"]
    ) -> ListUsageLimitsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_users"]
    ) -> ListUsersPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#get_paginator)
        """

    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["profile_active"]
    ) -> ProfileActiveWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/kiro-admin/client/get_waiter.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_kiro_admin/client/#get_waiter)
        """
