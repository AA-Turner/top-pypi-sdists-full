"""
Type annotations for marketplace-reporting service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_marketplace_reporting/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_marketplace_reporting.type_defs import CreateDataSubscriptionInputTypeDef

    data: CreateDataSubscriptionInputTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime

from .literals import DeliveryStatusType

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "CreateDataSubscriptionInputTypeDef",
    "CreateDataSubscriptionOutputTypeDef",
    "DataSubscriptionSummaryTypeDef",
    "DeleteDataSubscriptionInputTypeDef",
    "GetBuyerDashboardInputTypeDef",
    "GetBuyerDashboardOutputTypeDef",
    "GetDataSubscriptionInputTypeDef",
    "GetDataSubscriptionOutputTypeDef",
    "ListDataSubscriptionsInputPaginateTypeDef",
    "ListDataSubscriptionsInputTypeDef",
    "ListDataSubscriptionsOutputTypeDef",
    "ListTagsForResourceInputTypeDef",
    "ListTagsForResourceOutputTypeDef",
    "PaginatorConfigTypeDef",
    "ResponseMetadataTypeDef",
    "TagResourceInputTypeDef",
    "UntagResourceInputTypeDef",
)


class CreateDataSubscriptionInputTypeDef(TypedDict):
    datasetIdentifier: str
    deliveryMethod: Literal["S3"]
    s3Arn: str
    kmsKeyArn: str
    clientToken: NotRequired[str]
    tags: NotRequired[Mapping[str, str]]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class DataSubscriptionSummaryTypeDef(TypedDict):
    dataSubscriptionIdentifier: str
    datasetIdentifier: str


class DeleteDataSubscriptionInputTypeDef(TypedDict):
    dataSubscriptionIdentifier: str


class GetBuyerDashboardInputTypeDef(TypedDict):
    dashboardIdentifier: str
    embeddingDomains: Sequence[str]


class GetDataSubscriptionInputTypeDef(TypedDict):
    dataSubscriptionIdentifier: str


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListDataSubscriptionsInputTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListTagsForResourceInputTypeDef(TypedDict):
    resourceArn: str


class TagResourceInputTypeDef(TypedDict):
    resourceArn: str
    tags: Mapping[str, str]


class UntagResourceInputTypeDef(TypedDict):
    resourceArn: str
    tagKeys: Sequence[str]


class CreateDataSubscriptionOutputTypeDef(TypedDict):
    dataSubscriptionIdentifier: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetBuyerDashboardOutputTypeDef(TypedDict):
    embedUrl: str
    dashboardIdentifier: str
    embeddingDomains: list[str]
    ResponseMetadata: ResponseMetadataTypeDef


class GetDataSubscriptionOutputTypeDef(TypedDict):
    dataSubscriptionIdentifier: str
    datasetIdentifier: str
    deliveryMethod: Literal["S3"]
    s3Arn: str
    kmsKeyArn: str
    createTimestamp: datetime
    deliveryCompleteness: datetime
    deliveryStatus: DeliveryStatusType
    deliveryStatusMessage: str
    deleteTimestamp: datetime
    ResponseMetadata: ResponseMetadataTypeDef


class ListTagsForResourceOutputTypeDef(TypedDict):
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class ListDataSubscriptionsOutputTypeDef(TypedDict):
    dataSubscriptions: list[DataSubscriptionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListDataSubscriptionsInputPaginateTypeDef(TypedDict):
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]
