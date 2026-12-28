"""
Type annotations for cloudextensions service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_cloudextensions.client import CloudExtensionsClient
    from types_aiobotocore_cloudextensions.paginator import (
        ListExtensionVersionsPaginator,
        ListExtensionsPaginator,
        ListProfileEntriesPaginator,
        ListProfilesPaginator,
    )

    session = get_session()
    with session.create_client("cloudextensions") as client:
        client: CloudExtensionsClient

        list_extension_versions_paginator: ListExtensionVersionsPaginator = client.get_paginator("list_extension_versions")
        list_extensions_paginator: ListExtensionsPaginator = client.get_paginator("list_extensions")
        list_profile_entries_paginator: ListProfileEntriesPaginator = client.get_paginator("list_profile_entries")
        list_profiles_paginator: ListProfilesPaginator = client.get_paginator("list_profiles")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    ListExtensionsInputPaginateTypeDef,
    ListExtensionsOutputTypeDef,
    ListExtensionVersionsInputPaginateTypeDef,
    ListExtensionVersionsOutputTypeDef,
    ListProfileEntriesInputPaginateTypeDef,
    ListProfileEntriesOutputTypeDef,
    ListProfilesInputPaginateTypeDef,
    ListProfilesOutputTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "ListExtensionVersionsPaginator",
    "ListExtensionsPaginator",
    "ListProfileEntriesPaginator",
    "ListProfilesPaginator",
)


if TYPE_CHECKING:
    _ListExtensionVersionsPaginatorBase = AioPaginator[ListExtensionVersionsOutputTypeDef]
else:
    _ListExtensionVersionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListExtensionVersionsPaginator(_ListExtensionVersionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/paginator/ListExtensionVersions.html#CloudExtensions.Paginator.ListExtensionVersions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/paginators/#listextensionversionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListExtensionVersionsInputPaginateTypeDef]
    ) -> AioPageIterator[ListExtensionVersionsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/paginator/ListExtensionVersions.html#CloudExtensions.Paginator.ListExtensionVersions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/paginators/#listextensionversionspaginator)
        """


if TYPE_CHECKING:
    _ListExtensionsPaginatorBase = AioPaginator[ListExtensionsOutputTypeDef]
else:
    _ListExtensionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListExtensionsPaginator(_ListExtensionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/paginator/ListExtensions.html#CloudExtensions.Paginator.ListExtensions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/paginators/#listextensionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListExtensionsInputPaginateTypeDef]
    ) -> AioPageIterator[ListExtensionsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/paginator/ListExtensions.html#CloudExtensions.Paginator.ListExtensions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/paginators/#listextensionspaginator)
        """


if TYPE_CHECKING:
    _ListProfileEntriesPaginatorBase = AioPaginator[ListProfileEntriesOutputTypeDef]
else:
    _ListProfileEntriesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListProfileEntriesPaginator(_ListProfileEntriesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/paginator/ListProfileEntries.html#CloudExtensions.Paginator.ListProfileEntries)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/paginators/#listprofileentriespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListProfileEntriesInputPaginateTypeDef]
    ) -> AioPageIterator[ListProfileEntriesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/paginator/ListProfileEntries.html#CloudExtensions.Paginator.ListProfileEntries.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/paginators/#listprofileentriespaginator)
        """


if TYPE_CHECKING:
    _ListProfilesPaginatorBase = AioPaginator[ListProfilesOutputTypeDef]
else:
    _ListProfilesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListProfilesPaginator(_ListProfilesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/paginator/ListProfiles.html#CloudExtensions.Paginator.ListProfiles)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/paginators/#listprofilespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListProfilesInputPaginateTypeDef]
    ) -> AioPageIterator[ListProfilesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/paginator/ListProfiles.html#CloudExtensions.Paginator.ListProfiles.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_cloudextensions/paginators/#listprofilespaginator)
        """
