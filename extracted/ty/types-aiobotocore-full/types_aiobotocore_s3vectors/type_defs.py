"""
Type annotations for s3vectors service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3vectors/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_s3vectors.type_defs import Bm25ScoreTypeDef

    data: Bm25ScoreTypeDef = ...
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, Union

from .literals import (
    AnalyzerStatusType,
    DistanceMetricType,
    IndexModeType,
    LanguageCodeType,
    PartitionDateSourceType,
    SseTypeType,
)

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "Bm25ScoreTypeDef",
    "CreateIndexInputTypeDef",
    "CreateIndexOutputTypeDef",
    "CreateVectorBucketInputTypeDef",
    "CreateVectorBucketOutputTypeDef",
    "DeleteIndexInputTypeDef",
    "DeleteVectorBucketInputTypeDef",
    "DeleteVectorBucketPolicyInputTypeDef",
    "DeleteVectorsInputTypeDef",
    "EncryptionConfigurationTypeDef",
    "GetIndexInputTypeDef",
    "GetIndexOutputTypeDef",
    "GetOutputVectorTypeDef",
    "GetVectorBucketInputTypeDef",
    "GetVectorBucketLoggingInputTypeDef",
    "GetVectorBucketLoggingOutputTypeDef",
    "GetVectorBucketOutputTypeDef",
    "GetVectorBucketPolicyInputTypeDef",
    "GetVectorBucketPolicyOutputTypeDef",
    "GetVectorsInputTypeDef",
    "GetVectorsOutputTypeDef",
    "IndexSummaryTypeDef",
    "IndexTypeDef",
    "ListIndexesInputPaginateTypeDef",
    "ListIndexesInputTypeDef",
    "ListIndexesOutputTypeDef",
    "ListOutputVectorTypeDef",
    "ListTagsForResourceInputTypeDef",
    "ListTagsForResourceOutputTypeDef",
    "ListVectorBucketsInputPaginateTypeDef",
    "ListVectorBucketsInputTypeDef",
    "ListVectorBucketsOutputTypeDef",
    "ListVectorsInputPaginateTypeDef",
    "ListVectorsInputTypeDef",
    "ListVectorsOutputTypeDef",
    "LoggingEnabledTypeDef",
    "MetadataConfigurationAddTypeDef",
    "MetadataConfigurationDeleteTypeDef",
    "MetadataConfigurationOutputTypeDef",
    "MetadataConfigurationTypeDef",
    "MetadataConfigurationUnionTypeDef",
    "PaginatorConfigTypeDef",
    "PartitionedPrefixTypeDef",
    "PutInputVectorTypeDef",
    "PutVectorBucketDefaultIndexModeInputTypeDef",
    "PutVectorBucketLoggingInputTypeDef",
    "PutVectorBucketPolicyInputTypeDef",
    "PutVectorsInputTypeDef",
    "QueryOutputVectorTypeDef",
    "QueryScoresTypeDef",
    "QueryTextTypeDef",
    "QueryVectorsInputPaginateTypeDef",
    "QueryVectorsInputTypeDef",
    "QueryVectorsOutputTypeDef",
    "ResponseMetadataTypeDef",
    "TagResourceInputTypeDef",
    "TargetObjectKeyFormatTypeDef",
    "TextSearchConfigurationKeyTypeDef",
    "TextSearchConfigurationTypeDef",
    "UntagResourceInputTypeDef",
    "UpdateIndexModeInputTypeDef",
    "UpdateMetadataConfigurationInputTypeDef",
    "UpdateMetadataConfigurationOutputTypeDef",
    "VectorBucketLoggingStatusTypeDef",
    "VectorBucketSummaryTypeDef",
    "VectorBucketTypeDef",
    "VectorDataOutputTypeDef",
    "VectorDataTypeDef",
    "VectorDataUnionTypeDef",
)


class Bm25ScoreTypeDef(TypedDict):
    metadataKey: str
    score: float


class EncryptionConfigurationTypeDef(TypedDict):
    sseType: NotRequired[SseTypeType]
    kmsKeyArn: NotRequired[str]


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class DeleteIndexInputTypeDef(TypedDict):
    vectorBucketName: NotRequired[str]
    indexName: NotRequired[str]
    indexArn: NotRequired[str]


class DeleteVectorBucketInputTypeDef(TypedDict):
    vectorBucketName: NotRequired[str]
    vectorBucketArn: NotRequired[str]


class DeleteVectorBucketPolicyInputTypeDef(TypedDict):
    vectorBucketName: NotRequired[str]
    vectorBucketArn: NotRequired[str]


class DeleteVectorsInputTypeDef(TypedDict):
    keys: Sequence[str]
    vectorBucketName: NotRequired[str]
    indexName: NotRequired[str]
    indexArn: NotRequired[str]


class GetIndexInputTypeDef(TypedDict):
    vectorBucketName: NotRequired[str]
    indexName: NotRequired[str]
    indexArn: NotRequired[str]


class VectorDataOutputTypeDef(TypedDict):
    float32: NotRequired[list[float]]


class GetVectorBucketInputTypeDef(TypedDict):
    vectorBucketName: NotRequired[str]
    vectorBucketArn: NotRequired[str]


class GetVectorBucketLoggingInputTypeDef(TypedDict):
    vectorBucketName: NotRequired[str]
    vectorBucketArn: NotRequired[str]


class GetVectorBucketPolicyInputTypeDef(TypedDict):
    vectorBucketName: NotRequired[str]
    vectorBucketArn: NotRequired[str]


class GetVectorsInputTypeDef(TypedDict):
    keys: Sequence[str]
    vectorBucketName: NotRequired[str]
    indexName: NotRequired[str]
    indexArn: NotRequired[str]
    returnData: NotRequired[bool]
    returnMetadata: NotRequired[bool]


class IndexSummaryTypeDef(TypedDict):
    vectorBucketName: str
    indexName: str
    indexArn: str
    creationTime: datetime


class PaginatorConfigTypeDef(TypedDict):
    MaxItems: NotRequired[int]
    PageSize: NotRequired[int]
    StartingToken: NotRequired[str]


class ListIndexesInputTypeDef(TypedDict):
    vectorBucketName: NotRequired[str]
    vectorBucketArn: NotRequired[str]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    prefix: NotRequired[str]


class ListTagsForResourceInputTypeDef(TypedDict):
    resourceArn: str


class ListVectorBucketsInputTypeDef(TypedDict):
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    prefix: NotRequired[str]


class VectorBucketSummaryTypeDef(TypedDict):
    vectorBucketName: str
    vectorBucketArn: str
    creationTime: datetime


class ListVectorsInputTypeDef(TypedDict):
    vectorBucketName: NotRequired[str]
    indexName: NotRequired[str]
    indexArn: NotRequired[str]
    maxResults: NotRequired[int]
    nextToken: NotRequired[str]
    segmentCount: NotRequired[int]
    segmentIndex: NotRequired[int]
    returnData: NotRequired[bool]
    returnMetadata: NotRequired[bool]


class TextSearchConfigurationTypeDef(TypedDict):
    metadataKey: str
    language: NotRequired[LanguageCodeType]
    status: NotRequired[AnalyzerStatusType]


class TextSearchConfigurationKeyTypeDef(TypedDict):
    metadataKey: str


class PartitionedPrefixTypeDef(TypedDict):
    partitionDateSource: PartitionDateSourceType


class PutVectorBucketDefaultIndexModeInputTypeDef(TypedDict):
    defaultIndexMode: IndexModeType
    vectorBucketName: NotRequired[str]
    vectorBucketArn: NotRequired[str]


class PutVectorBucketPolicyInputTypeDef(TypedDict):
    policy: str
    vectorBucketName: NotRequired[str]
    vectorBucketArn: NotRequired[str]


class QueryTextTypeDef(TypedDict):
    text: str
    metadataKey: str


class TagResourceInputTypeDef(TypedDict):
    resourceArn: str
    tags: Mapping[str, str]


class UntagResourceInputTypeDef(TypedDict):
    resourceArn: str
    tagKeys: Sequence[str]


class UpdateIndexModeInputTypeDef(TypedDict):
    indexMode: IndexModeType
    vectorBucketName: NotRequired[str]
    indexName: NotRequired[str]
    indexArn: NotRequired[str]


class VectorDataTypeDef(TypedDict):
    float32: NotRequired[Sequence[float]]


class QueryScoresTypeDef(TypedDict):
    fused: NotRequired[float]
    bm25Scores: NotRequired[list[Bm25ScoreTypeDef]]
    vectorDistance: NotRequired[float]


class CreateVectorBucketInputTypeDef(TypedDict):
    vectorBucketName: str
    encryptionConfiguration: NotRequired[EncryptionConfigurationTypeDef]
    tags: NotRequired[Mapping[str, str]]


class VectorBucketTypeDef(TypedDict):
    vectorBucketName: str
    vectorBucketArn: str
    creationTime: datetime
    encryptionConfiguration: NotRequired[EncryptionConfigurationTypeDef]
    defaultIndexMode: NotRequired[IndexModeType]


class CreateIndexOutputTypeDef(TypedDict):
    indexArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class CreateVectorBucketOutputTypeDef(TypedDict):
    vectorBucketArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetVectorBucketPolicyOutputTypeDef(TypedDict):
    policy: str
    ResponseMetadata: ResponseMetadataTypeDef


class ListTagsForResourceOutputTypeDef(TypedDict):
    tags: dict[str, str]
    ResponseMetadata: ResponseMetadataTypeDef


class UpdateMetadataConfigurationOutputTypeDef(TypedDict):
    indexArn: str
    ResponseMetadata: ResponseMetadataTypeDef


class GetOutputVectorTypeDef(TypedDict):
    key: str
    data: NotRequired[VectorDataOutputTypeDef]
    metadata: NotRequired[dict[str, Any]]


class ListOutputVectorTypeDef(TypedDict):
    key: str
    data: NotRequired[VectorDataOutputTypeDef]
    metadata: NotRequired[dict[str, Any]]


class ListIndexesOutputTypeDef(TypedDict):
    indexes: list[IndexSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class ListIndexesInputPaginateTypeDef(TypedDict):
    vectorBucketName: NotRequired[str]
    vectorBucketArn: NotRequired[str]
    prefix: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListVectorBucketsInputPaginateTypeDef(TypedDict):
    prefix: NotRequired[str]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListVectorsInputPaginateTypeDef(TypedDict):
    vectorBucketName: NotRequired[str]
    indexName: NotRequired[str]
    indexArn: NotRequired[str]
    segmentCount: NotRequired[int]
    segmentIndex: NotRequired[int]
    returnData: NotRequired[bool]
    returnMetadata: NotRequired[bool]
    PaginationConfig: NotRequired[PaginatorConfigTypeDef]


class ListVectorBucketsOutputTypeDef(TypedDict):
    vectorBuckets: list[VectorBucketSummaryTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class MetadataConfigurationAddTypeDef(TypedDict):
    textSearchConfigurations: NotRequired[Sequence[TextSearchConfigurationTypeDef]]


class MetadataConfigurationOutputTypeDef(TypedDict):
    nonFilterableMetadataKeys: NotRequired[list[str]]
    textSearchConfigurations: NotRequired[list[TextSearchConfigurationTypeDef]]


class MetadataConfigurationTypeDef(TypedDict):
    nonFilterableMetadataKeys: NotRequired[Sequence[str]]
    textSearchConfigurations: NotRequired[Sequence[TextSearchConfigurationTypeDef]]


class MetadataConfigurationDeleteTypeDef(TypedDict):
    textSearchConfigurations: NotRequired[Sequence[TextSearchConfigurationKeyTypeDef]]


class TargetObjectKeyFormatTypeDef(TypedDict):
    partitionedPrefix: PartitionedPrefixTypeDef


VectorDataUnionTypeDef = Union[VectorDataTypeDef, VectorDataOutputTypeDef]


class QueryOutputVectorTypeDef(TypedDict):
    key: str
    distance: NotRequired[float]
    scores: NotRequired[QueryScoresTypeDef]
    metadata: NotRequired[dict[str, Any]]


class GetVectorBucketOutputTypeDef(TypedDict):
    vectorBucket: VectorBucketTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class GetVectorsOutputTypeDef(TypedDict):
    vectors: list[GetOutputVectorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef


class ListVectorsOutputTypeDef(TypedDict):
    vectors: list[ListOutputVectorTypeDef]
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class IndexTypeDef(TypedDict):
    vectorBucketName: str
    indexName: str
    indexArn: str
    creationTime: datetime
    dataType: Literal["float32"]
    dimension: int
    distanceMetric: DistanceMetricType
    metadataConfiguration: NotRequired[MetadataConfigurationOutputTypeDef]
    encryptionConfiguration: NotRequired[EncryptionConfigurationTypeDef]
    indexMode: NotRequired[IndexModeType]


MetadataConfigurationUnionTypeDef = Union[
    MetadataConfigurationTypeDef, MetadataConfigurationOutputTypeDef
]


class UpdateMetadataConfigurationInputTypeDef(TypedDict):
    vectorBucketName: NotRequired[str]
    indexName: NotRequired[str]
    indexArn: NotRequired[str]
    add: NotRequired[MetadataConfigurationAddTypeDef]
    delete: NotRequired[MetadataConfigurationDeleteTypeDef]


class LoggingEnabledTypeDef(TypedDict):
    targetBucket: str
    targetPrefix: str
    targetObjectKeyFormat: TargetObjectKeyFormatTypeDef


class PutInputVectorTypeDef(TypedDict):
    key: str
    data: VectorDataUnionTypeDef
    metadata: NotRequired[Mapping[str, Any]]


QueryVectorsInputPaginateTypeDef = TypedDict(
    "QueryVectorsInputPaginateTypeDef",
    {
        "topK": int,
        "vectorBucketName": NotRequired[str],
        "indexName": NotRequired[str],
        "indexArn": NotRequired[str],
        "queryVector": NotRequired[VectorDataUnionTypeDef],
        "filter": NotRequired[Mapping[str, Any]],
        "queryMode": NotRequired[IndexModeType],
        "returnMetadata": NotRequired[bool],
        "returnDistance": NotRequired[bool],
        "queryTexts": NotRequired[Sequence[QueryTextTypeDef]],
        "returnScores": NotRequired[bool],
        "PaginationConfig": NotRequired[PaginatorConfigTypeDef],
    },
)
QueryVectorsInputTypeDef = TypedDict(
    "QueryVectorsInputTypeDef",
    {
        "topK": int,
        "vectorBucketName": NotRequired[str],
        "indexName": NotRequired[str],
        "indexArn": NotRequired[str],
        "queryVector": NotRequired[VectorDataUnionTypeDef],
        "filter": NotRequired[Mapping[str, Any]],
        "queryMode": NotRequired[IndexModeType],
        "returnMetadata": NotRequired[bool],
        "returnDistance": NotRequired[bool],
        "queryTexts": NotRequired[Sequence[QueryTextTypeDef]],
        "returnScores": NotRequired[bool],
        "nextToken": NotRequired[str],
    },
)


class QueryVectorsOutputTypeDef(TypedDict):
    vectors: list[QueryOutputVectorTypeDef]
    distanceMetric: DistanceMetricType
    ResponseMetadata: ResponseMetadataTypeDef
    nextToken: NotRequired[str]


class GetIndexOutputTypeDef(TypedDict):
    index: IndexTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class CreateIndexInputTypeDef(TypedDict):
    indexName: str
    dataType: Literal["float32"]
    dimension: int
    distanceMetric: DistanceMetricType
    vectorBucketName: NotRequired[str]
    vectorBucketArn: NotRequired[str]
    metadataConfiguration: NotRequired[MetadataConfigurationUnionTypeDef]
    encryptionConfiguration: NotRequired[EncryptionConfigurationTypeDef]
    tags: NotRequired[Mapping[str, str]]


class VectorBucketLoggingStatusTypeDef(TypedDict):
    loggingEnabled: NotRequired[LoggingEnabledTypeDef]


class PutVectorsInputTypeDef(TypedDict):
    vectors: Sequence[PutInputVectorTypeDef]
    vectorBucketName: NotRequired[str]
    indexName: NotRequired[str]
    indexArn: NotRequired[str]


class GetVectorBucketLoggingOutputTypeDef(TypedDict):
    vectorBucketLoggingStatus: VectorBucketLoggingStatusTypeDef
    ResponseMetadata: ResponseMetadataTypeDef


class PutVectorBucketLoggingInputTypeDef(TypedDict):
    vectorBucketLoggingStatus: VectorBucketLoggingStatusTypeDef
    vectorBucketName: NotRequired[str]
    vectorBucketArn: NotRequired[str]
