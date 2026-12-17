from chalk._gen.chalk.common.v1 import chalk_error_pb2 as _chalk_error_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class RemoteFunctionFailure(_message.Message):
    __slots__ = ("exception", "http_status_code")
    EXCEPTION_FIELD_NUMBER: _ClassVar[int]
    HTTP_STATUS_CODE_FIELD_NUMBER: _ClassVar[int]
    exception: _chalk_error_pb2.ChalkException
    http_status_code: int
    def __init__(
        self,
        exception: _Optional[_Union[_chalk_error_pb2.ChalkException, _Mapping]] = ...,
        http_status_code: _Optional[int] = ...,
    ) -> None: ...
