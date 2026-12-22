from chalk._gen.chalk.auth.v1 import audit_pb2 as _audit_pb2
from chalk._gen.chalk.auth.v1 import permissions_pb2 as _permissions_pb2
from google.protobuf import duration_pb2 as _duration_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import (
    ClassVar as _ClassVar,
    Iterable as _Iterable,
    Mapping as _Mapping,
    Optional as _Optional,
    Union as _Union,
)

DESCRIPTOR: _descriptor.FileDescriptor

class MaterializedAssetPartitioning(_message.Message):
    __slots__ = ("start", "end", "period", "timezone", "key_format")
    START_FIELD_NUMBER: _ClassVar[int]
    END_FIELD_NUMBER: _ClassVar[int]
    PERIOD_FIELD_NUMBER: _ClassVar[int]
    TIMEZONE_FIELD_NUMBER: _ClassVar[int]
    KEY_FORMAT_FIELD_NUMBER: _ClassVar[int]
    start: _timestamp_pb2.Timestamp
    end: _timestamp_pb2.Timestamp
    period: _duration_pb2.Duration
    timezone: str
    key_format: str
    def __init__(
        self,
        start: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        period: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ...,
        timezone: _Optional[str] = ...,
        key_format: _Optional[str] = ...,
    ) -> None: ...

class MaterializedAsset(_message.Message):
    __slots__ = ("name", "description", "owner", "output", "deps", "table", "dataset_name", "partitioning")
    NAME_FIELD_NUMBER: _ClassVar[int]
    DESCRIPTION_FIELD_NUMBER: _ClassVar[int]
    OWNER_FIELD_NUMBER: _ClassVar[int]
    OUTPUT_FIELD_NUMBER: _ClassVar[int]
    DEPS_FIELD_NUMBER: _ClassVar[int]
    TABLE_FIELD_NUMBER: _ClassVar[int]
    DATASET_NAME_FIELD_NUMBER: _ClassVar[int]
    PARTITIONING_FIELD_NUMBER: _ClassVar[int]
    name: str
    description: str
    owner: str
    output: _containers.RepeatedScalarFieldContainer[str]
    deps: _containers.RepeatedScalarFieldContainer[str]
    table: str
    dataset_name: str
    partitioning: MaterializedAssetPartitioning
    def __init__(
        self,
        name: _Optional[str] = ...,
        description: _Optional[str] = ...,
        owner: _Optional[str] = ...,
        output: _Optional[_Iterable[str]] = ...,
        deps: _Optional[_Iterable[str]] = ...,
        table: _Optional[str] = ...,
        dataset_name: _Optional[str] = ...,
        partitioning: _Optional[_Union[MaterializedAssetPartitioning, _Mapping]] = ...,
    ) -> None: ...

class MaterializedAssetPartition(_message.Message):
    __slots__ = ("partition_key", "start", "end", "num_rows")
    PARTITION_KEY_FIELD_NUMBER: _ClassVar[int]
    START_FIELD_NUMBER: _ClassVar[int]
    END_FIELD_NUMBER: _ClassVar[int]
    NUM_ROWS_FIELD_NUMBER: _ClassVar[int]
    partition_key: str
    start: _timestamp_pb2.Timestamp
    end: _timestamp_pb2.Timestamp
    num_rows: int
    def __init__(
        self,
        partition_key: _Optional[str] = ...,
        start: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        num_rows: _Optional[int] = ...,
    ) -> None: ...

class MaterializedAssetTimeRange(_message.Message):
    __slots__ = ("start", "end", "num_partitions", "num_rows")
    START_FIELD_NUMBER: _ClassVar[int]
    END_FIELD_NUMBER: _ClassVar[int]
    NUM_PARTITIONS_FIELD_NUMBER: _ClassVar[int]
    NUM_ROWS_FIELD_NUMBER: _ClassVar[int]
    start: _timestamp_pb2.Timestamp
    end: _timestamp_pb2.Timestamp
    num_partitions: int
    num_rows: int
    def __init__(
        self,
        start: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        num_partitions: _Optional[int] = ...,
        num_rows: _Optional[int] = ...,
    ) -> None: ...

class ListMaterializedAssetsRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class ListMaterializedAssetsResponse(_message.Message):
    __slots__ = ("assets", "workflow_namespace")
    ASSETS_FIELD_NUMBER: _ClassVar[int]
    WORKFLOW_NAMESPACE_FIELD_NUMBER: _ClassVar[int]
    assets: _containers.RepeatedCompositeFieldContainer[MaterializedAsset]
    workflow_namespace: str
    def __init__(
        self,
        assets: _Optional[_Iterable[_Union[MaterializedAsset, _Mapping]]] = ...,
        workflow_namespace: _Optional[str] = ...,
    ) -> None: ...

class GetMaterializedAssetRequest(_message.Message):
    __slots__ = ("name",)
    NAME_FIELD_NUMBER: _ClassVar[int]
    name: str
    def __init__(self, name: _Optional[str] = ...) -> None: ...

class GetMaterializedAssetResponse(_message.Message):
    __slots__ = ("asset", "partitions", "materialized_ranges", "workflow_namespace")
    ASSET_FIELD_NUMBER: _ClassVar[int]
    PARTITIONS_FIELD_NUMBER: _ClassVar[int]
    MATERIALIZED_RANGES_FIELD_NUMBER: _ClassVar[int]
    WORKFLOW_NAMESPACE_FIELD_NUMBER: _ClassVar[int]
    asset: MaterializedAsset
    partitions: _containers.RepeatedCompositeFieldContainer[MaterializedAssetPartition]
    materialized_ranges: _containers.RepeatedCompositeFieldContainer[MaterializedAssetTimeRange]
    workflow_namespace: str
    def __init__(
        self,
        asset: _Optional[_Union[MaterializedAsset, _Mapping]] = ...,
        partitions: _Optional[_Iterable[_Union[MaterializedAssetPartition, _Mapping]]] = ...,
        materialized_ranges: _Optional[_Iterable[_Union[MaterializedAssetTimeRange, _Mapping]]] = ...,
        workflow_namespace: _Optional[str] = ...,
    ) -> None: ...

class MaterializedAssetTimeRangeSelector(_message.Message):
    __slots__ = ("start", "end")
    START_FIELD_NUMBER: _ClassVar[int]
    END_FIELD_NUMBER: _ClassVar[int]
    start: _timestamp_pb2.Timestamp
    end: _timestamp_pb2.Timestamp
    def __init__(
        self,
        start: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
    ) -> None: ...

class MaterializedAssetPartitionKeys(_message.Message):
    __slots__ = ("partition_keys",)
    PARTITION_KEYS_FIELD_NUMBER: _ClassVar[int]
    partition_keys: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, partition_keys: _Optional[_Iterable[str]] = ...) -> None: ...

class MaterializeAssetPartitionsRequest(_message.Message):
    __slots__ = ("name", "keys", "time_range", "include_upstream", "skip_materialized")
    NAME_FIELD_NUMBER: _ClassVar[int]
    KEYS_FIELD_NUMBER: _ClassVar[int]
    TIME_RANGE_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_UPSTREAM_FIELD_NUMBER: _ClassVar[int]
    SKIP_MATERIALIZED_FIELD_NUMBER: _ClassVar[int]
    name: str
    keys: MaterializedAssetPartitionKeys
    time_range: MaterializedAssetTimeRangeSelector
    include_upstream: bool
    skip_materialized: bool
    def __init__(
        self,
        name: _Optional[str] = ...,
        keys: _Optional[_Union[MaterializedAssetPartitionKeys, _Mapping]] = ...,
        time_range: _Optional[_Union[MaterializedAssetTimeRangeSelector, _Mapping]] = ...,
        include_upstream: bool = ...,
        skip_materialized: bool = ...,
    ) -> None: ...

class MaterializeAssetPartitionsResponse(_message.Message):
    __slots__ = ("workflow_id", "run_id", "workflow_namespace")
    WORKFLOW_ID_FIELD_NUMBER: _ClassVar[int]
    RUN_ID_FIELD_NUMBER: _ClassVar[int]
    WORKFLOW_NAMESPACE_FIELD_NUMBER: _ClassVar[int]
    workflow_id: str
    run_id: str
    workflow_namespace: str
    def __init__(
        self, workflow_id: _Optional[str] = ..., run_id: _Optional[str] = ..., workflow_namespace: _Optional[str] = ...
    ) -> None: ...
