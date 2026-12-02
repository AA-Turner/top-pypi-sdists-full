from buf.validate import validate_pb2 as _validate_pb2
from flyteidl2.core import tasks_pb2 as _tasks_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class AcceleratorCapacity(_message.Message):
    __slots__ = ["accelerator", "count"]
    ACCELERATOR_FIELD_NUMBER: _ClassVar[int]
    COUNT_FIELD_NUMBER: _ClassVar[int]
    accelerator: _tasks_pb2.GPUAccelerator
    count: int
    def __init__(self, accelerator: _Optional[_Union[_tasks_pb2.GPUAccelerator, _Mapping]] = ..., count: _Optional[int] = ...) -> None: ...
