from chalk._gen.chalk.artifacts.v1 import kube_object_pb2 as _kube_object_pb2
from chalk._gen.chalk.auth.v1 import permissions_pb2 as _permissions_pb2
from chalk._gen.chalk.searchaggregates.v1 import aggregation_pb2 as _aggregation_pb2
from chalk._gen.chalk.server.v1 import chart_pb2 as _chart_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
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

class KubeObjectFacetType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    KUBE_OBJECT_FACET_TYPE_UNSPECIFIED: _ClassVar[KubeObjectFacetType]
    KUBE_OBJECT_FACET_TYPE_LIST: _ClassVar[KubeObjectFacetType]
    KUBE_OBJECT_FACET_TYPE_TEXT: _ClassVar[KubeObjectFacetType]
    KUBE_OBJECT_FACET_TYPE_ID: _ClassVar[KubeObjectFacetType]
    KUBE_OBJECT_FACET_TYPE_BYTES: _ClassVar[KubeObjectFacetType]
    KUBE_OBJECT_FACET_TYPE_DURATION: _ClassVar[KubeObjectFacetType]
    KUBE_OBJECT_FACET_TYPE_CPU_CORES: _ClassVar[KubeObjectFacetType]
    KUBE_OBJECT_FACET_TYPE_PERCENT: _ClassVar[KubeObjectFacetType]
    KUBE_OBJECT_FACET_TYPE_COUNT: _ClassVar[KubeObjectFacetType]

KUBE_OBJECT_FACET_TYPE_UNSPECIFIED: KubeObjectFacetType
KUBE_OBJECT_FACET_TYPE_LIST: KubeObjectFacetType
KUBE_OBJECT_FACET_TYPE_TEXT: KubeObjectFacetType
KUBE_OBJECT_FACET_TYPE_ID: KubeObjectFacetType
KUBE_OBJECT_FACET_TYPE_BYTES: KubeObjectFacetType
KUBE_OBJECT_FACET_TYPE_DURATION: KubeObjectFacetType
KUBE_OBJECT_FACET_TYPE_CPU_CORES: KubeObjectFacetType
KUBE_OBJECT_FACET_TYPE_PERCENT: KubeObjectFacetType
KUBE_OBJECT_FACET_TYPE_COUNT: KubeObjectFacetType

class KubeObjectFacet(_message.Message):
    __slots__ = ("path", "name", "groupable", "facet_type", "supported_aggregations")
    PATH_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    GROUPABLE_FIELD_NUMBER: _ClassVar[int]
    FACET_TYPE_FIELD_NUMBER: _ClassVar[int]
    SUPPORTED_AGGREGATIONS_FIELD_NUMBER: _ClassVar[int]
    path: str
    name: str
    groupable: bool
    facet_type: KubeObjectFacetType
    supported_aggregations: _containers.RepeatedScalarFieldContainer[_aggregation_pb2.AggregationFunction]
    def __init__(
        self,
        path: _Optional[str] = ...,
        name: _Optional[str] = ...,
        groupable: bool = ...,
        facet_type: _Optional[_Union[KubeObjectFacetType, str]] = ...,
        supported_aggregations: _Optional[_Iterable[_Union[_aggregation_pb2.AggregationFunction, str]]] = ...,
    ) -> None: ...

class GetKubeObjectFacetsRequest(_message.Message):
    __slots__ = ("kind",)
    KIND_FIELD_NUMBER: _ClassVar[int]
    kind: _kube_object_pb2.KubeObjectKind
    def __init__(self, kind: _Optional[_Union[_kube_object_pb2.KubeObjectKind, str]] = ...) -> None: ...

class GetKubeObjectFacetsResponse(_message.Message):
    __slots__ = ("facets",)
    FACETS_FIELD_NUMBER: _ClassVar[int]
    facets: _containers.RepeatedCompositeFieldContainer[KubeObjectFacet]
    def __init__(self, facets: _Optional[_Iterable[_Union[KubeObjectFacet, _Mapping]]] = ...) -> None: ...

class GetKubeObjectFacetValuesRequest(_message.Message):
    __slots__ = ("kind", "path", "limit", "query", "include_synthetic_rows", "facets")
    KIND_FIELD_NUMBER: _ClassVar[int]
    PATH_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    QUERY_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_SYNTHETIC_ROWS_FIELD_NUMBER: _ClassVar[int]
    FACETS_FIELD_NUMBER: _ClassVar[int]
    kind: _kube_object_pb2.KubeObjectKind
    path: str
    limit: int
    query: str
    include_synthetic_rows: bool
    facets: _containers.RepeatedScalarFieldContainer[str]
    def __init__(
        self,
        kind: _Optional[_Union[_kube_object_pb2.KubeObjectKind, str]] = ...,
        path: _Optional[str] = ...,
        limit: _Optional[int] = ...,
        query: _Optional[str] = ...,
        include_synthetic_rows: bool = ...,
        facets: _Optional[_Iterable[str]] = ...,
    ) -> None: ...

class KubeObjectFacetValue(_message.Message):
    __slots__ = ("value", "count", "values")
    VALUE_FIELD_NUMBER: _ClassVar[int]
    COUNT_FIELD_NUMBER: _ClassVar[int]
    VALUES_FIELD_NUMBER: _ClassVar[int]
    value: str
    count: int
    values: _containers.RepeatedScalarFieldContainer[str]
    def __init__(
        self, value: _Optional[str] = ..., count: _Optional[int] = ..., values: _Optional[_Iterable[str]] = ...
    ) -> None: ...

class GetKubeObjectFacetValuesResponse(_message.Message):
    __slots__ = ("values", "observed_at")
    VALUES_FIELD_NUMBER: _ClassVar[int]
    OBSERVED_AT_FIELD_NUMBER: _ClassVar[int]
    values: _containers.RepeatedCompositeFieldContainer[KubeObjectFacetValue]
    observed_at: _timestamp_pb2.Timestamp
    def __init__(
        self,
        values: _Optional[_Iterable[_Union[KubeObjectFacetValue, _Mapping]]] = ...,
        observed_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
    ) -> None: ...

class GetKubeObjectAggregatesRequest(_message.Message):
    __slots__ = ("kind", "query", "options")
    KIND_FIELD_NUMBER: _ClassVar[int]
    QUERY_FIELD_NUMBER: _ClassVar[int]
    OPTIONS_FIELD_NUMBER: _ClassVar[int]
    kind: _kube_object_pb2.KubeObjectKind
    query: str
    options: _aggregation_pb2.AggregateOptions
    def __init__(
        self,
        kind: _Optional[_Union[_kube_object_pb2.KubeObjectKind, str]] = ...,
        query: _Optional[str] = ...,
        options: _Optional[_Union[_aggregation_pb2.AggregateOptions, _Mapping]] = ...,
    ) -> None: ...

class GetKubeObjectAggregatesResponse(_message.Message):
    __slots__ = ("table", "observed_at")
    TABLE_FIELD_NUMBER: _ClassVar[int]
    OBSERVED_AT_FIELD_NUMBER: _ClassVar[int]
    table: _aggregation_pb2.AggregateTable
    observed_at: _timestamp_pb2.Timestamp
    def __init__(
        self,
        table: _Optional[_Union[_aggregation_pb2.AggregateTable, _Mapping]] = ...,
        observed_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
    ) -> None: ...

class GetKubeObjectStatRequest(_message.Message):
    __slots__ = ("kind", "query", "aggregation")
    KIND_FIELD_NUMBER: _ClassVar[int]
    QUERY_FIELD_NUMBER: _ClassVar[int]
    AGGREGATION_FIELD_NUMBER: _ClassVar[int]
    kind: _kube_object_pb2.KubeObjectKind
    query: str
    aggregation: _aggregation_pb2.Aggregation
    def __init__(
        self,
        kind: _Optional[_Union[_kube_object_pb2.KubeObjectKind, str]] = ...,
        query: _Optional[str] = ...,
        aggregation: _Optional[_Union[_aggregation_pb2.Aggregation, _Mapping]] = ...,
    ) -> None: ...

class GetKubeObjectStatResponse(_message.Message):
    __slots__ = ("result", "observed_at")
    RESULT_FIELD_NUMBER: _ClassVar[int]
    OBSERVED_AT_FIELD_NUMBER: _ClassVar[int]
    result: _chart_pb2.StatisticResult
    observed_at: _timestamp_pb2.Timestamp
    def __init__(
        self,
        result: _Optional[_Union[_chart_pb2.StatisticResult, _Mapping]] = ...,
        observed_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
    ) -> None: ...

class KubeObjectRow(_message.Message):
    __slots__ = ("fields",)
    class FieldsEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    FIELDS_FIELD_NUMBER: _ClassVar[int]
    fields: _containers.ScalarMap[str, str]
    def __init__(self, fields: _Optional[_Mapping[str, str]] = ...) -> None: ...

class ListKubeObjectsRequest(_message.Message):
    __slots__ = ("kind", "query", "limit")
    KIND_FIELD_NUMBER: _ClassVar[int]
    QUERY_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    kind: _kube_object_pb2.KubeObjectKind
    query: str
    limit: int
    def __init__(
        self,
        kind: _Optional[_Union[_kube_object_pb2.KubeObjectKind, str]] = ...,
        query: _Optional[str] = ...,
        limit: _Optional[int] = ...,
    ) -> None: ...

class ListKubeObjectsResponse(_message.Message):
    __slots__ = ("rows", "total_count", "observed_at")
    ROWS_FIELD_NUMBER: _ClassVar[int]
    TOTAL_COUNT_FIELD_NUMBER: _ClassVar[int]
    OBSERVED_AT_FIELD_NUMBER: _ClassVar[int]
    rows: _containers.RepeatedCompositeFieldContainer[KubeObjectRow]
    total_count: int
    observed_at: _timestamp_pb2.Timestamp
    def __init__(
        self,
        rows: _Optional[_Iterable[_Union[KubeObjectRow, _Mapping]]] = ...,
        total_count: _Optional[int] = ...,
        observed_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
    ) -> None: ...
