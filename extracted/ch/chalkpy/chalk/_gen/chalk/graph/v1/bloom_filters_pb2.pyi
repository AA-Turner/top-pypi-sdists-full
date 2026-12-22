from chalk._gen.chalk.graph.v1 import source_file_reference_pb2 as _source_file_reference_pb2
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

class BloomFilterMode(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    BLOOM_FILTER_MODE_UNSPECIFIED: _ClassVar[BloomFilterMode]
    BLOOM_FILTER_MODE_SERVING: _ClassVar[BloomFilterMode]
    BLOOM_FILTER_MODE_SHADOW: _ClassVar[BloomFilterMode]
    BLOOM_FILTER_MODE_WRITE_ONLY: _ClassVar[BloomFilterMode]

BLOOM_FILTER_MODE_UNSPECIFIED: BloomFilterMode
BLOOM_FILTER_MODE_SERVING: BloomFilterMode
BLOOM_FILTER_MODE_SHADOW: BloomFilterMode
BLOOM_FILTER_MODE_WRITE_ONLY: BloomFilterMode

class BloomFilterTarget(_message.Message):
    __slots__ = ("feature_namespace",)
    FEATURE_NAMESPACE_FIELD_NUMBER: _ClassVar[int]
    feature_namespace: str
    def __init__(self, feature_namespace: _Optional[str] = ...) -> None: ...

class BloomFilterConfig(_message.Message):
    __slots__ = (
        "name",
        "feature_namespace",
        "target",
        "num_entries",
        "false_positive_rate",
        "read_resource_groups",
        "mode",
        "source_file_reference",
    )
    NAME_FIELD_NUMBER: _ClassVar[int]
    FEATURE_NAMESPACE_FIELD_NUMBER: _ClassVar[int]
    TARGET_FIELD_NUMBER: _ClassVar[int]
    NUM_ENTRIES_FIELD_NUMBER: _ClassVar[int]
    FALSE_POSITIVE_RATE_FIELD_NUMBER: _ClassVar[int]
    READ_RESOURCE_GROUPS_FIELD_NUMBER: _ClassVar[int]
    MODE_FIELD_NUMBER: _ClassVar[int]
    SOURCE_FILE_REFERENCE_FIELD_NUMBER: _ClassVar[int]
    name: str
    feature_namespace: str
    target: BloomFilterTarget
    num_entries: int
    false_positive_rate: float
    read_resource_groups: _containers.RepeatedScalarFieldContainer[str]
    mode: BloomFilterMode
    source_file_reference: _source_file_reference_pb2.SourceFileReference
    def __init__(
        self,
        name: _Optional[str] = ...,
        feature_namespace: _Optional[str] = ...,
        target: _Optional[_Union[BloomFilterTarget, _Mapping]] = ...,
        num_entries: _Optional[int] = ...,
        false_positive_rate: _Optional[float] = ...,
        read_resource_groups: _Optional[_Iterable[str]] = ...,
        mode: _Optional[_Union[BloomFilterMode, str]] = ...,
        source_file_reference: _Optional[_Union[_source_file_reference_pb2.SourceFileReference, _Mapping]] = ...,
    ) -> None: ...

class BloomFilterDerivedInfo(_message.Message):
    __slots__ = ("relevant_stream_resolvers", "filter_size_bytes")
    RELEVANT_STREAM_RESOLVERS_FIELD_NUMBER: _ClassVar[int]
    FILTER_SIZE_BYTES_FIELD_NUMBER: _ClassVar[int]
    relevant_stream_resolvers: _containers.RepeatedScalarFieldContainer[str]
    filter_size_bytes: int
    def __init__(
        self, relevant_stream_resolvers: _Optional[_Iterable[str]] = ..., filter_size_bytes: _Optional[int] = ...
    ) -> None: ...

class BloomFilterNameToDerivedInfo(_message.Message):
    __slots__ = ("infos",)
    class InfosEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: BloomFilterDerivedInfo
        def __init__(
            self, key: _Optional[str] = ..., value: _Optional[_Union[BloomFilterDerivedInfo, _Mapping]] = ...
        ) -> None: ...

    INFOS_FIELD_NUMBER: _ClassVar[int]
    infos: _containers.MessageMap[str, BloomFilterDerivedInfo]
    def __init__(self, infos: _Optional[_Mapping[str, BloomFilterDerivedInfo]] = ...) -> None: ...
