"""Opt-in `--compat` pre-import rewrite for idiomatic FastAPI + Pydantic + Uvicorn apps."""

from __future__ import annotations

import ast
import copy

_HTTP_METHODS = frozenset({"get", "post", "put", "delete", "patch"})
_RESP_NAMES = frozenset(
    {"Response", "JSONResponse", "PlainTextResponse", "HTMLResponse", "RedirectResponse"}
)


def _unwrap_fastapi_import_guards(tree: ast.Module) -> None:
    """Unwrap `try: import uvicorn / from fastapi... except ImportError:` guards."""
    new_body: list[ast.stmt] = []
    for st in tree.body:
        if (
            isinstance(st, ast.Try)
            and st.body
            and all(
                (
                    isinstance(b, ast.ImportFrom)
                    and b.module is not None
                    and (
                        b.module.startswith("fastapi")
                        or b.module.startswith("pydantic")
                        or b.module.startswith("uvicorn")
                    )
                )
                or (
                    isinstance(b, ast.Import)
                    and all(
                        a.name in ("fastapi", "pydantic", "uvicorn") for a in b.names
                    )
                )
                for b in st.body
            )
            and st.handlers
            and all(
                isinstance(h.type, ast.Name)
                and h.type.id in ("ImportError", "ModuleNotFoundError")
                for h in st.handlers
            )
        ):
            new_body.extend(st.body)
            continue
        new_body.append(st)
    tree.body = new_body


def _uses_fastapi(tree: ast.Module) -> bool:
    for st in ast.walk(tree):
        if isinstance(st, ast.ImportFrom) and st.module in ("fastapi", "fastapi.responses"):
            return True
        if isinstance(st, ast.Import) and any(a.name == "fastapi" for a in st.names):
            return True
    return False


def _ann_name(ann: ast.expr | None) -> str:
    if isinstance(ann, ast.Name):
        return ann.id
    return ""


def _opt_inner_ann(ann: ast.expr | None) -> str:
    if (
        isinstance(ann, ast.Subscript)
        and isinstance(ann.value, ast.Name)
        and ann.value.id == "Optional"
        and isinstance(ann.slice, ast.Name)
    ):
        return ann.slice.id
    return ""


def _path_param_names(pattern: str) -> set[str]:
    names: set[str] = set()
    for seg in pattern.split("/"):
        if len(seg) >= 2 and seg.startswith("{") and seg.endswith("}"):
            names.add(seg[1:-1])
    return names


def _ensure_import_from(tree: ast.Module, module: str, names: list[str]) -> None:
    existing: set[str] = set()
    for st in tree.body:
        if isinstance(st, ast.ImportFrom) and st.module == module:
            for a in st.names:
                existing.add(a.name)
    missing = [n for n in names if n not in existing]
    if not missing:
        return
    imp = ast.ImportFrom(
        module=module, names=[ast.alias(name=n, asname=None) for n in missing], level=0
    )
    insert_at = 0
    while insert_at < len(tree.body):
        cur = tree.body[insert_at]
        if (isinstance(cur, ast.ImportFrom) and cur.module == "__future__") or (
            isinstance(cur, ast.Expr) and isinstance(cur.value, ast.Constant)
        ):
            insert_at += 1
        else:
            break
    tree.body.insert(insert_at, imp)


def _ensure_import(tree: ast.Module, module: str) -> None:
    for st in tree.body:
        if isinstance(st, ast.Import) and any(a.name == module for a in st.names):
            return
    imp = ast.Import(names=[ast.alias(name=module, asname=None)])
    insert_at = 0
    while insert_at < len(tree.body):
        cur = tree.body[insert_at]
        if (isinstance(cur, ast.ImportFrom) and cur.module == "__future__") or (
            isinstance(cur, ast.Expr) and isinstance(cur.value, ast.Constant)
        ):
            insert_at += 1
        else:
            break
    tree.body.insert(insert_at, imp)


def _rewrite_pydantic_models(tree: ast.Module) -> set[str]:
    model_bases: set[str] = set()
    for st in tree.body:
        if isinstance(st, ast.ImportFrom) and st.module == "pydantic":
            for a in st.names:
                if a.name == "BaseModel":
                    model_bases.add(a.asname or a.name)
    if not model_bases:
        return set()
    models: set[str] = set()
    for st in tree.body:
        if not isinstance(st, ast.ClassDef):
            continue
        if not any(isinstance(b, ast.Name) and b.id in model_bases for b in st.bases):
            continue
        fields: list[tuple[str, str, ast.expr, ast.expr | None]] = []
        for b in st.body:
            if isinstance(b, ast.AnnAssign) and isinstance(b.target, ast.Name):
                raw_default = b.value
                b.value = None
                extracted_dflt: ast.expr | None = None
                if isinstance(raw_default, ast.Constant) and isinstance(
                    raw_default.value, (str, int, float, bool)
                ):
                    extracted_dflt = copy.deepcopy(raw_default)
                elif isinstance(raw_default, ast.Call):
                    for kw in raw_default.keywords:
                        if kw.arg == "default" and isinstance(kw.value, ast.Constant):
                            extracted_dflt = copy.deepcopy(kw.value)
                an = _ann_name(b.annotation)
                if an in ("str", "int", "float", "bool"):
                    fields.append((b.target.id, an, b.annotation, extracted_dflt))
                elif (
                    isinstance(b.annotation, ast.Subscript)
                    and isinstance(b.annotation.value, ast.Name)
                    and b.annotation.value.id == "Optional"
                    and isinstance(b.annotation.slice, ast.Name)
                    and b.annotation.slice.id in ("str", "int", "float", "bool")
                ):
                    fields.append(
                        (
                            b.target.id,
                            f"opt_{b.annotation.slice.id}",
                            b.annotation,
                            ast.Constant(None),
                        )
                    )
                else:
                    # Preserve complex fields (e.g. `blocks`) as `json.JsonValue`.
                    b.annotation = ast.Attribute(
                        ast.Name("json", ast.Load()), "JsonValue", ast.Load()
                    )
                    fields.append((b.target.id, "json", b.annotation, None))
        if not fields:
            continue
        models.add(st.name)
        _ensure_import(tree, "json")
        # Synthesize __init__ if absent.
        has_init = any(isinstance(b, ast.FunctionDef) and b.name == "__init__" for b in st.body)
        if not has_init:
            init_args: list[ast.arg] = [ast.arg(arg="self")]
            defaults: list[ast.expr] = []
            init_body: list[ast.stmt] = []
            for fn, ft, f_ann, f_dflt in fields:
                if ft == "json":
                    init_body.append(
                        ast.Assign(
                            targets=[
                                ast.Attribute(ast.Name("self", ast.Load()), fn, ast.Store())
                            ],
                            value=ast.Call(
                                ast.Attribute(
                                    ast.Name("json", ast.Load()), "JsonValue", ast.Load()
                                ),
                                [ast.Constant("null")],
                                [],
                            ),
                        )
                    )
                    continue
                init_args.append(ast.arg(arg=fn, annotation=copy.deepcopy(f_ann)))
                if f_dflt is not None:
                    defaults.append(f_dflt)
                elif ft.startswith("opt_"):
                    defaults.append(ast.Constant(None))
                elif ft == "str":
                    defaults.append(ast.Constant(""))
                elif ft == "int":
                    defaults.append(ast.Constant(0))
                elif ft == "float":
                    defaults.append(ast.Constant(0.0))
                else:
                    defaults.append(ast.Constant(False))
                init_body.append(
                    ast.Assign(
                        targets=[ast.Attribute(ast.Name("self", ast.Load()), fn, ast.Store())],
                        value=ast.Name(fn, ast.Load()),
                    )
                )
            st.body.append(
                ast.FunctionDef(
                    name="__init__",
                    args=ast.arguments(
                        posonlyargs=[],
                        args=init_args,
                        vararg=None,
                        kwonlyargs=[],
                        kw_defaults=[],
                        kwarg=None,
                        defaults=defaults,
                    ),
                    body=init_body,
                    decorator_list=[],
                    returns=ast.Constant(None),
                )
            )
        # Synthesize model_dump_json(self) -> str.
        parts: list[ast.expr] = [ast.Constant("{")]
        for idx, (fn, ft, _f_ann, _f_dflt) in enumerate(fields):
            prefix = f'"{fn}": ' if idx == 0 else f', "{fn}": '
            parts.append(ast.Constant(prefix))
            fld = ast.Attribute(ast.Name("self", ast.Load()), fn, ast.Load())
            if ft == "str":
                ser: ast.expr = ast.Call(
                    ast.Attribute(ast.Name("json", ast.Load()), "dumps_str", ast.Load()),
                    [fld],
                    [],
                )
            elif ft == "bool":
                ser = ast.Call(
                    ast.Attribute(ast.Name("json", ast.Load()), "dumps_bool", ast.Load()),
                    [fld],
                    [],
                )
            elif ft == "int":
                ser = ast.Call(
                    ast.Attribute(ast.Name("json", ast.Load()), "dumps_int", ast.Load()),
                    [fld],
                    [],
                )
            elif ft == "json":
                ser = ast.Call(
                    ast.Attribute(ast.Name("json", ast.Load()), "dumps_value", ast.Load()),
                    [fld],
                    [],
                )
            elif ft.startswith("opt_"):
                ser = ast.Call(
                    ast.Attribute(ast.Name("json", ast.Load()), "dumps_str", ast.Load()),
                    [
                        ast.IfExp(
                            test=ast.Compare(fld, [ast.IsNot()], [ast.Constant(None)]),
                            body=ast.Call(ast.Name("str", ast.Load()), [fld], []),
                            orelse=ast.Constant(""),
                        )
                    ],
                    [],
                )
            else:
                ser = ast.Call(ast.Name("str", ast.Load()), [fld], [])
            parts.append(ser)
        parts.append(ast.Constant("}"))
        expr: ast.expr = parts[0]
        for p in parts[1:]:
            expr = ast.BinOp(left=expr, op=ast.Add(), right=p)
        if not any(
            isinstance(b, ast.FunctionDef) and b.name == "model_dump_json" for b in st.body
        ):
            st.body.append(
                ast.FunctionDef(
                    name="model_dump_json",
                    args=ast.arguments(
                        posonlyargs=[],
                        args=[ast.arg(arg="self")],
                        vararg=None,
                        kwonlyargs=[],
                        kw_defaults=[],
                        kwarg=None,
                        defaults=[],
                    ),
                    body=[ast.Return(value=expr)],
                    decorator_list=[],
                    returns=ast.Name("str", ast.Load()),
                )
            )
        # Synthesize _from_json(self, val: json.JsonValue) -> None.
        fb: list[ast.stmt] = []
        for fn, ft, _f_ann, f_dflt in fields:
            if ft == "json":
                fb.append(
                    ast.Assign(
                        targets=[ast.Attribute(ast.Name("self", ast.Load()), fn, ast.Store())],
                        value=ast.Call(
                            ast.Attribute(ast.Name("val", ast.Load()), "get", ast.Load()),
                            [ast.Constant(fn)],
                            [],
                        ),
                    )
                )
                continue
            base_ft = ft[4:] if ft.startswith("opt_") else ft
            getter = {
                "str": "get_str",
                "int": "get_int",
                "float": "get_float",
                "bool": "get_bool",
            }[base_ft]
            dflt: ast.expr = (
                f_dflt
                if f_dflt is not None
                and not (isinstance(f_dflt, ast.Constant) and f_dflt.value is None)
                else (
                    ast.Constant("")
                    if base_ft == "str"
                    else (
                        ast.Constant(0)
                        if base_ft == "int"
                        else (ast.Constant(0.0) if base_ft == "float" else ast.Constant(False))
                    )
                )
            )
            call_g: ast.expr = ast.Call(
                ast.Attribute(ast.Name("val", ast.Load()), getter, ast.Load()),
                [ast.Constant(fn), dflt],
                [],
            )
            if ft.startswith("opt_"):
                call_g = ast.IfExp(
                    test=ast.Call(
                        ast.Attribute(ast.Name("val", ast.Load()), "has_key", ast.Load()),
                        [ast.Constant(fn)],
                        [],
                    ),
                    body=call_g,
                    orelse=ast.Constant(None),
                )
            fb.append(
                ast.Assign(
                    targets=[ast.Attribute(ast.Name("self", ast.Load()), fn, ast.Store())],
                    value=call_g,
                )
            )
        if not any(
            isinstance(b, ast.FunctionDef) and b.name == "_from_json" for b in st.body
        ):
            st.body.append(
                ast.FunctionDef(
                    name="_from_json",
                    args=ast.arguments(
                        posonlyargs=[],
                        args=[
                            ast.arg(arg="self"),
                            ast.arg(
                                arg="val",
                                annotation=ast.Attribute(
                                    ast.Name("json", ast.Load()), "JsonValue", ast.Load()
                                ),
                            ),
                        ],
                        vararg=None,
                        kwonlyargs=[],
                        kw_defaults=[],
                        kwarg=None,
                        defaults=[],
                    ),
                    body=fb,
                    decorator_list=[],
                    returns=ast.Constant(None),
                )
            )
        # Synthesize model_dump(self) -> dict[str, str] for string-only models (e.g. settings).
        if all(ft == "str" for _fn, ft, _fa, _fd in fields) and not any(
            isinstance(b, ast.FunctionDef) and b.name == "model_dump" for b in st.body
        ):
            md_keys: list[ast.expr | None] = [ast.Constant(fn) for fn, _ft, _fa, _fd in fields]
            md_vals: list[ast.expr] = [
                ast.Attribute(ast.Name("self", ast.Load()), fn, ast.Load())
                for fn, _ft, _fa, _fd in fields
            ]
            st.body.append(
                ast.FunctionDef(
                    name="model_dump",
                    args=ast.arguments(
                        posonlyargs=[],
                        args=[ast.arg(arg="self")],
                        vararg=None,
                        kwonlyargs=[],
                        kw_defaults=[],
                        kwarg=None,
                        defaults=[],
                    ),
                    body=[ast.Return(value=ast.Dict(keys=md_keys, values=md_vals))],
                    decorator_list=[],
                    returns=ast.Subscript(
                        ast.Name("dict", ast.Load()),
                        ast.Tuple([ast.Name("str", ast.Load()), ast.Name("str", ast.Load())]),
                        ast.Load(),
                    ),
                )
            )
        ast.fix_missing_locations(st)
    return models


def _wrap_return_expr(
    val_expr: ast.expr, ret_ann: ast.expr | None, model_names: set[str]
) -> ast.expr:
    if isinstance(ret_ann, ast.Name):
        rn = ret_ann.id
        if rn in _RESP_NAMES:
            return val_expr
        if rn in model_names:
            return ast.Call(
                ast.Name("JSONResponse", ast.Load()),
                [ast.Call(ast.Attribute(val_expr, "model_dump_json", ast.Load()), [], [])],
                [],
            )
        if rn == "str":
            return ast.Call(
                ast.Name("JSONResponse", ast.Load()),
                [
                    ast.Call(
                        ast.Attribute(ast.Name("json", ast.Load()), "dumps_str", ast.Load()),
                        [val_expr],
                        [],
                    )
                ],
                [],
            )
        if rn in ("int", "bool"):
            fn_j = "dumps_bool" if rn == "bool" else "dumps_int"
            return ast.Call(
                ast.Name("JSONResponse", ast.Load()),
                [
                    ast.Call(
                        ast.Attribute(ast.Name("json", ast.Load()), fn_j, ast.Load()),
                        [val_expr],
                        [],
                    )
                ],
                [],
            )
    if (
        isinstance(val_expr, ast.Call)
        and isinstance(val_expr.func, ast.Name)
        and val_expr.func.id in _RESP_NAMES
    ):
        return val_expr
    if (
        isinstance(val_expr, ast.Call)
        and isinstance(val_expr.func, ast.Name)
        and val_expr.func.id in model_names
    ):
        return ast.Call(
            ast.Name("JSONResponse", ast.Load()),
            [ast.Call(ast.Attribute(val_expr, "model_dump_json", ast.Load()), [], [])],
            [],
        )
    if isinstance(val_expr, (ast.Dict, ast.List)):
        return ast.Call(
            ast.Name("JSONResponse", ast.Load()),
            [
                ast.Call(
                    ast.Attribute(ast.Name("json", ast.Load()), "dumps", ast.Load()),
                    [val_expr],
                    [],
                )
            ],
            [],
        )
    return ast.Call(
        ast.Name("JSONResponse", ast.Load()),
        [
            ast.Call(
                ast.Attribute(ast.Name("json", ast.Load()), "dumps", ast.Load()),
                [val_expr],
                [],
            )
        ],
        [],
    )


def _uses_sqlite3(tree: ast.Module) -> bool:
    for st in ast.walk(tree):
        if isinstance(st, ast.ImportFrom) and st.module == "sqlite3":
            return True
        if isinstance(st, ast.Import) and any(a.name == "sqlite3" for a in st.names):
            return True
    return False


def _is_contextmanager_decorator(dec: ast.expr) -> bool:
    if isinstance(dec, ast.Name) and dec.id == "contextmanager":
        return True
    return (
        isinstance(dec, ast.Attribute)
        and isinstance(dec.value, ast.Name)
        and dec.value.id == "contextlib"
        and dec.attr == "contextmanager"
    )


def _rewrite_cm_stmts(stmts: list[ast.stmt], yval: ast.expr) -> list[ast.stmt]:
    out: list[ast.stmt] = []
    for bs in stmts:
        if isinstance(bs, ast.Try):
            out.extend(_rewrite_cm_stmts(bs.body, yval))
            continue
        if (
            isinstance(bs, ast.With)
            and len(bs.body) == 1
            and isinstance(bs.body[0], ast.Expr)
            and isinstance(bs.body[0].value, ast.Yield)
        ):
            out.append(ast.Return(value=yval))
            break
        if isinstance(bs, ast.Expr) and isinstance(bs.value, ast.Yield):
            out.append(ast.Return(value=yval))
            break
        out.append(bs)
    return out


def lower_contextmanager_decorators(tree: ast.Module) -> None:
    """Strip `@contextmanager` / `@contextlib.contextmanager` on single-`yield` helpers.

    Applies to both module-level functions and class methods in `--compat`.
    """
    scopes: list[list[ast.stmt]] = [tree.body]
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            scopes.append(node.body)
    for body in scopes:
        for st in body:
            if not isinstance(st, ast.FunctionDef):
                continue
            if not any(_is_contextmanager_decorator(d) for d in st.decorator_list):
                continue
            yield_nodes = [nd for nd in ast.walk(st) if isinstance(nd, ast.Yield)]
            if (
                len(yield_nodes) == 1
                and yield_nodes[0].value is not None
                and st.returns is None
            ):
                st.decorator_list = [
                    d for d in st.decorator_list if not _is_contextmanager_decorator(d)
                ]
                st.body = _rewrite_cm_stmts(st.body, yield_nodes[0].value)

    class _UnwrapClosing(ast.NodeTransformer):
        def visit_With(self, node: ast.With) -> ast.AST:
            self.generic_visit(node)
            for item in node.items:
                ce = item.context_expr
                if (
                    isinstance(ce, ast.Call)
                    and len(ce.args) == 1
                    and not ce.keywords
                    and (
                        (isinstance(ce.func, ast.Name) and ce.func.id == "closing")
                        or (
                            isinstance(ce.func, ast.Attribute)
                            and isinstance(ce.func.value, ast.Name)
                            and ce.func.value.id in ("contextlib", "mod_contextlib")
                            and ce.func.attr == "closing"
                        )
                    )
                ):
                    item.context_expr = ce.args[0]
            return node

    _UnwrapClosing().visit(tree)


def _sql_tuple_to_str_list(tup: ast.Tuple) -> ast.List:
    elts: list[ast.expr] = []
    for el in tup.elts:
        if isinstance(el, ast.Constant) and el.value is None:
            elts.append(ast.Constant("__PYFASM_SQL_NULL__"))
        else:
            elts.append(ast.Call(ast.Name("str", ast.Load()), [el], []))
    return ast.List(elts=elts, ctx=ast.Load())


def lower_sqlite3_compat_calls(tree: ast.Module) -> None:
    """Rewrite `sqlite3` `row_factory`, tuple params, `dict(row)`, and `fetchone()[i]`."""
    if not _uses_sqlite3(tree):
        return

    sql_alias = "sqlite3"
    has_mod_import = False
    for st in ast.walk(tree):
        if isinstance(st, ast.Import):
            for a in st.names:
                if a.name == "sqlite3":
                    has_mod_import = True
                    if a.asname:
                        sql_alias = a.asname

    def _is_sql_fetchall(expr: ast.expr) -> bool:
        return (
            isinstance(expr, ast.Call)
            and isinstance(expr.func, ast.Attribute)
            and expr.func.attr == "fetchall"
        )

    def _is_sql_fetchone(expr: ast.expr) -> bool:
        return (
            isinstance(expr, ast.Call)
            and isinstance(expr.func, ast.Attribute)
            and expr.func.attr == "fetchone"
        )

    class _SqliteCallCompat(ast.NodeTransformer):
        def __init__(self) -> None:
            self._row_vars: set[str] = set()
            self._rows_vars: set[str] = set()
            self._execmany_vars: set[str] = set()

        def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
            old_r, old_rs, old_em = self._row_vars, self._rows_vars, self._execmany_vars
            self._row_vars = set()
            self._rows_vars = set()
            self._execmany_vars = set()
            for sub in ast.walk(node):
                if (
                    isinstance(sub, ast.Call)
                    and isinstance(sub.func, ast.Attribute)
                    and sub.func.attr == "executemany"
                    and len(sub.args) == 2
                    and isinstance(sub.args[1], ast.Name)
                ):
                    self._execmany_vars.add(sub.args[1].id)
            self.generic_visit(node)
            self._row_vars = old_r
            self._rows_vars = old_rs
            self._execmany_vars = old_em
            return node

        def visit_Assign(self, node: ast.Assign) -> ast.AST:
            if (
                len(node.targets) == 1
                and isinstance(node.targets[0], ast.Attribute)
                and node.targets[0].attr == "row_factory"
                and isinstance(node.value, ast.Attribute)
                and node.value.attr == "Row"
            ):
                node.value = ast.Constant(0)
                return node
            if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                tname = node.targets[0].id
                if _is_sql_fetchone(node.value):
                    self._row_vars.add(tname)
                elif _is_sql_fetchall(node.value):
                    self._rows_vars.add(tname)
                elif (
                    tname in self._execmany_vars
                    and isinstance(node.value, ast.List)
                    and any(isinstance(el, ast.Tuple) for el in node.value.elts)
                ):
                    node.value = ast.List(
                        elts=[
                            _sql_tuple_to_str_list(el) if isinstance(el, ast.Tuple) else el
                            for el in node.value.elts
                        ],
                        ctx=ast.Load(),
                    )
            return self.generic_visit(node)

        def visit_ListComp(self, node: ast.ListComp) -> ast.AST:
            added: list[str] = []
            for gen in node.generators:
                if isinstance(gen.target, ast.Name) and (
                    _is_sql_fetchall(gen.iter)
                    or (isinstance(gen.iter, ast.Name) and gen.iter.id in self._rows_vars)
                ):
                    self._row_vars.add(gen.target.id)
                    added.append(gen.target.id)
            res = self.generic_visit(node)
            for name in added:
                self._row_vars.discard(name)
            return res

        def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
            self.generic_visit(node)
            if (
                has_mod_import
                and (
                    _is_sql_fetchone(node.value)
                    or (isinstance(node.value, ast.Name) and node.value.id in self._row_vars)
                )
                and isinstance(node.slice, ast.Constant)
                and isinstance(node.slice.value, int)
                and not isinstance(node.slice.value, bool)
            ):
                return ast.Call(
                    func=ast.Attribute(
                        value=ast.Name(id=sql_alias, ctx=ast.Load()),
                        attr="_row_at",
                        ctx=ast.Load(),
                    ),
                    args=[node.value, node.slice],
                    keywords=[],
                )
            return node

        def visit_Call(self, node: ast.Call) -> ast.AST:
            self.generic_visit(node)
            if (
                isinstance(node.func, ast.Name)
                and node.func.id == "dict"
                and len(node.args) == 1
                and not node.keywords
                and isinstance(node.args[0], ast.Name)
                and node.args[0].id in self._row_vars
            ):
                return ast.Call(
                    func=ast.Attribute(
                        value=node.args[0], attr="to_dict", ctx=ast.Load()
                    ),
                    args=[],
                    keywords=[],
                )
            if (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "execute"
                and len(node.args) == 2
                and isinstance(node.args[1], ast.Tuple)
            ):
                node.args[1] = _sql_tuple_to_str_list(node.args[1])
            elif (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "executemany"
                and len(node.args) == 2
                and isinstance(node.args[1], ast.List)
            ):
                new_rows: list[ast.expr] = []
                changed = False
                for row_el in node.args[1].elts:
                    if isinstance(row_el, ast.Tuple):
                        new_rows.append(_sql_tuple_to_str_list(row_el))
                        changed = True
                    else:
                        new_rows.append(row_el)
                if changed:
                    node.args[1] = ast.List(elts=new_rows, ctx=ast.Load())
            return node

    _SqliteCallCompat().visit(tree)


def prepare_fastapi_compat(tree: ast.Module) -> None:
    """Rewrite FastAPI route decorators & Pydantic models into pure-FASM static dispatch."""
    if not _uses_fastapi(tree):
        return
    _unwrap_fastapi_import_guards(tree)
    lower_contextmanager_decorators(tree)
    model_names = _rewrite_pydantic_models(tree)

    app_vars: dict[str, ast.Call] = {}
    for st in tree.body:
        if (
            isinstance(st, ast.Assign)
            and len(st.targets) == 1
            and isinstance(st.targets[0], ast.Name)
            and isinstance(st.value, ast.Call)
            and isinstance(st.value.func, ast.Name)
            and st.value.func.id == "FastAPI"
        ):
            app_vars[st.targets[0].id] = st.value
    if not app_vars:
        return

    _ensure_import(tree, "json")
    _ensure_import_from(tree, "fastapi", ["FastAPI", "Request", "Response", "JSONResponse"])

    lower_sqlite3_compat_calls(tree)

    class _HmacCompat(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            self.generic_visit(node)
            if (
                isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "hmac"
                and node.func.attr == "new"
            ):
                for idx_a, a_expr in enumerate(node.args):
                    if (
                        isinstance(a_expr, ast.Attribute)
                        and isinstance(a_expr.value, ast.Name)
                        and a_expr.value.id == "hashlib"
                        and a_expr.attr in ("sha256", "sha1")
                    ):
                        node.args[idx_a] = ast.Constant(a_expr.attr)
                for kw in node.keywords:
                    if (
                        kw.arg == "digestmod"
                        and isinstance(kw.value, ast.Attribute)
                        and isinstance(kw.value.value, ast.Name)
                        and kw.value.value.id == "hashlib"
                        and kw.value.attr in ("sha256", "sha1")
                    ):
                        kw.value = ast.Constant(kw.value.attr)
            return node

    _HmacCompat().visit(tree)

    # Collect `@app.<method>(path)` decorated handlers (sync or async).
    routes_by_app: dict[str, list[tuple[int, str, str, int, ast.FunctionDef]]] = {
        k: [] for k in app_vars
    }
    next_id = 1
    new_body: list[ast.stmt] = []
    for st in tree.body:
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)) and st.decorator_list:
            matched_dec: tuple[str, str, str, int] | None = None
            kept_decs: list[ast.expr] = []
            dropped_on_event = False
            for dec in st.decorator_list:
                if (
                    isinstance(dec, ast.Call)
                    and isinstance(dec.func, ast.Attribute)
                    and isinstance(dec.func.value, ast.Name)
                    and dec.func.value.id in app_vars
                    and dec.func.attr == "on_event"
                ):
                    dropped_on_event = True
                    continue
                if (
                    isinstance(dec, ast.Call)
                    and isinstance(dec.func, ast.Attribute)
                    and isinstance(dec.func.value, ast.Name)
                    and dec.func.value.id in app_vars
                    and dec.func.attr in _HTTP_METHODS
                    and len(dec.args) >= 1
                    and isinstance(dec.args[0], ast.Constant)
                    and isinstance(dec.args[0].value, str)
                ):
                    route_status = 0
                    for kw in dec.keywords:
                        if (
                            kw.arg == "status_code"
                            and isinstance(kw.value, ast.Constant)
                            and isinstance(kw.value.value, int)
                            and not isinstance(kw.value.value, bool)
                        ):
                            route_status = kw.value.value
                    matched_dec = (
                        dec.func.value.id,
                        dec.func.attr.upper(),
                        dec.args[0].value,
                        route_status,
                    )
                else:
                    kept_decs.append(dec)
            if dropped_on_event and matched_dec is None:
                st.decorator_list = kept_decs
            if matched_dec is not None:
                app_nm, method, path, route_status = matched_dec
                sync_fn = ast.FunctionDef(
                    name=st.name,
                    args=st.args,
                    body=st.body,
                    decorator_list=kept_decs,
                    returns=st.returns,
                )
                ast.copy_location(sync_fn, st)
                routes_by_app[app_nm].append((next_id, method, path, route_status, sync_fn))
                next_id += 1
                new_body.append(sync_fn)
                continue
        new_body.append(st)
    tree.body = new_body

    # Rewrite `raise HTTPException(...)` inside route handlers; when a handler raises
    # HTTPException, normalize all its returns to `Response` so status codes propagate cleanly.
    class _HttpExcRewrite(ast.NodeTransformer):
        def __init__(self) -> None:
            self.saw_http_exc = False

        def visit_Raise(self, node: ast.Raise) -> ast.AST:
            if (
                isinstance(node.exc, ast.Call)
                and isinstance(node.exc.func, ast.Name)
                and node.exc.func.id == "HTTPException"
            ):
                self.saw_http_exc = True
                rep = ast.Return(
                    value=ast.Call(
                        ast.Attribute(node.exc, "to_response", ast.Load()), [], []
                    )
                )
                return ast.copy_location(rep, node)
            return node

    dep_fn_names: set[str] = set()
    for _app_nm, entries in routes_by_app.items():
        for _rid, _method, _pattern, _rstatus, fn_node in entries:
            for dval in fn_node.args.defaults:
                if (
                    isinstance(dval, ast.Call)
                    and isinstance(dval.func, ast.Name)
                    and dval.func.id == "Depends"
                    and len(dval.args) == 1
                    and isinstance(dval.args[0], ast.Name)
                ):
                    dep_fn_names.add(dval.args[0].id)

    if dep_fn_names:
        _ensure_import_from(
            tree,
            "fastapi",
            [
                "_set_dep_error",
                "_clear_dep_error",
                "_has_dep_error",
                "_dep_error_response",
            ],
        )

        class _DepExcRewrite(ast.NodeTransformer):
            def __init__(self) -> None:
                self.saw_exc = False

            def visit_Raise(self, node: ast.Raise) -> ast.AST:
                if (
                    isinstance(node.exc, ast.Call)
                    and isinstance(node.exc.func, ast.Name)
                    and node.exc.func.id == "HTTPException"
                ):
                    self.saw_exc = True
                    code_e: ast.expr = ast.Constant(401)
                    detail_e: ast.expr = ast.Constant("Unauthorized")
                    if len(node.exc.args) >= 1:
                        code_e = node.exc.args[0]
                    if len(node.exc.args) >= 2:
                        detail_e = node.exc.args[1]
                    for kw in node.exc.keywords:
                        if kw.arg == "status_code":
                            code_e = kw.value
                        elif kw.arg == "detail":
                            detail_e = kw.value
                    set_stmt = ast.Expr(
                        ast.Call(ast.Name("_set_dep_error", ast.Load()), [code_e, detail_e], [])
                    )
                    ret_stmt = ast.Return(value=ast.Dict(keys=[], values=[]))
                    return [ast.copy_location(set_stmt, node), ast.copy_location(ret_stmt, node)]  # type: ignore[return-value]
                return node

        for st in tree.body:
            if isinstance(st, ast.FunctionDef) and st.name in dep_fn_names:
                drw = _DepExcRewrite()
                drw.visit(st)
                if drw.saw_exc:
                    ast.fix_missing_locations(st)

    for app_nm, entries in routes_by_app.items():
        if not entries:
            continue
        sub_cls_name = f"_CompatFastAPI_{app_nm}"
        dispatch_body: list[ast.stmt] = []
        for rid, _method, pattern, route_status, fn_node in entries:
            exc_rw = _HttpExcRewrite()
            exc_rw.visit(fn_node)
            orig_ret = fn_node.returns
            if exc_rw.saw_http_exc or orig_ret is None:

                class _RetWrap(ast.NodeTransformer):
                    def __init__(self, r_ann: ast.expr | None, models: set[str]) -> None:
                        self._r_ann = r_ann
                        self._models = models

                    def visit_Return(self, node: ast.Return) -> ast.AST:
                        if node.value is None:
                            return node
                        if (
                            isinstance(node.value, ast.Call)
                            and isinstance(node.value.func, ast.Attribute)
                            and node.value.func.attr == "to_response"
                        ):
                            return node
                        wrapped_v = _wrap_return_expr(node.value, self._r_ann, self._models)
                        return ast.copy_location(ast.Return(value=wrapped_v), node)

                _RetWrap(orig_ret, model_names).visit(fn_node)
                fn_node.returns = ast.Name("Response", ast.Load())
            pnames = _path_param_names(pattern)
            arg_exprs: list[ast.expr] = []
            setup_stmts: list[ast.stmt] = []
            resp_tmps: list[str] = []
            n_args = len(fn_node.args.args)
            n_defs = len(fn_node.args.defaults)
            def_start = n_args - n_defs
            for idx, arg in enumerate(fn_node.args.args):
                at = _ann_name(arg.annotation)
                has_def = idx >= def_start
                def_val = copy.deepcopy(fn_node.args.defaults[idx - def_start]) if has_def else None
                if at == "Request":
                    arg_exprs.append(ast.Name("req", ast.Load()))
                elif (
                    has_def
                    and isinstance(def_val, ast.Call)
                    and isinstance(def_val.func, ast.Name)
                    and def_val.func.id == "Depends"
                    and len(def_val.args) == 1
                    and isinstance(def_val.args[0], ast.Name)
                ):
                    dep_tmp = f"_dep_{rid}_{idx}"
                    setup_stmts.append(
                        ast.Expr(ast.Call(ast.Name("_clear_dep_error", ast.Load()), [], []))
                    )
                    setup_stmts.append(
                        ast.Assign(
                            targets=[ast.Name(dep_tmp, ast.Store())],
                            value=ast.Call(
                                ast.Name(def_val.args[0].id, ast.Load()),
                                [ast.Name("req", ast.Load())],
                                [],
                            ),
                        )
                    )
                    setup_stmts.append(
                        ast.If(
                            test=ast.Call(ast.Name("_has_dep_error", ast.Load()), [], []),
                            body=[
                                ast.Return(
                                    value=ast.Call(
                                        ast.Name("_dep_error_response", ast.Load()), [], []
                                    )
                                )
                            ],
                            orelse=[],
                        )
                    )
                    arg_exprs.append(ast.Name(dep_tmp, ast.Load()))
                elif at == "Response":
                    resp_tmp = f"_resp_{rid}_{idx}"
                    resp_tmps.append(resp_tmp)
                    setup_stmts.append(
                        ast.AnnAssign(
                            target=ast.Name(resp_tmp, ast.Store()),
                            annotation=ast.Name("Response", ast.Load()),
                            value=ast.Call(ast.Name("Response", ast.Load()), [], []),
                            simple=1,
                        )
                    )
                    arg_exprs.append(ast.Name(resp_tmp, ast.Load()))
                elif at in model_names:
                    tmp_m = f"_m_{rid}_{idx}"
                    setup_stmts.append(
                        ast.AnnAssign(
                            target=ast.Name(tmp_m, ast.Store()),
                            annotation=ast.Name(at, ast.Load()),
                            value=ast.Call(ast.Name(at, ast.Load()), [], []),
                            simple=1,
                        )
                    )
                    setup_stmts.append(
                        ast.Expr(
                            ast.Call(
                                ast.Attribute(
                                    ast.Name(tmp_m, ast.Load()), "_from_json", ast.Load()
                                ),
                                [
                                    ast.Call(
                                        ast.Attribute(
                                            ast.Name("req", ast.Load()), "json", ast.Load()
                                        ),
                                        [],
                                        [],
                                    )
                                ],
                                [],
                            )
                        )
                    )
                    arg_exprs.append(ast.Name(tmp_m, ast.Load()))
                elif arg.arg in pnames:
                    inner_t = at or _opt_inner_ann(arg.annotation)
                    getter = "path_int" if inner_t == "int" else "path_str"
                    is_none_def = isinstance(def_val, ast.Constant) and def_val.value is None
                    dflt_e: ast.expr = (
                        def_val
                        if (def_val is not None and not is_none_def)
                        else (ast.Constant(0) if inner_t == "int" else ast.Constant(""))
                    )
                    arg_exprs.append(
                        ast.Call(
                            ast.Attribute(ast.Name("req", ast.Load()), getter, ast.Load()),
                            [ast.Constant(arg.arg), dflt_e],
                            [],
                        )
                    )
                else:
                    inner_t = at or _opt_inner_ann(arg.annotation)
                    getter = "query_int" if inner_t == "int" else "query_str"
                    is_none_def = isinstance(def_val, ast.Constant) and def_val.value is None
                    dflt_q: ast.expr = (
                        def_val
                        if (def_val is not None and not is_none_def)
                        else (ast.Constant(0) if inner_t == "int" else ast.Constant(""))
                    )
                    arg_exprs.append(
                        ast.Call(
                            ast.Attribute(ast.Name("req", ast.Load()), getter, ast.Load()),
                            [ast.Constant(arg.arg), dflt_q],
                            [],
                        )
                    )
            call_expr = ast.Call(ast.Name(fn_node.name, ast.Load()), arg_exprs, [])
            # Strip trailing `Depends(...)` defaults; widen `Request = None` to Optional.
            while fn_node.args.defaults:
                last_def = fn_node.args.defaults[-1]
                if (
                    isinstance(last_def, ast.Call)
                    and isinstance(last_def.func, ast.Name)
                    and last_def.func.id == "Depends"
                ):
                    fn_node.args.defaults.pop()
                else:
                    break
            nd = len(fn_node.args.defaults)
            na = len(fn_node.args.args)
            for di in range(nd):
                a_node = fn_node.args.args[na - nd + di]
                dv_node = fn_node.args.defaults[di]
                if (
                    isinstance(dv_node, ast.Constant)
                    and dv_node.value is None
                    and _ann_name(a_node.annotation) == "Request"
                ):
                    a_node.annotation = ast.Subscript(
                        ast.Name("Optional", ast.Load()),
                        ast.Name("Request", ast.Load()),
                        ast.Load(),
                    )
            wrapped = _wrap_return_expr(call_expr, fn_node.returns, model_names)
            # Keep user handler typed as-is and wrap at dispatch call site; also merge any
            # cookies/status set on injected `Response` params (e.g. `api_login` / `api_logout`).
            case_body: list[ast.stmt] = [*setup_stmts]
            if resp_tmps or (route_status and route_status != 200):
                resp_var = f"_out_{rid}"
                case_body.append(
                    ast.AnnAssign(
                        target=ast.Name(resp_var, ast.Store()),
                        annotation=ast.Name("Response", ast.Load()),
                        value=wrapped,
                        simple=1,
                    )
                )
                for rtmp in resp_tmps:
                    case_body.append(
                        ast.For(
                            target=ast.Name("_ck", ast.Store()),
                            iter=ast.Attribute(
                                ast.Name(rtmp, ast.Load()), "set_cookies", ast.Load()
                            ),
                            body=[
                                ast.Expr(
                                    ast.Call(
                                        ast.Attribute(
                                            ast.Attribute(
                                                ast.Name(resp_var, ast.Load()),
                                                "set_cookies",
                                                ast.Load(),
                                            ),
                                            "append",
                                            ast.Load(),
                                        ),
                                        [ast.Name("_ck", ast.Load())],
                                        [],
                                    )
                                )
                            ],
                            orelse=[],
                        )
                    )
                if route_status and route_status != 200:
                    case_body.append(
                        ast.If(
                            test=ast.Compare(
                                ast.Attribute(
                                    ast.Name(resp_var, ast.Load()), "status_code", ast.Load()
                                ),
                                [ast.Eq()],
                                [ast.Constant(200)],
                            ),
                            body=[
                                ast.Assign(
                                    targets=[
                                        ast.Attribute(
                                            ast.Name(resp_var, ast.Load()),
                                            "status_code",
                                            ast.Store(),
                                        )
                                    ],
                                    value=ast.Constant(route_status),
                                )
                            ],
                            orelse=[],
                        )
                    )
                case_body.append(ast.Return(value=ast.Name(resp_var, ast.Load())))
            else:
                case_body.append(ast.Return(value=wrapped))
            dispatch_body.append(
                ast.If(
                    test=ast.Compare(
                        ast.Name("handler_id", ast.Load()), [ast.Eq()], [ast.Constant(rid)]
                    ),
                    body=case_body,
                    orelse=[],
                )
            )
        dispatch_body.append(
            ast.Return(
                value=ast.Call(
                    ast.Name("JSONResponse", ast.Load()),
                    [ast.Constant('{"detail": "Not Found"}'), ast.Constant(404)],
                    [],
                )
            )
        )
        sub_cls = ast.ClassDef(
            name=sub_cls_name,
            bases=[ast.Name("FastAPI", ast.Load())],
            keywords=[],
            body=[
                ast.FunctionDef(
                    name="_dispatch_route",
                    args=ast.arguments(
                        posonlyargs=[],
                        args=[
                            ast.arg(arg="self"),
                            ast.arg(arg="handler_id", annotation=ast.Name("int", ast.Load())),
                            ast.arg(arg="req", annotation=ast.Name("Request", ast.Load())),
                        ],
                        vararg=None,
                        kwonlyargs=[],
                        kw_defaults=[],
                        kwarg=None,
                        defaults=[],
                    ),
                    body=dispatch_body,
                    decorator_list=[],
                    returns=ast.Name("Response", ast.Load()),
                )
            ],
            decorator_list=[],
        )
        ast.fix_missing_locations(sub_cls)

        # Insert subclass and replace `app = FastAPI(...)` + append `app.add_route(...)`.
        reg_stmts: list[ast.stmt] = [
            ast.Expr(
                ast.Call(
                    ast.Attribute(ast.Name(app_nm, ast.Load()), "add_route", ast.Load()),
                    [ast.Constant(method), ast.Constant(pattern), ast.Constant(rid)],
                    [],
                )
            )
            for rid, method, pattern, _rstatus, _fn in entries
        ]
        rebuilt: list[ast.stmt] = []
        inserted_cls = False
        for st in tree.body:
            if (
                isinstance(st, ast.Expr)
                and isinstance(st.value, ast.Call)
                and isinstance(st.value.func, ast.Attribute)
                and isinstance(st.value.func.value, ast.Name)
                and st.value.func.value.id == app_nm
                and st.value.func.attr == "add_middleware"
            ):
                # CORS wildcard headers are emitted by FastAPI runtime; normalize call signature.
                st.value.args = [ast.Constant(0)]
                st.value.keywords = []
                rebuilt.append(st)
                continue
            if (
                isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Name)
                and st.targets[0].id == app_nm
                and isinstance(st.value, ast.Call)
                and isinstance(st.value.func, ast.Name)
                and st.value.func.id == "FastAPI"
            ):
                if not inserted_cls:
                    rebuilt.append(sub_cls)
                    inserted_cls = True
                st.value.func = ast.Name(sub_cls_name, ast.Load())
                rebuilt.append(st)
                rebuilt.extend(reg_stmts)
            else:
                rebuilt.append(st)
        tree.body = rebuilt
        ast.fix_missing_locations(tree)
