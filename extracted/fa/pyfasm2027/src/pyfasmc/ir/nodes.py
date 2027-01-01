"""Frozen, slotted three-address IR nodes and CFG structures."""

from __future__ import annotations

from dataclasses import dataclass

from pyfasmc.errors import UNKNOWN_SPAN, SourceSpan
from pyfasmc.types.types import BOOL, BYTES, FLOAT, INT, NONE, STR, PyType

# ---------------------------------------------------------------------------
# Operands
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Temp:
    name: str
    ty: PyType


@dataclass(frozen=True, slots=True)
class ConstInt:
    value: int


@dataclass(frozen=True, slots=True)
class ConstFloat:
    label: str
    value: float


@dataclass(frozen=True, slots=True)
class ConstBool:
    value: bool


@dataclass(frozen=True, slots=True)
class ConstStr:
    label: str
    value: str


@dataclass(frozen=True, slots=True)
class ConstBytes:
    label: str
    value: bytes


@dataclass(frozen=True, slots=True)
class ConstNone:
    pass


Operand = Temp | ConstInt | ConstFloat | ConstBool | ConstStr | ConstBytes | ConstNone


def operand_type(op: Operand) -> PyType:
    if isinstance(op, Temp):
        return op.ty
    if isinstance(op, ConstInt):
        return INT
    if isinstance(op, ConstFloat):
        return FLOAT
    if isinstance(op, ConstBool):
        return BOOL
    if isinstance(op, ConstStr):
        return STR
    if isinstance(op, ConstBytes):
        return BYTES
    return NONE


# ---------------------------------------------------------------------------
# Instructions
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Copy:
    dst: Temp
    src: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class UnaryOp:
    dst: Temp
    op: str
    operand: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class BinOp:
    dst: Temp
    op: str
    left: Operand
    right: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class CmpOp:
    dst: Temp
    op: str
    left: Operand
    right: Operand
    cmp_kind: str
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class Cast:
    dst: Temp
    target: PyType
    operand: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class Call:
    dst: Temp | None
    callee: str
    args: tuple[Operand, ...]
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class Print:
    args: tuple[Operand, ...]
    sep: Operand
    end: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class ListNew:
    dst: Temp
    elem_type: PyType
    items: tuple[Operand, ...]
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class ListLen:
    dst: Temp
    target: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class ListGet:
    dst: Temp
    target: Operand
    index: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class ListSet:
    target: Operand
    index: Operand
    value: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class ListAppend:
    target: Operand
    value: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class ListPop:
    dst: Temp
    target: Operand
    index: Operand | None
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class ListContains:
    dst: Temp
    target: Operand
    value: Operand
    elem_kind: str
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DictNew:
    dst: Temp
    key_type: PyType
    val_type: PyType
    pairs: tuple[tuple[Operand, Operand], ...]
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DictLen:
    dst: Temp
    target: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DictGet:
    dst: Temp
    target: Operand
    key: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DictGetDefault:
    dst: Temp
    target: Operand
    key: Operand
    default: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DictSet:
    target: Operand
    key: Operand
    value: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DictContains:
    dst: Temp
    target: Operand
    key: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DictKeyAt:
    dst: Temp
    target: Operand
    index: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class StrLen:
    dst: Temp
    target: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class StrIndex:
    dst: Temp
    target: Operand
    index: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class StrContains:
    dst: Temp
    target: Operand
    needle: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class StrMethod:
    dst: Temp
    method: str
    target: Operand
    arg: Operand | None
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class StrSlice:
    dst: Temp
    target: Operand
    start: Operand
    stop: Operand
    step: Operand
    has_start: bool
    has_stop: bool
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class StrFind:
    dst: Temp
    target: Operand
    sub: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class StrReplace:
    dst: Temp
    target: Operand
    old: Operand
    new: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class StrSplit:
    dst: Temp
    target: Operand
    sep: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class StrJoin:
    dst: Temp
    sep: Operand
    items: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class ListSlice:
    dst: Temp
    target: Operand
    start: Operand
    stop: Operand
    step: Operand
    has_start: bool
    has_stop: bool
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class ListClear:
    target: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class ListReverse:
    target: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class ListCopy:
    dst: Temp
    target: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class ListExtend:
    target: Operand
    other: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DictKeys:
    dst: Temp
    target: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DictValues:
    dst: Temp
    target: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class TupleNew:
    dst: Temp
    items: tuple[Operand, ...]
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class TupleGet:
    dst: Temp
    target: Operand
    index: int
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class TupleGetDyn:
    dst: Temp
    target: Operand
    index: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class SetNew:
    dst: Temp
    elem_type: PyType
    items: tuple[Operand, ...]
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class SetAdd:
    target: Operand
    value: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class SetRemove:
    target: Operand
    value: Operand
    raise_if_missing: bool
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class TryPush:
    frame_id: str
    catch_label: str
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class TryPop:
    frame_id: str
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class RaiseExc:
    code: int | Operand
    msg: Operand
    exc_obj: Operand | None = None
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class GetExcCode:
    dst: Temp
    frame_id: str
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class ReraiseExc:
    frame_id: str
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class GetExcMsg:
    dst: Temp
    frame_id: str
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class GetExcObj:
    dst: Temp
    frame_id: str
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class ExcNew:
    dst: Temp
    code: int | Operand
    msg: Operand
    args: Operand | None = None
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class ExcGetField:
    dst: Temp
    obj: Operand
    field: str
    offset: int
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class ExcSetField:
    obj: Operand
    field: str
    offset: int
    value: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DictPop:
    dst: Temp
    target: Operand
    key: Operand
    default: Operand | None
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DictClear:
    target: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DictItems:
    dst: Temp
    target: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class ListSort:
    target: Operand
    elem_kind: str
    reverse: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class FileOpen:
    dst: Temp
    path: Operand
    mode: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class FileRead:
    dst: Temp
    target: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class FileReadLines:
    dst: Temp
    target: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class FileWrite:
    dst: Temp
    target: Operand
    data: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class FileClose:
    target: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class BytesLen:
    dst: Temp
    target: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class BytesGet:
    dst: Temp
    target: Operand
    index: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class BytesSlice:
    dst: Temp
    target: Operand
    start: Operand
    stop: Operand
    step: Operand
    has_start: bool
    has_stop: bool
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class FileReadBytes:
    dst: Temp
    target: Operand
    size: Operand | None = None
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class FileWriteBytes:
    dst: Temp
    target: Operand
    data: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class FileSeek:
    dst: Temp
    target: Operand
    offset: Operand
    whence: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class OptNone:
    dst: Temp
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class OptWrap:
    dst: Temp
    value: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class OptUnwrap:
    dst: Temp
    target: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class OptIsNone:
    dst: Temp
    target: Operand
    negate: bool
    span: SourceSpan = UNKNOWN_SPAN


DYN_NONE = 0
DYN_INT = 1
DYN_FLOAT = 2
DYN_BOOL = 3
DYN_STR = 4
DYN_BYTES = 5
DYN_OBJ = 6
DYN_LIST = 7
DYN_DICT = 8
DYN_TUPLE = 9
DYN_EXC = 10


@dataclass(frozen=True, slots=True)
class DynBox:
    dst: Temp
    value: Operand
    tag: int
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DynTag:
    dst: Temp
    target: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DynUnbox:
    dst: Temp
    target: Operand
    tag: int
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DynTruth:
    dst: Temp
    target: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DynToStr:
    dst: Temp
    target: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DynEq:
    dst: Temp
    left: Operand
    right: Operand
    negate: bool
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DynBinOp:
    dst: Temp
    op: str
    left: Operand
    right: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DynUnary:
    dst: Temp
    op: str
    target: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DynCmp:
    dst: Temp
    op: str
    left: Operand
    right: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DynLen:
    dst: Temp
    target: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DynGetItem:
    dst: Temp
    target: Operand
    key: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DynSetItem:
    target: Operand
    key: Operand
    value: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class DynContains:
    dst: Temp
    target: Operand
    item: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class VtableIs:
    dst: Temp
    obj: Operand
    vtable_labels: tuple[str, ...]
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class VirtualCall:
    dst: Temp | None
    obj: Operand
    slot: int
    args: tuple[Operand, ...]
    return_type: PyType
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class ObjNew:
    dst: Temp
    class_name: str
    size_bytes: int
    span: SourceSpan = UNKNOWN_SPAN
    vtable_label: str = ""


@dataclass(frozen=True, slots=True)
class FieldGet:
    dst: Temp
    obj: Operand
    class_name: str
    field_name: str
    offset: int
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class FieldSet:
    obj: Operand
    class_name: str
    field_name: str
    offset: int
    value: Operand
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class SdkCall:
    dst: Temp | None
    symbol: str
    args: tuple[Operand, ...]
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class NativeCall:
    dst: Temp | None
    symbol: str
    args: tuple[Operand, ...]
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class GlobalGet:
    dst: Temp
    name: str
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class GlobalSet:
    name: str
    src: Operand
    span: SourceSpan = UNKNOWN_SPAN


Instr = (
    Copy
    | UnaryOp
    | BinOp
    | CmpOp
    | Cast
    | Call
    | Print
    | ListNew
    | ListLen
    | ListGet
    | ListSet
    | ListAppend
    | ListPop
    | ListContains
    | DictNew
    | DictLen
    | DictGet
    | DictGetDefault
    | DictSet
    | DictContains
    | DictKeyAt
    | StrLen
    | StrIndex
    | StrContains
    | StrMethod
    | StrSlice
    | StrFind
    | StrReplace
    | StrSplit
    | StrJoin
    | ListSlice
    | ListClear
    | ListReverse
    | ListCopy
    | ListExtend
    | DictKeys
    | DictValues
    | TupleNew
    | TupleGet
    | TupleGetDyn
    | SetNew
    | SetAdd
    | SetRemove
    | TryPush
    | TryPop
    | RaiseExc
    | GetExcCode
    | ReraiseExc
    | GetExcMsg
    | GetExcObj
    | ExcNew
    | ExcGetField
    | ExcSetField
    | DictPop
    | DictClear
    | DictItems
    | ListSort
    | FileOpen
    | FileRead
    | FileReadLines
    | FileWrite
    | FileClose
    | BytesLen
    | BytesGet
    | BytesSlice
    | FileReadBytes
    | FileWriteBytes
    | FileSeek
    | OptNone
    | OptWrap
    | OptUnwrap
    | OptIsNone
    | DynBox
    | DynTag
    | DynUnbox
    | DynTruth
    | DynToStr
    | DynEq
    | DynBinOp
    | DynUnary
    | DynCmp
    | DynLen
    | DynGetItem
    | DynSetItem
    | DynContains
    | VtableIs
    | VirtualCall
    | ObjNew
    | FieldGet
    | FieldSet
    | GlobalGet
    | GlobalSet
    | SdkCall
    | NativeCall
)


# ---------------------------------------------------------------------------
# Terminators & CFG
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Jump:
    target: str
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class Branch:
    cond: Operand
    then_label: str
    else_label: str
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class Return:
    value: Operand | None
    span: SourceSpan = UNKNOWN_SPAN


Terminator = Jump | Branch | Return


@dataclass(frozen=True, slots=True)
class BasicBlock:
    label: str
    instrs: tuple[Instr, ...]
    terminator: Terminator


@dataclass(frozen=True, slots=True)
class IRParam:
    name: str
    ty: PyType


@dataclass(frozen=True, slots=True)
class IRFunction:
    name: str
    params: tuple[IRParam, ...]
    return_type: PyType
    locals: tuple[Temp, ...]
    blocks: tuple[BasicBlock, ...]
    is_entry: bool = False
    span: SourceSpan = UNKNOWN_SPAN


@dataclass(frozen=True, slots=True)
class IRClassLayout:
    name: str
    fields: tuple[tuple[str, PyType], ...]
    size_bytes: int


@dataclass(frozen=True, slots=True)
class IRModule:
    name: str
    source_file: str
    functions: tuple[IRFunction, ...]
    string_literals: tuple[tuple[str, str], ...]
    float_literals: tuple[tuple[str, float], ...]
    classes: tuple[IRClassLayout, ...] = ()
    bytes_literals: tuple[tuple[str, bytes], ...] = ()
    vtables: tuple[tuple[str, tuple[str, ...]], ...] = ()
    global_vars: tuple[str, ...] = ()
