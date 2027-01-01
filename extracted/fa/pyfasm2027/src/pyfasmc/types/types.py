"""Static type definitions and annotation parsing for pyfasmc."""

from __future__ import annotations

import ast
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Literal

from pyfasmc.errors import CompileTypeError, SourceSpan, UnsupportedFeatureError

_ALLOW_ANY_ANNOTATIONS: ContextVar[bool] = ContextVar("_pyfasmc_allow_any", default=False)


@contextmanager
def allow_any_annotations(enabled: bool) -> Iterator[None]:
    """Scope `typing.Any` annotation parsing (enabled only in `--compat` mode)."""
    token = _ALLOW_ANY_ANNOTATIONS.set(enabled)
    try:
        yield
    finally:
        _ALLOW_ANY_ANNOTATIONS.reset(token)


def span_of(node: ast.AST) -> SourceSpan:
    end_col_raw = getattr(node, "end_col_offset", None)
    return SourceSpan(
        line=getattr(node, "lineno", 0),
        col=getattr(node, "col_offset", 0) + 1 if hasattr(node, "col_offset") else 0,
        end_line=getattr(node, "end_lineno", None),
        end_col=end_col_raw + 1 if isinstance(end_col_raw, int) else None,
    )


@dataclass(frozen=True, slots=True)
class IntType:
    name: str = "int"


@dataclass(frozen=True, slots=True)
class FloatType:
    name: str = "float"


@dataclass(frozen=True, slots=True)
class BoolType:
    name: str = "bool"


@dataclass(frozen=True, slots=True)
class StrType:
    name: str = "str"


@dataclass(frozen=True, slots=True)
class NoneType:
    name: str = "None"


@dataclass(frozen=True, slots=True)
class ListType:
    element: PyType

    @property
    def name(self) -> str:
        return f"list[{format_type(self.element)}]"


@dataclass(frozen=True, slots=True)
class DictType:
    key: PyType
    value: PyType

    @property
    def name(self) -> str:
        return f"dict[{format_type(self.key)}, {format_type(self.value)}]"


@dataclass(frozen=True, slots=True)
class TupleType:
    elements: tuple[PyType, ...]

    @property
    def name(self) -> str:
        inner = ", ".join(format_type(e) for e in self.elements)
        return f"tuple[{inner}]"


@dataclass(frozen=True, slots=True)
class SetType:
    element: PyType

    @property
    def name(self) -> str:
        return f"set[{format_type(self.element)}]"


@dataclass(frozen=True, slots=True)
class ClassType:
    class_name: str

    @property
    def name(self) -> str:
        return self.class_name


@dataclass(frozen=True, slots=True)
class BytesType:
    name: str = "bytes"


@dataclass(frozen=True, slots=True)
class FileType:
    name: str = "file"


@dataclass(frozen=True, slots=True)
class BinaryFileType:
    name: str = "bfile"


@dataclass(frozen=True, slots=True)
class OptionalType:
    element: PyType

    @property
    def name(self) -> str:
        return f"Optional[{format_type(self.element)}]"


@dataclass(frozen=True, slots=True)
class TypedDictType:
    fields: tuple[tuple[str, PyType], ...]

    @property
    def name(self) -> str:
        inner = ", ".join(f"{k!r}: {format_type(t)}" for k, t in self.fields)
        return f"TypedDict({{{inner}}})"


@dataclass(frozen=True, slots=True)
class ExcType:
    """Heap-allocated structured exception object (`ExcBox`, 104 bytes)."""

    exc_name: str = "Exception"

    @property
    def name(self) -> str:
        return self.exc_name


@dataclass(frozen=True, slots=True)
class DictViewType:
    """Zero-allocation live view over a `DictBox*` (`dict_keys`/`dict_values`/`dict_items`)."""

    kind: Literal["keys", "values", "items"]
    key: PyType
    value: PyType

    @property
    def elem_type(self) -> PyType:
        if self.kind == "keys":
            return self.key
        if self.kind == "values":
            return self.value
        return TupleType((self.key, self.value))

    @property
    def name(self) -> str:
        return f"dict_{self.kind}[{format_type(self.key)}, {format_type(self.value)}]"


@dataclass(frozen=True, slots=True)
class AnyType:
    """Dynamically tagged runtime value (`DynBox`, 16 bytes) enabled in `--compat` mode."""

    name: str = "Any"


PyType = (
    IntType
    | FloatType
    | BoolType
    | StrType
    | BytesType
    | NoneType
    | ListType
    | DictType
    | TupleType
    | SetType
    | ClassType
    | FileType
    | BinaryFileType
    | OptionalType
    | TypedDictType
    | ExcType
    | DictViewType
    | AnyType
)

INT = IntType()
FLOAT = FloatType()
BOOL = BoolType()
STR = StrType()
BYTES = BytesType()
NONE = NoneType()
FILE = FileType()
BIN_FILE = BinaryFileType()
ANY = AnyType()

_SIMPLE_TYPES: dict[str, PyType] = {
    "int": INT,
    "float": FLOAT,
    "bool": BOOL,
    "str": STR,
    "bytes": BYTES,
    "TextIO": FILE,
    "BinaryIO": BIN_FILE,
    "None": NONE,
}

EXC_TYPE_NAMES: frozenset[str] = frozenset(
    {
        "BaseException",
        "Exception",
        "ArithmeticError",
        "OverflowError",
        "ZeroDivisionError",
        "LookupError",
        "IndexError",
        "KeyError",
        "ValueError",
        "UnicodeError",
        "UnicodeDecodeError",
        "UnicodeEncodeError",
        "EOFError",
        "StopIteration",
        "OSError",
        "FileNotFoundError",
        "FileExistsError",
        "IsADirectoryError",
        "NotADirectoryError",
        "ConnectionError",
        "BrokenPipeError",
        "ConnectionResetError",
        "PermissionError",
        "TimeoutError",
        "KeyboardInterrupt",
        "SystemExit",
        "RuntimeError",
        "RecursionError",
        "TypeError",
        "AttributeError",
        "NotImplementedError",
        "NameError",
        "AssertionError",
        "MemoryError",
        "ImportError",
        "ModuleNotFoundError",
        "mod_zlib__error",
        "mod_zipfile__BadZipFile",
        "mod_lzma__LZMAError",
        "mod_tarfile__TarError",
        "mod_struct__error",
        "mod_json__JSONDecodeError",
        "mod_sqlite3__Error",
        "mod_sqlite3__DatabaseError",
        "mod_sqlite3__IntegrityError",
        "mod_sqlite3__OperationalError",
    }
)

EXC_PARENTS: dict[str, str | None] = {
    "BaseException": None,
    "KeyboardInterrupt": "BaseException",
    "SystemExit": "BaseException",
    "Exception": "BaseException",
    "ArithmeticError": "Exception",
    "OverflowError": "ArithmeticError",
    "ZeroDivisionError": "ArithmeticError",
    "LookupError": "Exception",
    "IndexError": "LookupError",
    "KeyError": "LookupError",
    "ValueError": "Exception",
    "UnicodeError": "ValueError",
    "UnicodeDecodeError": "UnicodeError",
    "UnicodeEncodeError": "UnicodeError",
    "EOFError": "Exception",
    "StopIteration": "Exception",
    "OSError": "Exception",
    "FileNotFoundError": "OSError",
    "FileExistsError": "OSError",
    "IsADirectoryError": "OSError",
    "NotADirectoryError": "OSError",
    "ConnectionError": "OSError",
    "BrokenPipeError": "ConnectionError",
    "ConnectionResetError": "ConnectionError",
    "PermissionError": "OSError",
    "TimeoutError": "OSError",
    "RuntimeError": "Exception",
    "RecursionError": "RuntimeError",
    "TypeError": "Exception",
    "AttributeError": "Exception",
    "NotImplementedError": "RuntimeError",
    "NameError": "Exception",
    "AssertionError": "Exception",
    "MemoryError": "Exception",
    "ImportError": "Exception",
    "ModuleNotFoundError": "ImportError",
    "mod_zlib__error": "Exception",
    "mod_zipfile__BadZipFile": "Exception",
    "mod_lzma__LZMAError": "Exception",
    "mod_tarfile__TarError": "Exception",
    "mod_struct__error": "Exception",
    "mod_json__JSONDecodeError": "ValueError",
    "mod_sqlite3__Error": "Exception",
    "mod_sqlite3__DatabaseError": "mod_sqlite3__Error",
    "mod_sqlite3__IntegrityError": "mod_sqlite3__DatabaseError",
    "mod_sqlite3__OperationalError": "mod_sqlite3__DatabaseError",
}


def is_exc_subtype(sub: str, sup: str) -> bool:
    cur: str | None = sub
    while cur is not None:
        if cur == sup:
            return True
        cur = EXC_PARENTS.get(cur)
    return False


def exc_lca(names: list[str]) -> str:
    if not names:
        return "BaseException"
    cur = names[0]
    for other in names[1:]:
        anc: set[str] = set()
        walk: str | None = cur
        while walk is not None:
            anc.add(walk)
            walk = EXC_PARENTS.get(walk)
        walk2: str | None = other
        found = "BaseException"
        while walk2 is not None:
            if walk2 in anc:
                found = walk2
                break
            walk2 = EXC_PARENTS.get(walk2)
        cur = found
    return cur


_LIST_NAMES: frozenset[str] = frozenset({"list", "List", "deque", "mod_collections__deque"})
_DICT_NAMES: frozenset[str] = frozenset({"dict", "Dict"})
_TUPLE_NAMES: frozenset[str] = frozenset({"tuple", "Tuple"})
_SET_NAMES: frozenset[str] = frozenset({"set", "Set", "frozenset", "FrozenSet"})


def format_type(ty: PyType) -> str:
    return ty.name


def is_int_like(ty: PyType) -> bool:
    return isinstance(ty, (IntType, BoolType))


def is_numeric(ty: PyType) -> bool:
    return isinstance(ty, (IntType, FloatType, BoolType))


def is_dict_key_type(ty: PyType) -> bool:
    if isinstance(ty, (StrType, BytesType, IntType, BoolType, ClassType)):
        return True
    if isinstance(ty, OptionalType):
        return is_dict_key_type(ty.element)
    if isinstance(ty, TupleType):
        return len(ty.elements) > 0 and all(is_dict_key_type(e) for e in ty.elements)
    if _ALLOW_ANY_ANNOTATIONS.get():
        if isinstance(ty, (AnyType, FloatType)):
            return True
        if isinstance(ty, ListType):
            return is_dict_key_type(ty.element)
    return False


def common_numeric_type(left: PyType, right: PyType) -> PyType | None:
    if not (is_numeric(left) and is_numeric(right)):
        return None
    return FLOAT if isinstance(left, FloatType) or isinstance(right, FloatType) else INT


def is_assignable(target: PyType, value: PyType) -> bool:
    if target == value:
        return True
    # bool is a subtype of int in Python.
    if isinstance(target, IntType) and isinstance(value, BoolType):
        return True
    # Allow widening int/bool -> float in float-annotated contexts.
    if isinstance(target, FloatType) and is_int_like(value):
        return True
    if isinstance(target, ListType) and isinstance(value, ListType):
        return target.element == value.element
    if isinstance(target, DictType) and isinstance(value, DictType):
        return target.key == value.key and target.value == value.value
    if isinstance(target, TupleType) and isinstance(value, TupleType):
        return len(target.elements) == len(value.elements) and all(
            is_assignable(t, v) for t, v in zip(target.elements, value.elements, strict=True)
        )
    if isinstance(target, SetType) and isinstance(value, SetType):
        return target.element == value.element
    if isinstance(target, ExcType) and isinstance(value, ExcType):
        return is_exc_subtype(value.exc_name, target.exc_name)
    if isinstance(target, OptionalType):
        if isinstance(value, NoneType):
            return True
        if isinstance(value, OptionalType):
            return is_assignable(target.element, value.element)
        return is_assignable(target.element, value)
    return False


def _parse_subscript_type(
    node: ast.Subscript,
    filename: str,
    class_names: frozenset[str] = frozenset(),
) -> PyType:
    if not isinstance(node.value, ast.Name):
        raise UnsupportedFeatureError(
            f"Unsupported generic type expression: {ast.dump(node.value)}",
            span=span_of(node),
            filename=filename,
        )
    container = node.value.id
    if container in _LIST_NAMES:
        if isinstance(node.slice, ast.Tuple):
            raise CompileTypeError(
                "list[...] expects exactly 1 type argument",
                span=span_of(node),
                filename=filename,
            )
        elem = parse_type_annotation(node.slice, filename, class_names=class_names)
        if isinstance(elem, NoneType):
            raise CompileTypeError(
                "list[None] is not supported",
                span=span_of(node),
                filename=filename,
            )
        return ListType(element=elem)
    if container in _DICT_NAMES:
        if not isinstance(node.slice, ast.Tuple) or len(node.slice.elts) != 2:
            raise CompileTypeError(
                "dict[K, V] expects exactly 2 type arguments",
                span=span_of(node),
                filename=filename,
            )
        key_ty = parse_type_annotation(node.slice.elts[0], filename, class_names=class_names)
        val_ty = parse_type_annotation(node.slice.elts[1], filename, class_names=class_names)
        if not is_dict_key_type(key_ty):
            raise UnsupportedFeatureError(
                f"Unsupported dict key type '{format_type(key_ty)}' "
                "(supported: str, bytes, int, bool, tuple, Optional, frozen dataclass)",
                span=span_of(node.slice.elts[0]),
                filename=filename,
            )
        if isinstance(val_ty, NoneType):
            raise CompileTypeError(
                "dict[K, None] is not supported",
                span=span_of(node.slice.elts[1]),
                filename=filename,
            )
        return DictType(key=key_ty, value=val_ty)
    if container in _SET_NAMES:
        if isinstance(node.slice, ast.Tuple):
            raise CompileTypeError(
                "set[...] expects exactly 1 type argument",
                span=span_of(node),
                filename=filename,
            )
        elem = parse_type_annotation(node.slice, filename, class_names=class_names)
        if not is_dict_key_type(elem):
            raise UnsupportedFeatureError(
                f"Unsupported set element type '{format_type(elem)}' "
                "(supported: str, bytes, int, bool, tuple, Optional, frozen dataclass)",
                span=span_of(node.slice),
                filename=filename,
            )
        return SetType(element=elem)
    if container in _TUPLE_NAMES:
        if isinstance(node.slice, ast.Tuple):
            if any(isinstance(e, ast.Constant) and e.value is Ellipsis for e in node.slice.elts):
                raise UnsupportedFeatureError(
                    "Variable-length tuple[T, ...] annotations are not supported",
                    span=span_of(node),
                    filename=filename,
                )
            elems = tuple(
                parse_type_annotation(e, filename, class_names=class_names)
                for e in node.slice.elts
            )
        else:
            elems = (parse_type_annotation(node.slice, filename, class_names=class_names),)
        if any(isinstance(e, NoneType) for e in elems):
            raise CompileTypeError(
                "Tuple elements cannot have type None",
                span=span_of(node),
                filename=filename,
            )
        return TupleType(elements=elems)
    if container == "Optional":
        if isinstance(node.slice, ast.Tuple):
            raise CompileTypeError(
                "Optional[...] expects exactly 1 type argument",
                span=span_of(node),
                filename=filename,
            )
        inner = parse_type_annotation(node.slice, filename, class_names=class_names)
        if isinstance(inner, NoneType):
            raise CompileTypeError(
                "Optional[None] is not supported",
                span=span_of(node),
                filename=filename,
            )
        return inner if isinstance(inner, OptionalType) else OptionalType(element=inner)
    if container == "Callable" and _ALLOW_ANY_ANNOTATIONS.get():
        return ANY
    if container == "Union":
        if not isinstance(node.slice, ast.Tuple) or len(node.slice.elts) < 2:
            raise UnsupportedFeatureError(
                f"Only 'Union[T, None]' optional unions are supported (got '{ast.unparse(node)}')",
                span=span_of(node),
                filename=filename,
            )
        if len(node.slice.elts) > 2:
            if _ALLOW_ANY_ANNOTATIONS.get():
                members = [
                    parse_type_annotation(e, filename, class_names=class_names)
                    for e in node.slice.elts
                ]
                has_none = any(isinstance(m, NoneType) for m in members)
                non_none = [m for m in members if not isinstance(m, NoneType)]
                if non_none and all(
                    isinstance(m, ClassType) and m.class_name in _TEMPORAL_CLASSES
                    for m in non_none
                ):
                    base_t: PyType = ClassType("mod_datetime___DateTimeBase")
                    return OptionalType(element=base_t) if has_none else base_t
                return OptionalType(element=ANY) if has_none else ANY
            raise UnsupportedFeatureError(
                f"Only 'Union[T, None]' optional unions are supported (got '{ast.unparse(node)}')",
                span=span_of(node),
                filename=filename,
            )
        left = parse_type_annotation(node.slice.elts[0], filename, class_names=class_names)
        right = parse_type_annotation(node.slice.elts[1], filename, class_names=class_names)
        if isinstance(right, NoneType) and not isinstance(left, NoneType):
            return left if isinstance(left, OptionalType) else OptionalType(element=left)
        if isinstance(left, NoneType) and not isinstance(right, NoneType):
            return right if isinstance(right, OptionalType) else OptionalType(element=right)
        if _ALLOW_ANY_ANNOTATIONS.get():
            return _compat_union_type(left, right)
        raise UnsupportedFeatureError(
            f"Only 'Union[T, None]' optional unions are supported (got '{ast.unparse(node)}')",
            span=span_of(node),
            filename=filename,
        )
    raise UnsupportedFeatureError(
        f"Unsupported generic type '{container}[...]'",
        span=span_of(node),
        filename=filename,
    )


def _parse_name_type(
    node: ast.Name,
    filename: str,
    class_names: frozenset[str] = frozenset(),
) -> PyType:
    found = _SIMPLE_TYPES.get(node.id)
    if found is not None:
        return found
    if node.id in EXC_TYPE_NAMES:
        return ExcType(exc_name=node.id)
    if node.id in ("Any", "Callable") and _ALLOW_ANY_ANNOTATIONS.get():
        return ANY
    if node.id in class_names:
        return ClassType(class_name=node.id)
    if node.id == "mod_array__array" and "mod_array__Array" in class_names:
        return ClassType(class_name="mod_array__Array")
    if node.id == "mod_numpy__NdArray" and "mod_numpy___core__NdArray" in class_names:
        return ClassType(class_name="mod_numpy___core__NdArray")
    raise UnsupportedFeatureError(
        f"Unsupported type annotation '{node.id}'",
        span=span_of(node),
        filename=filename,
    )


def _parse_const_type(
    node: ast.Constant,
    filename: str,
    class_names: frozenset[str] = frozenset(),
) -> PyType:
    if node.value is None:
        return NONE
    if isinstance(node.value, str):
        # Support forward/stringified annotations such as "int" or "list[str]".
        try:
            parsed = ast.parse(node.value, mode="eval").body
        except SyntaxError as exc:
            raise CompileTypeError(
                f"Invalid string type annotation '{node.value}': {exc.msg}",
                span=span_of(node),
                filename=filename,
            ) from exc
        return parse_type_annotation(parsed, filename, class_names=class_names)
    raise UnsupportedFeatureError(
        f"Unsupported constant type annotation: {node.value!r}",
        span=span_of(node),
        filename=filename,
    )


_TEMPORAL_CLASSES: frozenset[str] = frozenset(
    {
        "mod_datetime__date",
        "mod_datetime__time",
        "mod_datetime__datetime",
        "mod_datetime___DateTimeBase",
    }
)


def _compat_union_type(left: PyType, right: PyType) -> PyType:
    if (
        isinstance(left, ClassType)
        and isinstance(right, ClassType)
        and left.class_name in _TEMPORAL_CLASSES
        and right.class_name in _TEMPORAL_CLASSES
    ):
        return ClassType("mod_datetime___DateTimeBase")
    return ANY


def _parse_union_type(
    node: ast.BinOp,
    filename: str,
    class_names: frozenset[str] = frozenset(),
) -> PyType:
    if not isinstance(node.op, ast.BitOr):
        raise UnsupportedFeatureError(
            f"Unsupported type annotation syntax: {ast.unparse(node)}",
            span=span_of(node),
            filename=filename,
        )
    left = parse_type_annotation(node.left, filename, class_names=class_names)
    right = parse_type_annotation(node.right, filename, class_names=class_names)
    if isinstance(right, NoneType) and not isinstance(left, NoneType):
        return left if isinstance(left, OptionalType) else OptionalType(element=left)
    if isinstance(left, NoneType) and not isinstance(right, NoneType):
        return right if isinstance(right, OptionalType) else OptionalType(element=right)
    if _ALLOW_ANY_ANNOTATIONS.get():
        return _compat_union_type(left, right)
    raise UnsupportedFeatureError(
        f"Only 'T | None' optional unions are supported (got '{ast.unparse(node)}')",
        span=span_of(node),
        filename=filename,
    )


def parse_type_annotation(
    node: ast.expr,
    filename: str = "<input>",
    *,
    class_names: frozenset[str] = frozenset(),
) -> PyType:
    """Parse a Python AST type annotation node into a static PyType."""
    dispatch: dict[type[ast.expr], Callable[[ast.expr, str], PyType]] = {
        ast.Name: lambda n, f: (
            _parse_name_type(n, f, class_names) if isinstance(n, ast.Name) else NONE
        ),
        ast.Constant: lambda n, f: (
            _parse_const_type(n, f, class_names) if isinstance(n, ast.Constant) else NONE
        ),
        ast.Subscript: lambda n, f: (
            _parse_subscript_type(n, f, class_names) if isinstance(n, ast.Subscript) else NONE
        ),
        ast.BinOp: lambda n, f: (
            _parse_union_type(n, f, class_names) if isinstance(n, ast.BinOp) else NONE
        ),
    }
    handler = dispatch.get(type(node))
    if handler is None:
        raise UnsupportedFeatureError(
            f"Unsupported type annotation syntax: {ast.unparse(node)}",
            span=span_of(node),
            filename=filename,
        )
    return handler(node, filename)


@dataclass(frozen=True, slots=True)
class FuncSignature:
    """Resolved static function signature."""

    name: str
    params: tuple[tuple[str, PyType], ...]
    return_type: PyType
    span: SourceSpan
