"""
Type annotations for credentialbroker service Client.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_credentialbroker.client import CredentialBrokerClient

    session = Session()
    client: CredentialBrokerClient = session.client("credentialbroker")
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from typing import Any

from botocore.client import BaseClient, ClientMeta
from botocore.errorfactory import BaseClientExceptions
from botocore.exceptions import ClientError as BotocoreClientError

from .type_defs import (
    CompleteOAuthSessionBindingRequestTypeDef,
    CompleteOAuthSessionBindingResponseTypeDef,
    GetApiKeyRequestTypeDef,
    GetApiKeyResponseTypeDef,
    GetOAuthTokenRequestTypeDef,
    GetOAuthTokenResponseTypeDef,
    StartOAuthSessionRequestTypeDef,
    StartOAuthSessionResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = ("CredentialBrokerClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    ServiceQuotaExceededException: type[BotocoreClientError]
    ServiceUnavailableException: type[BotocoreClientError]
    ThrottlingException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class CredentialBrokerClient(BaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker.html#CredentialBroker.Client)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        CredentialBrokerClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker.html#CredentialBroker.Client)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker/client/can_paginate.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker/client/#can_paginate)
        """

    def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker/client/generate_presigned_url.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker/client/#generate_presigned_url)
        """

    def complete_o_auth_session_binding(
        self, **kwargs: Unpack[CompleteOAuthSessionBindingRequestTypeDef]
    ) -> CompleteOAuthSessionBindingResponseTypeDef:
        """
        Completes a consent session.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker/client/complete_o_auth_session_binding.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker/client/#complete_o_auth_session_binding)
        """

    def get_api_key(self, **kwargs: Unpack[GetApiKeyRequestTypeDef]) -> GetApiKeyResponseTypeDef:
        """
        Retrieves the API key held by an API key credential provider.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker/client/get_api_key.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker/client/#get_api_key)
        """

    def get_o_auth_token(
        self, **kwargs: Unpack[GetOAuthTokenRequestTypeDef]
    ) -> GetOAuthTokenResponseTypeDef:
        """
        Retrieves an OAuth access token from a credential provider.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker/client/get_o_auth_token.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker/client/#get_o_auth_token)
        """

    def start_o_auth_session(
        self, **kwargs: Unpack[StartOAuthSessionRequestTypeDef]
    ) -> StartOAuthSessionResponseTypeDef:
        """
        Starts a consent session so an end user can authorize the broker to obtain
        tokens on their behalf.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker/client/start_o_auth_session.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker/client/#start_o_auth_session)
        """
