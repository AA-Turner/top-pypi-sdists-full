from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ResourceUnit(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    UNKNOWN: _ClassVar[ResourceUnit]
    PICO: _ClassVar[ResourceUnit]
    NANO: _ClassVar[ResourceUnit]
    MICRO: _ClassVar[ResourceUnit]
    MILLI: _ClassVar[ResourceUnit]
    UNIT: _ClassVar[ResourceUnit]
    KILO: _ClassVar[ResourceUnit]
    MEGA: _ClassVar[ResourceUnit]
    GIGA: _ClassVar[ResourceUnit]
    TERA: _ClassVar[ResourceUnit]
UNKNOWN: ResourceUnit
PICO: ResourceUnit
NANO: ResourceUnit
MICRO: ResourceUnit
MILLI: ResourceUnit
UNIT: ResourceUnit
KILO: ResourceUnit
MEGA: ResourceUnit
GIGA: ResourceUnit
TERA: ResourceUnit

class DisplayQuantity(_message.Message):
    __slots__ = ["value", "unit"]
    VALUE_FIELD_NUMBER: _ClassVar[int]
    UNIT_FIELD_NUMBER: _ClassVar[int]
    value: float
    unit: str
    def __init__(self, value: _Optional[float] = ..., unit: _Optional[str] = ...) -> None: ...

class Quantity(_message.Message):
    __slots__ = ["quantity", "unit"]
    QUANTITY_FIELD_NUMBER: _ClassVar[int]
    UNIT_FIELD_NUMBER: _ClassVar[int]
    quantity: float
    unit: ResourceUnit
    def __init__(self, quantity: _Optional[float] = ..., unit: _Optional[_Union[ResourceUnit, str]] = ...) -> None: ...
