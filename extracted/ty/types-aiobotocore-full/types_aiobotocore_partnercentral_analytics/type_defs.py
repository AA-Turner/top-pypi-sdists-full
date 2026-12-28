"""
Type annotations for partnercentral-analytics service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_partnercentral_analytics/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_partnercentral_analytics.type_defs import CreateDataSubscriptionInputTypeDef

    data: CreateDataSubscriptionInputTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime

from .literals import DeliveryStateType, DeliveryStatusType

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "CreateDataSubscriptionInputTypeDef",
    "CreateDataSubscriptionOutputTypeDef",
    "DataSubscriptionSummaryTypeDef",
    "DeleteDataSubscriptionInputTypeDef",
    "GetDataSubscriptionInputTypeDef",
    "GetDataSubscriptionOutputTypeDef",
    "InitialDeliveryProgressTypeDef",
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
    catalog: str
    datasetName: str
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


class InitialDeliveryProgressTypeDef(TypedDict):
    daysDelivered: NotRequired[int]
    daysTotal: NotRequired[int]


class DeleteDataSubscriptionInputTypeDef(TypedDict):
    catalog: str
    dataSubscriptionIdentifier: str


class GetDataSubscriptionInputTypeDef(TypedDict):
    catalog: str
    dataSubscriptionIdentifier: str


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListDataSubscriptionsInputTypeDef(TypedDict):
    catalog: str
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]


class ListTagsForResourceInputTypeDef(TypedDict):
    resourceArn: str
    catalog: str


class TagResourceInputTypeDef(TypedDict):
    resourceArn: str
    catalog: str
    tags: Mapping[str, str]


class UntagResourceInputTypeDef(TypedDict):
    resourceArn: str
    catalog: str
    tagKeys: Sequence[str]


class CreateDataSubscriptionOutputTypeDef(TypedDict):
    dataSubscriptionIdentifier: str
    ResponseMetadata: ResponseMetadataTypeDef


class ListTagsForResourceOutputTypeDef(TypedDict):
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class DataSubscriptionSummaryTypeDef(TypedDict):
    dataSubscriptionIdentifier: str
    datasetName: str
    deliveryState: NotRequired[DeliveryStateType]
    deliveredThrough: NotRequired[datetime]
    lastDeliveryTime: NotRequired[datetime]
    deliveryStateMessage: NotRequired[str]
    initialDeliveryProgress: NotRequired[InitialDeliveryProgressTypeDef]


class GetDataSubscriptionOutputTypeDef(TypedDict):
    dataSubscriptionIdentifier: str
    catalog: str
    datasetName: str
    deliveryMethod: Literal["S3"]
    s3Arn: str
    kmsKeyArn: str
    createTimestamp: datetime
    deliveryCompleteness: datetime
    deliveryStatus: DeliveryStatusType
    deliveryStatusMessage: str
    deleteTimestamp: datetime
    deliveryState: DeliveryStateType
    deliveredThrough: datetime
    lastDeliveryTime: datetime
    deliveryStateMessage: str
    initialDeliveryProgress: InitialDeliveryProgressTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class ListDataSubscriptionsInputPaginateTypeDef(TypedDict):
    catalog: str
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListDataSubscriptionsOutputTypeDef(TypedDict):
    dataSubscriptions: list[DataSubscriptionSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]
