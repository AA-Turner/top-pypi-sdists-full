"""
Type annotations for ecr-public service client waiters.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_ecr_public/waiters/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session

    from types_boto3_ecr_public.client import ECRPublicClient
    from types_boto3_ecr_public.waiter import (
        ImageScanCompleteWaiter,
    )

    session = Session()
    client: ECRPublicClient = session.client("ecr-public")

    image_scan_complete_waiter: ImageScanCompleteWaiter = client.get_waiter("image_scan_complete")
    ```
"""

from __future__ import annotations

import sys

from botocore.waiter import Waiter

from .type_defs import DescribeImageScanFindingsRequestWaitTypeDef

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = ("ImageScanCompleteWaiter",)


class ImageScanCompleteWaiter(Waiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/waiter/ImageScanComplete.html#ECRPublic.Waiter.ImageScanComplete)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_ecr_public/waiters/#imagescancompletewaiter)
    """

    def wait(  # type: ignore[override]
        self, **kwargs: Unpack[DescribeImageScanFindingsRequestWaitTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/waiter/ImageScanComplete.html#ECRPublic.Waiter.ImageScanComplete.wait)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_ecr_public/waiters/#imagescancompletewaiter)
        """
