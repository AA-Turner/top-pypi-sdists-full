"""IR optimization passes: constant folding, algebraic simplification, copy prop, and DCE."""

from __future__ import annotations

import math
import struct
from collections.abc import Callable

from pyfasmc.ir.nodes import (
    BasicBlock,
    BinOp,
    Branch,
    BytesGet,
    BytesLen,
    BytesSlice,
    Call,
    Cast,
    CmpOp,
    ConstBool,
    ConstBytes,
    ConstFloat,
    ConstInt,
    ConstNone,
    ConstStr,
    Copy,
    DictClear,
    DictContains,
    DictGet,
    DictGetDefault,
    DictItems,
    DictKeyAt,
    DictKeys,
    DictLen,
    DictNew,
    DictPop,
    DictSet,
    DictValues,
    DynBinOp,
    DynBox,
    DynCmp,
    DynContains,
    DynEq,
    DynGetItem,
    DynLen,
    DynSetItem,
    DynTag,
    DynToStr,
    DynTruth,
    DynUnary,
    DynUnbox,
    ExcGetField,
    ExcNew,
    ExcSetField,
    FieldGet,
    FieldSet,
    FileClose,
    FileOpen,
    FileRead,
    FileReadBytes,
    FileReadLines,
    FileSeek,
    FileWrite,
    FileWriteBytes,
    GetExcCode,
    GetExcMsg,
    GetExcObj,
    GlobalGet,
    GlobalSet,
    Instr,
    IRFunction,
    IRModule,
    Jump,
    ListAppend,
    ListClear,
    ListContains,
    ListCopy,
    ListExtend,
    ListGet,
    ListLen,
    ListNew,
    ListPop,
    ListReverse,
    ListSet,
    ListSlice,
    ListSort,
    NativeCall,
    ObjNew,
    Operand,
    OptIsNone,
    OptNone,
    OptUnwrap,
    OptWrap,
    Print,
    RaiseExc,
    ReraiseExc,
    Return,
    SdkCall,
    SetAdd,
    SetNew,
    SetRemove,
    StrContains,
    StrFind,
    StrIndex,
    StrJoin,
    StrLen,
    StrMethod,
    StrReplace,
    StrSlice,
    StrSplit,
    Temp,
    Terminator,
    TryPop,
    TryPush,
    TupleGet,
    TupleGetDyn,
    TupleNew,
    UnaryOp,
    VirtualCall,
    VtableIs,
    operand_type,
)
from pyfasmc.types import FloatType, IntType, StrType

_INT64_MIN = -(1 << 63)
_INT64_MAX = (1 << 63) - 1

_PURE_INSTR_TYPES: tuple[type[Instr], ...] = (
    Copy,
    UnaryOp,
    BinOp,
    CmpOp,
    Cast,
    ListLen,
    ListContains,
    DictLen,
    DictContains,
    DictKeyAt,
    StrLen,
    BytesLen,
    StrContains,
    StrMethod,
)

_INT_BINOPS: dict[str, Callable[[int, int], int]] = {
    "+": lambda a, b: a + b,
    "-": lambda a, b: a - b,
    "*": lambda a, b: a * b,
    "//": lambda a, b: a // b,
    "%": lambda a, b: a % b,
    "&": lambda a, b: a & b,
    "|": lambda a, b: a | b,
    "^": lambda a, b: a ^ b,
    "<<": lambda a, b: a << b,
    ">>": lambda a, b: a >> b,
}

_FLT_BINOPS: dict[str, Callable[[float, float], float]] = {
    "+": lambda a, b: a + b,
    "-": lambda a, b: a - b,
    "*": lambda a, b: a * b,
    "/": lambda a, b: a / b,
    "//": lambda a, b: a // b,
    "%": lambda a, b: a % b,
}

_INT_CMPOPS: dict[str, Callable[[int, int], bool]] = {
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
    "<": lambda a, b: a < b,
    "<=": lambda a, b: a <= b,
    ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b,
}

_FLT_CMPOPS: dict[str, Callable[[float, float], bool]] = {
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
    "<": lambda a, b: a < b,
    "<=": lambda a, b: a <= b,
    ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b,
}


def _in_int64(value: int) -> bool:
    return _INT64_MIN <= value <= _INT64_MAX


def _is_const(op: Operand) -> bool:
    return isinstance(op, (ConstInt, ConstFloat, ConstBool, ConstStr, ConstBytes, ConstNone))


def _fold_unary(instr: UnaryOp) -> Operand | None:
    src = instr.operand
    if instr.op == "not" and isinstance(src, (ConstBool, ConstInt)):
        return ConstBool(not bool(src.value))
    if instr.op == "neg" and isinstance(src, ConstInt) and _in_int64(-src.value):
        return ConstInt(-src.value)
    if instr.op == "pos" and isinstance(src, (ConstInt, ConstFloat)):
        return src
    if instr.op == "bitnot" and isinstance(src, ConstInt) and _in_int64(~src.value):
        return ConstInt(~src.value)
    if instr.op == "neg" and isinstance(src, ConstFloat):
        return ConstFloat(label="", value=-src.value)
    if instr.op == "flt_abs" and isinstance(src, ConstFloat):
        return ConstFloat(label="", value=abs(src.value))
    return None


def _fold_binop(instr: BinOp) -> Operand | None:
    left, right = instr.left, instr.right
    if isinstance(left, ConstInt) and isinstance(right, ConstInt):
        if instr.op in ("//", "%") and right.value == 0:
            return None
        if instr.op == "**" and right.value >= 0 and right.value <= 62:
            val = left.value ** right.value
            return ConstInt(val) if _in_int64(val) else None
        if instr.op in ("<<", ">>") and (right.value < 0 or right.value >= 63):
            return None
        fn = _INT_BINOPS.get(instr.op)
        if fn is not None:
            val = fn(left.value, right.value)
            return ConstInt(val) if _in_int64(val) else None

    # Algebraic identities for int64 (safe when no division/side effects).
    if isinstance(instr.dst.ty, IntType):
        if instr.op in ("+", "-") and isinstance(right, ConstInt) and right.value == 0:
            return left
        if instr.op == "+" and isinstance(left, ConstInt) and left.value == 0:
            return right
        if instr.op in ("*", "//") and isinstance(right, ConstInt) and right.value == 1:
            return left
        if instr.op == "*" and isinstance(left, ConstInt) and left.value == 1:
            return right
        if instr.op == "*" and (
            (isinstance(right, ConstInt) and right.value == 0)
            or (isinstance(left, ConstInt) and left.value == 0)
        ):
            return ConstInt(0)

    if isinstance(left, ConstFloat) and isinstance(right, ConstFloat):
        if instr.op in ("/", "//", "%") and right.value == 0.0:
            return None
        flt_fn = _FLT_BINOPS.get(instr.op)
        if flt_fn is not None:
            res = flt_fn(left.value, right.value)
            if math.isfinite(res):
                return ConstFloat(label="", value=res)
    return None


def _fold_cmp(instr: CmpOp) -> Operand | None:
    if isinstance(instr.left, ConstInt) and isinstance(instr.right, ConstInt):
        fn = _INT_CMPOPS.get(instr.op)
        return ConstBool(fn(instr.left.value, instr.right.value)) if fn else None
    if isinstance(instr.left, ConstBool) and isinstance(instr.right, ConstBool):
        fn = _INT_CMPOPS.get(instr.op)
        return ConstBool(fn(int(instr.left.value), int(instr.right.value))) if fn else None
    if isinstance(instr.left, ConstFloat) and isinstance(instr.right, ConstFloat):
        flt_fn = _FLT_CMPOPS.get(instr.op)
        return ConstBool(flt_fn(instr.left.value, instr.right.value)) if flt_fn else None
    return None


def _subst_op(op: Operand, env: dict[str, Operand]) -> Operand:
    return env.get(op.name, op) if isinstance(op, Temp) else op


def _subst_instr(instr: Instr, env: dict[str, Operand]) -> Instr:
    if isinstance(instr, Copy):
        return Copy(dst=instr.dst, src=_subst_op(instr.src, env), span=instr.span)
    if isinstance(instr, UnaryOp):
        return UnaryOp(
            dst=instr.dst, op=instr.op, operand=_subst_op(instr.operand, env), span=instr.span
        )
    if isinstance(instr, BinOp):
        return BinOp(
            dst=instr.dst,
            op=instr.op,
            left=_subst_op(instr.left, env),
            right=_subst_op(instr.right, env),
            span=instr.span,
        )
    if isinstance(instr, CmpOp):
        return CmpOp(
            dst=instr.dst,
            op=instr.op,
            left=_subst_op(instr.left, env),
            right=_subst_op(instr.right, env),
            cmp_kind=instr.cmp_kind,
            span=instr.span,
        )
    if isinstance(instr, Cast):
        return Cast(
            dst=instr.dst,
            target=instr.target,
            operand=_subst_op(instr.operand, env),
            span=instr.span,
        )
    if isinstance(instr, Call):
        return Call(
            dst=instr.dst,
            callee=instr.callee,
            args=tuple(_subst_op(a, env) for a in instr.args),
            span=instr.span,
        )
    if isinstance(instr, Print):
        return Print(
            args=tuple(_subst_op(a, env) for a in instr.args),
            sep=_subst_op(instr.sep, env),
            end=_subst_op(instr.end, env),
            span=instr.span,
        )
    if isinstance(instr, ListNew):
        return ListNew(
            dst=instr.dst,
            elem_type=instr.elem_type,
            items=tuple(_subst_op(x, env) for x in instr.items),
            span=instr.span,
        )
    if isinstance(instr, ListLen):
        return ListLen(dst=instr.dst, target=_subst_op(instr.target, env), span=instr.span)
    if isinstance(instr, ListGet):
        return ListGet(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            index=_subst_op(instr.index, env),
            span=instr.span,
        )
    if isinstance(instr, ListSet):
        return ListSet(
            target=_subst_op(instr.target, env),
            index=_subst_op(instr.index, env),
            value=_subst_op(instr.value, env),
            span=instr.span,
        )
    if isinstance(instr, ListAppend):
        return ListAppend(
            target=_subst_op(instr.target, env),
            value=_subst_op(instr.value, env),
            span=instr.span,
        )
    if isinstance(instr, ListPop):
        return ListPop(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            index=_subst_op(instr.index, env) if instr.index is not None else None,
            span=instr.span,
        )
    if isinstance(instr, ListContains):
        return ListContains(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            value=_subst_op(instr.value, env),
            elem_kind=instr.elem_kind,
            span=instr.span,
        )
    if isinstance(instr, DictNew):
        return DictNew(
            dst=instr.dst,
            key_type=instr.key_type,
            val_type=instr.val_type,
            pairs=tuple((_subst_op(k, env), _subst_op(v, env)) for k, v in instr.pairs),
            span=instr.span,
        )
    if isinstance(instr, DictLen):
        return DictLen(dst=instr.dst, target=_subst_op(instr.target, env), span=instr.span)
    if isinstance(instr, DictGet):
        return DictGet(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            key=_subst_op(instr.key, env),
            span=instr.span,
        )
    if isinstance(instr, DictGetDefault):
        return DictGetDefault(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            key=_subst_op(instr.key, env),
            default=_subst_op(instr.default, env),
            span=instr.span,
        )
    if isinstance(instr, DictSet):
        return DictSet(
            target=_subst_op(instr.target, env),
            key=_subst_op(instr.key, env),
            value=_subst_op(instr.value, env),
            span=instr.span,
        )
    if isinstance(instr, DictContains):
        return DictContains(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            key=_subst_op(instr.key, env),
            span=instr.span,
        )
    if isinstance(instr, DictKeyAt):
        return DictKeyAt(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            index=_subst_op(instr.index, env),
            span=instr.span,
        )
    if isinstance(instr, StrLen):
        return StrLen(dst=instr.dst, target=_subst_op(instr.target, env), span=instr.span)
    if isinstance(instr, StrIndex):
        return StrIndex(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            index=_subst_op(instr.index, env),
            span=instr.span,
        )
    if isinstance(instr, StrContains):
        return StrContains(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            needle=_subst_op(instr.needle, env),
            span=instr.span,
        )
    if isinstance(instr, StrMethod):
        return StrMethod(
            dst=instr.dst,
            method=instr.method,
            target=_subst_op(instr.target, env),
            arg=_subst_op(instr.arg, env) if instr.arg is not None else None,
            span=instr.span,
        )
    if isinstance(instr, StrSlice):
        return StrSlice(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            start=_subst_op(instr.start, env),
            stop=_subst_op(instr.stop, env),
            step=_subst_op(instr.step, env),
            has_start=instr.has_start,
            has_stop=instr.has_stop,
            span=instr.span,
        )
    if isinstance(instr, ListSlice):
        return ListSlice(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            start=_subst_op(instr.start, env),
            stop=_subst_op(instr.stop, env),
            step=_subst_op(instr.step, env),
            has_start=instr.has_start,
            has_stop=instr.has_stop,
            span=instr.span,
        )
    if isinstance(instr, StrFind):
        return StrFind(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            sub=_subst_op(instr.sub, env),
            span=instr.span,
        )
    if isinstance(instr, StrReplace):
        return StrReplace(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            old=_subst_op(instr.old, env),
            new=_subst_op(instr.new, env),
            span=instr.span,
        )
    if isinstance(instr, StrSplit):
        return StrSplit(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            sep=_subst_op(instr.sep, env),
            span=instr.span,
        )
    if isinstance(instr, StrJoin):
        return StrJoin(
            dst=instr.dst,
            sep=_subst_op(instr.sep, env),
            items=_subst_op(instr.items, env),
            span=instr.span,
        )
    if isinstance(instr, ListClear):
        return ListClear(target=_subst_op(instr.target, env), span=instr.span)
    if isinstance(instr, ListReverse):
        return ListReverse(target=_subst_op(instr.target, env), span=instr.span)
    if isinstance(instr, ListCopy):
        return ListCopy(dst=instr.dst, target=_subst_op(instr.target, env), span=instr.span)
    if isinstance(instr, ListExtend):
        return ListExtend(
            target=_subst_op(instr.target, env),
            other=_subst_op(instr.other, env),
            span=instr.span,
        )
    if isinstance(instr, DictKeys):
        return DictKeys(dst=instr.dst, target=_subst_op(instr.target, env), span=instr.span)
    if isinstance(instr, DictValues):
        return DictValues(dst=instr.dst, target=_subst_op(instr.target, env), span=instr.span)
    if isinstance(instr, TupleNew):
        return TupleNew(
            dst=instr.dst,
            items=tuple(_subst_op(x, env) for x in instr.items),
            span=instr.span,
        )
    if isinstance(instr, TupleGet):
        return TupleGet(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            index=instr.index,
            span=instr.span,
        )
    if isinstance(instr, TupleGetDyn):
        return TupleGetDyn(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            index=_subst_op(instr.index, env),
            span=instr.span,
        )
    if isinstance(instr, SetNew):
        return SetNew(
            dst=instr.dst,
            elem_type=instr.elem_type,
            items=tuple(_subst_op(x, env) for x in instr.items),
            span=instr.span,
        )
    if isinstance(instr, SetAdd):
        return SetAdd(
            target=_subst_op(instr.target, env),
            value=_subst_op(instr.value, env),
            span=instr.span,
        )
    if isinstance(instr, SetRemove):
        return SetRemove(
            target=_subst_op(instr.target, env),
            value=_subst_op(instr.value, env),
            raise_if_missing=instr.raise_if_missing,
            span=instr.span,
        )
    if isinstance(instr, (TryPush, TryPop, GetExcCode, ReraiseExc, GetExcMsg, GetExcObj)):
        return instr
    if isinstance(instr, ExcNew):
        code = instr.code if isinstance(instr.code, int) else _subst_op(instr.code, env)
        return ExcNew(
            dst=instr.dst,
            code=code,
            msg=_subst_op(instr.msg, env),
            args=_subst_op(instr.args, env) if instr.args is not None else None,
            span=instr.span,
        )
    if isinstance(instr, ExcGetField):
        return ExcGetField(
            dst=instr.dst,
            obj=_subst_op(instr.obj, env),
            field=instr.field,
            offset=instr.offset,
            span=instr.span,
        )
    if isinstance(instr, ExcSetField):
        return ExcSetField(
            obj=_subst_op(instr.obj, env),
            field=instr.field,
            offset=instr.offset,
            value=_subst_op(instr.value, env),
            span=instr.span,
        )
    if isinstance(instr, DictPop):
        return DictPop(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            key=_subst_op(instr.key, env),
            default=_subst_op(instr.default, env) if instr.default is not None else None,
            span=instr.span,
        )
    if isinstance(instr, DictClear):
        return DictClear(target=_subst_op(instr.target, env), span=instr.span)
    if isinstance(instr, DictItems):
        return DictItems(dst=instr.dst, target=_subst_op(instr.target, env), span=instr.span)
    if isinstance(instr, ListSort):
        return ListSort(
            target=_subst_op(instr.target, env),
            elem_kind=instr.elem_kind,
            reverse=_subst_op(instr.reverse, env),
            span=instr.span,
        )
    if isinstance(instr, FileOpen):
        return FileOpen(
            dst=instr.dst,
            path=_subst_op(instr.path, env),
            mode=_subst_op(instr.mode, env),
            span=instr.span,
        )
    if isinstance(instr, FileRead):
        return FileRead(dst=instr.dst, target=_subst_op(instr.target, env), span=instr.span)
    if isinstance(instr, FileReadLines):
        return FileReadLines(dst=instr.dst, target=_subst_op(instr.target, env), span=instr.span)
    if isinstance(instr, FileWrite):
        return FileWrite(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            data=_subst_op(instr.data, env),
            span=instr.span,
        )
    if isinstance(instr, FileClose):
        return FileClose(target=_subst_op(instr.target, env), span=instr.span)
    if isinstance(instr, BytesLen):
        return BytesLen(dst=instr.dst, target=_subst_op(instr.target, env), span=instr.span)
    if isinstance(instr, BytesGet):
        return BytesGet(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            index=_subst_op(instr.index, env),
            span=instr.span,
        )
    if isinstance(instr, BytesSlice):
        return BytesSlice(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            start=_subst_op(instr.start, env),
            stop=_subst_op(instr.stop, env),
            step=_subst_op(instr.step, env),
            has_start=instr.has_start,
            has_stop=instr.has_stop,
            span=instr.span,
        )
    if isinstance(instr, FileReadBytes):
        return FileReadBytes(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            size=_subst_op(instr.size, env) if instr.size is not None else None,
            span=instr.span,
        )
    if isinstance(instr, FileWriteBytes):
        return FileWriteBytes(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            data=_subst_op(instr.data, env),
            span=instr.span,
        )
    if isinstance(instr, FileSeek):
        return FileSeek(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            offset=_subst_op(instr.offset, env),
            whence=_subst_op(instr.whence, env),
            span=instr.span,
        )
    if isinstance(instr, OptNone):
        return instr
    if isinstance(instr, OptWrap):
        return OptWrap(dst=instr.dst, value=_subst_op(instr.value, env), span=instr.span)
    if isinstance(instr, OptUnwrap):
        return OptUnwrap(dst=instr.dst, target=_subst_op(instr.target, env), span=instr.span)
    if isinstance(instr, OptIsNone):
        return OptIsNone(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            negate=instr.negate,
            span=instr.span,
        )
    if isinstance(instr, DynBox):
        return DynBox(
            dst=instr.dst,
            value=_subst_op(instr.value, env),
            tag=instr.tag,
            span=instr.span,
        )
    if isinstance(instr, DynTag):
        return DynTag(dst=instr.dst, target=_subst_op(instr.target, env), span=instr.span)
    if isinstance(instr, DynUnbox):
        return DynUnbox(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            tag=instr.tag,
            span=instr.span,
        )
    if isinstance(instr, DynTruth):
        return DynTruth(dst=instr.dst, target=_subst_op(instr.target, env), span=instr.span)
    if isinstance(instr, DynToStr):
        return DynToStr(dst=instr.dst, target=_subst_op(instr.target, env), span=instr.span)
    if isinstance(instr, DynEq):
        return DynEq(
            dst=instr.dst,
            left=_subst_op(instr.left, env),
            right=_subst_op(instr.right, env),
            negate=instr.negate,
            span=instr.span,
        )
    if isinstance(instr, DynBinOp):
        return DynBinOp(
            dst=instr.dst,
            op=instr.op,
            left=_subst_op(instr.left, env),
            right=_subst_op(instr.right, env),
            span=instr.span,
        )
    if isinstance(instr, DynUnary):
        return DynUnary(
            dst=instr.dst,
            op=instr.op,
            target=_subst_op(instr.target, env),
            span=instr.span,
        )
    if isinstance(instr, DynCmp):
        return DynCmp(
            dst=instr.dst,
            op=instr.op,
            left=_subst_op(instr.left, env),
            right=_subst_op(instr.right, env),
            span=instr.span,
        )
    if isinstance(instr, DynLen):
        return DynLen(dst=instr.dst, target=_subst_op(instr.target, env), span=instr.span)
    if isinstance(instr, DynGetItem):
        return DynGetItem(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            key=_subst_op(instr.key, env),
            span=instr.span,
        )
    if isinstance(instr, DynSetItem):
        return DynSetItem(
            target=_subst_op(instr.target, env),
            key=_subst_op(instr.key, env),
            value=_subst_op(instr.value, env),
            span=instr.span,
        )
    if isinstance(instr, DynContains):
        return DynContains(
            dst=instr.dst,
            target=_subst_op(instr.target, env),
            item=_subst_op(instr.item, env),
            span=instr.span,
        )
    if isinstance(instr, VtableIs):
        return VtableIs(
            dst=instr.dst,
            obj=_subst_op(instr.obj, env),
            vtable_labels=instr.vtable_labels,
            span=instr.span,
        )
    if isinstance(instr, VirtualCall):
        return VirtualCall(
            dst=instr.dst,
            obj=_subst_op(instr.obj, env),
            slot=instr.slot,
            args=tuple(_subst_op(a, env) for a in instr.args),
            return_type=instr.return_type,
            span=instr.span,
        )
    if isinstance(instr, RaiseExc):
        code = instr.code if isinstance(instr.code, int) else _subst_op(instr.code, env)
        exc_obj = _subst_op(instr.exc_obj, env) if instr.exc_obj is not None else None
        return RaiseExc(
            code=code,
            msg=_subst_op(instr.msg, env),
            exc_obj=exc_obj,
            span=instr.span,
        )
    if isinstance(instr, ObjNew):
        return instr
    if isinstance(instr, GlobalGet):
        return instr
    if isinstance(instr, GlobalSet):
        return GlobalSet(name=instr.name, src=_subst_op(instr.src, env), span=instr.span)
    if isinstance(instr, FieldGet):
        return FieldGet(
            dst=instr.dst,
            obj=_subst_op(instr.obj, env),
            class_name=instr.class_name,
            field_name=instr.field_name,
            offset=instr.offset,
            span=instr.span,
        )
    if isinstance(instr, FieldSet):
        return FieldSet(
            obj=_subst_op(instr.obj, env),
            class_name=instr.class_name,
            field_name=instr.field_name,
            offset=instr.offset,
            value=_subst_op(instr.value, env),
            span=instr.span,
        )
    if isinstance(instr, NativeCall):
        return NativeCall(
            dst=instr.dst,
            symbol=instr.symbol,
            args=tuple(_subst_op(a, env) for a in instr.args),
            span=instr.span,
        )
    return SdkCall(
        dst=instr.dst,
        symbol=instr.symbol,
        args=tuple(_subst_op(a, env) for a in instr.args),
        span=instr.span,
    )


def _subst_term(term: Terminator, env: dict[str, Operand]) -> Terminator:
    if isinstance(term, Branch):
        cond = _subst_op(term.cond, env)
        if isinstance(cond, (ConstBool, ConstInt)):
            return Jump(
                target=term.then_label if bool(cond.value) else term.else_label,
                span=term.span,
            )
        return Branch(
            cond=cond,
            then_label=term.then_label,
            else_label=term.else_label,
            span=term.span,
        )
    if isinstance(term, Return) and term.value is not None:
        return Return(value=_subst_op(term.value, env), span=term.span)
    return term


def _instr_dst(instr: Instr) -> Temp | None:
    return getattr(instr, "dst", None)


def _used_temps_in_op(op: Operand) -> set[str]:
    return {op.name} if isinstance(op, Temp) else set()


def _used_temps_in_instr(instr: Instr) -> set[str]:
    used: set[str] = set()
    if isinstance(instr, Copy):
        used |= _used_temps_in_op(instr.src)
    elif isinstance(instr, (UnaryOp, Cast)):
        used |= _used_temps_in_op(instr.operand)
    elif isinstance(instr, (BinOp, CmpOp)):
        used |= _used_temps_in_op(instr.left) | _used_temps_in_op(instr.right)
    elif isinstance(instr, Call):
        for a in instr.args:
            used |= _used_temps_in_op(a)
    elif isinstance(instr, Print):
        used |= _used_temps_in_op(instr.sep) | _used_temps_in_op(instr.end)
        for a in instr.args:
            used |= _used_temps_in_op(a)
    elif isinstance(instr, ListNew):
        for x in instr.items:
            used |= _used_temps_in_op(x)
    elif isinstance(instr, (ListLen, DictLen, StrLen)):
        used |= _used_temps_in_op(instr.target)
    elif isinstance(instr, (ListGet, StrIndex, DictKeyAt, TupleGetDyn)):
        used |= _used_temps_in_op(instr.target) | _used_temps_in_op(instr.index)
    elif isinstance(instr, (ListSet, DictSet)):
        k_or_i = instr.index if isinstance(instr, ListSet) else instr.key
        used |= (
            _used_temps_in_op(instr.target)
            | _used_temps_in_op(k_or_i)
            | _used_temps_in_op(instr.value)
        )
    elif isinstance(instr, (ListAppend, ListContains)):
        used |= _used_temps_in_op(instr.target) | _used_temps_in_op(instr.value)
    elif isinstance(instr, ListPop):
        used |= _used_temps_in_op(instr.target)
        if instr.index is not None:
            used |= _used_temps_in_op(instr.index)
    elif isinstance(instr, DictNew):
        for k, v in instr.pairs:
            used |= _used_temps_in_op(k) | _used_temps_in_op(v)
    elif isinstance(instr, (DictGet, DictContains)):
        used |= _used_temps_in_op(instr.target) | _used_temps_in_op(instr.key)
    elif isinstance(instr, DictGetDefault):
        used |= (
            _used_temps_in_op(instr.target)
            | _used_temps_in_op(instr.key)
            | _used_temps_in_op(instr.default)
        )
    elif isinstance(instr, StrContains):
        used |= _used_temps_in_op(instr.target) | _used_temps_in_op(instr.needle)
    elif isinstance(instr, StrMethod):
        used |= _used_temps_in_op(instr.target)
        if instr.arg is not None:
            used |= _used_temps_in_op(instr.arg)
    elif isinstance(instr, (StrSlice, ListSlice)):
        used |= (
            _used_temps_in_op(instr.target)
            | _used_temps_in_op(instr.start)
            | _used_temps_in_op(instr.stop)
            | _used_temps_in_op(instr.step)
        )
    elif isinstance(instr, StrFind):
        used |= _used_temps_in_op(instr.target) | _used_temps_in_op(instr.sub)
    elif isinstance(instr, StrReplace):
        used |= (
            _used_temps_in_op(instr.target)
            | _used_temps_in_op(instr.old)
            | _used_temps_in_op(instr.new)
        )
    elif isinstance(instr, StrSplit):
        used |= _used_temps_in_op(instr.target) | _used_temps_in_op(instr.sep)
    elif isinstance(instr, StrJoin):
        used |= _used_temps_in_op(instr.sep) | _used_temps_in_op(instr.items)
    elif isinstance(instr, (ListClear, ListReverse, ListCopy, DictKeys, DictValues)):
        used |= _used_temps_in_op(instr.target)
    elif isinstance(instr, ListExtend):
        used |= _used_temps_in_op(instr.target) | _used_temps_in_op(instr.other)
    elif isinstance(instr, (TupleNew, SetNew)):
        for x in instr.items:
            used |= _used_temps_in_op(x)
    elif isinstance(instr, TupleGet):
        used |= _used_temps_in_op(instr.target)
    elif isinstance(instr, (SetAdd, SetRemove)):
        used |= _used_temps_in_op(instr.target) | _used_temps_in_op(instr.value)
    elif isinstance(instr, RaiseExc):
        if not isinstance(instr.code, int):
            used |= _used_temps_in_op(instr.code)
        used |= _used_temps_in_op(instr.msg)
        if instr.exc_obj is not None:
            used |= _used_temps_in_op(instr.exc_obj)
    elif isinstance(instr, ExcNew):
        if not isinstance(instr.code, int):
            used |= _used_temps_in_op(instr.code)
        used |= _used_temps_in_op(instr.msg)
        if instr.args is not None:
            used |= _used_temps_in_op(instr.args)
    elif isinstance(instr, ExcGetField):
        used |= _used_temps_in_op(instr.obj)
    elif isinstance(instr, ExcSetField):
        used |= _used_temps_in_op(instr.obj) | _used_temps_in_op(instr.value)
    elif isinstance(instr, DictPop):
        used |= _used_temps_in_op(instr.target) | _used_temps_in_op(instr.key)
        if instr.default is not None:
            used |= _used_temps_in_op(instr.default)
    elif isinstance(instr, (DictClear, DictItems, FileRead, FileReadLines, FileClose)):
        used |= _used_temps_in_op(instr.target)
    elif isinstance(instr, ListSort):
        used |= _used_temps_in_op(instr.target) | _used_temps_in_op(instr.reverse)
    elif isinstance(instr, FileOpen):
        used |= _used_temps_in_op(instr.path) | _used_temps_in_op(instr.mode)
    elif isinstance(instr, (FileWrite, FileWriteBytes)):
        used |= _used_temps_in_op(instr.target) | _used_temps_in_op(instr.data)
    elif isinstance(instr, FileSeek):
        used |= (
            _used_temps_in_op(instr.target)
            | _used_temps_in_op(instr.offset)
            | _used_temps_in_op(instr.whence)
        )
    elif isinstance(instr, FileReadBytes):
        used |= _used_temps_in_op(instr.target)
        if instr.size is not None:
            used |= _used_temps_in_op(instr.size)
    elif isinstance(
        instr,
        (
            BytesLen,
            OptUnwrap,
            OptIsNone,
            DynTag,
            DynUnbox,
            DynTruth,
            DynToStr,
            DynUnary,
            DynLen,
        ),
    ):
        used |= _used_temps_in_op(instr.target)
    elif isinstance(instr, (OptWrap, DynBox)):
        used |= _used_temps_in_op(instr.value)
    elif isinstance(instr, (DynEq, DynBinOp, DynCmp)):
        used |= _used_temps_in_op(instr.left) | _used_temps_in_op(instr.right)
    elif isinstance(instr, DynGetItem):
        used |= _used_temps_in_op(instr.target) | _used_temps_in_op(instr.key)
    elif isinstance(instr, DynSetItem):
        used |= (
            _used_temps_in_op(instr.target)
            | _used_temps_in_op(instr.key)
            | _used_temps_in_op(instr.value)
        )
    elif isinstance(instr, DynContains):
        used |= _used_temps_in_op(instr.target) | _used_temps_in_op(instr.item)
    elif isinstance(instr, BytesGet):
        used |= _used_temps_in_op(instr.target) | _used_temps_in_op(instr.index)
    elif isinstance(instr, BytesSlice):
        used |= (
            _used_temps_in_op(instr.target)
            | _used_temps_in_op(instr.start)
            | _used_temps_in_op(instr.stop)
            | _used_temps_in_op(instr.step)
        )
    elif isinstance(instr, VtableIs):
        used |= _used_temps_in_op(instr.obj)
    elif isinstance(instr, VirtualCall):
        used |= _used_temps_in_op(instr.obj)
        for a in instr.args:
            used |= _used_temps_in_op(a)
    elif isinstance(instr, FieldGet):
        used |= _used_temps_in_op(instr.obj)
    elif isinstance(instr, FieldSet):
        used |= _used_temps_in_op(instr.obj) | _used_temps_in_op(instr.value)
    elif isinstance(instr, GlobalSet):
        used |= _used_temps_in_op(instr.src)
    elif isinstance(instr, (SdkCall, NativeCall)):
        for a in instr.args:
            used |= _used_temps_in_op(a)
    return used


def _used_temps_in_term(term: Terminator) -> set[str]:
    if isinstance(term, Branch):
        return _used_temps_in_op(term.cond)
    if isinstance(term, Return) and term.value is not None:
        return _used_temps_in_op(term.value)
    return set()


def _flt_key(val: float) -> bytes:
    return struct.pack("<d", val)


def _optimize_block(
    block: BasicBlock,
    float_pool: dict[bytes, str],
    extra_floats: list[tuple[str, float]],
) -> BasicBlock:
    # Local copy propagation + constant folding.
    env: dict[str, Operand] = {}
    new_instrs: list[Instr] = []
    for raw in block.instrs:
        instr = _subst_instr(raw, env)
        dst = _instr_dst(instr)
        if dst is not None:
            # Invalidate prior copies pointing to overwritten dst or referencing dst.
            env.pop(dst.name, None)
            stale = [k for k, v in env.items() if isinstance(v, Temp) and v.name == dst.name]
            for k in stale:
                del env[k]

        folded: Operand | None = None
        if isinstance(instr, UnaryOp):
            folded = _fold_unary(instr)
        elif isinstance(instr, BinOp):
            folded = _fold_binop(instr)
        elif isinstance(instr, CmpOp):
            folded = _fold_cmp(instr)

        if folded is not None and dst is not None:
            if isinstance(folded, ConstFloat) and not folded.label:
                fkey = _flt_key(folded.value)
                lbl = float_pool.get(fkey)
                if lbl is None:
                    lbl = f"_flt_{len(float_pool) + len(extra_floats)}"
                    float_pool[fkey] = lbl
                    extra_floats.append((lbl, folded.value))
                folded = ConstFloat(label=lbl, value=folded.value)
            # Only propagate float fold when types match cleanly.
            if not (isinstance(folded, ConstFloat) and not isinstance(dst.ty, FloatType)):
                instr = Copy(dst=dst, src=folded, span=instr.span)

        if isinstance(instr, Copy):
            if isinstance(instr.src, Temp) and instr.src.name == instr.dst.name:
                continue
            if _is_const(instr.src) or (
                isinstance(instr.src, Temp) and instr.src.ty == instr.dst.ty
            ):
                env[instr.dst.name] = instr.src

        new_instrs.append(instr)

    new_term = _subst_term(block.terminator, env)
    return BasicBlock(label=block.label, instrs=tuple(new_instrs), terminator=new_term)


def _prune_unreachable(blocks: tuple[BasicBlock, ...]) -> tuple[BasicBlock, ...]:
    if not blocks:
        return blocks
    by_label = {b.label: b for b in blocks}
    reachable: set[str] = set()
    stack = [blocks[0].label]
    while stack:
        lbl = stack.pop()
        if lbl in reachable:
            continue
        reachable.add(lbl)
        blk = by_label.get(lbl)
        if blk is None:
            continue
        for instr in blk.instrs:
            if isinstance(instr, TryPush):
                stack.append(instr.catch_label)
        term = blk.terminator
        if isinstance(term, Jump):
            stack.append(term.target)
        elif isinstance(term, Branch):
            stack.extend((term.then_label, term.else_label))
    return tuple(b for b in blocks if b.label in reachable)


def _is_removable_dead(instr: Instr) -> bool:
    if isinstance(instr, BinOp):
        # Division, modulo, pow, and shifts may raise at runtime.
        return instr.op not in ("/", "//", "%", "**", "<<", ">>")
    if isinstance(instr, Cast):
        # int(s) may raise ValueError at runtime.
        return not (
            isinstance(instr.target, IntType)
            and isinstance(operand_type(instr.operand), StrType)
        )
    return isinstance(instr, _PURE_INSTR_TYPES)


def _eliminate_dead_code(blocks: tuple[BasicBlock, ...]) -> tuple[BasicBlock, ...]:
    live: set[str] = set()
    for blk in blocks:
        live |= _used_temps_in_term(blk.terminator)
        for instr in blk.instrs:
            live |= _used_temps_in_instr(instr)
    cleaned: list[BasicBlock] = []
    for blk in blocks:
        kept: list[Instr] = []
        for instr in blk.instrs:
            dst = _instr_dst(instr)
            if _is_removable_dead(instr) and dst is not None and dst.name not in live:
                continue
            kept.append(instr)
        cleaned.append(BasicBlock(label=blk.label, instrs=tuple(kept), terminator=blk.terminator))
    return tuple(cleaned)


def _optimize_function(
    fn: IRFunction,
    opt_level: int,
    float_pool: dict[bytes, str],
    extra_floats: list[tuple[str, float]],
) -> IRFunction:
    max_iters = 1 if opt_level == 1 else 4
    blocks = fn.blocks
    for _ in range(max_iters):
        prev = blocks
        blocks = tuple(_optimize_block(b, float_pool, extra_floats) for b in blocks)
        blocks = _prune_unreachable(blocks)
        blocks = _eliminate_dead_code(blocks)
        if blocks == prev:
            break

    # Compact unused local slots after DCE (preserving params).
    param_names = {p.name for p in fn.params}
    referenced: set[str] = set(param_names)
    for blk in blocks:
        referenced |= _used_temps_in_term(blk.terminator)
        for instr in blk.instrs:
            referenced |= _used_temps_in_instr(instr)
            dst = _instr_dst(instr)
            if dst is not None:
                referenced.add(dst.name)
    new_locals = tuple(tmp for tmp in fn.locals if tmp.name in referenced)

    return IRFunction(
        name=fn.name,
        params=fn.params,
        return_type=fn.return_type,
        locals=new_locals,
        blocks=blocks,
        is_entry=fn.is_entry,
        span=fn.span,
    )


def optimize_module(module: IRModule, *, opt_level: int = 1) -> IRModule:
    """Run constant folding, copy propagation, DCE, and CFG pruning on an IRModule."""
    if opt_level <= 0:
        return module
    float_pool: dict[bytes, str] = {_flt_key(val): lbl for lbl, val in module.float_literals}
    extra_floats: list[tuple[str, float]] = []
    funcs = tuple(
        _optimize_function(fn, opt_level, float_pool, extra_floats)
        for fn in module.functions
    )
    return IRModule(
        name=module.name,
        source_file=module.source_file,
        functions=funcs,
        string_literals=module.string_literals,
        float_literals=module.float_literals + tuple(extra_floats),
        classes=module.classes,
        bytes_literals=module.bytes_literals,
        vtables=module.vtables,
        global_vars=module.global_vars,
    )
