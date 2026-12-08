from chalk._gen.chalk.auth.v1 import permissions_pb2 as _permissions_pb2
from chalk._gen.chalk.expression.v1 import expression_pb2 as _expression_pb2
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

class FunctionCompilationStatus(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    FUNCTION_COMPILATION_STATUS_UNSPECIFIED: _ClassVar[FunctionCompilationStatus]
    FUNCTION_COMPILATION_STATUS_PENDING: _ClassVar[FunctionCompilationStatus]
    FUNCTION_COMPILATION_STATUS_DISPATCHED: _ClassVar[FunctionCompilationStatus]
    FUNCTION_COMPILATION_STATUS_READY: _ClassVar[FunctionCompilationStatus]
    FUNCTION_COMPILATION_STATUS_UNSUPPORTED: _ClassVar[FunctionCompilationStatus]
    FUNCTION_COMPILATION_STATUS_FAILED: _ClassVar[FunctionCompilationStatus]
    FUNCTION_COMPILATION_STATUS_TIMED_OUT: _ClassVar[FunctionCompilationStatus]

FUNCTION_COMPILATION_STATUS_UNSPECIFIED: FunctionCompilationStatus
FUNCTION_COMPILATION_STATUS_PENDING: FunctionCompilationStatus
FUNCTION_COMPILATION_STATUS_DISPATCHED: FunctionCompilationStatus
FUNCTION_COMPILATION_STATUS_READY: FunctionCompilationStatus
FUNCTION_COMPILATION_STATUS_UNSUPPORTED: FunctionCompilationStatus
FUNCTION_COMPILATION_STATUS_FAILED: FunctionCompilationStatus
FUNCTION_COMPILATION_STATUS_TIMED_OUT: FunctionCompilationStatus

class GetFunctionCompilationInputRequest(_message.Message):
    __slots__ = ("request_id", "source_paths")
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    SOURCE_PATHS_FIELD_NUMBER: _ClassVar[int]
    request_id: str
    source_paths: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, request_id: _Optional[str] = ..., source_paths: _Optional[_Iterable[str]] = ...) -> None: ...

class FunctionCompilationInput(_message.Message):
    __slots__ = ("name", "source", "modules", "inputs", "outputs", "entry_path", "adapter_path", "available_paths")
    class ModulesEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    NAME_FIELD_NUMBER: _ClassVar[int]
    SOURCE_FIELD_NUMBER: _ClassVar[int]
    MODULES_FIELD_NUMBER: _ClassVar[int]
    INPUTS_FIELD_NUMBER: _ClassVar[int]
    OUTPUTS_FIELD_NUMBER: _ClassVar[int]
    ENTRY_PATH_FIELD_NUMBER: _ClassVar[int]
    ADAPTER_PATH_FIELD_NUMBER: _ClassVar[int]
    AVAILABLE_PATHS_FIELD_NUMBER: _ClassVar[int]
    name: str
    source: str
    modules: _containers.ScalarMap[str, str]
    inputs: bytes
    outputs: bytes
    entry_path: str
    adapter_path: str
    available_paths: _containers.RepeatedScalarFieldContainer[str]
    def __init__(
        self,
        name: _Optional[str] = ...,
        source: _Optional[str] = ...,
        modules: _Optional[_Mapping[str, str]] = ...,
        inputs: _Optional[bytes] = ...,
        outputs: _Optional[bytes] = ...,
        entry_path: _Optional[str] = ...,
        adapter_path: _Optional[str] = ...,
        available_paths: _Optional[_Iterable[str]] = ...,
    ) -> None: ...

class GetFunctionCompilationInputResponse(_message.Message):
    __slots__ = ("definition", "source_files", "ineligible_reason")
    class SourceFilesEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    DEFINITION_FIELD_NUMBER: _ClassVar[int]
    SOURCE_FILES_FIELD_NUMBER: _ClassVar[int]
    INELIGIBLE_REASON_FIELD_NUMBER: _ClassVar[int]
    definition: FunctionCompilationInput
    source_files: _containers.ScalarMap[str, str]
    ineligible_reason: str
    def __init__(
        self,
        definition: _Optional[_Union[FunctionCompilationInput, _Mapping]] = ...,
        source_files: _Optional[_Mapping[str, str]] = ...,
        ineligible_reason: _Optional[str] = ...,
    ) -> None: ...

class FunctionExpression(_message.Message):
    __slots__ = ("logical_expr", "nullable_inputs", "fallible")
    LOGICAL_EXPR_FIELD_NUMBER: _ClassVar[int]
    NULLABLE_INPUTS_FIELD_NUMBER: _ClassVar[int]
    FALLIBLE_FIELD_NUMBER: _ClassVar[int]
    logical_expr: bytes
    nullable_inputs: _containers.RepeatedScalarFieldContainer[bool]
    fallible: bool
    def __init__(
        self,
        logical_expr: _Optional[bytes] = ...,
        nullable_inputs: _Optional[_Iterable[bool]] = ...,
        fallible: bool = ...,
    ) -> None: ...

class FunctionCompilationSourceRange(_message.Message):
    __slots__ = ("path", "start_line", "start_column", "end_line", "end_column")
    PATH_FIELD_NUMBER: _ClassVar[int]
    START_LINE_FIELD_NUMBER: _ClassVar[int]
    START_COLUMN_FIELD_NUMBER: _ClassVar[int]
    END_LINE_FIELD_NUMBER: _ClassVar[int]
    END_COLUMN_FIELD_NUMBER: _ClassVar[int]
    path: str
    start_line: int
    start_column: int
    end_line: int
    end_column: int
    def __init__(
        self,
        path: _Optional[str] = ...,
        start_line: _Optional[int] = ...,
        start_column: _Optional[int] = ...,
        end_line: _Optional[int] = ...,
        end_column: _Optional[int] = ...,
    ) -> None: ...

class CompleteFunctionCompilationRequest(_message.Message):
    __slots__ = ("request_id", "expression", "unsupported", "unsupported_range")
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    EXPRESSION_FIELD_NUMBER: _ClassVar[int]
    UNSUPPORTED_FIELD_NUMBER: _ClassVar[int]
    UNSUPPORTED_RANGE_FIELD_NUMBER: _ClassVar[int]
    request_id: str
    expression: FunctionExpression
    unsupported: str
    unsupported_range: FunctionCompilationSourceRange
    def __init__(
        self,
        request_id: _Optional[str] = ...,
        expression: _Optional[_Union[FunctionExpression, _Mapping]] = ...,
        unsupported: _Optional[str] = ...,
        unsupported_range: _Optional[_Union[FunctionCompilationSourceRange, _Mapping]] = ...,
    ) -> None: ...

class CompleteFunctionCompilationResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class BatchGetFunctionExpressionsRequest(_message.Message):
    __slots__ = ("function_version_ids", "format_version")
    FUNCTION_VERSION_IDS_FIELD_NUMBER: _ClassVar[int]
    FORMAT_VERSION_FIELD_NUMBER: _ClassVar[int]
    function_version_ids: _containers.RepeatedScalarFieldContainer[str]
    format_version: int
    def __init__(
        self, function_version_ids: _Optional[_Iterable[str]] = ..., format_version: _Optional[int] = ...
    ) -> None: ...

class BatchGetFunctionExpressionsResponse(_message.Message):
    __slots__ = ("expressions", "unavailable_version_ids")
    class ExpressionsEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: FunctionExpression
        def __init__(
            self, key: _Optional[str] = ..., value: _Optional[_Union[FunctionExpression, _Mapping]] = ...
        ) -> None: ...

    EXPRESSIONS_FIELD_NUMBER: _ClassVar[int]
    UNAVAILABLE_VERSION_IDS_FIELD_NUMBER: _ClassVar[int]
    expressions: _containers.MessageMap[str, FunctionExpression]
    unavailable_version_ids: _containers.RepeatedScalarFieldContainer[str]
    def __init__(
        self,
        expressions: _Optional[_Mapping[str, FunctionExpression]] = ...,
        unavailable_version_ids: _Optional[_Iterable[str]] = ...,
    ) -> None: ...

class GetFunctionCompilationRequest(_message.Message):
    __slots__ = ("function_version_id",)
    FUNCTION_VERSION_ID_FIELD_NUMBER: _ClassVar[int]
    function_version_id: str
    def __init__(self, function_version_id: _Optional[str] = ...) -> None: ...

class FunctionCompilationDiagnostic(_message.Message):
    __slots__ = ("message", "range")
    MESSAGE_FIELD_NUMBER: _ClassVar[int]
    RANGE_FIELD_NUMBER: _ClassVar[int]
    message: str
    range: FunctionCompilationSourceRange
    def __init__(
        self, message: _Optional[str] = ..., range: _Optional[_Union[FunctionCompilationSourceRange, _Mapping]] = ...
    ) -> None: ...

class GetFunctionCompilationResponse(_message.Message):
    __slots__ = ("expression", "diagnostic", "pending")
    EXPRESSION_FIELD_NUMBER: _ClassVar[int]
    DIAGNOSTIC_FIELD_NUMBER: _ClassVar[int]
    PENDING_FIELD_NUMBER: _ClassVar[int]
    expression: _expression_pb2.LogicalExprNode
    diagnostic: FunctionCompilationDiagnostic
    pending: bool
    def __init__(
        self,
        expression: _Optional[_Union[_expression_pb2.LogicalExprNode, _Mapping]] = ...,
        diagnostic: _Optional[_Union[FunctionCompilationDiagnostic, _Mapping]] = ...,
        pending: bool = ...,
    ) -> None: ...
