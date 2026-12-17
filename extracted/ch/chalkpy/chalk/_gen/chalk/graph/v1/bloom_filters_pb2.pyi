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
    )
    NAME_FIELD_NUMBER: _ClassVar[int]
    FEATURE_NAMESPACE_FIELD_NUMBER: _ClassVar[int]
    TARGET_FIELD_NUMBER: _ClassVar[int]
    NUM_ENTRIES_FIELD_NUMBER: _ClassVar[int]
    FALSE_POSITIVE_RATE_FIELD_NUMBER: _ClassVar[int]
    READ_RESOURCE_GROUPS_FIELD_NUMBER: _ClassVar[int]
    MODE_FIELD_NUMBER: _ClassVar[int]
    name: str
    feature_namespace: str
    target: BloomFilterTarget
    num_entries: int
    false_positive_rate: float
    read_resource_groups: _containers.RepeatedScalarFieldContainer[str]
    mode: BloomFilterMode
    def __init__(
        self,
        name: _Optional[str] = ...,
        feature_namespace: _Optional[str] = ...,
        target: _Optional[_Union[BloomFilterTarget, _Mapping]] = ...,
        num_entries: _Optional[int] = ...,
        false_positive_rate: _Optional[float] = ...,
        read_resource_groups: _Optional[_Iterable[str]] = ...,
        mode: _Optional[_Union[BloomFilterMode, str]] = ...,
    ) -> None: ...
