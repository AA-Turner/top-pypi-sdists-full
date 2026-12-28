"""
Main interface for ecr-public service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_ecr_public import (
        Client,
        DescribeEntitledImageTagsPaginator,
        DescribeEntitledImagesPaginator,
        DescribeEntitledRepositoriesPaginator,
        DescribeImageScanFindingsPaginator,
        DescribeImageTagsPaginator,
        DescribeImagesPaginator,
        DescribePremiumRepositoriesPaginator,
        DescribeRegistriesPaginator,
        DescribeRepositoriesPaginator,
        ECRPublicClient,
        ImageScanCompleteWaiter,
        ListPublisherReportsPaginator,
    )

    session = get_session()
    async with session.create_client("ecr-public") as client:
        client: ECRPublicClient
        ...


    image_scan_complete_waiter: ImageScanCompleteWaiter = client.get_waiter("image_scan_complete")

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

from .client import ECRPublicClient
from .paginator import (
    DescribeEntitledImagesPaginator,
    DescribeEntitledImageTagsPaginator,
    DescribeEntitledRepositoriesPaginator,
    DescribeImageScanFindingsPaginator,
    DescribeImagesPaginator,
    DescribeImageTagsPaginator,
    DescribePremiumRepositoriesPaginator,
    DescribeRegistriesPaginator,
    DescribeRepositoriesPaginator,
    ListPublisherReportsPaginator,
)
from .waiter import ImageScanCompleteWaiter

Client = ECRPublicClient


__all__ = (
    "Client",
    "DescribeEntitledImageTagsPaginator",
    "DescribeEntitledImagesPaginator",
    "DescribeEntitledRepositoriesPaginator",
    "DescribeImageScanFindingsPaginator",
    "DescribeImageTagsPaginator",
    "DescribeImagesPaginator",
    "DescribePremiumRepositoriesPaginator",
    "DescribeRegistriesPaginator",
    "DescribeRepositoriesPaginator",
    "ECRPublicClient",
    "ImageScanCompleteWaiter",
    "ListPublisherReportsPaginator",
)
