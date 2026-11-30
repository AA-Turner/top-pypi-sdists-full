"""
Type annotations for credentialbroker-control service client paginators.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session

    from types_boto3_credentialbroker_control.client import CredentialBrokerControlClient
    from types_boto3_credentialbroker_control.paginator import (
        ListCredentialProviderPoolsPaginator,
        ListCredentialProvidersPaginator,
    )

    session = Session()
    client: CredentialBrokerControlClient = session.client("credentialbroker-control")

    list_credential_provider_pools_paginator: ListCredentialProviderPoolsPaginator = client.get_paginator("list_credential_provider_pools")
    list_credential_providers_paginator: ListCredentialProvidersPaginator = client.get_paginator("list_credential_providers")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from botocore.paginate import PageIterator, Paginator

from .type_defs import (
    ListCredentialProviderPoolsRequestPaginateTypeDef,
    ListCredentialProviderPoolsResponseTypeDef,
    ListCredentialProvidersRequestPaginateTypeDef,
    ListCredentialProvidersResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = ("ListCredentialProviderPoolsPaginator", "ListCredentialProvidersPaginator")


if TYPE_CHECKING:
    _ListCredentialProviderPoolsPaginatorBase = Paginator[
        ListCredentialProviderPoolsResponseTypeDef
    ]
else:
    _ListCredentialProviderPoolsPaginatorBase = Paginator  # type: ignore[assignment]


class ListCredentialProviderPoolsPaginator(_ListCredentialProviderPoolsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/paginator/ListCredentialProviderPools.html#CredentialBrokerControl.Paginator.ListCredentialProviderPools)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/paginators/#listcredentialproviderpoolspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCredentialProviderPoolsRequestPaginateTypeDef]
    ) -> PageIterator[ListCredentialProviderPoolsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/paginator/ListCredentialProviderPools.html#CredentialBrokerControl.Paginator.ListCredentialProviderPools.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/paginators/#listcredentialproviderpoolspaginator)
        """


if TYPE_CHECKING:
    _ListCredentialProvidersPaginatorBase = Paginator[ListCredentialProvidersResponseTypeDef]
else:
    _ListCredentialProvidersPaginatorBase = Paginator  # type: ignore[assignment]


class ListCredentialProvidersPaginator(_ListCredentialProvidersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/paginator/ListCredentialProviders.html#CredentialBrokerControl.Paginator.ListCredentialProviders)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/paginators/#listcredentialproviderspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCredentialProvidersRequestPaginateTypeDef]
    ) -> PageIterator[ListCredentialProvidersResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/paginator/ListCredentialProviders.html#CredentialBrokerControl.Paginator.ListCredentialProviders.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/paginators/#listcredentialproviderspaginator)
        """
