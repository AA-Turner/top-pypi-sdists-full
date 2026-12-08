from google.protobuf import descriptor_pb2 as _descriptor_pb2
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
FILTER_SCHEMA_FIELD_NUMBER: _ClassVar[int]
filter_schema: _descriptor.FieldDescriptor

class FilterField(_message.Message):
    __slots__ = ("name", "description", "value_type")
    class ValueType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = ()
        VALUE_TYPE_UNSPECIFIED: _ClassVar[FilterField.ValueType]
        VALUE_TYPE_STRING: _ClassVar[FilterField.ValueType]
        VALUE_TYPE_INT32: _ClassVar[FilterField.ValueType]
        VALUE_TYPE_INT64: _ClassVar[FilterField.ValueType]

    VALUE_TYPE_UNSPECIFIED: FilterField.ValueType
    VALUE_TYPE_STRING: FilterField.ValueType
    VALUE_TYPE_INT32: FilterField.ValueType
    VALUE_TYPE_INT64: FilterField.ValueType
    NAME_FIELD_NUMBER: _ClassVar[int]
    DESCRIPTION_FIELD_NUMBER: _ClassVar[int]
    VALUE_TYPE_FIELD_NUMBER: _ClassVar[int]
    name: str
    description: str
    value_type: FilterField.ValueType
    def __init__(
        self,
        name: _Optional[str] = ...,
        description: _Optional[str] = ...,
        value_type: _Optional[_Union[FilterField.ValueType, str]] = ...,
    ) -> None: ...

class FilterSchema(_message.Message):
    __slots__ = ("fields", "same_as")
    FIELDS_FIELD_NUMBER: _ClassVar[int]
    SAME_AS_FIELD_NUMBER: _ClassVar[int]
    fields: _containers.RepeatedCompositeFieldContainer[FilterField]
    same_as: str
    def __init__(
        self, fields: _Optional[_Iterable[_Union[FilterField, _Mapping]]] = ..., same_as: _Optional[str] = ...
    ) -> None: ...
