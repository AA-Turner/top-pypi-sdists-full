"""AST parsing, subset validation, class extraction, and SDK import validation."""

from __future__ import annotations

import ast
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from pyfasmc.errors import CompileTypeError, FrontendError, SourceSpan, UnsupportedFeatureError
from pyfasmc.sdk_bindings import SDK_ALL_NAMES
from pyfasmc.types import (
    BoolType,
    BytesType,
    ClassType,
    DictType,
    FloatType,
    FuncSignature,
    IntType,
    ListType,
    NoneType,
    OptionalType,
    PyType,
    SetType,
    StrType,
    TupleType,
    allow_any_annotations,
    parse_type_annotation,
    span_of,
)

_ALLOWED_TYPING_IMPORTS: frozenset[str] = frozenset(
    {
        "List",
        "Dict",
        "Tuple",
        "Set",
        "FrozenSet",
        "Optional",
        "Union",
        "TextIO",
        "BinaryIO",
        "TYPE_CHECKING",
    }
)

_ALLOWED_BINOPS: tuple[type[ast.operator], ...] = (
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.FloorDiv,
    ast.Mod,
    ast.Pow,
    ast.MatMult,
    ast.BitAnd,
    ast.BitOr,
    ast.BitXor,
    ast.LShift,
    ast.RShift,
)

_ALLOWED_UNARYOPS: tuple[type[ast.unaryop], ...] = (
    ast.UAdd,
    ast.USub,
    ast.Not,
    ast.Invert,
)

_ALLOWED_CMPOPS: tuple[type[ast.cmpop], ...] = (
    ast.Eq,
    ast.NotEq,
    ast.Lt,
    ast.LtE,
    ast.Gt,
    ast.GtE,
    ast.In,
    ast.NotIn,
    ast.Is,
    ast.IsNot,
)


@dataclass(frozen=True, slots=True)
class ParsedClass:
    """Validated class with optional single inheritance and @dataclass synthesis."""

    name: str
    fields: dict[str, PyType]
    methods: dict[str, tuple[FuncSignature, ast.FunctionDef]]
    method_defaults: dict[str, dict[str, ast.expr]]
    span: SourceSpan
    base: str | None = None
    is_dataclass: bool = False
    field_defaults: dict[str, ast.expr] | None = None
    properties: frozenset[str] = frozenset()
    constants: dict[str, ast.expr] | None = None
    staticmethods: frozenset[str] = frozenset()
    classmethods: frozenset[str] = frozenset()
    is_frozen_dataclass: bool = False


@dataclass(frozen=True, slots=True)
class ParsedModule:
    """Validated AST module ready for static typing and IR lowering."""

    name: str
    filename: str
    source: str
    signatures: dict[str, FuncSignature]
    func_defaults: dict[str, dict[str, ast.expr]]
    functions: tuple[ast.FunctionDef, ...]
    classes: dict[str, ParsedClass]
    sdk_imports: dict[str, str]  # local_name -> canonical pyfasmc_sdk symbol
    entry_stmts: tuple[ast.stmt, ...]
    native_imports: dict[str, str] | None = None  # internal_name -> canonical native intrinsic
    dependencies: tuple[Path, ...] = ()
    compat: bool = False


def _validate_import_from(
    node: ast.ImportFrom,
    filename: str,
    sdk_imports: dict[str, str],
    dataclass_imports: set[str],
    field_imports: set[str],
    *,
    allow_any: bool = False,
) -> None:
    if node.level != 0:
        raise UnsupportedFeatureError(
            "Relative imports are not supported",
            span=span_of(node),
            filename=filename,
        )
    if node.module == "pyfasmc_sdk":
        for alias in node.names:
            if alias.name not in SDK_ALL_NAMES:
                raise UnsupportedFeatureError(
                    f"Import 'from pyfasmc_sdk import {alias.name}' is not supported",
                    span=span_of(node),
                    filename=filename,
                )
            sdk_imports[alias.asname or alias.name] = alias.name
        return
    if node.module == "dataclasses":
        for alias in node.names:
            if alias.name == "dataclass":
                dataclass_imports.add(alias.asname or alias.name)
            elif alias.name == "field":
                field_imports.add(alias.asname or alias.name)
            else:
                raise UnsupportedFeatureError(
                    f"Import 'from dataclasses import {alias.name}' is not supported",
                    span=span_of(node),
                    filename=filename,
                )
        return
    typing_allowed = _ALLOWED_TYPING_IMPORTS | (
        {"Any", "Callable"} if allow_any else frozenset()
    )
    allowed: frozenset[str] | None = (
        frozenset({"annotations"})
        if node.module == "__future__"
        else (typing_allowed if node.module == "typing" else None)
    )
    if allowed is None:
        raise UnsupportedFeatureError(
            f"Import from module '{node.module}' is not allowed "
            f"(whitelist: __future__, typing, dataclasses, pyfasmc_sdk)",
            span=span_of(node),
            filename=filename,
        )
    invalid = next((alias.name for alias in node.names if alias.name not in allowed), None)
    if invalid is not None:
        raise UnsupportedFeatureError(
            f"Import 'from {node.module} import {invalid}' is not supported",
            span=span_of(node),
            filename=filename,
        )


def _is_main_guard(stmt: ast.stmt) -> bool:
    if not isinstance(stmt, ast.If) or stmt.orelse:
        return False
    test = stmt.test
    return (
        isinstance(test, ast.Compare)
        and len(test.ops) == 1
        and len(test.comparators) == 1
        and isinstance(test.ops[0], ast.Eq)
        and isinstance(test.left, ast.Name)
        and test.left.id == "__name__"
        and isinstance(test.comparators[0], ast.Constant)
        and test.comparators[0].value == "__main__"
    )


def _is_const_default(node: ast.expr) -> bool:
    if isinstance(node, ast.Constant):
        return node.value is None or isinstance(node.value, (bool, int, float, str))
    return (
        isinstance(node, ast.UnaryOp)
        and isinstance(node.op, (ast.USub, ast.UAdd))
        and isinstance(node.operand, ast.Constant)
        and isinstance(node.operand.value, (int, float))
        and not isinstance(node.operand.value, bool)
    )


def _is_class_const(node: ast.expr) -> bool:
    if isinstance(node, ast.Constant):
        return node.value is None or isinstance(node.value, (bool, int, float, str, bytes))
    if isinstance(node, ast.Tuple):
        return all(_is_class_const(e) for e in node.elts)
    if isinstance(node, ast.Dict):
        return all(
            k is not None
            and (_is_class_const(k) or isinstance(k, ast.Name))
            and _is_class_const(v)
            for k, v in zip(node.keys, node.values, strict=True)
        )
    return _is_const_default(node)


def _is_class_const_table(node: ast.expr) -> bool:
    """Allow constant dicts/tuples/lists as non-dataclass class lookup tables."""
    if _is_class_const(node):
        return True
    if isinstance(node, (ast.Tuple, ast.List)):
        return all(_is_class_const_table(e) for e in node.elts)
    if isinstance(node, ast.Dict):
        return all(
            k is not None
            and (_is_class_const(k) or isinstance(k, ast.Name))
            and _is_class_const_table(v)
            for k, v in zip(node.keys, node.values, strict=True)
        )
    return False


def _is_param_default(node: ast.expr) -> bool:
    return _is_class_const(node) or isinstance(node, ast.Name)


def _is_lru_cache_decorator(dec: ast.expr) -> bool:
    if isinstance(dec, ast.Name) and dec.id in ("lru_cache", "mod_functools__lru_cache"):
        return True
    return (
        isinstance(dec, ast.Call)
        and isinstance(dec.func, ast.Name)
        and dec.func.id in ("lru_cache", "mod_functools__lru_cache")
        and len(dec.args) <= 1
        and all(kw.arg in ("maxsize", "typed") for kw in dec.keywords)
    )


def _extract_dataclass_field_default(
    expr: ast.expr,
    field_imports: set[str],
    filename: str,
    class_names: frozenset[str],
) -> ast.expr | None:
    if not (
        isinstance(expr, ast.Call)
        and isinstance(expr.func, ast.Name)
        and expr.func.id in field_imports
    ):
        return None
    if expr.args:
        raise UnsupportedFeatureError(
            "dataclasses.field() only supports keyword arguments (default / default_factory)",
            span=span_of(expr),
            filename=filename,
        )
    has_default = False
    has_factory = False
    result: ast.expr | None = None
    for kw in expr.keywords:
        if kw.arg == "default":
            if has_default or has_factory:
                raise CompileTypeError(
                    "dataclasses.field() cannot specify both default and default_factory",
                    span=span_of(kw),
                    filename=filename,
                )
            if not _is_const_default(kw.value):
                raise UnsupportedFeatureError(
                    "dataclasses.field(default=...) requires a constant literal",
                    span=span_of(kw.value),
                    filename=filename,
                )
            has_default = True
            result = kw.value
        elif kw.arg == "default_factory":
            if has_default or has_factory:
                raise CompileTypeError(
                    "dataclasses.field() cannot specify both default and default_factory",
                    span=span_of(kw),
                    filename=filename,
                )
            has_factory = True
            fac = kw.value
            if isinstance(fac, ast.Name) and fac.id == "list":
                result = ast.copy_location(ast.List(elts=[], ctx=ast.Load()), fac)
            elif isinstance(fac, ast.Name) and fac.id == "dict":
                result = ast.copy_location(ast.Dict(keys=[], values=[]), fac)
            elif isinstance(fac, ast.Name) and fac.id == "set":
                result = ast.copy_location(
                    ast.Call(func=ast.Name(id="set", ctx=ast.Load()), args=[], keywords=[]),
                    fac,
                )
            elif isinstance(fac, ast.Name) and fac.id == "tuple":
                result = ast.copy_location(ast.Tuple(elts=[], ctx=ast.Load()), fac)
            elif isinstance(fac, ast.Name) and fac.id in class_names:
                result = ast.copy_location(
                    ast.Call(func=ast.Name(id=fac.id, ctx=ast.Load()), args=[], keywords=[]),
                    fac,
                )
            elif (
                isinstance(fac, ast.Lambda)
                and not fac.args.args
                and not fac.args.posonlyargs
                and not fac.args.kwonlyargs
                and fac.args.vararg is None
                and fac.args.kwarg is None
            ):
                _validate_expr(fac.body, filename, class_names)
                result = fac.body
            else:
                raise UnsupportedFeatureError(
                    f"Unsupported dataclasses.field(default_factory={ast.unparse(fac)}) "
                    "(supported: list, dict, set, tuple, class, lambda: expr)",
                    span=span_of(fac),
                    filename=filename,
                )
        elif kw.arg in ("repr", "compare", "init", "hash", "kw_only"):
            continue
        else:
            raise UnsupportedFeatureError(
                f"Unsupported dataclasses.field() keyword '{kw.arg}'",
                span=span_of(kw),
                filename=filename,
            )
    if result is None:
        raise UnsupportedFeatureError(
            "dataclasses.field() requires default= or default_factory=",
            span=span_of(expr),
            filename=filename,
        )
    return result


def _extract_signature(
    node: ast.FunctionDef,
    filename: str,
    class_names: frozenset[str],
    *,
    owner_class: str | None = None,
    allow_property: bool = False,
    is_static: bool = False,
    is_classmethod: bool = False,
) -> tuple[FuncSignature, dict[str, ast.expr]]:
    allowed_dec = (
        allow_property
        and owner_class is not None
        and len(node.decorator_list) == 1
        and isinstance(node.decorator_list[0], ast.Name)
        and node.decorator_list[0].id in ("property", "staticmethod", "classmethod")
    ) or (
        owner_class is None
        and len(node.decorator_list) == 1
        and _is_lru_cache_decorator(node.decorator_list[0])
    )
    if node.decorator_list and not allowed_dec:
        raise UnsupportedFeatureError(
            "Function decorators are not supported",
            span=span_of(node.decorator_list[0]),
            filename=filename,
        )
    args = node.args
    if args.posonlyargs or args.kwonlyargs or args.vararg or args.kwarg:
        raise UnsupportedFeatureError(
            "Only standard positional/keyword parameters are supported (no *args/**kwargs)",
            span=span_of(node),
            filename=filename,
        )
    params: list[tuple[str, PyType]] = []
    for idx, arg in enumerate(args.args):
        if owner_class is not None and idx == 0 and not is_static:
            expected_first = "cls" if is_classmethod else "self"
            if arg.arg != expected_first:
                raise CompileTypeError(
                    f"Method '{owner_class}.{node.name}' must take '{expected_first}' "
                    "as first parameter",
                    span=span_of(arg),
                    filename=filename,
                )
            self_ty = (
                ClassType(owner_class)
                if arg.annotation is None
                else parse_type_annotation(arg.annotation, filename, class_names=class_names)
            )
            if not is_classmethod:
                params.append((arg.arg, self_ty))
            continue
        if arg.annotation is None:
            raise CompileTypeError(
                f"Parameter '{arg.arg}' of function '{node.name}' requires a type annotation",
                span=span_of(arg),
                filename=filename,
            )
        params.append(
            (arg.arg, parse_type_annotation(arg.annotation, filename, class_names=class_names))
        )
    if owner_class is not None and not is_static and not is_classmethod and not params:
        raise CompileTypeError(
            f"Method '{owner_class}.{node.name}' must take 'self' as first parameter",
            span=span_of(node),
            filename=filename,
        )
    defaults: dict[str, ast.expr] = {}
    if args.defaults:
        skip_first = 1 if (owner_class is not None and is_classmethod) else 0
        eff_args = args.args[skip_first:]
        offset = len(eff_args) - len(args.defaults)
        for idx, dnode in enumerate(args.defaults):
            if not _is_param_default(dnode):
                raise UnsupportedFeatureError(
                    "Only constant literal default parameter values are supported",
                    span=span_of(dnode),
                    filename=filename,
                )
            defaults[params[offset + idx][0]] = dnode
    if node.returns is None:
        raise CompileTypeError(
            f"Function '{node.name}' requires a return type annotation",
            span=span_of(node),
            filename=filename,
        )
    sig = FuncSignature(
        name=node.name,
        params=tuple(params),
        return_type=parse_type_annotation(node.returns, filename, class_names=class_names),
        span=span_of(node),
    )
    return sig, defaults


def _check_constant(node: ast.expr, filename: str, _cn: frozenset[str]) -> None:
    assert isinstance(node, ast.Constant)
    if not (node.value is None or isinstance(node.value, (bool, int, float, str, bytes))):
        raise UnsupportedFeatureError(
            f"Unsupported literal type: {type(node.value).__name__}",
            span=span_of(node),
            filename=filename,
        )


def _check_binop(node: ast.expr, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.BinOp)
    if not isinstance(node.op, _ALLOWED_BINOPS):
        raise UnsupportedFeatureError(
            f"Unsupported binary operator: {type(node.op).__name__}",
            span=span_of(node),
            filename=filename,
        )
    _validate_expr(node.left, filename, cn)
    _validate_expr(node.right, filename, cn)


def _check_unaryop(node: ast.expr, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.UnaryOp)
    if not isinstance(node.op, _ALLOWED_UNARYOPS):
        raise UnsupportedFeatureError(
            f"Unsupported unary operator: {type(node.op).__name__}",
            span=span_of(node),
            filename=filename,
        )
    _validate_expr(node.operand, filename, cn)


def _check_boolop(node: ast.expr, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.BoolOp)
    for value in node.values:
        _validate_expr(value, filename, cn)


def _check_compare(node: ast.expr, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.Compare)
    bad = next((op for op in node.ops if not isinstance(op, _ALLOWED_CMPOPS)), None)
    if bad is not None:
        raise UnsupportedFeatureError(
            f"Unsupported comparison operator: {type(bad).__name__}",
            span=span_of(node),
            filename=filename,
        )
    _validate_expr(node.left, filename, cn)
    for comp in node.comparators:
        _validate_expr(comp, filename, cn)


def _check_ifexp(node: ast.expr, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.IfExp)
    _validate_expr(node.test, filename, cn)
    _validate_expr(node.body, filename, cn)
    _validate_expr(node.orelse, filename, cn)


def _check_call(node: ast.expr, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.Call)
    _validate_expr(node.func, filename, cn)
    allow_genexp = (
        isinstance(node.func, ast.Name)
        and (
            (
                node.func.id in ("any", "all", "list", "set", "frozenset", "sorted")
                and len(node.args) == 1
            )
            or (
                node.func.id
                in ("sum", "tuple", "next", "min", "max", "mod_collections__deque")
                and len(node.args) in (1, 2)
            )
            or (node.func.id == "mod_array__array" and len(node.args) == 2)
        )
    ) or (isinstance(node.func, ast.Attribute) and node.func.attr == "join" and len(node.args) == 1)
    allow_key_lambda = (
        (isinstance(node.func, ast.Name) and node.func.id in ("min", "max", "sorted"))
        or (isinstance(node.func, ast.Attribute) and node.func.attr == "sort")
    )
    for idx, arg in enumerate(node.args):
        if isinstance(arg, ast.Starred):
            _validate_expr(arg.value, filename, cn)
            continue
        genexp_idx = (
            1
            if isinstance(node.func, ast.Name) and node.func.id == "mod_array__array"
            else 0
        )
        if allow_genexp and idx == genexp_idx and isinstance(arg, ast.GeneratorExp):
            _check_comp(arg, filename, cn)
        else:
            _validate_expr(arg, filename, cn)
    for kw in node.keywords:
        if kw.arg is None:
            raise UnsupportedFeatureError(
                "Double-starred keyword arguments (**kwargs) are not supported",
                span=span_of(kw),
                filename=filename,
            )
        if allow_key_lambda and kw.arg == "key" and isinstance(kw.value, ast.Lambda):
            if (
                len(kw.value.args.args) != 1
                or kw.value.args.posonlyargs
                or kw.value.args.kwonlyargs
                or kw.value.args.vararg
                or kw.value.args.kwarg
                or kw.value.args.defaults
            ):
                raise UnsupportedFeatureError(
                    "key=lambda must take exactly 1 positional parameter",
                    span=span_of(kw.value),
                    filename=filename,
                )
            _validate_expr(kw.value.body, filename, cn)
        else:
            _validate_expr(kw.value, filename, cn)


def _check_list(node: ast.expr, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.List)
    for elt in node.elts:
        _validate_expr(elt, filename, cn)


def _check_dict(node: ast.expr, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.Dict)
    for key, value in zip(node.keys, node.values, strict=True):
        if key is None:
            raise UnsupportedFeatureError(
                "Dict unpacking ({**d}) is not supported",
                span=span_of(node),
                filename=filename,
            )
        _validate_expr(key, filename, cn)
        _validate_expr(value, filename, cn)


def _check_tuple(node: ast.expr, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.Tuple)
    for elt in node.elts:
        if isinstance(elt, ast.Starred):
            _validate_expr(elt.value, filename, cn)
        else:
            _validate_expr(elt, filename, cn)


def _check_set(node: ast.expr, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.Set)
    for elt in node.elts:
        if isinstance(elt, ast.Starred):
            raise UnsupportedFeatureError(
                "Starred set elements are not supported",
                span=span_of(elt),
                filename=filename,
            )
        _validate_expr(elt, filename, cn)


def _check_subscript(node: ast.expr, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.Subscript)
    _validate_expr(node.value, filename, cn)
    if isinstance(node.slice, ast.Slice):
        if node.slice.lower is not None:
            _validate_expr(node.slice.lower, filename, cn)
        if node.slice.upper is not None:
            _validate_expr(node.slice.upper, filename, cn)
        if node.slice.step is not None:
            _validate_expr(node.slice.step, filename, cn)
        return
    _validate_expr(node.slice, filename, cn)


def _check_joined_str(node: ast.expr, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.JoinedStr)
    for part in node.values:
        if isinstance(part, ast.FormattedValue):
            if part.conversion not in (-1, ord("s")):
                raise UnsupportedFeatureError(
                    "Only default/!s f-string conversions are supported",
                    span=span_of(part),
                    filename=filename,
                )
            if part.format_spec is not None:
                is_static_spec = isinstance(part.format_spec, ast.JoinedStr) and all(
                    isinstance(sp, ast.Constant) and isinstance(sp.value, str)
                    for sp in part.format_spec.values
                )
                is_dyn_float_prec = (
                    isinstance(part.format_spec, ast.JoinedStr)
                    and len(part.format_spec.values) == 3
                    and isinstance(part.format_spec.values[0], ast.Constant)
                    and part.format_spec.values[0].value in (".", ",.")
                    and isinstance(part.format_spec.values[1], ast.FormattedValue)
                    and part.format_spec.values[1].conversion == -1
                    and part.format_spec.values[1].format_spec is None
                    and isinstance(part.format_spec.values[2], ast.Constant)
                    and part.format_spec.values[2].value == "f"
                )
                if not is_static_spec and not is_dyn_float_prec:
                    raise UnsupportedFeatureError(
                        "Only static constant f-string format specifications are supported",
                        span=span_of(part.format_spec),
                        filename=filename,
                    )
                if is_dyn_float_prec:
                    assert isinstance(part.format_spec, ast.JoinedStr)
                    dyn_fv = part.format_spec.values[1]
                    assert isinstance(dyn_fv, ast.FormattedValue)
                    _validate_expr(dyn_fv.value, filename, cn)
            _validate_expr(part.value, filename, cn)
        elif isinstance(part, ast.Constant) and isinstance(part.value, str):
            continue
        else:
            raise UnsupportedFeatureError(
                f"Unsupported f-string element: {type(part).__name__}",
                span=span_of(part),
                filename=filename,
            )


def _check_comp(node: ast.expr, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp))
    for gen in node.generators:
        if gen.is_async:
            raise UnsupportedFeatureError(
                "Async comprehensions are not supported",
                span=span_of(node),
                filename=filename,
            )
        if not (
            isinstance(gen.target, ast.Name)
            or (
                isinstance(gen.target, ast.Tuple)
                and len(gen.target.elts) >= 1
                and all(isinstance(e, ast.Name) for e in gen.target.elts)
            )
        ):
            raise UnsupportedFeatureError(
                "Comprehension target must be a variable name or tuple of names",
                span=span_of(gen.target),
                filename=filename,
            )
        _validate_expr(gen.iter, filename, cn)
        for cond in gen.ifs:
            _validate_expr(cond, filename, cn)
    if isinstance(node, ast.DictComp):
        _validate_expr(node.key, filename, cn)
        _validate_expr(node.value, filename, cn)
    else:
        _validate_expr(node.elt, filename, cn)


def _check_attribute(node: ast.expr, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.Attribute)
    _validate_expr(node.value, filename, cn)


_EXPR_VALIDATORS: dict[type[ast.expr], Callable[[ast.expr, str, frozenset[str]], None]] = {
    ast.Constant: _check_constant,
    ast.Name: lambda _n, _f, _c: None,
    ast.BinOp: _check_binop,
    ast.UnaryOp: _check_unaryop,
    ast.BoolOp: _check_boolop,
    ast.Compare: _check_compare,
    ast.IfExp: _check_ifexp,
    ast.Call: _check_call,
    ast.List: _check_list,
    ast.ListComp: _check_comp,
    ast.SetComp: _check_comp,
    ast.DictComp: _check_comp,
    ast.Tuple: _check_tuple,
    ast.Set: _check_set,
    ast.Dict: _check_dict,
    ast.Subscript: _check_subscript,
    ast.Attribute: _check_attribute,
    ast.JoinedStr: _check_joined_str,
}


def _validate_expr(node: ast.expr, filename: str, class_names: frozenset[str]) -> None:
    validator = _EXPR_VALIDATORS.get(type(node))
    if validator is None:
        raise UnsupportedFeatureError(
            f"Unsupported expression construct: {type(node).__name__}",
            span=span_of(node),
            filename=filename,
        )
    validator(node, filename, class_names)


def _validate_target(target: ast.expr, filename: str, class_names: frozenset[str]) -> None:
    if isinstance(target, ast.Name):
        return
    if isinstance(target, ast.Tuple):
        if not target.elts:
            raise UnsupportedFeatureError(
                "Empty tuple unpacking target is not supported",
                span=span_of(target),
                filename=filename,
            )
        for elt in target.elts:
            if isinstance(elt, ast.Name):
                continue
            if isinstance(elt, ast.Attribute):
                _validate_expr(elt.value, filename, class_names)
                continue
            raise UnsupportedFeatureError(
                "Tuple unpacking targets must be variable names or object attributes",
                span=span_of(elt),
                filename=filename,
            )
        return
    if isinstance(target, ast.Subscript):
        _check_subscript(target, filename, class_names)
        return
    if isinstance(target, ast.Attribute):
        _check_attribute(target, filename, class_names)
        return
    raise UnsupportedFeatureError(
        f"Unsupported assignment target: {type(target).__name__}",
        span=span_of(target),
        filename=filename,
    )


def _check_return(node: ast.stmt, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.Return)
    if node.value is not None:
        _validate_expr(node.value, filename, cn)


def _check_assign(node: ast.stmt, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.Assign)
    if len(node.targets) != 1:
        raise UnsupportedFeatureError(
            "Chained assignment (a = b = ...) is not supported",
            span=span_of(node),
            filename=filename,
        )
    _validate_target(node.targets[0], filename, cn)
    _validate_expr(node.value, filename, cn)


def _check_ann_assign(node: ast.stmt, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.AnnAssign)
    if node.value is None:
        raise UnsupportedFeatureError(
            "Variable annotations without initial value are not supported",
            span=span_of(node),
            filename=filename,
        )
    if isinstance(node.target, ast.Attribute) and (
        isinstance(node.target.value, ast.Name) and node.target.value.id == "self"
    ):
        parse_type_annotation(node.annotation, filename, class_names=cn)
        _validate_expr(node.value, filename, cn)
        return
    if not isinstance(node.target, ast.Name):
        raise UnsupportedFeatureError(
            "Annotated assignment only supports simple variable names or self.<field>",
            span=span_of(node.target),
            filename=filename,
        )
    parse_type_annotation(node.annotation, filename, class_names=cn)
    _validate_expr(node.value, filename, cn)


def _check_aug_assign(node: ast.stmt, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.AugAssign)
    if isinstance(node.target, ast.Subscript) and isinstance(node.target.slice, ast.Slice):
        raise UnsupportedFeatureError(
            "Augmented slice assignment is not supported",
            span=span_of(node.target.slice),
            filename=filename,
        )
    _validate_target(node.target, filename, cn)
    if not isinstance(node.op, _ALLOWED_BINOPS):
        raise UnsupportedFeatureError(
            f"Unsupported augmented operator: {type(node.op).__name__}",
            span=span_of(node),
            filename=filename,
        )
    _validate_expr(node.value, filename, cn)


def _check_if(node: ast.stmt, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.If)
    _validate_expr(node.test, filename, cn)
    for stmt in node.body:
        _validate_stmt(stmt, filename, cn)
    for stmt in node.orelse:
        _validate_stmt(stmt, filename, cn)


def _check_while(node: ast.stmt, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.While)
    _validate_expr(node.test, filename, cn)
    for stmt in node.body:
        _validate_stmt(stmt, filename, cn)
    for stmt in node.orelse:
        _validate_stmt(stmt, filename, cn)


def _check_for_target(target: ast.expr, filename: str) -> None:
    if isinstance(target, ast.Name):
        return
    if isinstance(target, ast.Tuple) and target.elts:
        for elt in target.elts:
            _check_for_target(elt, filename)
        return
    raise UnsupportedFeatureError(
        "for-loop target must be a variable name or tuple of variable names",
        span=span_of(target),
        filename=filename,
    )


def _check_for(node: ast.stmt, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.For)
    _check_for_target(node.target, filename)
    _validate_expr(node.iter, filename, cn)
    for stmt in node.body:
        _validate_stmt(stmt, filename, cn)
    for stmt in node.orelse:
        _validate_stmt(stmt, filename, cn)


_SUPPORTED_EXC_NAMES: frozenset[str] = frozenset(
    {
        "BaseException",
        "Exception",
        "OverflowError",
        "ZeroDivisionError",
        "ArithmeticError",
        "IndexError",
        "KeyError",
        "LookupError",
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
        "NameError",
        "AssertionError",
        "MemoryError",
        "NotImplementedError",
        "ImportError",
        "ModuleNotFoundError",
        "mod_subprocess__TimeoutExpired",
        "mod_queue__Full",
        "mod_queue__Empty",
        "mod_socket__timeout",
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


def _check_try(node: ast.stmt, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.Try)
    for stmt in node.body:
        _validate_stmt(stmt, filename, cn)
    for handler in node.handlers:
        if handler.type is not None:
            if isinstance(handler.type, ast.Name):
                if handler.type.id not in _SUPPORTED_EXC_NAMES:
                    raise UnsupportedFeatureError(
                        f"Unsupported exception type '{handler.type.id}'",
                        span=span_of(handler.type),
                        filename=filename,
                    )
            elif isinstance(handler.type, ast.Tuple):
                for elt in handler.type.elts:
                    if not isinstance(elt, ast.Name) or elt.id not in _SUPPORTED_EXC_NAMES:
                        raise UnsupportedFeatureError(
                            "Unsupported exception type in except tuple",
                            span=span_of(elt),
                            filename=filename,
                        )
            else:
                raise UnsupportedFeatureError(
                    "Unsupported except type expression",
                    span=span_of(handler.type),
                    filename=filename,
                )
        for stmt in handler.body:
            _validate_stmt(stmt, filename, cn)
    for stmt in node.orelse:
        _validate_stmt(stmt, filename, cn)
    for stmt in node.finalbody:
        _validate_stmt(stmt, filename, cn)


def _check_raise(node: ast.stmt, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.Raise)
    if node.cause is not None and not (
        (isinstance(node.cause, ast.Constant) and node.cause.value is None)
        or (isinstance(node.cause, ast.Name) and node.cause.id in _SUPPORTED_EXC_NAMES)
    ):
        _validate_expr(node.cause, filename, cn)
    if node.exc is None:
        return
    if isinstance(node.exc, ast.Name):
        return
    if (
        isinstance(node.exc, ast.Call)
        and isinstance(node.exc.func, ast.Name)
        and node.exc.func.id in _SUPPORTED_EXC_NAMES
    ):
        if len(node.exc.args) > 3:
            raise UnsupportedFeatureError(
                "Exception constructor supports at most 3 positional arguments",
                span=span_of(node.exc),
                filename=filename,
            )
        for kw in node.exc.keywords:
            if kw.arg != "name" or node.exc.func.id not in (
                "ImportError",
                "ModuleNotFoundError",
                "AttributeError",
            ):
                raise UnsupportedFeatureError(
                    f"Unsupported keyword argument '{kw.arg}' on {node.exc.func.id}()",
                    span=span_of(kw),
                    filename=filename,
                )
            _validate_expr(kw.value, filename, cn)
        for a in node.exc.args:
            _validate_expr(a, filename, cn)
        return
    _validate_expr(node.exc, filename, cn)


def _check_with(node: ast.stmt, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.With)
    for item in node.items:
        _validate_expr(item.context_expr, filename, cn)
        if item.optional_vars is not None and not isinstance(item.optional_vars, ast.Name):
            raise UnsupportedFeatureError(
                "'with ... as name:' target must be a simple variable name",
                span=span_of(item.optional_vars),
                filename=filename,
            )
    for stmt in node.body:
        _validate_stmt(stmt, filename, cn)


def _check_expr_stmt(node: ast.stmt, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.Expr)
    _validate_expr(node.value, filename, cn)


def _check_global(node: ast.stmt, _filename: str, _cn: frozenset[str]) -> None:
    assert isinstance(node, ast.Global)


def _check_assert(node: ast.stmt, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.Assert)
    _validate_expr(node.test, filename, cn)
    if node.msg is not None:
        _validate_expr(node.msg, filename, cn)


def _check_delete(node: ast.stmt, filename: str, cn: frozenset[str]) -> None:
    assert isinstance(node, ast.Delete)
    for tgt in node.targets:
        if not isinstance(tgt, ast.Subscript):
            raise UnsupportedFeatureError(
                "del only supports list/dict subscript deletion",
                span=span_of(tgt),
                filename=filename,
            )
        _validate_expr(tgt.value, filename, cn)
        if isinstance(tgt.slice, ast.Slice):
            if tgt.slice.lower is not None:
                _validate_expr(tgt.slice.lower, filename, cn)
            if tgt.slice.upper is not None:
                _validate_expr(tgt.slice.upper, filename, cn)
            if tgt.slice.step is not None:
                _validate_expr(tgt.slice.step, filename, cn)
        else:
            _validate_expr(tgt.slice, filename, cn)


_STMT_VALIDATORS: dict[type[ast.stmt], Callable[[ast.stmt, str, frozenset[str]], None]] = {
    ast.Return: _check_return,
    ast.Assign: _check_assign,
    ast.AnnAssign: _check_ann_assign,
    ast.AugAssign: _check_aug_assign,
    ast.Delete: _check_delete,
    ast.If: _check_if,
    ast.While: _check_while,
    ast.For: _check_for,
    ast.Try: _check_try,
    ast.Raise: _check_raise,
    ast.With: _check_with,
    ast.Global: _check_global,
    ast.Assert: _check_assert,
    ast.Break: lambda _n, _f, _c: None,
    ast.Continue: lambda _n, _f, _c: None,
    ast.Pass: lambda _n, _f, _c: None,
    ast.Expr: _check_expr_stmt,
}


def _validate_stmt(stmt: ast.stmt, filename: str, class_names: frozenset[str]) -> None:
    if isinstance(stmt, ast.FunctionDef):
        # Allow nested functions (lambda-lifted with read-only lexical captures).
        _extract_signature(stmt, filename, class_names)
        for body_stmt in stmt.body:
            _validate_stmt(body_stmt, filename, class_names)
        return
    if isinstance(stmt, ast.ClassDef):
        raise UnsupportedFeatureError(
            "Nested classes are not supported",
            span=span_of(stmt),
            filename=filename,
        )
    if isinstance(stmt, (ast.Import, ast.ImportFrom)):
        raise UnsupportedFeatureError(
            "Imports inside functions are not supported",
            span=span_of(stmt),
            filename=filename,
        )
    validator = _STMT_VALIDATORS.get(type(stmt))
    if validator is None:
        raise UnsupportedFeatureError(
            f"Unsupported statement construct: {type(stmt).__name__}",
            span=span_of(stmt),
            filename=filename,
        )
    validator(stmt, filename, class_names)


def _parse_class(
    node: ast.ClassDef,
    filename: str,
    class_names: frozenset[str],
    dataclass_imports: set[str],
    field_imports: set[str] | None = None,
) -> ParsedClass:
    is_dc = False
    is_frozen_dc = False
    if node.decorator_list:
        dec = node.decorator_list[0]
        if len(node.decorator_list) == 1 and isinstance(dec, ast.Name) and dec.id in (
            dataclass_imports
        ):
            is_dc = True
        elif (
            len(node.decorator_list) == 1
            and isinstance(dec, ast.Call)
            and isinstance(dec.func, ast.Name)
            and dec.func.id in dataclass_imports
            and not dec.args
            and all(kw.arg in ("frozen", "slots") for kw in dec.keywords)
            and all(
                isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, bool)
                for kw in dec.keywords
            )
        ):
            is_dc = True
            for kw in dec.keywords:
                if kw.arg == "frozen" and isinstance(kw.value, ast.Constant) and kw.value.value:
                    is_frozen_dc = True
        else:
            raise UnsupportedFeatureError(
                "Class decorators are not supported (only @dataclass)",
                span=span_of(node.decorator_list[0]),
                filename=filename,
            )
    if node.keywords or len(node.bases) > 1:
        raise UnsupportedFeatureError(
            "Multiple inheritance and class keywords are not supported",
            span=span_of(node),
            filename=filename,
        )
    base_name: str | None = None
    if len(node.bases) == 1:
        base_node = node.bases[0]
        if (
            node.name in _SUPPORTED_EXC_NAMES
            and isinstance(base_node, ast.Name)
            and base_node.id in {"BaseException", "Exception", "ValueError"}
        ):
            base_name = None
        elif not isinstance(base_node, ast.Name) or base_node.id not in class_names:
            raise UnsupportedFeatureError(
                f"Class inheritance requires a known local base class "
                f"(got '{ast.unparse(base_node)}')",
                span=span_of(base_node),
                filename=filename,
            )
        elif base_node.id == node.name:
            raise FrontendError(
                f"Class '{node.name}' cannot inherit from itself",
                span=span_of(base_node),
                filename=filename,
            )
        else:
            base_name = base_node.id

    fields: dict[str, PyType] = {}
    field_defaults: dict[str, ast.expr] = {}
    class_constants: dict[str, ast.expr] = {}
    methods: dict[str, tuple[FuncSignature, ast.FunctionDef]] = {}
    method_defaults: dict[str, dict[str, ast.expr]] = {}
    properties: set[str] = set()
    staticmethods: set[str] = set()
    classmethods: set[str] = set()
    for stmt in node.body:
        if isinstance(stmt, ast.Pass):
            continue
        if (
            isinstance(stmt, ast.Expr)
            and isinstance(stmt.value, ast.Constant)
            and isinstance(stmt.value.value, str)
        ):
            continue  # Class docstring.
        if (
            isinstance(stmt, ast.Assign)
            and len(stmt.targets) == 1
            and isinstance(stmt.targets[0], ast.Name)
            and stmt.targets[0].id == "__slots__"
            and isinstance(stmt.value, (ast.Tuple, ast.List))
            and all(
                isinstance(e, ast.Constant) and isinstance(e.value, str) for e in stmt.value.elts
            )
        ):
            continue  # Fixed struct layout already provides slot-only storage.
        if (
            isinstance(stmt, ast.Assign)
            and len(stmt.targets) == 1
            and isinstance(stmt.targets[0], ast.Name)
        ):
            if not (
                _is_class_const(stmt.value)
                or (
                    not is_dc
                    and isinstance(stmt.value, ast.Dict)
                    and _is_class_const_table(stmt.value)
                )
            ):
                raise UnsupportedFeatureError(
                    f"Class constant '{node.name}.{stmt.targets[0].id}' must be an immutable "
                    "literal or constant tuple",
                    span=span_of(stmt.value),
                    filename=filename,
                )
            class_constants[stmt.targets[0].id] = stmt.value
            continue
        if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
            if stmt.value is not None:
                if (
                    not is_dc
                    and isinstance(stmt.value, ast.Dict)
                    and _is_class_const_table(stmt.value)
                ):
                    class_constants[stmt.target.id] = stmt.value
                    continue
                if not is_dc:
                    raise UnsupportedFeatureError(
                        "Class field default values are not supported; assign in __init__",
                        span=span_of(stmt),
                        filename=filename,
                    )
                fac_default = (
                    _extract_dataclass_field_default(
                        stmt.value, field_imports, filename, class_names
                    )
                    if field_imports
                    else None
                )
                if fac_default is not None:
                    field_defaults[stmt.target.id] = fac_default
                elif _is_param_default(stmt.value):
                    field_defaults[stmt.target.id] = stmt.value
                else:
                    raise UnsupportedFeatureError(
                        "@dataclass field defaults must be constant literals",
                        span=span_of(stmt.value),
                        filename=filename,
                    )
            fty = parse_type_annotation(stmt.annotation, filename, class_names=class_names)
            if isinstance(fty, NoneType):
                raise CompileTypeError(
                    f"Field '{node.name}.{stmt.target.id}' cannot have type None",
                    span=span_of(stmt),
                    filename=filename,
                )
            fields[stmt.target.id] = fty
        elif isinstance(stmt, ast.FunctionDef):
            if stmt.name in methods:
                raise FrontendError(
                    f"Duplicate method '{node.name}.{stmt.name}'",
                    span=span_of(stmt),
                    filename=filename,
                )
            dec_id = (
                stmt.decorator_list[0].id
                if len(stmt.decorator_list) == 1 and isinstance(stmt.decorator_list[0], ast.Name)
                else None
            )
            is_prop = dec_id == "property"
            is_static = dec_id == "staticmethod"
            is_cm = dec_id == "classmethod"
            sig, defaults = _extract_signature(
                stmt,
                filename,
                class_names,
                owner_class=node.name,
                allow_property=True,
                is_static=is_static,
                is_classmethod=is_cm,
            )
            if is_prop:
                if len(sig.params) != 1 or isinstance(sig.return_type, NoneType):
                    raise CompileTypeError(
                        f"@property '{node.name}.{stmt.name}' must take only self "
                        "and return a non-None value",
                        span=span_of(stmt),
                        filename=filename,
                    )
                properties.add(sig.name)
            elif is_static:
                staticmethods.add(sig.name)
            elif is_cm:
                classmethods.add(sig.name)
            methods[sig.name] = (sig, stmt)
            method_defaults[sig.name] = defaults
            for body_stmt in stmt.body:
                _validate_stmt(body_stmt, filename, class_names)
            if sig.name == "__init__":
                _collect_init_annotated_fields(
                    stmt.body, node.name, fields, filename, class_names
                )
        else:
            raise UnsupportedFeatureError(
                f"Unsupported class body statement: {type(stmt).__name__}",
                span=span_of(stmt),
                filename=filename,
            )
    return ParsedClass(
        name=node.name,
        fields=fields,
        methods=methods,
        method_defaults=method_defaults,
        span=span_of(node),
        base=base_name,
        is_dataclass=is_dc,
        field_defaults=field_defaults,
        properties=frozenset(properties),
        constants=class_constants,
        staticmethods=frozenset(staticmethods),
        classmethods=frozenset(classmethods),
        is_frozen_dataclass=is_frozen_dc,
    )


def _collect_init_annotated_fields(
    stmts: list[ast.stmt],
    cls_name: str,
    fields: dict[str, PyType],
    filename: str,
    class_names: frozenset[str],
) -> None:
    """Collect `self.field: Type = expr` declarations inside `__init__` (skipping nested defs)."""
    for st in stmts:
        if isinstance(st, ast.FunctionDef):
            continue
        if (
            isinstance(st, ast.AnnAssign)
            and isinstance(st.target, ast.Attribute)
            and isinstance(st.target.value, ast.Name)
            and st.target.value.id == "self"
            and st.value is not None
        ):
            fty = parse_type_annotation(st.annotation, filename, class_names=class_names)
            if isinstance(fty, NoneType):
                raise CompileTypeError(
                    f"Field '{cls_name}.{st.target.attr}' cannot have type None",
                    span=span_of(st),
                    filename=filename,
                )
            existing = fields.get(st.target.attr)
            if existing is not None and existing != fty:
                raise CompileTypeError(
                    f"Conflicting annotation for field '{cls_name}.{st.target.attr}'",
                    span=span_of(st),
                    filename=filename,
                )
            if existing is None:
                fields[st.target.attr] = fty
        elif isinstance(st, (ast.If, ast.While, ast.For)):
            _collect_init_annotated_fields(st.body, cls_name, fields, filename, class_names)
            _collect_init_annotated_fields(st.orelse, cls_name, fields, filename, class_names)
        elif isinstance(st, ast.With):
            _collect_init_annotated_fields(st.body, cls_name, fields, filename, class_names)
        elif isinstance(st, ast.Try):
            _collect_init_annotated_fields(st.body, cls_name, fields, filename, class_names)
            for h in st.handlers:
                _collect_init_annotated_fields(h.body, cls_name, fields, filename, class_names)
            _collect_init_annotated_fields(st.orelse, cls_name, fields, filename, class_names)
            _collect_init_annotated_fields(st.finalbody, cls_name, fields, filename, class_names)


def _field_eq_supported(ty: PyType) -> bool:
    if isinstance(ty, (IntType, FloatType, BoolType, StrType, BytesType, NoneType, ClassType)):
        return True
    if isinstance(ty, (DictType, SetType)):
        return False
    if isinstance(ty, (ListType, OptionalType)):
        return _field_eq_supported(ty.element)
    if isinstance(ty, TupleType):
        return all(_field_eq_supported(e) for e in ty.elements)
    return False


def _resolve_classes(
    raw_classes: dict[str, ParsedClass], filename: str, *, compat: bool = False
) -> dict[str, ParsedClass]:
    """Flatten inherited field prefixes in topological order and synthesize @dataclass methods."""
    resolved: dict[str, ParsedClass] = {}
    visiting: set[str] = set()

    def resolve(name: str) -> ParsedClass:
        if name in resolved:
            return resolved[name]
        if name in visiting:
            raise FrontendError(
                f"Circular class inheritance involving '{name}'",
                span=raw_classes[name].span,
                filename=filename,
            )
        visiting.add(name)
        cls = raw_classes[name]
        merged_fields: dict[str, PyType] = {}
        merged_defaults: dict[str, ast.expr] = {}
        merged_props: set[str] = set(cls.properties)
        merged_static: set[str] = set(cls.staticmethods)
        merged_cm: set[str] = set(cls.classmethods)
        merged_consts: dict[str, ast.expr] = {}
        if cls.base is not None:
            parent = resolve(cls.base)
            merged_fields.update(parent.fields)
            merged_props.update(parent.properties)
            merged_static.update(parent.staticmethods)
            merged_cm.update(parent.classmethods)
            if parent.field_defaults:
                merged_defaults.update(parent.field_defaults)
            if parent.constants:
                merged_consts.update(parent.constants)
        if cls.constants:
            merged_consts.update(cls.constants)
        for fname, fty in cls.fields.items():
            if not compat and fname in merged_fields and merged_fields[fname] != fty:
                raise CompileTypeError(
                    f"Subclass '{name}' cannot redefine field '{fname}' with incompatible type",
                    span=cls.span,
                    filename=filename,
                )
            merged_fields[fname] = fty
        if cls.field_defaults:
            merged_defaults.update(cls.field_defaults)

        methods = dict(cls.methods)
        method_defaults = dict(cls.method_defaults)
        if cls.is_dataclass:
            seen_default = False
            for fname in merged_fields:
                if fname in merged_defaults:
                    seen_default = True
                elif seen_default:
                    raise CompileTypeError(
                        f"@dataclass '{name}' field '{fname}' without default "
                        "cannot follow a field with a default",
                        span=cls.span,
                        filename=filename,
                    )
            if "__init__" not in methods:
                init_body: list[ast.stmt] = [
                    ast.Assign(
                        targets=[
                            ast.Attribute(
                                value=ast.Name(id="self", ctx=ast.Load()),
                                attr=fname,
                                ctx=ast.Store(),
                            )
                        ],
                        value=ast.Name(id=fname, ctx=ast.Load()),
                        lineno=cls.span.line,
                        col_offset=max(0, cls.span.col - 1),
                    )
                    for fname in merged_fields
                ] or [ast.Pass(lineno=cls.span.line, col_offset=0)]
                init_fn = ast.FunctionDef(
                    name="__init__",
                    args=ast.arguments(
                        posonlyargs=[],
                        args=[ast.arg(arg="self")]
                        + [ast.arg(arg=fname) for fname in merged_fields],
                        kwonlyargs=[],
                        kw_defaults=[],
                        defaults=[],
                    ),
                    body=init_body,
                    decorator_list=[],
                    lineno=cls.span.line,
                    col_offset=max(0, cls.span.col - 1),
                )
                init_sig = FuncSignature(
                    name="__init__",
                    params=(("self", ClassType(name)), *merged_fields.items()),
                    return_type=NoneType(),
                    span=cls.span,
                )
                methods["__init__"] = (init_sig, init_fn)
                method_defaults["__init__"] = dict(merged_defaults)
            if "__str__" not in methods and all(
                isinstance(fty, (IntType, FloatType, BoolType, StrType))
                for fty in merged_fields.values()
            ):
                parts: list[ast.expr] = [ast.Constant(value=f"{name}(")]
                for i, fname in enumerate(merged_fields):
                    prefix = f", {fname}=" if i > 0 else f"{fname}="
                    parts.append(ast.Constant(value=prefix))
                    parts.append(
                        ast.FormattedValue(
                            value=ast.Attribute(
                                value=ast.Name(id="self", ctx=ast.Load()),
                                attr=fname,
                                ctx=ast.Load(),
                            ),
                            conversion=-1,
                            format_spec=None,
                        )
                    )
                parts.append(ast.Constant(value=")"))
                str_fn = ast.FunctionDef(
                    name="__str__",
                    args=ast.arguments(
                        posonlyargs=[],
                        args=[ast.arg(arg="self")],
                        kwonlyargs=[],
                        kw_defaults=[],
                        defaults=[],
                    ),
                    body=[
                        ast.Return(
                            value=ast.JoinedStr(values=parts),
                            lineno=cls.span.line,
                            col_offset=0,
                        )
                    ],
                    decorator_list=[],
                    lineno=cls.span.line,
                    col_offset=max(0, cls.span.col - 1),
                )
                str_sig = FuncSignature(
                    name="__str__",
                    params=(("self", ClassType(name)),),
                    return_type=StrType(),
                    span=cls.span,
                )
                methods["__str__"] = (str_sig, str_fn)
                method_defaults["__str__"] = {}
            if (
                "__eq__" not in methods
                and merged_fields
                and all(_field_eq_supported(fty) for fty in merged_fields.values())
            ):
                eq_expr: ast.expr | None = None
                for fname in merged_fields:
                    cmp_f = ast.Compare(
                        left=ast.Attribute(ast.Name("self", ast.Load()), fname, ast.Load()),
                        ops=[ast.Eq()],
                        comparators=[
                            ast.Attribute(ast.Name("other", ast.Load()), fname, ast.Load())
                        ],
                    )
                    eq_expr = (
                        cmp_f
                        if eq_expr is None
                        else ast.BoolOp(op=ast.And(), values=[eq_expr, cmp_f])
                    )
                assert eq_expr is not None
                eq_fn = ast.FunctionDef(
                    name="__eq__",
                    args=ast.arguments(
                        posonlyargs=[],
                        args=[ast.arg(arg="self"), ast.arg(arg="other")],
                        kwonlyargs=[],
                        kw_defaults=[],
                        defaults=[],
                    ),
                    body=[ast.Return(value=eq_expr, lineno=cls.span.line, col_offset=0)],
                    decorator_list=[],
                    lineno=cls.span.line,
                    col_offset=max(0, cls.span.col - 1),
                )
                eq_sig = FuncSignature(
                    name="__eq__",
                    params=(("self", ClassType(name)), ("other", ClassType(name))),
                    return_type=BoolType(),
                    span=cls.span,
                )
                methods["__eq__"] = (eq_sig, eq_fn)
                method_defaults["__eq__"] = {}

        visiting.remove(name)
        res = ParsedClass(
            name=name,
            fields=merged_fields,
            methods=methods,
            method_defaults=method_defaults,
            span=cls.span,
            base=cls.base,
            is_dataclass=cls.is_dataclass,
            field_defaults=merged_defaults,
            properties=frozenset(merged_props),
            constants=merged_consts,
            staticmethods=frozenset(merged_static),
            classmethods=frozenset(merged_cm),
            is_frozen_dataclass=cls.is_frozen_dataclass,
        )
        resolved[name] = res
        return res

    for cname in raw_classes:
        resolve(cname)
    return resolved


def parse_and_validate(
    source: str,
    *,
    filename: str = "<input>",
    module_name: str = "main",
    base_dir: Path | None = None,
    lib_paths: Sequence[Path] = (),
    override_paths: Sequence[Path] = (),
    target: str = "win64",
    compat: bool = False,
) -> ParsedModule:
    """Parse Python source and validate it against the pyfasmc subset."""
    if source.startswith("\ufeff"):
        source = source[1:]
    try:
        tree = ast.parse(source, filename=filename)
    except SyntaxError as exc:
        err_span = (
            SourceSpan(line=exc.lineno, col=exc.offset or 1)
            if exc.lineno is not None
            else None
        )
        raise FrontendError(
            f"Syntax error: {exc.msg}",
            span=err_span,
            filename=filename,
        ) from exc

    resolved_dir = base_dir
    if resolved_dir is None and filename != "<input>":
        candidate = Path(filename)
        if candidate.is_file():
            resolved_dir = candidate.resolve().parent
    if compat:
        from pyfasmc.frontend.compat_gui import prepare_compat_imports
        from pyfasmc.frontend.loader import _rewrite_literal_dunder_imports

        prepare_compat_imports(tree)
        _rewrite_literal_dunder_imports(tree)
    native_imports: dict[str, str] = {}
    dependencies: tuple[Path, ...] = ()
    if any(isinstance(n, (ast.Import, ast.ImportFrom)) for n in ast.walk(tree)):
        from pyfasmc.frontend.loader import merge_local_imports

        merged = merge_local_imports(
            tree,
            filename=filename,
            base_dir=resolved_dir,
            lib_paths=lib_paths,
            override_paths=override_paths,
            target=target,
            compat=compat,
        )
        tree = merged.tree
        native_imports = merged.native_imports
        dependencies = merged.dependencies

    if compat:
        from pyfasmc.frontend.compat import normalize_compat_ast

        tree = normalize_compat_ast(tree, target=target)

    # Pass 1: discover class names so forward/self annotations resolve in any order.
    class_names_list: list[str] = []
    for stmt in tree.body:
        if isinstance(stmt, ast.ClassDef):
            class_names_list.append(stmt.name)
    class_names = frozenset(class_names_list)

    functions: list[ast.FunctionDef] = []
    signatures: dict[str, FuncSignature] = {}
    func_defaults: dict[str, dict[str, ast.expr]] = {}
    classes: dict[str, ParsedClass] = {}
    sdk_imports: dict[str, str] = {}
    dataclass_imports: set[str] = set()
    field_imports: set[str] = set()
    entry_stmts: list[ast.stmt] = []

    with allow_any_annotations(compat):
        for stmt in tree.body:
            if isinstance(stmt, ast.ImportFrom):
                _validate_import_from(
                    stmt,
                    filename,
                    sdk_imports,
                    dataclass_imports,
                    field_imports,
                    allow_any=compat,
                )
            elif isinstance(stmt, ast.Import):
                names = ", ".join(alias.name for alias in stmt.names)
                raise UnsupportedFeatureError(
                    f"Import '{names}' is not allowed "
                    "(whitelist: from __future__, from typing, from dataclasses, from pyfasmc_sdk)",
                    span=span_of(stmt),
                    filename=filename,
                )
            elif isinstance(stmt, ast.ClassDef):
                if stmt.name in classes or stmt.name in signatures:
                    raise FrontendError(
                        f"Duplicate class/function definition '{stmt.name}'",
                        span=span_of(stmt),
                        filename=filename,
                    )
                classes[stmt.name] = _parse_class(
                    stmt, filename, class_names, dataclass_imports, field_imports
                )
            elif isinstance(stmt, ast.FunctionDef):
                if stmt.name in signatures or stmt.name in classes:
                    raise FrontendError(
                        f"Duplicate function definition '{stmt.name}'",
                        span=span_of(stmt),
                        filename=filename,
                    )
                sig, defaults = _extract_signature(stmt, filename, class_names)
                signatures[sig.name] = sig
                func_defaults[sig.name] = defaults
                functions.append(stmt)
                for body_stmt in stmt.body:
                    _validate_stmt(body_stmt, filename, class_names)
            elif _is_main_guard(stmt) and isinstance(stmt, ast.If):
                for body_stmt in stmt.body:
                    _validate_stmt(body_stmt, filename, class_names)
                    entry_stmts.append(body_stmt)
            else:
                _validate_stmt(stmt, filename, class_names)
                entry_stmts.append(stmt)

        classes = _resolve_classes(classes, filename, compat=compat)
    return ParsedModule(
        name=module_name,
        filename=filename,
        source=source,
        signatures=signatures,
        func_defaults=func_defaults,
        functions=tuple(functions),
        classes=classes,
        sdk_imports=sdk_imports,
        entry_stmts=tuple(entry_stmts),
        native_imports=native_imports,
        dependencies=dependencies,
        compat=compat,
    )
