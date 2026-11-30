"""
Type annotations for backup-external service client paginators.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session

    from types_boto3_backup_external.client import BackupExternalClient
    from types_boto3_backup_external.paginator import (
        ListAppliancesPaginator,
        ListDisksPaginator,
        ListNodesPaginator,
        ListResourceProvidersPaginator,
        ListResourceTargetsPaginator,
    )

    session = Session()
    client: BackupExternalClient = session.client("backup-external")

    list_appliances_paginator: ListAppliancesPaginator = client.get_paginator("list_appliances")
    list_disks_paginator: ListDisksPaginator = client.get_paginator("list_disks")
    list_nodes_paginator: ListNodesPaginator = client.get_paginator("list_nodes")
    list_resource_providers_paginator: ListResourceProvidersPaginator = client.get_paginator("list_resource_providers")
    list_resource_targets_paginator: ListResourceTargetsPaginator = client.get_paginator("list_resource_targets")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from botocore.paginate import PageIterator, Paginator

from .type_defs import (
    ListAppliancesInputPaginateTypeDef,
    ListAppliancesOutputTypeDef,
    ListDisksInputPaginateTypeDef,
    ListDisksOutputTypeDef,
    ListNodesInputPaginateTypeDef,
    ListNodesOutputTypeDef,
    ListResourceProvidersInputPaginateTypeDef,
    ListResourceProvidersOutputTypeDef,
    ListResourceTargetsInputPaginateTypeDef,
    ListResourceTargetsOutputTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "ListAppliancesPaginator",
    "ListDisksPaginator",
    "ListNodesPaginator",
    "ListResourceProvidersPaginator",
    "ListResourceTargetsPaginator",
)


if TYPE_CHECKING:
    _ListAppliancesPaginatorBase = Paginator[ListAppliancesOutputTypeDef]
else:
    _ListAppliancesPaginatorBase = Paginator  # type: ignore[assignment]


class ListAppliancesPaginator(_ListAppliancesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/paginator/ListAppliances.html#BackupExternal.Paginator.ListAppliances)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/paginators/#listappliancespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAppliancesInputPaginateTypeDef]
    ) -> PageIterator[ListAppliancesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/paginator/ListAppliances.html#BackupExternal.Paginator.ListAppliances.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/paginators/#listappliancespaginator)
        """


if TYPE_CHECKING:
    _ListDisksPaginatorBase = Paginator[ListDisksOutputTypeDef]
else:
    _ListDisksPaginatorBase = Paginator  # type: ignore[assignment]


class ListDisksPaginator(_ListDisksPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/paginator/ListDisks.html#BackupExternal.Paginator.ListDisks)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/paginators/#listdiskspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDisksInputPaginateTypeDef]
    ) -> PageIterator[ListDisksOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/paginator/ListDisks.html#BackupExternal.Paginator.ListDisks.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/paginators/#listdiskspaginator)
        """


if TYPE_CHECKING:
    _ListNodesPaginatorBase = Paginator[ListNodesOutputTypeDef]
else:
    _ListNodesPaginatorBase = Paginator  # type: ignore[assignment]


class ListNodesPaginator(_ListNodesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/paginator/ListNodes.html#BackupExternal.Paginator.ListNodes)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/paginators/#listnodespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListNodesInputPaginateTypeDef]
    ) -> PageIterator[ListNodesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/paginator/ListNodes.html#BackupExternal.Paginator.ListNodes.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/paginators/#listnodespaginator)
        """


if TYPE_CHECKING:
    _ListResourceProvidersPaginatorBase = Paginator[ListResourceProvidersOutputTypeDef]
else:
    _ListResourceProvidersPaginatorBase = Paginator  # type: ignore[assignment]


class ListResourceProvidersPaginator(_ListResourceProvidersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/paginator/ListResourceProviders.html#BackupExternal.Paginator.ListResourceProviders)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/paginators/#listresourceproviderspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListResourceProvidersInputPaginateTypeDef]
    ) -> PageIterator[ListResourceProvidersOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/paginator/ListResourceProviders.html#BackupExternal.Paginator.ListResourceProviders.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/paginators/#listresourceproviderspaginator)
        """


if TYPE_CHECKING:
    _ListResourceTargetsPaginatorBase = Paginator[ListResourceTargetsOutputTypeDef]
else:
    _ListResourceTargetsPaginatorBase = Paginator  # type: ignore[assignment]


class ListResourceTargetsPaginator(_ListResourceTargetsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/paginator/ListResourceTargets.html#BackupExternal.Paginator.ListResourceTargets)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/paginators/#listresourcetargetspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListResourceTargetsInputPaginateTypeDef]
    ) -> PageIterator[ListResourceTargetsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/backup-external/paginator/ListResourceTargets.html#BackupExternal.Paginator.ListResourceTargets.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_backup_external/paginators/#listresourcetargetspaginator)
        """
