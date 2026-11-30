"""
Type annotations for credentialbroker-control service Client.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_credentialbroker_control.client import CredentialBrokerControlClient

    session = Session()
    client: CredentialBrokerControlClient = session.client("credentialbroker-control")
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from typing import Any, overload

from botocore.client import BaseClient, ClientMeta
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
    from typing import Literal, Unpack
else:
    from typing_extensions import Literal, Unpack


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


class CredentialBrokerControlClient(BaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control.html#CredentialBrokerControl.Client)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        CredentialBrokerControlClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control.html#CredentialBrokerControl.Client)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/can_paginate.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#can_paginate)
        """

    def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/generate_presigned_url.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#generate_presigned_url)
        """

    def create_credential_provider(
        self, **kwargs: Unpack[CreateCredentialProviderRequestTypeDef]
    ) -> CreateCredentialProviderResponseTypeDef:
        """
        Creates a CredentialProvider under a parent CredentialProviderPool.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/create_credential_provider.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#create_credential_provider)
        """

    def create_credential_provider_pool(
        self, **kwargs: Unpack[CreateCredentialProviderPoolRequestTypeDef]
    ) -> CreateCredentialProviderPoolResponseTypeDef:
        """
        Creates a CredentialProviderPool.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/create_credential_provider_pool.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#create_credential_provider_pool)
        """

    def delete_credential_provider(
        self, **kwargs: Unpack[DeleteCredentialProviderRequestTypeDef]
    ) -> DeleteCredentialProviderResponseTypeDef:
        """
        Accepts an asynchronous request to delete a CredentialProvider of any provider
        type.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/delete_credential_provider.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#delete_credential_provider)
        """

    def delete_credential_provider_pool(
        self, **kwargs: Unpack[DeleteCredentialProviderPoolRequestTypeDef]
    ) -> DeleteCredentialProviderPoolResponseTypeDef:
        """
        Deletes a CredentialProviderPool.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/delete_credential_provider_pool.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#delete_credential_provider_pool)
        """

    def get_credential_provider(
        self, **kwargs: Unpack[GetCredentialProviderRequestTypeDef]
    ) -> GetCredentialProviderResponseTypeDef:
        """
        Retrieves a CredentialProvider of any provider type.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/get_credential_provider.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#get_credential_provider)
        """

    def get_credential_provider_pool(
        self, **kwargs: Unpack[GetCredentialProviderPoolRequestTypeDef]
    ) -> GetCredentialProviderPoolResponseTypeDef:
        """
        Retrieves a CredentialProviderPool by identifier.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/get_credential_provider_pool.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#get_credential_provider_pool)
        """

    def list_credential_provider_pools(
        self, **kwargs: Unpack[ListCredentialProviderPoolsRequestTypeDef]
    ) -> ListCredentialProviderPoolsResponseTypeDef:
        """
        Lists the CredentialProviderPools in your account, optionally filtered by name
        substring.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/list_credential_provider_pools.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#list_credential_provider_pools)
        """

    def list_credential_providers(
        self, **kwargs: Unpack[ListCredentialProvidersRequestTypeDef]
    ) -> ListCredentialProvidersResponseTypeDef:
        """
        Lists the CredentialProviders in a pool, optionally filtered by name substring
        and provider type.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/list_credential_providers.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#list_credential_providers)
        """

    def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceRequestTypeDef]
    ) -> ListTagsForResourceResponseTypeDef:
        """
        Lists the tags attached to a credential provider pool or a credential provider.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/list_tags_for_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#list_tags_for_resource)
        """

    def tag_resource(self, **kwargs: Unpack[TagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Adds or replaces tags on a credential provider pool or a credential provider.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/tag_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#tag_resource)
        """

    def untag_resource(self, **kwargs: Unpack[UntagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Removes tags from a credential provider pool or a credential provider.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/untag_resource.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#untag_resource)
        """

    def update_credential_provider(
        self, **kwargs: Unpack[UpdateCredentialProviderRequestTypeDef]
    ) -> UpdateCredentialProviderResponseTypeDef:
        """
        Updates a CredentialProvider asynchronously.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/update_credential_provider.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#update_credential_provider)
        """

    def update_credential_provider_pool(
        self, **kwargs: Unpack[UpdateCredentialProviderPoolRequestTypeDef]
    ) -> UpdateCredentialProviderPoolResponseTypeDef:
        """
        Updates a CredentialProviderPool.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/update_credential_provider_pool.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#update_credential_provider_pool)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_credential_provider_pools"]
    ) -> ListCredentialProviderPoolsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_credential_providers"]
    ) -> ListCredentialProvidersPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["credential_provider_deleted"]
    ) -> CredentialProviderDeletedWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/get_waiter.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["credential_provider_pool_deleted"]
    ) -> CredentialProviderPoolDeletedWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/get_waiter.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["credential_provider_pool_ready"]
    ) -> CredentialProviderPoolReadyWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/get_waiter.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#get_waiter)
        """

    @overload  # type: ignore[override]
    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["credential_provider_ready"]
    ) -> CredentialProviderReadyWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/client/get_waiter.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/client/#get_waiter)
        """
