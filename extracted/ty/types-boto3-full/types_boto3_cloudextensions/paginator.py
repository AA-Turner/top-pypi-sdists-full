"""
Type annotations for cloudextensions service client paginators.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session

    from types_boto3_cloudextensions.client import CloudExtensionsClient
    from types_boto3_cloudextensions.paginator import (
        ListExtensionVersionsPaginator,
        ListExtensionsPaginator,
        ListProfileEntriesPaginator,
        ListProfilesPaginator,
    )

    session = Session()
    client: CloudExtensionsClient = session.client("cloudextensions")

    list_extension_versions_paginator: ListExtensionVersionsPaginator = client.get_paginator("list_extension_versions")
    list_extensions_paginator: ListExtensionsPaginator = client.get_paginator("list_extensions")
    list_profile_entries_paginator: ListProfileEntriesPaginator = client.get_paginator("list_profile_entries")
    list_profiles_paginator: ListProfilesPaginator = client.get_paginator("list_profiles")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from botocore.paginate import PageIterator, Paginator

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
    _ListExtensionVersionsPaginatorBase = Paginator[ListExtensionVersionsOutputTypeDef]
else:
    _ListExtensionVersionsPaginatorBase = Paginator  # type: ignore[assignment]


class ListExtensionVersionsPaginator(_ListExtensionVersionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/paginator/ListExtensionVersions.html#CloudExtensions.Paginator.ListExtensionVersions)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/paginators/#listextensionversionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListExtensionVersionsInputPaginateTypeDef]
    ) -> PageIterator[ListExtensionVersionsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/paginator/ListExtensionVersions.html#CloudExtensions.Paginator.ListExtensionVersions.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/paginators/#listextensionversionspaginator)
        """


if TYPE_CHECKING:
    _ListExtensionsPaginatorBase = Paginator[ListExtensionsOutputTypeDef]
else:
    _ListExtensionsPaginatorBase = Paginator  # type: ignore[assignment]


class ListExtensionsPaginator(_ListExtensionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/paginator/ListExtensions.html#CloudExtensions.Paginator.ListExtensions)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/paginators/#listextensionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListExtensionsInputPaginateTypeDef]
    ) -> PageIterator[ListExtensionsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/paginator/ListExtensions.html#CloudExtensions.Paginator.ListExtensions.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/paginators/#listextensionspaginator)
        """


if TYPE_CHECKING:
    _ListProfileEntriesPaginatorBase = Paginator[ListProfileEntriesOutputTypeDef]
else:
    _ListProfileEntriesPaginatorBase = Paginator  # type: ignore[assignment]


class ListProfileEntriesPaginator(_ListProfileEntriesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/paginator/ListProfileEntries.html#CloudExtensions.Paginator.ListProfileEntries)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/paginators/#listprofileentriespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListProfileEntriesInputPaginateTypeDef]
    ) -> PageIterator[ListProfileEntriesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/paginator/ListProfileEntries.html#CloudExtensions.Paginator.ListProfileEntries.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/paginators/#listprofileentriespaginator)
        """


if TYPE_CHECKING:
    _ListProfilesPaginatorBase = Paginator[ListProfilesOutputTypeDef]
else:
    _ListProfilesPaginatorBase = Paginator  # type: ignore[assignment]


class ListProfilesPaginator(_ListProfilesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/paginator/ListProfiles.html#CloudExtensions.Paginator.ListProfiles)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/paginators/#listprofilespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListProfilesInputPaginateTypeDef]
    ) -> PageIterator[ListProfilesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudextensions/paginator/ListProfiles.html#CloudExtensions.Paginator.ListProfiles.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_cloudextensions/paginators/#listprofilespaginator)
        """
