"""
Type annotations for ecr-public service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ecr_public/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_ecr_public.type_defs import AssociateRepositoriesRequestTypeDef

    data: AssociateRepositoriesRequestTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Sequence
from datetime import datetime
from typing import IO, Any, Union

from aiobotocore.response import StreamingBody

from .literals import (
    FindingSeverityType,
    ImageFailureCodeType,
    ImageStatusType,
    LayerAvailabilityType,
    LayerFailureCodeType,
    PublisherReportGranularityType,
    PublisherReportTypeType,
    RegistryAliasStatusType,
    RegistryPremiumStatusType,
    RepositoryArtifactTypeType,
    RepositoryBadgeType,
    RepositoryCategoryType,
    RepositoryStateType,
    RepositoryTypeType,
    ScanStatusType,
)

if sys.version_info >= (3, 12):
    from typing import NotRequired, TypedDict
else:
    from typing_extensions import NotRequired, TypedDict


__all__ = (
    "AssociateRepositoriesRequestTypeDef",
    "AssociateRepositoriesResponseTypeDef",
    "AssociatedRepositoryTypeDef",
    "AuthorizationDataTypeDef",
    "BatchCheckLayerAvailabilityRequestTypeDef",
    "BatchCheckLayerAvailabilityResponseTypeDef",
    "BatchDeleteImageRequestTypeDef",
    "BatchDeleteImageResponseTypeDef",
    "BlobTypeDef",
    "CompleteLayerUploadRequestTypeDef",
    "CompleteLayerUploadResponseTypeDef",
    "ContainerImageDetailsTypeDef",
    "CreatePremiumRepositoryRequestTypeDef",
    "CreatePremiumRepositoryResponseTypeDef",
    "CreateRepositoryRequestTypeDef",
    "CreateRepositoryResponseTypeDef",
    "CvssScoreAdjustmentTypeDef",
    "CvssScoreDetailsTypeDef",
    "CvssScoreTypeDef",
    "DeletePremiumRepositoryPolicyRequestTypeDef",
    "DeletePremiumRepositoryPolicyResponseTypeDef",
    "DeletePremiumRepositoryRequestTypeDef",
    "DeletePremiumRepositoryResponseTypeDef",
    "DeleteRepositoryPolicyRequestTypeDef",
    "DeleteRepositoryPolicyResponseTypeDef",
    "DeleteRepositoryRequestTypeDef",
    "DeleteRepositoryResponseTypeDef",
    "DescribeEntitledImageTagsRequestPaginateTypeDef",
    "DescribeEntitledImageTagsRequestTypeDef",
    "DescribeEntitledImageTagsResponseTypeDef",
    "DescribeEntitledImagesRequestPaginateTypeDef",
    "DescribeEntitledImagesRequestTypeDef",
    "DescribeEntitledImagesResponseTypeDef",
    "DescribeEntitledRepositoriesRequestPaginateTypeDef",
    "DescribeEntitledRepositoriesRequestTypeDef",
    "DescribeEntitledRepositoriesResponseTypeDef",
    "DescribeImageScanFindingsRequestPaginateTypeDef",
    "DescribeImageScanFindingsRequestTypeDef",
    "DescribeImageScanFindingsRequestWaitTypeDef",
    "DescribeImageScanFindingsResponseTypeDef",
    "DescribeImageTagsRequestPaginateTypeDef",
    "DescribeImageTagsRequestTypeDef",
    "DescribeImageTagsResponseTypeDef",
    "DescribeImagesRequestPaginateTypeDef",
    "DescribeImagesRequestTypeDef",
    "DescribeImagesResponseTypeDef",
    "DescribePremiumRepositoriesRequestPaginateTypeDef",
    "DescribePremiumRepositoriesRequestTypeDef",
    "DescribePremiumRepositoriesResponseTypeDef",
    "DescribeRegistriesRequestPaginateTypeDef",
    "DescribeRegistriesRequestTypeDef",
    "DescribeRegistriesResponseTypeDef",
    "DescribeRepositoriesRequestPaginateTypeDef",
    "DescribeRepositoriesRequestTypeDef",
    "DescribeRepositoriesResponseTypeDef",
    "DisassociateRepositoriesRequestTypeDef",
    "DisassociateRepositoriesResponseTypeDef",
    "EntitledImageDetailTypeDef",
    "EntitledImageTagDetailTypeDef",
    "EntitledRepositoryTypeDef",
    "GetAuthorizationTokenResponseTypeDef",
    "GetDownloadUrlForPublisherReportRequestTypeDef",
    "GetDownloadUrlForPublisherReportResponseTypeDef",
    "GetPremiumRepositoryCatalogDataRequestTypeDef",
    "GetPremiumRepositoryCatalogDataResponseTypeDef",
    "GetPremiumRepositoryPolicyRequestTypeDef",
    "GetPremiumRepositoryPolicyResponseTypeDef",
    "GetRegistryCatalogDataResponseTypeDef",
    "GetRepositoryCatalogDataRequestTypeDef",
    "GetRepositoryCatalogDataResponseTypeDef",
    "GetRepositoryPolicyRequestTypeDef",
    "GetRepositoryPolicyResponseTypeDef",
    "ImageDetailTypeDef",
    "ImageFailureTypeDef",
    "ImageIdentifierTypeDef",
    "ImageScanFindingTypeDef",
    "ImageScanFindingsTypeDef",
    "ImageScanStatusTypeDef",
    "ImageTagDetailTypeDef",
    "ImageTypeDef",
    "InitiateLayerUploadRequestTypeDef",
    "InitiateLayerUploadResponseTypeDef",
    "LayerFailureTypeDef",
    "LayerTypeDef",
    "ListPublisherReportsRequestPaginateTypeDef",
    "ListPublisherReportsRequestTypeDef",
    "ListPublisherReportsResponseTypeDef",
    "ListTagsForResourceRequestTypeDef",
    "ListTagsForResourceResponseTypeDef",
    "PackageVulnerabilityDetailsTypeDef",
    "PaginatorConfigTypeDef",
    "PremiumRepositoryTypeDef",
    "PublisherReportPeriodTypeDef",
    "PublisherReportTypeDef",
    "PutImageRequestTypeDef",
    "PutImageResponseTypeDef",
    "PutPremiumRepositoryCatalogDataRequestTypeDef",
    "PutPremiumRepositoryCatalogDataResponseTypeDef",
    "PutPremiumRepositoryProductsRequestTypeDef",
    "PutPremiumRepositoryProductsResponseTypeDef",
    "PutRegistryCatalogDataRequestTypeDef",
    "PutRegistryCatalogDataResponseTypeDef",
    "PutRepositoryCatalogDataRequestTypeDef",
    "PutRepositoryCatalogDataResponseTypeDef",
    "RecommendationTypeDef",
    "ReferencedImageDetailTypeDef",
    "RegistryAliasTypeDef",
    "RegistryCatalogDataTypeDef",
    "RegistryTypeDef",
    "RemediationTypeDef",
    "RepositoryCatalogDataInputTypeDef",
    "RepositoryCatalogDataTypeDef",
    "RepositoryTypeDef",
    "ResourceDetailsTypeDef",
    "ResourceTypeDef",
    "ResponseMetadataTypeDef",
    "ScoreDetailsTypeDef",
    "SetImageStatusRequestTypeDef",
    "SetImageStatusResponseTypeDef",
    "SetPremiumRepositoryPolicyRequestTypeDef",
    "SetPremiumRepositoryPolicyResponseTypeDef",
    "SetRepositoryPolicyRequestTypeDef",
    "SetRepositoryPolicyResponseTypeDef",
    "SetRepositoryStateRequestTypeDef",
    "SetRepositoryStateResponseTypeDef",
    "TagResourceRequestTypeDef",
    "TagTypeDef",
    "UntagResourceRequestTypeDef",
    "UploadLayerPartRequestTypeDef",
    "UploadLayerPartResponseTypeDef",
    "VulnerablePackageTypeDef",
    "WaiterConfigTypeDef",
)


class AssociateRepositoriesRequestTypeDef(TypedDict):
    repositoryName: str
    repositoryType: RepositoryTypeType
    associatedRepositoryName: str
    associatedRepositoryType: RepositoryTypeType
    registryId: NotRequired[str]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class AssociatedRepositoryTypeDef(TypedDict):
    repositoryName: NotRequired[str]
    repositoryType: NotRequired[RepositoryTypeType]


class AuthorizationDataTypeDef(TypedDict):
    authorizationToken: NotRequired[str]
    expiresAt: NotRequired[datetime]


class BatchCheckLayerAvailabilityRequestTypeDef(TypedDict):
    repositoryName: str
    layerDigests: Sequence[str]
    registryId: NotRequired[str]
    repositoryType: NotRequired[RepositoryTypeType]


class LayerFailureTypeDef(TypedDict):
    layerDigest: NotRequired[str]
    failureCode: NotRequired[LayerFailureCodeType]
    failureReason: NotRequired[str]


class LayerTypeDef(TypedDict):
    layerDigest: NotRequired[str]
    layerAvailability: NotRequired[LayerAvailabilityType]
    layerSize: NotRequired[int]
    mediaType: NotRequired[str]


class ImageIdentifierTypeDef(TypedDict):
    imageDigest: NotRequired[str]
    imageTag: NotRequired[str]


BlobTypeDef = Union[str, bytes, IO[Any], StreamingBody]


class CompleteLayerUploadRequestTypeDef(TypedDict):
    repositoryName: str
    uploadId: str
    layerDigests: Sequence[str]
    registryId: NotRequired[str]
    repositoryType: NotRequired[RepositoryTypeType]


class ContainerImageDetailsTypeDef(TypedDict):
    architecture: NotRequired[str]
    author: NotRequired[str]
    imageHash: NotRequired[str]
    imageTags: NotRequired[list[str]]
    platform: NotRequired[str]
    pushedAt: NotRequired[datetime]
    registry: NotRequired[str]
    repositoryName: NotRequired[str]


class TagTypeDef(TypedDict):
    Key: NotRequired[str]
    Value: NotRequired[str]


class RepositoryCatalogDataTypeDef(TypedDict):
    description: NotRequired[str]
    architectures: NotRequired[list[str]]
    operatingSystems: NotRequired[list[str]]
    logoUrl: NotRequired[str]
    aboutText: NotRequired[str]
    usageText: NotRequired[str]
    marketplaceCertified: NotRequired[bool]
    categories: NotRequired[list[RepositoryCategoryType]]
    badges: NotRequired[list[RepositoryBadgeType]]
    artifactTypes: NotRequired[list[RepositoryArtifactTypeType]]


class CvssScoreAdjustmentTypeDef(TypedDict):
    metric: NotRequired[str]
    reason: NotRequired[str]


class CvssScoreTypeDef(TypedDict):
    baseScore: NotRequired[float]
    scoringVector: NotRequired[str]
    source: NotRequired[str]
    version: NotRequired[str]


class DeletePremiumRepositoryPolicyRequestTypeDef(TypedDict):
    repositoryName: str
    registryId: NotRequired[str]


class DeletePremiumRepositoryRequestTypeDef(TypedDict):
    repositoryName: str
    registryId: NotRequired[str]


class DeleteRepositoryPolicyRequestTypeDef(TypedDict):
    repositoryName: str
    registryId: NotRequired[str]


class DeleteRepositoryRequestTypeDef(TypedDict):
    repositoryName: str
    registryId: NotRequired[str]
    force: NotRequired[bool]


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class DescribeEntitledImageTagsRequestTypeDef(TypedDict):
    repositoryName: str
    registryAlias: str
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class EntitledImageDetailTypeDef(TypedDict):
    repositoryName: NotRequired[str]
    imageDigest: NotRequired[str]
    imageTags: NotRequired[list[str]]
    imageSizeInBytes: NotRequired[int]
    imagePushedAt: NotRequired[datetime]
    imageManifestMediaType: NotRequired[str]
    artifactMediaType: NotRequired[str]
    imageStatus: NotRequired[ImageStatusType]
    scheduledDeletionAt: NotRequired[datetime]


class DescribeEntitledRepositoriesRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class EntitledRepositoryTypeDef(TypedDict):
    registryAlias: NotRequired[str]
    repositoryName: NotRequired[str]
    repositoryArn: NotRequired[str]
    repositoryUri: NotRequired[str]
    state: NotRequired[RepositoryStateType]
    entitledViaProductId: NotRequired[str]
    registryDisplayName: NotRequired[str]


class WaiterConfigTypeDef(TypedDict):
    Delay: NotRequired[int]
    MaxAttempts: NotRequired[int]


class ImageScanStatusTypeDef(TypedDict):
    status: NotRequired[ScanStatusType]
    description: NotRequired[str]


class DescribeImageTagsRequestTypeDef(TypedDict):
    repositoryName: str
    registryId: NotRequired[str]
    repositoryType: NotRequired[RepositoryTypeType]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ImageDetailTypeDef(TypedDict):
    registryId: NotRequired[str]
    repositoryName: NotRequired[str]
    repositoryType: NotRequired[RepositoryTypeType]
    imageDigest: NotRequired[str]
    imageTags: NotRequired[list[str]]
    imageSizeInBytes: NotRequired[int]
    imagePushedAt: NotRequired[datetime]
    imageManifestMediaType: NotRequired[str]
    artifactMediaType: NotRequired[str]
    subjectManifestDigest: NotRequired[str]
    imageStatus: NotRequired[ImageStatusType]
    scheduledDeletionAt: NotRequired[datetime]


class DescribePremiumRepositoriesRequestTypeDef(TypedDict):
    registryId: NotRequired[str]
    repositoryNames: NotRequired[Sequence[str]]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class DescribeRegistriesRequestTypeDef(TypedDict):
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class DescribeRepositoriesRequestTypeDef(TypedDict):
    registryId: NotRequired[str]
    repositoryNames: NotRequired[Sequence[str]]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class DisassociateRepositoriesRequestTypeDef(TypedDict):
    repositoryName: str
    repositoryType: RepositoryTypeType
    associatedRepositoryName: str
    associatedRepositoryType: RepositoryTypeType
    registryId: NotRequired[str]


class ReferencedImageDetailTypeDef(TypedDict):
    imageDigest: NotRequired[str]
    imageSizeInBytes: NotRequired[int]
    imagePushedAt: NotRequired[datetime]
    imageManifestMediaType: NotRequired[str]
    artifactMediaType: NotRequired[str]
    imageStatus: NotRequired[ImageStatusType]
    scheduledDeletionAt: NotRequired[datetime]


class GetDownloadUrlForPublisherReportRequestTypeDef(TypedDict):
    reportId: str


class GetPremiumRepositoryCatalogDataRequestTypeDef(TypedDict):
    repositoryName: str
    registryId: NotRequired[str]


class GetPremiumRepositoryPolicyRequestTypeDef(TypedDict):
    repositoryName: str
    registryId: NotRequired[str]


class RegistryCatalogDataTypeDef(TypedDict):
    displayName: NotRequired[str]
    description: NotRequired[str]
    logoUrl: NotRequired[str]


class GetRepositoryCatalogDataRequestTypeDef(TypedDict):
    repositoryName: str
    registryId: NotRequired[str]


class GetRepositoryPolicyRequestTypeDef(TypedDict):
    repositoryName: str
    registryId: NotRequired[str]


class InitiateLayerUploadRequestTypeDef(TypedDict):
    repositoryName: str
    registryId: NotRequired[str]
    repositoryType: NotRequired[RepositoryTypeType]


class ListPublisherReportsRequestTypeDef(TypedDict):
    reportType: NotRequired[PublisherReportTypeType]
    granularity: NotRequired[PublisherReportGranularityType]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListTagsForResourceRequestTypeDef(TypedDict):
    resourceArn: str


class VulnerablePackageTypeDef(TypedDict):
    arch: NotRequired[str]
    epoch: NotRequired[int]
    filePath: NotRequired[str]
    name: NotRequired[str]
    packageManager: NotRequired[str]
    release: NotRequired[str]
    sourceLayerHash: NotRequired[str]
    version: NotRequired[str]
    fixedInVersion: NotRequired[str]


class PublisherReportPeriodTypeDef(TypedDict):
    startDate: str
    endDate: str


class PutImageRequestTypeDef(TypedDict):
    repositoryName: str
    imageManifest: str
    registryId: NotRequired[str]
    repositoryType: NotRequired[RepositoryTypeType]
    imageManifestMediaType: NotRequired[str]
    imageTag: NotRequired[str]
    imageDigest: NotRequired[str]


class PutPremiumRepositoryProductsRequestTypeDef(TypedDict):
    repositoryName: str
    marketplaceProducts: Sequence[str]
    registryId: NotRequired[str]


class RecommendationTypeDef(TypedDict):
    url: NotRequired[str]
    text: NotRequired[str]


class RegistryAliasTypeDef(TypedDict):
    name: str
    status: RegistryAliasStatusType
    primaryRegistryAlias: bool
    defaultRegistryAlias: bool


class SetPremiumRepositoryPolicyRequestTypeDef(TypedDict):
    repositoryName: str
    policyText: str
    registryId: NotRequired[str]
    force: NotRequired[bool]


class SetRepositoryPolicyRequestTypeDef(TypedDict):
    repositoryName: str
    policyText: str
    registryId: NotRequired[str]
    force: NotRequired[bool]


class SetRepositoryStateRequestTypeDef(TypedDict):
    repositoryName: str
    repositoryType: RepositoryTypeType
    state: RepositoryStateType
    registryId: NotRequired[str]


class UntagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tagKeys: Sequence[str]


class AssociateRepositoriesResponseTypeDef(TypedDict):
    registryId: str
    repositoryName: str
    repositoryType: RepositoryTypeType
    associatedRepositoryName: str
    associatedRepositoryType: RepositoryTypeType
    ResponseMetadata: ResponseMetadataTypeDef


class CompleteLayerUploadResponseTypeDef(TypedDict):
    registryId: str
    repositoryName: str
    repositoryType: RepositoryTypeType
    uploadId: str
    layerDigest: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeletePremiumRepositoryPolicyResponseTypeDef(TypedDict):
    registryId: str
    repositoryName: str
    policyText: str
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteRepositoryPolicyResponseTypeDef(TypedDict):
    registryId: str
    repositoryName: str
    policyText: str
    ResponseMetadata: ResponseMetadataTypeDef


class DisassociateRepositoriesResponseTypeDef(TypedDict):
    registryId: str
    repositoryName: str
    repositoryType: RepositoryTypeType
    associatedRepositoryName: str
    associatedRepositoryType: RepositoryTypeType
    ResponseMetadata: ResponseMetadataTypeDef


class GetDownloadUrlForPublisherReportResponseTypeDef(TypedDict):
    reportId: str
    downloadUrl: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetPremiumRepositoryPolicyResponseTypeDef(TypedDict):
    registryId: str
    repositoryName: str
    policyText: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetRepositoryPolicyResponseTypeDef(TypedDict):
    registryId: str
    repositoryName: str
    policyText: str
    ResponseMetadata: ResponseMetadataTypeDef


class InitiateLayerUploadResponseTypeDef(TypedDict):
    uploadId: str
    partSize: int
    ResponseMetadata: ResponseMetadataTypeDef


class PutPremiumRepositoryProductsResponseTypeDef(TypedDict):
    registryId: str
    repositoryName: str
    marketplaceProducts: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class SetPremiumRepositoryPolicyResponseTypeDef(TypedDict):
    registryId: str
    repositoryName: str
    policyText: str
    ResponseMetadata: ResponseMetadataTypeDef


class SetRepositoryPolicyResponseTypeDef(TypedDict):
    registryId: str
    repositoryName: str
    policyText: str
    ResponseMetadata: ResponseMetadataTypeDef


class SetRepositoryStateResponseTypeDef(TypedDict):
    registryId: str
    repositoryName: str
    repositoryType: RepositoryTypeType
    state: RepositoryStateType
    ResponseMetadata: ResponseMetadataTypeDef


class UploadLayerPartResponseTypeDef(TypedDict):
    registryId: str
    repositoryName: str
    repositoryType: RepositoryTypeType
    uploadId: str
    lastByteReceived: int
    ResponseMetadata: ResponseMetadataTypeDef


class PremiumRepositoryTypeDef(TypedDict):
    repositoryArn: NotRequired[str]
    registryId: NotRequired[str]
    repositoryName: NotRequired[str]
    repositoryUri: NotRequired[str]
    createdAt: NotRequired[datetime]
    marketplaceProducts: NotRequired[list[str]]
    associatedRepositories: NotRequired[list[AssociatedRepositoryTypeDef]]
    state: NotRequired[RepositoryStateType]


class RepositoryTypeDef(TypedDict):
    repositoryArn: NotRequired[str]
    registryId: NotRequired[str]
    repositoryName: NotRequired[str]
    repositoryUri: NotRequired[str]
    createdAt: NotRequired[datetime]
    associatedRepositories: NotRequired[list[AssociatedRepositoryTypeDef]]


class GetAuthorizationTokenResponseTypeDef(TypedDict):
    authorizationData: AuthorizationDataTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class BatchCheckLayerAvailabilityResponseTypeDef(TypedDict):
    layers: list[LayerTypeDef]
    failures: list[LayerFailureTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class BatchDeleteImageRequestTypeDef(TypedDict):
    repositoryName: str
    imageIds: Sequence[ImageIdentifierTypeDef]
    registryId: NotRequired[str]
    repositoryType: NotRequired[RepositoryTypeType]


class DescribeEntitledImagesRequestTypeDef(TypedDict):
    repositoryName: str
    registryAlias: str
    imageIds: NotRequired[Sequence[ImageIdentifierTypeDef]]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class DescribeImageScanFindingsRequestTypeDef(TypedDict):
    repositoryName: str
    imageId: ImageIdentifierTypeDef
    registryId: NotRequired[str]
    repositoryType: NotRequired[RepositoryTypeType]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class DescribeImagesRequestTypeDef(TypedDict):
    repositoryName: str
    registryId: NotRequired[str]
    repositoryType: NotRequired[RepositoryTypeType]
    imageIds: NotRequired[Sequence[ImageIdentifierTypeDef]]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]


class ImageFailureTypeDef(TypedDict):
    imageId: NotRequired[ImageIdentifierTypeDef]
    failureCode: NotRequired[ImageFailureCodeType]
    failureReason: NotRequired[str]


class ImageTypeDef(TypedDict):
    registryId: NotRequired[str]
    repositoryName: NotRequired[str]
    repositoryType: NotRequired[RepositoryTypeType]
    imageId: NotRequired[ImageIdentifierTypeDef]
    imageManifest: NotRequired[str]
    imageManifestMediaType: NotRequired[str]
    subjectManifestDigest: NotRequired[str]


class SetImageStatusRequestTypeDef(TypedDict):
    repositoryName: str
    repositoryType: RepositoryTypeType
    imageId: ImageIdentifierTypeDef
    status: ImageStatusType
    registryId: NotRequired[str]
    deprecationPeriodDays: NotRequired[int]


class SetImageStatusResponseTypeDef(TypedDict):
    repositoryName: str
    repositoryType: RepositoryTypeType
    imageId: ImageIdentifierTypeDef
    status: ImageStatusType
    scheduledDeletionAt: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class PutRegistryCatalogDataRequestTypeDef(TypedDict):
    displayName: NotRequired[str]
    description: NotRequired[str]
    logoImageBlob: NotRequired[BlobTypeDef]


class RepositoryCatalogDataInputTypeDef(TypedDict):
    description: NotRequired[str]
    architectures: NotRequired[Sequence[str]]
    operatingSystems: NotRequired[Sequence[str]]
    logoImageBlob: NotRequired[BlobTypeDef]
    aboutText: NotRequired[str]
    usageText: NotRequired[str]
    categories: NotRequired[Sequence[RepositoryCategoryType]]


class UploadLayerPartRequestTypeDef(TypedDict):
    repositoryName: str
    uploadId: str
    partFirstByte: int
    partLastByte: int
    layerPartBlob: BlobTypeDef
    registryId: NotRequired[str]
    repositoryType: NotRequired[RepositoryTypeType]


class ResourceDetailsTypeDef(TypedDict):
    containerImage: NotRequired[ContainerImageDetailsTypeDef]


class ListTagsForResourceResponseTypeDef(TypedDict):
    tags: list[TagTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class TagResourceRequestTypeDef(TypedDict):
    resourceArn: str
    tags: Sequence[TagTypeDef]


class GetPremiumRepositoryCatalogDataResponseTypeDef(TypedDict):
    registryId: str
    repositoryName: str
    catalogData: RepositoryCatalogDataTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetRepositoryCatalogDataResponseTypeDef(TypedDict):
    catalogData: RepositoryCatalogDataTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PutPremiumRepositoryCatalogDataResponseTypeDef(TypedDict):
    registryId: str
    repositoryName: str
    catalogData: RepositoryCatalogDataTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PutRepositoryCatalogDataResponseTypeDef(TypedDict):
    catalogData: RepositoryCatalogDataTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CvssScoreDetailsTypeDef(TypedDict):
    adjustments: NotRequired[list[CvssScoreAdjustmentTypeDef]]
    score: NotRequired[float]
    scoreSource: NotRequired[str]
    scoringVector: NotRequired[str]
    version: NotRequired[str]


class DescribeEntitledImageTagsRequestPaginateTypeDef(TypedDict):
    repositoryName: str
    registryAlias: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeEntitledImagesRequestPaginateTypeDef(TypedDict):
    repositoryName: str
    registryAlias: str
    imageIds: NotRequired[Sequence[ImageIdentifierTypeDef]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeEntitledRepositoriesRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeImageScanFindingsRequestPaginateTypeDef(TypedDict):
    repositoryName: str
    imageId: ImageIdentifierTypeDef
    registryId: NotRequired[str]
    repositoryType: NotRequired[RepositoryTypeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeImageTagsRequestPaginateTypeDef(TypedDict):
    repositoryName: str
    registryId: NotRequired[str]
    repositoryType: NotRequired[RepositoryTypeType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeImagesRequestPaginateTypeDef(TypedDict):
    repositoryName: str
    registryId: NotRequired[str]
    repositoryType: NotRequired[RepositoryTypeType]
    imageIds: NotRequired[Sequence[ImageIdentifierTypeDef]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribePremiumRepositoriesRequestPaginateTypeDef(TypedDict):
    registryId: NotRequired[str]
    repositoryNames: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeRegistriesRequestPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeRepositoriesRequestPaginateTypeDef(TypedDict):
    registryId: NotRequired[str]
    repositoryNames: NotRequired[Sequence[str]]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListPublisherReportsRequestPaginateTypeDef(TypedDict):
    reportType: NotRequired[PublisherReportTypeType]
    granularity: NotRequired[PublisherReportGranularityType]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class DescribeEntitledImagesResponseTypeDef(TypedDict):
    repositoryName: str
    registryAlias: str
    imageDetails: list[EntitledImageDetailTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class DescribeEntitledRepositoriesResponseTypeDef(TypedDict):
    repositories: list[EntitledRepositoryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class DescribeImageScanFindingsRequestWaitTypeDef(TypedDict):
    repositoryName: str
    imageId: ImageIdentifierTypeDef
    registryId: NotRequired[str]
    repositoryType: NotRequired[RepositoryTypeType]
    nextToken: NotRequired[str]
    maxResults: NotRequired[int]
    WaiterConfig: NotRequired[WaiterConfigTypeDef]


class DescribeImagesResponseTypeDef(TypedDict):
    imageDetails: list[ImageDetailTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class EntitledImageTagDetailTypeDef(TypedDict):
    imageTag: NotRequired[str]
    createdAt: NotRequired[datetime]
    imageDetail: NotRequired[ReferencedImageDetailTypeDef]


class ImageTagDetailTypeDef(TypedDict):
    imageTag: NotRequired[str]
    createdAt: NotRequired[datetime]
    imageDetail: NotRequired[ReferencedImageDetailTypeDef]


class GetRegistryCatalogDataResponseTypeDef(TypedDict):
    registryCatalogData: RegistryCatalogDataTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PutRegistryCatalogDataResponseTypeDef(TypedDict):
    registryCatalogData: RegistryCatalogDataTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PackageVulnerabilityDetailsTypeDef(TypedDict):
    cvss: NotRequired[list[CvssScoreTypeDef]]
    referenceUrls: NotRequired[list[str]]
    relatedVulnerabilities: NotRequired[list[str]]
    source: NotRequired[str]
    sourceUrl: NotRequired[str]
    vendorCreatedAt: NotRequired[datetime]
    vendorSeverity: NotRequired[str]
    vendorUpdatedAt: NotRequired[datetime]
    vulnerabilityId: NotRequired[str]
    vulnerablePackages: NotRequired[list[VulnerablePackageTypeDef]]


class PublisherReportTypeDef(TypedDict):
    reportId: str
    reportType: PublisherReportTypeType
    granularity: PublisherReportGranularityType
    period: PublisherReportPeriodTypeDef
    sizeInBytes: int
    createdAt: datetime


class RemediationTypeDef(TypedDict):
    recommendation: NotRequired[RecommendationTypeDef]


class RegistryTypeDef(TypedDict):
    registryId: str
    registryArn: str
    registryUri: str
    verified: bool
    aliases: list[RegistryAliasTypeDef]
    premiumStatus: NotRequired[RegistryPremiumStatusType]
    premiumRegistryUri: NotRequired[str]


class CreatePremiumRepositoryResponseTypeDef(TypedDict):
    premiumRepository: PremiumRepositoryTypeDef
    catalogData: RepositoryCatalogDataTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeletePremiumRepositoryResponseTypeDef(TypedDict):
    premiumRepository: PremiumRepositoryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribePremiumRepositoriesResponseTypeDef(TypedDict):
    repositories: list[PremiumRepositoryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class CreateRepositoryResponseTypeDef(TypedDict):
    repository: RepositoryTypeDef
    catalogData: RepositoryCatalogDataTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DeleteRepositoryResponseTypeDef(TypedDict):
    repository: RepositoryTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class DescribeRepositoriesResponseTypeDef(TypedDict):
    repositories: list[RepositoryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class BatchDeleteImageResponseTypeDef(TypedDict):
    imageIds: list[ImageIdentifierTypeDef]
    failures: list[ImageFailureTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class PutImageResponseTypeDef(TypedDict):
    image: ImageTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreatePremiumRepositoryRequestTypeDef(TypedDict):
    repositoryName: str
    marketplaceProducts: Sequence[str]
    catalogData: NotRequired[RepositoryCatalogDataInputTypeDef]
    tags: NotRequired[Sequence[TagTypeDef]]


class CreateRepositoryRequestTypeDef(TypedDict):
    repositoryName: str
    catalogData: NotRequired[RepositoryCatalogDataInputTypeDef]
    tags: NotRequired[Sequence[TagTypeDef]]


class PutPremiumRepositoryCatalogDataRequestTypeDef(TypedDict):
    repositoryName: str
    catalogData: RepositoryCatalogDataInputTypeDef
    registryId: NotRequired[str]


class PutRepositoryCatalogDataRequestTypeDef(TypedDict):
    repositoryName: str
    catalogData: RepositoryCatalogDataInputTypeDef
    registryId: NotRequired[str]


ResourceTypeDef = TypedDict(
    "ResourceTypeDef",
    {
        "details": NotRequired[ResourceDetailsTypeDef],
        "type": NotRequired[str],
    },
)


class ScoreDetailsTypeDef(TypedDict):
    cvss: NotRequired[CvssScoreDetailsTypeDef]


class DescribeEntitledImageTagsResponseTypeDef(TypedDict):
    repositoryName: str
    registryAlias: str
    imageTagDetails: list[EntitledImageTagDetailTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class DescribeImageTagsResponseTypeDef(TypedDict):
    imageTagDetails: list[ImageTagDetailTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListPublisherReportsResponseTypeDef(TypedDict):
    reports: list[PublisherReportTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class DescribeRegistriesResponseTypeDef(TypedDict):
    registries: list[RegistryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


ImageScanFindingTypeDef = TypedDict(
    "ImageScanFindingTypeDef",
    {
        "awsAccountId": NotRequired[str],
        "findingId": NotRequired[str],
        "description": NotRequired[str],
        "firstObservedAt": NotRequired[datetime],
        "lastObservedAt": NotRequired[datetime],
        "packageVulnerabilityDetails": NotRequired[PackageVulnerabilityDetailsTypeDef],
        "remediation": NotRequired[RemediationTypeDef],
        "resources": NotRequired[list[ResourceTypeDef]],
        "score": NotRequired[float],
        "scoreDetails": NotRequired[ScoreDetailsTypeDef],
        "severity": NotRequired[str],
        "status": NotRequired[str],
        "title": NotRequired[str],
        "type": NotRequired[str],
        "updatedAt": NotRequired[datetime],
        "fixAvailable": NotRequired[str],
        "exploitAvailable": NotRequired[str],
    },
)


class ImageScanFindingsTypeDef(TypedDict):
    imageScanCompletedAt: NotRequired[datetime]
    vulnerabilitySourceUpdatedAt: NotRequired[datetime]
    findingSeverityCounts: NotRequired[dict[FindingSeverityType, int]]
    findings: NotRequired[list[ImageScanFindingTypeDef]]


class DescribeImageScanFindingsResponseTypeDef(TypedDict):
    registryId: str
    repositoryName: str
    imageId: ImageIdentifierTypeDef
    imageScanStatus: ImageScanStatusTypeDef
    imageScanFindings: ImageScanFindingsTypeDef
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]
