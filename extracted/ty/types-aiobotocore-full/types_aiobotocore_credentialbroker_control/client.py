"""
Type annotations for credentialbroker-control service Client.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_credentialbroker_control.client import CredentialBrokerControlClient

    session = get_session()
    async with session.create_client("credentialbroker-control") as client:
        client: CredentialBrokerControlClient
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

from .paginator import ListCredentialProviderPoolsPaginator, ListCredentialProvidersPaginator
from .type_defs import (
    CreateCredentialProviderPoolRequestTypeDef,
    CreateCredentialProviderPoolResponseTypeDef,
    CreateCredentialProviderRequestTypeDef,
    CreateCredentialProviderResponseTypeDef,
    DeleteCredentialProviderPoolRequestTypeDef,
    DeleteCredentialProviderPoolResponseTypeDef,
    DeleteCredentialProviderRequestTypeDef,
    DeleteCredentialProviderResponseTypeDef,
    GetCredentialProviderPoolRequestTypeDef,
    GetCredentialProviderPoolResponseTypeDef,
    GetCredentialProviderRequestTypeDef,
    GetCredentialProviderResponseTypeDef,
    ListCredentialProviderPoolsRequestTypeDef,
    ListCredentialProviderPoolsResponseTypeDef,
    ListCredentialProvidersRequestTypeDef,
    ListCredentialProvidersResponseTypeDef,
    ListTagsForResourceRequestTypeDef,
    ListTagsForResourceResponseTypeDef,
    TagResourceRequestTypeDef,
    UntagResourceRequestTypeDef,
    UpdateCredentialProviderPoolRequestTypeDef,
    UpdateCredentialProviderPoolResponseTypeDef,
    UpdateCredentialProviderRequestTypeDef,
    UpdateCredentialProviderResponseTypeDef,
)
from .waiter import (
    CredentialProviderDeletedWaiter,
    CredentialProviderPoolDeletedWaiter,
    CredentialProviderPoolReadyWaiter,
    CredentialProviderReadyWaiter,
)

if sys.version_info >= (3, 12):
    from typing import Literal, Self, Unpack
else:
    from typing_extensions import Literal, Self, Unpack


__all__ = ("CredentialBrokerControlClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    ServiceQuotaExceededException: type[BotocoreClientError]
    ThrottlingException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class CredentialBrokerControlClient(AioBaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control.html#CredentialBrokerControl.Client)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        CredentialBrokerControlClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control.html#CredentialBrokerControl.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/can_paginate.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#can_paginate)
        """

    async def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/generate_presigned_url.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#generate_presigned_url)
        """

    async def create_credential_provider(
        self, **kwargs: Unpack[CreateCredentialProviderRequestTypeDef]
    ) -> CreateCredentialProviderResponseTypeDef:
        """
        Creates a CredentialProvider under a parent CredentialProviderPool.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/create_credential_provider.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#create_credential_provider)
        """

    async def create_credential_provider_pool(
        self, **kwargs: Unpack[CreateCredentialProviderPoolRequestTypeDef]
    ) -> CreateCredentialProviderPoolResponseTypeDef:
        """
        Creates a CredentialProviderPool.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/create_credential_provider_pool.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#create_credential_provider_pool)
        """

    async def delete_credential_provider(
        self, **kwargs: Unpack[DeleteCredentialProviderRequestTypeDef]
    ) -> DeleteCredentialProviderResponseTypeDef:
        """
        Accepts an asynchronous request to delete a CredentialProvider of any provider
        type.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/delete_credential_provider.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#delete_credential_provider)
        """

    async def delete_credential_provider_pool(
        self, **kwargs: Unpack[DeleteCredentialProviderPoolRequestTypeDef]
    ) -> DeleteCredentialProviderPoolResponseTypeDef:
        """
        Deletes a CredentialProviderPool.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/delete_credential_provider_pool.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#delete_credential_provider_pool)
        """

    async def get_credential_provider(
        self, **kwargs: Unpack[GetCredentialProviderRequestTypeDef]
    ) -> GetCredentialProviderResponseTypeDef:
        """
        Retrieves a CredentialProvider of any provider type.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/get_credential_provider.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#get_credential_provider)
        """

    async def get_credential_provider_pool(
        self, **kwargs: Unpack[GetCredentialProviderPoolRequestTypeDef]
    ) -> GetCredentialProviderPoolResponseTypeDef:
        """
        Retrieves a CredentialProviderPool by identifier.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/get_credential_provider_pool.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#get_credential_provider_pool)
        """

    async def list_credential_provider_pools(
        self, **kwargs: Unpack[ListCredentialProviderPoolsRequestTypeDef]
    ) -> ListCredentialProviderPoolsResponseTypeDef:
        """
        Lists the CredentialProviderPools in your account, optionally filtered by name
        substring.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/list_credential_provider_pools.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#list_credential_provider_pools)
        """

    async def list_credential_providers(
        self, **kwargs: Unpack[ListCredentialProvidersRequestTypeDef]
    ) -> ListCredentialProvidersResponseTypeDef:
        """
        Lists the CredentialProviders in a pool, optionally filtered by name substring
        and provider type.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/list_credential_providers.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#list_credential_providers)
        """

    async def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceRequestTypeDef]
    ) -> ListTagsForResourceResponseTypeDef:
        """
        Lists the tags attached to a credential provider pool or a credential provider.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/list_tags_for_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#list_tags_for_resource)
        """

    async def tag_resource(self, **kwargs: Unpack[TagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Adds or replaces tags on a credential provider pool or a credential provider.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/tag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#tag_resource)
        """

    async def untag_resource(self, **kwargs: Unpack[UntagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Removes tags from a credential provider pool or a credential provider.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/untag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#untag_resource)
        """

    async def update_credential_provider(
        self, **kwargs: Unpack[UpdateCredentialProviderRequestTypeDef]
    ) -> UpdateCredentialProviderResponseTypeDef:
        """
        Updates a CredentialProvider asynchronously.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/update_credential_provider.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#update_credential_provider)
        """

    async def update_credential_provider_pool(
        self, **kwargs: Unpack[UpdateCredentialProviderPoolRequestTypeDef]
    ) -> UpdateCredentialProviderPoolResponseTypeDef:
        """
        Updates a CredentialProviderPool.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/update_credential_provider_pool.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#update_credential_provider_pool)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_credential_provider_pools"]
    ) -> ListCredentialProviderPoolsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_credential_providers"]
    ) -> ListCredentialProvidersPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["credential_provider_deleted"]
    ) -> CredentialProviderDeletedWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["credential_provider_pool_deleted"]
    ) -> CredentialProviderPoolDeletedWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["credential_provider_pool_ready"]
    ) -> CredentialProviderPoolReadyWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["credential_provider_ready"]
    ) -> CredentialProviderReadyWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/#get_waiter)
        """

    async def __aenter__(self) -> Self:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control.html#CredentialBrokerControl.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/)
        """

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control.html#CredentialBrokerControl.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_credentialbroker_control/client/)
        """
