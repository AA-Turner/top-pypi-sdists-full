"""
Type annotations for ecr-public service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_ecr_public.client import ECRPublicClient
    from types_aiobotocore_ecr_public.paginator import (
        DescribeEntitledImageTagsPaginator,
        DescribeEntitledImagesPaginator,
        DescribeEntitledRepositoriesPaginator,
        DescribeImageScanFindingsPaginator,
        DescribeImageTagsPaginator,
        DescribeImagesPaginator,
        DescribePremiumRepositoriesPaginator,
        DescribeRegistriesPaginator,
        DescribeRepositoriesPaginator,
        ListPublisherReportsPaginator,
    )

    session = get_session()
    with session.create_client("ecr-public") as client:
        client: ECRPublicClient

        describe_entitled_image_tags_paginator: DescribeEntitledImageTagsPaginator = client.get_paginator("describe_entitled_image_tags")
        describe_entitled_images_paginator: DescribeEntitledImagesPaginator = client.get_paginator("describe_entitled_images")
        describe_entitled_repositories_paginator: DescribeEntitledRepositoriesPaginator = client.get_paginator("describe_entitled_repositories")
        describe_image_scan_findings_paginator: DescribeImageScanFindingsPaginator = client.get_paginator("describe_image_scan_findings")
        describe_image_tags_paginator: DescribeImageTagsPaginator = client.get_paginator("describe_image_tags")
        describe_images_paginator: DescribeImagesPaginator = client.get_paginator("describe_images")
        describe_premium_repositories_paginator: DescribePremiumRepositoriesPaginator = client.get_paginator("describe_premium_repositories")
        describe_registries_paginator: DescribeRegistriesPaginator = client.get_paginator("describe_registries")
        describe_repositories_paginator: DescribeRepositoriesPaginator = client.get_paginator("describe_repositories")
        list_publisher_reports_paginator: ListPublisherReportsPaginator = client.get_paginator("list_publisher_reports")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    DescribeEntitledImagesRequestPaginateTypeDef,
    DescribeEntitledImagesResponseTypeDef,
    DescribeEntitledImageTagsRequestPaginateTypeDef,
    DescribeEntitledImageTagsResponseTypeDef,
    DescribeEntitledRepositoriesRequestPaginateTypeDef,
    DescribeEntitledRepositoriesResponseTypeDef,
    DescribeImageScanFindingsRequestPaginateTypeDef,
    DescribeImageScanFindingsResponseTypeDef,
    DescribeImagesRequestPaginateTypeDef,
    DescribeImagesResponseTypeDef,
    DescribeImageTagsRequestPaginateTypeDef,
    DescribeImageTagsResponseTypeDef,
    DescribePremiumRepositoriesRequestPaginateTypeDef,
    DescribePremiumRepositoriesResponseTypeDef,
    DescribeRegistriesRequestPaginateTypeDef,
    DescribeRegistriesResponseTypeDef,
    DescribeRepositoriesRequestPaginateTypeDef,
    DescribeRepositoriesResponseTypeDef,
    ListPublisherReportsRequestPaginateTypeDef,
    ListPublisherReportsResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "DescribeEntitledImageTagsPaginator",
    "DescribeEntitledImagesPaginator",
    "DescribeEntitledRepositoriesPaginator",
    "DescribeImageScanFindingsPaginator",
    "DescribeImageTagsPaginator",
    "DescribeImagesPaginator",
    "DescribePremiumRepositoriesPaginator",
    "DescribeRegistriesPaginator",
    "DescribeRepositoriesPaginator",
    "ListPublisherReportsPaginator",
)


if TYPE_CHECKING:
    _DescribeEntitledImageTagsPaginatorBase = AioPaginator[DescribeEntitledImageTagsResponseTypeDef]
else:
    _DescribeEntitledImageTagsPaginatorBase = AioPaginator  # type: ignore[assignment]


class DescribeEntitledImageTagsPaginator(_DescribeEntitledImageTagsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/paginator/DescribeEntitledImageTags.html#ECRPublic.Paginator.DescribeEntitledImageTags)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/paginators/#describeentitledimagetagspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[DescribeEntitledImageTagsRequestPaginateTypeDef]
    ) -> AioPageIterator[DescribeEntitledImageTagsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/paginator/DescribeEntitledImageTags.html#ECRPublic.Paginator.DescribeEntitledImageTags.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/paginators/#describeentitledimagetagspaginator)
        """


if TYPE_CHECKING:
    _DescribeEntitledImagesPaginatorBase = AioPaginator[DescribeEntitledImagesResponseTypeDef]
else:
    _DescribeEntitledImagesPaginatorBase = AioPaginator  # type: ignore[assignment]


class DescribeEntitledImagesPaginator(_DescribeEntitledImagesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/paginator/DescribeEntitledImages.html#ECRPublic.Paginator.DescribeEntitledImages)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/paginators/#describeentitledimagespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[DescribeEntitledImagesRequestPaginateTypeDef]
    ) -> AioPageIterator[DescribeEntitledImagesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/paginator/DescribeEntitledImages.html#ECRPublic.Paginator.DescribeEntitledImages.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/paginators/#describeentitledimagespaginator)
        """


if TYPE_CHECKING:
    _DescribeEntitledRepositoriesPaginatorBase = AioPaginator[
        DescribeEntitledRepositoriesResponseTypeDef
    ]
else:
    _DescribeEntitledRepositoriesPaginatorBase = AioPaginator  # type: ignore[assignment]


class DescribeEntitledRepositoriesPaginator(_DescribeEntitledRepositoriesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/paginator/DescribeEntitledRepositories.html#ECRPublic.Paginator.DescribeEntitledRepositories)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/paginators/#describeentitledrepositoriespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[DescribeEntitledRepositoriesRequestPaginateTypeDef]
    ) -> AioPageIterator[DescribeEntitledRepositoriesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/paginator/DescribeEntitledRepositories.html#ECRPublic.Paginator.DescribeEntitledRepositories.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/paginators/#describeentitledrepositoriespaginator)
        """


if TYPE_CHECKING:
    _DescribeImageScanFindingsPaginatorBase = AioPaginator[DescribeImageScanFindingsResponseTypeDef]
else:
    _DescribeImageScanFindingsPaginatorBase = AioPaginator  # type: ignore[assignment]


class DescribeImageScanFindingsPaginator(_DescribeImageScanFindingsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/paginator/DescribeImageScanFindings.html#ECRPublic.Paginator.DescribeImageScanFindings)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/paginators/#describeimagescanfindingspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[DescribeImageScanFindingsRequestPaginateTypeDef]
    ) -> AioPageIterator[DescribeImageScanFindingsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/paginator/DescribeImageScanFindings.html#ECRPublic.Paginator.DescribeImageScanFindings.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/paginators/#describeimagescanfindingspaginator)
        """


if TYPE_CHECKING:
    _DescribeImageTagsPaginatorBase = AioPaginator[DescribeImageTagsResponseTypeDef]
else:
    _DescribeImageTagsPaginatorBase = AioPaginator  # type: ignore[assignment]


class DescribeImageTagsPaginator(_DescribeImageTagsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/paginator/DescribeImageTags.html#ECRPublic.Paginator.DescribeImageTags)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/paginators/#describeimagetagspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[DescribeImageTagsRequestPaginateTypeDef]
    ) -> AioPageIterator[DescribeImageTagsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/paginator/DescribeImageTags.html#ECRPublic.Paginator.DescribeImageTags.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/paginators/#describeimagetagspaginator)
        """


if TYPE_CHECKING:
    _DescribeImagesPaginatorBase = AioPaginator[DescribeImagesResponseTypeDef]
else:
    _DescribeImagesPaginatorBase = AioPaginator  # type: ignore[assignment]


class DescribeImagesPaginator(_DescribeImagesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/paginator/DescribeImages.html#ECRPublic.Paginator.DescribeImages)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/paginators/#describeimagespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[DescribeImagesRequestPaginateTypeDef]
    ) -> AioPageIterator[DescribeImagesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/paginator/DescribeImages.html#ECRPublic.Paginator.DescribeImages.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/paginators/#describeimagespaginator)
        """


if TYPE_CHECKING:
    _DescribePremiumRepositoriesPaginatorBase = AioPaginator[
        DescribePremiumRepositoriesResponseTypeDef
    ]
else:
    _DescribePremiumRepositoriesPaginatorBase = AioPaginator  # type: ignore[assignment]


class DescribePremiumRepositoriesPaginator(_DescribePremiumRepositoriesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/paginator/DescribePremiumRepositories.html#ECRPublic.Paginator.DescribePremiumRepositories)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/paginators/#describepremiumrepositoriespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[DescribePremiumRepositoriesRequestPaginateTypeDef]
    ) -> AioPageIterator[DescribePremiumRepositoriesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/paginator/DescribePremiumRepositories.html#ECRPublic.Paginator.DescribePremiumRepositories.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/paginators/#describepremiumrepositoriespaginator)
        """


if TYPE_CHECKING:
    _DescribeRegistriesPaginatorBase = AioPaginator[DescribeRegistriesResponseTypeDef]
else:
    _DescribeRegistriesPaginatorBase = AioPaginator  # type: ignore[assignment]


class DescribeRegistriesPaginator(_DescribeRegistriesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/paginator/DescribeRegistries.html#ECRPublic.Paginator.DescribeRegistries)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/paginators/#describeregistriespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[DescribeRegistriesRequestPaginateTypeDef]
    ) -> AioPageIterator[DescribeRegistriesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/paginator/DescribeRegistries.html#ECRPublic.Paginator.DescribeRegistries.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/paginators/#describeregistriespaginator)
        """


if TYPE_CHECKING:
    _DescribeRepositoriesPaginatorBase = AioPaginator[DescribeRepositoriesResponseTypeDef]
else:
    _DescribeRepositoriesPaginatorBase = AioPaginator  # type: ignore[assignment]


class DescribeRepositoriesPaginator(_DescribeRepositoriesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/paginator/DescribeRepositories.html#ECRPublic.Paginator.DescribeRepositories)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/paginators/#describerepositoriespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[DescribeRepositoriesRequestPaginateTypeDef]
    ) -> AioPageIterator[DescribeRepositoriesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/paginator/DescribeRepositories.html#ECRPublic.Paginator.DescribeRepositories.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/paginators/#describerepositoriespaginator)
        """


if TYPE_CHECKING:
    _ListPublisherReportsPaginatorBase = AioPaginator[ListPublisherReportsResponseTypeDef]
else:
    _ListPublisherReportsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListPublisherReportsPaginator(_ListPublisherReportsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/paginator/ListPublisherReports.html#ECRPublic.Paginator.ListPublisherReports)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/paginators/#listpublisherreportspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPublisherReportsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListPublisherReportsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/paginator/ListPublisherReports.html#ECRPublic.Paginator.ListPublisherReports.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/paginators/#listpublisherreportspaginator)
        """
