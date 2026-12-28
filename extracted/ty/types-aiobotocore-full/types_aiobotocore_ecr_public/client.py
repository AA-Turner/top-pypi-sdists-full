"""
Type annotations for ecr-public service Client.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_ecr_public.client import ECRPublicClient

    session = get_session()
    async with session.create_client("ecr-public") as client:
        client: ECRPublicClient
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
from .type_defs import (
    AssociateRepositoriesRequestTypeDef,
    AssociateRepositoriesResponseTypeDef,
    BatchCheckLayerAvailabilityRequestTypeDef,
    BatchCheckLayerAvailabilityResponseTypeDef,
    BatchDeleteImageRequestTypeDef,
    BatchDeleteImageResponseTypeDef,
    CompleteLayerUploadRequestTypeDef,
    CompleteLayerUploadResponseTypeDef,
    CreatePremiumRepositoryRequestTypeDef,
    CreatePremiumRepositoryResponseTypeDef,
    CreateRepositoryRequestTypeDef,
    CreateRepositoryResponseTypeDef,
    DeletePremiumRepositoryPolicyRequestTypeDef,
    DeletePremiumRepositoryPolicyResponseTypeDef,
    DeletePremiumRepositoryRequestTypeDef,
    DeletePremiumRepositoryResponseTypeDef,
    DeleteRepositoryPolicyRequestTypeDef,
    DeleteRepositoryPolicyResponseTypeDef,
    DeleteRepositoryRequestTypeDef,
    DeleteRepositoryResponseTypeDef,
    DescribeEntitledImagesRequestTypeDef,
    DescribeEntitledImagesResponseTypeDef,
    DescribeEntitledImageTagsRequestTypeDef,
    DescribeEntitledImageTagsResponseTypeDef,
    DescribeEntitledRepositoriesRequestTypeDef,
    DescribeEntitledRepositoriesResponseTypeDef,
    DescribeImageScanFindingsRequestTypeDef,
    DescribeImageScanFindingsResponseTypeDef,
    DescribeImagesRequestTypeDef,
    DescribeImagesResponseTypeDef,
    DescribeImageTagsRequestTypeDef,
    DescribeImageTagsResponseTypeDef,
    DescribePremiumRepositoriesRequestTypeDef,
    DescribePremiumRepositoriesResponseTypeDef,
    DescribeRegistriesRequestTypeDef,
    DescribeRegistriesResponseTypeDef,
    DescribeRepositoriesRequestTypeDef,
    DescribeRepositoriesResponseTypeDef,
    DisassociateRepositoriesRequestTypeDef,
    DisassociateRepositoriesResponseTypeDef,
    GetAuthorizationTokenResponseTypeDef,
    GetDownloadUrlForPublisherReportRequestTypeDef,
    GetDownloadUrlForPublisherReportResponseTypeDef,
    GetPremiumRepositoryCatalogDataRequestTypeDef,
    GetPremiumRepositoryCatalogDataResponseTypeDef,
    GetPremiumRepositoryPolicyRequestTypeDef,
    GetPremiumRepositoryPolicyResponseTypeDef,
    GetRegistryCatalogDataResponseTypeDef,
    GetRepositoryCatalogDataRequestTypeDef,
    GetRepositoryCatalogDataResponseTypeDef,
    GetRepositoryPolicyRequestTypeDef,
    GetRepositoryPolicyResponseTypeDef,
    InitiateLayerUploadRequestTypeDef,
    InitiateLayerUploadResponseTypeDef,
    ListPublisherReportsRequestTypeDef,
    ListPublisherReportsResponseTypeDef,
    ListTagsForResourceRequestTypeDef,
    ListTagsForResourceResponseTypeDef,
    PutImageRequestTypeDef,
    PutImageResponseTypeDef,
    PutPremiumRepositoryCatalogDataRequestTypeDef,
    PutPremiumRepositoryCatalogDataResponseTypeDef,
    PutPremiumRepositoryProductsRequestTypeDef,
    PutPremiumRepositoryProductsResponseTypeDef,
    PutRegistryCatalogDataRequestTypeDef,
    PutRegistryCatalogDataResponseTypeDef,
    PutRepositoryCatalogDataRequestTypeDef,
    PutRepositoryCatalogDataResponseTypeDef,
    SetImageStatusRequestTypeDef,
    SetImageStatusResponseTypeDef,
    SetPremiumRepositoryPolicyRequestTypeDef,
    SetPremiumRepositoryPolicyResponseTypeDef,
    SetRepositoryPolicyRequestTypeDef,
    SetRepositoryPolicyResponseTypeDef,
    SetRepositoryStateRequestTypeDef,
    SetRepositoryStateResponseTypeDef,
    TagResourceRequestTypeDef,
    UntagResourceRequestTypeDef,
    UploadLayerPartRequestTypeDef,
    UploadLayerPartResponseTypeDef,
)
from .waiter import ImageScanCompleteWaiter

if sys.version_info >= (3, 12):
    from typing import Literal, Self, Unpack
else:
    from typing_extensions import Literal, Self, Unpack


__all__ = ("ECRPublicClient",)


class Exceptions(BaseClientExceptions):
    AssociationAlreadyExistsException: type[BotocoreClientError]
    AssociationNotFoundException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    ConflictException: type[BotocoreClientError]
    DeletionNotAllowedException: type[BotocoreClientError]
    EmptyUploadException: type[BotocoreClientError]
    EntitlementNotFoundException: type[BotocoreClientError]
    ImageAlreadyExistsException: type[BotocoreClientError]
    ImageDigestDoesNotMatchException: type[BotocoreClientError]
    ImageNotFoundException: type[BotocoreClientError]
    ImageTagAlreadyExistsException: type[BotocoreClientError]
    InvalidLayerException: type[BotocoreClientError]
    InvalidLayerPartException: type[BotocoreClientError]
    InvalidParameterException: type[BotocoreClientError]
    InvalidTagParameterException: type[BotocoreClientError]
    LayerAlreadyExistsException: type[BotocoreClientError]
    LayerPartTooSmallException: type[BotocoreClientError]
    LayersNotFoundException: type[BotocoreClientError]
    LimitExceededException: type[BotocoreClientError]
    PublisherReportNotFoundException: type[BotocoreClientError]
    ReferencedImagesNotFoundException: type[BotocoreClientError]
    RegistryNotFoundException: type[BotocoreClientError]
    RepositoryAlreadyExistsException: type[BotocoreClientError]
    RepositoryCatalogDataNotFoundException: type[BotocoreClientError]
    RepositoryNotEmptyException: type[BotocoreClientError]
    RepositoryNotFoundException: type[BotocoreClientError]
    RepositoryPolicyNotFoundException: type[BotocoreClientError]
    ScanNotFoundException: type[BotocoreClientError]
    ServerException: type[BotocoreClientError]
    TooManyTagsException: type[BotocoreClientError]
    UnsupportedCommandException: type[BotocoreClientError]
    UploadNotFoundException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class ECRPublicClient(AioBaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public.html#ECRPublic.Client)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        ECRPublicClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public.html#ECRPublic.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/can_paginate.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#can_paginate)
        """

    async def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/generate_presigned_url.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#generate_presigned_url)
        """

    async def associate_repositories(
        self, **kwargs: Unpack[AssociateRepositoriesRequestTypeDef]
    ) -> AssociateRepositoriesResponseTypeDef:
        """
        Associates a repository with another repository of a different type in the same
        public registry, so that the Amazon ECR Public Gallery shows them side by side.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/associate_repositories.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#associate_repositories)
        """

    async def batch_check_layer_availability(
        self, **kwargs: Unpack[BatchCheckLayerAvailabilityRequestTypeDef]
    ) -> BatchCheckLayerAvailabilityResponseTypeDef:
        """
        Checks the availability of one or more image layers that are within a
        repository in a public registry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/batch_check_layer_availability.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#batch_check_layer_availability)
        """

    async def batch_delete_image(
        self, **kwargs: Unpack[BatchDeleteImageRequestTypeDef]
    ) -> BatchDeleteImageResponseTypeDef:
        """
        Deletes a list of specified images that are within a repository in a public
        registry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/batch_delete_image.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#batch_delete_image)
        """

    async def complete_layer_upload(
        self, **kwargs: Unpack[CompleteLayerUploadRequestTypeDef]
    ) -> CompleteLayerUploadResponseTypeDef:
        """
        Informs Amazon ECR that the image layer upload is complete for a specified
        public registry, repository name, and upload ID.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/complete_layer_upload.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#complete_layer_upload)
        """

    async def create_premium_repository(
        self, **kwargs: Unpack[CreatePremiumRepositoryRequestTypeDef]
    ) -> CreatePremiumRepositoryResponseTypeDef:
        """
        Creates a premium repository in a public registry for paid content that's sold
        through Amazon Web Services Marketplace.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/create_premium_repository.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#create_premium_repository)
        """

    async def create_repository(
        self, **kwargs: Unpack[CreateRepositoryRequestTypeDef]
    ) -> CreateRepositoryResponseTypeDef:
        """
        Creates a repository in a public registry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/create_repository.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#create_repository)
        """

    async def delete_premium_repository(
        self, **kwargs: Unpack[DeletePremiumRepositoryRequestTypeDef]
    ) -> DeletePremiumRepositoryResponseTypeDef:
        """
        Deletes a premium repository in a public registry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/delete_premium_repository.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#delete_premium_repository)
        """

    async def delete_premium_repository_policy(
        self, **kwargs: Unpack[DeletePremiumRepositoryPolicyRequestTypeDef]
    ) -> DeletePremiumRepositoryPolicyResponseTypeDef:
        """
        Deletes the repository policy that's associated with the specified premium
        repository.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/delete_premium_repository_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#delete_premium_repository_policy)
        """

    async def delete_repository(
        self, **kwargs: Unpack[DeleteRepositoryRequestTypeDef]
    ) -> DeleteRepositoryResponseTypeDef:
        """
        Deletes a repository in a public registry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/delete_repository.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#delete_repository)
        """

    async def delete_repository_policy(
        self, **kwargs: Unpack[DeleteRepositoryPolicyRequestTypeDef]
    ) -> DeleteRepositoryPolicyResponseTypeDef:
        """
        Deletes the repository policy that's associated with the specified repository.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/delete_repository_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#delete_repository_policy)
        """

    async def describe_entitled_image_tags(
        self, **kwargs: Unpack[DescribeEntitledImageTagsRequestTypeDef]
    ) -> DescribeEntitledImageTagsResponseTypeDef:
        """
        Returns the image tag details for a premium repository that you're entitled to
        through an Amazon Web Services Marketplace purchase.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/describe_entitled_image_tags.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#describe_entitled_image_tags)
        """

    async def describe_entitled_images(
        self, **kwargs: Unpack[DescribeEntitledImagesRequestTypeDef]
    ) -> DescribeEntitledImagesResponseTypeDef:
        """
        Returns metadata about the images in a premium repository that you're entitled
        to through an Amazon Web Services Marketplace purchase.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/describe_entitled_images.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#describe_entitled_images)
        """

    async def describe_entitled_repositories(
        self, **kwargs: Unpack[DescribeEntitledRepositoriesRequestTypeDef]
    ) -> DescribeEntitledRepositoriesResponseTypeDef:
        """
        Returns the premium repositories that you're entitled to through your active
        Amazon Web Services Marketplace purchases.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/describe_entitled_repositories.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#describe_entitled_repositories)
        """

    async def describe_image_scan_findings(
        self, **kwargs: Unpack[DescribeImageScanFindingsRequestTypeDef]
    ) -> DescribeImageScanFindingsResponseTypeDef:
        """
        Returns the scan status and vulnerability findings for an image in a premium
        repository.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/describe_image_scan_findings.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#describe_image_scan_findings)
        """

    async def describe_image_tags(
        self, **kwargs: Unpack[DescribeImageTagsRequestTypeDef]
    ) -> DescribeImageTagsResponseTypeDef:
        """
        Returns the image tag details for a repository in a public registry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/describe_image_tags.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#describe_image_tags)
        """

    async def describe_images(
        self, **kwargs: Unpack[DescribeImagesRequestTypeDef]
    ) -> DescribeImagesResponseTypeDef:
        """
        Returns metadata that's related to the images in a repository in a public
        registry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/describe_images.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#describe_images)
        """

    async def describe_premium_repositories(
        self, **kwargs: Unpack[DescribePremiumRepositoriesRequestTypeDef]
    ) -> DescribePremiumRepositoriesResponseTypeDef:
        """
        Describes the premium repositories in a public registry, including their Amazon
        Web Services Marketplace products, associated repositories, and state.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/describe_premium_repositories.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#describe_premium_repositories)
        """

    async def describe_registries(
        self, **kwargs: Unpack[DescribeRegistriesRequestTypeDef]
    ) -> DescribeRegistriesResponseTypeDef:
        """
        Returns details for a public registry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/describe_registries.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#describe_registries)
        """

    async def describe_repositories(
        self, **kwargs: Unpack[DescribeRepositoriesRequestTypeDef]
    ) -> DescribeRepositoriesResponseTypeDef:
        """
        Describes repositories that are in a public registry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/describe_repositories.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#describe_repositories)
        """

    async def disassociate_repositories(
        self, **kwargs: Unpack[DisassociateRepositoriesRequestTypeDef]
    ) -> DisassociateRepositoriesResponseTypeDef:
        """
        Removes the association between two repositories in a public registry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/disassociate_repositories.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#disassociate_repositories)
        """

    async def get_authorization_token(self) -> GetAuthorizationTokenResponseTypeDef:
        """
        Retrieves an authorization token.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/get_authorization_token.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#get_authorization_token)
        """

    async def get_download_url_for_publisher_report(
        self, **kwargs: Unpack[GetDownloadUrlForPublisherReportRequestTypeDef]
    ) -> GetDownloadUrlForPublisherReportResponseTypeDef:
        """
        Returns a URL that you can use to download a publisher report as a compressed
        CSV file.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/get_download_url_for_publisher_report.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#get_download_url_for_publisher_report)
        """

    async def get_premium_repository_catalog_data(
        self, **kwargs: Unpack[GetPremiumRepositoryCatalogDataRequestTypeDef]
    ) -> GetPremiumRepositoryCatalogDataResponseTypeDef:
        """
        Retrieves the catalog data that's associated with a premium repository.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/get_premium_repository_catalog_data.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#get_premium_repository_catalog_data)
        """

    async def get_premium_repository_policy(
        self, **kwargs: Unpack[GetPremiumRepositoryPolicyRequestTypeDef]
    ) -> GetPremiumRepositoryPolicyResponseTypeDef:
        """
        Retrieves the repository policy for the specified premium repository.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/get_premium_repository_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#get_premium_repository_policy)
        """

    async def get_registry_catalog_data(self) -> GetRegistryCatalogDataResponseTypeDef:
        """
        Retrieves catalog metadata for a public registry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/get_registry_catalog_data.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#get_registry_catalog_data)
        """

    async def get_repository_catalog_data(
        self, **kwargs: Unpack[GetRepositoryCatalogDataRequestTypeDef]
    ) -> GetRepositoryCatalogDataResponseTypeDef:
        """
        Retrieve catalog metadata for a repository in a public registry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/get_repository_catalog_data.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#get_repository_catalog_data)
        """

    async def get_repository_policy(
        self, **kwargs: Unpack[GetRepositoryPolicyRequestTypeDef]
    ) -> GetRepositoryPolicyResponseTypeDef:
        """
        Retrieves the repository policy for the specified repository.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/get_repository_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#get_repository_policy)
        """

    async def initiate_layer_upload(
        self, **kwargs: Unpack[InitiateLayerUploadRequestTypeDef]
    ) -> InitiateLayerUploadResponseTypeDef:
        """
        Notifies Amazon ECR that you intend to upload an image layer.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/initiate_layer_upload.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#initiate_layer_upload)
        """

    async def list_publisher_reports(
        self, **kwargs: Unpack[ListPublisherReportsRequestTypeDef]
    ) -> ListPublisherReportsResponseTypeDef:
        """
        Lists the publisher reports for your public registry that were created in the
        last 365 days.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/list_publisher_reports.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#list_publisher_reports)
        """

    async def list_tags_for_resource(
        self, **kwargs: Unpack[ListTagsForResourceRequestTypeDef]
    ) -> ListTagsForResourceResponseTypeDef:
        """
        List the tags for an Amazon ECR Public resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/list_tags_for_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#list_tags_for_resource)
        """

    async def put_image(self, **kwargs: Unpack[PutImageRequestTypeDef]) -> PutImageResponseTypeDef:
        """
        Creates or updates the image manifest and tags that are associated with an
        image.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/put_image.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#put_image)
        """

    async def put_premium_repository_catalog_data(
        self, **kwargs: Unpack[PutPremiumRepositoryCatalogDataRequestTypeDef]
    ) -> PutPremiumRepositoryCatalogDataResponseTypeDef:
        """
        Updates the catalog data for a premium repository.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/put_premium_repository_catalog_data.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#put_premium_repository_catalog_data)
        """

    async def put_premium_repository_products(
        self, **kwargs: Unpack[PutPremiumRepositoryProductsRequestTypeDef]
    ) -> PutPremiumRepositoryProductsResponseTypeDef:
        """
        Replaces the list of Amazon Web Services Marketplace products for a premium
        repository.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/put_premium_repository_products.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#put_premium_repository_products)
        """

    async def put_registry_catalog_data(
        self, **kwargs: Unpack[PutRegistryCatalogDataRequestTypeDef]
    ) -> PutRegistryCatalogDataResponseTypeDef:
        """
        Create or update the catalog data for a public registry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/put_registry_catalog_data.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#put_registry_catalog_data)
        """

    async def put_repository_catalog_data(
        self, **kwargs: Unpack[PutRepositoryCatalogDataRequestTypeDef]
    ) -> PutRepositoryCatalogDataResponseTypeDef:
        """
        Creates or updates the catalog data for a repository in a public registry.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/put_repository_catalog_data.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#put_repository_catalog_data)
        """

    async def set_image_status(
        self, **kwargs: Unpack[SetImageStatusRequestTypeDef]
    ) -> SetImageStatusResponseTypeDef:
        """
        Sets the status of an image in a premium repository to <code>ACTIVE</code> or
        <code>DEPRECATED</code>.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/set_image_status.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#set_image_status)
        """

    async def set_premium_repository_policy(
        self, **kwargs: Unpack[SetPremiumRepositoryPolicyRequestTypeDef]
    ) -> SetPremiumRepositoryPolicyResponseTypeDef:
        """
        Applies a repository policy to the specified premium repository to control
        access permissions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/set_premium_repository_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#set_premium_repository_policy)
        """

    async def set_repository_policy(
        self, **kwargs: Unpack[SetRepositoryPolicyRequestTypeDef]
    ) -> SetRepositoryPolicyResponseTypeDef:
        """
        Applies a repository policy to the specified public repository to control
        access permissions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/set_repository_policy.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#set_repository_policy)
        """

    async def set_repository_state(
        self, **kwargs: Unpack[SetRepositoryStateRequestTypeDef]
    ) -> SetRepositoryStateResponseTypeDef:
        """
        Sets the state of a premium repository.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/set_repository_state.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#set_repository_state)
        """

    async def tag_resource(self, **kwargs: Unpack[TagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Associates the specified tags to a resource with the specified
        <code>resourceArn</code>.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/tag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#tag_resource)
        """

    async def untag_resource(self, **kwargs: Unpack[UntagResourceRequestTypeDef]) -> dict[str, Any]:
        """
        Deletes specified tags from a resource.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/untag_resource.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#untag_resource)
        """

    async def upload_layer_part(
        self, **kwargs: Unpack[UploadLayerPartRequestTypeDef]
    ) -> UploadLayerPartResponseTypeDef:
        """
        Uploads an image layer part to Amazon ECR.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/upload_layer_part.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#upload_layer_part)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["describe_entitled_image_tags"]
    ) -> DescribeEntitledImageTagsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["describe_entitled_images"]
    ) -> DescribeEntitledImagesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["describe_entitled_repositories"]
    ) -> DescribeEntitledRepositoriesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["describe_image_scan_findings"]
    ) -> DescribeImageScanFindingsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["describe_image_tags"]
    ) -> DescribeImageTagsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["describe_images"]
    ) -> DescribeImagesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["describe_premium_repositories"]
    ) -> DescribePremiumRepositoriesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["describe_registries"]
    ) -> DescribeRegistriesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["describe_repositories"]
    ) -> DescribeRepositoriesPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#get_paginator)
        """

    @overload  # type: ignore[override]
    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["list_publisher_reports"]
    ) -> ListPublisherReportsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/get_paginator.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#get_paginator)
        """

    def get_waiter(  # type: ignore[override]
        self, waiter_name: Literal["image_scan_complete"]
    ) -> ImageScanCompleteWaiter:
        """
        Returns an object that can wait for some condition.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public/client/get_waiter.html)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/#get_waiter)
        """

    async def __aenter__(self) -> Self:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public.html#ECRPublic.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/)
        """

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ecr-public.html#ECRPublic.Client)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/client/)
        """
