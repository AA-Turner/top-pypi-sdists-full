"""
Type annotations for signin service Client.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_signin.client import SignInServiceClient

    session = get_session()
    async with session.create_client("signin") as client:
        client: SignInServiceClient
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from types import TracebackType
from typing import Any, overload

from aiobotocore.client import AioBaseClient
from botocore.client import ClientMeta
from botocore.errorfactory import BaseClientExceptions
from botocore.exceptions import ClientError as BotocoreClientError

from .paginator import ListResourcePermissionStatementsPaginator, ListSessionsPaginator
from .type_defs import (
    BatchRevokeSessionsInputTypeDef,
    BatchRevokeSessionsOutputTypeDef,
    CreateBearerTokenRequestTypeDef,
    CreateBearerTokenResponseTypeDef,
    CreateOAuth2TokenRequestTypeDef,
    CreateOAuth2TokenResponseTypeDef,
    CreateOAuth2TokenWithIAMRequestTypeDef,
    CreateOAuth2TokenWithIAMResponseTypeDef,
    CreateOAuth2TokenWithTokenExchangeRequestTypeDef,
    CreateOAuth2TokenWithTokenExchangeResponseTypeDef,
    DeleteConsoleAuthorizationConfigurationInputTypeDef,
    DeleteConsoleAuthorizationConfigurationOutputTypeDef,
    DeleteResourcePermissionStatementInputTypeDef,
    GetConsoleAuthorizationConfigurationInputTypeDef,
    GetConsoleAuthorizationConfigurationOutputTypeDef,
    GetResourcePolicyOutputTypeDef,
    GetSessionInputTypeDef,
    GetSessionOutputTypeDef,
    IntrospectOAuth2TokenWithIAMRequestTypeDef,
    IntrospectOAuth2TokenWithIAMResponseTypeDef,
    ListResourcePermissionStatementsInputTypeDef,
    ListResourcePermissionStatementsOutputTypeDef,
    ListSessionsInputTypeDef,
    ListSessionsOutputTypeDef,
    PutConsoleAuthorizationConfigurationInputTypeDef,
    PutConsoleAuthorizationConfigurationOutputTypeDef,
    PutResourcePermissionStatementInputTypeDef,
    PutResourcePermissionStatementOutputTypeDef,
    RevokeOAuth2TokenWithIAMRequestTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Literal, Self, Unpack
else:
    from typing_extensions import Literal, Self, Unpack


__all__ = ("SignInServiceClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    InvalidGrantException: type[BotocoreClientError]
    InvalidScopeException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    ServiceQuotaExceededException: type[BotocoreClientError]
    ServiceUnavailableException: type[BotocoreClientError]
    TooManyRequestsError: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class SignInServiceClient(AioBaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin.html#SignInService.Client)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        SignInServiceClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin.html#SignInService.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin/client/can_paginate.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/#can_paginate)
        """

    async def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin/client/generate_presigned_url.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/#generate_presigned_url)
        """

    async def batch_revoke_sessions(
        self, **kwargs: Unpack[BatchRevokeSessionsInputTypeDef]
    ) -> BatchRevokeSessionsOutputTypeDef:
        """
        Revokes up to five sign-in sessions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin/client/batch_revoke_sessions.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/#batch_revoke_sessions)
        """

    async def create_bearer_token(
        self, **kwargs: Unpack[CreateBearerTokenRequestTypeDef]
    ) -> CreateBearerTokenResponseTypeDef:
        """
        Creates a bearer token that represents your IAM credentials and can be used to
        access a supported AWS service.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin/client/create_bearer_token.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/#create_bearer_token)
        """

    async def create_oauth2_token(
        self, **kwargs: Unpack[CreateOAuth2TokenRequestTypeDef]
    ) -> CreateOAuth2TokenResponseTypeDef:
        """
        Exchanges an authorization code or refresh token for an OAuth 2.0 access token
        and refresh token.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin/client/create_oauth2_token.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/#create_oauth2_token)
        """

    async def create_oauth2_token_with_iam(
        self, **kwargs: Unpack[CreateOAuth2TokenWithIAMRequestTypeDef]
    ) -> CreateOAuth2TokenWithIAMResponseTypeDef:
        """
        Exchanges client credentials for an OAuth 2.0 access token scoped to a
        resource, which you can use to access AWS services from applications.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin/client/create_oauth2_token_with_iam.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/#create_oauth2_token_with_iam)
        """

    async def create_o_auth2_token_with_token_exchange(
        self, **kwargs: Unpack[CreateOAuth2TokenWithTokenExchangeRequestTypeDef]
    ) -> CreateOAuth2TokenWithTokenExchangeResponseTypeDef:
        """
        Exchanges a supported token for an OAuth 2.0 access token scoped to a resource,
        which you can use to access AWS services from applications.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin/client/create_o_auth2_token_with_token_exchange.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/#create_o_auth2_token_with_token_exchange)
        """

    async def delete_console_authorization_configuration(
        self, **kwargs: Unpack[DeleteConsoleAuthorizationConfigurationInputTypeDef]
    ) -> DeleteConsoleAuthorizationConfigurationOutputTypeDef:
        """
        Delete console authorization configuration with automatic scope detection.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin/client/delete_console_authorization_configuration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/#delete_console_authorization_configuration)
        """

    async def delete_resource_permission_statement(
        self, **kwargs: Unpack[DeleteResourcePermissionStatementInputTypeDef]
    ) -> dict[str, Any]:
        """
        Remove a permission statement from the account's SignIn resource-based policy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin/client/delete_resource_permission_statement.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/#delete_resource_permission_statement)
        """

    async def get_console_authorization_configuration(
        self, **kwargs: Unpack[GetConsoleAuthorizationConfigurationInputTypeDef]
    ) -> GetConsoleAuthorizationConfigurationOutputTypeDef:
        """
        Get console authorization configuration with automatic scope detection.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin/client/get_console_authorization_configuration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/#get_console_authorization_configuration)
        """

    async def get_resource_policy(self) -> GetResourcePolicyOutputTypeDef:
        """
        Retrieve the account's consolidated SignIn resource-based policy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin/client/get_resource_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/#get_resource_policy)
        """

    async def get_session(
        self, **kwargs: Unpack[GetSessionInputTypeDef]
    ) -> GetSessionOutputTypeDef:
        """
        Returns the details of a single sign-in session.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin/client/get_session.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/#get_session)
        """

    async def introspect_oauth2_token_with_iam(
        self, **kwargs: Unpack[IntrospectOAuth2TokenWithIAMRequestTypeDef]
    ) -> IntrospectOAuth2TokenWithIAMResponseTypeDef:
        """
        Inspects the metadata and active state of an OAuth 2.0 access token or refresh
        token.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin/client/introspect_oauth2_token_with_iam.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/#introspect_oauth2_token_with_iam)
        """

    async def list_resource_permission_statements(
        self, **kwargs: Unpack[ListResourcePermissionStatementsInputTypeDef]
    ) -> ListResourcePermissionStatementsOutputTypeDef:
        """
        Retrieve all permission statements in the account's SignIn resource-based
        policy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin/client/list_resource_permission_statements.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/#list_resource_permission_statements)
        """

    async def list_sessions(
        self, **kwargs: Unpack[ListSessionsInputTypeDef]
    ) -> ListSessionsOutputTypeDef:
        """
        Lists sign-in sessions for an IAM identity in your account.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin/client/list_sessions.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/#list_sessions)
        """

    async def put_console_authorization_configuration(
        self, **kwargs: Unpack[PutConsoleAuthorizationConfigurationInputTypeDef]
    ) -> PutConsoleAuthorizationConfigurationOutputTypeDef:
        """
        Enable console authorization configuration with automatic scope detection.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin/client/put_console_authorization_configuration.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/#put_console_authorization_configuration)
        """

    async def put_resource_permission_statement(
        self, **kwargs: Unpack[PutResourcePermissionStatementInputTypeDef]
    ) -> PutResourcePermissionStatementOutputTypeDef:
        """
        Create a permission statement in the account's SignIn resource-based policy.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin/client/put_resource_permission_statement.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/#put_resource_permission_statement)
        """

    async def revoke_oauth2_token_with_iam(
        self, **kwargs: Unpack[RevokeOAuth2TokenWithIAMRequestTypeDef]
    ) -> dict[str, Any]:
        """
        Revokes an OAuth 2.0 refresh token and its associated token chain.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin/client/revoke_oauth2_token_with_iam.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/#revoke_oauth2_token_with_iam)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_resource_permission_statements"]
    ) -> ListResourcePermissionStatementsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_sessions"]
    ) -> ListSessionsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/#get_paginator)
        """

    async def __aenter__(self) -> Self:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin.html#SignInService.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/)
        """

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/signin.html#SignInService.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_signin/client/)
        """
