"""Opt-in `--compat` AST normalization pass (strict static output, zero Any)."""

from __future__ import annotations

import ast
import copy
import re
from pathlib import Path

_STDLIB_DIR = Path(__file__).resolve().parents[1] / "stdlib_py"
_STDLIB_MOD_PREFIXES: tuple[str, ...] = tuple(
    f"mod_{p.stem.replace('__', '_d')}__"
    for p in sorted(_STDLIB_DIR.iterdir())
    if p.name not in ("__pycache__", "__init__.py")
)


def _is_stdlib_mod_sym(name: str) -> bool:
    """Return True iff `name` belongs to a built-in `stdlib_py` module."""
    return name.startswith(_STDLIB_MOD_PREFIXES)


def _rewrite_object_ann_to_any(tree: ast.Module) -> None:
    """In `--compat`, rewrite `object` inside type annotations to `Any`."""
    changed = False

    class _ObjAnn(ast.NodeTransformer):
        def visit_Name(self, node: ast.Name) -> ast.AST:
            nonlocal changed
            if node.id == "object" and isinstance(node.ctx, ast.Load):
                changed = True
                return ast.copy_location(ast.Name(id="Any", ctx=ast.Load()), node)
            return node

    rw = _ObjAnn()
    for nd in ast.walk(tree):
        if isinstance(nd, ast.AnnAssign) or (isinstance(nd, ast.arg) and nd.annotation is not None):
            assert nd.annotation is not None
            nd.annotation = rw.visit(nd.annotation)
        elif isinstance(nd, ast.FunctionDef) and nd.returns is not None:
            nd.returns = rw.visit(nd.returns)
    if changed:
        has_any = any(
            isinstance(s, ast.ImportFrom)
            and s.module == "typing"
            and any(a.name == "Any" for a in s.names)
            for s in tree.body
        )
        if not has_any:
            ins_idx = 0
            while ins_idx < len(tree.body) and (
                (
                    isinstance(tree.body[ins_idx], ast.Expr)
                    and isinstance(getattr(tree.body[ins_idx], "value", None), ast.Constant)
                )
                or (
                    isinstance(tree.body[ins_idx], ast.ImportFrom)
                    and getattr(tree.body[ins_idx], "module", None) == "__future__"
                )
            ):
                ins_idx += 1
            tree.body.insert(
                ins_idx,
                ast.ImportFrom(
                    module="typing",
                    names=[ast.alias(name="Any", asname=None)],
                    level=0,
                ),
            )


def _fold_platform_ifexp_class_consts(tree: ast.Module, target: str) -> None:
    """Fold constant/platform ternary expressions in class constants for the target ABI."""
    is_win = target == "win64"
    is_linux = target == "linux64"

    def _str_const(expr: ast.expr) -> str | None:
        if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
            return expr.value
        if (
            isinstance(expr, ast.Attribute)
            and expr.attr == "platform"
            and isinstance(expr.value, ast.Name)
            and expr.value.id == "sys"
        ) or (isinstance(expr, ast.Name) and expr.id == "mod_sys__platform"):
            return "win32" if is_win else ("linux" if is_linux else None)
        return None

    def _eval_plat(expr: ast.expr) -> bool | None:
        if (
            isinstance(expr, ast.Call)
            and isinstance(expr.func, ast.Attribute)
            and expr.func.attr == "startswith"
            and len(expr.args) == 1
            and isinstance(expr.args[0], ast.Constant)
            and isinstance(expr.args[0].value, str)
        ):
            lhs = _str_const(expr.func.value)
            if lhs is not None:
                return lhs.startswith(expr.args[0].value)
        if (
            isinstance(expr, ast.Compare)
            and len(expr.ops) == 1
            and isinstance(expr.ops[0], ast.Eq)
            and len(expr.comparators) == 1
            and isinstance(expr.comparators[0], ast.Constant)
            and isinstance(expr.comparators[0].value, str)
        ):
            lhs = _str_const(expr.left)
            if lhs is not None:
                return lhs == expr.comparators[0].value
        return None

    def _fold(expr: ast.expr) -> ast.expr:
        if isinstance(expr, ast.IfExp):
            cond = _eval_plat(expr.test)
            if cond is not None:
                return _fold(expr.body if cond else expr.orelse)
        return expr

    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        for mem in cls.body:
            if isinstance(mem, ast.Assign) and isinstance(mem.value, ast.IfExp):
                folded = _fold(mem.value)
                if folded is not mem.value:
                    ast.copy_location(folded, mem.value)
                    mem.value = folded

    def _fold_top_if(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        for st in stmts:
            if isinstance(st, ast.If):
                cond = _eval_plat(st.test)
                if cond is True:
                    out.extend(_fold_top_if(st.body))
                    continue
                if cond is False:
                    out.extend(_fold_top_if(st.orelse))
                    continue
            out.append(st)
        return out

    tree.body = _fold_top_if(tree.body)


def _split_json_default_loaders(tree: ast.Module) -> None:
    """Specialize `(path, default)` JSON loader helpers called with `{}` vs `[]`."""
    import copy

    def _infer_expr_ann(expr: ast.expr, local_str_vars: set[str]) -> str | None:
        if isinstance(expr, ast.Constant):
            if isinstance(expr.value, bool):
                return "bool"
            if isinstance(expr.value, int):
                return "int"
            if isinstance(expr.value, float):
                return "float"
            if isinstance(expr.value, str):
                return "str"
        if isinstance(expr, ast.List) and expr.elts:
            etys = {_infer_expr_ann(e, local_str_vars) for e in expr.elts}
            if len(etys) == 1:
                only = next(iter(etys))
                if only is not None:
                    return f"list[{only}]"
            return "list[Any]"
        if (
            isinstance(expr, ast.Call)
            and isinstance(expr.func, ast.Attribute)
            and expr.func.attr
            in ("strip", "lower", "upper", "abspath", "realpath", "basename", "dirname")
        ):
            return "str"
        if (
            isinstance(expr, ast.Call)
            and isinstance(expr.func, ast.Name)
            and expr.func.id
            in (
                "str",
                "mod_os__path__abspath",
                "mod_os__path__realpath",
                "mod_os__path__basename",
                "mod_os__path__dirname",
            )
        ):
            return "str"
        if isinstance(expr, ast.BoolOp) and isinstance(expr.op, ast.Or) and expr.values:
            vtys = {_infer_expr_ann(v, local_str_vars) for v in expr.values}
            if len(vtys) == 1:
                return next(iter(vtys))
        if isinstance(expr, ast.Name) and expr.id in local_str_vars:
            return "str"
        return None

    def _is_json_load_call(node: ast.AST) -> bool:
        if not isinstance(node, ast.Call):
            return False
        if isinstance(node.func, ast.Name) and node.func.id == "mod_json__load":
            return True
        return (
            isinstance(node.func, ast.Attribute)
            and node.func.attr == "load"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id in ("json", "mod_json")
        )

    def _replace_default_ret(stmts: list[ast.stmt], def_name: str, is_dict: bool) -> None:
        for nd in ast.walk(ast.Module(body=stmts, type_ignores=[])):
            if (
                isinstance(nd, ast.Return)
                and isinstance(nd.value, ast.Name)
                and nd.value.id == def_name
            ):
                rep: ast.expr = (
                    ast.Dict(keys=[], values=[])
                    if is_dict
                    else ast.List(elts=[], ctx=ast.Load())
                )
                ast.copy_location(rep, nd.value)
                nd.value = rep

    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        loader_fns: dict[str, tuple[ast.FunctionDef, bool, str]] = {}
        for mem in cls.body:
            if not isinstance(mem, ast.FunctionDef) or mem.args.vararg or mem.args.kwarg:
                continue
            is_static = any(
                isinstance(d, ast.Name) and d.id == "staticmethod" for d in mem.decorator_list
            )
            params = mem.args.args
            if is_static and len(params) == 2:
                def_name = params[1].arg
            elif not is_static and len(params) == 3 and params[0].arg == "self":
                def_name = params[2].arg
            else:
                continue
            has_load = any(_is_json_load_call(nd) for nd in ast.walk(mem))
            has_ret_def = any(
                isinstance(nd, ast.Return)
                and isinstance(nd.value, ast.Name)
                and nd.value.id == def_name
                for nd in ast.walk(mem)
            )
            if has_load and has_ret_def:
                loader_fns[mem.name] = (mem, is_static, def_name)
        if not loader_fns:
            continue

        # Collect usage hints for `self.<attr>` across the class.
        dict_val_hints: dict[str, set[str]] = {}
        list_elem_hints: dict[str, set[str]] = {}
        for mem in cls.body:
            if not isinstance(mem, ast.FunctionDef):
                continue
            str_vars: set[str] = {
                a.arg
                for a in (*mem.args.posonlyargs, *mem.args.args, *mem.args.kwonlyargs)
                if isinstance(a.annotation, ast.Name) and a.annotation.id == "str"
            }
            for st in ast.walk(mem):
                if (
                    isinstance(st, ast.Assign)
                    and len(st.targets) == 1
                    and isinstance(st.targets[0], ast.Name)
                    and _infer_expr_ann(st.value, str_vars) == "str"
                ):
                    str_vars.add(st.targets[0].id)
            for nd in ast.walk(mem):
                if isinstance(nd, ast.Assign):
                    for tgt in nd.targets:
                        if (
                            isinstance(tgt, ast.Subscript)
                            and isinstance(tgt.value, ast.Attribute)
                            and isinstance(tgt.value.value, ast.Name)
                            and tgt.value.value.id == "self"
                        ):
                            vh = _infer_expr_ann(nd.value, str_vars)
                            if vh is not None:
                                dict_val_hints.setdefault(tgt.value.attr, set()).add(vh)
                elif (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Attribute)
                    and nd.func.attr == "append"
                    and len(nd.args) == 1
                    and isinstance(nd.func.value, ast.Attribute)
                    and isinstance(nd.func.value.value, ast.Name)
                    and nd.func.value.value.id == "self"
                ):
                    eh = _infer_expr_ann(nd.args[0], str_vars)
                    if eh is not None:
                        list_elem_hints.setdefault(nd.func.value.attr, set()).add(eh)

        clones: list[ast.FunctionDef] = []
        rewritten_origs: set[str] = set()
        used_names: set[str] = {m.name for m in cls.body if isinstance(m, ast.FunctionDef)}
        for nd in ast.walk(cls):
            if not isinstance(nd, ast.Assign) or len(nd.targets) != 1:
                continue
            tgt = nd.targets[0]
            if not (
                isinstance(tgt, ast.Attribute)
                and isinstance(tgt.value, ast.Name)
                and tgt.value.id == "self"
                and isinstance(nd.value, ast.Call)
                and not nd.value.keywords
                and len(nd.value.args) == 2
                and isinstance(nd.value.func, ast.Attribute)
                and isinstance(nd.value.func.value, ast.Name)
                and nd.value.func.value.id in ("self", "cls", cls.name)
                and nd.value.func.attr in loader_fns
            ):
                continue
            def_arg = nd.value.args[1]
            is_dict = isinstance(def_arg, ast.Dict) and not def_arg.keys
            is_list = isinstance(def_arg, ast.List) and not def_arg.elts
            if not (is_dict or is_list):
                continue
            fn_orig, is_static, def_name = loader_fns[nd.value.func.attr]
            attr = tgt.attr
            if is_dict:
                vh_set = dict_val_hints.get(attr, set())
                val_ty = next(iter(vh_set)) if len(vh_set) == 1 else "Any"
                ret_ann = f"dict[str, {val_ty}]"
            else:
                eh_set = list_elem_hints.get(attr, set())
                elem_ty = next(iter(eh_set)) if len(eh_set) == 1 else "Any"
                ret_ann = f"list[{elem_ty}]"
            cname = f"{fn_orig.name}__{attr}"
            if cname in used_names:
                continue
            used_names.add(cname)
            clone = copy.deepcopy(fn_orig)
            clone.name = cname
            clone.args.args = clone.args.args[:-1]
            if clone.args.defaults:
                clone.args.defaults = clone.args.defaults[:-1]
            _replace_default_ret(clone.body, def_name, is_dict)
            clone.returns = ast.parse(ret_ann, mode="eval").body
            clones.append(clone)
            rewritten_origs.add(fn_orig.name)
            nd.value.func.attr = cname
            nd.value.args = [nd.value.args[0]]
        unused_orig: set[str] = set()
        for orig_name in rewritten_origs:
            still_used = any(
                (isinstance(nd, ast.Attribute) and nd.attr == orig_name)
                or (isinstance(nd, ast.Name) and nd.id == orig_name)
                for nd in ast.walk(tree)
            )
            if not still_used:
                unused_orig.add(orig_name)
        if unused_orig:
            cls.body = [
                m
                for m in cls.body
                if not (isinstance(m, ast.FunctionDef) and m.name in unused_orig)
            ]
        cls.body.extend(clones)

    # Also annotate parameterless helpers returning `mod_json__load(...)` + `[]` as `list[Any]`
    # (or `list[dict[str, Any]]` when callers insert/append dicts).
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        for mem in cls.body:
            if not isinstance(mem, ast.FunctionDef) or mem.returns is not None:
                continue
            has_load = any(_is_json_load_call(nd) for nd in ast.walk(mem))
            has_empty_list = any(
                isinstance(nd, ast.Return)
                and isinstance(nd.value, ast.List)
                and not nd.value.elts
                for nd in ast.walk(mem)
            )
            if not (has_load and has_empty_list):
                continue
            bound_attrs = [
                nd.targets[0].attr
                for nd in ast.walk(cls)
                if isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Attribute)
                and isinstance(nd.targets[0].value, ast.Name)
                and nd.targets[0].value.id == "self"
                and isinstance(nd.value, ast.Call)
                and isinstance(nd.value.func, ast.Attribute)
                and isinstance(nd.value.func.value, ast.Name)
                and nd.value.func.value.id == "self"
                and nd.value.func.attr == mem.name
            ]
            if not bound_attrs:
                continue
            attr_set = set(bound_attrs)
            local_dicts: set[str] = set()
            for fn2 in cls.body:
                if not isinstance(fn2, ast.FunctionDef):
                    continue
                for nd in ast.walk(fn2):
                    if (
                        isinstance(nd, ast.Assign)
                        and len(nd.targets) == 1
                        and isinstance(nd.targets[0], ast.Name)
                        and isinstance(nd.value, ast.Dict)
                    ):
                        local_dicts.add(nd.targets[0].id)
            inserts_dict = any(
                isinstance(nd, ast.Call)
                and isinstance(nd.func, ast.Attribute)
                and nd.func.attr in ("insert", "append")
                and isinstance(nd.func.value, ast.Attribute)
                and isinstance(nd.func.value.value, ast.Name)
                and nd.func.value.value.id == "self"
                and nd.func.value.attr in attr_set
                and any(
                    isinstance(a, ast.Dict)
                    or (isinstance(a, ast.Name) and a.id in local_dicts)
                    for a in nd.args
                )
                for nd in ast.walk(cls)
            )
            ret_spec = "list[dict[str, Any]]" if inserts_dict else "list[Any]"
            mem.returns = ast.parse(ret_spec, mode="eval").body


def _lower_event_dict_queue(tree: ast.Module) -> None:
    """Lower `queue.Queue` carrying constant-key event dicts into a typed `_PyfasmEventQueue`."""
    str_dict_q_attrs: set[str] = {
        nd.target.attr
        for nd in ast.walk(tree)
        if isinstance(nd, ast.AnnAssign)
        and isinstance(nd.target, ast.Attribute)
        and isinstance(nd.annotation, ast.Name)
        and nd.annotation.id == "_PyfasmStrDictQueue"
    }
    queue_attrs: set[str] = set()
    event_dicts: list[ast.Dict] = []
    for nd in ast.walk(tree):
        if (
            isinstance(nd, ast.Call)
            and len(nd.args) == 1
            and not nd.keywords
            and isinstance(nd.args[0], ast.Dict)
            and nd.args[0].keys
            and all(
                isinstance(k, ast.Constant) and isinstance(k.value, str) for k in nd.args[0].keys
            )
            and isinstance(nd.func, ast.Attribute)
            and nd.func.attr in ("put", "put_nowait")
            and isinstance(nd.func.value, ast.Attribute)
            and nd.func.value.attr not in str_dict_q_attrs
        ):
            queue_attrs.add(nd.func.value.attr)
            event_dicts.append(nd.args[0])
    if not queue_attrs:
        return

    # Collect known class names and local type hints across functions that call `.put({...})`.
    class_names: set[str] = {
        st.name for st in tree.body if isinstance(st, ast.ClassDef)
    }
    var_hints: dict[str, str] = {}
    for nd in ast.walk(tree):
        if isinstance(nd, ast.AnnAssign) and isinstance(nd.target, ast.Name):
            if isinstance(nd.annotation, ast.Name) and nd.annotation.id in (
                "str",
                "int",
                "float",
                "bool",
                *class_names,
            ):
                var_hints[nd.target.id] = nd.annotation.id
        elif (
            isinstance(nd, ast.Assign)
            and len(nd.targets) == 1
            and isinstance(nd.targets[0], ast.Name)
        ):
            vn = nd.targets[0].id
            val = nd.value
            if (
                isinstance(val, ast.Call)
                and isinstance(val.func, ast.Name)
                and val.func.id in ("int", "max", "len")
            ):
                var_hints[vn] = "int"
            elif (
                isinstance(val, ast.Call)
                and isinstance(val.func, ast.Attribute)
                and val.func.attr == "is_set"
            ):
                var_hints[vn] = "bool"
            elif isinstance(val, ast.BinOp) and isinstance(val.op, ast.Sub):
                var_hints[vn] = "float"

    def _infer_val_ty(expr: ast.expr, key: str) -> str:
        if isinstance(expr, ast.Constant):
            if isinstance(expr.value, bool):
                return "bool"
            if isinstance(expr.value, int):
                return "int"
            if isinstance(expr.value, float):
                return "float"
            if isinstance(expr.value, str):
                return "str"
        if isinstance(expr, ast.JoinedStr):
            return "str"
        if isinstance(expr, ast.Call):
            if isinstance(expr.func, ast.Name):
                if expr.func.id in ("int", "max", "min", "len"):
                    return "int"
                if expr.func.id in ("float", "round"):
                    return "float"
                if expr.func.id == "bool":
                    return "bool"
                if expr.func.id == "str":
                    return "str"
            if isinstance(expr.func, ast.Attribute) and expr.func.attr == "is_set":
                return "bool"
        if isinstance(expr, ast.Name):
            if expr.id in var_hints:
                return var_hints[expr.id]
            low = expr.id.lower()
            if "count" in low or "total" in low or "idx" in low or "speed" in low:
                return "int"
            if "elapsed" in low or "time" in low:
                return "float"
            if "path" in low or "msg" in low or "message" in low:
                return "str"
        # Fallback check from `ev["key"]` consumers in the same file.
        for cnd in ast.walk(tree):
            if (
                isinstance(cnd, ast.AnnAssign)
                and isinstance(cnd.value, ast.Subscript)
                and isinstance(cnd.value.slice, ast.Constant)
                and cnd.value.slice.value == key
                and isinstance(cnd.annotation, ast.Name)
                and cnd.annotation.id in class_names
            ):
                return cnd.annotation.id
        return "str"

    # Also inspect `ev_var = self.<q>.get_nowait()` to discover any consumer type hints.
    field_types: dict[str, str] = {}
    for d in event_dicts:
        for k, v in zip(d.keys, d.values, strict=True):
            assert isinstance(k, ast.Constant) and isinstance(k.value, str)
            kn = k.value
            vt = _infer_val_ty(v, kn)
            if kn not in field_types:
                field_types[kn] = vt
            elif field_types[kn] != vt and {field_types[kn], vt} == {"int", "float"}:
                field_types[kn] = "float"

    def _default_for(ty: str) -> str:
        if ty == "int":
            return "0"
        if ty == "float":
            return "0.0"
        if ty == "bool":
            return "False"
        if ty == "str":
            return '""'
        return "None"

    def _ann_for(ty: str) -> str:
        if ty in ("int", "float", "bool", "str"):
            return ty
        return f"{ty} | None"

    # Avoid colliding with keywords/builtins? Keep exact field names via `_ev_` prefix.
    field_list = sorted(field_types.items())
    ev_cls = "_PyfasmQueueEvent"
    q_cls = "_PyfasmEventQueue"
    ann_lines = [f"    _f_{k}: {_ann_for(t)}" for k, t in field_list]
    param_lines = [f"        _f_{k}: {_ann_for(t)} = {_default_for(t)}," for k, t in field_list]
    assign_lines = [f"        self._f_{k} = _f_{k}" for k, _ in field_list]
    helper_src = (
        f"class {ev_cls}:\n"
        + "\n".join(ann_lines)
        + "\n\n"
        + "    def __init__(\n"
        + "        self,\n"
        + "\n".join(param_lines)
        + "\n    ) -> None:\n"
        + "\n".join(assign_lines)
        + "\n\n\n"
        + f"class {q_cls}:\n"
        + f"    items: list[{ev_cls}]\n"
        + "    maxsize: int\n\n"
        + "    def __init__(self, maxsize: int = 0) -> None:\n"
        + "        self.items = []\n"
        + "        self.maxsize = maxsize\n\n"
        + f"    def put(self, item: {ev_cls}) -> None:\n"
        + "        self.items.append(item)\n\n"
        + f"    def put_nowait(self, item: {ev_cls}) -> None:\n"
        + "        self.items.append(item)\n\n"
        + f"    def get_nowait(self) -> {ev_cls}:\n"
        + "        if len(self.items) == 0:\n"
        + '            raise IndexError("queue is empty")\n'
        + "        return self.items.pop(0)\n\n"
        + f"    def get(self) -> {ev_cls}:\n"
        + "        return self.get_nowait()\n\n"
        + "    def empty(self) -> bool:\n"
        + "        return len(self.items) == 0\n\n"
        + "    def full(self) -> bool:\n"
        + "        return self.maxsize > 0 and len(self.items) >= self.maxsize\n\n"
        + "    def qsize(self) -> int:\n"
        + "        return len(self.items)\n"
    )
    helper_nodes = ast.parse(helper_src).body

    # Rewrite constructors & parameter annotations for matching queue attributes.
    for nd in ast.walk(tree):
        if isinstance(nd, ast.FunctionDef):
            for arg in (*nd.args.posonlyargs, *nd.args.args, *nd.args.kwonlyargs):
                if (
                    arg.arg in queue_attrs
                    and isinstance(arg.annotation, ast.Name)
                    and arg.annotation.id == "mod_queue__Queue"
                ):
                    arg.annotation = ast.copy_location(
                        ast.Name(id=q_cls, ctx=ast.Load()), arg.annotation
                    )
        elif (
            isinstance(nd, ast.Assign)
            and len(nd.targets) == 1
            and isinstance(nd.targets[0], ast.Attribute)
            and nd.targets[0].attr in queue_attrs
            and isinstance(nd.value, ast.Call)
            and isinstance(nd.value.func, ast.Name)
            and nd.value.func.id == "mod_queue__Queue"
        ):
            nd.value.func = ast.copy_location(ast.Name(id=q_cls, ctx=ast.Load()), nd.value.func)

    # Rewrite `.put({...})` calls.
    for nd in ast.walk(tree):
        if (
            isinstance(nd, ast.Call)
            and len(nd.args) == 1
            and not nd.keywords
            and isinstance(nd.args[0], ast.Dict)
            and isinstance(nd.func, ast.Attribute)
            and nd.func.attr in ("put", "put_nowait")
            and isinstance(nd.func.value, ast.Attribute)
            and nd.func.value.attr in queue_attrs
        ):
            d = nd.args[0]
            kws = [
                ast.keyword(arg=f"_f_{k.value}", value=v)
                for k, v in zip(d.keys, d.values, strict=True)
                if isinstance(k, ast.Constant) and isinstance(k.value, str)
            ]
            nd.args = [
                ast.copy_location(
                    ast.Call(func=ast.Name(id=ev_cls, ctx=ast.Load()), args=[], keywords=kws),
                    d,
                )
            ]

    # Rewrite consumer `ev = self.<q>.get_nowait()` reads (`ev.get("k"[, d])` and `ev["k"]`).
    for nd in ast.walk(tree):
        if not isinstance(nd, ast.FunctionDef):
            continue
        ev_vars: set[str] = set()
        for sub in ast.walk(nd):
            if (
                isinstance(sub, ast.Assign)
                and len(sub.targets) == 1
                and isinstance(sub.targets[0], ast.Name)
                and isinstance(sub.value, ast.Call)
                and isinstance(sub.value.func, ast.Attribute)
                and sub.value.func.attr in ("get_nowait", "get")
                and isinstance(sub.value.func.value, ast.Attribute)
                and sub.value.func.value.attr in queue_attrs
            ):
                ev_vars.add(sub.targets[0].id)
        if not ev_vars:
            continue

        class _EvReader(ast.NodeTransformer):
            def __init__(self, vars_set: set[str]) -> None:
                self._vars = vars_set

            def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
                self.generic_visit(node)
                if (
                    isinstance(node.value, ast.Name)
                    and node.value.id in self._vars
                    and isinstance(node.slice, ast.Constant)
                    and isinstance(node.slice.value, str)
                    and node.slice.value in field_types
                ):
                    return ast.copy_location(
                        ast.Attribute(
                            value=node.value,
                            attr=f"_f_{node.slice.value}",
                            ctx=node.ctx,
                        ),
                        node,
                    )
                return node

            def visit_Call(self, node: ast.Call) -> ast.AST:
                self.generic_visit(node)
                if (
                    isinstance(node.func, ast.Attribute)
                    and node.func.attr == "get"
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id in self._vars
                    and 1 <= len(node.args) <= 2
                    and not node.keywords
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)
                    and node.args[0].value in field_types
                ):
                    return ast.copy_location(
                        ast.Attribute(
                            value=node.func.value,
                            attr=f"_f_{node.args[0].value}",
                            ctx=ast.Load(),
                        ),
                        node,
                    )
                return node

        _EvReader(ev_vars).visit(nd)

    insert_idx = 0
    while insert_idx < len(tree.body) and isinstance(
        tree.body[insert_idx], (ast.Import, ast.ImportFrom)
    ):
        insert_idx += 1
    tree.body[insert_idx:insert_idx] = helper_nodes


def _relax_inconsistent_dict_annotations(tree: ast.Module) -> None:
    """Relax `self.x: list[dict[str, T]]` when appended literals violate `T`."""
    num_fns = {
        "uniform", "random", "randint", "randrange", "gauss", "int", "float",
        "round", "len", "abs", "min", "max", "sum", "sqrt", "sin", "cos",
    }

    def _tail(func: ast.expr) -> str:
        if isinstance(func, ast.Name):
            return func.id.rsplit("__", 1)[-1]
        if isinstance(func, ast.Attribute):
            return func.attr
        return ""

    def _kind(expr: ast.expr, str_lists: set[str]) -> str | None:
        if isinstance(expr, ast.Constant):
            if isinstance(expr.value, str):
                return "str"
            if isinstance(expr.value, bool):
                return "bool"
            if isinstance(expr.value, (int, float)):
                return "num"
        if isinstance(expr, ast.JoinedStr):
            return "str"
        if isinstance(expr, ast.UnaryOp) and isinstance(expr.operand, ast.Constant):
            return _kind(expr.operand, str_lists)
        if isinstance(expr, ast.Call):
            tail = _tail(expr.func)
            if tail in num_fns:
                return "num"
            if tail == "str":
                return "str"
            if (
                tail == "choice"
                and len(expr.args) == 1
                and isinstance(expr.args[0], ast.Name)
                and expr.args[0].id in str_lists
            ):
                return "str"
        return None

    def _elem_prim(ann: ast.expr) -> str | None:
        # Matches `List[Dict[str, T]]` / `list[dict[str, T]]`.
        if not (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and ann.value.id in ("List", "list")
        ):
            return None
        inner = ann.slice
        if not (
            isinstance(inner, ast.Subscript)
            and isinstance(inner.value, ast.Name)
            and inner.value.id in ("Dict", "dict")
            and isinstance(inner.slice, ast.Tuple)
            and len(inner.slice.elts) == 2
            and isinstance(inner.slice.elts[0], ast.Name)
            and inner.slice.elts[0].id == "str"
            and isinstance(inner.slice.elts[1], ast.Name)
            and inner.slice.elts[1].id in ("float", "int", "str", "bool")
        ):
            return None
        return inner.slice.elts[1].id

    def _compatible(decl: str, kind: str) -> bool:
        if decl in ("float", "int"):
            return kind == "num"
        if decl == "bool":
            return kind == "bool"
        return kind == "str"

    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef) or _is_stdlib_mod_sym(cls.name):
            continue
        decls: dict[str, tuple[ast.AnnAssign, str]] = {}
        for nd in ast.walk(cls):
            if (
                isinstance(nd, ast.AnnAssign)
                and isinstance(nd.target, ast.Attribute)
                and isinstance(nd.target.value, ast.Name)
                and nd.target.value.id == "self"
            ):
                prim = _elem_prim(nd.annotation)
                if prim is not None:
                    decls[nd.target.attr] = (nd, prim)
        if not decls:
            continue
        violated: set[str] = set()
        for fn in cls.body:
            if not isinstance(fn, ast.FunctionDef):
                continue
            str_lists: set[str] = {
                st.targets[0].id
                for st in ast.walk(fn)
                if isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Name)
                and isinstance(st.value, ast.List)
                and any(
                    isinstance(e, ast.Constant) and isinstance(e.value, str)
                    for e in st.value.elts
                )
            }
            for nd in ast.walk(fn):
                if not (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Attribute)
                    and nd.func.attr in ("append", "insert")
                    and isinstance(nd.func.value, ast.Attribute)
                    and isinstance(nd.func.value.value, ast.Name)
                    and nd.func.value.value.id == "self"
                    and nd.func.value.attr in decls
                    and nd.args
                    and isinstance(nd.args[-1], ast.Dict)
                ):
                    continue
                f_name = nd.func.value.attr
                decl_ty = decls[f_name][1]
                for v in nd.args[-1].values:
                    k = _kind(v, str_lists)
                    if k is not None and not _compatible(decl_ty, k):
                        violated.add(f_name)
                        break
        for f_name in violated:
            ann_nd = decls[f_name][0]
            ann_nd.annotation = ast.copy_location(
                ast.Subscript(
                    value=ast.Name(id="list", ctx=ast.Load()),
                    slice=ast.Name(id="dict", ctx=ast.Load()),
                    ctx=ast.Load(),
                ),
                ann_nd.annotation,
            )
            # Drop now-stale local `x: list[dict[str, T]] = []` copies of this field.
            for fn in cls.body:
                if not isinstance(fn, ast.FunctionDef):
                    continue
                for nd in ast.walk(fn):
                    if (
                        isinstance(nd, ast.Assign)
                        and len(nd.targets) == 1
                        and isinstance(nd.targets[0], ast.Attribute)
                        and isinstance(nd.targets[0].value, ast.Name)
                        and nd.targets[0].value.id == "self"
                        and nd.targets[0].attr == f_name
                        and isinstance(nd.value, ast.Name)
                    ):
                        src_nm = nd.value.id
                        for sub in ast.walk(fn):
                            if (
                                isinstance(sub, ast.AnnAssign)
                                and isinstance(sub.target, ast.Name)
                                and sub.target.id == src_nm
                                and _elem_prim(sub.annotation) is not None
                            ):
                                sub.annotation = ast.Subscript(
                                    value=ast.Name(id="list", ctx=ast.Load()),
                                    slice=ast.Name(id="dict", ctx=ast.Load()),
                                    ctx=ast.Load(),
                                )
    ast.fix_missing_locations(tree)


def _lower_readline_seek_zero(tree: ast.Module) -> None:
    """In `--compat`, lower `hdr = f.readline(); f.seek(0)` inside `with open(...) as f:`."""
    counter = [0]

    def _rw_block(stmts: list[ast.stmt]) -> None:
        for st in stmts:
            if isinstance(st, ast.With) and len(st.items) == 1:
                wi = st.items[0]
                if (
                    isinstance(wi.optional_vars, ast.Name)
                    and isinstance(wi.context_expr, ast.Call)
                    and isinstance(wi.context_expr.func, ast.Name)
                    and wi.context_expr.func.id == "open"
                    and len(st.body) >= 2
                ):
                    fvar = wi.optional_vars.id
                    s0 = st.body[0]
                    s1 = st.body[1]
                    if (
                        isinstance(s0, ast.Assign)
                        and len(s0.targets) == 1
                        and isinstance(s0.targets[0], ast.Name)
                        and isinstance(s0.value, ast.Call)
                        and isinstance(s0.value.func, ast.Attribute)
                        and isinstance(s0.value.func.value, ast.Name)
                        and s0.value.func.value.id == fvar
                        and s0.value.func.attr == "readline"
                        and not s0.value.args
                        and isinstance(s1, ast.Expr)
                        and isinstance(s1.value, ast.Call)
                        and isinstance(s1.value.func, ast.Attribute)
                        and isinstance(s1.value.func.value, ast.Name)
                        and s1.value.func.value.id == fvar
                        and s1.value.func.attr == "seek"
                        and len(s1.value.args) == 1
                        and isinstance(s1.value.args[0], ast.Constant)
                        and s1.value.args[0].value == 0
                    ):
                        counter[0] += 1
                        tmp_lines = f"__pf_hdr_lines_{counter[0]}"
                        hdr_name = s0.targets[0].id
                        read_all = ast.Assign(
                            targets=[ast.Name(id=tmp_lines, ctx=ast.Store())],
                            value=ast.Call(
                                func=ast.Attribute(
                                    value=ast.Name(id=fvar, ctx=ast.Load()),
                                    attr="readlines",
                                    ctx=ast.Load(),
                                ),
                                args=[],
                                keywords=[],
                            ),
                        )
                        pick_hdr = ast.Assign(
                            targets=[ast.Name(id=hdr_name, ctx=ast.Store())],
                            value=ast.IfExp(
                                test=ast.Compare(
                                    left=ast.Call(
                                        func=ast.Name(id="len", ctx=ast.Load()),
                                        args=[ast.Name(id=tmp_lines, ctx=ast.Load())],
                                        keywords=[],
                                    ),
                                    ops=[ast.Gt()],
                                    comparators=[ast.Constant(0)],
                                ),
                                body=ast.Subscript(
                                    value=ast.Name(id=tmp_lines, ctx=ast.Load()),
                                    slice=ast.Constant(0),
                                    ctx=ast.Load(),
                                ),
                                orelse=ast.Constant(""),
                            ),
                        )
                        close_f = ast.Expr(
                            value=ast.Call(
                                func=ast.Attribute(
                                    value=ast.Name(id=fvar, ctx=ast.Load()),
                                    attr="close",
                                    ctx=ast.Load(),
                                ),
                                args=[],
                                keywords=[],
                            )
                        )
                        reopen_f = ast.Assign(
                            targets=[ast.Name(id=fvar, ctx=ast.Store())],
                            value=copy.deepcopy(wi.context_expr),
                        )
                        for repl in (read_all, pick_hdr, close_f, reopen_f):
                            ast.copy_location(repl, s0)
                        st.body = [read_all, pick_hdr, close_f, reopen_f, *st.body[2:]]
            for attr in ("body", "orelse", "finalbody"):
                sub = getattr(st, attr, None)
                if isinstance(sub, list):
                    _rw_block(sub)
            if isinstance(st, ast.Try):
                for h in st.handlers:
                    _rw_block(h.body)

    _rw_block(tree.body)


def _lower_file_iteration(tree: ast.Module) -> None:
    """Rewrite `for line in fh:` in text-read `with open(...)` to `.read().splitlines()`."""

    def _is_text_read_open(ctx: ast.expr) -> bool:
        if not (
            isinstance(ctx, ast.Call)
            and isinstance(ctx.func, ast.Name)
            and ctx.func.id == "open"
        ):
            return False
        mode = "r"
        if (
            len(ctx.args) >= 2
            and isinstance(ctx.args[1], ast.Constant)
            and isinstance(ctx.args[1].value, str)
        ):
            mode = ctx.args[1].value
        for kw in ctx.keywords:
            if (
                kw.arg == "mode"
                and isinstance(kw.value, ast.Constant)
                and isinstance(kw.value.value, str)
            ):
                mode = kw.value.value
        return "r" in mode and "b" not in mode

    def _walk(stmts: list[ast.stmt], text_fhs: frozenset[str]) -> None:
        for s in stmts:
            if isinstance(s, ast.With):
                inner = set(text_fhs)
                for item in s.items:
                    if isinstance(item.optional_vars, ast.Name) and _is_text_read_open(
                        item.context_expr
                    ):
                        inner.add(item.optional_vars.id)
                _walk(s.body, frozenset(inner))
            elif isinstance(s, ast.For):
                if isinstance(s.iter, ast.Name) and s.iter.id in text_fhs:
                    s.iter = ast.copy_location(
                        ast.Call(
                            func=ast.Attribute(
                                ast.Call(
                                    func=ast.Attribute(s.iter, "read", ast.Load()),
                                    args=[],
                                    keywords=[],
                                ),
                                "splitlines",
                                ast.Load(),
                            ),
                            args=[],
                            keywords=[],
                        ),
                        s.iter,
                    )
                _walk(s.body, text_fhs)
                _walk(s.orelse, text_fhs)
            elif isinstance(s, (ast.If, ast.While)):
                _walk(s.body, text_fhs)
                _walk(s.orelse, text_fhs)
            elif isinstance(s, ast.Try):
                _walk(s.body, text_fhs)
                for h in s.handlers:
                    _walk(h.body, text_fhs)
                _walk(s.orelse, text_fhs)
                _walk(s.finalbody, text_fhs)
            elif isinstance(s, (ast.FunctionDef, ast.ClassDef)):
                _walk(s.body, frozenset())

    _walk(tree.body, frozenset())


def _lower_sum_ord_utf8(tree: ast.Module) -> None:
    """Lower `sum(ord(c) for c in s)` to UTF-8 codepoint-exact `_pyfasm_sum_ord(s)`."""
    used = [False]

    class _SumOrdRw(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if (
                isinstance(node.func, ast.Name)
                and node.func.id == "sum"
                and len(node.args) == 1
                and not node.keywords
                and isinstance(node.args[0], ast.GeneratorExp)
                and len(node.args[0].generators) == 1
                and not node.args[0].generators[0].ifs
                and isinstance(node.args[0].generators[0].target, ast.Name)
                and isinstance(node.args[0].elt, ast.Call)
                and isinstance(node.args[0].elt.func, ast.Name)
                and node.args[0].elt.func.id == "ord"
                and len(node.args[0].elt.args) == 1
                and isinstance(node.args[0].elt.args[0], ast.Name)
                and node.args[0].elt.args[0].id == node.args[0].generators[0].target.id
            ):
                used[0] = True
                return ast.copy_location(
                    ast.Call(
                        func=ast.Name("_pyfasm_sum_ord", ast.Load()),
                        args=[node.args[0].generators[0].iter],
                        keywords=[],
                    ),
                    node,
                )
            return node

    _SumOrdRw().visit(tree)
    if used[0]:
        src = (
            "def _pyfasm_sum_ord(s: str) -> int:\n"
            "    bs: bytes = s.encode('utf-8')\n"
            "    n: int = len(bs)\n"
            "    i: int = 0\n"
            "    total: int = 0\n"
            "    while i < n:\n"
            "        b0: int = bs[i]\n"
            "        if b0 < 0x80:\n"
            "            total += b0\n"
            "            i += 1\n"
            "        elif (b0 & 0xE0) == 0xC0 and i + 1 < n:\n"
            "            total += ((b0 & 0x1F) << 6) | (bs[i + 1] & 0x3F)\n"
            "            i += 2\n"
            "        elif (b0 & 0xF0) == 0xE0 and i + 2 < n:\n"
            "            total += (\n"
            "                ((b0 & 0x0F) << 12)\n"
            "                | ((bs[i + 1] & 0x3F) << 6)\n"
            "                | (bs[i + 2] & 0x3F)\n"
            "            )\n"
            "            i += 3\n"
            "        elif (b0 & 0xF8) == 0xF0 and i + 3 < n:\n"
            "            total += (\n"
            "                ((b0 & 0x07) << 18)\n"
            "                | ((bs[i + 1] & 0x3F) << 12)\n"
            "                | ((bs[i + 2] & 0x3F) << 6)\n"
            "                | (bs[i + 3] & 0x3F)\n"
            "            )\n"
            "            i += 4\n"
            "        else:\n"
            "            total += b0\n"
            "            i += 1\n"
            "    return total\n"
        )
        helper_fn = ast.parse(src).body[0]
        ins = 0
        while ins < len(tree.body) and isinstance(
            tree.body[ins], (ast.Import, ast.ImportFrom)
        ):
            ins += 1
        tree.body.insert(ins, helper_fn)


def _lower_builtin_hash(tree: ast.Module) -> None:
    """Lower `hash(s)` in `--compat` via deterministic FNV-1a `_pyfasm_hash_str(s)`."""
    used = [False]

    class _HashRw(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if (
                isinstance(node.func, ast.Name)
                and node.func.id == "hash"
                and len(node.args) == 1
                and not node.keywords
            ):
                used[0] = True
                node.func.id = "_pyfasm_hash_str"
            return node

    _HashRw().visit(tree)
    if used[0]:
        src = (
            "def _pyfasm_hash_str(s: str) -> int:\n"
            "    h: int = 2166136261\n"
            "    for b in s.encode('utf-8'):\n"
            "        h = ((h ^ b) * 16777619) & 0x7FFFFFFFFFFFFFFF\n"
            "    return h\n"
        )
        helper_fn = ast.parse(src).body[0]
        ins = 0
        while ins < len(tree.body) and isinstance(
            tree.body[ins], (ast.Import, ast.ImportFrom)
        ):
            ins += 1
        tree.body.insert(ins, helper_fn)


def _lower_urlencode_any_dict(tree: ast.Module) -> None:
    """Coerce `urlencode(d)` mapping keys/values to `str` so `dict[str, Any]` compiles."""
    seq = [0]

    class _UrlEncRw(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            is_ue = (
                isinstance(node.func, ast.Name) and node.func.id == "mod_urllib__parse__urlencode"
            ) or (isinstance(node.func, ast.Attribute) and node.func.attr == "urlencode")
            if (
                is_ue
                and len(node.args) == 1
                and not node.keywords
                and not isinstance(node.args[0], ast.DictComp)
            ):
                seq[0] += 1
                kn = f"_uek_{seq[0]}"
                vn = f"_uev_{seq[0]}"
                dcomp = ast.DictComp(
                    key=ast.Call(
                        ast.Name("str", ast.Load()), [ast.Name(kn, ast.Load())], []
                    ),
                    value=ast.Call(
                        ast.Name("str", ast.Load()), [ast.Name(vn, ast.Load())], []
                    ),
                    generators=[
                        ast.comprehension(
                            target=ast.Tuple(
                                [ast.Name(kn, ast.Store()), ast.Name(vn, ast.Store())],
                                ast.Store(),
                            ),
                            iter=ast.Call(
                                ast.Attribute(node.args[0], "items", ast.Load()), [], []
                            ),
                            ifs=[],
                            is_async=0,
                        )
                    ],
                )
                ast.copy_location(dcomp, node.args[0])
                node.args = [dcomp]
            return node

    _UrlEncRw().visit(tree)


def _lower_random_choices_and_shuffle(tree: ast.Module) -> None:
    """Adapt `random.choices(range(n), ...)` and generic-element `random.shuffle(seq)`."""
    helper_name = "_pyfasm_choices_int"
    choices_used = False

    def _is_rand_attr(func: ast.expr, name: str) -> bool:
        return (
            (isinstance(func, ast.Name) and func.id == f"mod_random__{name}")
            or (
                isinstance(func, ast.Attribute)
                and func.attr == name
                and isinstance(func.value, ast.Name)
                and func.value.id in ("random", "mod_random")
            )
        )

    def _range_to_list(expr: ast.expr) -> ast.expr | None:
        if (
            isinstance(expr, ast.Call)
            and isinstance(expr.func, ast.Name)
            and expr.func.id == "range"
            and 1 <= len(expr.args) <= 3
            and not expr.keywords
        ):
            return ast.copy_location(
                ast.ListComp(
                    elt=ast.Name(id="_rci", ctx=ast.Load()),
                    generators=[
                        ast.comprehension(
                            target=ast.Name(id="_rci", ctx=ast.Store()),
                            iter=expr,
                            ifs=[],
                            is_async=0,
                        )
                    ],
                ),
                expr,
            )
        return None

    class _ChoicesRw(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            nonlocal choices_used
            self.generic_visit(node)
            if _is_rand_attr(node.func, "choices") and len(node.args) >= 1:
                pop_list = _range_to_list(node.args[0])
                if pop_list is not None:
                    w_expr: ast.expr | None = node.args[1] if len(node.args) >= 2 else None
                    k_expr: ast.expr = (
                        node.args[2] if len(node.args) >= 3 else ast.Constant(value=1)
                    )
                    for kw in node.keywords:
                        if kw.arg == "weights":
                            w_expr = kw.value
                        elif kw.arg == "k":
                            k_expr = kw.value
                    if w_expr is not None:
                        fw_expr = ast.ListComp(
                            elt=ast.Call(
                                func=ast.Name(id="float", ctx=ast.Load()),
                                args=[ast.Name(id="_rcw", ctx=ast.Load())],
                                keywords=[],
                            ),
                            generators=[
                                ast.comprehension(
                                    target=ast.Name(id="_rcw", ctx=ast.Store()),
                                    iter=w_expr,
                                    ifs=[],
                                    is_async=0,
                                )
                            ],
                        )
                        choices_used = True
                        return ast.copy_location(
                            ast.Call(
                                func=ast.Name(id=helper_name, ctx=ast.Load()),
                                args=[pop_list, fw_expr, k_expr],
                                keywords=[],
                            ),
                            node,
                        )
            return node

    _ChoicesRw().visit(tree)

    if choices_used and not any(
        isinstance(st, ast.FunctionDef) and st.name == helper_name for st in tree.body
    ):
        has_rand = any(
            isinstance(nd, ast.Name) and nd.id == "mod_random__random"
            for nd in ast.walk(tree)
        )
        rng_call = "mod_random__random()" if has_rand else "random.random()"
        helper_src = (
            f"def {helper_name}(population: list[int], weights: list[float], k: int = 1)"
            " -> list[int]:\n"
            "    n: int = len(population)\n"
            "    total: float = 0.0\n"
            "    for w in weights:\n"
            "        total += w\n"
            "    out: list[int] = []\n"
            "    step: int = 0\n"
            "    while step < k:\n"
            f"        target: float = {rng_call} * total\n"
            "        acc: float = 0.0\n"
            "        chosen: int = n - 1\n"
            "        i: int = 0\n"
            "        while i < n:\n"
            "            acc += weights[i]\n"
            "            if target < acc:\n"
            "                chosen = i\n"
            "                break\n"
            "            i += 1\n"
            "        out.append(population[chosen])\n"
            "        step += 1\n"
            "    return out\n"
        )
        helper_fn = ast.parse(helper_src).body[0]
        ins = 0
        while ins < len(tree.body) and isinstance(
            tree.body[ins], (ast.Import, ast.ImportFrom)
        ):
            ins += 1
        tree.body.insert(ins, helper_fn)

    # Expand `random.shuffle(seq)` inline into a type-generic Fisher-Yates loop.
    has_randint = any(
        isinstance(nd, ast.Name) and nd.id == "mod_random__randint"
        for nd in ast.walk(tree)
    )
    seq_counter = 0

    def _expand_shuffle(stmts: list[ast.stmt]) -> list[ast.stmt]:
        nonlocal seq_counter
        out: list[ast.stmt] = []
        for s in stmts:
            if (
                isinstance(s, ast.Expr)
                and isinstance(s.value, ast.Call)
                and _is_rand_attr(s.value.func, "shuffle")
                and len(s.value.args) == 1
                and not s.value.keywords
            ):
                seq_counter += 1
                idx_s = seq_counter
                seq_src = ast.unparse(s.value.args[0])
                rand_expr = (
                    f"mod_random__randint(0, _sh_i{idx_s})"
                    if has_randint
                    else f"int(mod_random__random() * (_sh_i{idx_s} + 1))"
                )
                loop_src = (
                    f"_sh_i{idx_s} = len({seq_src}) - 1\n"
                    f"while _sh_i{idx_s} > 0:\n"
                    f"    _sh_j{idx_s} = {rand_expr}\n"
                    f"    _sh_t{idx_s} = {seq_src}[_sh_i{idx_s}]\n"
                    f"    {seq_src}[_sh_i{idx_s}] = {seq_src}[_sh_j{idx_s}]\n"
                    f"    {seq_src}[_sh_j{idx_s}] = _sh_t{idx_s}\n"
                    f"    _sh_i{idx_s} -= 1\n"
                )
                loop_stmts = ast.parse(loop_src).body
                for ls in loop_stmts:
                    ast.copy_location(ls, s)
                    ast.fix_missing_locations(ls)
                out.extend(loop_stmts)
                continue
            if isinstance(s, (ast.If, ast.For, ast.While)):
                s.body = _expand_shuffle(s.body)
                s.orelse = _expand_shuffle(s.orelse)
            elif isinstance(s, ast.With):
                s.body = _expand_shuffle(s.body)
            elif isinstance(s, ast.Try):
                s.body = _expand_shuffle(s.body)
                for h in s.handlers:
                    h.body = _expand_shuffle(h.body)
                s.orelse = _expand_shuffle(s.orelse)
                s.finalbody = _expand_shuffle(s.finalbody)
            elif isinstance(s, (ast.FunctionDef, ast.ClassDef)):
                s.body = _expand_shuffle(s.body)
            out.append(s)
        return out

    tree.body = _expand_shuffle(tree.body)


def _lower_dispatch_dict_calls(tree: ast.Module) -> None:
    """Lower `{str_lit: callable_or_lambda}` dispatch dicts on `if k in d: return d[k](...)`."""

    class _SubParam(ast.NodeTransformer):
        def __init__(self, param: str, arg: ast.expr) -> None:
            self._param = param
            self._arg = arg

        def visit_Name(self, node: ast.Name) -> ast.AST:
            if node.id == self._param and isinstance(node.ctx, ast.Load):
                return copy.deepcopy(self._arg)
            return node

    def _transform_stmts(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        i = 0
        n = len(stmts)
        while i < n:
            st = stmts[i]
            for fld in ("body", "orelse", "finalbody"):
                sub = getattr(st, fld, None)
                if isinstance(sub, list) and sub:
                    setattr(st, fld, _transform_stmts(sub))
            if isinstance(st, ast.Try):
                for h in st.handlers:
                    h.body = _transform_stmts(h.body)
            if isinstance(st, ast.With) and st.body:
                st.body = _transform_stmts(st.body)
            if (
                i + 1 < n
                and isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Name)
                and isinstance(st.value, ast.Dict)
                and st.value.keys
                and all(
                    isinstance(k, ast.Constant) and isinstance(k.value, str)
                    for k in st.value.keys
                )
                and any(isinstance(v, ast.Lambda) for v in st.value.values)
            ):
                dname = st.targets[0].id
                nxt = stmts[i + 1]
                if (
                    isinstance(nxt, ast.If)
                    and not nxt.orelse
                    and len(nxt.body) == 1
                    and isinstance(nxt.test, ast.Compare)
                    and len(nxt.test.ops) == 1
                    and isinstance(nxt.test.ops[0], ast.In)
                    and len(nxt.test.comparators) == 1
                    and isinstance(nxt.test.comparators[0], ast.Name)
                    and nxt.test.comparators[0].id == dname
                    and isinstance(nxt.body[0], ast.Return)
                    and isinstance(nxt.body[0].value, ast.Call)
                    and isinstance(nxt.body[0].value.func, ast.Subscript)
                    and isinstance(nxt.body[0].value.func.value, ast.Name)
                    and nxt.body[0].value.func.value.id == dname
                    and not nxt.body[0].value.keywords
                    and ast.dump(nxt.body[0].value.func.slice) == ast.dump(nxt.test.left)
                ):
                    rest_uses = sum(
                        1
                        for rem in stmts[i + 2 :]
                        for nd in ast.walk(rem)
                        if isinstance(nd, ast.Name) and nd.id == dname
                    )
                    if rest_uses == 0:
                        key_expr = nxt.test.left
                        call_args = nxt.body[0].value.args
                        chain: ast.stmt | None = None
                        for k_nd, v_nd in reversed(
                            list(zip(st.value.keys, st.value.values, strict=True))
                        ):
                            assert isinstance(k_nd, ast.Constant)
                            if isinstance(v_nd, ast.Lambda):
                                body_expr = copy.deepcopy(v_nd.body)
                                if len(v_nd.args.args) == 1 and len(call_args) == 1:
                                    pnm = v_nd.args.args[0].arg
                                    body_expr = _SubParam(pnm, call_args[0]).visit(body_expr)
                                ret_val: ast.expr = body_expr
                            else:
                                ret_val = ast.Call(
                                    func=copy.deepcopy(v_nd),
                                    args=[copy.deepcopy(a) for a in call_args],
                                    keywords=[],
                                )
                            branch = ast.If(
                                test=ast.Compare(
                                    left=copy.deepcopy(key_expr),
                                    ops=[ast.Eq()],
                                    comparators=[ast.Constant(k_nd.value)],
                                ),
                                body=[ast.Return(value=ret_val)],
                                orelse=[chain] if chain is not None else [],
                            )
                            chain = ast.copy_location(branch, nxt)
                        if chain is not None:
                            out.append(chain)
                            i += 2
                            continue
            out.append(st)
            i += 1
        return out

    tree.body = _transform_stmts(tree.body)


def _lower_scandir_with(tree: ast.Module) -> None:
    """Unwrap `with os.scandir(p) as it: ...` since compiled `scandir` returns `list[DirEntry]`."""

    def _rw_stmts(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        for st in stmts:
            if (
                isinstance(st, ast.With)
                and len(st.items) == 1
                and isinstance((ctx := st.items[0].context_expr), ast.Call)
                and (
                    (
                        isinstance(ctx.func, ast.Attribute)
                        and ctx.func.attr == "scandir"
                        and isinstance(ctx.func.value, ast.Name)
                        and ctx.func.value.id in ("os", "mod_os")
                    )
                    or (
                        isinstance(ctx.func, ast.Name)
                        and ctx.func.id == "mod_os__scandir"
                    )
                )
                and isinstance(st.items[0].optional_vars, ast.Name)
            ):
                out.append(
                    ast.copy_location(
                        ast.Assign(
                            targets=[st.items[0].optional_vars],
                            value=ctx,
                        ),
                        st,
                    )
                )
                out.extend(_rw_stmts(st.body))
                continue
            for fld in ("body", "orelse", "finalbody"):
                sub = getattr(st, fld, None)
                if isinstance(sub, list) and sub:
                    setattr(st, fld, _rw_stmts(sub))
            if isinstance(st, ast.Try):
                for h in st.handlers:
                    h.body = _rw_stmts(h.body)
            out.append(st)
        return out

    tree.body = _rw_stmts(tree.body)


def _lower_ftplib_compat(tree: ast.Module) -> None:
    """Lower callback-based `ftplib` calls to pure-FASM RFC 959 `*_bytes`/`*_list` methods."""
    uses_ftp = any(
        (isinstance(st, ast.Import) and any(a.name == "ftplib" for a in st.names))
        or (isinstance(st, ast.ImportFrom) and st.module == "ftplib")
        or (isinstance(nd, ast.Name) and nd.id == "mod_ftplib__FTP")
        for st in tree.body
        for nd in ast.walk(st)
    )
    if not uses_ftp:
        return

    def _is_ftp_call(expr: ast.expr, attr: str) -> ast.Call | None:
        if (
            isinstance(expr, ast.Call)
            and isinstance(expr.func, ast.Attribute)
            and expr.func.attr == attr
        ):
            return expr
        return None

    def _kw_or_default(call: ast.Call, kw_name: str, default: ast.expr) -> ast.expr:
        for kw in call.keywords:
            if kw.arg == kw_name:
                return kw.value
        return default

    def _rw_stmts(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        i = 0
        n = len(stmts)
        while i < n:
            st = stmts[i]
            # Drop callback helper defs that only exist for storbinary/retrbinary.
            if (
                isinstance(st, ast.FunctionDef)
                and i + 1 < n
                and isinstance((nxt_ex := stmts[i + 1]), ast.Expr)
                and (rcall := _is_ftp_call(nxt_ex.value, "retrbinary")) is not None
                and isinstance(rcall.func, ast.Attribute)
                and len(rcall.args) >= 2
                and isinstance(rcall.args[1], ast.Name)
                and rcall.args[1].id == st.name
            ):
                bs = _kw_or_default(rcall, "blocksize", ast.Constant(32768))
                tmp = f"_ftp_rb_{st.lineno}"
                out.append(
                    ast.copy_location(
                        ast.Assign(
                            targets=[ast.Name(id=tmp, ctx=ast.Store())],
                            value=ast.Call(
                                func=ast.Attribute(
                                    value=rcall.func.value,
                                    attr="retrbinary_bytes",
                                    ctx=ast.Load(),
                                ),
                                args=[rcall.args[0], bs],
                                keywords=[],
                            ),
                        ),
                        nxt_ex,
                    )
                )
                if st.name == "_write":
                    out.append(
                        ast.copy_location(
                            ast.Expr(
                                ast.Call(
                                    func=ast.Attribute(
                                        value=ast.Name(id="f", ctx=ast.Load()),
                                        attr="write",
                                        ctx=ast.Load(),
                                    ),
                                    args=[ast.Name(id=tmp, ctx=ast.Load())],
                                    keywords=[],
                                )
                            ),
                            stmts[i + 1],
                        )
                    )
                    out.append(
                        ast.copy_location(
                            ast.Assign(
                                targets=[ast.Name(id="transferred", ctx=ast.Store())],
                                value=ast.Call(
                                    func=ast.Name(id="len", ctx=ast.Load()),
                                    args=[ast.Name(id=tmp, ctx=ast.Load())],
                                    keywords=[],
                                ),
                            ),
                            stmts[i + 1],
                        )
                    )
                elif st.name == "_collect":
                    out.append(
                        ast.copy_location(
                            ast.If(
                                test=ast.Compare(
                                    left=ast.Call(
                                        func=ast.Name(id="len", ctx=ast.Load()),
                                        args=[ast.Name(id=tmp, ctx=ast.Load())],
                                        keywords=[],
                                    ),
                                    ops=[ast.Gt()],
                                    comparators=[ast.Name(id="max_bytes", ctx=ast.Load())],
                                ),
                                body=[
                                    ast.Raise(
                                        exc=ast.Call(
                                            func=ast.Name(id="ValueError", ctx=ast.Load()),
                                            args=[ast.Constant("File exceeds edit size limit")],
                                            keywords=[],
                                        ),
                                        cause=None,
                                    )
                                ],
                                orelse=[],
                            ),
                            stmts[i + 1],
                        )
                    )
                    out.append(
                        ast.copy_location(
                            ast.Expr(
                                ast.Call(
                                    func=ast.Attribute(
                                        value=ast.Name(id="buf", ctx=ast.Load()),
                                        attr="write",
                                        ctx=ast.Load(),
                                    ),
                                    args=[ast.Name(id=tmp, ctx=ast.Load())],
                                    keywords=[],
                                )
                            ),
                            stmts[i + 1],
                        )
                    )
                i += 2
                continue
            if (
                isinstance(st, ast.FunctionDef)
                and any(isinstance(nd, ast.Nonlocal) for nd in ast.walk(st))
                and i + 1 < n
                and isinstance(stmts[i + 1], ast.With)
            ):
                i += 1
                continue
            if (
                isinstance(st, ast.Expr)
                and (rl := _is_ftp_call(st.value, "retrlines")) is not None
                and isinstance(rl.func, ast.Attribute)
                and len(rl.args) == 2
                and isinstance(rl.args[1], ast.Attribute)
                and rl.args[1].attr == "append"
                and isinstance(rl.args[1].value, ast.Name)
            ):
                out.append(
                    ast.copy_location(
                        ast.Assign(
                            targets=[ast.Name(id=rl.args[1].value.id, ctx=ast.Store())],
                            value=ast.Call(
                                func=ast.Attribute(
                                    value=rl.func.value,
                                    attr="retrlines_list",
                                    ctx=ast.Load(),
                                ),
                                args=[rl.args[0]],
                                keywords=[],
                            ),
                        ),
                        st,
                    )
                )
                i += 1
                continue
            if (
                isinstance(st, ast.Expr)
                and (sb := _is_ftp_call(st.value, "storbinary")) is not None
                and isinstance(sb.func, ast.Attribute)
                and len(sb.args) >= 2
            ):
                bs = _kw_or_default(sb, "blocksize", ast.Constant(32768))
                src_obj = sb.args[1]
                data_expr: ast.expr = ast.Call(
                    func=ast.Attribute(
                        value=src_obj,
                        attr="getvalue"
                        if isinstance(src_obj, ast.Name) and src_obj.id == "buf"
                        else "read",
                        ctx=ast.Load(),
                    ),
                    args=[],
                    keywords=[],
                )
                out.append(
                    ast.copy_location(
                        ast.Expr(
                            ast.Call(
                                func=ast.Attribute(
                                    value=sb.func.value,
                                    attr="storbinary_bytes",
                                    ctx=ast.Load(),
                                ),
                                args=[sb.args[0], data_expr, bs],
                                keywords=[],
                            )
                        ),
                        st,
                    )
                )
                i += 1
                continue
            for fld in ("body", "orelse", "finalbody"):
                sub = getattr(st, fld, None)
                if isinstance(sub, list) and sub:
                    setattr(st, fld, _rw_stmts(sub))
            if isinstance(st, ast.Try):
                for h in st.handlers:
                    h.body = _rw_stmts(h.body)
            if isinstance(st, ast.With) and st.body:
                st.body = _rw_stmts(st.body)
            out.append(st)
            i += 1
        return out

    tree.body = _rw_stmts(tree.body)

    class _RwMlsd(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            self.generic_visit(node)
            if isinstance(node.func, ast.Attribute) and node.func.attr == "mlsd":
                node.func.attr = "mlsd_list"
            if (
                isinstance(node.func, ast.Attribute)
                and node.func.attr in ("upload_file", "download_file")
                and any(kw.arg == "progress_cb" for kw in node.keywords)
            ):
                node.keywords = [kw for kw in node.keywords if kw.arg != "progress_cb"]
            return node

    def _strip_progress_cb_defs(stmts: list[ast.stmt]) -> None:
        for st in stmts:
            if not isinstance(st, ast.ClassDef):
                continue
            for m in st.body:
                if not isinstance(m, ast.FunctionDef):
                    continue
                if m.name in ("upload_file", "download_file"):
                    args_list = m.args.args
                    dflts = m.args.defaults
                    if args_list and args_list[-1].arg == "progress_cb":
                        args_list.pop()
                        if dflts:
                            dflts.pop()

                        def _drop_cb_if(body: list[ast.stmt]) -> list[ast.stmt]:
                            kept: list[ast.stmt] = []
                            for bs in body:
                                if (
                                    isinstance(bs, ast.If)
                                    and isinstance(bs.test, ast.Name)
                                    and bs.test.id == "progress_cb"
                                    and not bs.orelse
                                ):
                                    continue
                                if isinstance(bs, ast.With) and bs.body:
                                    bs.body = _drop_cb_if(bs.body)
                                elif isinstance(bs, ast.Try):
                                    bs.body = _drop_cb_if(bs.body)
                                    for h in bs.handlers:
                                        h.body = _drop_cb_if(h.body)
                                    bs.orelse = _drop_cb_if(bs.orelse)
                                    bs.finalbody = _drop_cb_if(bs.finalbody)
                                kept.append(bs)
                            return kept

                        m.body = _drop_cb_if(m.body)
                elif any(
                    isinstance(bs, ast.FunctionDef) and bs.name == "_on_progress"
                    for bs in m.body
                ):
                    m.body = [
                        bs
                        for bs in m.body
                        if not (isinstance(bs, ast.FunctionDef) and bs.name == "_on_progress")
                    ]

    _strip_progress_cb_defs(tree.body)
    _RwMlsd().visit(tree)


def _expand_dataclass_dict_unpack(tree: ast.Module) -> None:
    """Expand `Dataclass(**d)` calls into explicit `Dataclass(f=d.get('f', default), ...)`."""
    dc_fields: dict[str, list[tuple[str, ast.expr]]] = {}
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        is_dc = any(
            (isinstance(d, ast.Name) and d.id == "dataclass")
            or (isinstance(d, ast.Attribute) and d.attr == "dataclass")
            for d in cls.decorator_list
        )
        if not is_dc:
            continue
        flds: list[tuple[str, ast.expr]] = []
        for st in cls.body:
            if isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name):
                if st.value is not None:
                    dflt = copy.deepcopy(st.value)
                    if (
                        isinstance(dflt, ast.Call)
                        and isinstance(dflt.func, ast.Name)
                        and dflt.func.id == "field"
                    ):
                        unwrapped_f: ast.expr | None = None
                        for fkw in dflt.keywords:
                            if fkw.arg == "default":
                                unwrapped_f = fkw.value
                                break
                            if fkw.arg == "default_factory":
                                fac = fkw.value
                                if isinstance(fac, ast.Name) and fac.id == "list":
                                    unwrapped_f = ast.List(elts=[], ctx=ast.Load())
                                elif isinstance(fac, ast.Name) and fac.id == "dict":
                                    unwrapped_f = ast.Dict(keys=[], values=[])
                                elif (
                                    isinstance(fac, ast.Lambda)
                                    and not fac.args.args
                                    and not fac.args.kwonlyargs
                                ):
                                    unwrapped_f = fac.body
                                break
                        if unwrapped_f is not None:
                            dflt = unwrapped_f
                elif isinstance(st.annotation, ast.Name):
                    nm = st.annotation.id
                    if nm == "int":
                        dflt = ast.Constant(0)
                    elif nm == "float":
                        dflt = ast.Constant(0.0)
                    elif nm == "bool":
                        dflt = ast.Constant(False)
                    else:
                        dflt = ast.Constant("")
                else:
                    dflt = ast.Constant("")
                flds.append((st.target.id, dflt))
        if flds:
            dc_fields[cls.name] = flds
    if not dc_fields:
        return

    class _RwDcUnpack(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            self.generic_visit(node)
            if (
                isinstance(node.func, ast.Name)
                and node.func.id in dc_fields
                and not node.args
                and sum(1 for kw in node.keywords if kw.arg is None) == 1
            ):
                src_d = next(kw.value for kw in node.keywords if kw.arg is None)
                explicit: dict[str, ast.expr] = {
                    kw.arg: kw.value for kw in node.keywords if kw.arg is not None
                }
                node.keywords = [
                    ast.keyword(
                        arg=fnm,
                        value=(
                            explicit[fnm]
                            if fnm in explicit
                            else ast.Call(
                                func=ast.Attribute(
                                    value=copy.deepcopy(src_d), attr="get", ctx=ast.Load()
                                ),
                                args=[ast.Constant(fnm), copy.deepcopy(dflt)],
                                keywords=[],
                            )
                        ),
                    )
                    for fnm, dflt in dc_fields[node.func.id]
                ]
            return node

    _RwDcUnpack().visit(tree)


def _expand_dict_unpack(tree: ast.Module) -> None:
    """Expand `target = {**a, **b, k: v}` into `.copy()` / `.update()` / item stores."""
    counter = 0

    def _expand_stmts(stmts: list[ast.stmt]) -> list[ast.stmt]:
        nonlocal counter
        out: list[ast.stmt] = []
        for st in stmts:
            for fld in ("body", "orelse", "finalbody"):
                sub = getattr(st, fld, None)
                if isinstance(sub, list) and sub:
                    setattr(st, fld, _expand_stmts(sub))
            if isinstance(st, ast.Try):
                for h in st.handlers:
                    h.body = _expand_stmts(h.body)
            if isinstance(st, ast.With) and st.body:
                st.body = _expand_stmts(st.body)
            if (
                isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.value, ast.Dict)
                and any(k is None for k in st.value.keys)
            ):
                entries = list(zip(st.value.keys, st.value.values, strict=True))
                counter += 1
                tmp = f"_dmerge_{counter}"
                if entries and entries[0][0] is None:
                    first_expr = entries[0][1]
                    init_val: ast.expr = ast.Call(
                        func=ast.Attribute(value=first_expr, attr="copy", ctx=ast.Load()),
                        args=[],
                        keywords=[],
                    )
                    rest = entries[1:]
                else:
                    init_val = ast.Dict(keys=[], values=[])
                    rest = entries
                out.append(
                    ast.copy_location(
                        ast.Assign(
                            targets=[ast.Name(id=tmp, ctx=ast.Store())],
                            value=init_val,
                        ),
                        st,
                    )
                )
                for k, v in rest:
                    if k is None:
                        out.append(
                            ast.copy_location(
                                ast.Expr(
                                    ast.Call(
                                        func=ast.Attribute(
                                            value=ast.Name(id=tmp, ctx=ast.Load()),
                                            attr="update",
                                            ctx=ast.Load(),
                                        ),
                                        args=[v],
                                        keywords=[],
                                    )
                                ),
                                st,
                            )
                        )
                    else:
                        out.append(
                            ast.copy_location(
                                ast.Assign(
                                    targets=[
                                        ast.Subscript(
                                            value=ast.Name(id=tmp, ctx=ast.Load()),
                                            slice=k,
                                            ctx=ast.Store(),
                                        )
                                    ],
                                    value=v,
                                ),
                                st,
                            )
                        )
                out.append(
                    ast.copy_location(
                        ast.Assign(
                            targets=st.targets,
                            value=ast.Name(id=tmp, ctx=ast.Load()),
                        ),
                        st,
                    )
                )
                continue
            out.append(st)
        return out

    tree.body = _expand_stmts(tree.body)


def _lower_str_dict_queue(tree: ast.Module) -> None:
    """Lower `queue.Queue[Dict[str, str]]` annotations/ctors to a typed `_PyfasmStrDictQueue`."""
    q_cls = "_PyfasmStrDictQueue"
    found_attrs: set[str] = set()

    def _is_str_dict_queue_ann(ann: ast.expr | None) -> bool:
        if ann is None:
            return False
        if isinstance(ann, ast.Constant) and isinstance(ann.value, str):
            try:
                ann = ast.parse(ann.value, mode="eval").body
            except SyntaxError:
                return False
        if not isinstance(ann, ast.Subscript):
            return False
        val = ann.value
        is_q = (isinstance(val, ast.Name) and val.id in ("Queue", "mod_queue__Queue")) or (
            isinstance(val, ast.Attribute)
            and isinstance(val.value, ast.Name)
            and val.value.id in ("queue", "mod_queue")
            and val.attr == "Queue"
        )
        if not is_q or not isinstance(ann.slice, ast.Subscript):
            return False
        sv = ann.slice.value
        return isinstance(sv, ast.Name) and sv.id in ("dict", "Dict")

    for nd in ast.walk(tree):
        if (
            isinstance(nd, ast.AnnAssign)
            and _is_str_dict_queue_ann(nd.annotation)
            and isinstance(nd.target, ast.Attribute)
            and isinstance(nd.value, ast.Call)
        ):
            found_attrs.add(nd.target.attr)
            nd.annotation = ast.copy_location(ast.Name(id=q_cls, ctx=ast.Load()), nd.annotation)
            nd.value.func = ast.copy_location(ast.Name(id=q_cls, ctx=ast.Load()), nd.value.func)
    if not found_attrs:
        return
    cls_src = (
        f"class {q_cls}:\n"
        "    items: list[dict[str, str]]\n"
        "    maxsize: int\n"
        "    def __init__(self, maxsize: int = 0) -> None:\n"
        "        self.items = []\n"
        "        self.maxsize = maxsize\n"
        "    def put(self, item: dict[str, str]) -> None:\n"
        "        self.items.append(item)\n"
        "    def put_nowait(self, item: dict[str, str]) -> None:\n"
        "        if self.maxsize > 0 and len(self.items) >= self.maxsize:\n"
        '            raise IndexError("queue is full")\n'
        "        self.items.append(item)\n"
        "    def get_nowait(self) -> dict[str, str]:\n"
        "        if len(self.items) == 0:\n"
        '            raise IndexError("queue is empty")\n'
        "        return self.items.pop(0)\n"
        "    def get(self) -> dict[str, str]:\n"
        "        return self.get_nowait()\n"
        "    def empty(self) -> bool:\n"
        "        return len(self.items) == 0\n"
        "    def full(self) -> bool:\n"
        "        return self.maxsize > 0 and len(self.items) >= self.maxsize\n"
        "    def qsize(self) -> int:\n"
        "        return len(self.items)\n"
    )
    cls_node = ast.parse(cls_src).body[0]
    ins_idx = 0
    for idx, st in enumerate(tree.body):
        if isinstance(st, (ast.Import, ast.ImportFrom)):
            ins_idx = idx + 1
    tree.body.insert(ins_idx, cls_node)


def _lower_defaultdict(tree: ast.Module) -> None:
    """Lower `collections.defaultdict(<factory>)` to `{}` + `.get(k, default)` on `Load` reads."""

    def _factory_default(call: ast.Call) -> ast.expr | None:
        if len(call.args) != 1 or call.keywords or not isinstance(call.args[0], ast.Name):
            return None
        fnm = call.args[0].id
        if fnm == "list":
            return ast.List(elts=[], ctx=ast.Load())
        if fnm == "dict":
            return ast.Dict(keys=[], values=[])
        if fnm == "int":
            return ast.Constant(0)
        if fnm == "float":
            return ast.Constant(0.0)
        if fnm == "str":
            return ast.Constant("")
        if fnm == "set":
            return ast.Call(ast.Name("set", ast.Load()), [], [])
        return None

    def _is_dd_call(node: ast.expr) -> ast.Call | None:
        if not isinstance(node, ast.Call):
            return None
        fn = node.func
        if isinstance(fn, ast.Name) and fn.id in ("defaultdict", "mod_collections__defaultdict"):
            return node
        if (
            isinstance(fn, ast.Attribute)
            and isinstance(fn.value, ast.Name)
            and fn.value.id in ("collections", "mod_collections")
            and fn.attr == "defaultdict"
        ):
            return node
        return None

    class _RwAttrs(ast.NodeTransformer):
        def __init__(self, attrs: dict[str, ast.expr]) -> None:
            self._attrs = attrs

        def visit_Assign(self, node: ast.Assign) -> ast.AST:
            node.value = self.visit(node.value)
            return node

        def visit_AnnAssign(self, node: ast.AnnAssign) -> ast.AST:
            if node.value is not None:
                node.value = self.visit(node.value)
            return node

        def visit_Call(self, node: ast.Call) -> ast.AST:
            self.generic_visit(node)
            dd = _is_dd_call(node)
            if dd is not None and _factory_default(dd) is not None:
                return ast.copy_location(ast.Dict(keys=[], values=[]), node)
            return node

        def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
            self.generic_visit(node)
            if (
                isinstance(node.ctx, ast.Load)
                and isinstance(node.value, ast.Attribute)
                and isinstance(node.value.value, ast.Name)
                and node.value.value.id == "self"
                and node.value.attr in self._attrs
            ):
                dflt = copy.deepcopy(self._attrs[node.value.attr])
                rep = ast.Call(
                    func=ast.Attribute(value=node.value, attr="get", ctx=ast.Load()),
                    args=[node.slice, dflt],
                    keywords=[],
                )
                return ast.copy_location(rep, node)
            return node

    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        dd_attrs: dict[str, ast.expr] = {}
        for nd in ast.walk(cls):
            tgt: ast.expr | None = None
            val: ast.expr | None = None
            if isinstance(nd, ast.Assign) and len(nd.targets) == 1:
                tgt, val = nd.targets[0], nd.value
            elif isinstance(nd, ast.AnnAssign):
                tgt, val = nd.target, nd.value
            if (
                val is not None
                and isinstance(tgt, ast.Attribute)
                and isinstance(tgt.value, ast.Name)
                and tgt.value.id == "self"
            ):
                dd = _is_dd_call(val)
                if dd is not None:
                    dflt = _factory_default(dd)
                    if dflt is not None:
                        dd_attrs[tgt.attr] = dflt
        if dd_attrs:
            _RwAttrs(dd_attrs).visit(cls)


def _lower_counter_bytes(tree: ast.Module) -> None:
    """Rewrite `Counter(b)` where `b` is `bytes` to an inline O(N) `dict[int, int]` helper."""
    helper_name = "_pyfasm_count_bytes"
    used = False

    def _is_counter_call(node: ast.Call) -> bool:
        if len(node.args) != 1 or node.keywords:
            return False
        if isinstance(node.func, ast.Name) and node.func.id == "mod_collections__Counter":
            return True
        return (
            isinstance(node.func, ast.Attribute)
            and node.func.attr == "Counter"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id in ("collections", "mod_collections")
        )

    def _rw_fn(fn: ast.FunctionDef) -> None:
        nonlocal used
        bvars: set[str] = {
            a.arg
            for a in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs)
            if isinstance(a.annotation, ast.Name) and a.annotation.id == "bytes"
        }
        for nd in ast.walk(fn):
            if (
                isinstance(nd, ast.AnnAssign)
                and isinstance(nd.target, ast.Name)
                and isinstance(nd.annotation, ast.Name)
                and nd.annotation.id == "bytes"
            ):
                bvars.add(nd.target.id)
        for nd in ast.walk(fn):
            if not isinstance(nd, ast.Call) or not _is_counter_call(nd):
                continue
            a0 = nd.args[0]
            is_bytes = (isinstance(a0, ast.Name) and a0.id in bvars) or (
                isinstance(a0, ast.Constant) and isinstance(a0.value, bytes)
            )
            if is_bytes:
                nd.func = ast.copy_location(
                    ast.Name(id=helper_name, ctx=ast.Load()),
                    nd.func,
                )
                used = True

    for nd in ast.walk(tree):
        if isinstance(nd, ast.FunctionDef):
            _rw_fn(nd)

    if used and not any(
        isinstance(st, ast.FunctionDef) and st.name == helper_name for st in tree.body
    ):
        helper_src = (
            f"def {helper_name}(data: bytes) -> dict[int, int]:\n"
            "    counts: dict[int, int] = {}\n"
            "    i: int = 0\n"
            "    n: int = len(data)\n"
            "    while i < n:\n"
            "        b: int = data[i]\n"
            "        counts[b] = counts.get(b, 0) + 1\n"
            "        i += 1\n"
            "    return counts\n"
        )
        helper_fn = ast.parse(helper_src).body[0]
        insert_idx = 0
        while insert_idx < len(tree.body) and isinstance(
            tree.body[insert_idx], (ast.Import, ast.ImportFrom)
        ):
            insert_idx += 1
        tree.body.insert(insert_idx, helper_fn)


def _lower_hashlib_streaming(tree: ast.Module) -> None:
    """Adapt CPython `hashlib.sha256().hexdigest()/digest()` and streaming `update()`."""

    def _is_sha256_call(node: ast.AST) -> ast.Call | None:
        if not isinstance(node, ast.Call):
            return None
        if isinstance(node.func, ast.Name) and node.func.id == "mod_hashlib__sha256":
            return node
        if (
            isinstance(node.func, ast.Attribute)
            and node.func.attr == "sha256"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id in ("hashlib", "mod_hashlib")
        ):
            return node
        return None

    _DIGEST_MAP: dict[str, str] = {
        "mod_hashlib__sha256": "sha256",
        "mod_hashlib__sha1": "sha1",
        "mod_hashlib__md5": "md5",
    }

    def _digest_mod_str(expr: ast.expr) -> str | None:
        if isinstance(expr, ast.Name) and expr.id in _DIGEST_MAP:
            return _DIGEST_MAP[expr.id]
        if (
            isinstance(expr, ast.Attribute)
            and isinstance(expr.value, ast.Name)
            and expr.value.id in ("hashlib", "mod_hashlib")
            and expr.attr in ("sha256", "sha1", "md5")
        ):
            return expr.attr
        return None

    class _HashlibRw(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            self.generic_visit(node)
            # `hmac.new(k, msg, hashlib.sha256)` -> `hmac.new(k, msg, "sha256")`
            is_hmac_ctor = (
                isinstance(node.func, ast.Name)
                and node.func.id in ("mod_hmac__new", "mod_hmac__HMAC")
            ) or (
                isinstance(node.func, ast.Attribute)
                and node.func.attr in ("new", "HMAC")
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id in ("hmac", "mod_hmac")
            )
            if is_hmac_ctor:
                if len(node.args) >= 3:
                    dname = _digest_mod_str(node.args[2])
                    if dname is not None:
                        node.args[2] = ast.copy_location(
                            ast.Constant(value=dname), node.args[2]
                        )
                for kw in node.keywords:
                    if kw.arg == "digestmod":
                        dname = _digest_mod_str(kw.value)
                        if dname is not None:
                            kw.value = ast.copy_location(
                                ast.Constant(value=dname), kw.value
                            )
            # `hashlib.sha256(data).hexdigest()` -> `mod_hashlib__sha256(data)`
            # `hashlib.sha256(data).digest()` -> `mod_hashlib__sha256_bytes(data)`
            if isinstance(node.func, ast.Attribute) and not node.args and not node.keywords:
                inner = _is_sha256_call(node.func.value)
                if inner is not None and len(inner.args) == 1 and not inner.keywords:
                    if node.func.attr == "hexdigest":
                        return ast.copy_location(
                            ast.Call(
                                func=ast.Name(id="mod_hashlib__sha256", ctx=ast.Load()),
                                args=inner.args,
                                keywords=[],
                            ),
                            node,
                        )
                    if node.func.attr == "digest":
                        return ast.copy_location(
                            ast.Call(
                                func=ast.Name(id="mod_hashlib__sha256_bytes", ctx=ast.Load()),
                                args=inner.args,
                                keywords=[],
                            ),
                            node,
                        )
            # `hashlib.sha256()` (0-arg streaming constructor) -> `mod_hashlib___Sha256Hasher()`
            inner0 = _is_sha256_call(node)
            if inner0 is not None and not inner0.args and not inner0.keywords:
                return ast.copy_location(
                    ast.Call(
                        func=ast.Name(id="mod_hashlib___Sha256Hasher", ctx=ast.Load()),
                        args=[],
                        keywords=[],
                    ),
                    node,
                )
            return node

    _HashlibRw().visit(tree)


def _infer_classmethod_const_returns(tree: ast.Module) -> None:
    """Infer return annotations for `@classmethod` helpers returning tuples of `cls.<const>`."""
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        const_tys: dict[str, str] = {}
        for mem in cls.body:
            if (
                isinstance(mem, ast.Assign)
                and len(mem.targets) == 1
                and isinstance(mem.targets[0], ast.Name)
                and isinstance(mem.value, ast.Constant)
            ):
                val = mem.value.value
                if isinstance(val, bool):
                    const_tys[mem.targets[0].id] = "bool"
                elif isinstance(val, int):
                    const_tys[mem.targets[0].id] = "int"
                elif isinstance(val, float):
                    const_tys[mem.targets[0].id] = "float"
                elif isinstance(val, str):
                    const_tys[mem.targets[0].id] = "str"
        if not const_tys:
            continue
        for mem in cls.body:
            if (
                not isinstance(mem, ast.FunctionDef)
                or mem.returns is not None
                or not any(
                    isinstance(d, ast.Name) and d.id == "classmethod" for d in mem.decorator_list
                )
                or not mem.args.args
            ):
                continue
            cls_arg = mem.args.args[0].arg
            loc_tys: dict[str, str] = {}
            for a in mem.args.args[1:]:
                if isinstance(a.annotation, ast.Name):
                    loc_tys[a.arg] = a.annotation.id

            def _ty_of(
                e: ast.expr,
                _ct: dict[str, str] = const_tys,
                _lt: dict[str, str] = loc_tys,
                _ca: str = cls_arg,
            ) -> str | None:
                if isinstance(e, ast.Name) and e.id in _lt:
                    return _lt[e.id]
                if (
                    isinstance(e, ast.Attribute)
                    and isinstance(e.value, ast.Name)
                    and e.value.id == _ca
                    and e.attr in _ct
                ):
                    return _ct[e.attr]
                if isinstance(e, ast.IfExp):
                    bt = _ty_of(e.body)
                    et = _ty_of(e.orelse)
                    return bt if bt is not None and bt == et else None
                if isinstance(e, ast.Constant):
                    if isinstance(e.value, bool):
                        return "bool"
                    if isinstance(e.value, int):
                        return "int"
                    if isinstance(e.value, float):
                        return "float"
                    if isinstance(e.value, str):
                        return "str"
                return None

            ret_ann: ast.expr | None = None
            for st in mem.body:
                if (
                    isinstance(st, ast.Assign)
                    and len(st.targets) == 1
                    and isinstance(st.targets[0], ast.Name)
                ):
                    ty_s = _ty_of(st.value)
                    if ty_s is not None:
                        loc_tys[st.targets[0].id] = ty_s
                elif isinstance(st, ast.Return) and st.value is not None:
                    if isinstance(st.value, ast.Tuple) and st.value.elts:
                        etys = [_ty_of(el) for el in st.value.elts]
                        if all(t is not None for t in etys):
                            ret_ann = ast.Subscript(
                                value=ast.Name("tuple", ast.Load()),
                                slice=ast.Tuple(
                                    elts=[ast.Name(t, ast.Load()) for t in etys if t is not None],
                                    ctx=ast.Load(),
                                ),
                                ctx=ast.Load(),
                            )
                    else:
                        single = _ty_of(st.value)
                        if single is not None:
                            ret_ann = ast.Name(single, ast.Load())
            if ret_ann is not None:
                mem.returns = ret_ann


def _split_multi_item_with(tree: ast.Module) -> None:
    """Rewrite multi-item `with a, b: body` into nested single-item `with a: with b: body`."""

    class _WithSplit(ast.NodeTransformer):
        def visit_With(self, node: ast.With) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if len(node.items) <= 1:
                return node
            body = node.body
            for item in reversed(node.items[1:]):
                body = [ast.copy_location(ast.With(items=[item], body=body), node)]
            node.items = [node.items[0]]
            node.body = body
            return node

    _WithSplit().visit(tree)


def _strip_noop_os_walk_onerror(tree: ast.Module) -> None:
    """Drop no-op `onerror=lambda e: None` from `os.walk(...)` calls in `--compat`."""
    for nd in ast.walk(tree):
        if not isinstance(nd, ast.Call) or not nd.keywords:
            continue
        is_walk = (
            isinstance(nd.func, ast.Name) and nd.func.id == "mod_os__walk"
        ) or (
            isinstance(nd.func, ast.Attribute)
            and nd.func.attr == "walk"
            and isinstance(nd.func.value, ast.Name)
            and nd.func.value.id == "os"
        )
        if not is_walk:
            continue
        nd.keywords = [
            kw
            for kw in nd.keywords
            if not (
                kw.arg == "onerror"
                and isinstance(kw.value, ast.Lambda)
                and isinstance(kw.value.body, ast.Constant)
                and kw.value.body.value is None
            )
        ]


def _lower_dataclass_asdict(tree: ast.Module) -> None:
    """Lower `from dataclasses import asdict` into synthesized `__pyfasm_asdict__` methods."""
    aliases: set[str] = set()
    new_body: list[ast.stmt] = []
    for st in tree.body:
        if isinstance(st, ast.ImportFrom) and st.module == "dataclasses":
            kept: list[ast.alias] = []
            for a in st.names:
                if a.name == "asdict":
                    aliases.add(a.asname or a.name)
                else:
                    kept.append(a)
            if kept:
                st.names = kept
                new_body.append(st)
            continue
        new_body.append(st)
    if not aliases:
        return
    tree.body = new_body

    dc_names: set[str] = set()
    dc_classes: list[ast.ClassDef] = []
    for st in tree.body:
        if not isinstance(st, ast.ClassDef) or st.name.startswith("mod_"):
            continue
        is_dc = any(
            (isinstance(d, ast.Name) and d.id == "dataclass")
            or (
                isinstance(d, ast.Call)
                and isinstance(d.func, ast.Name)
                and d.func.id == "dataclass"
            )
            or (isinstance(d, ast.Attribute) and d.attr == "dataclass")
            for d in st.decorator_list
        )
        if is_dc:
            dc_names.add(st.name)
            dc_classes.append(st)

    for cls in dc_classes:
        if any(isinstance(m, ast.FunctionDef) and m.name == "__pyfasm_asdict__" for m in cls.body):
            continue
        keys: list[ast.expr | None] = []
        vals: list[ast.expr] = []
        for mem in cls.body:
            if not isinstance(mem, ast.AnnAssign) or not isinstance(mem.target, ast.Name):
                continue
            ann = mem.annotation
            if (
                isinstance(ann, ast.Subscript)
                and isinstance(ann.value, ast.Name)
                and ann.value.id == "ClassVar"
            ):
                continue
            fname = mem.target.id
            f_attr: ast.expr = ast.Attribute(
                value=ast.Name(id="self", ctx=ast.Load()),
                attr=fname,
                ctx=ast.Load(),
            )
            if isinstance(ann, ast.Name) and ann.id in dc_names:
                f_attr = ast.Call(
                    func=ast.Attribute(value=f_attr, attr="__pyfasm_asdict__", ctx=ast.Load()),
                    args=[],
                    keywords=[],
                )
            keys.append(ast.Constant(value=fname))
            vals.append(f_attr)
        ret_ann: ast.expr = ast.Subscript(
            value=ast.Name(id="dict", ctx=ast.Load()),
            slice=ast.Tuple(
                elts=[
                    ast.Name(id="str", ctx=ast.Load()),
                    ast.Name(id="Any" if keys else "str", ctx=ast.Load()),
                ],
                ctx=ast.Load(),
            ),
            ctx=ast.Load(),
        )
        helper_fn = ast.FunctionDef(
            name="__pyfasm_asdict__",
            args=ast.arguments(
                posonlyargs=[],
                args=[ast.arg(arg="self", annotation=None)],
                vararg=None,
                kwonlyargs=[],
                kw_defaults=[],
                kwarg=None,
                defaults=[],
            ),
            body=[ast.Return(value=ast.Dict(keys=keys, values=vals))],
            decorator_list=[],
            returns=ret_ann,
        )
        cls.body.append(helper_fn)

    class _AsdictRewriter(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            self.generic_visit(node)
            if (
                isinstance(node.func, ast.Name)
                and node.func.id in aliases
                and len(node.args) == 1
                and not node.keywords
            ):
                repl = ast.Call(
                    func=ast.Attribute(
                        value=node.args[0],
                        attr="__pyfasm_asdict__",
                        ctx=ast.Load(),
                    ),
                    args=[],
                    keywords=[],
                )
                return ast.copy_location(repl, node)
            return node

    _AsdictRewriter().visit(tree)
    has_any_imp = any(
        isinstance(s, ast.ImportFrom)
        and s.module == "typing"
        and any(a.name == "Any" for a in s.names)
        for s in tree.body
    )
    if not has_any_imp:
        ins_idx = 0
        while ins_idx < len(tree.body) and (
            (
                isinstance(tree.body[ins_idx], ast.Expr)
                and isinstance(getattr(tree.body[ins_idx], "value", None), ast.Constant)
            )
            or (
                isinstance(tree.body[ins_idx], ast.ImportFrom)
                and getattr(tree.body[ins_idx], "module", None) == "__future__"
            )
        ):
            ins_idx += 1
        tree.body.insert(
            ins_idx,
            ast.ImportFrom(
                module="typing",
                names=[ast.alias(name="Any", asname=None)],
                level=0,
            ),
        )


def _resolve_dataclass_class_const_defaults(tree: ast.Module) -> None:
    """Inline `field: T = Palette.GOLD` defaults in `@dataclass` using constant class attributes."""
    cls_consts: dict[str, dict[str, ast.expr]] = {}
    for st in tree.body:
        if not isinstance(st, ast.ClassDef) or st.name.startswith("mod_"):
            continue
        cmap: dict[str, ast.expr] = {}
        for mem in st.body:
            if (
                isinstance(mem, ast.Assign)
                and len(mem.targets) == 1
                and isinstance(mem.targets[0], ast.Name)
                and _is_pure_literal_expr(mem.value)
            ):
                cmap[mem.targets[0].id] = mem.value
            elif (
                isinstance(mem, ast.AnnAssign)
                and isinstance(mem.target, ast.Name)
                and mem.value is not None
                and _is_pure_literal_expr(mem.value)
            ):
                cmap[mem.target.id] = mem.value
        if cmap:
            cls_consts[st.name] = cmap
    if not cls_consts:
        return
    for st in tree.body:
        if not isinstance(st, ast.ClassDef) or st.name.startswith("mod_"):
            continue
        if not any(isinstance(d, ast.Name) and d.id == "dataclass" for d in st.decorator_list):
            continue
        for mem in st.body:
            if (
                isinstance(mem, ast.AnnAssign)
                and isinstance(mem.value, ast.Attribute)
                and isinstance(mem.value.value, ast.Name)
                and mem.value.value.id in cls_consts
                and mem.value.attr in cls_consts[mem.value.value.id]
            ):
                repl = copy.deepcopy(cls_consts[mem.value.value.id][mem.value.attr])
                ast.copy_location(repl, mem.value)
                mem.value = repl
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        for di, dval in enumerate(fn.args.defaults):
            if (
                isinstance(dval, ast.Attribute)
                and isinstance(dval.value, ast.Name)
                and dval.value.id in cls_consts
                and dval.attr in cls_consts[dval.value.id]
            ):
                repl = copy.deepcopy(cls_consts[dval.value.id][dval.attr])
                ast.copy_location(repl, dval)
                fn.args.defaults[di] = repl
        for ki, kval in enumerate(fn.args.kw_defaults):
            if (
                isinstance(kval, ast.Attribute)
                and isinstance(kval.value, ast.Name)
                and kval.value.id in cls_consts
                and kval.attr in cls_consts[kval.value.id]
            ):
                repl = copy.deepcopy(cls_consts[kval.value.id][kval.attr])
                ast.copy_location(repl, kval)
                fn.args.kw_defaults[ki] = repl


def _lower_dataclass_nonconst_defaults(tree: ast.Module) -> None:
    """In `--compat`, lower non-literal `@dataclass` defaults `x: T = expr`
    to `x: T = field(default_factory=lambda: expr)` so `parser.py` evaluates them in `__init__`."""
    field_name = ""
    has_dc_import = False
    dc_imp_stmt: ast.ImportFrom | None = None
    for st in tree.body:
        if isinstance(st, ast.ImportFrom) and st.module == "dataclasses":
            has_dc_import = True
            dc_imp_stmt = st
            for a in st.names:
                if a.name == "field":
                    field_name = a.asname or a.name
                    break

    def _is_dc_cls(cls: ast.ClassDef) -> bool:
        return any(
            (isinstance(d, ast.Name) and d.id == "dataclass")
            or (
                isinstance(d, ast.Call)
                and isinstance(d.func, ast.Name)
                and d.func.id == "dataclass"
            )
            or (isinstance(d, ast.Attribute) and d.attr == "dataclass")
            for d in cls.decorator_list
        )

    def _is_const_default(val: ast.expr) -> bool:
        if isinstance(val, ast.Constant):
            return True
        if (
            isinstance(val, ast.UnaryOp)
            and isinstance(val.op, (ast.UAdd, ast.USub))
            and isinstance(val.operand, ast.Constant)
            and isinstance(val.operand.value, (int, float))
        ):
            return True
        return bool(isinstance(val, ast.Tuple) and all(_is_const_default(e) for e in val.elts))

    def _is_field_call(val: ast.expr) -> bool:
        return isinstance(val, ast.Call) and (
            (isinstance(val.func, ast.Name) and val.func.id in (field_name, "field"))
            or (isinstance(val.func, ast.Attribute) and val.func.attr == "field")
        )

    changed = False
    for st in tree.body:
        if not isinstance(st, ast.ClassDef) or st.name.startswith("mod_"):
            continue
        if not _is_dc_cls(st):
            continue
        for mem in st.body:
            if (
                isinstance(mem, ast.AnnAssign)
                and isinstance(mem.target, ast.Name)
                and mem.value is not None
                and not _is_const_default(mem.value)
                and not _is_field_call(mem.value)
            ):
                if not field_name:
                    field_name = "field"
                    if has_dc_import and dc_imp_stmt is not None:
                        dc_imp_stmt.names.append(ast.alias(name="field", asname=None))
                    else:
                        ins_at = 0
                        while ins_at < len(tree.body):
                            cur_hd = tree.body[ins_at]
                            if (
                                isinstance(cur_hd, ast.ImportFrom)
                                and cur_hd.module == "__future__"
                            ) or (
                                isinstance(cur_hd, ast.Expr)
                                and isinstance(cur_hd.value, ast.Constant)
                            ):
                                ins_at += 1
                            else:
                                break
                        new_imp = ast.ImportFrom(
                            module="dataclasses",
                            names=[ast.alias(name="field", asname=None)],
                            level=0,
                        )
                        tree.body.insert(ins_at, new_imp)
                        dc_imp_stmt = new_imp
                        has_dc_import = True
                lam = ast.Lambda(
                    args=ast.arguments(
                        posonlyargs=[],
                        args=[],
                        vararg=None,
                        kwonlyargs=[],
                        kw_defaults=[],
                        kwarg=None,
                        defaults=[],
                    ),
                    body=mem.value,
                )
                wrapped = ast.Call(
                    func=ast.Name(id=field_name, ctx=ast.Load()),
                    args=[],
                    keywords=[ast.keyword(arg="default_factory", value=lam)],
                )
                ast.copy_location(lam, mem.value)
                ast.copy_location(wrapped, mem.value)
                mem.value = wrapped
                changed = True
    if changed:
        ast.fix_missing_locations(tree)


def _strip_unused_dataclass_field(tree: ast.Module) -> None:
    """Drop `from dataclasses import field` when `field` is never referenced in the module."""
    has_field_import = False
    for stmt in tree.body:
        if isinstance(stmt, ast.ImportFrom) and stmt.module == "dataclasses":
            for alias in stmt.names:
                if alias.name == "field":
                    has_field_import = True
    if not has_field_import:
        return
    used = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id == "field" and isinstance(node.ctx, ast.Load):
            used = True
            break
    if used:
        return
    new_body: list[ast.stmt] = []
    for stmt in tree.body:
        if isinstance(stmt, ast.ImportFrom) and stmt.module == "dataclasses":
            kept = [a for a in stmt.names if a.name != "field"]
            if kept:
                stmt.names = kept
                new_body.append(stmt)
        else:
            new_body.append(stmt)
    tree.body = new_body


def _is_var_tuple(node: ast.AST | None) -> bool:
    return (
        isinstance(node, ast.Subscript)
        and isinstance(node.value, ast.Name)
        and node.value.id in ("Tuple", "tuple")
        and isinstance(node.slice, ast.Tuple)
        and len(node.slice.elts) == 2
        and isinstance(node.slice.elts[1], ast.Constant)
        and node.slice.elts[1].value is Ellipsis
    )


def _is_var_tuple_int(node: ast.AST | None) -> bool:
    return (
        _is_var_tuple(node)
        and isinstance(node, ast.Subscript)
        and isinstance(node.slice, ast.Tuple)
        and isinstance(node.slice.elts[0], ast.Name)
        and node.slice.elts[0].id == "int"
    )


def _is_obj_or_any(node: ast.AST | None) -> bool:
    return isinstance(node, ast.Name) and node.id in ("object", "Any")


def _rewrite_var_tuple_annotations(tree: ast.Module) -> None:
    """Replace `Tuple[T, ...]` hints with concrete fixed-arity tuples or drop when inferable.

    For heterogeneous dict-of-dicts annotations (like `THEMES: Dict[str, Dict[str, Tuple[int,...]]]`
    or `Dict[str, Dict[str, object]]` holding `"name": str` alongside RGB 3-tuples), drop the outer
    annotation so `TypedDictType` inference computes the exact static layout.
    """
    for i, stmt in enumerate(tree.body):
        if (
            isinstance(stmt, ast.AnnAssign)
            and isinstance(stmt.target, ast.Name)
            and stmt.value is not None
            and (
                (
                    isinstance(stmt.value, ast.Dict)
                    and isinstance(stmt.annotation, ast.Subscript)
                    and isinstance(stmt.annotation.value, ast.Name)
                    and stmt.annotation.value.id in ("Dict", "dict")
                    and isinstance(stmt.annotation.slice, ast.Tuple)
                    and len(stmt.annotation.slice.elts) == 2
                    and isinstance(stmt.annotation.slice.elts[1], ast.Subscript)
                    and isinstance(stmt.annotation.slice.elts[1].value, ast.Name)
                    and stmt.annotation.slice.elts[1].value.id in ("Dict", "dict")
                    and any(
                        _is_var_tuple_int(n) or _is_obj_or_any(n)
                        for n in ast.walk(stmt.annotation)
                    )
                )
                or (
                    isinstance(stmt.value, ast.Tuple)
                    and bool(stmt.value.elts)
                    and _is_var_tuple(stmt.annotation)
                )
            )
        ):
            assign = ast.Assign(targets=[stmt.target], value=stmt.value)
            ast.copy_location(assign, stmt)
            tree.body[i] = assign

    # Infer fixed arity for non-int `tuple[T, ...]` / `Tuple[T, ...]` parameters when all
    # call sites pass literal tuples of the same length.
    cls_methods: dict[int, bool] = {}
    for cls_nd in ast.walk(tree):
        if isinstance(cls_nd, ast.ClassDef):
            for body_st in cls_nd.body:
                if isinstance(body_st, ast.FunctionDef):
                    is_static = any(
                        isinstance(d, ast.Name) and d.id == "staticmethod"
                        for d in body_st.decorator_list
                    )
                    cls_methods[id(body_st)] = is_static

    calls_by_name: dict[str, list[tuple[ast.Call, bool]]] = {}
    for c_nd in ast.walk(tree):
        if not isinstance(c_nd, ast.Call):
            continue
        if isinstance(c_nd.func, ast.Name):
            calls_by_name.setdefault(c_nd.func.id, []).append((c_nd, False))
        elif isinstance(c_nd.func, ast.Attribute):
            calls_by_name.setdefault(c_nd.func.attr, []).append((c_nd, True))

    for fn_nd in ast.walk(tree):
        if not isinstance(fn_nd, ast.FunctionDef):
            continue
        all_args = (*fn_nd.args.posonlyargs, *fn_nd.args.args, *fn_nd.args.kwonlyargs)
        pos_count = len(fn_nd.args.posonlyargs) + len(fn_nd.args.args)
        in_cls = id(fn_nd) in cls_methods
        is_static = cls_methods.get(id(fn_nd), False)
        sites = calls_by_name.get(fn_nd.name, [])
        if not sites:
            continue
        for idx, arg in enumerate(all_args):
            if arg.annotation is None or not _is_var_tuple(arg.annotation):
                continue
            call_pos = idx - 1 if (in_cls and not is_static) else idx
            if call_pos < 0:
                continue
            arities: set[int] = set()
            valid = True
            matched = 0
            for call_nd, is_attr in sites:
                if not in_cls and is_attr:
                    continue
                if in_cls and not is_attr:
                    continue
                arg_expr: ast.expr | None = None
                if idx < pos_count and call_pos < len(call_nd.args):
                    arg_expr = call_nd.args[call_pos]
                else:
                    for kw in call_nd.keywords:
                        if kw.arg == arg.arg:
                            arg_expr = kw.value
                            break
                if arg_expr is None:
                    continue
                matched += 1
                if isinstance(arg_expr, ast.Tuple) and arg_expr.elts:
                    arities.add(len(arg_expr.elts))
                else:
                    valid = False
                    break
            if valid and matched > 0 and len(arities) == 1:
                arity = next(iter(arities))
                assert isinstance(arg.annotation, ast.Subscript)
                assert isinstance(arg.annotation.slice, ast.Tuple)
                elem_ann = arg.annotation.slice.elts[0]
                rep = ast.Subscript(
                    value=ast.Name(id="tuple", ctx=ast.Load()),
                    slice=ast.Tuple(
                        elts=[copy.deepcopy(elem_ann) for _ in range(arity)],
                        ctx=ast.Load(),
                    ),
                    ctx=ast.Load(),
                )
                arg.annotation = ast.copy_location(rep, arg.annotation)

    class _TupleRewriter(ast.NodeTransformer):
        def __init__(self, arity: int = 3, *, allow_nested: bool = False) -> None:
            self._arity = arity
            self._allow_nested = allow_nested
            self._in_tuple_arg = False
            self._in_dict_key = False

        def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
            if _is_var_tuple_int(node):
                if self._in_tuple_arg and not self._in_dict_key and not self._allow_nested:
                    return node
                rep = ast.Subscript(
                    value=ast.Name(id="tuple", ctx=ast.Load()),
                    slice=ast.Tuple(
                        elts=[ast.Name(id="int", ctx=ast.Load()) for _ in range(self._arity)],
                        ctx=ast.Load(),
                    ),
                    ctx=ast.Load(),
                )
                return ast.copy_location(rep, node)
            if (
                isinstance(node.value, ast.Name)
                and node.value.id in ("Dict", "dict")
                and isinstance(node.slice, ast.Tuple)
                and len(node.slice.elts) == 2
            ):
                prev_k = self._in_dict_key
                self._in_dict_key = True
                node.slice.elts[0] = self.visit(node.slice.elts[0])
                self._in_dict_key = prev_k
                node.slice.elts[1] = self.visit(node.slice.elts[1])
                return node
            if (
                isinstance(node.value, ast.Name)
                and node.value.id in ("Tuple", "tuple")
                and isinstance(node.slice, ast.Tuple)
            ):
                prev = self._in_tuple_arg
                self._in_tuple_arg = True
                node.slice = self.visit(node.slice)
                self._in_tuple_arg = prev
                return node
            return self.generic_visit(node)

    def _fn_uses_pygame_draw(fn: ast.FunctionDef) -> bool:
        for nd in ast.walk(fn):
            if (
                isinstance(nd, ast.Attribute)
                and nd.attr == "draw"
                and isinstance(nd.value, ast.Name)
                and nd.value.id == "pygame"
            ) or (isinstance(nd, ast.Name) and nd.id.startswith("mod_pygame__draw__")):
                return True
        return False

    def _is_direct_color_hint(ann: ast.expr) -> bool:
        if _is_var_tuple_int(ann):
            return True
        if (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and ann.value.id == "Optional"
            and _is_var_tuple_int(ann.slice)
        ):
            return True
        if isinstance(ann, ast.BinOp) and isinstance(ann.op, ast.BitOr):
            return (
                _is_var_tuple_int(ann.left)
                and isinstance(ann.right, ast.Constant)
                and ann.right.value is None
            ) or (
                _is_var_tuple_int(ann.right)
                and isinstance(ann.left, ast.Constant)
                and ann.left.value is None
            )
        return False

    rgba_rw = _TupleRewriter(arity=4, allow_nested=True)
    widened_cls_cache_attrs: dict[int, set[str]] = {}
    cls_of_fn: dict[int, ast.ClassDef] = {}
    for cls_nd in ast.walk(tree):
        if isinstance(cls_nd, ast.ClassDef):
            for body_st in cls_nd.body:
                if isinstance(body_st, ast.FunctionDef):
                    cls_of_fn[id(body_st)] = cls_nd

    for nd in ast.walk(tree):
        if isinstance(nd, ast.FunctionDef) and _fn_uses_pygame_draw(nd):
            starred_names = {
                sub.value.id
                for sub in ast.walk(nd)
                if isinstance(sub, ast.Starred) and isinstance(sub.value, ast.Name)
            }
            widened_params: set[str] = set()
            for arg in (*nd.args.posonlyargs, *nd.args.args, *nd.args.kwonlyargs):
                if (
                    arg.arg not in starred_names
                    and arg.annotation is not None
                    and _is_direct_color_hint(arg.annotation)
                ):
                    arg.annotation = rgba_rw.visit(arg.annotation)
                    widened_params.add(arg.arg)
            parent_cls = cls_of_fn.get(id(nd))
            if widened_params and parent_cls is not None:
                key_locals: set[str] = set()
                for sub in ast.walk(nd):
                    if (
                        isinstance(sub, ast.Assign)
                        and len(sub.targets) == 1
                        and isinstance(sub.targets[0], ast.Name)
                        and isinstance(sub.value, ast.Tuple)
                        and any(
                            isinstance(el, ast.Name) and el.id in widened_params
                            for el in sub.value.elts
                        )
                    ):
                        key_locals.add(sub.targets[0].id)
                cache_attrs = widened_cls_cache_attrs.setdefault(id(parent_cls), set())
                for sub in ast.walk(nd):
                    if (
                        isinstance(sub, ast.Subscript)
                        and isinstance(sub.value, ast.Attribute)
                        and isinstance(sub.value.value, ast.Name)
                        and sub.value.value.id == "self"
                    ):
                        sl = sub.slice
                        uses_widened = (
                            isinstance(sl, ast.Name) and sl.id in key_locals
                        ) or (
                            isinstance(sl, ast.Tuple)
                            and any(
                                isinstance(el, ast.Name) and el.id in widened_params
                                for el in sl.elts
                            )
                        )
                        if uses_widened:
                            cache_attrs.add(sub.value.attr)

    if widened_cls_cache_attrs:
        for cls_nd in ast.walk(tree):
            if not isinstance(cls_nd, ast.ClassDef):
                continue
            attrs = widened_cls_cache_attrs.get(id(cls_nd))
            if not attrs:
                continue
            for sub in ast.walk(cls_nd):
                if (
                    isinstance(sub, ast.AnnAssign)
                    and isinstance(sub.target, ast.Attribute)
                    and isinstance(sub.target.value, ast.Name)
                    and sub.target.value.id == "self"
                    and sub.target.attr in attrs
                    and isinstance(sub.annotation, ast.Subscript)
                    and isinstance(sub.annotation.value, ast.Name)
                    and sub.annotation.value.id in ("Dict", "dict")
                    and isinstance(sub.annotation.slice, ast.Tuple)
                    and len(sub.annotation.slice.elts) == 2
                    and isinstance(sub.annotation.slice.elts[0], ast.Subscript)
                    and isinstance(sub.annotation.slice.elts[0].value, ast.Name)
                    and sub.annotation.slice.elts[0].value.id in ("Tuple", "tuple")
                ):
                    sub.annotation.slice.elts[0] = rgba_rw.visit(sub.annotation.slice.elts[0])

    _TupleRewriter(arity=3).visit(tree)


def _inline_forwarding_helpers(tree: ast.Module) -> None:
    """Inline simple nested `def helper(fn, *args, **kwargs):` call forwarders."""

    class _Subst(ast.NodeTransformer):
        def __init__(
            self,
            fn_param: str,
            fn_expr: ast.expr,
            vararg: str | None,
            pos_args: list[ast.expr],
            kwarg: str | None,
            kws: list[ast.keyword],
        ) -> None:
            self.fn_param = fn_param
            self.fn_expr = fn_expr
            self.vararg = vararg
            self.pos_args = pos_args
            self.kwarg = kwarg
            self.kws = kws

        def visit_Call(self, node: ast.Call) -> ast.AST:
            if isinstance(node.func, ast.Name) and node.func.id == self.fn_param:
                new_args: list[ast.expr] = []
                for a in node.args:
                    if (
                        isinstance(a, ast.Starred)
                        and self.vararg is not None
                        and isinstance(a.value, ast.Name)
                        and a.value.id == self.vararg
                    ):
                        new_args.extend(copy.deepcopy(p) for p in self.pos_args)
                    else:
                        new_args.append(self.visit(a))
                new_kws: list[ast.keyword] = []
                for kw in node.keywords:
                    if (
                        kw.arg is None
                        and self.kwarg is not None
                        and isinstance(kw.value, ast.Name)
                        and kw.value.id == self.kwarg
                    ):
                        new_kws.extend(copy.deepcopy(k) for k in self.kws)
                    else:
                        new_kws.append(ast.keyword(arg=kw.arg, value=self.visit(kw.value)))
                rebuilt = ast.Call(
                    func=copy.deepcopy(self.fn_expr), args=new_args, keywords=new_kws
                )
                return ast.copy_location(rebuilt, node)
            return self.generic_visit(node)

    def process_body(stmts: list[ast.stmt]) -> list[ast.stmt]:
        helpers: dict[str, ast.FunctionDef] = {}
        out: list[ast.stmt] = []
        for st in stmts:
            if (
                isinstance(st, ast.FunctionDef)
                and (st.args.vararg or st.args.kwarg)
                and len(st.args.args) == 1
                and not st.args.posonlyargs
                and not st.args.kwonlyargs
                and not st.decorator_list
                and all(
                    isinstance(b, ast.Expr) and isinstance(b.value, ast.Call) for b in st.body
                )
            ):
                helpers[st.name] = st
                continue
            if isinstance(st, (ast.FunctionDef, ast.ClassDef)):
                st.body = process_body(st.body)
                out.append(st)
            elif isinstance(st, (ast.If, ast.For, ast.While)):
                st.body = expand_calls(st.body, helpers)
                st.orelse = expand_calls(st.orelse, helpers)
                out.append(st)
            else:
                out.append(st)
        return expand_calls(out, helpers) if helpers else out

    def expand_calls(stmts: list[ast.stmt], helpers: dict[str, ast.FunctionDef]) -> list[ast.stmt]:
        res: list[ast.stmt] = []
        for st in stmts:
            if (
                isinstance(st, ast.Expr)
                and isinstance(st.value, ast.Call)
                and isinstance(st.value.func, ast.Name)
                and st.value.func.id in helpers
                and st.value.args
            ):
                helper = helpers[st.value.func.id]
                fn_param = helper.args.args[0].arg
                vararg = helper.args.vararg.arg if helper.args.vararg else None
                kwarg = helper.args.kwarg.arg if helper.args.kwarg else None
                sub = _Subst(
                    fn_param,
                    st.value.args[0],
                    vararg,
                    st.value.args[1:],
                    kwarg,
                    st.value.keywords,
                )
                for b in helper.body:
                    cloned = sub.visit(copy.deepcopy(b))
                    assert isinstance(cloned, ast.stmt)
                    ast.fix_missing_locations(cloned)
                    res.append(cloned)
            elif isinstance(st, (ast.If, ast.For, ast.While)):
                st.body = expand_calls(st.body, helpers)
                st.orelse = expand_calls(st.orelse, helpers)
                res.append(st)
            else:
                res.append(st)
        return res

    tree.body = process_body(tree.body)


def _expr_looks_float(expr: ast.expr) -> bool:
    stack: list[ast.AST] = [expr]
    while stack:
        n = stack.pop()
        if (
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Name)
            and n.func.id in ("int", "bool", "len")
        ):
            continue
        if isinstance(n, ast.Constant) and isinstance(n.value, float):
            return True
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div):
            return True
        stack.extend(ast.iter_child_nodes(n))
    return False


def _widen_int_to_float_locals(tree: ast.Module) -> None:
    """Annotate unannotated locals initialized before a later float assignment as `float`."""

    _NON_SCALAR_EXPR = (
        ast.List,
        ast.Dict,
        ast.Set,
        ast.Tuple,
        ast.ListComp,
        ast.SetComp,
        ast.DictComp,
        ast.GeneratorExp,
    )

    def _is_non_scalar_literal(expr: ast.expr) -> bool:
        if isinstance(expr, _NON_SCALAR_EXPR):
            return True
        if isinstance(expr, ast.BinOp) and isinstance(expr.op, (ast.Add, ast.Mult)):
            return _is_non_scalar_literal(expr.left) or _is_non_scalar_literal(expr.right)
        return isinstance(expr, ast.Constant) and isinstance(
            expr.value, (str, bytes, type(None))
        )

    def process_fn(stmts: list[ast.stmt]) -> None:
        ann_names: set[str] = set()
        float_reassigned: set[str] = set()
        first_assign: dict[str, int] = {}
        for idx, st in enumerate(stmts):
            if isinstance(st, ast.FunctionDef):
                process_fn(st.body)
                continue
            if isinstance(st, ast.ClassDef):
                for m in st.body:
                    if isinstance(m, ast.FunctionDef):
                        process_fn(m.body)
                continue
            if isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name):
                ann_names.add(st.target.id)
            elif (
                isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Name)
                and not _is_non_scalar_literal(st.value)
            ):
                first_assign.setdefault(st.targets[0].id, idx)
            for node in ast.walk(st):
                if isinstance(node, ast.FunctionDef) and node is not st:
                    continue
                if (
                    isinstance(node, ast.Assign)
                    and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name)
                    and not _is_non_scalar_literal(node.value)
                    and _expr_looks_float(node.value)
                ):
                    nm = node.targets[0].id
                    if nm in first_assign and stmts[first_assign[nm]] is not node:
                        float_reassigned.add(nm)
        for nm in float_reassigned - ann_names:
            idx = first_assign[nm]
            old = stmts[idx]
            assert isinstance(old, ast.Assign) and isinstance(old.targets[0], ast.Name)
            new_st = ast.AnnAssign(
                target=old.targets[0],
                annotation=ast.Name(id="float", ctx=ast.Load()),
                value=old.value,
                simple=1,
            )
            ast.copy_location(new_st, old)
            stmts[idx] = new_st

    process_fn(tree.body)


def _sa_coord(idx: int) -> ast.expr:
    return ast.Subscript(
        value=ast.Name("_sa_p", ast.Load()), slice=ast.Constant(idx), ctx=ast.Load()
    )


def _sa_dim(dim: str, half: bool = False) -> ast.expr:
    attr = ast.Attribute(ast.Name("_sa_r", ast.Load()), dim, ast.Load())
    return ast.BinOp(attr, ast.FloorDiv(), ast.Constant(2)) if half else attr


def _sa_sub(idx: int, dim: str, half: bool = False) -> ast.expr:
    return ast.BinOp(_sa_coord(idx), ast.Sub(), _sa_dim(dim, half))


_RECT_ANCHORS: tuple[tuple[str, ast.expr, ast.expr], ...] = (
    ("topleft", _sa_coord(0), _sa_coord(1)),
    ("topright", _sa_sub(0, "w"), _sa_coord(1)),
    ("bottomleft", _sa_coord(0), _sa_sub(1, "h")),
    ("bottomright", _sa_sub(0, "w"), _sa_sub(1, "h")),
    ("center", _sa_sub(0, "w", True), _sa_sub(1, "h", True)),
    ("midtop", _sa_sub(0, "w", True), _sa_coord(1)),
    ("midbottom", _sa_sub(0, "w", True), _sa_sub(1, "h")),
    ("midleft", _sa_coord(0), _sa_sub(1, "h", True)),
    ("midright", _sa_sub(0, "w"), _sa_sub(1, "h", True)),
)


def _expand_chained_assigns(tree: ast.Module) -> None:
    """Expand `a = b = expr` into sequential single-target assignments."""
    counter = [0]

    def rewrite_list(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        for st in stmts:
            if isinstance(st, (ast.FunctionDef, ast.ClassDef)):
                st.body = rewrite_list(st.body)
                out.append(st)
            elif isinstance(st, (ast.If, ast.For, ast.While)):
                st.body = rewrite_list(st.body)
                st.orelse = rewrite_list(st.orelse)
                out.append(st)
            elif isinstance(st, ast.With):
                st.body = rewrite_list(st.body)
                out.append(st)
            elif isinstance(st, ast.Try):
                st.body = rewrite_list(st.body)
                for h in st.handlers:
                    h.body = rewrite_list(h.body)
                st.orelse = rewrite_list(st.orelse)
                st.finalbody = rewrite_list(st.finalbody)
                out.append(st)
            elif isinstance(st, ast.Assign) and len(st.targets) > 1:
                if isinstance(st.value, (ast.Constant, ast.Name)):
                    for tgt in st.targets:
                        a = ast.Assign(targets=[tgt], value=copy.deepcopy(st.value))
                        ast.copy_location(a, st)
                        out.append(a)
                else:
                    tmp = f"_mt_{counter[0]}"
                    counter[0] += 1
                    first = ast.Assign(
                        targets=[ast.Name(id=tmp, ctx=ast.Store())], value=st.value
                    )
                    ast.copy_location(first, st)
                    out.append(first)
                    for tgt in st.targets:
                        a = ast.Assign(
                            targets=[tgt], value=ast.Name(id=tmp, ctx=ast.Load())
                        )
                        ast.copy_location(a, st)
                        out.append(a)
            else:
                out.append(st)
        return out

    tree.body = rewrite_list(tree.body)


def _expand_getattr_setattr_params(tree: ast.Module) -> None:
    """Expand `getattr(self, p)` / `setattr(self, p, v)` when all callers pass const attr names."""
    method_owners: dict[str, int] = {}
    for st in tree.body:
        if isinstance(st, ast.ClassDef) and not st.name.startswith("mod_"):
            for mem in st.body:
                if isinstance(mem, ast.FunctionDef):
                    method_owners[mem.name] = method_owners.get(mem.name, 0) + 1
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef) or _is_stdlib_mod_sym(cls.name):
            continue
        for m in cls.body:
            if not isinstance(m, ast.FunctionDef) or len(m.args.args) < 2:
                continue
            if m.args.args[0].arg != "self":
                continue
            unique_method = method_owners.get(m.name, 0) == 1
            for p_idx, p_arg in enumerate(m.args.args[1:]):
                p_nm = p_arg.arg
                has_ga_sa = any(
                    isinstance(n, ast.Call)
                    and isinstance(n.func, ast.Name)
                    and n.func.id in ("getattr", "setattr")
                    and len(n.args) in (2, 3)
                    and isinstance(n.args[0], ast.Name)
                    and n.args[0].id == "self"
                    and isinstance(n.args[1], ast.Name)
                    and n.args[1].id == p_nm
                    for n in ast.walk(m)
                )
                if not has_ga_sa:
                    continue
                # Collect `self.<m.name>(...)` in `cls`, or all `*.<m.name>(...)` when unique.
                attr_vals: list[str] = []
                call_count = 0
                ok_c = True
                search_root: ast.AST = tree if unique_method else cls
                for nd in ast.walk(search_root):
                    if not (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Attribute)
                        and nd.func.attr == m.name
                    ):
                        continue
                    if not unique_method and not (
                        isinstance(nd.func.value, ast.Name) and nd.func.value.id == "self"
                    ):
                        continue
                    call_count += 1
                    a_expr: ast.expr | None = None
                    if p_idx < len(nd.args):
                        a_expr = nd.args[p_idx]
                    else:
                        for kw in nd.keywords:
                            if kw.arg == p_nm:
                                a_expr = kw.value
                                break
                    if (
                        isinstance(a_expr, ast.Constant)
                        and isinstance(a_expr.value, str)
                        and a_expr.value.isidentifier()
                    ):
                        if a_expr.value not in attr_vals:
                            attr_vals.append(a_expr.value)
                    else:
                        ok_c = False
                        break
                if not ok_c or call_count == 0 or not attr_vals:
                    continue

                def _rw_stmts(stmts: list[ast.stmt], pn: str, avs: list[str]) -> list[ast.stmt]:
                    out_s: list[ast.stmt] = []
                    for s in stmts:
                        if isinstance(s, (ast.If, ast.While, ast.For)):
                            s.body = _rw_stmts(s.body, pn, avs)
                            s.orelse = _rw_stmts(s.orelse, pn, avs)
                            out_s.append(s)
                        elif isinstance(s, ast.With):
                            s.body = _rw_stmts(s.body, pn, avs)
                            out_s.append(s)
                        elif (
                            isinstance(s, ast.Assign)
                            and len(s.targets) == 1
                            and isinstance(s.targets[0], ast.Name)
                            and isinstance(s.value, ast.Call)
                            and isinstance(s.value.func, ast.Name)
                            and s.value.func.id == "getattr"
                            and len(s.value.args) == 2
                            and not s.value.keywords
                            and isinstance(s.value.args[0], ast.Name)
                            and s.value.args[0].id == "self"
                            and isinstance(s.value.args[1], ast.Name)
                            and s.value.args[1].id == pn
                        ):
                            tgt_nm = s.targets[0].id
                            cur_e: ast.expr = ast.Attribute(
                                ast.Name("self", ast.Load()), avs[-1], ast.Load()
                            )
                            for an in reversed(avs[:-1]):
                                cur_e = ast.IfExp(
                                    test=ast.Compare(
                                        left=ast.Name(pn, ast.Load()),
                                        ops=[ast.Eq()],
                                        comparators=[ast.Constant(an)],
                                    ),
                                    body=ast.Attribute(
                                        ast.Name("self", ast.Load()), an, ast.Load()
                                    ),
                                    orelse=cur_e,
                                )
                            asg_new = ast.Assign(
                                targets=[ast.Name(tgt_nm, ast.Store())], value=cur_e
                            )
                            ast.copy_location(asg_new, s)
                            ast.fix_missing_locations(asg_new)
                            out_s.append(asg_new)
                        elif (
                            isinstance(s, ast.Expr)
                            and isinstance(s.value, ast.Call)
                            and isinstance(s.value.func, ast.Name)
                            and s.value.func.id == "setattr"
                            and len(s.value.args) == 3
                            and not s.value.keywords
                            and isinstance(s.value.args[0], ast.Name)
                            and s.value.args[0].id == "self"
                            and isinstance(s.value.args[1], ast.Name)
                            and s.value.args[1].id == pn
                        ):
                            rhs_val = s.value.args[2]
                            cur_else: list[ast.stmt] = []
                            for an in reversed(avs):
                                asg_a = ast.Assign(
                                    targets=[
                                        ast.Attribute(
                                            ast.Name("self", ast.Load()), an, ast.Store()
                                        )
                                    ],
                                    value=copy.deepcopy(rhs_val),
                                )
                                br_a = ast.If(
                                    test=ast.Compare(
                                        left=ast.Name(pn, ast.Load()),
                                        ops=[ast.Eq()],
                                        comparators=[ast.Constant(an)],
                                    ),
                                    body=[asg_a],
                                    orelse=cur_else,
                                )
                                ast.copy_location(br_a, s)
                                ast.fix_missing_locations(br_a)
                                cur_else = [br_a]
                            out_s.extend(cur_else)
                        else:
                            out_s.append(s)
                    return out_s

                m.body = _rw_stmts(m.body, p_nm, attr_vals)


def _expand_setattr_getattr_loops(tree: ast.Module) -> None:
    """Expand `for attr, ... in [('f1', ...), ...]: setattr(obj, attr, getattr(obj, attr) ...)`."""
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        list_assigns: dict[str, ast.List] = {}
        for nd in ast.walk(fn):
            if (
                isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Name)
                and isinstance(nd.value, ast.List)
                and nd.value.elts
            ):
                list_assigns[nd.targets[0].id] = nd.value

        def _visit_stmts(stmts: list[ast.stmt], lmap: dict[str, ast.List]) -> None:
            for st in stmts:
                if isinstance(st, ast.For) and isinstance(st.target, ast.Tuple):
                    src_list: ast.List | None = None
                    if isinstance(st.iter, ast.List) and st.iter.elts:
                        src_list = st.iter
                    elif isinstance(st.iter, ast.Name) and st.iter.id in lmap:
                        src_list = lmap[st.iter.id]
                    if src_list is not None:
                        tuple_elts = [e for e in src_list.elts if isinstance(e, ast.Tuple)]
                        if len(tuple_elts) == len(src_list.elts):
                            for slot_i, tgt_e in enumerate(st.target.elts):
                                if not isinstance(tgt_e, ast.Name):
                                    continue
                                attr_nm = tgt_e.id
                                vals: list[str] = []
                                ok_v = True
                                for tup in tuple_elts:
                                    elt_i = tup.elts[slot_i] if slot_i < len(tup.elts) else None
                                    if (
                                        isinstance(elt_i, ast.Constant)
                                        and isinstance(elt_i.value, str)
                                        and elt_i.value.isidentifier()
                                    ):
                                        vals.append(elt_i.value)
                                    else:
                                        ok_v = False
                                        break
                                if not ok_v or not vals:
                                    continue
                                uniq_vals = list(dict.fromkeys(vals))
                                if any(v in {a for a, _, _ in _RECT_ANCHORS} for v in uniq_vals):
                                    continue
                                has_sa = any(
                                    isinstance(n, ast.Call)
                                    and isinstance(n.func, ast.Name)
                                    and n.func.id in ("setattr", "getattr")
                                    and len(n.args) >= 2
                                    and isinstance(n.args[1], ast.Name)
                                    and n.args[1].id == attr_nm
                                    for n in ast.walk(st)
                                )
                                if not has_sa:
                                    continue
                                _expand_attr_calls_in_stmts(st.body, attr_nm, uniq_vals)
                    _visit_stmts(st.body, lmap)
                    _visit_stmts(st.orelse, lmap)
                elif isinstance(st, (ast.If, ast.While)):
                    _visit_stmts(st.body, lmap)
                    _visit_stmts(st.orelse, lmap)
                elif isinstance(st, ast.With):
                    _visit_stmts(st.body, lmap)
                elif isinstance(st, ast.Try):
                    _visit_stmts(st.body, lmap)
                    for h in st.handlers:
                        _visit_stmts(h.body, lmap)
                    _visit_stmts(st.orelse, lmap)
                    _visit_stmts(st.finalbody, lmap)

        def _expand_attr_calls_in_stmts(
            stmts: list[ast.stmt], attr_nm: str, uniq_vals: list[str]
        ) -> None:
            for idx_s, s in enumerate(stmts):
                if isinstance(s, (ast.If, ast.While, ast.For)):
                    _expand_attr_calls_in_stmts(s.body, attr_nm, uniq_vals)
                    _expand_attr_calls_in_stmts(s.orelse, attr_nm, uniq_vals)
                elif (
                    isinstance(s, ast.Expr)
                    and isinstance(s.value, ast.Call)
                    and isinstance(s.value.func, ast.Name)
                    and s.value.func.id == "setattr"
                    and len(s.value.args) == 3
                    and not s.value.keywords
                    and isinstance(s.value.args[1], ast.Name)
                    and s.value.args[1].id == attr_nm
                ):
                    obj_e, _a_e, val_e = s.value.args
                    cur_else: list[ast.stmt] = []
                    for v_nm in reversed(uniq_vals):
                        class _SubGet(ast.NodeTransformer):
                            def __init__(self, an: str, vn: str) -> None:
                                self._an = an
                                self._vn = vn

                            def visit_Call(self, node: ast.Call) -> ast.AST:
                                node = self.generic_visit(node)  # type: ignore[assignment]
                                if (
                                    isinstance(node.func, ast.Name)
                                    and node.func.id == "getattr"
                                    and len(node.args) == 2
                                    and not node.keywords
                                    and isinstance(node.args[1], ast.Name)
                                    and node.args[1].id == self._an
                                ):
                                    rep = ast.Attribute(
                                        value=node.args[0], attr=self._vn, ctx=ast.Load()
                                    )
                                    return ast.copy_location(rep, node)
                                return node

                        rhs_v = _SubGet(attr_nm, v_nm).visit(copy.deepcopy(val_e))
                        asg_s = ast.Assign(
                            targets=[
                                ast.Attribute(
                                    value=copy.deepcopy(obj_e), attr=v_nm, ctx=ast.Store()
                                )
                            ],
                            value=rhs_v,
                        )
                        br = ast.If(
                            test=ast.Compare(
                                left=ast.Name(id=attr_nm, ctx=ast.Load()),
                                ops=[ast.Eq()],
                                comparators=[ast.Constant(value=v_nm)],
                            ),
                            body=[asg_s],
                            orelse=cur_else,
                        )
                        ast.copy_location(br, s)
                        ast.fix_missing_locations(br)
                        cur_else = [br]
                    stmts[idx_s] = cur_else[0]

        _visit_stmts(fn.body, list_assigns)


def _expand_setattr_rect_anchors(tree: ast.Module) -> None:
    """Rewrite constant `setattr(obj, 'f', v)` to `obj.f = v`, and pygame rect anchor branches."""
    rect_anchor_names = {a for a, _, _ in _RECT_ANCHORS}
    has_pygame = any(
        isinstance(n, ast.Name) and n.id.startswith("mod_pygame__") for n in ast.walk(tree)
    )

    def _subst_sa(node: ast.expr, r_name: str, p_name: str) -> ast.expr:
        class _R(ast.NodeTransformer):
            def visit_Name(self, n: ast.Name) -> ast.AST:
                if n.id == "_sa_r":
                    return ast.Name(id=r_name, ctx=n.ctx)
                if n.id == "_sa_p":
                    return ast.Name(id=p_name, ctx=n.ctx)
                return n

        res = _R().visit(copy.deepcopy(node))
        assert isinstance(res, ast.expr)
        return res

    counter = [0]

    def rewrite_list(
        stmts: list[ast.stmt],
        cls_attrs: set[str] | None = None,
        is_cls_method: bool = False,
        cls_param: str = "cls",
    ) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        for st in stmts:
            if isinstance(st, ast.ClassDef):
                c_attrs: set[str] = set()
                for mem in st.body:
                    if isinstance(mem, ast.Assign):
                        for t in mem.targets:
                            if isinstance(t, ast.Name):
                                c_attrs.add(t.id)
                    elif isinstance(mem, ast.AnnAssign) and isinstance(mem.target, ast.Name):
                        c_attrs.add(mem.target.id)
                st.body = rewrite_list(st.body, c_attrs, False, "cls")
                out.append(st)
            elif isinstance(st, ast.FunctionDef):
                is_cm = bool(
                    cls_attrs is not None
                    and st.args.args
                    and any(
                        isinstance(d, ast.Name) and d.id == "classmethod"
                        for d in st.decorator_list
                    )
                )
                c_nm = st.args.args[0].arg if is_cm else "cls"
                fn_attrs = cls_attrs
                if is_cm and cls_attrs:
                    str_consts = {
                        n.value
                        for n in ast.walk(st)
                        if isinstance(n, ast.Constant) and isinstance(n.value, str)
                    }
                    narrowed = cls_attrs & str_consts
                    if narrowed:
                        fn_attrs = narrowed
                st.body = rewrite_list(st.body, fn_attrs, is_cm, c_nm)
                out.append(st)
            elif isinstance(st, (ast.If, ast.For, ast.While)):
                st.body = rewrite_list(st.body, cls_attrs, is_cls_method, cls_param)
                st.orelse = rewrite_list(st.orelse, cls_attrs, is_cls_method, cls_param)
                out.append(st)
            elif (
                isinstance(st, ast.Expr)
                and isinstance(st.value, ast.Call)
                and isinstance(st.value.func, ast.Name)
                and st.value.func.id == "setattr"
                and len(st.value.args) == 3
                and not st.value.keywords
            ):
                obj_e, attr_e, val_e = st.value.args
                if (
                    isinstance(attr_e, ast.Constant)
                    and isinstance(attr_e.value, str)
                    and not (has_pygame and attr_e.value in rect_anchor_names)
                ):
                    attr_tgt = ast.Attribute(
                        value=obj_e, attr=attr_e.value, ctx=ast.Store()
                    )
                    ast.copy_location(attr_tgt, st)
                    direct_asg = ast.Assign(targets=[attr_tgt], value=val_e)
                    ast.copy_location(direct_asg, st)
                    ast.fix_missing_locations(direct_asg)
                    out.append(direct_asg)
                    continue
                if (
                    is_cls_method
                    and cls_attrs
                    and isinstance(obj_e, ast.Name)
                    and obj_e.id == cls_param
                ):
                    cur_c_else: list[ast.stmt] = []
                    for aname in reversed(sorted(cls_attrs)):
                        test_c = ast.Compare(
                            left=copy.deepcopy(attr_e),
                            ops=[ast.Eq()],
                            comparators=[ast.Constant(value=aname)],
                        )
                        asg_c = ast.Assign(
                            targets=[
                                ast.Attribute(
                                    value=ast.Name(id=cls_param, ctx=ast.Load()),
                                    attr=aname,
                                    ctx=ast.Store(),
                                )
                            ],
                            value=copy.deepcopy(val_e),
                        )
                        if_c = ast.If(test=test_c, body=[asg_c], orelse=cur_c_else)
                        ast.copy_location(if_c, st)
                        ast.fix_missing_locations(if_c)
                        cur_c_else = [if_c]
                    out.extend(cur_c_else)
                    continue
                if not has_pygame:
                    out.append(st)
                    continue
                idx = counter[0]
                counter[0] += 1
                p_name = f"_sa_p_{idx}"
                if isinstance(obj_e, ast.Name):
                    r_name = obj_e.id
                else:
                    r_name = f"_sa_r_{idx}"
                    bind_r = ast.Assign(
                        targets=[ast.Name(id=r_name, ctx=ast.Store())], value=obj_e
                    )
                    ast.copy_location(bind_r, st)
                    out.append(bind_r)
                bind_p = ast.Assign(
                    targets=[ast.Name(id=p_name, ctx=ast.Store())], value=val_e
                )
                ast.copy_location(bind_p, st)
                out.append(bind_p)
                cur_else: list[ast.stmt] = []
                for aname, x_expr, y_expr in reversed(_RECT_ANCHORS):
                    test = ast.Compare(
                        left=copy.deepcopy(attr_e),
                        ops=[ast.Eq()],
                        comparators=[ast.Constant(value=aname)],
                    )
                    sx = ast.Assign(
                        targets=[
                            ast.Attribute(
                                value=ast.Name(id=r_name, ctx=ast.Load()),
                                attr="x",
                                ctx=ast.Store(),
                            )
                        ],
                        value=_subst_sa(x_expr, r_name, p_name),
                    )
                    sy = ast.Assign(
                        targets=[
                            ast.Attribute(
                                value=ast.Name(id=r_name, ctx=ast.Load()),
                                attr="y",
                                ctx=ast.Store(),
                            )
                        ],
                        value=_subst_sa(y_expr, r_name, p_name),
                    )
                    branch = ast.If(test=test, body=[sx, sy], orelse=cur_else)
                    ast.copy_location(branch, st)
                    cur_else = [branch]
                out.extend(cur_else)
            else:
                out.append(st)
        return out

    tree.body = rewrite_list(tree.body)


def _wrap_join_genexp(tree: ast.Module) -> None:
    """Wrap generator expressions inside `.join()`, `min()`, `max()`, `prod()`, etc."""

    class _W(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "join"
                and len(node.args) == 1
                and not node.keywords
                and isinstance(node.args[0], ast.Tuple)
            ):
                t = node.args[0]
                lst = ast.List(elts=t.elts, ctx=ast.Load())
                ast.copy_location(lst, t)
                node.args = [lst]
            elif (
                isinstance(node.func, ast.Name)
                and node.func.id in ("min", "max")
                and not node.keywords
                and any(
                    isinstance(a, ast.Starred) and isinstance(a.value, ast.GeneratorExp)
                    for a in node.args
                )
            ):
                parts: list[ast.expr] = []
                cur_elts: list[ast.expr] = []
                for a in node.args:
                    if isinstance(a, ast.Starred) and isinstance(a.value, ast.GeneratorExp):
                        if cur_elts:
                            parts.append(ast.copy_location(ast.List(cur_elts, ast.Load()), node))
                            cur_elts = []
                        g_s = a.value
                        parts.append(
                            ast.copy_location(
                                ast.ListComp(elt=g_s.elt, generators=g_s.generators), g_s
                            )
                        )
                    elif isinstance(a, ast.Starred):
                        if cur_elts:
                            parts.append(ast.copy_location(ast.List(cur_elts, ast.Load()), node))
                            cur_elts = []
                        parts.append(a.value)
                    else:
                        cur_elts.append(a)
                if cur_elts:
                    parts.append(ast.copy_location(ast.List(cur_elts, ast.Load()), node))
                combined = parts[0]
                for p in parts[1:]:
                    combined = ast.copy_location(
                        ast.BinOp(left=combined, op=ast.Add(), right=p), node
                    )
                node.args = [combined]
            elif (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "join"
                and len(node.args) == 1
                and not node.keywords
                and isinstance(node.args[0], ast.GeneratorExp)
            ) or (
                isinstance(node.func, ast.Name)
                and node.func.id in (
                    "min", "max", "sum", "any", "all", "sorted", "bytes", "bytearray"
                )
                and len(node.args) >= 1
                and isinstance(node.args[0], ast.GeneratorExp)
            ) or (
                (
                    (isinstance(node.func, ast.Attribute) and node.func.attr == "prod")
                    or (isinstance(node.func, ast.Name) and node.func.id == "mod_math__prod")
                )
                and len(node.args) in (1, 2)
                and isinstance(node.args[0], ast.GeneratorExp)
            ):
                g = node.args[0]
                lc = ast.ListComp(elt=g.elt, generators=g.generators)
                ast.copy_location(lc, g)
                node.args = [lc, *node.args[1:]]
            return node

    _W().visit(tree)


def _dict_val_shape(node: ast.expr) -> str:
    if isinstance(node, ast.Tuple):
        return f"tup:{len(node.elts)}"
    if isinstance(node, ast.List):
        return "list"
    if isinstance(node, ast.Dict):
        return "dict"
    if isinstance(node, ast.Set):
        return "set"
    if isinstance(node, ast.Constant):
        return f"const:{type(node.value).__name__}"
    if isinstance(node, ast.Name):
        return f"name:{node.id}"
    return type(node).__name__


def _scalarize_module_const_dicts(tree: ast.Module) -> None:
    """Scalarize read-only heterogeneous module-level const-string dicts into constants."""
    dict_defs: dict[str, tuple[int, ast.Dict, list[str]]] = {}
    blocked: set[str] = set()
    for idx, stmt in enumerate(tree.body):
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(
            stmt.targets[0], ast.Name
        ):
            nm = stmt.targets[0].id
            if nm.startswith("mod_"):
                continue
            if (
                isinstance(stmt.value, ast.Dict)
                and stmt.value.keys
                and all(
                    isinstance(k, ast.Constant) and isinstance(k.value, str)
                    for k in stmt.value.keys
                )
            ):
                keys = [
                    k.value
                    for k in stmt.value.keys
                    if isinstance(k, ast.Constant) and isinstance(k.value, str)
                ]
                shapes = {_dict_val_shape(v) for v in stmt.value.values}
                if nm in dict_defs or len(set(keys)) != len(keys) or len(shapes) < 2:
                    blocked.add(nm)
                else:
                    dict_defs[nm] = (idx, stmt.value, keys)
            else:
                blocked.add(nm)
        elif (
            isinstance(stmt, (ast.AnnAssign, ast.AugAssign))
            and isinstance(stmt.target, ast.Name)
        ):
            blocked.add(stmt.target.id)
        elif isinstance(stmt, ast.For):
            for nd in ast.walk(stmt.target):
                if isinstance(nd, ast.Name):
                    blocked.add(nd.id)

    cands = {nm: info for nm, info in dict_defs.items() if nm not in blocked}
    if not cands:
        return

    # Reject any candidate that is shadowed by a param/local/global or used outside
    # `NAME["known_const_str"]` reads.
    sub_name_ids: set[int] = set()
    invalid: set[str] = set()
    for nd in ast.walk(tree):
        if isinstance(nd, ast.FunctionDef):
            for arg in (*nd.args.posonlyargs, *nd.args.args, *nd.args.kwonlyargs):
                if arg.arg in cands:
                    invalid.add(arg.arg)
            if nd.args.vararg and nd.args.vararg.arg in cands:
                invalid.add(nd.args.vararg.arg)
            if nd.args.kwarg and nd.args.kwarg.arg in cands:
                invalid.add(nd.args.kwarg.arg)
        elif isinstance(nd, ast.Global):
            for gn in nd.names:
                if gn in cands:
                    invalid.add(gn)
        elif isinstance(nd, ast.Subscript) and isinstance(nd.value, ast.Name):
            nm = nd.value.id
            if nm in cands:
                if (
                    isinstance(nd.ctx, ast.Load)
                    and isinstance(nd.slice, ast.Constant)
                    and isinstance(nd.slice.value, str)
                    and nd.slice.value in cands[nm][2]
                ):
                    sub_name_ids.add(id(nd.value))
                else:
                    invalid.add(nm)
    for nd in ast.walk(tree):
        if (
            isinstance(nd, ast.Name)
            and nd.id in cands
            and id(nd) not in sub_name_ids
        ):
            # Allow the single module-level LHS definition target itself.
            if isinstance(nd.ctx, ast.Store):
                owner_idx = cands[nd.id][0]
                owner_stmt = tree.body[owner_idx]
                if (
                    isinstance(owner_stmt, ast.Assign)
                    and len(owner_stmt.targets) == 1
                    and owner_stmt.targets[0] is nd
                ):
                    continue
            invalid.add(nd.id)

    active = {nm: info for nm, info in cands.items() if nm not in invalid}
    if not active:
        return

    key_map: dict[tuple[str, str], str] = {}
    repl_stmts: dict[int, list[ast.stmt]] = {}
    for nm, (def_idx, dict_node, keys) in active.items():
        orig_stmt = tree.body[def_idx]
        assigns: list[ast.stmt] = []
        for k_idx, (k_str, val_node) in enumerate(zip(keys, dict_node.values, strict=True)):
            safe = re.sub(r"[^A-Za-z0-9_]", "_", k_str)
            cname = f"_cd_{nm}_{k_idx}_{safe}"
            key_map[(nm, k_str)] = cname
            new_assign = ast.Assign(
                targets=[ast.Name(id=cname, ctx=ast.Store())],
                value=val_node,
            )
            ast.copy_location(new_assign, orig_stmt)
            assigns.append(new_assign)
        repl_stmts[def_idx] = assigns

    class _ModDictRepl(ast.NodeTransformer):
        def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if (
                isinstance(node.value, ast.Name)
                and node.value.id in active
                and isinstance(node.slice, ast.Constant)
                and isinstance(node.slice.value, str)
                and (node.value.id, node.slice.value) in key_map
            ):
                rep = ast.Name(id=key_map[(node.value.id, node.slice.value)], ctx=ast.Load())
                return ast.copy_location(rep, node)
            return node

    new_body: list[ast.stmt] = []
    for idx, stmt in enumerate(tree.body):
        if idx in repl_stmts:
            new_body.extend(repl_stmts[idx])
        else:
            new_body.append(stmt)
    tree.body = new_body
    _ModDictRepl().visit(tree)


def _scalarize_const_key_dicts(tree: ast.Module) -> None:
    """Scalarize local dicts written/read solely via constant string literal keys."""

    def scalarize_block(stmts: list[ast.stmt]) -> list[ast.stmt]:
        # Recurse into child functions/classes first (leaving nested scopes separate).
        nested_loads: set[str] = set()
        for st in stmts:
            if isinstance(st, ast.FunctionDef):
                st.body = scalarize_block(st.body)
                for n in ast.walk(st):
                    if isinstance(n, ast.Name):
                        nested_loads.add(n.id)
            elif isinstance(st, ast.ClassDef):
                for m in st.body:
                    if isinstance(m, ast.FunctionDef):
                        m.body = scalarize_block(m.body)
                for n in ast.walk(st):
                    if isinstance(n, ast.Name):
                        nested_loads.add(n.id)

        top_stmts = [s for s in stmts if not isinstance(s, (ast.FunctionDef, ast.ClassDef))]
        dict_assign_count: dict[str, int] = {}
        invalid: set[str] = set(nested_loads)
        read_keys: dict[str, set[str]] = {}
        subscript_ids: set[int] = set()

        def inspect_expr(e: ast.expr) -> None:
            for n in ast.walk(e):
                if (
                    isinstance(n, ast.Subscript)
                    and isinstance(n.value, ast.Name)
                    and isinstance(n.ctx, ast.Load)
                ):
                    if isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, str):
                        subscript_ids.add(id(n.value))
                        read_keys.setdefault(n.value.id, set()).add(n.slice.value)
                    else:
                        invalid.add(n.value.id)
            for n in ast.walk(e):
                if isinstance(n, ast.Name) and id(n) not in subscript_ids:
                    invalid.add(n.id)

        def inspect_stmts(cur: list[ast.stmt]) -> None:
            for s in cur:
                if isinstance(s, ast.Assign):
                    if (
                        len(s.targets) == 1
                        and isinstance(s.targets[0], ast.Name)
                        and isinstance(s.value, ast.Dict)
                        and s.value.keys
                        and all(
                            isinstance(k, ast.Constant) and isinstance(k.value, str)
                            for k in s.value.keys
                        )
                    ):
                        nm = s.targets[0].id
                        dict_assign_count[nm] = dict_assign_count.get(nm, 0) + 1
                        for v in s.value.values:
                            inspect_expr(v)
                    else:
                        for t in s.targets:
                            for n in ast.walk(t):
                                if isinstance(n, ast.Name):
                                    invalid.add(n.id)
                        inspect_expr(s.value)
                elif isinstance(s, ast.AnnAssign):
                    if isinstance(s.target, ast.Name):
                        invalid.add(s.target.id)
                    if s.value is not None:
                        inspect_expr(s.value)
                elif isinstance(s, ast.AugAssign):
                    for n in ast.walk(s.target):
                        if isinstance(n, ast.Name):
                            invalid.add(n.id)
                    inspect_expr(s.value)
                elif isinstance(s, (ast.Expr, ast.Return)) and s.value is not None:
                    inspect_expr(s.value)
                elif isinstance(s, (ast.If, ast.While)):
                    inspect_expr(s.test)
                    inspect_stmts(s.body)
                    inspect_stmts(s.orelse)
                elif isinstance(s, ast.For):
                    for n in ast.walk(s.target):
                        if isinstance(n, ast.Name):
                            invalid.add(n.id)
                    inspect_expr(s.iter)
                    inspect_stmts(s.body)
                    inspect_stmts(s.orelse)

        inspect_stmts(top_stmts)
        cands = {
            nm
            for nm, cnt in dict_assign_count.items()
            if cnt >= 2 and nm not in invalid and nm in read_keys and not nm.startswith("mod_")
        }
        if not cands:
            return stmts

        key_map: dict[tuple[str, str], str] = {}
        for nm in cands:
            used: set[str] = set()
            for k in sorted(read_keys[nm]):
                safe = re.sub(r"[^A-Za-z0-9_]", "_", k)
                vname = f"{nm}__{safe}"
                while vname in used:
                    vname = f"{vname}_"
                used.add(vname)
                key_map[(nm, k)] = vname

        class _SubRepl(ast.NodeTransformer):
            def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
                node = self.generic_visit(node)  # type: ignore[assignment]
                if (
                    isinstance(node.value, ast.Name)
                    and node.value.id in cands
                    and isinstance(node.slice, ast.Constant)
                    and isinstance(node.slice.value, str)
                ):
                    rep = ast.Name(id=key_map[(node.value.id, node.slice.value)], ctx=ast.Load())
                    return ast.copy_location(rep, node)
                return node

        repl = _SubRepl()

        def rewrite(cur: list[ast.stmt]) -> list[ast.stmt]:
            res: list[ast.stmt] = []
            for s in cur:
                if isinstance(s, (ast.FunctionDef, ast.ClassDef)):
                    res.append(s)
                elif (
                    isinstance(s, ast.Assign)
                    and len(s.targets) == 1
                    and isinstance(s.targets[0], ast.Name)
                    and s.targets[0].id in cands
                    and isinstance(s.value, ast.Dict)
                ):
                    nm = s.targets[0].id
                    for k, v in zip(s.value.keys, s.value.values, strict=True):
                        assert isinstance(k, ast.Constant) and isinstance(k.value, str)
                        v_rw = repl.visit(v)
                        assert isinstance(v_rw, ast.expr)
                        if (nm, k.value) in key_map:
                            a = ast.Assign(
                                targets=[ast.Name(id=key_map[(nm, k.value)], ctx=ast.Store())],
                                value=v_rw,
                            )
                            ast.copy_location(a, s)
                            res.append(a)
                elif isinstance(s, (ast.If, ast.While)):
                    t_rw = repl.visit(s.test)
                    assert isinstance(t_rw, ast.expr)
                    s.test = t_rw
                    s.body = rewrite(s.body)
                    s.orelse = rewrite(s.orelse)
                    res.append(s)
                elif isinstance(s, ast.For):
                    it_rw = repl.visit(s.iter)
                    assert isinstance(it_rw, ast.expr)
                    s.iter = it_rw
                    s.body = rewrite(s.body)
                    s.orelse = rewrite(s.orelse)
                    res.append(s)
                else:
                    s_rw = repl.visit(s)
                    assert isinstance(s_rw, ast.stmt)
                    res.append(s_rw)
            return res

        return rewrite(stmts)

    tree.body = scalarize_block(tree.body)


def _is_pure_literal_expr(node: ast.expr) -> bool:
    if isinstance(node, ast.Constant):
        return True
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        return isinstance(node.operand, ast.Constant) and isinstance(
            node.operand.value, (int, float)
        )
    if isinstance(node, ast.Tuple):
        return all(_is_pure_literal_expr(e) for e in node.elts)
    return False


def _inline_const_param_defaults(tree: ast.Module) -> None:
    """Replace immutable module-level Name parameter defaults with literal copies."""
    assign_counts: dict[str, int] = {}
    const_inits: dict[str, ast.expr] = {}
    mutated: set[str] = set()
    for st in tree.body:
        if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(
            st.targets[0], ast.Name
        ):
            nm = st.targets[0].id
            assign_counts[nm] = assign_counts.get(nm, 0) + 1
            if _is_pure_literal_expr(st.value):
                const_inits[nm] = st.value
        elif isinstance(st, (ast.FunctionDef, ast.ClassDef)):
            for nd in ast.walk(st):
                if isinstance(nd, ast.Global):
                    mutated.update(nd.names)
        elif isinstance(st, ast.AugAssign) and isinstance(st.target, ast.Name):
            mutated.add(st.target.id)
    consts = {
        nm: expr
        for nm, expr in const_inits.items()
        if assign_counts.get(nm) == 1 and nm not in mutated
    }

    def _eval_num(expr: ast.expr) -> int | float | None:
        if (
            isinstance(expr, ast.Constant)
            and isinstance(expr.value, (int, float))
            and not isinstance(expr.value, bool)
        ):
            return expr.value
        if isinstance(expr, ast.Name) and expr.id in consts:
            return _eval_num(consts[expr.id])
        if isinstance(expr, ast.UnaryOp):
            uv = _eval_num(expr.operand)
            if uv is None:
                return None
            if isinstance(expr.op, ast.USub):
                return -uv
            if isinstance(expr.op, ast.UAdd):
                return +uv
            return None
        if isinstance(expr, ast.BinOp):
            lv = _eval_num(expr.left)
            rv = _eval_num(expr.right)
            if lv is None or rv is None:
                return None
            if isinstance(expr.op, ast.Add):
                return lv + rv
            if isinstance(expr.op, ast.Sub):
                return lv - rv
            if isinstance(expr.op, ast.Mult):
                return lv * rv
            if isinstance(expr.op, ast.Div):
                return None if rv == 0 else lv / rv
            if isinstance(expr.op, ast.FloorDiv):
                return None if rv == 0 else lv // rv
        return None

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and not node.name.startswith("mod_"):
            for i, dnode in enumerate(node.args.defaults):
                if isinstance(dnode, ast.Name) and dnode.id in consts:
                    rep = copy.deepcopy(consts[dnode.id])
                    ast.copy_location(rep, dnode)
                    node.args.defaults[i] = rep
                elif isinstance(dnode, (ast.BinOp, ast.UnaryOp)):
                    folded = _eval_num(dnode)
                    if folded is not None:
                        rep_n: ast.expr = ast.Constant(value=folded)
                        ast.copy_location(rep_n, dnode)
                        node.args.defaults[i] = rep_n


def _collect_assigned_names(stmts: list[ast.stmt]) -> set[str]:
    names: set[str] = set()
    for st in stmts:
        for nd in ast.walk(st):
            if isinstance(nd, ast.Name) and isinstance(nd.ctx, (ast.Store, ast.Del)):
                names.add(nd.id)
            elif isinstance(nd, (ast.FunctionDef, ast.ClassDef)):
                names.add(nd.name)
    return names


def _collect_scope_locals(fn: ast.FunctionDef) -> set[str]:
    names: set[str] = {
        a.arg for a in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs)
    }
    if fn.args.vararg is not None:
        names.add(fn.args.vararg.arg)
    if fn.args.kwarg is not None:
        names.add(fn.args.kwarg.arg)
    names.update(_collect_assigned_names(fn.body))
    return names


def _collect_name_loads_in_calls(
    stmts: list[ast.stmt], target_name: str, skip_fn: ast.FunctionDef
) -> list[ast.Call] | None:
    """Return all direct calls to `target_name` or None if escaped/shadowed/mutated."""
    calls: list[ast.Call] = []

    def _visit_expr(expr: ast.expr, is_call_func: bool) -> bool:
        if isinstance(expr, ast.Name):
            if expr.id == target_name:
                return is_call_func and isinstance(expr.ctx, ast.Load)
            return True
        if isinstance(expr, ast.Call):
            if isinstance(expr.func, ast.Name) and expr.func.id == target_name:
                calls.append(expr)
            elif not _visit_expr(expr.func, False):
                return False
            for a in expr.args:
                if not _visit_expr(a, False):
                    return False
            return all(_visit_expr(kw.value, False) for kw in expr.keywords)
        for ch in ast.iter_child_nodes(expr):
            if isinstance(ch, ast.expr) and not _visit_expr(ch, False):
                return False
        return True

    def _visit_stmts(body: list[ast.stmt]) -> bool:
        for st in body:
            if st is skip_fn:
                continue
            if isinstance(st, ast.FunctionDef):
                if st.name == target_name:
                    return False
                if target_name in _collect_scope_locals(st):
                    return False
                for d in (*st.args.defaults, *st.args.kw_defaults):
                    if d is not None and not _visit_expr(d, False):
                        return False
                if not _visit_stmts(st.body):
                    return False
                continue
            if isinstance(st, ast.ClassDef):
                if st.name == target_name:
                    return False
                for ch in ast.iter_child_nodes(st):
                    if isinstance(ch, ast.expr) and not _visit_expr(ch, False):
                        return False
                if not _visit_stmts(st.body):
                    return False
                continue
            if isinstance(st, (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.Delete)):
                if isinstance(st, ast.Assign):
                    targets: list[ast.expr] = list(st.targets)
                    val: ast.expr | None = st.value
                elif isinstance(st, (ast.AnnAssign, ast.AugAssign)):
                    targets = [st.target]
                    val = st.value
                else:
                    targets = list(st.targets)
                    val = None
                for t in targets:
                    for nd in ast.walk(t):
                        if isinstance(nd, ast.Name) and nd.id == target_name:
                            if isinstance(nd.ctx, (ast.Store, ast.Del)):
                                return False
                            if not _visit_expr(nd, False):
                                return False
                        elif (
                            isinstance(nd, ast.Subscript)
                            and not _visit_expr(nd.slice, False)
                        ):
                            return False
                if val is not None and not _visit_expr(val, False):
                    return False
                continue
            if isinstance(st, (ast.If, ast.While, ast.For)):
                if isinstance(st, ast.For):
                    for nd in ast.walk(st.target):
                        if (
                            isinstance(nd, ast.Name)
                            and nd.id == target_name
                            and isinstance(nd.ctx, (ast.Store, ast.Del))
                        ):
                            return False
                    if not _visit_expr(st.iter, False):
                        return False
                elif not _visit_expr(st.test, False):
                    return False
                if not _visit_stmts(st.body) or not _visit_stmts(st.orelse):
                    return False
                continue
            if isinstance(st, ast.With):
                for item in st.items:
                    if not _visit_expr(item.context_expr, False):
                        return False
                    if item.optional_vars is not None:
                        for nd in ast.walk(item.optional_vars):
                            if isinstance(nd, ast.Name) and nd.id == target_name:
                                return False
                if not _visit_stmts(st.body):
                    return False
                continue
            if isinstance(st, ast.Try):
                if not _visit_stmts(st.body):
                    return False
                for h in st.handlers:
                    if h.name == target_name:
                        return False
                    if h.type is not None and not _visit_expr(h.type, False):
                        return False
                    if not _visit_stmts(h.body):
                        return False
                if not _visit_stmts(st.orelse) or not _visit_stmts(st.finalbody):
                    return False
                continue
            for ch in ast.iter_child_nodes(st):
                if isinstance(ch, ast.expr) and not _visit_expr(ch, False):
                    return False
        return True

    if not _visit_stmts(stmts):
        return None
    if not _visit_stmts(skip_fn.body):
        return None
    return calls


def _extract_thread_start_call(ctor: ast.Call, loc: ast.AST) -> ast.Expr | None:
    if ctor.args or not all(
        kw.arg in ("target", "args", "daemon", "name") for kw in ctor.keywords
    ):
        return None
    target_expr: ast.expr | None = None
    call_args: list[ast.expr] = []
    for kw in ctor.keywords:
        if kw.arg == "target":
            target_expr = kw.value
        elif kw.arg == "args":
            if isinstance(kw.value, (ast.Tuple, ast.List)):
                call_args = list(kw.value.elts)
            else:
                return None
    if target_expr is None:
        return None
    call_nd = ast.Call(func=target_expr, args=call_args, keywords=[])
    ast.copy_location(call_nd, loc)
    new_expr = ast.Expr(value=call_nd)
    ast.copy_location(new_expr, loc)
    return new_expr


def _rewrite_thread_target_start(tree: ast.Module) -> None:
    """Lower single-threaded `threading.Thread(target=fn, args=(...)).start()` to `fn(...)`."""
    thread_mods: set[str] = set()
    thread_ctors: set[str] = set()
    for st in tree.body:
        if isinstance(st, ast.Import):
            for alias in st.names:
                if alias.name == "threading":
                    thread_mods.add(alias.asname or alias.name)
        elif isinstance(st, ast.ImportFrom) and st.module == "threading":
            for alias in st.names:
                if alias.name == "Thread":
                    thread_ctors.add(alias.asname or alias.name)
    if not thread_mods and not thread_ctors:
        has_prefixed = any(
            isinstance(nd, ast.Name) and nd.id == "mod_threading__Thread"
            for nd in ast.walk(tree)
        )
        if not has_prefixed:
            return

    def _is_thread_ctor(func: ast.expr) -> bool:
        return (
            isinstance(func, ast.Name)
            and (func.id in thread_ctors or func.id == "mod_threading__Thread")
        ) or (
            isinstance(func, ast.Attribute)
            and func.attr == "Thread"
            and isinstance(func.value, ast.Name)
            and func.value.id in thread_mods
        )

    rewritten_self_attrs: list[tuple[str, str]] = []

    def _rw_block(stmts: list[ast.stmt], cur_cls: str) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        i = 0
        while i < len(stmts):
            st = stmts[i]
            nxt = stmts[i + 1] if i + 1 < len(stmts) else None
            if (
                isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Attribute)
                and isinstance(st.targets[0].value, ast.Name)
                and isinstance(st.value, ast.Call)
                and _is_thread_ctor(st.value.func)
                and isinstance(nxt, ast.Expr)
                and isinstance(nxt.value, ast.Call)
                and not nxt.value.args
                and not nxt.value.keywords
                and isinstance(nxt.value.func, ast.Attribute)
                and nxt.value.func.attr == "start"
                and isinstance(nxt.value.func.value, ast.Attribute)
                and isinstance(nxt.value.func.value.value, ast.Name)
                and nxt.value.func.value.value.id == st.targets[0].value.id
                and nxt.value.func.value.attr == st.targets[0].attr
            ):
                direct_attr = _extract_thread_start_call(st.value, nxt)
                if direct_attr is not None:
                    if cur_cls and st.targets[0].value.id == "self":
                        rewritten_self_attrs.append((cur_cls, st.targets[0].attr))
                    out.append(direct_attr)
                    i += 2
                    continue
            if (
                isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Name)
                and isinstance(st.value, ast.Call)
                and _is_thread_ctor(st.value.func)
                and isinstance(nxt, ast.Expr)
                and isinstance(nxt.value, ast.Call)
                and not nxt.value.args
                and not nxt.value.keywords
                and isinstance(nxt.value.func, ast.Attribute)
                and nxt.value.func.attr == "start"
                and isinstance(nxt.value.func.value, ast.Name)
                and nxt.value.func.value.id == st.targets[0].id
            ):
                t_name = st.targets[0].id
                used_later = any(
                    isinstance(nd, ast.Name) and isinstance(nd.ctx, ast.Load) and nd.id == t_name
                    for later in stmts[i + 2 :]
                    for nd in ast.walk(later)
                )
                if not used_later:
                    direct = _extract_thread_start_call(st.value, nxt)
                    if direct is not None:
                        out.append(direct)
                        i += 2
                        continue
            if (
                isinstance(st, ast.Expr)
                and isinstance(st.value, ast.Call)
                and not st.value.args
                and not st.value.keywords
                and isinstance(st.value.func, ast.Attribute)
                and st.value.func.attr == "start"
                and isinstance(st.value.func.value, ast.Call)
                and _is_thread_ctor(st.value.func.value.func)
            ):
                direct_inline = _extract_thread_start_call(st.value.func.value, st)
                if direct_inline is not None:
                    out.append(direct_inline)
                    i += 1
                    continue
            if isinstance(st, (ast.If, ast.For, ast.While)):
                st.body = _rw_block(st.body, cur_cls)
                st.orelse = _rw_block(st.orelse, cur_cls)
            elif isinstance(st, ast.With):
                st.body = _rw_block(st.body, cur_cls)
            elif isinstance(st, ast.Try):
                st.body = _rw_block(st.body, cur_cls)
                for h in st.handlers:
                    h.body = _rw_block(h.body, cur_cls)
                st.orelse = _rw_block(st.orelse, cur_cls)
                st.finalbody = _rw_block(st.finalbody, cur_cls)
            elif isinstance(st, ast.ClassDef):
                st.body = _rw_block(st.body, st.name)
            elif isinstance(st, ast.FunctionDef):
                st.body = _rw_block(st.body, cur_cls)
            out.append(st)
            i += 1
        return out

    tree.body = _rw_block(tree.body, "")

    if rewritten_self_attrs:
        cls_map = {
            st.name: st for st in tree.body if isinstance(st, ast.ClassDef)
        }
        for cname, attr in set(rewritten_self_attrs):
            cls_nd = cls_map.get(cname)
            if cls_nd is None:
                continue
            still_read = any(
                isinstance(nd, ast.Attribute)
                and isinstance(nd.ctx, ast.Load)
                and nd.attr == attr
                and isinstance(nd.value, ast.Name)
                and nd.value.id == "self"
                for nd in ast.walk(cls_nd)
            )
            if still_read:
                continue

            def _drop_none_attr(stmts: list[ast.stmt], a_nm: str = attr) -> list[ast.stmt]:
                res: list[ast.stmt] = []
                for s in stmts:
                    if (
                        isinstance(s, ast.Assign)
                        and len(s.targets) == 1
                        and isinstance(s.targets[0], ast.Attribute)
                        and isinstance(s.targets[0].value, ast.Name)
                        and s.targets[0].value.id == "self"
                        and s.targets[0].attr == a_nm
                        and isinstance(s.value, ast.Constant)
                        and s.value.value is None
                    ):
                        continue
                    if isinstance(s, ast.FunctionDef):
                        s.body = _drop_none_attr(s.body, a_nm)
                    elif isinstance(s, (ast.If, ast.For, ast.While)):
                        s.body = _drop_none_attr(s.body, a_nm)
                        s.orelse = _drop_none_attr(s.orelse, a_nm)
                    elif isinstance(s, ast.With):
                        s.body = _drop_none_attr(s.body, a_nm)
                    elif isinstance(s, ast.Try):
                        s.body = _drop_none_attr(s.body, a_nm)
                        for h in s.handlers:
                            h.body = _drop_none_attr(h.body, a_nm)
                        s.orelse = _drop_none_attr(s.orelse, a_nm)
                        s.finalbody = _drop_none_attr(s.finalbody, a_nm)
                    res.append(s)
                return res

            cls_nd.body = _drop_none_attr(cls_nd.body)


def _lower_ui_queue_dispatch(tree: ast.Module) -> None:
    """Lower single-threaded `self.<q>.put((cb, args))` + `cb(*args)` poller to direct calls."""
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef) or _is_stdlib_mod_sym(cls.name):
            continue
        disp_info: tuple[ast.FunctionDef, str, str, str] | None = None
        for mem in cls.body:
            if (
                not isinstance(mem, ast.FunctionDef)
                or len(mem.args.args) != 2
                or mem.args.vararg is None
                or mem.args.kwarg is not None
                or mem.args.kwonlyargs
            ):
                continue
            body_stmts = [
                s
                for s in mem.body
                if not (
                    isinstance(s, ast.Expr)
                    and isinstance(s.value, ast.Constant)
                    and isinstance(s.value.value, str)
                )
            ]
            if len(body_stmts) != 1 or not isinstance(body_stmts[0], ast.Expr):
                continue
            c = body_stmts[0].value
            self_nm = mem.args.args[0].arg
            cb_nm = mem.args.args[1].arg
            va_nm = mem.args.vararg.arg
            if (
                isinstance(c, ast.Call)
                and len(c.args) == 1
                and not c.keywords
                and isinstance(c.func, ast.Attribute)
                and c.func.attr == "put"
                and isinstance(c.func.value, ast.Attribute)
                and isinstance(c.func.value.value, ast.Name)
                and c.func.value.value.id == self_nm
                and isinstance(c.args[0], ast.Tuple)
                and len(c.args[0].elts) == 2
                and isinstance(c.args[0].elts[0], ast.Name)
                and c.args[0].elts[0].id == cb_nm
                and isinstance(c.args[0].elts[1], ast.Name)
                and c.args[0].elts[1].id == va_nm
            ):
                disp_info = (mem, self_nm, c.func.value.attr, mem.name)
                break
        if disp_info is None:
            continue
        disp_fn, _self_nm, q_attr, disp_name = disp_info

        # Confirm every `self.<q_attr>` use outside `disp_fn` is only init or the empty/get poller.
        poller_loops: list[ast.While] = []
        valid_q = True
        for mem in cls.body:
            if mem is disp_fn or not isinstance(mem, ast.FunctionDef):
                continue
            loop_q_nodes: set[int] = set()
            for nd in ast.walk(mem):
                if (
                    isinstance(nd, ast.While)
                    and isinstance(nd.test, ast.UnaryOp)
                    and isinstance(nd.test.op, ast.Not)
                    and isinstance(nd.test.operand, ast.Call)
                    and not nd.test.operand.args
                    and isinstance(nd.test.operand.func, ast.Attribute)
                    and nd.test.operand.func.attr == "empty"
                    and isinstance(nd.test.operand.func.value, ast.Attribute)
                    and nd.test.operand.func.value.attr == q_attr
                    and isinstance(nd.test.operand.func.value.value, ast.Name)
                    and nd.test.operand.func.value.value.id == mem.args.args[0].arg
                    and len(nd.body) >= 2
                    and isinstance(nd.body[0], ast.Assign)
                    and len(nd.body[0].targets) == 1
                    and isinstance(nd.body[0].targets[0], ast.Tuple)
                    and len(nd.body[0].targets[0].elts) == 2
                    and isinstance(nd.body[0].targets[0].elts[0], ast.Name)
                    and isinstance(nd.body[0].targets[0].elts[1], ast.Name)
                    and isinstance(nd.body[0].value, ast.Call)
                    and not nd.body[0].value.args
                    and isinstance(nd.body[0].value.func, ast.Attribute)
                    and nd.body[0].value.func.attr == "get_nowait"
                    and isinstance(nd.body[0].value.func.value, ast.Attribute)
                    and nd.body[0].value.func.value.attr == q_attr
                    and isinstance(nd.body[0].value.func.value.value, ast.Name)
                    and nd.body[0].value.func.value.value.id == mem.args.args[0].arg
                ):
                    cb_v = nd.body[0].targets[0].elts[0].id
                    va_v = nd.body[0].targets[0].elts[1].id
                    has_starred_call = any(
                        isinstance(b, ast.Call)
                        and isinstance(b.func, ast.Name)
                        and b.func.id == cb_v
                        and len(b.args) == 1
                        and isinstance(b.args[0], ast.Starred)
                        and isinstance(b.args[0].value, ast.Name)
                        and b.args[0].value.id == va_v
                        for s in nd.body[1:]
                        for b in ast.walk(s)
                    )
                    if has_starred_call:
                        poller_loops.append(nd)
                        for s_nd in ast.walk(nd):
                            if isinstance(s_nd, ast.Attribute) and s_nd.attr == q_attr:
                                loop_q_nodes.add(id(s_nd))
            for st in mem.body:
                for nd in ast.walk(st):
                    if (
                        isinstance(nd, ast.Attribute)
                        and nd.attr == q_attr
                        and isinstance(nd.ctx, ast.Load)
                        and id(nd) not in loop_q_nodes
                    ):
                        valid_q = False
                        break
                if not valid_q:
                    break
            if not valid_q:
                break
        if not valid_q or not poller_loops:
            continue

        poller_ids = {id(wl) for wl in poller_loops}

        def _drop_pollers(
            stmts: list[ast.stmt], target_ids: set[int] = poller_ids
        ) -> list[ast.stmt]:
            out_s: list[ast.stmt] = []
            for st in stmts:
                if id(st) in target_ids:
                    out_s.append(ast.copy_location(ast.Pass(), st))
                    continue
                if isinstance(st, (ast.If, ast.For, ast.While)):
                    st.body = _drop_pollers(st.body, target_ids)
                    st.orelse = _drop_pollers(st.orelse, target_ids)
                elif isinstance(st, ast.With):
                    st.body = _drop_pollers(st.body, target_ids)
                elif isinstance(st, ast.Try):
                    st.body = _drop_pollers(st.body, target_ids)
                    for h in st.handlers:
                        h.body = _drop_pollers(h.body, target_ids)
                    st.orelse = _drop_pollers(st.orelse, target_ids)
                    st.finalbody = _drop_pollers(st.finalbody, target_ids)
                out_s.append(st)
            return out_s

        for mem in cls.body:
            if isinstance(mem, ast.FunctionDef):
                mem.body = _drop_pollers(mem.body)

        class _DispRw(ast.NodeTransformer):
            def __init__(self, target_name: str) -> None:
                self._target_name = target_name

            def visit_Call(self, node: ast.Call) -> ast.AST:
                node = self.generic_visit(node)  # type: ignore[assignment]
                if (
                    isinstance(node.func, ast.Attribute)
                    and node.func.attr == self._target_name
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "self"
                    and node.args
                    and not node.keywords
                ):
                    return ast.copy_location(
                        ast.Call(func=node.args[0], args=node.args[1:], keywords=[]),
                        node,
                    )
                return node

        rw = _DispRw(disp_name)
        for mem in cls.body:
            if mem is not disp_fn and isinstance(mem, ast.FunctionDef):
                rw.visit(mem)
        cls.body.remove(disp_fn)
        ast.fix_missing_locations(cls)


def _is_truthy_literal(expr: ast.expr) -> bool:
    if isinstance(expr, ast.Constant):
        return bool(expr.value)
    if isinstance(expr, (ast.Tuple, ast.List, ast.Set)):
        return bool(expr.elts)
    if isinstance(expr, ast.Dict):
        return bool(expr.keys)
    return False


def _rewrite_and_or_ternary(tree: ast.Module) -> None:
    """Rewrite `cond and truthy_literal or alt` into `truthy_literal if cond else alt`."""

    class _Rewriter(ast.NodeTransformer):
        def visit_BoolOp(self, node: ast.BoolOp) -> ast.AST:
            self.generic_visit(node)
            if (
                isinstance(node.op, ast.Or)
                and len(node.values) == 2
                and isinstance(node.values[0], ast.BoolOp)
                and isinstance(node.values[0].op, ast.And)
                and len(node.values[0].values) >= 2
                and _is_truthy_literal(node.values[0].values[-1])
            ):
                and_nd = node.values[0]
                test_expr: ast.expr = (
                    and_nd.values[0]
                    if len(and_nd.values) == 2
                    else ast.BoolOp(op=ast.And(), values=and_nd.values[:-1])
                )
                ast.copy_location(test_expr, and_nd)
                ifexp = ast.IfExp(test=test_expr, body=and_nd.values[-1], orelse=node.values[1])
                ast.copy_location(ifexp, node)
                return ifexp
            if (
                isinstance(node.op, ast.Or)
                and len(node.values) == 2
                and isinstance(node.values[0], ast.Name)
                and isinstance(node.values[1], ast.List)
            ):
                ifexp_l = ast.IfExp(
                    test=copy.deepcopy(node.values[0]),
                    body=node.values[0],
                    orelse=node.values[1],
                )
                ast.copy_location(ifexp_l, node)
                return ifexp_l
            return node

    _Rewriter().visit(tree)


def _rewrite_nested_local_defaults(tree: ast.Module) -> None:
    """Pass enclosing-local defaults of direct nested defs explicitly at call sites."""
    snap_counter = [0]

    def _process_fn(outer: ast.FunctionDef) -> None:
        # Process inner scopes recursively first.
        for st in outer.body:
            if isinstance(st, ast.FunctionDef):
                _process_fn(st)

        outer_params = {
            a.arg
            for a in (*outer.args.posonlyargs, *outer.args.args, *outer.args.kwonlyargs)
        }
        if outer.args.vararg is not None:
            outer_params.add(outer.args.vararg.arg)
        if outer.args.kwarg is not None:
            outer_params.add(outer.args.kwarg.arg)

        new_body: list[ast.stmt] = []
        for idx, st in enumerate(outer.body):
            if not isinstance(st, ast.FunctionDef):
                new_body.append(st)
                continue
            fn = st
            if (
                fn.decorator_list
                or fn.args.vararg is not None
                or fn.args.kwarg is not None
                or fn.args.posonlyargs
                or fn.args.kwonlyargs
                or not fn.args.defaults
            ):
                new_body.append(fn)
                continue

            first_dyn = -1
            for di, dnode in enumerate(fn.args.defaults):
                if not _is_pure_literal_expr(dnode):
                    first_dyn = di
                    break
            if first_dyn < 0:
                new_body.append(fn)
                continue

            param_names = [a.arg for a in fn.args.args]
            default_start = len(param_names) - len(fn.args.defaults)
            if default_start < 0:
                new_body.append(fn)
                continue

            fn_locals = _collect_scope_locals(fn)
            pre_assigned = outer_params | _collect_assigned_names(outer.body[:idx])
            post_assigned = _collect_assigned_names(outer.body[idx + 1 :])

            # Validate every default from first_dyn onward.
            dyn_specs: list[tuple[str, ast.expr]] = []
            ok = True
            for di in range(first_dyn, len(fn.args.defaults)):
                dnode = fn.args.defaults[di]
                pname = param_names[default_start + di]
                if _is_pure_literal_expr(dnode) or (
                    isinstance(dnode, ast.Name) and dnode.id not in fn_locals
                ):
                    dyn_specs.append((pname, dnode))
                else:
                    ok = False
                    break
            if not ok:
                new_body.append(fn)
                continue

            calls = _collect_name_loads_in_calls(outer.body, fn.name, fn)
            if calls is None or fn.name in outer_params:
                new_body.append(fn)
                continue

            # Ensure all call sites can be canonically expanded without reordering side effects.
            name_to_idx = {nm: pi for pi, nm in enumerate(param_names)}
            for call in calls:
                if any(isinstance(a, ast.Starred) for a in call.args):
                    ok = False
                    break
                if any(kw.arg is None for kw in call.keywords):
                    ok = False
                    break
                bound: dict[int, ast.expr] = {}
                if len(call.args) > len(param_names):
                    ok = False
                    break
                for pi, aexpr in enumerate(call.args):
                    bound[pi] = aexpr
                last_kw_pi = -1
                for kw in call.keywords:
                    assert kw.arg is not None
                    pi_opt = name_to_idx.get(kw.arg)
                    if pi_opt is None or pi_opt in bound or pi_opt <= last_kw_pi:
                        ok = False
                        break
                    last_kw_pi = pi_opt
                    bound[pi_opt] = kw.value
                if not ok:
                    break
                for pi in range(default_start + first_dyn):
                    if pi not in bound:
                        ok = False
                        break
                if not ok:
                    break

            if not ok:
                new_body.append(fn)
                continue

            # Build default value templates; snapshot outer locals reassigned after `def fn`.
            snaps: list[ast.stmt] = []
            default_templates: dict[int, ast.expr] = {}
            for offset, (_pname, dnode) in enumerate(dyn_specs):
                pi = default_start + first_dyn + offset
                if (
                    isinstance(dnode, ast.Name)
                    and dnode.id in pre_assigned
                    and dnode.id in post_assigned
                ):
                    snap_nm = f"_ndef_{snap_counter[0]}"
                    snap_counter[0] += 1
                    snap_st = ast.Assign(
                        targets=[ast.Name(id=snap_nm, ctx=ast.Store())],
                        value=ast.Name(id=dnode.id, ctx=ast.Load()),
                    )
                    ast.copy_location(snap_st, fn)
                    snaps.append(snap_st)
                    default_templates[pi] = ast.Name(id=snap_nm, ctx=ast.Load())
                else:
                    default_templates[pi] = dnode

            # Rewrite call sites cleanly in canonical positional parameter order.
            for call in calls:
                bound_map: dict[int, ast.expr] = {
                    pi: aexpr for pi, aexpr in enumerate(call.args)
                }
                for kw in call.keywords:
                    assert kw.arg is not None
                    bound_map[name_to_idx[kw.arg]] = kw.value
                new_args: list[ast.expr] = []
                for pi in range(len(param_names)):
                    if pi in bound_map:
                        new_args.append(bound_map[pi])
                    elif pi in default_templates:
                        rep = copy.deepcopy(default_templates[pi])
                        ast.copy_location(rep, call)
                        new_args.append(rep)
                    else:
                        d_off = pi - default_start
                        rep = copy.deepcopy(fn.args.defaults[d_off])
                        ast.copy_location(rep, call)
                        new_args.append(rep)
                call.args = new_args
                call.keywords = []

            fn.args.defaults = fn.args.defaults[:first_dyn]
            new_body.extend(snaps)
            new_body.append(fn)

        outer.body = new_body

    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            _process_fn(node)
        elif isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, ast.FunctionDef):
                    _process_fn(item)


def _flatten_nested_tuple_unpack(tree: ast.Module) -> None:
    """Flatten nested tuple targets in assigns, `for` loops, and comprehensions."""
    counter = [0]

    def expand_assign(tgt: ast.Tuple, val: ast.expr, loc: ast.stmt) -> list[ast.stmt]:
        flat_elts: list[ast.expr] = []
        follow: list[ast.stmt] = []
        for e in tgt.elts:
            if isinstance(e, ast.Tuple):
                tmp = f"_unp_{counter[0]}"
                counter[0] += 1
                flat_elts.append(ast.Name(id=tmp, ctx=ast.Store()))
                follow.extend(expand_assign(e, ast.Name(id=tmp, ctx=ast.Load()), loc))
            else:
                flat_elts.append(e)
        head = ast.Assign(targets=[ast.Tuple(elts=flat_elts, ctx=ast.Store())], value=val)
        ast.copy_location(head, loc)
        return [head, *follow]

    def flatten_comp_target(
        tgt: ast.expr, subs: dict[str, ast.expr]
    ) -> ast.expr:
        if not isinstance(tgt, ast.Tuple):
            return tgt
        new_elts: list[ast.expr] = []
        for e in tgt.elts:
            if isinstance(e, ast.Tuple):
                tmp = f"_unp_{counter[0]}"
                counter[0] += 1
                new_elts.append(ast.Name(id=tmp, ctx=ast.Store()))
                for i, sub_e in enumerate(e.elts):
                    idx_expr = ast.Subscript(
                        value=ast.Name(id=tmp, ctx=ast.Load()),
                        slice=ast.Constant(value=i),
                        ctx=ast.Load(),
                    )
                    if isinstance(sub_e, ast.Name):
                        subs[sub_e.id] = idx_expr
                    elif isinstance(sub_e, ast.Tuple):
                        inner_subs: dict[str, ast.expr] = {}
                        for j, leaf in enumerate(sub_e.elts):
                            if isinstance(leaf, ast.Name):
                                inner_subs[leaf.id] = ast.Subscript(
                                    value=copy.deepcopy(idx_expr),
                                    slice=ast.Constant(value=j),
                                    ctx=ast.Load(),
                                )
                        subs.update(inner_subs)
            else:
                new_elts.append(e)
        return ast.Tuple(elts=new_elts, ctx=ast.Store())

    def apply_subs(node: ast.expr, subs: dict[str, ast.expr]) -> ast.expr:
        class _Sub(ast.NodeTransformer):
            def visit_Name(self, n: ast.Name) -> ast.AST:
                if isinstance(n.ctx, ast.Load) and n.id in subs:
                    return copy.deepcopy(subs[n.id])
                return n

        res = _Sub().visit(node)
        assert isinstance(res, ast.expr)
        return res

    class _CompFlat(ast.NodeTransformer):
        def _flat_comp(
            self, gens: list[ast.comprehension], elt: ast.expr
        ) -> tuple[list[ast.comprehension], ast.expr]:
            subs: dict[str, ast.expr] = {}
            for g in gens:
                if isinstance(g.target, ast.Tuple) and any(
                    isinstance(e, ast.Tuple) for e in g.target.elts
                ):
                    g.target = flatten_comp_target(g.target, subs)
                if subs:
                    g.ifs = [apply_subs(cond, subs) for cond in g.ifs]
            if subs:
                elt = apply_subs(elt, subs)
            return gens, elt

        def visit_ListComp(self, node: ast.ListComp) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            node.generators, node.elt = self._flat_comp(node.generators, node.elt)
            return node

        def visit_GeneratorExp(self, node: ast.GeneratorExp) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            node.generators, node.elt = self._flat_comp(node.generators, node.elt)
            return node

    def rw(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        comp_flat = _CompFlat()
        for st in stmts:
            if isinstance(st, (ast.FunctionDef, ast.ClassDef)):
                st.body = rw(st.body)
                out.append(st)
            elif isinstance(st, (ast.If, ast.While)):
                st.body = rw(st.body)
                st.orelse = rw(st.orelse)
                comp_flat.visit(st.test)
                out.append(st)
            elif isinstance(st, ast.For):
                st.body = rw(st.body)
                st.orelse = rw(st.orelse)
                if isinstance(st.target, ast.Tuple) and any(
                    isinstance(e, ast.Tuple) for e in st.target.elts
                ):
                    flat_elts: list[ast.expr] = []
                    prelude: list[ast.stmt] = []
                    for e in st.target.elts:
                        if isinstance(e, ast.Tuple):
                            tmp = f"_unp_{counter[0]}"
                            counter[0] += 1
                            flat_elts.append(ast.Name(id=tmp, ctx=ast.Store()))
                            prelude.extend(
                                expand_assign(e, ast.Name(id=tmp, ctx=ast.Load()), st)
                            )
                        else:
                            flat_elts.append(e)
                    st.target = ast.Tuple(elts=flat_elts, ctx=ast.Store())
                    st.body = [*prelude, *st.body]
                out.append(st)
            elif (
                isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Tuple)
                and any(isinstance(e, ast.Tuple) for e in st.targets[0].elts)
            ):
                comp_flat.visit(st.value)
                out.extend(expand_assign(st.targets[0], st.value, st))
            else:
                comp_flat.visit(st)
                out.append(st)
        return out

    tree.body = rw(tree.body)


def _freshen_except_handler_names(tree: ast.Module) -> None:
    """Rename `except T as e:` when `e` collides with a local or loop variable in the function."""
    counter = 0

    class _RnName(ast.NodeTransformer):
        def __init__(self, old: str, new: str) -> None:
            self._old = old
            self._new = new

        def visit_Name(self, node: ast.Name) -> ast.AST:
            if node.id == self._old:
                return ast.copy_location(ast.Name(id=self._new, ctx=node.ctx), node)
            return node

    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        other_bound: set[str] = {
            a.arg for a in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs)
        }
        for nd in ast.walk(fn):
            if isinstance(nd, ast.For) and isinstance(nd.target, ast.Name):
                other_bound.add(nd.target.id)
            elif isinstance(nd, ast.Assign):
                for tgt in nd.targets:
                    if isinstance(tgt, ast.Name):
                        other_bound.add(tgt.id)
            elif isinstance(nd, ast.AnnAssign) and isinstance(nd.target, ast.Name):
                other_bound.add(nd.target.id)
        for nd in ast.walk(fn):
            if isinstance(nd, ast.ExceptHandler) and nd.name and nd.name in other_bound:
                counter += 1
                old_nm = nd.name
                new_nm = f"_exc_{old_nm}_{counter}"
                nd.name = new_nm
                rn = _RnName(old_nm, new_nm)
                nd.body = [rn.visit(s) for s in nd.body]


def _rename_shadowed_for_targets(tree: ast.Module) -> None:
    """Alpha-rename `for` loop target names that are reassigned in sibling statements/loops."""
    counter = [0]

    def process_stmts(stmts: list[ast.stmt], prior_outer: set[str] | None = None) -> None:
        # Track names bound as targets of `ast.For` inside this statement list.
        assigned_per_stmt: list[set[str]] = []
        for st in stmts:
            names: set[str] = set()
            for nd in ast.walk(st):
                if isinstance(nd, ast.FunctionDef):
                    continue
                if isinstance(nd, ast.Name) and isinstance(nd.ctx, ast.Store):
                    names.add(nd.id)
            assigned_per_stmt.append(names)

        seen_so_far: set[str] = set(prior_outer) if prior_outer is not None else set()
        for idx, st in enumerate(stmts):
            if isinstance(st, (ast.FunctionDef, ast.ClassDef)):
                process_stmts(st.body, set())
                continue
            if isinstance(st, ast.For):
                later_assigned = set().union(*assigned_per_stmt[idx + 1 :]) if (
                    idx + 1 < len(stmts)
                ) else set()
                tgt_names = {n.id for n in ast.walk(st.target) if isinstance(n, ast.Name)}
                conflicts = tgt_names & (later_assigned | seen_so_far)
                for nm in sorted(conflicts):
                    used_outside = False
                    for nxt in stmts[idx + 1 :]:
                        if isinstance(nxt, ast.For) and nm in {
                            n.id for n in ast.walk(nxt.target) if isinstance(n, ast.Name)
                        }:
                            break
                        saw_store = False
                        read_before_store = False
                        for n in ast.walk(nxt):
                            if isinstance(n, ast.Name) and n.id == nm:
                                if isinstance(n.ctx, ast.Store):
                                    saw_store = True
                                    break
                                if isinstance(n.ctx, ast.Load):
                                    read_before_store = True
                                    break
                        if read_before_store:
                            used_outside = True
                            break
                        if saw_store:
                            break
                    if used_outside:
                        continue
                    new_nm = f"_fv_{counter[0]}"
                    counter[0] += 1

                    class _Ren(ast.NodeTransformer):
                        def __init__(self, old_n: str, new_n: str) -> None:
                            self._old = old_n
                            self._new = new_n

                        def visit_Name(self, n: ast.Name) -> ast.AST:
                            if n.id == self._old:
                                return ast.copy_location(ast.Name(id=self._new, ctx=n.ctx), n)
                            return n

                    ren = _Ren(nm, new_nm)
                    new_tgt = ren.visit(st.target)
                    assert isinstance(new_tgt, ast.expr)
                    st.target = new_tgt
                    st.body = [ren.visit(b) for b in st.body]
                    st.orelse = [ren.visit(b) for b in st.orelse]
                process_stmts(st.body, seen_so_far | tgt_names)
                process_stmts(st.orelse, seen_so_far)
            elif isinstance(st, ast.If):
                def _branch_stores(bs: list[ast.stmt]) -> set[str]:
                    out_s: set[str] = set()
                    for b in bs:
                        for nd in ast.walk(b):
                            if isinstance(nd, ast.FunctionDef):
                                continue
                            if isinstance(nd, ast.Name) and isinstance(nd.ctx, ast.Store):
                                out_s.add(nd.id)
                    return out_s

                b_stores = _branch_stores(st.body)
                e_stores = _branch_stores(st.orelse)
                process_stmts(st.body, seen_so_far | e_stores)
                process_stmts(st.orelse, seen_so_far | b_stores)
            elif isinstance(st, ast.While):
                process_stmts(st.body, seen_so_far)
                process_stmts(st.orelse, seen_so_far)
            seen_so_far.update(assigned_per_stmt[idx])

    process_stmts(tree.body, set())


def _rewrite_heterogeneous_tuple_cache_dicts(tree: ast.Module) -> None:
    """Serialize `self.<cache>: Dict[Tuple, V]` with heterogeneous tagged tuple keys to `str`."""
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef) or _is_stdlib_mod_sym(cls.name):
            continue
        bare_tuple_caches: dict[str, list[ast.AnnAssign]] = {}
        for m in cls.body:
            if (
                isinstance(m, ast.AnnAssign)
                and isinstance(m.target, ast.Name)
                and isinstance(m.annotation, ast.Subscript)
                and isinstance(m.annotation.value, ast.Name)
                and m.annotation.value.id in ("dict", "Dict")
                and isinstance(m.annotation.slice, ast.Tuple)
                and len(m.annotation.slice.elts) == 2
                and isinstance(m.annotation.slice.elts[0], ast.Name)
                and m.annotation.slice.elts[0].id in ("tuple", "Tuple")
            ):
                bare_tuple_caches.setdefault(m.target.id, []).append(m)
            elif isinstance(m, ast.FunctionDef) and m.name == "__init__":
                for b in m.body:
                    if (
                        isinstance(b, ast.AnnAssign)
                        and isinstance(b.target, ast.Attribute)
                        and isinstance(b.target.value, ast.Name)
                        and b.target.value.id == "self"
                        and isinstance(b.annotation, ast.Subscript)
                        and isinstance(b.annotation.value, ast.Name)
                        and b.annotation.value.id in ("dict", "Dict")
                        and isinstance(b.annotation.slice, ast.Tuple)
                        and len(b.annotation.slice.elts) == 2
                        and isinstance(b.annotation.slice.elts[0], ast.Name)
                        and b.annotation.slice.elts[0].id in ("tuple", "Tuple")
                    ):
                        bare_tuple_caches.setdefault(b.target.attr, []).append(b)
        if not bare_tuple_caches:
            continue
        for cname, decls in bare_tuple_caches.items():
            # Collect methods referencing `self.<cname>[k]` or `k in self.<cname>`.
            key_assigns: list[tuple[ast.Assign, str, dict[str, int]]] = []
            safe = True
            for m in cls.body:
                if not isinstance(m, ast.FunctionDef):
                    continue
                param_tuple_lens: dict[str, int] = {}
                for arg in m.args.args:
                    ann = arg.annotation
                    if (
                        isinstance(ann, ast.Subscript)
                        and isinstance(ann.value, ast.Name)
                        and ann.value.id in ("tuple", "Tuple")
                        and isinstance(ann.slice, ast.Tuple)
                        and ann.slice.elts
                        and not any(
                            isinstance(e, ast.Constant) and e.value is Ellipsis
                            for e in ann.slice.elts
                        )
                    ):
                        param_tuple_lens[arg.arg] = len(ann.slice.elts)
                k_names: set[str] = set()
                uses_cache = False
                for nd in ast.walk(m):
                    if (
                        isinstance(nd, ast.Subscript)
                        and isinstance(nd.value, ast.Attribute)
                        and isinstance(nd.value.value, ast.Name)
                        and nd.value.value.id == "self"
                        and nd.value.attr == cname
                    ):
                        uses_cache = True
                        if isinstance(nd.slice, ast.Name):
                            k_names.add(nd.slice.id)
                        else:
                            safe = False
                            break
                    elif isinstance(nd, ast.Compare):
                        for comp in nd.comparators:
                            if (
                                isinstance(comp, ast.Attribute)
                                and isinstance(comp.value, ast.Name)
                                and comp.value.id == "self"
                                and comp.attr == cname
                            ):
                                uses_cache = True
                                if isinstance(nd.left, ast.Name):
                                    k_names.add(nd.left.id)
                                else:
                                    safe = False
                                    break
                if not safe:
                    break
                if not uses_cache:
                    continue
                for kn in k_names:
                    defs = [
                        nd
                        for nd in ast.walk(m)
                        if isinstance(nd, ast.Assign)
                        and len(nd.targets) == 1
                        and isinstance(nd.targets[0], ast.Name)
                        and nd.targets[0].id == kn
                    ]
                    if len(defs) != 1 or not isinstance(defs[0].value, ast.Tuple):
                        safe = False
                        break
                    tup = defs[0].value
                    if (
                        not tup.elts
                        or not isinstance(tup.elts[0], ast.Constant)
                        or not isinstance(tup.elts[0].value, str)
                    ):
                        safe = False
                        break
                    # Ensure `kn` is only used in `in`/`not in` and subscripting `self.<cname>`.
                    key_assigns.append((defs[0], kn, param_tuple_lens))
                if not safe:
                    break
            if not safe or not key_assigns:
                continue
            for asg_nd, _kn, tup_lens in key_assigns:
                tup_val = asg_nd.value
                assert isinstance(tup_val, ast.Tuple)
                fvals: list[ast.expr] = []
                for idx_e, el in enumerate(tup_val.elts):
                    if idx_e > 0:
                        fvals.append(ast.Constant(value="|"))
                    if isinstance(el, ast.Constant) and isinstance(el.value, str):
                        fvals.append(ast.Constant(value=el.value))
                    elif isinstance(el, ast.Name) and el.id in tup_lens:
                        arity = tup_lens[el.id]
                        for ti in range(arity):
                            if ti > 0:
                                fvals.append(ast.Constant(value=","))
                            sub_e = ast.Subscript(
                                value=ast.Name(id=el.id, ctx=ast.Load()),
                                slice=ast.Constant(value=ti),
                                ctx=ast.Load(),
                            )
                            fvals.append(ast.FormattedValue(value=sub_e, conversion=-1))
                    else:
                        fvals.append(ast.FormattedValue(value=el, conversion=-1))
                fstr = ast.JoinedStr(values=fvals)
                ast.copy_location(fstr, tup_val)
                asg_nd.value = fstr
            for decl in decls:
                assert isinstance(decl.annotation, ast.Subscript)
                assert isinstance(decl.annotation.slice, ast.Tuple)
                decl.annotation.slice.elts[0] = ast.Name(id="str", ctx=ast.Load())


def _rewrite_staticmethod_patches(tree: ast.Module) -> None:
    """Resolve `orig = Cls.m; def p(...): ...; Cls.m = staticmethod(p)` statically."""
    cls_map: dict[str, ast.ClassDef] = {
        st.name: st for st in tree.body if isinstance(st, ast.ClassDef)
    }
    aliases: dict[str, tuple[int, str, str]] = {}  # orig_name -> (idx, cls_name, meth_name)
    fn_defs: dict[str, tuple[int, ast.FunctionDef]] = {}
    patches: list[tuple[int, str, str, str]] = []  # (idx, cls_name, meth_name, patch_name)

    for idx, st in enumerate(tree.body):
        if (
            isinstance(st, ast.Assign)
            and len(st.targets) == 1
            and isinstance(st.targets[0], ast.Name)
            and isinstance(st.value, ast.Attribute)
            and isinstance(st.value.value, ast.Name)
            and st.value.value.id in cls_map
        ):
            aliases[st.targets[0].id] = (idx, st.value.value.id, st.value.attr)
        elif isinstance(st, ast.FunctionDef):
            fn_defs[st.name] = (idx, st)
        elif (
            isinstance(st, ast.Assign)
            and len(st.targets) == 1
            and isinstance(st.targets[0], ast.Attribute)
            and isinstance(st.targets[0].value, ast.Name)
            and st.targets[0].value.id in cls_map
            and isinstance(st.value, ast.Call)
            and isinstance(st.value.func, ast.Name)
            and st.value.func.id == "staticmethod"
            and len(st.value.args) == 1
            and isinstance(st.value.args[0], ast.Name)
        ):
            patches.append(
                (idx, st.targets[0].value.id, st.targets[0].attr, st.value.args[0].id)
            )

    remove_indices: set[int] = set()
    insert_before: dict[int, ast.FunctionDef] = {}
    for p_idx, cls_name, meth_name, patch_name in patches:
        if patch_name not in fn_defs:
            continue
        f_idx, patch_fn = fn_defs[patch_name]
        # Find matching alias `orig = Cls.meth` if present.
        alias_entry = next(
            (
                (nm, info)
                for nm, info in aliases.items()
                if info[1] == cls_name and info[2] == meth_name
            ),
            None,
        )
        cls_node = cls_map[cls_name]
        meth_pos: int | None = None
        orig_meth: ast.FunctionDef | None = None
        for m_i, m_st in enumerate(cls_node.body):
            if isinstance(m_st, ast.FunctionDef) and m_st.name == meth_name:
                is_static = any(
                    isinstance(d, ast.Name) and d.id == "staticmethod" for d in m_st.decorator_list
                )
                if is_static:
                    meth_pos = m_i
                    orig_meth = m_st
                break
        if meth_pos is None or orig_meth is None:
            continue
        # Ensure `patch_name` is only referenced at this `staticmethod(patch_name)`.
        p_refs = [
            n
            for n in ast.walk(tree)
            if isinstance(n, ast.Name) and n.id == patch_name and isinstance(n.ctx, ast.Load)
        ]
        if len(p_refs) != 1:
            continue
        if alias_entry is not None:
            alias_nm, (a_idx, _, _) = alias_entry
            hoisted = copy.deepcopy(orig_meth)
            hoisted.name = alias_nm
            hoisted.decorator_list = []
            insert_before[a_idx] = hoisted
            remove_indices.add(a_idx)
        new_meth = copy.deepcopy(patch_fn)
        new_meth.name = meth_name
        new_meth.decorator_list = [ast.Name(id="staticmethod", ctx=ast.Load())]
        cls_node.body[meth_pos] = new_meth
        remove_indices.add(f_idx)
        remove_indices.add(p_idx)

    if not remove_indices:
        return
    new_body: list[ast.stmt] = []
    for idx, st in enumerate(tree.body):
        if idx in insert_before:
            new_body.append(insert_before[idx])
        if idx not in remove_indices:
            new_body.append(st)
    tree.body = new_body


def _dedupe_top_level_defs(tree: ast.Module) -> None:
    """Keep the last definition when a module redefines the same top-level `def`."""
    last_idx: dict[str, int] = {}
    for idx, stmt in enumerate(tree.body):
        if isinstance(stmt, ast.FunctionDef):
            last_idx[stmt.name] = idx
    tree.body = [
        stmt
        for idx, stmt in enumerate(tree.body)
        if not (isinstance(stmt, ast.FunctionDef) and last_idx[stmt.name] != idx)
    ]


def _box_nonlocal_cells(tree: ast.Module) -> None:
    """Lower `nonlocal` bindings in nested functions into 1-element mutable list cells."""
    counter = [0]

    def _collect_nonlocals(fn: ast.FunctionDef) -> set[str]:
        found: set[str] = set()
        for child in fn.body:
            if isinstance(child, ast.FunctionDef):
                for nd in ast.walk(child):
                    if isinstance(nd, ast.Nonlocal):
                        found.update(nd.names)
        return found

    def _process_fn(fn: ast.FunctionDef) -> None:
        for st in fn.body:
            if isinstance(st, ast.FunctionDef):
                _process_fn(st)
        nl_names = _collect_nonlocals(fn)
        if not nl_names:
            return
        local_assigned: set[str] = set()
        for st in fn.body:
            if isinstance(st, ast.FunctionDef):
                continue
            for nd in ast.walk(st):
                if isinstance(nd, ast.FunctionDef):
                    continue
                if isinstance(nd, ast.Name) and isinstance(nd.ctx, ast.Store):
                    local_assigned.add(nd.id)
        to_box = sorted(nl_names & local_assigned)
        if not to_box:
            return
        cell_map: dict[str, str] = {}
        for nm in to_box:
            counter[0] += 1
            cell_map[nm] = f"_nl_{nm}_{counter[0]}"

        class _CellRw(ast.NodeTransformer):
            def __init__(self, cmap: dict[str, str], is_root: bool) -> None:
                self._cmap = cmap
                self._is_root = is_root

            def _cell_ref(self, nm: str, ctx: ast.expr_context, ref: ast.AST) -> ast.Subscript:
                return ast.copy_location(
                    ast.Subscript(
                        value=ast.Name(id=self._cmap[nm], ctx=ast.Load()),
                        slice=ast.Constant(value=0),
                        ctx=ctx,
                    ),
                    ref,
                )

            def visit_Nonlocal(self, node: ast.Nonlocal) -> ast.AST | None:
                rem = [n for n in node.names if n not in self._cmap]
                if not rem:
                    return ast.copy_location(ast.Pass(), node)
                node.names = rem
                return node

            def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
                shadowed = {a.arg for a in node.args.args}
                sub_map = {k: v for k, v in self._cmap.items() if k not in shadowed}
                if not sub_map:
                    return node
                inner = _CellRw(sub_map, is_root=False)
                node.body = [inner.visit(s) for s in node.body]
                return node

            def visit_Name(self, node: ast.Name) -> ast.AST:
                if node.id in self._cmap:
                    return self._cell_ref(node.id, node.ctx, node)
                return node

        first_done: set[str] = set()
        new_body: list[ast.stmt] = []
        rw = _CellRw(cell_map, is_root=True)
        for st in fn.body:
            if (
                isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Name)
                and st.targets[0].id in cell_map
                and st.targets[0].id not in first_done
            ):
                nm = st.targets[0].id
                first_done.add(nm)
                val_rw = rw.visit(st.value)
                assert isinstance(val_rw, ast.expr)
                box = ast.copy_location(
                    ast.Assign(
                        targets=[ast.Name(id=cell_map[nm], ctx=ast.Store())],
                        value=ast.List(elts=[val_rw], ctx=ast.Load()),
                    ),
                    st,
                )
                new_body.append(box)
            elif (
                isinstance(st, ast.AnnAssign)
                and isinstance(st.target, ast.Name)
                and st.target.id in cell_map
                and st.target.id not in first_done
                and st.value is not None
            ):
                nm = st.target.id
                first_done.add(nm)
                val_rw = rw.visit(st.value)
                assert isinstance(val_rw, ast.expr)
                box_ann = ast.Subscript(
                    value=ast.Name(id="list", ctx=ast.Load()),
                    slice=st.annotation,
                    ctx=ast.Load(),
                )
                ann_box = ast.copy_location(
                    ast.AnnAssign(
                        target=ast.Name(id=cell_map[nm], ctx=ast.Store()),
                        annotation=box_ann,
                        value=ast.List(elts=[val_rw], ctx=ast.Load()),
                        simple=1,
                    ),
                    st,
                )
                new_body.append(ann_box)
            else:
                new_body.append(rw.visit(st))
        # Unbox read-only nonlocal cell guards `if _nl_x[0] is None: return ...` into a local
        # variable so native Optional narrowing applies to subsequent reads.
        nested_names = {st.name for st in new_body if isinstance(st, ast.FunctionDef)}
        cell_names = set(cell_map.values())
        unboxed_done: set[str] = set()
        idx_nb = 0
        while idx_nb < len(new_body):
            st_nb = new_body[idx_nb]
            if (
                isinstance(st_nb, ast.If)
                and isinstance(st_nb.test, ast.Compare)
                and len(st_nb.test.ops) == 1
                and isinstance(st_nb.test.ops[0], ast.Is)
                and isinstance(st_nb.test.comparators[0], ast.Constant)
                and st_nb.test.comparators[0].value is None
                and isinstance(st_nb.test.left, ast.Subscript)
                and isinstance(st_nb.test.left.value, ast.Name)
                and st_nb.test.left.value.id in cell_names
                and st_nb.test.left.value.id not in unboxed_done
                and isinstance(st_nb.test.left.slice, ast.Constant)
                and st_nb.test.left.slice.value == 0
                and bool(st_nb.body)
                and isinstance(st_nb.body[-1], ast.Return)
            ):
                c_nm = st_nb.test.left.value.id
                tail = new_body[idx_nb:]
                calls_nested = any(
                    isinstance(sub, ast.Call)
                    and isinstance(sub.func, ast.Name)
                    and sub.func.id in nested_names
                    for t_st in tail
                    for sub in ast.walk(t_st)
                )
                stores_cell = any(
                    isinstance(sub, ast.Subscript)
                    and isinstance(sub.value, ast.Name)
                    and sub.value.id == c_nm
                    and isinstance(sub.ctx, ast.Store)
                    for t_st in tail
                    for sub in ast.walk(t_st)
                )
                if not calls_nested and not stores_cell:
                    unb_nm = f"_ub_{c_nm}"

                    class _UnboxRw(ast.NodeTransformer):
                        def __init__(self, cell_id: str, local_id: str) -> None:
                            self._c = cell_id
                            self._l = local_id

                        def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
                            if (
                                isinstance(node.value, ast.Name)
                                and node.value.id == self._c
                                and isinstance(node.slice, ast.Constant)
                                and node.slice.value == 0
                                and isinstance(node.ctx, ast.Load)
                            ):
                                return ast.copy_location(
                                    ast.Name(id=self._l, ctx=ast.Load()), node
                                )
                            return self.generic_visit(node)

                    urw = _UnboxRw(c_nm, unb_nm)
                    for j_nb in range(idx_nb, len(new_body)):
                        new_body[j_nb] = urw.visit(new_body[j_nb])
                    load_st = ast.copy_location(
                        ast.Assign(
                            targets=[ast.Name(id=unb_nm, ctx=ast.Store())],
                            value=ast.Subscript(
                                value=ast.Name(id=c_nm, ctx=ast.Load()),
                                slice=ast.Constant(value=0),
                                ctx=ast.Load(),
                            ),
                        ),
                        st_nb,
                    )
                    new_body.insert(idx_nb, load_st)
                    unboxed_done.add(c_nm)
                    idx_nb += 1
            idx_nb += 1
        fn.body = new_body

    for top in tree.body:
        if isinstance(top, ast.FunctionDef):
            _process_fn(top)
        elif isinstance(top, ast.ClassDef):
            for member in top.body:
                if isinstance(member, ast.FunctionDef):
                    _process_fn(member)


def _expand_discard_starred_unpack(tree: ast.Module) -> None:
    """Rewrite `a, [b,] *_ = expr` into temp indexing (`_su = expr; a = _su[0]; ...`)."""
    counter = [0]

    def _rw_list(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        for st in stmts:
            if (
                isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Tuple)
                and len(st.targets[0].elts) >= 2
                and isinstance(st.targets[0].elts[-1], ast.Starred)
                and isinstance(st.targets[0].elts[-1].value, ast.Name)
                and st.targets[0].elts[-1].value.id == "_"
                and all(not isinstance(e, ast.Starred) for e in st.targets[0].elts[:-1])
            ):
                counter[0] += 1
                tmp = f"_su_{counter[0]}"
                out.append(
                    ast.copy_location(
                        ast.Assign(
                            targets=[ast.Name(id=tmp, ctx=ast.Store())],
                            value=st.value,
                        ),
                        st,
                    )
                )
                for idx, elt in enumerate(st.targets[0].elts[:-1]):
                    out.append(
                        ast.copy_location(
                            ast.Assign(
                                targets=[elt],
                                value=ast.Subscript(
                                    value=ast.Name(id=tmp, ctx=ast.Load()),
                                    slice=ast.Constant(value=idx),
                                    ctx=ast.Load(),
                                ),
                            ),
                            st,
                        )
                    )
                continue
            if isinstance(st, (ast.FunctionDef, ast.ClassDef)):
                st.body = _rw_list(st.body)
            elif isinstance(st, (ast.If, ast.While, ast.For)):
                st.body = _rw_list(st.body)
                st.orelse = _rw_list(st.orelse)
            elif isinstance(st, ast.With):
                st.body = _rw_list(st.body)
            elif isinstance(st, ast.Try):
                st.body = _rw_list(st.body)
                for h in st.handlers:
                    h.body = _rw_list(h.body)
                st.orelse = _rw_list(st.orelse)
                st.finalbody = _rw_list(st.finalbody)
            out.append(st)
        return out

    tree.body = _rw_list(tree.body)


_BARE_CONTAINER_NAMES = frozenset(
    {
        "tuple",
        "Tuple",
        "dict",
        "Dict",
        "set",
        "Set",
        "list",
        "List",
        "deque",
        "mod_collections__deque",
    }
)


def _contains_bare_container(node: ast.expr | None) -> bool:
    if node is None:
        return False
    if isinstance(node, ast.Name):
        return node.id in _BARE_CONTAINER_NAMES
    if isinstance(node, ast.Subscript):
        if isinstance(node.slice, ast.Tuple):
            return any(_contains_bare_container(e) for e in node.slice.elts)
        return _contains_bare_container(node.slice)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return _contains_bare_container(node.left) or _contains_bare_container(node.right)
    if isinstance(node, ast.Tuple):
        return any(_contains_bare_container(e) for e in node.elts)
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        try:
            inner = ast.parse(node.value, mode="eval").body
        except SyntaxError:
            return False
        return _contains_bare_container(inner)
    return False


def _freshen_discard_targets(tree: ast.Module) -> None:
    """Give write-only `_` targets unique names so reused discards may have distinct types."""
    counter = [0]

    def _has_underscore_load(stmts: list[ast.stmt]) -> bool:
        stack: list[ast.AST] = list(stmts)
        while stack:
            node = stack.pop()
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                continue
            if isinstance(node, ast.Name) and node.id == "_" and isinstance(node.ctx, ast.Load):
                return True
            stack.extend(ast.iter_child_nodes(node))
        return False

    def _ren_target(node: ast.expr) -> ast.expr:
        if isinstance(node, ast.Name) and node.id == "_" and isinstance(node.ctx, ast.Store):
            nm = f"_disc_{counter[0]}"
            counter[0] += 1
            return ast.copy_location(ast.Name(id=nm, ctx=ast.Store()), node)
        if isinstance(node, (ast.Tuple, ast.List)):
            node.elts = [_ren_target(e) for e in node.elts]
        return node

    def _rw_scope(stmts: list[ast.stmt], allow_rename: bool) -> None:
        for st in stmts:
            if isinstance(st, ast.FunctionDef):
                _rw_scope(st.body, not _has_underscore_load(st.body))
                continue
            if isinstance(st, ast.ClassDef):
                _rw_scope(st.body, False)
                continue
            if allow_rename:
                if isinstance(st, ast.For):
                    st.target = _ren_target(st.target)
                elif isinstance(st, ast.Assign):
                    st.targets = [_ren_target(t) for t in st.targets]
            if isinstance(st, (ast.If, ast.While, ast.For)):
                _rw_scope(st.body, allow_rename)
                _rw_scope(st.orelse, allow_rename)
            elif isinstance(st, ast.With):
                _rw_scope(st.body, allow_rename)
            elif isinstance(st, ast.Try):
                _rw_scope(st.body, allow_rename)
                for h in st.handlers:
                    _rw_scope(h.body, allow_rename)
                _rw_scope(st.orelse, allow_rename)
                _rw_scope(st.finalbody, allow_rename)

    _rw_scope(tree.body, not _has_underscore_load(tree.body))


def _rename_disjoint_block_locals(tree: ast.Module) -> None:
    """Alpha-rename block-local variables reused with different types across disjoint blocks."""
    counter = [0]

    def _collect_stores(stmts: list[ast.stmt]) -> set[str]:
        out: set[str] = set()
        stack: list[ast.AST] = list(stmts)
        while stack:
            nd = stack.pop()
            if isinstance(nd, (ast.FunctionDef, ast.ClassDef)):
                continue
            if isinstance(nd, ast.Name) and isinstance(nd.ctx, ast.Store):
                out.add(nd.id)
            stack.extend(ast.iter_child_nodes(nd))
        return out

    def _collect_non_renamable(stmts: list[ast.stmt]) -> set[str]:
        out: set[str] = set()
        stack: list[ast.AST] = list(stmts)
        while stack:
            nd = stack.pop()
            if isinstance(nd, ast.FunctionDef):
                for sub in ast.walk(nd):
                    if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Load):
                        out.add(sub.id)
                continue
            if isinstance(nd, (ast.Global, ast.Nonlocal)):
                out.update(nd.names)
            elif (
                isinstance(nd, (ast.AugAssign, ast.AnnAssign))
                and isinstance(nd.target, ast.Name)
            ):
                out.add(nd.target.id)
            stack.extend(ast.iter_child_nodes(nd))
        return out

    def _expr_loads(expr: ast.expr | None, nm: str) -> bool:
        if expr is None:
            return False
        for nd in ast.walk(expr):
            if isinstance(nd, ast.Name) and nd.id == nm and isinstance(nd.ctx, ast.Load):
                return True
        return False

    def _target_stores(tgt: ast.expr, nm: str) -> bool:
        for nd in ast.walk(tgt):
            if isinstance(nd, ast.Name) and nd.id == nm and isinstance(nd.ctx, ast.Store):
                return True
        return False

    def _reads_before_assign(nm: str, stmts: list[ast.stmt]) -> tuple[bool, bool]:
        """Return (read_before_def, definitely_assigned)."""
        for st in stmts:
            if isinstance(st, (ast.FunctionDef, ast.ClassDef)):
                continue
            if isinstance(st, ast.Assign):
                if _expr_loads(st.value, nm):
                    return True, False
                if len(st.targets) == 1 and _target_stores(st.targets[0], nm):
                    return False, True
            elif isinstance(st, ast.AnnAssign):
                if _expr_loads(st.value, nm):
                    return True, False
                if st.value is not None and isinstance(st.target, ast.Name) and st.target.id == nm:
                    return False, True
            elif isinstance(st, ast.AugAssign):
                if isinstance(st.target, ast.Name) and st.target.id == nm:
                    return True, False
                if _expr_loads(st.value, nm) or _expr_loads(st.target, nm):
                    return True, False
            elif isinstance(st, ast.If):
                if _expr_loads(st.test, nm):
                    return True, False
                rb, db = _reads_before_assign(nm, st.body)
                re, de = _reads_before_assign(nm, st.orelse)
                if rb or re:
                    return True, False
                if db and de:
                    return False, True
            elif isinstance(st, ast.For):
                if _expr_loads(st.iter, nm):
                    return True, False
                if _target_stores(st.target, nm):
                    continue
                rb, _ = _reads_before_assign(nm, st.body)
                re, _ = _reads_before_assign(nm, st.orelse)
                if rb or re:
                    return True, False
            elif isinstance(st, ast.With):
                for item in st.items:
                    if _expr_loads(item.context_expr, nm):
                        return True, False
                    if item.optional_vars is not None and _target_stores(item.optional_vars, nm):
                        return False, True
                rw_b, dw_b = _reads_before_assign(nm, st.body)
                if rw_b:
                    return True, False
                if dw_b:
                    return False, True
            elif isinstance(st, ast.Return):
                if _expr_loads(st.value, nm):
                    return True, False
                return False, True
            elif isinstance(st, ast.While):
                if _expr_loads(st.test, nm):
                    return True, False
                rb, _ = _reads_before_assign(nm, st.body)
                re, _ = _reads_before_assign(nm, st.orelse)
                if rb or re:
                    return True, False
            else:
                for nd in ast.walk(st):
                    if isinstance(nd, ast.Name) and nd.id == nm and isinstance(nd.ctx, ast.Load):
                        return True, False
        return False, False

    def _ren_names(stmts: list[ast.stmt], mapping: dict[str, str]) -> None:
        class _R(ast.NodeTransformer):
            def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
                return node

            def visit_ClassDef(self, node: ast.ClassDef) -> ast.AST:
                return node

            def visit_Name(self, node: ast.Name) -> ast.AST:
                if node.id in mapping:
                    return ast.copy_location(ast.Name(id=mapping[node.id], ctx=node.ctx), node)
                return node

        ren = _R()
        for i, s in enumerate(stmts):
            res = ren.visit(s)
            assert isinstance(res, ast.stmt)
            stmts[i] = res

    def _process_stmts(
        stmts: list[ast.stmt], prior_outer: set[str], pinned: set[str]
    ) -> None:
        seen = set(prior_outer)
        stores_per = [_collect_stores([s]) for s in stmts]
        for idx, st in enumerate(stmts):
            if isinstance(st, ast.If):
                after = stmts[idx + 1 :]
                later_stores: set[str] = set()
                for s_set in stores_per[idx + 1 :]:
                    later_stores.update(s_set)
                b_stores = _collect_stores(st.body)
                e_stores = _collect_stores(st.orelse)
                b_ren: dict[str, str] = {}
                for nm in sorted(b_stores):
                    if nm in seen or nm in pinned or nm.startswith("_"):
                        continue
                    if nm not in (later_stores | e_stores):
                        continue
                    rb_after, _ = _reads_before_assign(nm, after)
                    rb_self, _ = _reads_before_assign(nm, st.body)
                    if not rb_after and not rb_self:
                        b_ren[nm] = f"_bl_{counter[0]}"
                        counter[0] += 1
                if b_ren:
                    _ren_names(st.body, b_ren)
                    b_stores = _collect_stores(st.body)
                e_ren: dict[str, str] = {}
                for nm in sorted(e_stores):
                    if nm in seen or nm in pinned or nm.startswith("_"):
                        continue
                    if nm not in later_stores:
                        continue
                    rb_after, _ = _reads_before_assign(nm, after)
                    rb_self, _ = _reads_before_assign(nm, st.orelse)
                    if not rb_after and not rb_self:
                        e_ren[nm] = f"_bl_{counter[0]}"
                        counter[0] += 1
                if e_ren:
                    _ren_names(st.orelse, e_ren)
                    e_stores = _collect_stores(st.orelse)
                _process_stmts(st.body, seen | e_stores, pinned)
                _process_stmts(st.orelse, seen | b_stores, pinned)
                seen.update(b_stores)
                seen.update(e_stores)
                continue
            if isinstance(st, ast.For):
                after_f = stmts[idx + 1 :]
                later_f: set[str] = set()
                for s_set in stores_per[idx + 1 :]:
                    later_f.update(s_set)
                tgt_names = {n.id for n in ast.walk(st.target) if isinstance(n, ast.Name)}
                f_stores = _collect_stores(st.body)
                f_ren: dict[str, str] = {}
                for nm in sorted(f_stores):
                    if nm in seen or nm in pinned or nm in tgt_names or nm.startswith("_"):
                        continue
                    if nm not in (later_f | _collect_stores(st.orelse)):
                        continue
                    rb_after_f, _ = _reads_before_assign(nm, after_f)
                    rb_self_f, _ = _reads_before_assign(nm, st.body)
                    if not rb_after_f and not rb_self_f:
                        f_ren[nm] = f"_bl_{counter[0]}"
                        counter[0] += 1
                if f_ren:
                    _ren_names(st.body, f_ren)
                    stores_per[idx] = _collect_stores([st])
                _process_stmts(st.body, seen | tgt_names, pinned)
                _process_stmts(st.orelse, seen, pinned)
            elif isinstance(st, ast.While):
                _process_stmts(st.body, seen, pinned)
                _process_stmts(st.orelse, seen, pinned)
            seen.update(stores_per[idx])

    for top in tree.body:
        if isinstance(top, ast.FunctionDef):
            params = {
                a.arg for a in (*top.args.posonlyargs, *top.args.args, *top.args.kwonlyargs)
            }
            _process_stmts(top.body, params, _collect_non_renamable(top.body))
        elif isinstance(top, ast.ClassDef):
            for mem in top.body:
                if isinstance(mem, ast.FunctionDef):
                    params = {
                        a.arg
                        for a in (*mem.args.posonlyargs, *mem.args.args, *mem.args.kwonlyargs)
                    }
                    _process_stmts(mem.body, params, _collect_non_renamable(mem.body))


def _specialize_any_params_from_callers(tree: ast.Module) -> None:
    """Specialize `param: Any` when every call site passes the same known class."""
    known_classes = {st.name for st in tree.body if isinstance(st, ast.ClassDef)}
    fn_returns: dict[str, str] = {
        st.name: st.returns.id
        for st in tree.body
        if isinstance(st, ast.FunctionDef) and isinstance(st.returns, ast.Name)
        and st.returns.id in known_classes
    }
    if not known_classes:
        return

    def _infer_locals(fn: ast.FunctionDef) -> dict[str, str]:
        env: dict[str, str] = {}
        for pa in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs):
            if isinstance(pa.annotation, ast.Name) and pa.annotation.id in known_classes:
                env[pa.arg] = pa.annotation.id
        for nd in ast.walk(fn):
            if isinstance(nd, ast.AnnAssign) and isinstance(nd.target, ast.Name):
                if isinstance(nd.annotation, ast.Name) and nd.annotation.id in known_classes:
                    env[nd.target.id] = nd.annotation.id
            elif (
                isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Name)
                and isinstance(nd.value, ast.Call)
                and isinstance(nd.value.func, ast.Name)
            ):
                if nd.value.func.id in known_classes:
                    env[nd.targets[0].id] = nd.value.func.id
                elif nd.value.func.id in fn_returns:
                    env[nd.targets[0].id] = fn_returns[nd.value.func.id]
        return env

    # Collect call sites for class methods `(cls_nm, method_name)` and top-level functions.
    method_targets: dict[tuple[str, str], ast.FunctionDef] = {}
    for st in tree.body:
        if isinstance(st, ast.ClassDef) and not _is_stdlib_mod_sym(st.name):
            for mem in st.body:
                if (
                    isinstance(mem, ast.FunctionDef)
                    and len(mem.args.args) >= 2
                    and any(
                        isinstance(a.annotation, ast.Name) and a.annotation.id == "Any"
                        for a in mem.args.args[1:]
                    )
                ):
                    method_targets[(st.name, mem.name)] = mem
    if not method_targets:
        return

    for _pass in range(8):
        arg_types: dict[tuple[str, str], dict[int, set[str]]] = {
            k: {} for k in method_targets
        }
        seen_calls: set[tuple[str, str]] = set()
        for st in tree.body:
            if isinstance(st, ast.ClassDef) and not _is_stdlib_mod_sym(st.name):
                for mem in st.body:
                    if not isinstance(mem, ast.FunctionDef):
                        continue
                    env = _infer_locals(mem)
                    for nd in ast.walk(mem):
                        if not (
                            isinstance(nd, ast.Call)
                            and isinstance(nd.func, ast.Attribute)
                            and not nd.keywords
                        ):
                            continue
                        key = (st.name, nd.func.attr)
                        if key not in method_targets:
                            continue
                        seen_calls.add(key)
                        rec = arg_types[key]
                        for idx_a, a_expr in enumerate(nd.args):
                            slot = rec.setdefault(idx_a, set())
                            if isinstance(a_expr, ast.Name) and a_expr.id in env:
                                slot.add(env[a_expr.id])
                            else:
                                slot.add("__UNKNOWN__")

        changed = False
        for key, fn_def in method_targets.items():
            if key not in seen_calls:
                continue
            rec = arg_types[key]
            for idx_a, pa in enumerate(fn_def.args.args[1:]):
                if not (isinstance(pa.annotation, ast.Name) and pa.annotation.id == "Any"):
                    continue
                cand_s = rec.get(idx_a)
                if cand_s is not None and len(cand_s) == 1:
                    only_cls = next(iter(cand_s))
                    if only_cls != "__UNKNOWN__" and only_cls in known_classes:
                        pa.annotation = ast.Name(id=only_cls, ctx=ast.Load())
                        changed = True
        if not changed:
            break


def _specialize_opt_any_ctor_params(tree: ast.Module) -> None:
    """Specialize `Cls.__init__(..., p: Any | None)` when all callers pass one class."""
    known_classes = {
        st.name
        for st in tree.body
        if isinstance(st, ast.ClassDef) and not _is_stdlib_mod_sym(st.name)
    }
    if not known_classes:
        return

    def _unwrap_opt_name(ann: ast.expr | None) -> tuple[bool, str | None]:
        if isinstance(ann, ast.BinOp) and isinstance(ann.op, ast.BitOr):
            if (
                isinstance(ann.right, ast.Constant)
                and ann.right.value is None
                and isinstance(ann.left, ast.Name)
            ):
                return True, ann.left.id
            if (
                isinstance(ann.left, ast.Constant)
                and ann.left.value is None
                and isinstance(ann.right, ast.Name)
            ):
                return True, ann.right.id
        if (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and (ann.value.id == "Optional" or ann.value.id.endswith("__Optional"))
            and isinstance(ann.slice, ast.Name)
        ):
            return True, ann.slice.id
        if isinstance(ann, ast.Name):
            return False, ann.id
        return False, None

    # Collect annotated field types (including `C | None`) on every user class.
    cls_fields: dict[str, dict[str, str]] = {}
    for st in tree.body:
        if not isinstance(st, ast.ClassDef) or st.name not in known_classes:
            continue
        fmap: dict[str, str] = {}
        for mem in st.body:
            if isinstance(mem, ast.AnnAssign) and isinstance(mem.target, ast.Name):
                _opt, cname = _unwrap_opt_name(mem.annotation)
                if cname in known_classes:
                    fmap[mem.target.id] = cname
            elif isinstance(mem, ast.FunctionDef) and mem.name == "__init__" and mem.args.args:
                s_nm = mem.args.args[0].arg
                for nd in ast.walk(mem):
                    if (
                        isinstance(nd, ast.AnnAssign)
                        and isinstance(nd.target, ast.Attribute)
                        and isinstance(nd.target.value, ast.Name)
                        and nd.target.value.id == s_nm
                    ):
                        _opt, cname = _unwrap_opt_name(nd.annotation)
                        if cname in known_classes:
                            fmap[nd.target.attr] = cname
        cls_fields[st.name] = fmap

    targets: dict[str, ast.FunctionDef] = {}
    for st in tree.body:
        if not isinstance(st, ast.ClassDef) or st.name not in known_classes:
            continue
        init_fn = next(
            (m for m in st.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
            None,
        )
        if init_fn is None or len(init_fn.args.args) < 2:
            continue
        if any(
            (lambda r: r[0] and r[1] == "Any")(_unwrap_opt_name(a.annotation))
            for a in init_fn.args.args[1:]
        ):
            targets[st.name] = init_fn
    if not targets:
        return

    call_sites: dict[str, list[tuple[ast.Call, dict[str, str], dict[str, str], str]]] = {
        nm: [] for nm in targets
    }
    bad_targets: set[str] = set()
    for st in tree.body:
        if isinstance(st, ast.ClassDef):
            fmap_s = cls_fields.get(st.name, {})
            for mem in st.body:
                if not isinstance(mem, ast.FunctionDef):
                    continue
                s_nm = mem.args.args[0].arg if mem.args.args else ""
                lenv: dict[str, str] = {}
                for pa in (*mem.args.posonlyargs, *mem.args.args, *mem.args.kwonlyargs):
                    _o, cn = _unwrap_opt_name(pa.annotation)
                    if cn in known_classes:
                        lenv[pa.arg] = cn
                for nd in ast.walk(mem):
                    if isinstance(nd, ast.AnnAssign) and isinstance(nd.target, ast.Name):
                        _o, cn = _unwrap_opt_name(nd.annotation)
                        if cn in known_classes:
                            lenv[nd.target.id] = cn
                for nd in ast.walk(mem):
                    if (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Name)
                        and nd.func.id in targets
                    ):
                        if any(isinstance(a, ast.Starred) for a in nd.args) or any(
                            kw.arg is None for kw in nd.keywords
                        ):
                            bad_targets.add(nd.func.id)
                        else:
                            call_sites[nd.func.id].append((nd, lenv, fmap_s, s_nm))
        else:
            for nd in ast.walk(st):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Name)
                    and nd.func.id in targets
                ):
                    bad_targets.add(nd.func.id)

    for cls_nm, init_fn in targets.items():
        if cls_nm in bad_targets or not call_sites[cls_nm]:
            continue
        sites = call_sites[cls_nm]
        for p_idx, pa in enumerate(init_fn.args.args[1:]):
            is_opt_a, nm_a = _unwrap_opt_name(pa.annotation)
            if not (is_opt_a and nm_a == "Any"):
                continue
            pname = pa.arg
            cands: set[str] = set()
            ok = True
            for call_nd, lenv, fmap_s, s_nm in sites:
                arg_expr: ast.expr | None = None
                kw_hit = next((kw for kw in call_nd.keywords if kw.arg == pname), None)
                if kw_hit is not None:
                    arg_expr = kw_hit.value
                elif p_idx < len(call_nd.args):
                    arg_expr = call_nd.args[p_idx]
                else:
                    continue
                if isinstance(arg_expr, ast.Constant) and arg_expr.value is None:
                    continue
                if isinstance(arg_expr, ast.Name) and arg_expr.id in lenv:
                    cands.add(lenv[arg_expr.id])
                elif (
                    isinstance(arg_expr, ast.Attribute)
                    and isinstance(arg_expr.value, ast.Name)
                    and arg_expr.value.id == s_nm
                    and arg_expr.attr in fmap_s
                ):
                    cands.add(fmap_s[arg_expr.attr])
                else:
                    ok = False
                    break
            if ok and len(cands) == 1:
                only_cls = next(iter(cands))
                pa.annotation = ast.BinOp(
                    left=ast.Name(id=only_cls, ctx=ast.Load()),
                    op=ast.BitOr(),
                    right=ast.Constant(value=None),
                )
                ast.fix_missing_locations(init_fn)


def _split_path_coerce_params(tree: ast.Module) -> None:
    """Split `p = Path(p)` on union/Any params into a typed `_p_path: mod_pathlib__Path` local."""

    def _rw_fn(fn: ast.FunctionDef) -> None:
        param_names = {a.arg for a in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs)}
        for idx, st in enumerate(list(fn.body)):
            if not (
                isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Name)
                and st.targets[0].id in param_names
                and isinstance(st.value, ast.Call)
                and isinstance(st.value.func, ast.Name)
                and st.value.func.id in ("Path", "mod_pathlib__Path")
                and len(st.value.args) == 1
                and not st.value.keywords
                and isinstance(st.value.args[0], ast.Name)
                and st.value.args[0].id == st.targets[0].id
            ):
                continue
            p_nm = st.targets[0].id
            path_cls = st.value.func.id
            later = fn.body[idx + 1 :]
            if any(
                isinstance(nd, ast.Name) and nd.id == p_nm and isinstance(nd.ctx, ast.Store)
                for s2 in later
                for nd in ast.walk(s2)
            ):
                continue
            new_nm = f"_{p_nm}_path"
            decl = ast.AnnAssign(
                target=ast.Name(id=new_nm, ctx=ast.Store()),
                annotation=ast.Name(id=path_cls, ctx=ast.Load()),
                value=ast.Call(
                    func=ast.Name(id=path_cls, ctx=ast.Load()),
                    args=[ast.Constant(value="")],
                    keywords=[],
                ),
                simple=1,
            )
            branch = ast.If(
                test=ast.Call(
                    func=ast.Name(id="isinstance", ctx=ast.Load()),
                    args=[
                        ast.Name(id=p_nm, ctx=ast.Load()),
                        ast.Name(id=path_cls, ctx=ast.Load()),
                    ],
                    keywords=[],
                ),
                body=[
                    ast.Assign(
                        targets=[ast.Name(id=new_nm, ctx=ast.Store())],
                        value=ast.Name(id=p_nm, ctx=ast.Load()),
                    )
                ],
                orelse=[
                    ast.Assign(
                        targets=[ast.Name(id=new_nm, ctx=ast.Store())],
                        value=ast.Call(
                            func=ast.Name(id=path_cls, ctx=ast.Load()),
                            args=[
                                ast.Call(
                                    func=ast.Name(id="str", ctx=ast.Load()),
                                    args=[ast.Name(id=p_nm, ctx=ast.Load())],
                                    keywords=[],
                                )
                            ],
                            keywords=[],
                        ),
                    )
                ],
            )
            ast.copy_location(decl, st)
            ast.copy_location(branch, st)
            ast.fix_missing_locations(decl)
            ast.fix_missing_locations(branch)

            class _RenLater(ast.NodeTransformer):
                def __init__(self, old_n: str, new_n: str) -> None:
                    self._old = old_n
                    self._new = new_n

                def visit_Name(self, node: ast.Name) -> ast.AST:
                    if isinstance(node.ctx, ast.Load) and node.id == self._old:
                        return ast.copy_location(ast.Name(id=self._new, ctx=ast.Load()), node)
                    return node

            ren = _RenLater(p_nm, new_nm)
            fn.body[idx : idx + 1] = [decl, branch]
            for j in range(idx + 2, len(fn.body)):
                fn.body[j] = ren.visit(fn.body[j])
            break

    for st in tree.body:
        if isinstance(st, ast.FunctionDef):
            _rw_fn(st)
        elif isinstance(st, ast.ClassDef):
            for mem in st.body:
                if isinstance(mem, ast.FunctionDef):
                    _rw_fn(mem)


def _widen_empty_bare_tuple_lists(tree: ast.Module) -> None:
    """Widen `x: list[tuple] = []` (and tuple lists extended by them/mixed arity) to `list[Any]`."""

    def _is_list_bare_tuple(ann: ast.expr) -> bool:
        return (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and ann.value.id in ("list", "List")
            and isinstance(ann.slice, ast.Name)
            and ann.slice.id in ("tuple", "Tuple")
        )

    def _rw_fn_body(stmts: list[ast.stmt]) -> list[ast.stmt]:
        widened: set[str] = set()
        tuple_arities: dict[str, set[int]] = {}
        extend_edges: list[tuple[str, str]] = []

        def _collect(block: list[ast.stmt]) -> None:
            for s in block:
                if isinstance(s, (ast.FunctionDef, ast.ClassDef)):
                    continue
                if (
                    isinstance(s, ast.AnnAssign)
                    and isinstance(s.target, ast.Name)
                    and isinstance(s.value, ast.List)
                    and not s.value.elts
                    and _is_list_bare_tuple(s.annotation)
                ):
                    widened.add(s.target.id)
                elif (
                    isinstance(s, ast.Assign)
                    and len(s.targets) == 1
                    and isinstance(s.targets[0], ast.Name)
                    and isinstance(s.value, ast.List)
                    and s.value.elts
                    and all(isinstance(e, ast.Tuple) for e in s.value.elts)
                ):
                    ar_s = tuple_arities.setdefault(s.targets[0].id, set())
                    for e in s.value.elts:
                        assert isinstance(e, ast.Tuple)
                        ar_s.add(len(e.elts))
                for nd in ast.walk(s):
                    if (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Attribute)
                        and isinstance(nd.func.value, ast.Name)
                        and len(nd.args) == 1
                        and not nd.keywords
                    ):
                        if nd.func.attr == "extend" and isinstance(nd.args[0], ast.Name):
                            extend_edges.append((nd.func.value.id, nd.args[0].id))
                        elif nd.func.attr == "append" and isinstance(nd.args[0], ast.Tuple):
                            tuple_arities.setdefault(nd.func.value.id, set()).add(
                                len(nd.args[0].elts)
                            )
                for attr in ("body", "orelse", "finalbody"):
                    sub = getattr(s, attr, None)
                    if isinstance(sub, list):
                        _collect(sub)
                if isinstance(s, ast.Try):
                    for h in s.handlers:
                        _collect(h.body)

        _collect(stmts)
        for v_nm, ars in tuple_arities.items():
            if len(ars) > 1:
                widened.add(v_nm)
        changed = True
        while changed:
            changed = False
            for dst_nm, src_nm in extend_edges:
                if src_nm in widened and dst_nm not in widened:
                    widened.add(dst_nm)
                    changed = True

        if not widened:
            return stmts

        def _make_list_any() -> ast.Subscript:
            return ast.Subscript(
                value=ast.Name(id="list", ctx=ast.Load()),
                slice=ast.Name(id="Any", ctx=ast.Load()),
                ctx=ast.Load(),
            )

        def _apply(block: list[ast.stmt]) -> list[ast.stmt]:
            out: list[ast.stmt] = []
            for s in block:
                if (
                    isinstance(s, ast.AnnAssign)
                    and isinstance(s.target, ast.Name)
                    and s.target.id in widened
                    and isinstance(s.value, ast.List)
                ):
                    s.annotation = _make_list_any()
                    ast.fix_missing_locations(s)
                elif (
                    isinstance(s, ast.Assign)
                    and len(s.targets) == 1
                    and isinstance(s.targets[0], ast.Name)
                    and s.targets[0].id in widened
                    and isinstance(s.value, ast.List)
                ):
                    ann_s = ast.AnnAssign(
                        target=s.targets[0],
                        annotation=_make_list_any(),
                        value=s.value,
                        simple=1,
                    )
                    ast.copy_location(ann_s, s)
                    ast.fix_missing_locations(ann_s)
                    out.append(ann_s)
                    continue
                elif isinstance(s, ast.FunctionDef):
                    s.body = _rw_fn_body(s.body)
                elif isinstance(s, ast.ClassDef):
                    for m in s.body:
                        if isinstance(m, ast.FunctionDef):
                            m.body = _rw_fn_body(m.body)
                elif isinstance(s, (ast.If, ast.While, ast.For)):
                    s.body = _apply(s.body)
                    s.orelse = _apply(s.orelse)
                elif isinstance(s, ast.With):
                    s.body = _apply(s.body)
                elif isinstance(s, ast.Try):
                    s.body = _apply(s.body)
                    for h in s.handlers:
                        h.body = _apply(h.body)
                    s.orelse = _apply(s.orelse)
                    s.finalbody = _apply(s.finalbody)
                out.append(s)
            return out

        return _apply(stmts)

    for st in tree.body:
        if isinstance(st, ast.FunctionDef):
            st.body = _rw_fn_body(st.body)
        elif isinstance(st, ast.ClassDef):
            for mem in st.body:
                if isinstance(mem, ast.FunctionDef):
                    mem.body = _rw_fn_body(mem.body)


def _drop_bare_container_annotations(tree: ast.Module) -> None:
    """Drop bare `tuple`/`dict`/`set`/`list` annotations so static inference fills them."""

    def _rw_list(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        for st in stmts:
            if (
                isinstance(st, ast.AnnAssign)
                and st.value is not None
                and _contains_bare_container(st.annotation)
            ):
                assign = ast.copy_location(
                    ast.Assign(targets=[st.target], value=st.value), st
                )
                out.append(assign)
                continue
            if isinstance(st, ast.FunctionDef):
                for arg in (*st.args.posonlyargs, *st.args.args, *st.args.kwonlyargs):
                    if _contains_bare_container(arg.annotation):
                        arg.annotation = None
                if _contains_bare_container(st.returns):
                    st.returns = None
                st.body = _rw_list(st.body)
            elif isinstance(st, ast.ClassDef):
                st.body = _rw_list(st.body)
            elif isinstance(st, (ast.If, ast.While, ast.For)):
                st.body = _rw_list(st.body)
                st.orelse = _rw_list(st.orelse)
            elif isinstance(st, ast.With):
                st.body = _rw_list(st.body)
            elif isinstance(st, ast.Try):
                st.body = _rw_list(st.body)
                for h in st.handlers:
                    h.body = _rw_list(h.body)
                st.orelse = _rw_list(st.orelse)
                st.finalbody = _rw_list(st.finalbody)
            out.append(st)
        return out

    tree.body = _rw_list(tree.body)


def _drop_local_bare_ann_assigns(tree: ast.Module) -> None:
    """Drop local forward-declaration annotations `x: T` when `x` is assigned in the function."""

    def _collect_assigned(stmts: list[ast.stmt]) -> set[str]:
        names: set[str] = set()
        for st in stmts:
            for nd in ast.walk(st):
                if isinstance(nd, ast.FunctionDef) and nd is not st:
                    continue
                if isinstance(nd, ast.Assign):
                    for t in nd.targets:
                        if isinstance(t, ast.Name):
                            names.add(t.id)
        return names

    def _filter(stmts: list[ast.stmt], assigned: set[str]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        for st in stmts:
            if (
                isinstance(st, ast.AnnAssign)
                and st.value is None
                and isinstance(st.target, ast.Name)
                and st.target.id in assigned
            ):
                continue
            if isinstance(st, ast.FunctionDef):
                st.body = _filter(st.body, _collect_assigned(st.body))
            out.append(st)
        return out

    for nd in ast.walk(tree):
        if isinstance(nd, ast.FunctionDef):
            nd.body = _filter(nd.body, _collect_assigned(nd.body))


def _prune_always_none_guards(tree: ast.Module) -> None:
    """Prune dead branches guarded by fields provably always `None`."""
    always_none_fields: set[str] = set()
    assigned_attrs: set[str] = set()
    for nd in ast.walk(tree):
        if isinstance(nd, ast.Assign):
            val_is_none = isinstance(nd.value, ast.Constant) and nd.value.value is None
            for tgt in nd.targets:
                if isinstance(tgt, ast.Attribute) and not val_is_none:
                    assigned_attrs.add(tgt.attr)
        elif isinstance(nd, ast.AnnAssign) and isinstance(nd.target, ast.Attribute):
            val_is_none = nd.value is None or (
                isinstance(nd.value, ast.Constant) and nd.value.value is None
            )
            if not val_is_none:
                assigned_attrs.add(nd.target.attr)
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef) or _is_stdlib_mod_sym(cls.name):
            continue
        is_dc = any(
            (isinstance(d, ast.Name) and d.id == "dataclass")
            or (isinstance(d, ast.Attribute) and d.attr == "dataclass")
            for d in cls.decorator_list
        )
        if is_dc:
            for st in cls.body:
                if (
                    isinstance(st, ast.AnnAssign)
                    and isinstance(st.target, ast.Name)
                    and isinstance(st.annotation, ast.Name)
                    and st.annotation.id == "Any"
                    and isinstance(st.value, ast.Constant)
                    and st.value.value is None
                    and st.target.id not in assigned_attrs
                ):
                    fnm = st.target.id
                    used_in_ctor = any(
                        isinstance(c, ast.Call)
                        and isinstance(c.func, ast.Name)
                        and c.func.id == cls.name
                        and any(kw.arg == fnm for kw in c.keywords)
                        for c in ast.walk(tree)
                    )
                    if not used_in_ctor:
                        always_none_fields.add(fnm)
        init_fn = next(
            (m for m in cls.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
            None,
        )
        if init_fn is not None:
            for st in init_fn.body:
                if (
                    isinstance(st, ast.AnnAssign)
                    and isinstance(st.target, ast.Attribute)
                    and isinstance(st.target.value, ast.Name)
                    and st.target.value.id == "self"
                    and isinstance(st.value, ast.Constant)
                    and st.value.value is None
                    and st.target.attr not in assigned_attrs
                ):
                    always_none_fields.add(st.target.attr)
    if not always_none_fields:
        return

    def _is_falsy_none_guard(test: ast.expr) -> bool:
        if isinstance(test, ast.Attribute) and test.attr in always_none_fields:
            return True
        if isinstance(test, ast.BoolOp) and isinstance(test.op, ast.And) and test.values:
            first = test.values[0]
            return isinstance(first, ast.Attribute) and first.attr in always_none_fields
        return False

    def _is_truthy_not_none_guard(test: ast.expr) -> bool:
        return (
            isinstance(test, ast.UnaryOp)
            and isinstance(test.op, ast.Not)
            and isinstance(test.operand, ast.Attribute)
            and test.operand.attr in always_none_fields
        )

    def _prune(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        for st in stmts:
            if isinstance(st, ast.If) and _is_falsy_none_guard(st.test):
                out.extend(_prune(st.orelse))
                continue
            if isinstance(st, ast.If) and _is_truthy_not_none_guard(st.test):
                pb = _prune(st.body)
                out.extend(pb)
                if pb and isinstance(pb[-1], (ast.Return, ast.Raise)):
                    break
                continue
            for fld in ("body", "orelse", "finalbody"):
                sub = getattr(st, fld, None)
                if isinstance(sub, list) and sub:
                    setattr(st, fld, _prune(sub))
            if isinstance(st, ast.Try):
                for h in st.handlers:
                    h.body = _prune(h.body)
            if isinstance(st, ast.With) and st.body:
                st.body = _prune(st.body)
            out.append(st)
        return out

    tree.body = _prune(tree.body)


def _rewrite_none_surface_fields(tree: ast.Module) -> None:
    """Replace `self.<x>: pygame.Surface = None` with a 1x1 dummy Surface when assigned later."""
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef) or _is_stdlib_mod_sym(cls.name):
            continue
        init_fn = next(
            (m for m in cls.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
            None,
        )
        if init_fn is None:
            continue
        for b in init_fn.body:
            if not (
                isinstance(b, ast.AnnAssign)
                and isinstance(b.target, ast.Attribute)
                and isinstance(b.target.value, ast.Name)
                and b.target.value.id == "self"
                and isinstance(b.value, ast.Constant)
                and b.value.value is None
            ):
                continue
            ann = b.annotation
            is_pygame_surf = (
                isinstance(ann, ast.Attribute)
                and isinstance(ann.value, ast.Name)
                and ann.value.id == "pygame"
                and ann.attr == "Surface"
            )
            is_mod_surf = isinstance(ann, ast.Name) and ann.id == "mod_pygame___core__Surface"
            if not (is_pygame_surf or is_mod_surf):
                continue
            attr_nm = b.target.attr
            # Verify another assignment sets `self.<attr_nm>` to a non-None expression.
            has_real_assign = any(
                isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Attribute)
                and isinstance(nd.targets[0].value, ast.Name)
                and nd.targets[0].value.id == "self"
                and nd.targets[0].attr == attr_nm
                and not (isinstance(nd.value, ast.Constant) and nd.value.value is None)
                for nd in ast.walk(cls)
            )
            if has_real_assign:
                ctor_func: ast.expr = (
                    ast.Name(id="mod_pygame___core__Surface", ctx=ast.Load())
                    if is_mod_surf
                    else ast.Attribute(
                        value=ast.Name(id="pygame", ctx=ast.Load()),
                        attr="Surface",
                        ctx=ast.Load(),
                    )
                )
                dummy = ast.Call(
                    func=ctor_func,
                    args=[
                        ast.Tuple(
                            elts=[ast.Constant(1), ast.Constant(1)],
                            ctx=ast.Load(),
                        )
                    ],
                    keywords=[],
                )
                ast.copy_location(dummy, b.value)
                ast.fix_missing_locations(dummy)
                b.value = dummy


def _annotate_none_reassigned_calls(tree: ast.Module) -> None:
    """Annotate locals initialized from `mixer.get_init()` when later reset to `None`."""
    need_opt = False
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        none_vars = {
            nd.targets[0].id
            for nd in ast.walk(fn)
            if isinstance(nd, ast.Assign)
            and len(nd.targets) == 1
            and isinstance(nd.targets[0], ast.Name)
            and isinstance(nd.value, ast.Constant)
            and nd.value.value is None
        }
        if not none_vars:
            continue

        def _rw_opt_init(stmts: list[ast.stmt], nvars: set[str]) -> list[ast.stmt]:
            nonlocal need_opt
            out: list[ast.stmt] = []
            seen: set[str] = set()
            for st in stmts:
                if (
                    isinstance(st, ast.Assign)
                    and len(st.targets) == 1
                    and isinstance(st.targets[0], ast.Name)
                    and st.targets[0].id in nvars
                    and st.targets[0].id not in seen
                    and isinstance(st.value, ast.Call)
                    and (
                        (
                            isinstance(st.value.func, ast.Name)
                            and st.value.func.id == "mod_pygame__mixer__get_init"
                        )
                        or (
                            isinstance(st.value.func, ast.Attribute)
                            and st.value.func.attr == "get_init"
                        )
                    )
                ):
                    nm = st.targets[0].id
                    seen.add(nm)
                    need_opt = True
                    ann = ast.Subscript(
                        value=ast.Name("Optional", ast.Load()),
                        slice=ast.Subscript(
                            value=ast.Name("tuple", ast.Load()),
                            slice=ast.Tuple(
                                elts=[
                                    ast.Name("int", ast.Load()),
                                    ast.Name("int", ast.Load()),
                                    ast.Name("int", ast.Load()),
                                ],
                                ctx=ast.Load(),
                            ),
                            ctx=ast.Load(),
                        ),
                        ctx=ast.Load(),
                    )
                    ast_ann = ast.AnnAssign(
                        target=st.targets[0], annotation=ann, value=st.value, simple=1
                    )
                    ast.copy_location(ast_ann, st)
                    ast.fix_missing_locations(ast_ann)
                    out.append(ast_ann)
                    continue
                if isinstance(st, (ast.If, ast.While, ast.For)):
                    st.body = _rw_opt_init(st.body, nvars)
                    st.orelse = _rw_opt_init(st.orelse, nvars)
                elif isinstance(st, ast.With):
                    st.body = _rw_opt_init(st.body, nvars)
                elif isinstance(st, ast.Try):
                    st.body = _rw_opt_init(st.body, nvars)
                    for h in st.handlers:
                        h.body = _rw_opt_init(h.body, nvars)
                    st.orelse = _rw_opt_init(st.orelse, nvars)
                    st.finalbody = _rw_opt_init(st.finalbody, nvars)
                out.append(st)
            return out

        fn.body = _rw_opt_init(fn.body, none_vars)

    if need_opt and not any(
        isinstance(st, ast.ImportFrom)
        and st.module == "typing"
        and any(a.name == "Optional" for a in st.names)
        for st in tree.body
    ):
        ins_i = 0
        while ins_i < len(tree.body):
            cur_s = tree.body[ins_i]
            if isinstance(cur_s, ast.Expr) or (
                isinstance(cur_s, ast.ImportFrom) and cur_s.module == "__future__"
            ):
                ins_i += 1
            else:
                break
        tree.body.insert(
            ins_i,
            ast.ImportFrom(
                module="typing",
                names=[ast.alias(name="Optional", asname=None)],
                level=0,
            ),
        )


def _annotate_empty_set_listcomps(tree: ast.Module) -> None:
    """Annotate `xs = [set() for ...]` from `xs[i].add(val)` uses in the same function."""
    def _infer_elem_name(fn: ast.FunctionDef) -> dict[str, str]:
        env: dict[str, str] = {}
        for arg in fn.args.args:
            if isinstance(arg.annotation, ast.Name) and arg.annotation.id in (
                "int",
                "str",
                "float",
                "bool",
            ):
                env[arg.arg] = arg.annotation.id
        for _ in range(3):
            for nd in ast.walk(fn):
                if (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Name)
                ):
                    nm = nd.targets[0].id
                    val = nd.value
                    if (
                        isinstance(val, ast.Call)
                        and isinstance(val.func, ast.Name)
                        and val.func.id == "list"
                        and len(val.args) == 1
                        and isinstance(val.args[0], ast.Call)
                        and isinstance(val.args[0].func, ast.Name)
                        and val.args[0].func.id == "range"
                    ):
                        env[nm] = "list[int]"
                    elif (
                        isinstance(val, ast.ListComp)
                        and len(val.generators) == 1
                        and isinstance(val.generators[0].target, ast.Name)
                        and isinstance(val.elt, ast.Name)
                        and val.elt.id == val.generators[0].target.id
                    ):
                        g_it = val.generators[0].iter
                        if (
                            isinstance(g_it, ast.Call)
                            and isinstance(g_it.func, ast.Name)
                            and g_it.func.id == "range"
                        ):
                            env[nm] = "list[int]"
                        elif (
                            isinstance(g_it, ast.Name)
                            and env.get(g_it.id, "").startswith("list[")
                        ):
                            env[nm] = env[g_it.id]
                    elif isinstance(val, ast.Constant):
                        if isinstance(val.value, bool):
                            env[nm] = "bool"
                        elif isinstance(val.value, int):
                            env[nm] = "int"
                        elif isinstance(val.value, str):
                            env[nm] = "str"
                elif isinstance(nd, ast.For) and isinstance(nd.target, ast.Name):
                    if isinstance(nd.iter, ast.Call) and isinstance(nd.iter.func, ast.Name):
                        if nd.iter.func.id == "range":
                            env[nd.target.id] = "int"
                    elif isinstance(nd.iter, ast.Name):
                        it_ty = env.get(nd.iter.id, "")
                        if it_ty.startswith("list[") and it_ty.endswith("]"):
                            env[nd.target.id] = it_ty[5:-1]
        return env

    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        env = _infer_elem_name(fn)
        new_body: list[ast.stmt] = []
        for st in fn.body:
            if (
                isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Name)
                and isinstance(st.value, ast.ListComp)
                and isinstance(st.value.elt, ast.Call)
                and isinstance(st.value.elt.func, ast.Name)
                and st.value.elt.func.id == "set"
                and not st.value.elt.args
                and not st.value.elt.keywords
            ):
                var_nm = st.targets[0].id
                added_tys: set[str] = set()
                for nd in ast.walk(fn):
                    if (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Attribute)
                        and nd.func.attr == "add"
                        and isinstance(nd.func.value, ast.Subscript)
                        and isinstance(nd.func.value.value, ast.Name)
                        and nd.func.value.value.id == var_nm
                        and len(nd.args) == 1
                    ):
                        a0 = nd.args[0]
                        if isinstance(a0, ast.Name) and a0.id in env:
                            t = env[a0.id]
                            if t in ("int", "str", "bool"):
                                added_tys.add(t)
                        elif isinstance(a0, ast.Constant):
                            if isinstance(a0.value, bool):
                                added_tys.add("bool")
                            elif isinstance(a0.value, int):
                                added_tys.add("int")
                            elif isinstance(a0.value, str):
                                added_tys.add("str")
                if len(added_tys) == 1:
                    ety = next(iter(added_tys))
                    ann = ast.Subscript(
                        value=ast.Name("list", ast.Load()),
                        slice=ast.Subscript(
                            value=ast.Name("set", ast.Load()),
                            slice=ast.Name(ety, ast.Load()),
                            ctx=ast.Load(),
                        ),
                        ctx=ast.Load(),
                    )
                    ast_ann = ast.AnnAssign(
                        target=st.targets[0],
                        annotation=ann,
                        value=st.value,
                        simple=1,
                    )
                    ast.copy_location(ast_ann, st)
                    ast.fix_missing_locations(ast_ann)
                    new_body.append(ast_ann)
                    continue
            new_body.append(st)
        fn.body = new_body


def _lower_large_const_tuple_tables(tree: ast.Module) -> None:
    """Lower unannotated module-level homogeneous const tuples (>64 elts) to `list` (O(1) get)."""
    for st in tree.body:
        if not (
            isinstance(st, ast.Assign)
            and len(st.targets) == 1
            and isinstance(st.targets[0], ast.Name)
            and isinstance(st.value, ast.Tuple)
            and len(st.value.elts) > 64
        ):
            continue
        t_name = st.targets[0].id
        elts = st.value.elts
        first_v = elts[0].value if isinstance(elts[0], ast.Constant) else None
        if not isinstance(first_v, (int, float, str, bytes)):
            continue
        first_tp = type(first_v)
        if not all(
            isinstance(e, ast.Constant) and type(e.value) is first_tp for e in elts
        ):
            continue
        # Bail if reassigned or unpacked as a fixed tuple anywhere.
        reassigned = False
        for nd in ast.walk(tree):
            if nd is st or nd is st.targets[0]:
                continue
            if isinstance(nd, ast.Name) and nd.id == t_name and isinstance(nd.ctx, ast.Store):
                reassigned = True
                break
            if (
                isinstance(nd, ast.Assign)
                and isinstance(nd.value, ast.Name)
                and nd.value.id == t_name
                and any(isinstance(t, ast.Tuple) for t in nd.targets)
            ):
                reassigned = True
                break
        if reassigned:
            continue
        lst = ast.List(elts=elts, ctx=ast.Load())
        ast.copy_location(lst, st.value)
        st.value = lst


def _lower_var_tuple_to_list(tree: ast.Module) -> None:
    """Lower remaining `--compat` variable-length `tuple[T, ...]` annotations to `list[T]`."""
    def _is_non_key_var_tuple(node: ast.AST) -> bool:
        return _is_var_tuple(node) and not _is_var_tuple_int(node)

    def _rw_ann(node: ast.expr) -> tuple[ast.expr, bool]:
        """Rewrite `tuple[T, ...]` (non-key) -> `list[T]`, recursing into non-key containers."""
        if _is_var_tuple(node):
            assert isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Tuple)
            elem, _ = _rw_ann(node.slice.elts[0])
            rep = ast.Subscript(
                value=ast.Name("list", ast.Load()),
                slice=elem,
                ctx=ast.Load(),
            )
            return ast.copy_location(rep, node), True
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
            head = node.value.id
            if head in ("dict", "Dict", "set", "Set", "frozenset"):
                if (
                    head in ("dict", "Dict")
                    and isinstance(node.slice, ast.Tuple)
                    and len(node.slice.elts) == 2
                ):
                    new_v, chg_v = _rw_ann(node.slice.elts[1])
                    if chg_v:
                        node.slice.elts[1] = new_v
                        return node, True
                return node, False
            if isinstance(node.slice, ast.Tuple):
                chg = False
                new_elts: list[ast.expr] = []
                for e in node.slice.elts:
                    ne, ce = _rw_ann(e)
                    new_elts.append(ne)
                    chg = chg or ce
                if chg:
                    node.slice.elts = new_elts
                return node, chg
            new_s, chg_s = _rw_ann(node.slice)
            if chg_s:
                node.slice = new_s
            return node, chg_s
        return node, False

    def _to_list_expr(expr: ast.expr) -> ast.expr:
        if isinstance(expr, ast.Tuple):
            lst = ast.List(elts=expr.elts, ctx=ast.Load())
            return ast.copy_location(lst, expr)
        if (
            isinstance(expr, ast.Call)
            and isinstance(expr.func, ast.Name)
            and expr.func.id == "tuple"
            and len(expr.args) == 1
            and not expr.keywords
        ):
            if isinstance(expr.args[0], ast.GeneratorExp):
                ge = expr.args[0]
                return ast.copy_location(ast.ListComp(elt=ge.elt, generators=ge.generators), expr)
            expr.func.id = "list"
            return expr
        return expr

    rewritten_ret_anns: dict[int, ast.expr] = {}
    rewritten_params: dict[str, set[tuple[int, str, bool]]] = {}
    rewritten_dc_fields: dict[str, set[str]] = {}
    need_field_import = False

    def _to_shape_expr(expr: ast.expr, ann: ast.expr) -> ast.expr:
        if isinstance(ann, ast.Subscript) and isinstance(ann.value, ast.Name):
            if ann.value.id == "list":
                return _to_list_expr(expr)
            if (
                ann.value.id in ("tuple", "Tuple")
                and isinstance(ann.slice, ast.Tuple)
                and isinstance(expr, ast.Tuple)
                and len(expr.elts) == len(ann.slice.elts)
            ):
                expr.elts = [
                    _to_shape_expr(e, a)
                    for e, a in zip(expr.elts, ann.slice.elts, strict=True)
                ]
        return expr

    def _list_expr_with_genexp(expr: ast.expr) -> ast.expr:
        return _to_list_expr(expr)

    for st in tree.body:
        if isinstance(st, ast.ClassDef) and not st.name.startswith("mod_"):
            is_dc = any(
                (isinstance(d, ast.Name) and d.id == "dataclass")
                or (
                    isinstance(d, ast.Call)
                    and isinstance(d.func, ast.Name)
                    and d.func.id == "dataclass"
                )
                for d in st.decorator_list
            )
            dc_pos = 0
            for b in st.body:
                if is_dc and isinstance(b, ast.AnnAssign) and isinstance(b.target, ast.Name):
                    is_vt = _is_var_tuple(b.annotation)
                    new_ann, chg = _rw_ann(b.annotation)
                    if chg:
                        b.annotation = new_ann
                        if is_vt:
                            rewritten_dc_fields.setdefault(st.name, set()).add(b.target.id)
                            rewritten_params.setdefault(st.name, set()).add(
                                (dc_pos, b.target.id, False)
                            )
                            if (
                                isinstance(b.value, ast.Tuple)
                                and not b.value.elts
                            ):
                                need_field_import = True
                                fcall = ast.Call(
                                    func=ast.Name("field", ast.Load()),
                                    args=[],
                                    keywords=[
                                        ast.keyword(
                                            arg="default_factory",
                                            value=ast.Name("list", ast.Load()),
                                        )
                                    ],
                                )
                                ast.copy_location(fcall, b.value)
                                ast.fix_missing_locations(fcall)
                                b.value = fcall
                            elif b.value is not None:
                                b.value = _to_list_expr(b.value)
                    dc_pos += 1
                elif isinstance(b, ast.FunctionDef):
                    is_static = any(
                        isinstance(d, ast.Name) and d.id == "staticmethod"
                        for d in b.decorator_list
                    )
                    is_cm = any(
                        isinstance(d, ast.Name) and d.id == "classmethod"
                        for d in b.decorator_list
                    )
                    is_inst = not is_static and not is_cm
                    for pi, arg in enumerate(b.args.args):
                        if arg.annotation is None:
                            continue
                        is_vt_p = _is_var_tuple(arg.annotation)
                        na, chg = _rw_ann(arg.annotation)
                        if chg:
                            arg.annotation = na
                            if is_vt_p:
                                off = 1 if (is_inst or is_cm) else 0
                                rewritten_params.setdefault(b.name, set()).add(
                                    (pi - off, arg.arg, is_inst or is_cm)
                                )
                    if b.returns is not None:
                        nr, chg_r = _rw_ann(b.returns)
                        if chg_r:
                            b.returns = nr
                            rewritten_ret_anns[id(b)] = nr
                    for nd in ast.walk(b):
                        if isinstance(nd, ast.AnnAssign) and nd.annotation is not None:
                            is_vt_l = _is_var_tuple(nd.annotation)
                            nl, chg_l = _rw_ann(nd.annotation)
                            if chg_l:
                                nd.annotation = nl
                                if is_vt_l and nd.value is not None:
                                    nd.value = _to_list_expr(nd.value)
        elif isinstance(st, ast.FunctionDef):
            for pi, arg in enumerate(st.args.args):
                if arg.annotation is None:
                    continue
                is_vt_p = _is_var_tuple(arg.annotation)
                na, chg = _rw_ann(arg.annotation)
                if chg:
                    arg.annotation = na
                    if is_vt_p:
                        rewritten_params.setdefault(st.name, set()).add((pi, arg.arg, False))
            if st.returns is not None:
                nr, chg_r = _rw_ann(st.returns)
                if chg_r:
                    st.returns = nr
                    rewritten_ret_anns[id(st)] = nr
            for nd in ast.walk(st):
                if isinstance(nd, ast.AnnAssign) and nd.annotation is not None:
                    is_vt_l = _is_var_tuple(nd.annotation)
                    nl, chg_l = _rw_ann(nd.annotation)
                    if chg_l:
                        nd.annotation = nl
                        if is_vt_l and nd.value is not None:
                            nd.value = _to_list_expr(nd.value)

    if not rewritten_ret_anns and not rewritten_params and not rewritten_dc_fields:
        return

    # Wrap returned tuple/tuple(...) expressions (including nested tuple[..., list[T], ...]).
    for nd in ast.walk(tree):
        if isinstance(nd, ast.FunctionDef) and id(nd) in rewritten_ret_anns:
            r_ann = rewritten_ret_anns[id(nd)]
            # Find local names assigned `tuple(...)` and returned in a `list[...]` slot.
            list_slot_names: set[str] = set()
            for sub in ast.walk(nd):
                if isinstance(sub, ast.Return) and sub.value is not None:
                    sub.value = _to_shape_expr(sub.value, r_ann)
                    if (
                        isinstance(r_ann, ast.Subscript)
                        and isinstance(r_ann.value, ast.Name)
                        and r_ann.value.id in ("tuple", "Tuple")
                        and isinstance(r_ann.slice, ast.Tuple)
                        and isinstance(sub.value, ast.Tuple)
                        and len(sub.value.elts) == len(r_ann.slice.elts)
                    ):
                        for re_e, ra_e in zip(sub.value.elts, r_ann.slice.elts, strict=True):
                            if (
                                isinstance(ra_e, ast.Subscript)
                                and isinstance(ra_e.value, ast.Name)
                                and ra_e.value.id == "list"
                                and isinstance(re_e, ast.Name)
                            ):
                                list_slot_names.add(re_e.id)
            if list_slot_names:
                for sub in ast.walk(nd):
                    if (
                        isinstance(sub, ast.Assign)
                        and len(sub.targets) == 1
                        and isinstance(sub.targets[0], ast.Name)
                        and sub.targets[0].id in list_slot_names
                    ):
                        sub.value = _list_expr_with_genexp(sub.value)

    # Convert tuple literals/tuple(...) at call sites matching rewritten params or dataclass fields.
    if rewritten_params:
        for call in ast.walk(tree):
            if not isinstance(call, ast.Call):
                continue
            fn_nm: str | None = None
            is_attr = False
            if isinstance(call.func, ast.Attribute):
                fn_nm = call.func.attr
                is_attr = True
            elif isinstance(call.func, ast.Name):
                fn_nm = call.func.id
            if fn_nm is None or fn_nm not in rewritten_params:
                continue
            for pos, kw_nm, is_method in rewritten_params[fn_nm]:
                if is_method != is_attr:
                    continue
                if 0 <= pos < len(call.args):
                    call.args[pos] = _to_list_expr(call.args[pos])
                for kw in call.keywords:
                    if kw.arg == kw_nm:
                        kw.value = _to_list_expr(kw.value)

    if need_field_import:
        has_dc_imp = False
        for st in tree.body:
            if isinstance(st, ast.ImportFrom) and st.module == "dataclasses":
                has_dc_imp = True
                if not any(a.name == "field" for a in st.names):
                    st.names.append(ast.alias(name="field", asname=None))
                break
        if not has_dc_imp:
            ins_i = 0
            while ins_i < len(tree.body):
                cur_dc = tree.body[ins_i]
                if isinstance(cur_dc, ast.Expr) or (
                    isinstance(cur_dc, ast.ImportFrom) and cur_dc.module == "__future__"
                ):
                    ins_i += 1
                else:
                    break
            tree.body.insert(
                ins_i,
                ast.ImportFrom(
                    module="dataclasses",
                    names=[ast.alias(name="field", asname=None)],
                    level=0,
                ),
            )


def _widen_implicit_optional_params(tree: ast.Module) -> None:
    """Widen PEP 484 implicit-Optional params `x: T = None` to `x: T | None = None`."""
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        pos_args = fn.args.args
        defs = fn.args.defaults
        if not defs:
            continue
        start = len(pos_args) - len(defs)
        for d_idx, d_val in enumerate(defs):
            if not (isinstance(d_val, ast.Constant) and d_val.value is None):
                continue
            arg = pos_args[start + d_idx]
            ann = arg.annotation
            if ann is None:
                continue
            if isinstance(ann, ast.Constant) and ann.value is None:
                continue
            if isinstance(ann, ast.Name) and ann.id in ("Any", "None"):
                continue
            if isinstance(ann, ast.BinOp) and isinstance(ann.op, ast.BitOr):
                continue
            if (
                isinstance(ann, ast.Subscript)
                and isinstance(ann.value, ast.Name)
                and ann.value.id in ("Optional", "Union")
            ):
                continue
            if (
                isinstance(ann, ast.Subscript)
                and isinstance(ann.value, ast.Attribute)
                and ann.value.attr in ("Optional", "Union")
            ):
                continue
            wrapped = ast.BinOp(
                left=copy.deepcopy(ann),
                op=ast.BitOr(),
                right=ast.Constant(None),
            )
            ast.copy_location(wrapped, ann)
            arg.annotation = wrapped


def _rewrite_frozenset_defaults(tree: ast.Module) -> None:
    """Rewrite immutable `param: FrozenSet[T] = frozenset()` defaults to `Optional[...] = None`."""
    need_opt = False
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        pos_args = fn.args.args
        defs = fn.args.defaults
        if not defs:
            continue
        start = len(pos_args) - len(defs)
        for d_idx, d_val in enumerate(defs):
            if not (
                isinstance(d_val, ast.Call)
                and isinstance(d_val.func, ast.Name)
                and d_val.func.id == "frozenset"
                and not d_val.args
                and not d_val.keywords
            ):
                continue
            arg = pos_args[start + d_idx]
            if arg.annotation is None or not (
                isinstance(arg.annotation, ast.Subscript)
                and isinstance(arg.annotation.value, ast.Name)
                and arg.annotation.value.id in ("frozenset", "FrozenSet")
            ):
                continue
            orig_ann = copy.deepcopy(arg.annotation)
            arg.annotation = ast.Subscript(
                value=ast.Name("Optional", ast.Load()),
                slice=copy.deepcopy(orig_ann),
                ctx=ast.Load(),
            )
            defs[d_idx] = ast.copy_location(ast.Constant(value=None), d_val)
            need_opt = True
            guard = ast.If(
                test=ast.Compare(
                    left=ast.Name(arg.arg, ast.Load()),
                    ops=[ast.Is()],
                    comparators=[ast.Constant(value=None)],
                ),
                body=[
                    ast.Assign(
                        targets=[ast.Name(arg.arg, ast.Store())],
                        value=ast.Call(
                            func=ast.Name("frozenset", ast.Load()),
                            args=[],
                            keywords=[],
                        ),
                    )
                ],
                orelse=[],
            )
            # Insert right after docstring (if present).
            ins_at = (
                1
                if fn.body
                and isinstance(fn.body[0], ast.Expr)
                and isinstance(fn.body[0].value, ast.Constant)
                and isinstance(fn.body[0].value.value, str)
                else 0
            )
            ast.fix_missing_locations(guard)
            fn.body.insert(ins_at, guard)

    if need_opt and not any(
        isinstance(st, ast.ImportFrom)
        and st.module == "typing"
        and any(a.name == "Optional" for a in st.names)
        for st in tree.body
    ):
        ins_i = 0
        while ins_i < len(tree.body):
            cur_fs = tree.body[ins_i]
            if isinstance(cur_fs, ast.Expr) or (
                isinstance(cur_fs, ast.ImportFrom) and cur_fs.module == "__future__"
            ):
                ins_i += 1
            else:
                break
        tree.body.insert(
            ins_i,
            ast.ImportFrom(
                module="typing",
                names=[ast.alias(name="Optional", asname=None)],
                level=0,
            ),
        )


def _rewrite_bytearray_accum(tree: ast.Module) -> None:
    """Lower `buf = bytearray()` to `b''` (for `+=`) or `list[int]` (for `.extend`/`.append`)."""
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        ba_vars: list[ast.Assign] = []
        for nd in ast.walk(fn):
            if (
                isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Name)
                and isinstance(nd.value, ast.Call)
                and isinstance(nd.value.func, ast.Name)
                and nd.value.func.id == "bytearray"
                and not nd.value.args
                and not nd.value.keywords
            ):
                ba_vars.append(nd)
        for asg in ba_vars:
            assert isinstance(asg.targets[0], ast.Name)
            vnm = asg.targets[0].id
            has_attr = False
            attr_ok = True
            has_aug = False
            for nd in ast.walk(fn):
                if (
                    isinstance(nd, ast.Attribute)
                    and isinstance(nd.value, ast.Name)
                    and nd.value.id == vnm
                ):
                    has_attr = True
                    if nd.attr not in ("extend", "append"):
                        attr_ok = False
                        break
                if (
                    isinstance(nd, ast.Subscript)
                    and isinstance(nd.value, ast.Name)
                    and nd.value.id == vnm
                    and isinstance(nd.ctx, ast.Store)
                ):
                    attr_ok = False
                    break
                if (
                    isinstance(nd, ast.AugAssign)
                    and isinstance(nd.target, ast.Name)
                    and nd.target.id == vnm
                ):
                    has_aug = True
                    if not isinstance(nd.op, ast.Add):
                        attr_ok = False
                        break
            if not attr_ok:
                continue
            if not has_attr:
                lit = ast.Constant(value=b"")
                ast.copy_location(lit, asg.value)
                asg.value = lit
                continue
            if has_aug:
                continue

            ba_idx = 0

            def _rw_ba(
                stmts: list[ast.stmt],
                target_nm: str = vnm,
                orig_asg: ast.Assign = asg,
            ) -> list[ast.stmt]:
                nonlocal ba_idx
                out: list[ast.stmt] = []
                for s in stmts:
                    if s is orig_asg:
                        ann = ast.AnnAssign(
                            target=ast.Name(id=target_nm, ctx=ast.Store()),
                            annotation=ast.Subscript(
                                value=ast.Name(id="list", ctx=ast.Load()),
                                slice=ast.Name(id="int", ctx=ast.Load()),
                                ctx=ast.Load(),
                            ),
                            value=ast.List(elts=[], ctx=ast.Load()),
                            simple=1,
                        )
                        ast.copy_location(ann, s)
                        ast.fix_missing_locations(ann)
                        out.append(ann)
                        continue
                    if (
                        isinstance(s, ast.Expr)
                        and isinstance(s.value, ast.Call)
                        and len(s.value.args) == 1
                        and not s.value.keywords
                        and isinstance(s.value.func, ast.Attribute)
                        and s.value.func.attr == "extend"
                        and isinstance(s.value.func.value, ast.Name)
                        and s.value.func.value.id == target_nm
                    ):
                        ba_idx += 1
                        bv = f"_ba_b{ba_idx}"
                        loop = ast.For(
                            target=ast.Name(id=bv, ctx=ast.Store()),
                            iter=s.value.args[0],
                            body=[
                                ast.Expr(
                                    value=ast.Call(
                                        func=ast.Attribute(
                                            value=ast.Name(id=target_nm, ctx=ast.Load()),
                                            attr="append",
                                            ctx=ast.Load(),
                                        ),
                                        args=[ast.Name(id=bv, ctx=ast.Load())],
                                        keywords=[],
                                    )
                                )
                            ],
                            orelse=[],
                        )
                        ast.copy_location(loop, s)
                        ast.fix_missing_locations(loop)
                        out.append(loop)
                        continue
                    if isinstance(s, (ast.If, ast.For, ast.While)):
                        s.body = _rw_ba(s.body, target_nm, orig_asg)
                        s.orelse = _rw_ba(s.orelse, target_nm, orig_asg)
                    elif isinstance(s, ast.With):
                        s.body = _rw_ba(s.body, target_nm, orig_asg)
                    elif isinstance(s, ast.Try):
                        s.body = _rw_ba(s.body, target_nm, orig_asg)
                        for h in s.handlers:
                            h.body = _rw_ba(h.body, target_nm, orig_asg)
                        s.orelse = _rw_ba(s.orelse, target_nm, orig_asg)
                        s.finalbody = _rw_ba(s.finalbody, target_nm, orig_asg)
                    out.append(s)
                return out

            fn.body = _rw_ba(fn.body)


def _rewrite_board_signature_tuple_keys(tree: ast.Module) -> None:
    """Rewrite `def f(board, p) -> Tuple: return (p, tuple(tuple(r) for r in board))` to `str`."""
    sig_fns: set[str] = set()
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        if not (isinstance(fn.returns, ast.Name) and fn.returns.id in ("Tuple", "tuple")):
            continue
        rets = [st for st in fn.body if isinstance(st, ast.Return)]
        if len(rets) != 1 or not isinstance(rets[0].value, ast.Tuple):
            continue
        tup = rets[0].value
        if len(tup.elts) != 2:
            continue
        head_e, mat_e = tup.elts
        if not (
            isinstance(head_e, ast.Name)
            and isinstance(mat_e, ast.Call)
            and isinstance(mat_e.func, ast.Name)
            and mat_e.func.id == "tuple"
            and len(mat_e.args) == 1
            and isinstance(mat_e.args[0], ast.GeneratorExp)
            and len(mat_e.args[0].generators) == 1
            and isinstance(mat_e.args[0].elt, ast.Call)
            and isinstance(mat_e.args[0].elt.func, ast.Name)
            and mat_e.args[0].elt.func.id == "tuple"
            and len(mat_e.args[0].elt.args) == 1
        ):
            continue
        gen = mat_e.args[0].generators[0]
        row_var = gen.target
        board_expr = gen.iter
        if not isinstance(row_var, ast.Name):
            continue
        # Emit canonical lossless string key: f"{head}:" + ";".join(",".join(str(c) for c in r) ...)
        inner_lc = ast.ListComp(
            elt=ast.Call(
                func=ast.Name("str", ast.Load()),
                args=[ast.Name("_bs_c", ast.Load())],
                keywords=[],
            ),
            generators=[
                ast.comprehension(
                    target=ast.Name("_bs_c", ast.Store()),
                    iter=ast.Name(row_var.id, ast.Load()),
                    ifs=[],
                    is_async=0,
                )
            ],
        )
        outer_lc = ast.ListComp(
            elt=ast.Call(
                func=ast.Attribute(ast.Constant(","), "join", ast.Load()),
                args=[inner_lc],
                keywords=[],
            ),
            generators=[
                ast.comprehension(
                    target=ast.Name(row_var.id, ast.Store()),
                    iter=copy.deepcopy(board_expr),
                    ifs=[],
                    is_async=0,
                )
            ],
        )
        new_val = ast.BinOp(
            left=ast.JoinedStr(
                values=[
                    ast.FormattedValue(value=copy.deepcopy(head_e), conversion=-1),
                    ast.Constant(":"),
                ]
            ),
            op=ast.Add(),
            right=ast.Call(
                func=ast.Attribute(ast.Constant(";"), "join", ast.Load()),
                args=[outer_lc],
                keywords=[],
            ),
        )
        ast.copy_location(new_val, tup)
        ast.fix_missing_locations(new_val)
        rets[0].value = new_val
        fn.returns = ast.Name("str", ast.Load())
        sig_fns.add(fn.name)

    if not sig_fns:
        return
    # Rewrite `Dict[Tuple, V]` / `dict[tuple, V]` annotations to `dict[str, V]`.
    for nd in ast.walk(tree):
        if (
            isinstance(nd, ast.Subscript)
            and isinstance(nd.value, ast.Name)
            and nd.value.id in ("dict", "Dict")
            and isinstance(nd.slice, ast.Tuple)
            and len(nd.slice.elts) == 2
            and isinstance(nd.slice.elts[0], ast.Name)
            and nd.slice.elts[0].id in ("tuple", "Tuple")
        ):
            nd.slice.elts[0] = ast.Name("str", ast.Load())


def _rewrite_mixed_int_str_tuple_lists(tree: ast.Module) -> None:
    """Normalize constant tuple-list tables mixing `int` and `str` in one slot to `str`."""
    tables: dict[str, tuple[int, int]] = {}  # var_name -> (tuple_arity, mixed_slot)
    for st in tree.body:
        if not (
            isinstance(st, ast.Assign)
            and len(st.targets) == 1
            and isinstance(st.targets[0], ast.Name)
            and isinstance(st.value, ast.List)
            and len(st.value.elts) >= 2
        ):
            continue
        if not all(isinstance(e, ast.Tuple) and len(e.elts) >= 2 for e in st.value.elts):
            continue
        tuples = [e for e in st.value.elts if isinstance(e, ast.Tuple)]
        arity = len(tuples[0].elts)
        if not all(len(t.elts) == arity for t in tuples):
            continue
        mixed_slots: list[int] = []
        for si in range(arity):
            kinds: set[str] = set()
            all_lit = True
            for t in tuples:
                el = t.elts[si]
                if isinstance(el, ast.Constant) and isinstance(el.value, str):
                    kinds.add("str")
                elif (
                    isinstance(el, ast.Constant)
                    and type(el.value) is int
                ):
                    kinds.add("int")
                else:
                    all_lit = False
                    break
            if all_lit and kinds == {"int", "str"}:
                mixed_slots.append(si)
        if len(mixed_slots) != 1:
            continue
        slot = mixed_slots[0]
        # Verify the slot is only compared to strings or tested with `isinstance(x, int)`.
        for t in tuples:
            el = t.elts[slot]
            if isinstance(el, ast.Constant) and type(el.value) is int:
                t.elts[slot] = ast.copy_location(ast.Constant(str(el.value)), el)
        tables[st.targets[0].id] = (arity, slot)

    if not tables:
        return

    # Find class attributes holding the table (e.g. `self.sectors = WHEEL_SECTORS`)
    # and paired `(label, value)` attrs (`self.active_sector = (label, value)`).
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        # Only rewrite `isinstance(x, int)` -> `x.isdigit()` and `x if x.isdigit() else ...`
        # inside methods that index `self.active_sector[1]` or assign `("...", int_lit)`.
        has_active_sec = any(
            isinstance(nd, ast.Assign)
            and len(nd.targets) == 1
            and isinstance(nd.targets[0], ast.Attribute)
            and nd.targets[0].attr == "active_sector"
            and isinstance(nd.value, ast.Tuple)
            and len(nd.value.elts) == 2
            and isinstance(nd.value.elts[1], ast.Constant)
            and type(nd.value.elts[1].value) is int
            for nd in ast.walk(cls)
        )
        if not has_active_sec:
            continue
        for nd in ast.walk(cls):
            if (
                isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Attribute)
                and nd.targets[0].attr == "active_sector"
                and isinstance(nd.value, ast.Tuple)
                and len(nd.value.elts) == 2
                and isinstance(nd.value.elts[1], ast.Constant)
                and type(nd.value.elts[1].value) is int
            ):
                nd.value.elts[1] = ast.copy_location(
                    ast.Constant(str(nd.value.elts[1].value)), nd.value.elts[1]
                )
            elif (
                isinstance(nd, ast.IfExp)
                and isinstance(nd.test, ast.Attribute)
                and nd.test.attr == "active_sector"
                and isinstance(nd.body, ast.Subscript)
                and isinstance(nd.body.slice, ast.Constant)
                and nd.body.slice.value == 1
                and isinstance(nd.orelse, ast.Constant)
                and type(nd.orelse.value) is int
            ):
                nd.orelse = ast.copy_location(ast.Constant(str(nd.orelse.value)), nd.orelse)
            elif (
                isinstance(nd, ast.IfExp)
                and isinstance(nd.test, ast.Call)
                and isinstance(nd.test.func, ast.Name)
                and nd.test.func.id == "isinstance"
                and len(nd.test.args) == 2
                and isinstance(nd.test.args[1], ast.Name)
                and nd.test.args[1].id == "int"
                and isinstance(nd.body, ast.Name)
                and isinstance(nd.test.args[0], ast.Name)
                and nd.body.id == nd.test.args[0].id
            ):
                vname = nd.body.id
                nd.test = ast.Call(
                    func=ast.Attribute(ast.Name(vname, ast.Load()), "isdigit", ast.Load()),
                    args=[],
                    keywords=[],
                )
                nd.body = ast.Call(
                    func=ast.Name("int", ast.Load()),
                    args=[ast.Name(vname, ast.Load())],
                    keywords=[],
                )
                ast.fix_missing_locations(nd)


def _inline_fn_or_fallback_aliases(tree: ast.Module) -> None:
    """Inline `fn = defined_fn or fallback_fn` aliases (e.g. `getattr(pygame.image, 'tobytes')`)."""
    top_fns = {st.name for st in tree.body if isinstance(st, ast.FunctionDef)}
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        aliases: dict[str, str] = {}
        for nd in ast.walk(fn):
            if (
                isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Name)
                and isinstance(nd.value, ast.BoolOp)
                and isinstance(nd.value.op, ast.Or)
                and len(nd.value.values) >= 2
                and isinstance(nd.value.values[0], ast.Name)
                and nd.value.values[0].id in top_fns
            ):
                aliases[nd.targets[0].id] = nd.value.values[0].id
        if not aliases:
            continue

        def _drop_and_inline(stmts: list[ast.stmt], amap: dict[str, str]) -> list[ast.stmt]:
            out: list[ast.stmt] = []
            for st in stmts:
                if (
                    isinstance(st, ast.Assign)
                    and len(st.targets) == 1
                    and isinstance(st.targets[0], ast.Name)
                    and st.targets[0].id in amap
                    and isinstance(st.value, ast.BoolOp)
                    and isinstance(st.value.op, ast.Or)
                ):
                    continue
                if isinstance(st, (ast.If, ast.While, ast.For)):
                    st.body = _drop_and_inline(st.body, amap)
                    st.orelse = _drop_and_inline(st.orelse, amap)
                elif isinstance(st, ast.With):
                    st.body = _drop_and_inline(st.body, amap)
                elif isinstance(st, ast.Try):
                    st.body = _drop_and_inline(st.body, amap)
                    for h in st.handlers:
                        h.body = _drop_and_inline(h.body, amap)
                    st.orelse = _drop_and_inline(st.orelse, amap)
                    st.finalbody = _drop_and_inline(st.finalbody, amap)
                out.append(st)
            return out

        fn.body = _drop_and_inline(fn.body, aliases)

        class _AliasSub(ast.NodeTransformer):
            def __init__(self, mp: dict[str, str]) -> None:
                self._mp = mp

            def visit_Call(self, node: ast.Call) -> ast.AST:
                node = self.generic_visit(node)  # type: ignore[assignment]
                if isinstance(node.func, ast.Name) and node.func.id in self._mp:
                    node.func.id = self._mp[node.func.id]
                return node

        _AliasSub(aliases).visit(fn)


def _lower_from_bytes_xor_to_bytes(tree: ast.Module) -> None:
    """Rewrite `x = int.from_bytes(a, E) ^ int.from_bytes(b, E); dst = x.to_bytes(n, E)`
    into a lossless byte-wise XOR `bytes([a[i] ^ b[i] for i in range(n)])`."""
    seq = [0]

    def _match_from_bytes(expr: ast.expr) -> tuple[ast.expr, str] | None:
        if (
            isinstance(expr, ast.Call)
            and not expr.keywords
            and len(expr.args) == 2
            and isinstance(expr.func, ast.Attribute)
            and expr.func.attr == "from_bytes"
            and isinstance(expr.func.value, ast.Name)
            and expr.func.value.id == "int"
            and isinstance(expr.args[1], ast.Constant)
            and expr.args[1].value in ("big", "little")
        ):
            return expr.args[0], str(expr.args[1].value)
        return None

    def _rw_list(stmts: list[ast.stmt], fn_node: ast.AST) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        i = 0
        n = len(stmts)
        while i < n:
            st0 = stmts[i]
            if i + 1 < n:
                st1 = stmts[i + 1]
                if (
                    isinstance(st0, ast.Assign)
                    and len(st0.targets) == 1
                    and isinstance(st0.targets[0], ast.Name)
                    and isinstance(st0.value, ast.BinOp)
                    and isinstance(st0.value.op, ast.BitXor)
                    and isinstance(st1, ast.Assign)
                    and len(st1.targets) == 1
                    and isinstance(st1.value, ast.Call)
                    and not st1.value.keywords
                    and len(st1.value.args) == 2
                    and isinstance(st1.value.func, ast.Attribute)
                    and st1.value.func.attr == "to_bytes"
                    and isinstance(st1.value.func.value, ast.Name)
                    and st1.value.func.value.id == st0.targets[0].id
                    and isinstance(st1.value.args[1], ast.Constant)
                    and st1.value.args[1].value in ("big", "little")
                ):
                    ma = _match_from_bytes(st0.value.left)
                    mb = _match_from_bytes(st0.value.right)
                    end1 = str(st1.value.args[1].value)
                    x_name = st0.targets[0].id
                    if ma is not None and mb is not None and ma[1] == mb[1] == end1:
                        target_use = st1.value.func.value
                        used_elsewhere = any(
                            isinstance(nd, ast.Name)
                            and isinstance(nd.ctx, ast.Load)
                            and nd.id == x_name
                            and nd is not target_use
                            for nd in ast.walk(fn_node)
                        )
                        if not used_elsewhere:
                            k = seq[0]
                            seq[0] += 1
                            na, nb, nn, ni = (
                                f"_fbx_a_{k}",
                                f"_fbx_b_{k}",
                                f"_fbx_n_{k}",
                                f"_fbx_i_{k}",
                            )
                            s_a = ast.copy_location(
                                ast.Assign(
                                    targets=[ast.Name(id=na, ctx=ast.Store())],
                                    value=ma[0],
                                ),
                                st0,
                            )
                            s_b = ast.copy_location(
                                ast.Assign(
                                    targets=[ast.Name(id=nb, ctx=ast.Store())],
                                    value=mb[0],
                                ),
                                st0,
                            )
                            s_n = ast.copy_location(
                                ast.Assign(
                                    targets=[ast.Name(id=nn, ctx=ast.Store())],
                                    value=st1.value.args[0],
                                ),
                                st1,
                            )
                            comp = ast.ListComp(
                                elt=ast.BinOp(
                                    left=ast.Subscript(
                                        value=ast.Name(id=na, ctx=ast.Load()),
                                        slice=ast.Name(id=ni, ctx=ast.Load()),
                                        ctx=ast.Load(),
                                    ),
                                    op=ast.BitXor(),
                                    right=ast.Subscript(
                                        value=ast.Name(id=nb, ctx=ast.Load()),
                                        slice=ast.Name(id=ni, ctx=ast.Load()),
                                        ctx=ast.Load(),
                                    ),
                                ),
                                generators=[
                                    ast.comprehension(
                                        target=ast.Name(id=ni, ctx=ast.Store()),
                                        iter=ast.Call(
                                            func=ast.Name(id="range", ctx=ast.Load()),
                                            args=[ast.Name(id=nn, ctx=ast.Load())],
                                            keywords=[],
                                        ),
                                        ifs=[],
                                        is_async=0,
                                    )
                                ],
                            )
                            s_dst = ast.copy_location(
                                ast.Assign(
                                    targets=st1.targets,
                                    value=ast.Call(
                                        func=ast.Name(id="bytes", ctx=ast.Load()),
                                        args=[comp],
                                        keywords=[],
                                    ),
                                ),
                                st1,
                            )
                            out.extend([s_a, s_b, s_n, s_dst])
                            i += 2
                            continue
            for attr in ("body", "orelse", "finalbody"):
                sub = getattr(st0, attr, None)
                if isinstance(sub, list) and sub and isinstance(sub[0], ast.stmt):
                    setattr(st0, attr, _rw_list(sub, fn_node))
            if isinstance(st0, ast.Try):
                for h in st0.handlers:
                    h.body = _rw_list(h.body, fn_node)
            out.append(st0)
            i += 1
        return out

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            node.body = _rw_list(node.body, node)
    ast.fix_missing_locations(tree)


def _inline_local_fn_aliases(tree: ast.Module) -> None:
    """Inline local call aliases like `exp = math.exp; int_ = int` used only as callees."""
    _BUILTINS = {
        "int",
        "float",
        "str",
        "bool",
        "abs",
        "min",
        "max",
        "len",
        "round",
        "ord",
        "chr",
    }
    top_fns = {st.name for st in tree.body if isinstance(st, ast.FunctionDef)}
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        aliases: dict[str, ast.expr] = {}
        assign_counts: dict[str, int] = {}
        for nd in ast.walk(fn):
            if isinstance(nd, ast.Assign):
                for t in nd.targets:
                    if isinstance(t, ast.Name):
                        assign_counts[t.id] = assign_counts.get(t.id, 0) + 1
            elif (
                (isinstance(nd, ast.AnnAssign) and isinstance(nd.target, ast.Name))
                or (isinstance(nd, ast.For) and isinstance(nd.target, ast.Name))
            ):
                assert isinstance(nd.target, ast.Name)
                assign_counts[nd.target.id] = assign_counts.get(nd.target.id, 0) + 1
        param_names = {a.arg for a in fn.args.args}
        for nd in ast.walk(fn):
            if (
                isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Name)
                and nd.targets[0].id not in param_names
                and assign_counts.get(nd.targets[0].id, 0) == 1
                and nd.targets[0].id != (nd.value.id if isinstance(nd.value, ast.Name) else "")
                and (
                    (
                        isinstance(nd.value, ast.Name)
                        and (nd.value.id in _BUILTINS or nd.value.id in top_fns)
                    )
                    or (
                        isinstance(nd.value, ast.Attribute)
                        and isinstance(nd.value.value, ast.Name)
                        and (
                            (nd.value.value.id == "int" and nd.value.attr == "from_bytes")
                            or (nd.value.value.id == "bytes" and nd.value.attr == "fromhex")
                            or (
                                nd.value.value.id == "self"
                                and not nd.value.attr.startswith("__")
                            )
                        )
                    )
                )
            ):
                aliases[nd.targets[0].id] = nd.value
        if not aliases:
            continue
        parents: dict[ast.AST, ast.AST] = {}
        for par in ast.walk(fn):
            for ch in ast.iter_child_nodes(par):
                parents[ch] = par
        valid: dict[str, ast.expr] = {}
        for aname, target_expr in aliases.items():
            ok = True
            for nd in ast.walk(fn):
                if isinstance(nd, ast.Name) and nd.id == aname and isinstance(nd.ctx, ast.Load):
                    par_a = parents.get(nd)
                    if not (isinstance(par_a, ast.Call) and par_a.func is nd):
                        ok = False
                        break
            if ok:
                valid[aname] = target_expr
        if not valid:
            continue

        def _drop(stmts: list[ast.stmt], vmap: dict[str, ast.expr]) -> list[ast.stmt]:
            out: list[ast.stmt] = []
            for st in stmts:
                if (
                    isinstance(st, ast.Assign)
                    and len(st.targets) == 1
                    and isinstance(st.targets[0], ast.Name)
                    and st.targets[0].id in vmap
                    and isinstance(st.value, (ast.Name, ast.Attribute))
                ):
                    continue
                if isinstance(st, (ast.If, ast.While, ast.For)):
                    st.body = _drop(st.body, vmap)
                    st.orelse = _drop(st.orelse, vmap)
                elif isinstance(st, ast.With):
                    st.body = _drop(st.body, vmap)
                elif isinstance(st, ast.Try):
                    st.body = _drop(st.body, vmap)
                    for h in st.handlers:
                        h.body = _drop(h.body, vmap)
                    st.orelse = _drop(st.orelse, vmap)
                    st.finalbody = _drop(st.finalbody, vmap)
                out.append(st)
            return out or [ast.Pass()]

        fn.body = _drop(fn.body, valid)

        class _LocalAliasSub(ast.NodeTransformer):
            def __init__(self, mp: dict[str, ast.expr]) -> None:
                self._mp = mp

            def visit_Call(self, node: ast.Call) -> ast.AST:
                node = self.generic_visit(node)  # type: ignore[assignment]
                if isinstance(node.func, ast.Name) and node.func.id in self._mp:
                    repl = copy.deepcopy(self._mp[node.func.id])
                    ast.copy_location(repl, node.func)
                    node.func = repl
                return node

        _LocalAliasSub(valid).visit(fn)


def _widen_optional_dict_values(tree: ast.Module) -> None:
    """Widen `self.<d>: Dict[K, V]` to `Optional[V]` when assigned `Optional[V]` method call."""

    def _unwrap_opt(ann: ast.expr | None) -> ast.expr | None:
        if (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and ann.value.id == "Optional"
        ):
            return ann.slice
        if isinstance(ann, ast.BinOp) and isinstance(ann.op, ast.BitOr):
            if isinstance(ann.right, ast.Constant) and ann.right.value is None:
                return ann.left
            if isinstance(ann.left, ast.Constant) and ann.left.value is None:
                return ann.right
        return None

    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef) or _is_stdlib_mod_sym(cls.name):
            continue
        opt_methods: dict[str, str] = {}
        decls: dict[str, ast.AnnAssign] = {}
        for mem in cls.body:
            if not isinstance(mem, ast.FunctionDef):
                continue
            unw_r = _unwrap_opt(mem.returns)
            if unw_r is not None:
                opt_methods[mem.name] = ast.dump(unw_r)
            if mem.name == "__init__":
                for b in mem.body:
                    if (
                        isinstance(b, ast.AnnAssign)
                        and isinstance(b.target, ast.Attribute)
                        and isinstance(b.target.value, ast.Name)
                        and b.target.value.id == "self"
                        and isinstance(b.annotation, ast.Subscript)
                        and isinstance(b.annotation.value, ast.Name)
                        and b.annotation.value.id in ("dict", "Dict")
                        and isinstance(b.annotation.slice, ast.Tuple)
                        and len(b.annotation.slice.elts) == 2
                        and _unwrap_opt(b.annotation.slice.elts[1]) is None
                    ):
                        decls[b.target.attr] = b
        if not opt_methods or not decls:
            continue
        widen: set[str] = set()
        for mem in cls.body:
            if not isinstance(mem, ast.FunctionDef):
                continue
            for nd in ast.walk(mem):
                if (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Subscript)
                    and isinstance(nd.targets[0].value, ast.Attribute)
                    and isinstance(nd.targets[0].value.value, ast.Name)
                    and nd.targets[0].value.value.id == "self"
                    and nd.targets[0].value.attr in decls
                    and isinstance(nd.value, ast.Call)
                    and isinstance(nd.value.func, ast.Attribute)
                    and isinstance(nd.value.func.value, ast.Name)
                    and nd.value.func.value.id == "self"
                    and nd.value.func.attr in opt_methods
                ):
                    dname = nd.targets[0].value.attr
                    ann = decls[dname].annotation
                    assert isinstance(ann, ast.Subscript) and isinstance(ann.slice, ast.Tuple)
                    if ast.dump(ann.slice.elts[1]) == opt_methods[nd.value.func.attr]:
                        widen.add(dname)
        for dname in widen:
            ann = decls[dname].annotation
            assert isinstance(ann, ast.Subscript) and isinstance(ann.slice, ast.Tuple)
            orig_v = ann.slice.elts[1]
            opt_v = ast.BinOp(left=orig_v, op=ast.BitOr(), right=ast.Constant(None))
            ast.copy_location(opt_v, orig_v)
            ann.slice.elts[1] = opt_v


def _hoist_mutable_cls_attrs(tree: ast.Module) -> None:
    """Hoist mutable class attrs written via `cls.<attr> = val` in classmethods to globals."""
    new_globals: list[ast.stmt] = []
    for cls in list(tree.body):
        if not isinstance(cls, ast.ClassDef) or _is_stdlib_mod_sym(cls.name):
            continue
        cls_attr_defs: dict[str, ast.Assign | ast.AnnAssign] = {}
        for mem in cls.body:
            if (
                isinstance(mem, ast.Assign)
                and len(mem.targets) == 1
                and isinstance(mem.targets[0], ast.Name)
            ):
                cls_attr_defs[mem.targets[0].id] = mem
            elif isinstance(mem, ast.AnnAssign) and isinstance(mem.target, ast.Name):
                cls_attr_defs[mem.target.id] = mem
        if not cls_attr_defs:
            continue
        written_cls_attrs: set[str] = set()
        cm_params: dict[int, str] = {}
        for mem in cls.body:
            if not isinstance(mem, ast.FunctionDef) or not mem.args.args:
                continue
            if mem.name == "__new__" or any(
                isinstance(d, ast.Name) and d.id == "classmethod" for d in mem.decorator_list
            ):
                cp = mem.args.args[0].arg
                cm_params[id(mem)] = cp
                for nd in ast.walk(mem):
                    if (
                        isinstance(nd, ast.Assign)
                        and any(
                            isinstance(t, ast.Attribute)
                            and isinstance(t.value, ast.Name)
                            and t.value.id == cp
                            and t.attr in cls_attr_defs
                            for t in nd.targets
                        )
                    ):
                        for t in nd.targets:
                            if (
                                isinstance(t, ast.Attribute)
                                and isinstance(t.value, ast.Name)
                                and t.value.id == cp
                                and t.attr in cls_attr_defs
                            ):
                                written_cls_attrs.add(t.attr)
                    elif (
                        isinstance(nd, ast.AugAssign)
                        and isinstance(nd.target, ast.Attribute)
                        and isinstance(nd.target.value, ast.Name)
                        and nd.target.value.id == cp
                        and nd.target.attr in cls_attr_defs
                    ):
                        written_cls_attrs.add(nd.target.attr)
                # Mutable container and Lock class attrs read via `cls.<attr>` must be shared state.
                for nd in ast.walk(mem):
                    if (
                        isinstance(nd, ast.Attribute)
                        and isinstance(nd.value, ast.Name)
                        and nd.value.id == cp
                        and nd.attr in cls_attr_defs
                    ):
                        dv = cls_attr_defs[nd.attr].value
                        if isinstance(dv, (ast.Dict, ast.List, ast.Set)) or (
                            isinstance(dv, ast.Call)
                            and (
                                (
                                    isinstance(dv.func, ast.Name)
                                    and dv.func.id
                                    in (
                                        "dict",
                                        "list",
                                        "set",
                                        "mod_threading__Lock",
                                        "mod_threading__RLock",
                                    )
                                )
                                or (
                                    isinstance(dv.func, ast.Attribute)
                                    and dv.func.attr in ("Lock", "RLock")
                                )
                            )
                        ):
                            written_cls_attrs.add(nd.attr)
        # Also detect direct `ClsName.<attr> = ...` / `ClsName.<attr> += ...` mutations.
        for nd in ast.walk(tree):
            if isinstance(nd, ast.AugAssign) and isinstance(nd.target, ast.Attribute):
                if (
                    isinstance(nd.target.value, ast.Name)
                    and nd.target.value.id == cls.name
                    and nd.target.attr in cls_attr_defs
                ):
                    written_cls_attrs.add(nd.target.attr)
            elif isinstance(nd, ast.Assign):
                for t in nd.targets:
                    if (
                        isinstance(t, ast.Attribute)
                        and isinstance(t.value, ast.Name)
                        and t.value.id == cls.name
                        and t.attr in cls_attr_defs
                    ):
                        written_cls_attrs.add(t.attr)
        if not written_cls_attrs:
            continue
        gmap: dict[str, str] = {}
        for aname in sorted(written_cls_attrs):
            def_st = cls_attr_defs[aname]
            if def_st.value is None:
                continue
            gname = f"_cls_{cls.name}_{aname}"
            gmap[aname] = gname
            cls.body.remove(def_st)
            if isinstance(def_st, ast.AnnAssign) and def_st.value is not None:
                g_st: ast.stmt = ast.AnnAssign(
                    target=ast.Name(gname, ast.Store()),
                    annotation=def_st.annotation,
                    value=def_st.value,
                    simple=1,
                )
            else:
                val_e = def_st.value
                assert val_e is not None
                if isinstance(val_e, ast.Constant) and val_e.value is None:
                    # Singleton `cls._instance = super(...).__new__(cls)` holds `Cls | None`.
                    is_self_inst = any(
                        isinstance(nd, ast.Assign)
                        and any(
                            isinstance(t, ast.Attribute) and t.attr == aname for t in nd.targets
                        )
                        and isinstance(nd.value, ast.Call)
                        and isinstance(nd.value.func, ast.Attribute)
                        and nd.value.func.attr == "__new__"
                        for nd in ast.walk(cls)
                    )
                    base_ty_name = cls.name if is_self_inst else "str"
                    g_st = ast.AnnAssign(
                        target=ast.Name(gname, ast.Store()),
                        annotation=ast.BinOp(
                            left=ast.Name(base_ty_name, ast.Load()),
                            op=ast.BitOr(),
                            right=ast.Constant(None),
                        ),
                        value=val_e,
                        simple=1,
                    )
                else:
                    g_st = ast.Assign(targets=[ast.Name(gname, ast.Store())], value=val_e)
            ast.copy_location(g_st, def_st)
            ast.fix_missing_locations(g_st)
            new_globals.append(g_st)
        if not gmap:
            continue

        for mem in cls.body:
            if not isinstance(mem, ast.FunctionDef):
                continue
            cp_opt = cm_params.get(id(mem))
            if cp_opt is None:
                continue
            used_g: set[str] = set()

            class _ClsAttrRw(ast.NodeTransformer):
                def __init__(self, c_p: str, mp: dict[str, str], ug: set[str]) -> None:
                    self._cp = c_p
                    self._mp = mp
                    self._ug = ug

                def visit_Attribute(self, node: ast.Attribute) -> ast.AST:
                    node = self.generic_visit(node)  # type: ignore[assignment]
                    if (
                        isinstance(node.value, ast.Name)
                        and node.value.id == self._cp
                        and node.attr in self._mp
                    ):
                        gn = self._mp[node.attr]
                        self._ug.add(gn)
                        return ast.copy_location(ast.Name(gn, node.ctx), node)
                    return node

            _ClsAttrRw(cp_opt, gmap, used_g).visit(mem)
            if used_g:
                mem.body.insert(0, ast.Global(names=sorted(used_g)))
                ast.fix_missing_locations(mem)

        # Rewrite `ClsName.<attr>` outside classmethods too, inserting `global` as needed.
        class _ExtClsRw(ast.NodeTransformer):
            def __init__(self, c_nm: str, mp: dict[str, str], ug: set[str]) -> None:
                self._cn = c_nm
                self._mp = mp
                self._ug = ug

            def visit_Attribute(self, node: ast.Attribute) -> ast.AST:
                node = self.generic_visit(node)  # type: ignore[assignment]
                if (
                    isinstance(node.value, ast.Name)
                    and node.value.id == self._cn
                    and node.attr in self._mp
                ):
                    gn = self._mp[node.attr]
                    self._ug.add(gn)
                    return ast.copy_location(ast.Name(gn, node.ctx), node)
                return node

        for top_st in tree.body:
            if isinstance(top_st, ast.FunctionDef):
                ug_f: set[str] = set()
                _ExtClsRw(cls.name, gmap, ug_f).visit(top_st)
                if ug_f and not isinstance(top_st.body[0], ast.Global):
                    top_st.body.insert(0, ast.Global(names=sorted(ug_f)))
                    ast.fix_missing_locations(top_st)
            elif isinstance(top_st, ast.ClassDef) and not _is_stdlib_mod_sym(top_st.name):
                for mem_e in top_st.body:
                    if isinstance(mem_e, ast.FunctionDef):
                        ug_m: set[str] = set()
                        _ExtClsRw(cls.name, gmap, ug_m).visit(mem_e)
                        if ug_m:
                            existing_g = next(
                                (s for s in mem_e.body if isinstance(s, ast.Global)), None
                            )
                            if existing_g is not None:
                                existing_g.names = sorted(set(existing_g.names) | ug_m)
                            else:
                                mem_e.body.insert(0, ast.Global(names=sorted(ug_m)))
                            ast.fix_missing_locations(mem_e)
            elif not isinstance(top_st, ast.ClassDef):
                _ExtClsRw(cls.name, gmap, set()).visit(top_st)

    if new_globals:
        ins_at = 0
        while ins_at < len(tree.body):
            cur = tree.body[ins_at]
            if isinstance(cur, (ast.Import, ast.ImportFrom)) or (
                isinstance(cur, ast.Expr) and isinstance(cur.value, ast.Constant)
            ):
                ins_at += 1
            else:
                break
        tree.body[ins_at:ins_at] = new_globals


def _hoist_optional_branch_locals(tree: ast.Module) -> None:
    """Hoist `v: Optional[tuple[int, int, int]] = None` when branches mix RGB and None."""
    need_opt = False

    def _is_none_or_ifexp_none(expr: ast.expr) -> bool:
        if isinstance(expr, ast.Constant) and expr.value is None:
            return True
        if isinstance(expr, ast.IfExp):
            return (
                isinstance(expr.body, ast.Constant) and expr.body.value is None
            ) or (
                isinstance(expr.orelse, ast.Constant) and expr.orelse.value is None
            )
        return False

    def _is_rgb_tuple(expr: ast.expr) -> bool:
        return (
            isinstance(expr, ast.Tuple)
            and len(expr.elts) == 3
            and all(isinstance(e, ast.Constant) and type(e.value) is int for e in expr.elts)
        )

    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        new_body: list[ast.stmt] = []
        for st in fn.body:
            if isinstance(st, ast.If) and st.orelse:
                # Check direct assigns in `if`/`elif`/`else` chain.
                branches: list[list[ast.stmt]] = [st.body]
                cur_else = st.orelse
                while len(cur_else) == 1 and isinstance(cur_else[0], ast.If):
                    branches.append(cur_else[0].body)
                    cur_else = cur_else[0].orelse
                if cur_else:
                    branches.append(cur_else)
                rgb_vars: set[str] = set()
                none_vars: set[str] = set()
                for br in branches:
                    for bst in br:
                        if (
                            isinstance(bst, ast.Assign)
                            and len(bst.targets) == 1
                            and isinstance(bst.targets[0], ast.Name)
                        ):
                            nm = bst.targets[0].id
                            if _is_rgb_tuple(bst.value):
                                rgb_vars.add(nm)
                            elif _is_none_or_ifexp_none(bst.value):
                                none_vars.add(nm)
                for nm in sorted(rgb_vars & none_vars):
                    if nm in {
                        a.arg for a in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs)
                    }:
                        continue
                    need_opt = True
                    hoist = ast.AnnAssign(
                        target=ast.Name(nm, ast.Store()),
                        annotation=ast.Subscript(
                            ast.Name("Optional", ast.Load()),
                            ast.Subscript(
                                ast.Name("tuple", ast.Load()),
                                ast.Tuple(
                                    [
                                        ast.Name("int", ast.Load()),
                                        ast.Name("int", ast.Load()),
                                        ast.Name("int", ast.Load()),
                                    ],
                                    ast.Load(),
                                ),
                                ast.Load(),
                            ),
                            ast.Load(),
                        ),
                        value=ast.Constant(None),
                        simple=1,
                    )
                    ast.copy_location(hoist, st)
                    ast.fix_missing_locations(hoist)
                    new_body.append(hoist)
            new_body.append(st)
        fn.body = new_body

    if need_opt and not any(
        isinstance(st, ast.ImportFrom)
        and st.module == "typing"
        and any(a.name == "Optional" for a in st.names)
        for st in tree.body
    ):
        ins_i = 0
        while ins_i < len(tree.body):
            cur_ho = tree.body[ins_i]
            if isinstance(cur_ho, ast.Expr) or (
                isinstance(cur_ho, ast.ImportFrom) and cur_ho.module == "__future__"
            ):
                ins_i += 1
            else:
                break
        tree.body.insert(
            ins_i,
            ast.ImportFrom(
                module="typing",
                names=[ast.alias(name="Optional", asname=None)],
                level=0,
            ),
        )


def _widen_point_lists_to_float(tree: ast.Module) -> None:
    """Widen `pts = [(x, y)]` to `list[tuple[float, float]]` when `.append()` mixes floats."""
    float_fns = {
        "cos",
        "sin",
        "tan",
        "atan2",
        "sqrt",
        "hypot",
        "mod_math__cos",
        "mod_math__sin",
        "mod_math__tan",
        "mod_math__atan2",
        "mod_math__sqrt",
        "mod_math__hypot",
    }

    def _looks_float(expr: ast.expr) -> bool:
        for nd in ast.walk(expr):
            if isinstance(nd, ast.Constant) and isinstance(nd.value, float):
                return True
            if isinstance(nd, ast.BinOp) and isinstance(nd.op, ast.Div):
                return True
            if isinstance(nd, ast.Call):
                if isinstance(nd.func, ast.Name) and nd.func.id in float_fns:
                    return True
                if isinstance(nd.func, ast.Attribute) and nd.func.attr in float_fns:
                    return True
        return False

    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        local_floats: set[str] = set()
        ch_lf = True
        while ch_lf:
            ch_lf = False
            for nd in ast.walk(fn):
                if (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Name)
                    and nd.targets[0].id not in local_floats
                    and not (
                        isinstance(nd.value, ast.Call)
                        and isinstance(nd.value.func, ast.Name)
                        and nd.value.func.id in ("int", "len", "str", "bool")
                    )
                    and (
                        _looks_float(nd.value)
                        or any(
                            isinstance(sub, ast.Name) and sub.id in local_floats
                            for sub in ast.walk(nd.value)
                        )
                    )
                ):
                    local_floats.add(nd.targets[0].id)
                    ch_lf = True

        def _is_fl(expr: ast.expr, lf: set[str] = local_floats) -> bool:
            return _looks_float(expr) or any(
                isinstance(sub, ast.Name) and sub.id in lf for sub in ast.walk(expr)
            )

        float_pt_vars: set[str] = set()
        for nd in ast.walk(fn):
            if (
                isinstance(nd, ast.Call)
                and isinstance(nd.func, ast.Attribute)
                and nd.func.attr == "append"
                and isinstance(nd.func.value, ast.Name)
                and len(nd.args) == 1
                and isinstance(nd.args[0], ast.Tuple)
                and len(nd.args[0].elts) == 2
                and (_is_fl(nd.args[0].elts[0]) or _is_fl(nd.args[0].elts[1]))
            ):
                float_pt_vars.add(nd.func.value.id)
        if not float_pt_vars:
            continue
        for nd in ast.walk(fn):
            if (
                isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Name)
                and nd.targets[0].id in float_pt_vars
                and isinstance(nd.value, ast.List)
                and nd.value.elts
                and all(isinstance(e, ast.Tuple) and len(e.elts) == 2 for e in nd.value.elts)
            ):
                for el in nd.value.elts:
                    assert isinstance(el, ast.Tuple)
                    el.elts = [
                        ast.Call(ast.Name("float", ast.Load()), [e], []) for e in el.elts
                    ]
                ast.fix_missing_locations(nd.value)
        # Also widen flat coordinate lists (e.g. `poly_coords = [int, int]`) extended from
        # float point lists (`for x, y in points: poly_coords.extend([x, y])`).
        float_scalar_vars: set[str] = set()
        for nd in ast.walk(fn):
            if (
                isinstance(nd, ast.For)
                and isinstance(nd.iter, ast.Name)
                and nd.iter.id in float_pt_vars
                and isinstance(nd.target, ast.Tuple)
            ):
                for elt in nd.target.elts:
                    if isinstance(elt, ast.Name):
                        float_scalar_vars.add(elt.id)
        flat_float_lists: set[str] = set()
        for nd in ast.walk(fn):
            if (
                isinstance(nd, ast.Call)
                and isinstance(nd.func, ast.Attribute)
                and nd.func.attr == "extend"
                and isinstance(nd.func.value, ast.Name)
                and len(nd.args) == 1
                and isinstance(nd.args[0], ast.List)
                and any(
                    _looks_float(e)
                    or (isinstance(e, ast.Name) and e.id in float_scalar_vars)
                    for e in nd.args[0].elts
                )
            ):
                flat_float_lists.add(nd.func.value.id)
        if flat_float_lists:
            for nd in ast.walk(fn):
                if (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Name)
                    and nd.targets[0].id in flat_float_lists
                    and isinstance(nd.value, ast.List)
                    and nd.value.elts
                    and all(not isinstance(e, ast.Tuple) for e in nd.value.elts)
                ):
                    nd.value.elts = [
                        ast.Call(ast.Name("float", ast.Load()), [e], [])
                        for e in nd.value.elts
                    ]
                    ast.fix_missing_locations(nd.value)


def _rewrite_starred_tuple_for_iters(tree: ast.Module) -> None:
    """Rewrite `for x in (a, b, *seq):` to `for x in ([a, b] + list(seq)):`."""
    for nd in ast.walk(tree):
        if (
            isinstance(nd, ast.For)
            and isinstance(nd.iter, (ast.Tuple, ast.List))
            and any(isinstance(e, ast.Starred) for e in nd.iter.elts)
        ):
            parts: list[ast.expr] = []
            cur_items: list[ast.expr] = []
            for e in nd.iter.elts:
                if isinstance(e, ast.Starred):
                    if cur_items:
                        parts.append(ast.List(elts=cur_items, ctx=ast.Load()))
                        cur_items = []
                    parts.append(
                        ast.Call(ast.Name("list", ast.Load()), [e.value], [])
                    )
                else:
                    cur_items.append(e)
            if cur_items:
                parts.append(ast.List(elts=cur_items, ctx=ast.Load()))
            acc = parts[0]
            for p in parts[1:]:
                acc = ast.BinOp(acc, ast.Add(), p)
            ast.copy_location(acc, nd.iter)
            ast.fix_missing_locations(acc)
            nd.iter = acc


def _hoist_walrus_exprs(tree: ast.Module) -> None:
    """Hoist `name := expr` inside simple statements into preceding `name = expr` assignments."""

    def _rw_list(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        for st in stmts:
            if isinstance(st, (ast.FunctionDef, ast.ClassDef)):
                st.body = _rw_list(st.body)
                out.append(st)
            elif isinstance(st, (ast.If, ast.For, ast.While)):
                st.body = _rw_list(st.body)
                st.orelse = _rw_list(st.orelse)
                out.append(st)
            elif isinstance(st, ast.With):
                st.body = _rw_list(st.body)
                out.append(st)
            elif isinstance(st, ast.Try):
                st.body = _rw_list(st.body)
                for h in st.handlers:
                    h.body = _rw_list(h.body)
                st.orelse = _rw_list(st.orelse)
                st.finalbody = _rw_list(st.finalbody)
                out.append(st)
            elif isinstance(st, (ast.Expr, ast.Assign, ast.AnnAssign, ast.Return)):
                hoisted: list[ast.stmt] = []

                class _WalrusRw(ast.NodeTransformer):
                    def __init__(self, acc: list[ast.stmt]) -> None:
                        self._acc = acc

                    def visit_Lambda(self, node: ast.Lambda) -> ast.AST:
                        # Keep walrus expressions inside lambda bodies so they lift with the lambda.
                        return node

                    def visit_NamedExpr(self, node: ast.NamedExpr) -> ast.AST:
                        val = self.visit(node.value)
                        asg = ast.Assign(
                            targets=[ast.Name(id=node.target.id, ctx=ast.Store())],
                            value=val,
                        )
                        ast.copy_location(asg, node)
                        ast.fix_missing_locations(asg)
                        self._acc.append(asg)
                        ref = ast.Name(id=node.target.id, ctx=ast.Load())
                        return ast.copy_location(ref, node)

                _WalrusRw(hoisted).visit(st)
                out.extend(hoisted)
                out.append(st)
            else:
                out.append(st)
        return out

    tree.body = _rw_list(tree.body)


def _widen_int_float_augassign_locals(tree: ast.Module) -> None:
    """Wrap initial `v = int_expr` in `float(...)` when `v += float_expr` appears later."""
    def _expr_has_float(expr: ast.expr) -> bool:
        return any(
            (isinstance(n, ast.Constant) and isinstance(n.value, float))
            or (isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div))
            for n in ast.walk(expr)
        )

    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        widened: set[str] = {
            nd.target.id
            for nd in ast.walk(fn)
            if isinstance(nd, ast.AugAssign)
            and isinstance(nd.target, ast.Name)
            and (
                isinstance(nd.op, ast.Div)
                or (
                    isinstance(nd.op, (ast.Add, ast.Sub, ast.Mult))
                    and _expr_has_float(nd.value)
                )
            )
        }
        if not widened:
            continue
        for nd in ast.walk(fn):
            if (
                isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Name)
                and nd.targets[0].id in widened
                and not _expr_has_float(nd.value)
                and not isinstance(nd.value, ast.Call)
            ):
                nd.value = ast.copy_location(
                    ast.Call(ast.Name("float", ast.Load()), [nd.value], []),
                    nd.value,
                )


def _widen_int_tuple_params_from_callers(tree: ast.Module) -> None:
    """Widen `Tuple[int, ...]` params to `tuple[float, ...]` when callers pass floats."""

    def _int_tuple_arity(ann: ast.expr | None) -> int | None:
        if (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and ann.value.id in ("tuple", "Tuple")
            and isinstance(ann.slice, ast.Tuple)
            and len(ann.slice.elts) >= 2
            and all(isinstance(e, ast.Name) and e.id == "int" for e in ann.slice.elts)
        ):
            return len(ann.slice.elts)
        return None

    def _expr_is_float(expr: ast.expr, float_vars: set[str]) -> bool:
        if isinstance(expr, ast.Constant) and isinstance(expr.value, float):
            return True
        if isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Div):
            return True
        if isinstance(expr, ast.UnaryOp) and isinstance(expr.op, (ast.UAdd, ast.USub)):
            return _expr_is_float(expr.operand, float_vars)
        if (
            isinstance(expr, ast.Call)
            and isinstance(expr.func, ast.Name)
            and expr.func.id == "float"
        ):
            return True
        if isinstance(expr, ast.Name) and expr.id in float_vars:
            return True
        if isinstance(expr, ast.BinOp) and isinstance(expr.op, (ast.Add, ast.Sub, ast.Mult)):
            return _expr_is_float(expr.left, float_vars) or _expr_is_float(expr.right, float_vars)
        return False

    def _tuple_arg_arity_if_float(
        expr: ast.expr,
        float_vars: set[str],
        tuple_defs: dict[str, ast.Tuple],
    ) -> int | None:
        tup = expr if isinstance(expr, ast.Tuple) else None
        if tup is None and isinstance(expr, ast.Name):
            tup = tuple_defs.get(expr.id)
        if tup is None or len(tup.elts) < 2:
            return None
        if any(_expr_is_float(e, float_vars) for e in tup.elts):
            return len(tup.elts)
        return None

    def _param_safe_for_float_tuple(fn: ast.FunctionDef, pname: str) -> bool:
        parents: dict[ast.AST, ast.AST] = {}
        for par in ast.walk(fn):
            for ch in ast.iter_child_nodes(par):
                parents[ch] = par
        found = False
        for nd in ast.walk(fn):
            if not (isinstance(nd, ast.Name) and nd.id == pname and isinstance(nd.ctx, ast.Load)):
                continue
            found = True
            par_n = parents.get(nd)
            if not (
                isinstance(par_n, ast.Subscript)
                and par_n.value is nd
                and isinstance(par_n.slice, ast.Constant)
                and isinstance(par_n.slice.value, int)
                and not isinstance(par_n.slice.value, bool)
            ):
                return False
            gpar = parents.get(par_n)
            if isinstance(gpar, ast.UnaryOp) and isinstance(gpar.op, (ast.USub, ast.UAdd)):
                gpar = parents.get(gpar)
            if isinstance(gpar, ast.BinOp) and isinstance(
                gpar.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)
            ):
                continue
            if (
                isinstance(gpar, ast.Call)
                and isinstance(gpar.func, ast.Name)
                and gpar.func.id == "float"
            ):
                continue
            return False
        return found

    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef) or _is_stdlib_mod_sym(cls.name):
            continue
        candidates: dict[str, tuple[ast.FunctionDef, list[tuple[int, ast.arg, int]]]] = {}
        for m in cls.body:
            if not isinstance(m, ast.FunctionDef) or not m.args.args:
                continue
            if m.args.args[0].arg != "self":
                continue
            params: list[tuple[int, ast.arg, int]] = []
            for p_idx, arg in enumerate(m.args.args[1:]):
                arity = _int_tuple_arity(arg.annotation)
                if arity is not None:
                    params.append((p_idx, arg, arity))
            if params:
                candidates[m.name] = (m, params)
        if not candidates:
            continue

        method_owners: dict[str, int] = {}
        for st in tree.body:
            if isinstance(st, ast.ClassDef) and not st.name.startswith("mod_"):
                for mem in st.body:
                    if isinstance(mem, ast.FunctionDef):
                        method_owners[mem.name] = method_owners.get(mem.name, 0) + 1
        to_widen: dict[tuple[str, str], tuple[ast.arg, int]] = {}
        caller_fns: list[tuple[ast.FunctionDef, bool]] = [
            (m, True) for m in cls.body if isinstance(m, ast.FunctionDef)
        ]
        for st in tree.body:
            if isinstance(st, ast.FunctionDef) and not st.name.startswith("mod_"):
                caller_fns.append((st, False))
            elif isinstance(st, ast.ClassDef) and st is not cls and not st.name.startswith("mod_"):
                for mem in st.body:
                    if isinstance(mem, ast.FunctionDef):
                        caller_fns.append((mem, False))
        for m, in_same_cls in caller_fns:
            float_vars: set[str] = set()
            tuple_defs: dict[str, ast.Tuple] = {}
            for arg in m.args.args:
                if isinstance(arg.annotation, ast.Name) and arg.annotation.id == "float":
                    float_vars.add(arg.arg)
            for nd in ast.walk(m):
                if (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Name)
                ):
                    if isinstance(nd.value, ast.Tuple):
                        tuple_defs[nd.targets[0].id] = nd.value
                    elif _expr_is_float(nd.value, float_vars):
                        float_vars.add(nd.targets[0].id)
            for nd in ast.walk(m):
                if not (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Attribute)
                    and nd.func.attr in candidates
                ):
                    continue
                is_self_call = (
                    in_same_cls
                    and isinstance(nd.func.value, ast.Name)
                    and nd.func.value.id == "self"
                )
                if not is_self_call and method_owners.get(nd.func.attr, 0) != 1:
                    continue
                target_fn, params = candidates[nd.func.attr]
                for p_idx, arg, arity in params:
                    arg_expr: ast.expr | None = None
                    if p_idx < len(nd.args):
                        arg_expr = nd.args[p_idx]
                    else:
                        for kw in nd.keywords:
                            if kw.arg == arg.arg:
                                arg_expr = kw.value
                                break
                    if arg_expr is None:
                        continue
                    call_arity = _tuple_arg_arity_if_float(arg_expr, float_vars, tuple_defs)
                    if call_arity == arity and _param_safe_for_float_tuple(target_fn, arg.arg):
                        to_widen[(nd.func.attr, arg.arg)] = (arg, arity)

        for arg, arity in to_widen.values():
            new_ann = ast.Subscript(
                value=ast.Name(id="tuple", ctx=ast.Load()),
                slice=ast.Tuple(
                    elts=[ast.Name(id="float", ctx=ast.Load()) for _ in range(arity)],
                    ctx=ast.Load(),
                ),
                ctx=ast.Load(),
            )
            if arg.annotation is not None:
                ast.copy_location(new_ann, arg.annotation)
            arg.annotation = new_ann


def _reconcile_tuple_dict_cache_arity(tree: ast.Module) -> None:
    """Fix `self.<cache>: Dict[Tuple[T1..Tk], V]` when all accesses use a consistent m-tuple."""
    _SIMPLE_TYPES = ("str", "int", "float", "bool")

    def _fixed_tuple_key_types(ann: ast.expr) -> list[str] | None:
        if not (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and ann.value.id in ("dict", "Dict")
            and isinstance(ann.slice, ast.Tuple)
            and len(ann.slice.elts) == 2
        ):
            return None
        key_ann = ann.slice.elts[0]
        if not (
            isinstance(key_ann, ast.Subscript)
            and isinstance(key_ann.value, ast.Name)
            and key_ann.value.id in ("tuple", "Tuple")
            and isinstance(key_ann.slice, ast.Tuple)
            and len(key_ann.slice.elts) >= 2
        ):
            return None
        out: list[str] = []
        for e in key_ann.slice.elts:
            if isinstance(e, ast.Name) and e.id in _SIMPLE_TYPES:
                out.append(e.id)
            else:
                return None
        return out

    def _infer_simple_type(expr: ast.expr, env: dict[str, str]) -> str | None:
        if isinstance(expr, ast.Constant):
            if isinstance(expr.value, bool):
                return "bool"
            if isinstance(expr.value, int):
                return "int"
            if isinstance(expr.value, float):
                return "float"
            if isinstance(expr.value, str):
                return "str"
            return None
        if isinstance(expr, ast.Name):
            return env.get(expr.id)
        if isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name):
            if expr.func.id in _SIMPLE_TYPES:
                return expr.func.id
            if expr.func.id in ("max", "min") and expr.args:
                arg_tys = [_infer_simple_type(a, env) for a in expr.args]
                if all(t == "int" for t in arg_tys):
                    return "int"
                if all(t in ("int", "float") for t in arg_tys):
                    return "float"
            if expr.func.id in ("len", "round", "ord", "id"):
                return "int"
        if isinstance(expr, ast.IfExp):
            bt = _infer_simple_type(expr.body, env)
            et = _infer_simple_type(expr.orelse, env)
            if bt is not None and bt == et:
                return bt
        return None

    # Module-level global tuple-key dict caches (e.g. `_photo_cache: Dict[Tuple[str, int], ...]`).
    mod_caches: dict[str, tuple[list[ast.AnnAssign], list[str]]] = {}
    for st in tree.body:
        if (
            isinstance(st, ast.AnnAssign)
            and isinstance(st.target, ast.Name)
            and not _is_stdlib_mod_sym(st.target.id)
        ):
            ktypes_m = _fixed_tuple_key_types(st.annotation)
            if ktypes_m is not None:
                mod_caches.setdefault(st.target.id, ([], ktypes_m))[0].append(st)
    if mod_caches:
        top_fns = [
            st
            for st in tree.body
            if isinstance(st, ast.FunctionDef) and not _is_stdlib_mod_sym(st.name)
        ]
        for gname, (gdecls, gdecl_tys) in mod_caches.items():
            ginferred: list[str] | None = None
            gsafe = True
            for fn_g in top_fns:
                genv: dict[str, str] = {}
                for arg in fn_g.args.args:
                    if isinstance(arg.annotation, ast.Name) and arg.annotation.id in _SIMPLE_TYPES:
                        genv[arg.arg] = arg.annotation.id
                gtuple_defs: dict[str, list[ast.Tuple]] = {}
                for nd in ast.walk(fn_g):
                    if (
                        isinstance(nd, ast.Assign)
                        and len(nd.targets) == 1
                        and isinstance(nd.targets[0], ast.Name)
                    ):
                        if isinstance(nd.value, ast.Tuple):
                            gtuple_defs.setdefault(nd.targets[0].id, []).append(nd.value)
                        else:
                            ity_g = _infer_simple_type(nd.value, genv)
                            if ity_g is not None:
                                genv[nd.targets[0].id] = ity_g
                    elif (
                        isinstance(nd, ast.AnnAssign)
                        and isinstance(nd.target, ast.Name)
                        and isinstance(nd.annotation, ast.Name)
                        and nd.annotation.id in _SIMPLE_TYPES
                    ):
                        genv[nd.target.id] = nd.annotation.id

                def _check_gkey(
                    key_expr: ast.expr,
                    tdefs: dict[str, list[ast.Tuple]],
                    e: dict[str, str],
                    d_tys: list[str],
                ) -> bool:
                    nonlocal ginferred
                    if isinstance(key_expr, ast.Tuple):
                        tup = key_expr
                    elif isinstance(key_expr, ast.Name) and len(tdefs.get(key_expr.id, [])) == 1:
                        tup = tdefs[key_expr.id][0]
                    else:
                        return False
                    if not tup.elts or len(tup.elts) == len(d_tys):
                        return False
                    cur_tys: list[str] = []
                    for el in tup.elts:
                        el_ty = _infer_simple_type(el, e)
                        if el_ty is None:
                            return False
                        cur_tys.append(el_ty)
                    if ginferred is None:
                        ginferred = cur_tys
                    elif ginferred != cur_tys:
                        return False
                    return True

                for nd in ast.walk(fn_g):
                    if (
                        isinstance(nd, ast.Subscript)
                        and isinstance(nd.value, ast.Name)
                        and nd.value.id == gname
                    ):
                        if not _check_gkey(nd.slice, gtuple_defs, genv, gdecl_tys):
                            gsafe = False
                            break
                    elif isinstance(nd, ast.Compare):
                        for op_c, comp in zip(nd.ops, nd.comparators, strict=False):
                            if (
                                isinstance(op_c, (ast.In, ast.NotIn))
                                and isinstance(comp, ast.Name)
                                and comp.id == gname
                                and not _check_gkey(nd.left, gtuple_defs, genv, gdecl_tys)
                            ):
                                gsafe = False
                                break
                        if not gsafe:
                            break
                    elif (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Attribute)
                        and isinstance(nd.func.value, ast.Name)
                        and nd.func.value.id == gname
                        and nd.func.attr in ("get", "pop", "setdefault")
                        and (
                            not nd.args
                            or not _check_gkey(nd.args[0], gtuple_defs, genv, gdecl_tys)
                        )
                    ):
                        gsafe = False
                        break
                if not gsafe:
                    break
            if not gsafe or ginferred is None:
                continue
            new_gkey: ast.expr = (
                ast.Subscript(
                    value=ast.Name(id="tuple", ctx=ast.Load()),
                    slice=ast.Name(id=ginferred[0], ctx=ast.Load()),
                    ctx=ast.Load(),
                )
                if len(ginferred) == 1
                else ast.Subscript(
                    value=ast.Name(id="tuple", ctx=ast.Load()),
                    slice=ast.Tuple(
                        elts=[ast.Name(id=t, ctx=ast.Load()) for t in ginferred],
                        ctx=ast.Load(),
                    ),
                    ctx=ast.Load(),
                )
            )
            for decl in gdecls:
                assert isinstance(decl.annotation, ast.Subscript)
                assert isinstance(decl.annotation.slice, ast.Tuple)
                ast.copy_location(new_gkey, decl.annotation.slice.elts[0])
                decl.annotation.slice.elts[0] = copy.deepcopy(new_gkey)

    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef) or _is_stdlib_mod_sym(cls.name):
            continue
        caches: dict[str, tuple[list[ast.AnnAssign], list[str]]] = {}
        for m in cls.body:
            if isinstance(m, ast.AnnAssign) and isinstance(m.target, ast.Name):
                ktypes = _fixed_tuple_key_types(m.annotation)
                if ktypes is not None:
                    caches.setdefault(m.target.id, ([], ktypes))[0].append(m)
            elif isinstance(m, ast.FunctionDef) and m.name == "__init__":
                for b in m.body:
                    if (
                        isinstance(b, ast.AnnAssign)
                        and isinstance(b.target, ast.Attribute)
                        and isinstance(b.target.value, ast.Name)
                        and b.target.value.id == "self"
                    ):
                        ktypes = _fixed_tuple_key_types(b.annotation)
                        if ktypes is not None:
                            caches.setdefault(b.target.attr, ([], ktypes))[0].append(b)
        if not caches:
            continue

        for cname, (decls, decl_tys) in caches.items():
            inferred_tys: list[str] | None = None
            safe = True
            for m in cls.body:
                if not isinstance(m, ast.FunctionDef):
                    continue
                env: dict[str, str] = {}
                for arg in m.args.args:
                    if isinstance(arg.annotation, ast.Name) and arg.annotation.id in _SIMPLE_TYPES:
                        env[arg.arg] = arg.annotation.id
                tuple_defs: dict[str, list[ast.Tuple]] = {}
                for nd in ast.walk(m):
                    if (
                        isinstance(nd, ast.Assign)
                        and len(nd.targets) == 1
                        and isinstance(nd.targets[0], ast.Name)
                    ):
                        if isinstance(nd.value, ast.Tuple):
                            tuple_defs.setdefault(nd.targets[0].id, []).append(nd.value)
                        else:
                            ity = _infer_simple_type(nd.value, env)
                            if ity is not None:
                                env[nd.targets[0].id] = ity
                    elif (
                        isinstance(nd, ast.AnnAssign)
                        and isinstance(nd.target, ast.Name)
                        and isinstance(nd.annotation, ast.Name)
                        and nd.annotation.id in _SIMPLE_TYPES
                    ):
                        env[nd.target.id] = nd.annotation.id

                def _check_key(
                    key_expr: ast.expr,
                    tdefs: dict[str, list[ast.Tuple]],
                    e: dict[str, str],
                    d_tys: list[str],
                ) -> bool:
                    nonlocal inferred_tys
                    if isinstance(key_expr, ast.Tuple):
                        tup = key_expr
                    elif isinstance(key_expr, ast.Name) and len(tdefs.get(key_expr.id, [])) == 1:
                        tup = tdefs[key_expr.id][0]
                    else:
                        return False
                    if not tup.elts or len(tup.elts) == len(d_tys):
                        return False
                    cur_tys: list[str] = []
                    for el in tup.elts:
                        el_ty = _infer_simple_type(el, e)
                        if el_ty is None:
                            return False
                        cur_tys.append(el_ty)
                    if inferred_tys is None:
                        inferred_tys = cur_tys
                    elif inferred_tys != cur_tys:
                        return False
                    return True

                for nd in ast.walk(m):
                    if (
                        isinstance(nd, ast.Subscript)
                        and isinstance(nd.value, ast.Attribute)
                        and isinstance(nd.value.value, ast.Name)
                        and nd.value.value.id == "self"
                        and nd.value.attr == cname
                    ):
                        if not _check_key(nd.slice, tuple_defs, env, decl_tys):
                            safe = False
                            break
                    elif isinstance(nd, ast.Compare):
                        for op_c, comp in zip(nd.ops, nd.comparators, strict=False):
                            if (
                                isinstance(op_c, (ast.In, ast.NotIn))
                                and isinstance(comp, ast.Attribute)
                                and isinstance(comp.value, ast.Name)
                                and comp.value.id == "self"
                                and comp.attr == cname
                                and not _check_key(nd.left, tuple_defs, env, decl_tys)
                            ):
                                safe = False
                                break
                        if not safe:
                            break
                    elif (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Attribute)
                        and isinstance(nd.func.value, ast.Attribute)
                        and isinstance(nd.func.value.value, ast.Name)
                        and nd.func.value.value.id == "self"
                        and nd.func.value.attr == cname
                        and nd.func.attr in ("get", "pop", "setdefault")
                        and (not nd.args or not _check_key(nd.args[0], tuple_defs, env, decl_tys))
                    ):
                        safe = False
                        break
                if not safe:
                    break
            if not safe or inferred_tys is None:
                continue
            new_key: ast.expr
            if len(inferred_tys) == 1:
                new_key = ast.Subscript(
                    value=ast.Name(id="tuple", ctx=ast.Load()),
                    slice=ast.Name(id=inferred_tys[0], ctx=ast.Load()),
                    ctx=ast.Load(),
                )
            else:
                new_key = ast.Subscript(
                    value=ast.Name(id="tuple", ctx=ast.Load()),
                    slice=ast.Tuple(
                        elts=[ast.Name(id=t, ctx=ast.Load()) for t in inferred_tys],
                        ctx=ast.Load(),
                    ),
                    ctx=ast.Load(),
                )
            for decl in decls:
                assert isinstance(decl.annotation, ast.Subscript)
                assert isinstance(decl.annotation.slice, ast.Tuple)
                ast.copy_location(new_key, decl.annotation.slice.elts[0])
                decl.annotation.slice.elts[0] = copy.deepcopy(new_key)


def _expand_setattr_listcomp_filters(tree: ast.Module) -> None:
    """Expand `tgt = [x for x in seq if (setattr(x, 'a', v) or cond)]` into an explicit loop."""
    counter = [0]

    def _rw_list(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        for st in stmts:
            if (
                isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.value, ast.ListComp)
                and len(st.value.generators) == 1
                and len(st.value.generators[0].ifs) == 1
                and isinstance(st.value.elt, ast.Name)
                and isinstance(st.value.generators[0].target, ast.Name)
                and st.value.elt.id == st.value.generators[0].target.id
            ):
                if_e = st.value.generators[0].ifs[0]
                if (
                    isinstance(if_e, ast.BoolOp)
                    and isinstance(if_e.op, ast.Or)
                    and len(if_e.values) == 2
                    and isinstance(if_e.values[0], ast.Call)
                    and isinstance(if_e.values[0].func, ast.Name)
                    and if_e.values[0].func.id == "setattr"
                    and len(if_e.values[0].args) == 3
                    and not if_e.values[0].keywords
                    and isinstance(if_e.values[0].args[0], ast.Name)
                    and if_e.values[0].args[0].id == st.value.elt.id
                    and isinstance(if_e.values[0].args[1], ast.Constant)
                    and isinstance(if_e.values[0].args[1].value, str)
                    and if_e.values[0].args[1].value.isidentifier()
                ):
                    tmp_nm = f"_sa_lc_{counter[0]}"
                    counter[0] += 1
                    x_nm = st.value.elt.id
                    attr_nm = if_e.values[0].args[1].value
                    init_s = ast.Assign(
                        targets=[ast.Name(tmp_nm, ast.Store())],
                        value=ast.List(elts=[], ctx=ast.Load()),
                    )
                    loop_s = ast.For(
                        target=ast.Name(x_nm, ast.Store()),
                        iter=st.value.generators[0].iter,
                        body=[
                            ast.Assign(
                                targets=[
                                    ast.Attribute(
                                        ast.Name(x_nm, ast.Load()), attr_nm, ast.Store()
                                    )
                                ],
                                value=if_e.values[0].args[2],
                            ),
                            ast.If(
                                test=if_e.values[1],
                                body=[
                                    ast.Expr(
                                        value=ast.Call(
                                            func=ast.Attribute(
                                                ast.Name(tmp_nm, ast.Load()),
                                                "append",
                                                ast.Load(),
                                            ),
                                            args=[ast.Name(x_nm, ast.Load())],
                                            keywords=[],
                                        )
                                    )
                                ],
                                orelse=[],
                            ),
                        ],
                        orelse=[],
                    )
                    fin_s = ast.Assign(
                        targets=st.targets,
                        value=ast.Name(tmp_nm, ast.Load()),
                    )
                    for new_s in (init_s, loop_s, fin_s):
                        ast.copy_location(new_s, st)
                        ast.fix_missing_locations(new_s)
                        out.append(new_s)
                    continue
            if isinstance(st, (ast.FunctionDef, ast.ClassDef)):
                st.body = _rw_list(st.body)
            elif isinstance(st, (ast.If, ast.While, ast.For)):
                st.body = _rw_list(st.body)
                st.orelse = _rw_list(st.orelse)
            elif isinstance(st, ast.With):
                st.body = _rw_list(st.body)
            elif isinstance(st, ast.Try):
                st.body = _rw_list(st.body)
                for h in st.handlers:
                    h.body = _rw_list(h.body)
                st.orelse = _rw_list(st.orelse)
                st.finalbody = _rw_list(st.finalbody)
            out.append(st)
        return out

    tree.body = _rw_list(tree.body)


def _normalize_bool_str_returns(tree: ast.Module) -> None:
    """Encode `bool | str` returns as `str` (`False -> ''`, `True -> 'true'`) when safe."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef):
            continue
        rets: list[ast.Return] = []
        for st in node.body:
            for nd in ast.walk(st):
                if isinstance(nd, ast.FunctionDef) and nd is not node:
                    continue
                if isinstance(nd, ast.Return) and nd.value is not None:
                    rets.append(nd)
        has_bool = any(
            isinstance(r.value, ast.Constant) and type(r.value.value) is bool for r in rets
        )
        has_str = any(
            isinstance(r.value, ast.Constant) and type(r.value.value) is str for r in rets
        )
        all_bool_or_str = bool(rets) and all(
            isinstance(r.value, ast.Constant) and type(r.value.value) in (bool, str)
            for r in rets
        )
        if not (has_bool and has_str and all_bool_or_str):
            continue
        # Ensure callers never compare the result against bool literals.
        unsafe = False
        for c_nd in ast.walk(tree):
            if (
                isinstance(c_nd, ast.Compare)
                and any(
                    isinstance(c, ast.Constant) and type(c.value) is bool for c in c_nd.comparators
                )
                and any(
                    isinstance(x, ast.Call)
                    and (
                        (isinstance(x.func, ast.Attribute) and x.func.attr == node.name)
                        or (isinstance(x.func, ast.Name) and x.func.id == node.name)
                    )
                    for x in ast.walk(c_nd.left)
                )
            ):
                unsafe = True
                break
        if unsafe:
            continue
        for r in rets:
            assert isinstance(r.value, ast.Constant)
            if type(r.value.value) is bool:
                r.value = ast.copy_location(
                    ast.Constant("true" if r.value.value else ""), r.value
                )
        if node.returns is not None:
            node.returns = ast.Name("str", ast.Load())


def _split_literal_tuple_assigns(tree: ast.Module) -> None:
    """Split `a, b = e1, e2` containing `None` into separate assignments when order-safe."""

    def _rw_list(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        for st in stmts:
            if (
                isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Tuple)
                and isinstance(st.value, ast.Tuple)
                and len(st.targets[0].elts) == len(st.value.elts) >= 2
                and all(isinstance(t, ast.Name) for t in st.targets[0].elts)
                and any(
                    isinstance(v, ast.Constant) and v.value is None for v in st.value.elts
                )
            ):
                lhs_names = {
                    t.id for t in st.targets[0].elts if isinstance(t, ast.Name)
                }
                rhs_loads = {
                    n.id
                    for v in st.value.elts
                    for n in ast.walk(v)
                    if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)
                }
                if not (lhs_names & rhs_loads):
                    for t_e, v_e in zip(st.targets[0].elts, st.value.elts, strict=True):
                        a_st = ast.Assign(targets=[t_e], value=v_e)
                        ast.copy_location(a_st, st)
                        out.append(a_st)
                    continue
            if isinstance(st, (ast.FunctionDef, ast.ClassDef, ast.With)):
                st.body = _rw_list(st.body)
            elif isinstance(st, (ast.If, ast.While, ast.For)):
                st.body = _rw_list(st.body)
                st.orelse = _rw_list(st.orelse)
            elif isinstance(st, ast.Try):
                st.body = _rw_list(st.body)
                for h in st.handlers:
                    h.body = _rw_list(h.body)
                st.orelse = _rw_list(st.orelse)
                st.finalbody = _rw_list(st.finalbody)
            out.append(st)
        return out

    tree.body = _rw_list(tree.body)


def _split_tagged_renderables_sort(tree: ast.Module) -> None:
    """Lower `list[tuple[float, str, object]]` tagged sort queues to parallel typed lists."""
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef) or _is_stdlib_mod_sym(cls.name):
            continue
        for fn in cls.body:
            if not isinstance(fn, ast.FunctionDef):
                continue
            target_decl: ast.AnnAssign | None = None
            q_name: str | None = None
            for st in fn.body:
                if (
                    isinstance(st, ast.AnnAssign)
                    and isinstance(st.target, ast.Name)
                    and isinstance(st.value, ast.List)
                    and not st.value.elts
                    and ast.unparse(st.annotation)
                    in (
                        "List[Tuple[float, str, object]]",
                        "list[tuple[float, str, object]]",
                    )
                ):
                    target_decl = st
                    q_name = st.target.id
                    break
            if target_decl is None or q_name is None:
                continue
            # Collect tags from `q.append((k, "tag", obj))`.
            tags: list[str] = []
            appends: list[ast.Call] = []
            for nd in ast.walk(fn):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Attribute)
                    and nd.func.attr == "append"
                    and isinstance(nd.func.value, ast.Name)
                    and nd.func.value.id == q_name
                    and len(nd.args) == 1
                    and isinstance(nd.args[0], ast.Tuple)
                    and len(nd.args[0].elts) == 3
                    and isinstance(nd.args[0].elts[1], ast.Constant)
                    and isinstance(nd.args[0].elts[1].value, str)
                ):
                    tg = nd.args[0].elts[1].value
                    if tg not in tags:
                        tags.append(tg)
                    appends.append(nd)
            if not tags:
                continue
            # Rewrite declaration + create parallel empty lists.
            decl_idx = fn.body.index(target_decl)
            target_decl.annotation = ast.parse("list[tuple[float, str, int]]", mode="eval").body
            init_lists: list[ast.stmt] = [
                ast.Assign(
                    targets=[ast.Name(f"_{q_name}_{tg}", ast.Store())],
                    value=ast.List(elts=[], ctx=ast.Load()),
                )
                for tg in tags
            ]
            for il in init_lists:
                ast.copy_location(il, target_decl)
                ast.fix_missing_locations(il)
            fn.body[decl_idx + 1 : decl_idx + 1] = init_lists

            # Rewrite each append statement inside its enclosing block.
            def _rw_appends(
                stmts: list[ast.stmt],
                qn: str = q_name,
                ap_set: list[ast.Call] = appends,
            ) -> list[ast.stmt]:
                out_a: list[ast.stmt] = []
                for s in stmts:
                    if (
                        isinstance(s, ast.Expr)
                        and isinstance(s.value, ast.Call)
                        and s.value in ap_set
                    ):
                        tup = s.value.args[0]
                        assert isinstance(tup, ast.Tuple)
                        assert isinstance(tup.elts[1], ast.Constant) and isinstance(
                            tup.elts[1].value, str
                        )
                        tg = tup.elts[1].value
                        lst_nm = f"_{qn}_{tg}"
                        push_obj = ast.Expr(
                            value=ast.Call(
                                func=ast.Attribute(
                                    ast.Name(lst_nm, ast.Load()), "append", ast.Load()
                                ),
                                args=[tup.elts[2]],
                                keywords=[],
                            )
                        )
                        tup.elts[2] = ast.BinOp(
                            left=ast.Call(
                                func=ast.Name("len", ast.Load()),
                                args=[ast.Name(lst_nm, ast.Load())],
                                keywords=[],
                            ),
                            op=ast.Sub(),
                            right=ast.Constant(1),
                        )
                        ast.copy_location(push_obj, s)
                        ast.fix_missing_locations(push_obj)
                        ast.fix_missing_locations(s)
                        out_a.append(push_obj)
                        out_a.append(s)
                        continue
                    if isinstance(s, (ast.If, ast.While, ast.For)):
                        s.body = _rw_appends(s.body)
                        s.orelse = _rw_appends(s.orelse)
                    out_a.append(s)
                return out_a

            fn.body = _rw_appends(fn.body)

            # Rewrite `for _, rtype, obj in q:` loop branching on `rtype == "tag"`.
            for s in fn.body:
                if (
                    isinstance(s, ast.For)
                    and isinstance(s.iter, ast.Name)
                    and s.iter.id == q_name
                    and isinstance(s.target, ast.Tuple)
                    and len(s.target.elts) == 3
                    and isinstance(s.target.elts[1], ast.Name)
                    and isinstance(s.target.elts[2], ast.Name)
                    and len(s.body) == 1
                    and isinstance(s.body[0], ast.If)
                ):
                    tag_var = s.target.elts[1].id
                    obj_var = s.target.elts[2].id
                    idx_var = f"_{q_name}_idx"
                    s.target.elts[2] = ast.Name(idx_var, ast.Store())

                    def _sub_obj(
                        br_stmts: list[ast.stmt],
                        tg_val: str,
                        ov: str = obj_var,
                        iv: str = idx_var,
                        qn: str = q_name,
                    ) -> list[ast.stmt]:
                        class _SubO(ast.NodeTransformer):
                            def visit_Name(self, node: ast.Name) -> ast.AST:
                                if node.id == ov and isinstance(node.ctx, ast.Load):
                                    rep = ast.Subscript(
                                        value=ast.Name(f"_{qn}_{tg_val}", ast.Load()),
                                        slice=ast.Name(iv, ast.Load()),
                                        ctx=ast.Load(),
                                    )
                                    return ast.copy_location(rep, node)
                                return node

                        cloned = copy.deepcopy(br_stmts)
                        so = _SubO()
                        return [so.visit(bs) for bs in cloned if isinstance(bs, ast.stmt)]

                    matched_tags: list[str] = []
                    new_ifs: list[tuple[str, list[ast.stmt]]] = []
                    cur_node: ast.If | None = s.body[0]
                    else_body: list[ast.stmt] = []
                    while cur_node is not None:
                        if (
                            isinstance(cur_node.test, ast.Compare)
                            and len(cur_node.test.ops) == 1
                            and isinstance(cur_node.test.ops[0], ast.Eq)
                            and isinstance(cur_node.test.left, ast.Name)
                            and cur_node.test.left.id == tag_var
                            and isinstance(cur_node.test.comparators[0], ast.Constant)
                            and isinstance(cur_node.test.comparators[0].value, str)
                        ):
                            t_k = cur_node.test.comparators[0].value
                            matched_tags.append(t_k)
                            new_ifs.append((t_k, cur_node.body))
                            if len(cur_node.orelse) == 1 and isinstance(cur_node.orelse[0], ast.If):
                                cur_node = cur_node.orelse[0]
                            else:
                                else_body = cur_node.orelse
                                cur_node = None
                        else:
                            break
                    for t_rem in tags:
                        if t_rem not in matched_tags:
                            new_ifs.append((t_rem, else_body))
                    rebuilt: ast.If | None = None
                    for t_k, b_raw in reversed(new_ifs):
                        rebuilt = ast.If(
                            test=ast.Compare(
                                left=ast.Name(tag_var, ast.Load()),
                                ops=[ast.Eq()],
                                comparators=[ast.Constant(t_k)],
                            ),
                            body=_sub_obj(b_raw, t_k),
                            orelse=[rebuilt] if rebuilt is not None else [],
                        )
                    if rebuilt is not None:
                        ast.fix_missing_locations(rebuilt)
                        s.body = [rebuilt]


def _lower_nested_canvasmaker_class(tree: ast.Module) -> None:
    """Lower nested `class X(canvas.Canvas)` passed only as `doc.build(story, canvasmaker=X)`."""
    _DOC_ATTR_KWS = (
        "header_text",
        "footer_text",
        "page_numbering_enabled",
        "page_number_format",
        "page_number_start",
        "page_number_position",
        "page_number_alignment",
        "page_number_first_page",
        "has_title_page",
        "title_page_no_number",
        "page_number_display_start",
    )
    _KW_MAP = {"page_numbering_enabled": "page_number_enabled"}

    def _is_canvas_base(base: ast.expr) -> bool:
        if isinstance(base, ast.Name):
            return base.id == "Canvas" or base.id.endswith("__Canvas")
        if isinstance(base, ast.Attribute):
            return base.attr == "Canvas"
        return False

    def _collect_cls_fields(cls_def: ast.ClassDef) -> set[str]:
        fields: set[str] = set()
        for mem in cls_def.body:
            if isinstance(mem, ast.AnnAssign) and isinstance(mem.target, ast.Name):
                fields.add(mem.target.id)
        return fields

    for cls_node in tree.body:
        if not isinstance(cls_node, ast.ClassDef):
            continue
        cls_fields = _collect_cls_fields(cls_node)
        for mem in cls_node.body:
            if not isinstance(mem, ast.FunctionDef) or not mem.args.args:
                continue
            self_nm = mem.args.args[0].arg
            nested_classes = [st for st in mem.body if isinstance(st, ast.ClassDef)]
            if not nested_classes:
                continue
            drop_classes: set[int] = set()
            for ncls in nested_classes:
                if len(ncls.bases) != 1 or not _is_canvas_base(ncls.bases[0]):
                    continue
                # Find every load of `ncls.name` inside `mem` excluding `ncls` itself.
                cm_kws: list[tuple[ast.Call, ast.keyword]] = []
                bad_ref = False
                for st in mem.body:
                    if st is ncls:
                        continue
                    for nd in ast.walk(st):
                        if (
                            isinstance(nd, ast.Call)
                            and isinstance(nd.func, ast.Attribute)
                            and nd.func.attr == "build"
                        ):
                            for kw in nd.keywords:
                                if (
                                    kw.arg == "canvasmaker"
                                    and isinstance(kw.value, ast.Name)
                                    and kw.value.id == ncls.name
                                ):
                                    cm_kws.append((nd, kw))
                allowed_ids = {id(kw.value) for _, kw in cm_kws}
                for st in mem.body:
                    if st is ncls:
                        continue
                    for nd in ast.walk(st):
                        if (
                            isinstance(nd, ast.Name)
                            and nd.id == ncls.name
                            and id(nd) not in allowed_ids
                        ):
                            bad_ref = True
                            break
                    if bad_ref:
                        break
                if bad_ref or not cm_kws:
                    continue
                # Rewrite `doc.build(story, canvasmaker=Cls)` forwarding present doc attrs.
                ncls_src = ast.unparse(ncls)
                for call_nd, kw in cm_kws:
                    call_nd.keywords = [k for k in call_nd.keywords if k is not kw]
                    existing_kws = {k.arg for k in call_nd.keywords if k.arg is not None}
                    for attr_nm in _DOC_ATTR_KWS:
                        kw_nm = _KW_MAP.get(attr_nm, attr_nm)
                        if (
                            attr_nm in cls_fields
                            and attr_nm in ncls_src
                            and kw_nm not in existing_kws
                        ):
                            call_nd.keywords.append(
                                ast.keyword(
                                    arg=kw_nm,
                                    value=ast.Attribute(
                                        ast.Name(self_nm, ast.Load()),
                                        attr_nm,
                                        ast.Load(),
                                    ),
                                )
                            )
                    ast.fix_missing_locations(call_nd)
                drop_classes.add(id(ncls))
            if drop_classes:
                mem.body = [st for st in mem.body if id(st) not in drop_classes]


def _flatten_kwonly_params(tree: ast.Module) -> None:
    """Move defaulted keyword-only parameters (`*, x=1`) into standard trailing args in --compat."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef) or not node.args.kwonlyargs:
            continue
        valid_defs = [d for d in node.args.kw_defaults if d is not None]
        if len(valid_defs) != len(node.args.kwonlyargs):
            continue
        node.args.args.extend(node.args.kwonlyargs)
        node.args.defaults.extend(valid_defs)
        node.args.kwonlyargs = []
        node.args.kw_defaults = []


def _expand_union_type_aliases(tree: ast.Module) -> None:
    """Rewrite module-level `Alias = Union[...]` type-only aliases to `Any` in --compat mode."""
    aliases: set[str] = set()
    alias_stmt_ids: set[int] = set()
    for st in tree.body:
        name: str | None = None
        rhs: ast.expr | None = None
        if (
            isinstance(st, ast.Assign)
            and len(st.targets) == 1
            and isinstance(st.targets[0], ast.Name)
        ):
            name = st.targets[0].id
            rhs = st.value
        elif (
            isinstance(st, ast.AnnAssign)
            and isinstance(st.target, ast.Name)
            and isinstance(st.annotation, ast.Name)
            and st.annotation.id == "TypeAlias"
            and st.value is not None
        ):
            name = st.target.id
            rhs = st.value
        if (
            name is not None
            and rhs is not None
            and isinstance(rhs, ast.Subscript)
            and isinstance(rhs.value, ast.Name)
            and rhs.value.id == "Union"
        ):
            aliases.add(name)
            alias_stmt_ids.add(id(st))
    if not aliases:
        return

    ann_roots: list[ast.expr] = []
    ann_name_ids: set[int] = set()
    for nd in ast.walk(tree):
        if isinstance(nd, ast.arg) and nd.annotation is not None:
            ann_roots.append(nd.annotation)
        elif isinstance(nd, (ast.FunctionDef, ast.AsyncFunctionDef)) and nd.returns is not None:
            ann_roots.append(nd.returns)
        elif isinstance(nd, ast.AnnAssign) and id(nd) not in alias_stmt_ids:
            ann_roots.append(nd.annotation)
    for root in ann_roots:
        for sub in ast.walk(root):
            if isinstance(sub, ast.Name) and sub.id in aliases:
                ann_name_ids.add(id(sub))

    # Bail on any alias referenced as a runtime value outside annotations.
    used_as_value: set[str] = set()
    for st in tree.body:
        if id(st) in alias_stmt_ids:
            continue
        for nd in ast.walk(st):
            if (
                isinstance(nd, ast.Name)
                and nd.id in aliases
                and isinstance(nd.ctx, ast.Load)
                and id(nd) not in ann_name_ids
            ):
                used_as_value.add(nd.id)
    active = aliases - used_as_value
    if not active:
        return

    class _AliasToAny(ast.NodeTransformer):
        def visit_Name(self, node: ast.Name) -> ast.AST:
            if node.id in active:
                return ast.copy_location(ast.Name(id="Any", ctx=ast.Load()), node)
            return node

    rw = _AliasToAny()
    for nd in ast.walk(tree):
        if isinstance(nd, ast.arg) and nd.annotation is not None:
            nd.annotation = rw.visit(nd.annotation)
        elif isinstance(nd, (ast.FunctionDef, ast.AsyncFunctionDef)) and nd.returns is not None:
            nd.returns = rw.visit(nd.returns)
        elif isinstance(nd, ast.AnnAssign) and id(nd) not in alias_stmt_ids:
            nd.annotation = rw.visit(nd.annotation)

    new_body: list[ast.stmt] = []
    for st in tree.body:
        if id(st) in alias_stmt_ids:
            target_nm = (
                st.targets[0].id
                if isinstance(st, ast.Assign) and isinstance(st.targets[0], ast.Name)
                else st.target.id
                if isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name)
                else ""
            )
            if target_nm in active:
                continue
        new_body.append(st)
    tree.body = new_body


def _rewrite_float_key_dicts(tree: ast.Module) -> None:
    """Rewrite local `dict[float, V]` in `--compat` to `dict[str, V]` with canonical keys."""

    def _is_float_dict_ann(ann: ast.expr) -> bool:
        return (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and ann.value.id == "dict"
            and isinstance(ann.slice, ast.Tuple)
            and len(ann.slice.elts) == 2
            and isinstance(ann.slice.elts[0], ast.Name)
            and ann.slice.elts[0].id == "float"
        )

    def _key_to_str(k: ast.expr) -> ast.expr:
        if isinstance(k, ast.Name):
            norm_k: ast.expr = ast.IfExp(
                test=ast.Compare(
                    left=copy.deepcopy(k),
                    ops=[ast.Eq()],
                    comparators=[ast.Constant(0.0)],
                ),
                body=ast.Constant(0.0),
                orelse=k,
            )
            return ast.copy_location(
                ast.Call(func=ast.Name("str", ast.Load()), args=[norm_k], keywords=[]), k
            )
        if isinstance(k, ast.Constant) and isinstance(k.value, (int, float)) and k.value == 0:
            return ast.copy_location(ast.Constant("0.0"), k)
        return ast.copy_location(
            ast.Call(func=ast.Name("str", ast.Load()), args=[k], keywords=[]), k
        )

    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef):
            continue
        pnames = {a.arg for a in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs)}
        targets: dict[str, ast.AnnAssign] = {}
        for sub in ast.walk(node):
            if (
                isinstance(sub, ast.AnnAssign)
                and isinstance(sub.target, ast.Name)
                and sub.target.id not in pnames
                and _is_float_dict_ann(sub.annotation)
                and isinstance(sub.value, ast.Dict)
                and not sub.value.keys
            ):
                targets[sub.target.id] = sub
        if not targets:
            continue

        # Ensure every Load of each candidate dict is strictly a supported dict operation.
        allowed_ids: set[int] = set()
        for sub in ast.walk(node):
            if (
                isinstance(sub, ast.Subscript)
                and isinstance(sub.value, ast.Name)
                and sub.value.id in targets
            ):
                allowed_ids.add(id(sub.value))
            elif (
                isinstance(sub, ast.Call)
                and isinstance(sub.func, ast.Attribute)
                and isinstance(sub.func.value, ast.Name)
                and sub.func.value.id in targets
                and sub.func.attr in ("get", "values")
            ):
                if (
                    sub.func.attr == "get" and 1 <= len(sub.args) <= 2 and not sub.keywords
                ) or (
                    sub.func.attr == "values" and not sub.args and not sub.keywords
                ):
                    allowed_ids.add(id(sub.func.value))
            elif (
                isinstance(sub, ast.Call)
                and isinstance(sub.func, ast.Name)
                and sub.func.id == "len"
                and len(sub.args) == 1
                and not sub.keywords
                and isinstance(sub.args[0], ast.Name)
                and sub.args[0].id in targets
            ):
                allowed_ids.add(id(sub.args[0]))
            elif isinstance(sub, ast.Compare) and len(sub.ops) == 1 and len(sub.comparators) == 1:
                op = sub.ops[0]
                comp = sub.comparators[0]
                if (
                    isinstance(op, (ast.In, ast.NotIn))
                    and isinstance(comp, ast.Name)
                    and comp.id in targets
                ):
                    allowed_ids.add(id(comp))

        bad_vars: set[str] = set()
        for sub in ast.walk(node):
            if (
                isinstance(sub, ast.Name)
                and sub.id in targets
                and isinstance(sub.ctx, ast.Load)
                and id(sub) not in allowed_ids
            ):
                bad_vars.add(sub.id)
        active = {k: v for k, v in targets.items() if k not in bad_vars}
        if not active:
            continue

        for ann_node in active.values():
            assert isinstance(ann_node.annotation, ast.Subscript)
            assert isinstance(ann_node.annotation.slice, ast.Tuple)
            ann_node.annotation.slice.elts[0] = ast.copy_location(
                ast.Name("str", ast.Load()), ann_node.annotation.slice.elts[0]
            )

        class _FloatKeyRw(ast.NodeTransformer):
            def __init__(self, names: set[str]) -> None:
                self._names = names

            def visit_Subscript(self, sub: ast.Subscript) -> ast.AST:
                sub = self.generic_visit(sub)  # type: ignore[assignment]
                if isinstance(sub.value, ast.Name) and sub.value.id in self._names:
                    sub.slice = _key_to_str(sub.slice)
                return sub

            def visit_Call(self, call: ast.Call) -> ast.AST:
                call = self.generic_visit(call)  # type: ignore[assignment]
                if (
                    isinstance(call.func, ast.Attribute)
                    and isinstance(call.func.value, ast.Name)
                    and call.func.value.id in self._names
                    and call.func.attr == "get"
                    and call.args
                ):
                    call.args[0] = _key_to_str(call.args[0])
                return call

            def visit_Compare(self, cmp_n: ast.Compare) -> ast.AST:
                cmp_n = self.generic_visit(cmp_n)  # type: ignore[assignment]
                if (
                    len(cmp_n.ops) == 1
                    and isinstance(cmp_n.ops[0], (ast.In, ast.NotIn))
                    and len(cmp_n.comparators) == 1
                    and isinstance(cmp_n.comparators[0], ast.Name)
                    and cmp_n.comparators[0].id in self._names
                ):
                    cmp_n.left = _key_to_str(cmp_n.left)
                return cmp_n

        rw = _FloatKeyRw(set(active))
        node.body = [rw.visit(st) for st in node.body]


def _normalize_typing_iterable_aliases(tree: ast.Module) -> None:
    """Rewrite `Iterable[T]` / `Sequence[T]` type annotations to `list[T]` in --compat mode."""
    alias_map = {
        "Iterable": "list",
        "Sequence": "list",
        "MutableSequence": "list",
        "AbstractSet": "set",
    }
    has_buf_reader_ctor = any(
        isinstance(n, ast.Call)
        and isinstance(n.func, ast.Name)
        and n.func.id == "mod_io__BufferedReader"
        for n in ast.walk(tree)
    )

    def _rw_ann(node: ast.expr) -> ast.expr:
        if (
            not has_buf_reader_ctor
            and isinstance(node, ast.Name)
            and node.id == "mod_io__BufferedReader"
        ):
            rep_br = ast.Name(id="BinaryIO", ctx=ast.Load())
            ast.copy_location(rep_br, node)
            return rep_br
        if isinstance(node, ast.Name) and node.id in ("Callable", "any"):
            rep_c = ast.Name(id="Any", ctx=ast.Load())
            ast.copy_location(rep_c, node)
            return rep_c
        if isinstance(node, ast.Subscript):
            if isinstance(node.value, ast.Name) and node.value.id == "Callable":
                rep_cs = ast.Name(id="Any", ctx=ast.Load())
                ast.copy_location(rep_cs, node)
                return rep_cs
            node.slice = _rw_ann(node.slice)
            if isinstance(node.value, ast.Name) and node.value.id in alias_map:
                rep = ast.Name(id=alias_map[node.value.id], ctx=ast.Load())
                ast.copy_location(rep, node.value)
                node.value = rep
            else:
                node.value = _rw_ann(node.value)
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
            node.left = _rw_ann(node.left)
            node.right = _rw_ann(node.right)
        elif isinstance(node, (ast.Tuple, ast.List)):
            node.elts = [_rw_ann(e) for e in node.elts]
        return node

    for node in ast.walk(tree):
        if isinstance(node, ast.arg) and node.annotation is not None:
            node.annotation = _rw_ann(node.annotation)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.returns is not None:
            node.returns = _rw_ann(node.returns)
        elif isinstance(node, ast.AnnAssign):
            node.annotation = _rw_ann(node.annotation)


def _rewrite_argparse_compat(tree: ast.Module) -> None:
    """Normalize CPython `argparse.ArgumentParser.add_argument` & `Namespace.<attr>` reads."""
    ns_builtin_attrs: frozenset[str] = frozenset(
        {
            "str_vals",
            "int_vals",
            "float_vals",
            "bool_vals",
            "list_vals",
            "get_str",
            "get_int",
            "get_float",
            "get_bool",
            "get_list",
            "has",
        }
    )

    top_const_types: dict[str, str] = {}
    for top_st in tree.body:
        if (
            isinstance(top_st, ast.Assign)
            and len(top_st.targets) == 1
            and isinstance(top_st.targets[0], ast.Name)
            and isinstance(top_st.value, ast.Constant)
        ):
            tv = top_st.value.value
            if isinstance(tv, bool):
                top_const_types[top_st.targets[0].id] = "bool"
            elif isinstance(tv, int):
                top_const_types[top_st.targets[0].id] = "int"
            elif isinstance(tv, float):
                top_const_types[top_st.targets[0].id] = "float"
            elif isinstance(tv, str):
                top_const_types[top_st.targets[0].id] = "str"

    def _is_ap_ctor(expr: ast.expr) -> bool:
        if not isinstance(expr, ast.Call):
            return False
        if isinstance(expr.func, ast.Name):
            return expr.func.id in ("mod_argparse__ArgumentParser", "ArgumentParser")
        return isinstance(expr.func, ast.Attribute) and expr.func.attr == "ArgumentParser"

    def _dest_from_call(call: ast.Call) -> str:
        for kw in call.keywords:
            if (
                kw.arg == "dest"
                and isinstance(kw.value, ast.Constant)
                and isinstance(kw.value.value, str)
                and kw.value.value
            ):
                return kw.value.value
        flags = [
            a.value
            for a in call.args
            if isinstance(a, ast.Constant) and isinstance(a.value, str)
        ]
        if not flags:
            return ""
        if not flags[0].startswith("-"):
            return flags[0].replace("-", "_")
        longs = [f for f in flags if f.startswith("--")]
        chosen = longs[0][2:] if longs else flags[0].lstrip("-")
        return chosen.replace("-", "_")

    def _iter_scope_nodes(stmts: list[ast.stmt]) -> list[ast.AST]:
        nodes: list[ast.AST] = []
        stack: list[ast.AST] = list(stmts)
        while stack:
            cur = stack.pop()
            if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            nodes.append(cur)
            stack.extend(ast.iter_child_nodes(cur))
        return nodes

    def _process_body(body: list[ast.stmt]) -> None:
        parser_vars: set[str] = set()
        parser_specs: dict[str, dict[str, str]] = {}
        ns_specs: dict[str, dict[str, str]] = {}

        scope_nodes = _iter_scope_nodes(body)
        for nd in scope_nodes:
            if (
                isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Name)
                and _is_ap_ctor(nd.value)
            ):
                pname = nd.targets[0].id
                parser_vars.add(pname)
                parser_specs.setdefault(pname, {})
            elif (
                isinstance(nd, ast.AnnAssign)
                and isinstance(nd.target, ast.Name)
                and nd.value is not None
                and _is_ap_ctor(nd.value)
            ):
                pname = nd.target.id
                parser_vars.add(pname)
                parser_specs.setdefault(pname, {})

        if not parser_vars:
            return

        for nd in scope_nodes:
            if (
                isinstance(nd, ast.Call)
                and isinstance(nd.func, ast.Attribute)
                and nd.func.attr == "add_argument"
                and isinstance(nd.func.value, ast.Name)
                and nd.func.value.id in parser_vars
            ):
                pname = nd.func.value.id
                dest = _dest_from_call(nd)
                kind = "str"
                new_kws: list[ast.keyword] = []
                for kw in nd.keywords:
                    if kw.arg == "help":
                        new_kws.append(
                            ast.copy_location(ast.keyword(arg="help_text", value=kw.value), kw)
                        )
                    elif kw.arg == "metavar":
                        if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                            new_kws.append(kw)
                    elif kw.arg == "nargs":
                        if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, int):
                            if kw.value.value >= 2:
                                kind = "list"
                            new_kws.append(
                                ast.copy_location(
                                    ast.keyword(
                                        arg="nargs", value=ast.Constant(str(kw.value.value))
                                    ),
                                    kw,
                                )
                            )
                        elif isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                            if kw.value.value in ("+", "*"):
                                kind = "list"
                            new_kws.append(kw)
                    elif kw.arg == "action":
                        if isinstance(kw.value, ast.Constant) and kw.value.value in (
                            "store_true",
                            "store_false",
                        ):
                            kind = "bool"
                        new_kws.append(kw)
                    elif kw.arg == "type":
                        if isinstance(kw.value, ast.Name) and kw.value.id in (
                            "int",
                            "float",
                            "str",
                            "bool",
                        ):
                            kind = kw.value.id
                            new_kws.append(
                                ast.copy_location(
                                    ast.keyword(
                                        arg="type_name", value=ast.Constant(kw.value.id)
                                    ),
                                    kw,
                                )
                            )
                    elif kw.arg == "default":
                        if isinstance(kw.value, ast.Constant):
                            dv = kw.value.value
                            if dv is None:
                                continue
                            if isinstance(dv, bool):
                                new_kws.append(
                                    ast.copy_location(
                                        ast.keyword(arg="default_bool", value=kw.value), kw
                                    )
                                )
                            elif isinstance(dv, int):
                                new_kws.append(
                                    ast.copy_location(
                                        ast.keyword(arg="default_int", value=kw.value), kw
                                    )
                                )
                            elif isinstance(dv, float):
                                new_kws.append(
                                    ast.copy_location(
                                        ast.keyword(arg="default_float", value=kw.value), kw
                                    )
                                )
                            elif isinstance(dv, str):
                                new_kws.append(
                                    ast.copy_location(
                                        ast.keyword(arg="default_str", value=kw.value), kw
                                    )
                                )
                        elif isinstance(kw.value, ast.Name) and kw.value.id in top_const_types:
                            tk = top_const_types[kw.value.id]
                            new_kws.append(
                                ast.copy_location(
                                    ast.keyword(arg=f"default_{tk}", value=kw.value), kw
                                )
                            )
                    else:
                        new_kws.append(kw)
                nd.keywords = new_kws
                if dest:
                    parser_specs[pname][dest] = kind
            elif (
                isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Name)
                and isinstance(nd.value, ast.Call)
                and isinstance(nd.value.func, ast.Attribute)
                and nd.value.func.attr == "parse_args"
                and isinstance(nd.value.func.value, ast.Name)
                and nd.value.func.value.id in parser_vars
            ):
                ns_specs[nd.targets[0].id] = parser_specs[nd.value.func.value.id]

        if not ns_specs:
            return

        class _NsRw(ast.NodeTransformer):
            def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
                return node

            def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> ast.AST:
                return node

            def visit_ClassDef(self, node: ast.ClassDef) -> ast.AST:
                return node

            def visit_Attribute(self, node: ast.Attribute) -> ast.AST:
                node = self.generic_visit(node)  # type: ignore[assignment]
                if (
                    isinstance(node.ctx, ast.Load)
                    and isinstance(node.value, ast.Name)
                    and node.value.id in ns_specs
                    and node.attr not in ns_builtin_attrs
                ):
                    k = ns_specs[node.value.id].get(node.attr, "str")
                    if k == "bool":
                        return ast.copy_location(
                            ast.Call(
                                func=ast.Attribute(node.value, "get_bool", ast.Load()),
                                args=[ast.Constant(node.attr), ast.Constant(False)],
                                keywords=[],
                            ),
                            node,
                        )
                    if k == "list":
                        return ast.copy_location(
                            ast.Call(
                                func=ast.Attribute(node.value, "get_list", ast.Load()),
                                args=[ast.Constant(node.attr)],
                                keywords=[],
                            ),
                            node,
                        )
                    if k == "int":
                        return ast.copy_location(
                            ast.Call(
                                func=ast.Attribute(node.value, "get_int", ast.Load()),
                                args=[ast.Constant(node.attr), ast.Constant(0)],
                                keywords=[],
                            ),
                            node,
                        )
                    if k == "float":
                        return ast.copy_location(
                            ast.Call(
                                func=ast.Attribute(node.value, "get_float", ast.Load()),
                                args=[ast.Constant(node.attr), ast.Constant(0.0)],
                                keywords=[],
                            ),
                            node,
                        )
                    return ast.copy_location(
                        ast.Call(
                            func=ast.Attribute(node.value, "get_str", ast.Load()),
                            args=[ast.Constant(node.attr), ast.Constant("")],
                            keywords=[],
                        ),
                        node,
                    )
                return node

        rw = _NsRw()
        for i, st in enumerate(body):
            res = rw.visit(st)
            if isinstance(res, ast.stmt):
                body[i] = res

    for st in tree.body:
        if isinstance(st, ast.FunctionDef) and not _is_stdlib_mod_sym(st.name):
            _process_body(st.body)
        elif isinstance(st, ast.ClassDef) and not _is_stdlib_mod_sym(st.name):
            for mem in st.body:
                if isinstance(mem, ast.FunctionDef):
                    _process_body(mem.body)
    _process_body(tree.body)


def _fold_u64_pack_and_bitmask_literals(tree: ast.Module) -> None:
    """Fold uint64 literals (2^63..2^64-1) in `struct.pack` & bitwise masks to signed int64."""
    for nd in ast.walk(tree):
        if (
            isinstance(nd, ast.Call)
            and isinstance(nd.func, ast.Name)
            and nd.func.id == "mod_struct__pack"
            and len(nd.args) >= 2
            and isinstance(nd.args[0], ast.Constant)
            and isinstance(nd.args[0].value, str)
            and any(c in nd.args[0].value for c in ("Q", "q"))
        ):
            for idx in range(1, len(nd.args)):
                a = nd.args[idx]
                if (
                    isinstance(a, ast.Constant)
                    and type(a.value) is int
                    and (1 << 63) <= a.value < (1 << 64)
                ):
                    a.value = a.value - (1 << 64)
        elif isinstance(nd, ast.BinOp) and isinstance(
            nd.op, (ast.BitAnd, ast.BitOr, ast.BitXor)
        ):
            for side in (nd.left, nd.right):
                if (
                    isinstance(side, ast.Constant)
                    and type(side.value) is int
                    and (1 << 63) <= side.value < (1 << 64)
                ):
                    side.value = side.value - (1 << 64)


def _rewrite_struct_unpack_bytes_fields(tree: ast.Module) -> None:
    """Split `a, b, ... = struct.unpack[_from](fmt, buf[, off])` when `fmt` contains `Ns`."""
    _sizes: dict[str, int] = {
        "b": 1, "B": 1, "?": 1, "c": 1, "x": 1, "s": 1,
        "h": 2, "H": 2,
        "i": 4, "I": 4, "l": 4, "L": 4, "f": 4,
        "q": 8, "Q": 8, "d": 8,
    }

    def _parse_fmt(fmt: str) -> tuple[list[tuple[str, str, int, int]], int] | None:
        endian = "<"
        items: list[tuple[str, str, int, int]] = []
        has_s = False
        off = 0
        cnt = 0
        has_cnt = False
        i = 0
        while i < len(fmt):
            ch = fmt[i]
            i += 1
            if ch in " \t\n":
                continue
            if ch in "<=":
                endian = "<"
                continue
            if ch in ">!":
                endian = ">"
                continue
            if "0" <= ch <= "9":
                cnt = cnt * 10 + int(ch)
                has_cnt = True
                continue
            mult = cnt if has_cnt else 1
            cnt = 0
            has_cnt = False
            sz = _sizes.get(ch)
            if sz is None:
                return None
            if ch == "x":
                off += mult
            elif ch == "s":
                has_s = True
                items.append((endian, "s", off, mult))
                off += mult
            else:
                if ch in ("f", "d"):
                    return None
                for _ in range(mult):
                    items.append((endian, ch, off, sz))
                    off += sz
        return (items, off) if has_s else None

    seq = [0]

    def _rw_list(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        for st in stmts:
            if isinstance(st, (ast.FunctionDef, ast.ClassDef)):
                st.body = _rw_list(st.body)
                out.append(st)
                continue
            if isinstance(st, (ast.If, ast.For, ast.While)):
                st.body = _rw_list(st.body)
                st.orelse = _rw_list(st.orelse)
                out.append(st)
                continue
            if isinstance(st, ast.With):
                st.body = _rw_list(st.body)
                out.append(st)
                continue
            if isinstance(st, ast.Try):
                st.body = _rw_list(st.body)
                for h in st.handlers:
                    h.body = _rw_list(h.body)
                st.orelse = _rw_list(st.orelse)
                st.finalbody = _rw_list(st.finalbody)
                out.append(st)
                continue
            if (
                isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Tuple)
                and isinstance(st.value, ast.Call)
                and not st.value.keywords
                and isinstance(st.value.func, ast.Name)
                and st.value.func.id in ("mod_struct__unpack_from", "mod_struct__unpack")
                and len(st.value.args) in (2, 3)
                and isinstance(st.value.args[0], ast.Constant)
                and isinstance(st.value.args[0].value, str)
            ):
                parsed = _parse_fmt(st.value.args[0].value)
                tgt_elts = st.targets[0].elts
                if parsed is not None and len(parsed[0]) == len(tgt_elts):
                    items, total_sz = parsed
                    seq[0] += 1
                    bn = f"_su_buf_{seq[0]}"
                    on = f"_su_off_{seq[0]}"
                    buf_expr = st.value.args[1]
                    off_expr: ast.expr = (
                        st.value.args[2]
                        if len(st.value.args) == 3
                        else ast.Constant(value=0)
                    )
                    out.append(
                        ast.copy_location(
                            ast.Assign(
                                targets=[ast.Name(id=bn, ctx=ast.Store())],
                                value=buf_expr,
                            ),
                            st,
                        )
                    )
                    out.append(
                        ast.copy_location(
                            ast.Assign(
                                targets=[ast.Name(id=on, ctx=ast.Store())],
                                value=off_expr,
                            ),
                            st,
                        )
                    )
                    # Bounds check matching CPython struct.unpack[_from] -> ValueError.
                    chk_if = ast.If(
                        test=ast.BoolOp(
                            op=ast.Or(),
                            values=[
                                ast.Compare(
                                    left=ast.Name(id=on, ctx=ast.Load()),
                                    ops=[ast.Lt()],
                                    comparators=[ast.Constant(value=0)],
                                ),
                                ast.Compare(
                                    left=ast.BinOp(
                                        left=ast.Name(id=on, ctx=ast.Load()),
                                        op=ast.Add(),
                                        right=ast.Constant(value=total_sz),
                                    ),
                                    ops=[ast.Gt()],
                                    comparators=[
                                        ast.Call(
                                            func=ast.Name(id="len", ctx=ast.Load()),
                                            args=[ast.Name(id=bn, ctx=ast.Load())],
                                            keywords=[],
                                        )
                                    ],
                                ),
                            ],
                        ),
                        body=[
                            ast.Raise(
                                exc=ast.Call(
                                    func=ast.Name(id="ValueError", ctx=ast.Load()),
                                    args=[
                                        ast.Constant(
                                            value="unpack requires a buffer of sufficient size"
                                        )
                                    ],
                                    keywords=[],
                                ),
                                cause=None,
                            )
                        ],
                        orelse=[],
                    )
                    ast.copy_location(chk_if, st)
                    ast.fix_missing_locations(chk_if)
                    out.append(chk_if)
                    for tgt_e, (end_c, fch, foff, fsz) in zip(tgt_elts, items, strict=True):
                        start_e = ast.BinOp(
                            left=ast.Name(id=on, ctx=ast.Load()),
                            op=ast.Add(),
                            right=ast.Constant(value=foff),
                        )
                        if fch == "s":
                            end_e = ast.BinOp(
                                left=ast.Name(id=on, ctx=ast.Load()),
                                op=ast.Add(),
                                right=ast.Constant(value=foff + fsz),
                            )
                            val_e: ast.expr = ast.Subscript(
                                value=ast.Name(id=bn, ctx=ast.Load()),
                                slice=ast.Slice(lower=start_e, upper=end_e, step=None),
                                ctx=ast.Load(),
                            )
                        else:
                            val_e = ast.Subscript(
                                value=ast.Call(
                                    func=ast.Name(
                                        id="mod_struct__unpack_from", ctx=ast.Load()
                                    ),
                                    args=[
                                        ast.Constant(value=f"{end_c}{fch}"),
                                        ast.Name(id=bn, ctx=ast.Load()),
                                        start_e,
                                    ],
                                    keywords=[],
                                ),
                                slice=ast.Constant(value=0),
                                ctx=ast.Load(),
                            )
                        asg_i = ast.Assign(targets=[tgt_e], value=val_e)
                        ast.copy_location(asg_i, st)
                        ast.fix_missing_locations(asg_i)
                        out.append(asg_i)
                    continue
            out.append(st)
        return out

    tree.body = _rw_list(tree.body)


def _rewrite_timezone_utc(tree: ast.Module) -> None:
    """Rewrite `mod_datetime__timezone.utc` to `mod_datetime__UTC` in --compat mode."""

    class _Rw(ast.NodeTransformer):
        def visit_Attribute(self, node: ast.Attribute) -> ast.AST:
            self.generic_visit(node)
            if (
                node.attr == "utc"
                and isinstance(node.value, ast.Name)
                and node.value.id == "mod_datetime__timezone"
            ):
                rep = ast.Name(id="mod_datetime__UTC", ctx=node.ctx)
                return ast.copy_location(rep, node)
            return node

    _Rw().visit(tree)


def _prune_unused_typing_imports(tree: ast.Module) -> None:
    """Drop unused aliases from `from typing import ...` after compat normalization."""
    used: set[str] = set()
    for stmt in tree.body:
        if isinstance(stmt, ast.ImportFrom) and stmt.module == "typing":
            continue
        for node in ast.walk(stmt):
            if isinstance(node, ast.Name):
                used.add(node.id)
    new_body: list[ast.stmt] = []
    for stmt in tree.body:
        if isinstance(stmt, ast.ImportFrom) and stmt.level == 0 and stmt.module == "typing":
            kept = [a for a in stmt.names if (a.asname or a.name) in used]
            if not kept:
                continue
            stmt.names = kept
        new_body.append(stmt)
    tree.body = new_body


def _is_const_container_val(node: ast.expr) -> bool:
    """True for list literals or dicts containing list/dict literals of immutable scalars."""
    def _is_lit(e: ast.expr) -> bool:
        if isinstance(e, ast.Constant):
            return e.value is None or isinstance(e.value, (bool, int, float, str))
        if isinstance(e, (ast.List, ast.Tuple)):
            return all(_is_lit(el) for el in e.elts)
        if isinstance(e, ast.Dict):
            return all(
                k is not None and _is_lit(k) and _is_lit(v)
                for k, v in zip(e.keys, e.values, strict=True)
            )
        return False

    if isinstance(node, ast.List):
        return bool(node.elts) and _is_lit(node)
    if isinstance(node, ast.Dict):
        has_nested = any(isinstance(v, (ast.List, ast.Dict)) for v in node.values)
        return has_nested and _is_lit(node)
    return False


def _lower_singleton_new(tree: ast.Module) -> None:
    """Lower classic singleton `def __new__(cls, *args, **kwargs)` to a cached factory function."""
    insertions: list[tuple[int, ast.FunctionDef]] = []
    rewrites: dict[str, str] = {}
    for idx, cls in enumerate(list(tree.body)):
        if not isinstance(cls, ast.ClassDef) or _is_stdlib_mod_sym(cls.name):
            continue
        new_fn = next(
            (m for m in cls.body if isinstance(m, ast.FunctionDef) and m.name == "__new__"),
            None,
        )
        if new_fn is None or not new_fn.args.args:
            continue
        # Only drop *args / **kwargs when they are completely unread in `__new__`.
        unused_names: set[str] = set()
        if new_fn.args.vararg is not None:
            unused_names.add(new_fn.args.vararg.arg)
        if new_fn.args.kwarg is not None:
            unused_names.add(new_fn.args.kwarg.arg)
        if unused_names and any(
            isinstance(nd, ast.Name) and isinstance(nd.ctx, ast.Load) and nd.id in unused_names
            for nd in ast.walk(new_fn)
        ):
            continue
        body = [s for s in new_fn.body if not isinstance(s, ast.Global)]
        lock_expr: ast.expr | None = None
        if (
            len(body) == 1
            and isinstance(body[0], ast.With)
            and len(body[0].items) == 1
            and body[0].items[0].optional_vars is None
        ):
            lock_expr = body[0].items[0].context_expr
            body = body[0].body
        if len(body) != 2:
            continue
        if_st, ret_st = body
        if not (isinstance(if_st, ast.If) and not if_st.orelse and isinstance(ret_st, ast.Return)):
            continue
        if not (
            isinstance(if_st.test, ast.Compare)
            and isinstance(if_st.test.left, ast.Name)
            and len(if_st.test.ops) == 1
            and isinstance(if_st.test.ops[0], ast.Is)
            and len(if_st.test.comparators) == 1
            and isinstance(if_st.test.comparators[0], ast.Constant)
            and if_st.test.comparators[0].value is None
        ):
            continue
        inst_g = if_st.test.left.id
        if not (isinstance(ret_st.value, ast.Name) and ret_st.value.id == inst_g):
            continue
        has_super_new = any(
            isinstance(nd, ast.Assign)
            and len(nd.targets) == 1
            and isinstance(nd.targets[0], ast.Name)
            and nd.targets[0].id == inst_g
            and isinstance(nd.value, ast.Call)
            and isinstance(nd.value.func, ast.Attribute)
            and nd.value.func.attr == "__new__"
            for nd in if_st.body
        )
        if not has_super_new:
            continue
        init_flags: set[str] = {
            nd.targets[0].attr
            for nd in if_st.body
            if isinstance(nd, ast.Assign)
            and len(nd.targets) == 1
            and isinstance(nd.targets[0], ast.Attribute)
            and isinstance(nd.targets[0].value, ast.Name)
            and nd.targets[0].value.id == inst_g
            and isinstance(nd.value, ast.Constant)
            and nd.value.value is False
        }
        init_fn = next(
            (m for m in cls.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
            None,
        )
        if init_fn is not None and init_flags and init_fn.body:
            first = init_fn.body[0]
            if (
                isinstance(first, ast.If)
                and not first.orelse
                and isinstance(first.test, ast.Attribute)
                and isinstance(first.test.value, ast.Name)
                and first.test.value.id == "self"
                and first.test.attr in init_flags
                and len(first.body) == 1
                and isinstance(first.body[0], ast.Return)
                and first.body[0].value is None
            ):
                init_fn.body = init_fn.body[1:] or [ast.Pass()]

        cls.body.remove(new_fn)
        factory_name = f"_singleton_{cls.name}"
        rewrites[cls.name] = factory_name
        init_args: list[ast.arg] = []
        init_defaults: list[ast.expr] = []
        call_args: list[ast.expr] = []
        if init_fn is not None and len(init_fn.args.args) > 1:
            init_args = [copy.deepcopy(a) for a in init_fn.args.args[1:]]
            init_defaults = [copy.deepcopy(d) for d in init_fn.args.defaults]
            call_args = [ast.Name(a.arg, ast.Load()) for a in init_args]
        gnames = [inst_g]
        if isinstance(lock_expr, ast.Name) and lock_expr.id not in gnames:
            gnames.append(lock_expr.id)
        inner_stmts: list[ast.stmt] = [
            ast.AnnAssign(
                target=ast.Name("_cur", ast.Store()),
                annotation=ast.BinOp(
                    left=ast.Name(cls.name, ast.Load()),
                    op=ast.BitOr(),
                    right=ast.Constant(None),
                ),
                value=ast.Name(inst_g, ast.Load()),
                simple=1,
            ),
            ast.If(
                test=ast.Compare(
                    left=ast.Name("_cur", ast.Load()),
                    ops=[ast.Is()],
                    comparators=[ast.Constant(None)],
                ),
                body=[
                    ast.AnnAssign(
                        target=ast.Name("_obj", ast.Store()),
                        annotation=ast.Name(cls.name, ast.Load()),
                        value=ast.Call(
                            func=ast.Name(cls.name, ast.Load()),
                            args=call_args,
                            keywords=[],
                        ),
                        simple=1,
                    ),
                    ast.Assign(
                        targets=[ast.Name(inst_g, ast.Store())],
                        value=ast.Name("_obj", ast.Load()),
                    ),
                    ast.Return(value=ast.Name("_obj", ast.Load())),
                ],
                orelse=[],
            ),
            ast.Return(value=ast.Name("_cur", ast.Load())),
        ]
        f_body: list[ast.stmt] = [ast.Global(names=sorted(gnames))]
        if lock_expr is not None:
            f_body.append(
                ast.With(
                    items=[ast.withitem(context_expr=copy.deepcopy(lock_expr), optional_vars=None)],
                    body=inner_stmts,
                )
            )
        else:
            f_body.extend(inner_stmts)
        factory = ast.FunctionDef(
            name=factory_name,
            args=ast.arguments(
                posonlyargs=[],
                args=init_args,
                vararg=None,
                kwonlyargs=[],
                kw_defaults=[],
                kwarg=None,
                defaults=init_defaults,
            ),
            body=f_body,
            decorator_list=[],
            returns=ast.Name(cls.name, ast.Load()),
        )
        ast.copy_location(factory, new_fn)
        ast.fix_missing_locations(factory)
        insertions.append((idx + 1, factory))

    if not rewrites:
        return
    for pos, fn in reversed(insertions):
        tree.body.insert(pos, fn)
    factory_names = set(rewrites.values())

    class _CtorRw(ast.NodeTransformer):
        def __init__(self) -> None:
            self._skip = False

        def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
            prev = self._skip
            if node.name in factory_names:
                self._skip = True
            res = self.generic_visit(node)
            self._skip = prev
            return res

        def visit_Call(self, node: ast.Call) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if (
                not self._skip
                and isinstance(node.func, ast.Name)
                and node.func.id in rewrites
            ):
                node.func = ast.copy_location(
                    ast.Name(rewrites[node.func.id], ast.Load()), node.func
                )
            return node

    _CtorRw().visit(tree)


def _hoist_class_compiled_regexes(tree: ast.Module) -> None:
    """Move class-level `PAT = re.compile(...)` constants into `__init__` as `self.PAT`."""
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef) or _is_stdlib_mod_sym(cls.name):
            continue
        moved: list[ast.Assign] = []
        keep: list[ast.stmt] = []
        for mem in cls.body:
            if (
                isinstance(mem, ast.Assign)
                and len(mem.targets) == 1
                and isinstance(mem.targets[0], ast.Name)
                and isinstance(mem.value, ast.Call)
                and (
                    (
                        isinstance(mem.value.func, ast.Name)
                        and mem.value.func.id in ("mod_re__compile", "compile")
                    )
                    or (
                        isinstance(mem.value.func, ast.Attribute)
                        and isinstance(mem.value.func.value, ast.Name)
                        and mem.value.func.value.id in ("re", "mod_re")
                        and mem.value.func.attr == "compile"
                    )
                )
            ):
                moved.append(mem)
                continue
            keep.append(mem)
        if not moved:
            continue
        cls.body = keep
        init_fn = next(
            (m for m in cls.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
            None,
        )
        stmts_init: list[ast.stmt] = [
            ast.copy_location(
                ast.Assign(
                    targets=[
                        ast.Attribute(
                            value=ast.Name(id="self", ctx=ast.Load()),
                            attr=m.targets[0].id,  # type: ignore[attr-defined]
                            ctx=ast.Store(),
                        )
                    ],
                    value=m.value,
                ),
                m,
            )
            for m in moved
        ]
        if init_fn is not None:
            init_fn.body[0:0] = stmts_init
        else:
            cls.body.insert(
                0,
                ast.FunctionDef(
                    name="__init__",
                    args=ast.arguments(
                        posonlyargs=[],
                        args=[ast.arg(arg="self")],
                        vararg=None,
                        kwonlyargs=[],
                        kw_defaults=[],
                        kwarg=None,
                        defaults=[],
                    ),
                    body=stmts_init,
                    decorator_list=[],
                    returns=ast.Constant(None),
                ),
            )


def _hoist_const_container_cls_attrs(tree: ast.Module) -> None:
    """Hoist read-only class list / nested-dict constants to module globals in `--compat`."""
    mod_const_dicts: dict[str, dict[str, ast.Constant]] = {}
    for top in tree.body:
        t_name: str | None = None
        t_val: ast.expr | None = None
        if (
            isinstance(top, ast.Assign)
            and len(top.targets) == 1
            and isinstance(top.targets[0], ast.Name)
        ):
            t_name = top.targets[0].id
            t_val = top.value
        elif (
            isinstance(top, ast.AnnAssign)
            and isinstance(top.target, ast.Name)
            and top.value is not None
        ):
            t_name = top.target.id
            t_val = top.value
        if t_name is not None and isinstance(t_val, ast.Dict):
            cmap: dict[str, ast.Constant] = {}
            ok = True
            for k, v in zip(t_val.keys, t_val.values, strict=True):
                if (
                    isinstance(k, ast.Constant)
                    and isinstance(k.value, str)
                    and isinstance(v, ast.Constant)
                    and isinstance(v.value, (bool, int, float, str))
                ):
                    cmap[k.value] = v
                else:
                    ok = False
                    break
            if ok and cmap:
                mod_const_dicts[t_name] = cmap

    def _fold_theme_subscripts(expr: ast.expr) -> ast.expr:
        class _SubFold(ast.NodeTransformer):
            def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
                if (
                    isinstance(node.value, ast.Name)
                    and node.value.id in mod_const_dicts
                    and isinstance(node.slice, ast.Constant)
                    and isinstance(node.slice.value, str)
                    and node.slice.value in mod_const_dicts[node.value.id]
                ):
                    return ast.copy_location(
                        copy.deepcopy(mod_const_dicts[node.value.id][node.slice.value]), node
                    )
                return self.generic_visit(node)

        res = _SubFold().visit(copy.deepcopy(expr))
        assert isinstance(res, ast.expr)
        return res

    new_globals_by_cls: dict[str, list[ast.stmt]] = {}
    repls: dict[tuple[str, str], str] = {}

    def _is_pure_re_call(e: ast.expr) -> bool:
        return isinstance(e, ast.Call) and (
            (isinstance(e.func, ast.Name) and e.func.id == "mod_re__compile")
            or (
                isinstance(e.func, ast.Attribute)
                and e.func.attr == "compile"
                and isinstance(e.func.value, ast.Name)
                and e.func.value.id == "re"
            )
        )

    def _is_hoistable_container(e: ast.expr) -> bool:
        if isinstance(e, ast.Set):
            return bool(e.elts) and all(isinstance(el, ast.Constant) for el in e.elts)
        if isinstance(e, ast.List) and e.elts:
            return all(
                isinstance(el, ast.Tuple)
                and any(_is_pure_re_call(sub) for sub in el.elts)
                for el in e.elts
            )
        return False

    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        if any(isinstance(d, ast.Name) and d.id == "dataclass" for d in cls.decorator_list):
            continue
        kept_body: list[ast.stmt] = []
        for mem in cls.body:
            if (
                isinstance(mem, ast.Assign)
                and len(mem.targets) == 1
                and isinstance(mem.targets[0], ast.Name)
                and isinstance(mem.value, (ast.List, ast.Dict, ast.Set))
            ):
                folded_val = (
                    _fold_theme_subscripts(mem.value)
                    if mod_const_dicts and not isinstance(mem.value, ast.Set)
                    else mem.value
                )
                is_hoist = (
                    _is_hoistable_container(folded_val)
                    or _is_const_container_val(folded_val)
                    or (
                        isinstance(folded_val, ast.Dict)
                        and bool(folded_val.keys)
                        and all(
                            k is not None
                            and isinstance(k, ast.Constant)
                            and (
                                isinstance(v, (ast.Tuple, ast.List, ast.Dict))
                                and _is_const_container_val(
                                    ast.List(elts=[v], ctx=ast.Load())
                                )
                            )
                            for k, v in zip(folded_val.keys, folded_val.values, strict=True)
                        )
                    )
                )
                if is_hoist:
                    aname = mem.targets[0].id
                    gname = f"_clsconst_{cls.name}_{aname}"
                    repls[(cls.name, aname)] = gname
                    g_st = ast.Assign(targets=[ast.Name(gname, ast.Store())], value=folded_val)
                    ast.copy_location(g_st, mem)
                    ast.fix_missing_locations(g_st)
                    new_globals_by_cls.setdefault(cls.name, []).append(g_st)
                    continue
            kept_body.append(mem)
        if kept_body:
            cls.body = kept_body
        else:
            cls.body = [ast.Pass()]
    if not repls:
        return

    class _ClsConstRewriter(ast.NodeTransformer):
        def __init__(self) -> None:
            self._cur_cls: str | None = None
            self._cur_self: str | None = None
            self._shadowed: set[tuple[str, str]] = set()

        def visit_ClassDef(self, node: ast.ClassDef) -> ast.AST:
            prev_cls = self._cur_cls
            self._cur_cls = node.name
            for mem in node.body:
                if isinstance(mem, ast.FunctionDef) and mem.args.args:
                    s_nm = mem.args.args[0].arg
                    for sub in ast.walk(mem):
                        if (
                            isinstance(sub, ast.Attribute)
                            and isinstance(sub.ctx, ast.Store)
                            and isinstance(sub.value, ast.Name)
                            and sub.value.id == s_nm
                        ):
                            self._shadowed.add((node.name, sub.attr))
            self.generic_visit(node)
            self._cur_cls = prev_cls
            return node

        def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
            prev_self = self._cur_self
            self._cur_self = (
                node.args.args[0].arg
                if self._cur_cls is not None and node.args.args
                else None
            )
            self.generic_visit(node)
            self._cur_self = prev_self
            return node

        def visit_Attribute(self, node: ast.Attribute) -> ast.AST:
            self.generic_visit(node)
            if isinstance(node.ctx, ast.Load) and isinstance(node.value, ast.Name):
                if (node.value.id, node.attr) in repls:
                    return ast.copy_location(
                        ast.Name(repls[(node.value.id, node.attr)], ast.Load()), node
                    )
                if (
                    self._cur_cls is not None
                    and self._cur_self is not None
                    and node.value.id == self._cur_self
                    and (self._cur_cls, node.attr) in repls
                    and (self._cur_cls, node.attr) not in self._shadowed
                ):
                    return ast.copy_location(
                        ast.Name(repls[(self._cur_cls, node.attr)], ast.Load()), node
                    )
            return node

    rw = _ClsConstRewriter()
    new_body: list[ast.stmt] = []
    for st in tree.body:
        if isinstance(st, ast.ClassDef) and st.name in new_globals_by_cls:
            new_body.extend(new_globals_by_cls[st.name])
        new_body.append(rw.visit(st))
    tree.body = new_body


def _extract_dc_bool_kwargs(val: ast.expr) -> list[ast.keyword] | None:
    """Extract constant boolean dataclass kwargs from a dict literal or py-version IfExp."""
    target = val
    if isinstance(val, ast.IfExp) and isinstance(val.body, ast.Dict):
        # pyfasmc targets Python >= 3.11; resolve `{"slots": True} if sys.version_info >= ...`.
        target = val.body
    if not isinstance(target, ast.Dict):
        return None
    kws: list[ast.keyword] = []
    for k, v in zip(target.keys, target.values, strict=True):
        if (
            isinstance(k, ast.Constant)
            and k.value in ("frozen", "slots")
            and isinstance(v, ast.Constant)
            and isinstance(v.value, bool)
        ):
            kws.append(ast.keyword(arg=k.value, value=ast.Constant(v.value)))
        else:
            return None
    return kws


def _normalize_dataclass_kwargs_decorators(tree: ast.Module) -> None:
    """Expand `@dataclass(**var)` where `var` is a known slots/frozen kwargs dict."""
    kw_defs: dict[str, tuple[ast.Assign, list[ast.keyword]]] = {}
    for st in tree.body:
        if (
            isinstance(st, ast.Assign)
            and len(st.targets) == 1
            and isinstance(st.targets[0], ast.Name)
        ):
            kws = _extract_dc_bool_kwargs(st.value)
            if kws is not None:
                kw_defs[st.targets[0].id] = (st, kws)
    if not kw_defs:
        return
    used_vars: set[str] = set()
    for st in tree.body:
        if not isinstance(st, ast.ClassDef):
            continue
        for dec in st.decorator_list:
            if (
                isinstance(dec, ast.Call)
                and isinstance(dec.func, ast.Name)
                and dec.func.id == "dataclass"
                and not dec.args
            ):
                new_kws: list[ast.keyword] = []
                changed = False
                for kw in dec.keywords:
                    if (
                        kw.arg is None
                        and isinstance(kw.value, ast.Name)
                        and kw.value.id in kw_defs
                    ):
                        used_vars.add(kw.value.id)
                        new_kws.extend(copy.deepcopy(kw_defs[kw.value.id][1]))
                        changed = True
                    else:
                        new_kws.append(kw)
                if changed:
                    dec.keywords = new_kws
    if not used_vars:
        return
    # Remove dead kwargs helper dicts only when no remaining references exist.
    remaining: set[str] = set()
    dead_nodes = {kw_defs[v][0] for v in used_vars}
    for st in tree.body:
        if st in dead_nodes:
            continue
        for nd in ast.walk(st):
            if isinstance(nd, ast.Name) and nd.id in used_vars:
                remaining.add(nd.id)
    drop = {kw_defs[v][0] for v in used_vars if v not in remaining}
    if drop:
        tree.body = [st for st in tree.body if st not in drop]


def _own_nodes(stmts: list[ast.stmt]) -> list[ast.AST]:
    """Return AST nodes owned by a function body, excluding nested defs and classes."""
    out: list[ast.AST] = []
    stack: list[ast.AST] = list(stmts)
    while stack:
        nd = stack.pop()
        out.append(nd)
        if isinstance(nd, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        stack.extend(ast.iter_child_nodes(nd))
    return out


def _infer_yield_elem_ann(
    fn: ast.FunctionDef, cls_fields: dict[str, ast.expr]
) -> ast.expr | None:
    """Return element type annotation for a simple statement-yield generator function."""
    if isinstance(fn.returns, ast.Subscript) and isinstance(fn.returns.value, ast.Name):
        if fn.returns.value.id in ("Iterator", "Iterable"):
            return copy.deepcopy(fn.returns.slice)
        if (
            fn.returns.value.id == "Generator"
            and isinstance(fn.returns.slice, ast.Tuple)
            and fn.returns.slice.elts
        ):
            return copy.deepcopy(fn.returns.slice.elts[0])
    if fn.returns is not None:
        return None
    own = _own_nodes(fn.body)
    yield_vals = [nd.value for nd in own if isinstance(nd, ast.Yield) and nd.value is not None]
    if not yield_vals or any(isinstance(nd, ast.YieldFrom) for nd in own):
        return None
    # Collect simple local/field type hints inside fn.
    local_anns: dict[str, ast.expr] = {}
    for arg in fn.args.args:
        if arg.annotation is not None:
            local_anns[arg.arg] = arg.annotation
    for nd in own:
        if isinstance(nd, ast.AnnAssign) and isinstance(nd.target, ast.Name):
            local_anns[nd.target.id] = nd.annotation

    def _guess_expr(e: ast.expr) -> str | None:
        if isinstance(e, ast.Constant):
            if isinstance(e.value, bool):
                return "bool"
            if isinstance(e.value, int):
                return "int"
            if isinstance(e.value, float):
                return "float"
            if isinstance(e.value, str):
                return "str"
            return None
        if isinstance(e, ast.Name) and e.id in local_anns:
            ann = local_anns[e.id]
            return ann.id if isinstance(ann, ast.Name) else None
        if (
            isinstance(e, ast.Attribute)
            and isinstance(e.value, ast.Name)
            and e.value.id == "self"
            and e.attr in cls_fields
        ):
            f_ann = cls_fields[e.attr]
            return f_ann.id if isinstance(f_ann, ast.Name) else None
        return None

    types = {_guess_expr(v) for v in yield_vals}
    if len(types) == 1:
        t_only = next(iter(types))
        if t_only is not None:
            return ast.Name(t_only, ast.Load())
    if types == {"int", "float"}:
        return ast.Name("float", ast.Load())
    return None


class _IterToListTransformer(ast.NodeTransformer):
    """Rewrite standalone `iter(seq)` into `list(seq)`, leaving `next(iter(seq))` intact."""

    def visit_Call(self, node: ast.Call) -> ast.AST:
        if (
            isinstance(node.func, ast.Name)
            and node.func.id == "next"
            and node.args
            and isinstance(node.args[0], ast.Call)
            and isinstance(node.args[0].func, ast.Name)
            and node.args[0].func.id == "iter"
            and len(node.args[0].args) == 1
            and not node.args[0].keywords
        ):
            iter_call = node.args[0]
            iter_call.args[0] = self.visit(iter_call.args[0])
            node.args = [iter_call, *(self.visit(a) for a in node.args[1:])]
            node.keywords = [self.visit(k) for k in node.keywords]
            return node
        node = self.generic_visit(node)  # type: ignore[assignment]
        if (
            isinstance(node.func, ast.Name)
            and node.func.id == "iter"
            and len(node.args) == 1
            and not node.keywords
        ):
            node.func = ast.copy_location(ast.Name("list", ast.Load()), node.func)
        return node


def _lower_simple_generators(tree: ast.Module) -> None:
    """Lower finite `yield`/`yield from` generators (incl. nested + nonlocal) in `--compat`."""
    gen_counter = [0]
    yf_counter = [0]

    def _is_infinite_while(node: ast.While) -> bool:
        return isinstance(node.test, ast.Constant) and bool(node.test.value)

    def _rewrite_fn(fn: ast.FunctionDef, cls_fields: dict[str, ast.expr]) -> None:
        own = _own_nodes(fn.body)
        has_yield = False
        unsafe = False
        all_yield_nodes = 0
        all_yield_stmts = 0
        for nd in own:
            if isinstance(nd, ast.While) and _is_infinite_while(nd):
                unsafe = True
            elif isinstance(nd, ast.Yield):
                all_yield_nodes += 1
                if nd.value is None:
                    unsafe = True
                has_yield = True
            elif isinstance(nd, ast.YieldFrom):
                all_yield_nodes += 1
                has_yield = True
            elif isinstance(nd, ast.Expr) and isinstance(nd.value, (ast.Yield, ast.YieldFrom)):
                all_yield_stmts += 1
            elif isinstance(nd, ast.Return) and nd.value is not None:
                unsafe = True
        if not has_yield or unsafe or all_yield_nodes != all_yield_stmts:
            return
        elem_ann = _infer_yield_elem_ann(fn, cls_fields)
        if elem_ann is None and isinstance(fn.returns, ast.Subscript) and isinstance(
            fn.returns.value, ast.Name
        ) and fn.returns.value.id in ("Iterator", "Iterable", "Generator"):
            return

        out_name = f"_gen_out_{gen_counter[0]}"
        gen_counter[0] += 1

        def _rw_stmts(stmts: list[ast.stmt]) -> list[ast.stmt]:
            res: list[ast.stmt] = []
            for s in stmts:
                if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    res.append(s)
                    continue
                if isinstance(s, ast.Expr) and isinstance(s.value, ast.Yield):
                    assert s.value.value is not None
                    app = ast.Expr(
                        ast.Call(
                            func=ast.Attribute(
                                ast.Name(out_name, ast.Load()), "append", ast.Load()
                            ),
                            args=[s.value.value],
                            keywords=[],
                        )
                    )
                    ast.copy_location(app, s)
                    ast.fix_missing_locations(app)
                    res.append(app)
                    continue
                if isinstance(s, ast.Expr) and isinstance(s.value, ast.YieldFrom):
                    yf_var = f"_yf_i{yf_counter[0]}"
                    yf_counter[0] += 1
                    loop = ast.For(
                        target=ast.Name(yf_var, ast.Store()),
                        iter=s.value.value,
                        body=[
                            ast.Expr(
                                ast.Call(
                                    func=ast.Attribute(
                                        ast.Name(out_name, ast.Load()), "append", ast.Load()
                                    ),
                                    args=[ast.Name(yf_var, ast.Load())],
                                    keywords=[],
                                )
                            )
                        ],
                        orelse=[],
                    )
                    ast.copy_location(loop, s)
                    ast.fix_missing_locations(loop)
                    res.append(loop)
                    continue
                if isinstance(s, ast.Return) and s.value is None:
                    ret_s = ast.Return(ast.Name(out_name, ast.Load()))
                    ast.copy_location(ret_s, s)
                    ast.fix_missing_locations(ret_s)
                    res.append(ret_s)
                    continue
                if isinstance(s, (ast.If, ast.For, ast.While)):
                    s.body = _rw_stmts(s.body)
                    s.orelse = _rw_stmts(s.orelse)
                elif isinstance(s, ast.With):
                    s.body = _rw_stmts(s.body)
                elif isinstance(s, ast.Try):
                    s.body = _rw_stmts(s.body)
                    for h in s.handlers:
                        h.body = _rw_stmts(h.body)
                    s.orelse = _rw_stmts(s.orelse)
                    s.finalbody = _rw_stmts(s.finalbody)
                res.append(s)
            return res

        init_out: ast.stmt
        if elem_ann is not None:
            init_out = ast.AnnAssign(
                target=ast.Name(out_name, ast.Store()),
                annotation=ast.Subscript(
                    ast.Name("list", ast.Load()), copy.deepcopy(elem_ann), ast.Load()
                ),
                value=ast.List(elts=[], ctx=ast.Load()),
                simple=1,
            )
            fn.returns = ast.Subscript(ast.Name("list", ast.Load()), elem_ann, ast.Load())
            ast.fix_missing_locations(fn.returns)
        else:
            init_out = ast.Assign(
                targets=[ast.Name(out_name, ast.Store())],
                value=ast.List(elts=[], ctx=ast.Load()),
            )
            if isinstance(fn.returns, ast.Name) and fn.returns.id in (
                "Iterator",
                "Iterable",
                "Generator",
            ):
                fn.returns = None
        final_ret = ast.Return(ast.Name(out_name, ast.Load()))
        ast.copy_location(init_out, fn)
        ast.copy_location(final_ret, fn)
        ast.fix_missing_locations(init_out)
        ast.fix_missing_locations(final_ret)
        new_body = _rw_stmts(fn.body)
        insert_at = 0
        while insert_at < len(new_body):
            hdr_s = new_body[insert_at]
            if (
                (
                    insert_at == 0
                    and isinstance(hdr_s, ast.Expr)
                    and isinstance(hdr_s.value, ast.Constant)
                    and isinstance(hdr_s.value.value, str)
                )
                or isinstance(hdr_s, (ast.Nonlocal, ast.Global))
            ):
                insert_at += 1
            else:
                break
        fn.body = [*new_body[:insert_at], init_out, *new_body[insert_at:], final_ret]

    def _walk_stmts(stmts: list[ast.stmt], cls_fields: dict[str, ast.expr]) -> None:
        for st in stmts:
            if isinstance(st, ast.FunctionDef):
                _rewrite_fn(st, cls_fields)
                _walk_stmts(st.body, {})
            elif isinstance(st, ast.ClassDef):
                cfields: dict[str, ast.expr] = {}
                for mem in st.body:
                    if isinstance(mem, ast.AnnAssign) and isinstance(mem.target, ast.Name):
                        cfields[mem.target.id] = mem.annotation
                _walk_stmts(st.body, cfields)
            elif isinstance(st, (ast.If, ast.For, ast.While)):
                _walk_stmts(st.body, cls_fields)
                _walk_stmts(st.orelse, cls_fields)
            elif isinstance(st, ast.With):
                _walk_stmts(st.body, cls_fields)
            elif isinstance(st, ast.Try):
                _walk_stmts(st.body, cls_fields)
                for h in st.handlers:
                    _walk_stmts(h.body, cls_fields)
                _walk_stmts(st.orelse, cls_fields)
                _walk_stmts(st.finalbody, cls_fields)

    _walk_stmts(tree.body, {})
    _IterToListTransformer().visit(tree)
    ast.fix_missing_locations(tree)


def _strip_super_forwarding_kwargs(tree: ast.Module) -> None:
    """In --compat, materialize or drop `**kwargs` forwarded only to `super().__init__`."""
    cls_map = {st.name: st for st in tree.body if isinstance(st, ast.ClassDef)}
    call_kws: dict[str, set[str]] = {}
    for nd in ast.walk(tree):
        if isinstance(nd, ast.Call) and isinstance(nd.func, ast.Name) and nd.func.id in cls_map:
            kws_s = call_kws.setdefault(nd.func.id, set())
            for kw in nd.keywords:
                if kw.arg is not None:
                    kws_s.add(kw.arg)

    def _base_init_param(
        cls_def: ast.ClassDef, pname: str
    ) -> tuple[ast.arg, ast.expr] | None:
        cur: ast.ClassDef | None = cls_def
        seen: set[str] = set()
        while cur is not None and cur.name not in seen:
            seen.add(cur.name)
            base_nm = (
                cur.bases[0].id
                if cur.bases and isinstance(cur.bases[0], ast.Name)
                else None
            )
            cur = cls_map.get(base_nm) if base_nm is not None else None
            if cur is None:
                return None
            b_init = next(
                (m for m in cur.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
                None,
            )
            if b_init is None:
                continue
            p_args = b_init.args.args
            d_off = len(p_args) - len(b_init.args.defaults)
            for idx, arg in enumerate(p_args):
                if arg.arg == pname and idx >= d_off:
                    return arg, b_init.args.defaults[idx - d_off]
        return None

    for st in tree.body:
        if not isinstance(st, ast.ClassDef):
            continue
        for mem in st.body:
            if not isinstance(mem, ast.FunctionDef) or mem.name != "__init__":
                continue
            kw_arg = mem.args.kwarg
            if kw_arg is None:
                continue
            kw_name = kw_arg.arg
            forward_calls: list[ast.Call] = []
            upd_stmts: list[ast.Expr] = []
            upd_dict_names: set[str] = set()
            refs_total = 0
            for nd in ast.walk(mem):
                if isinstance(nd, ast.Name) and nd.id == kw_name:
                    refs_total += 1
                elif (
                    isinstance(nd, ast.Expr)
                    and isinstance(nd.value, ast.Call)
                    and isinstance(nd.value.func, ast.Attribute)
                    and nd.value.func.attr == "update"
                    and isinstance(nd.value.func.value, ast.Name)
                    and len(nd.value.args) == 1
                    and not nd.value.keywords
                    and isinstance(nd.value.args[0], ast.Name)
                    and nd.value.args[0].id == kw_name
                ):
                    upd_stmts.append(nd)
                    upd_dict_names.add(nd.value.func.value.id)
                elif (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Attribute)
                    and nd.func.attr == "__init__"
                    and isinstance(nd.func.value, ast.Call)
                    and isinstance(nd.func.value.func, ast.Name)
                    and nd.func.value.func.id == "super"
                    and any(
                        kw.arg is None
                        and isinstance(kw.value, ast.Name)
                        and kw.value.id == kw_name
                        for kw in nd.keywords
                    )
                ):
                    forward_calls.append(nd)
            fwd_refs = sum(
                1
                for c in forward_calls
                for kw in c.keywords
                if kw.arg is None
                and isinstance(kw.value, ast.Name)
                and kw.value.id == kw_name
            )
            upd_refs = len(upd_stmts)
            if (fwd_refs + upd_refs) > 0 and refs_total == (fwd_refs + upd_refs):
                # Validate every `d.update(kwargs)` dict feeds a `super().__init__(..., **d)`.
                if upd_stmts:
                    super_dict_ok = all(
                        any(
                            isinstance(nd, ast.Call)
                            and isinstance(nd.func, ast.Attribute)
                            and nd.func.attr == "__init__"
                            and isinstance(nd.func.value, ast.Call)
                            and isinstance(nd.func.value.func, ast.Name)
                            and nd.func.value.func.id == "super"
                            and any(
                                kw.arg is None
                                and isinstance(kw.value, ast.Name)
                                and kw.value.id == dn
                                for kw in nd.keywords
                            )
                            for nd in ast.walk(mem)
                        )
                        for dn in upd_dict_names
                    )
                    if not super_dict_ok:
                        continue
                existing_p = {
                    a.arg for a in (*mem.args.posonlyargs, *mem.args.args, *mem.args.kwonlyargs)
                }
                super_explicit = {
                    kw.arg for c in forward_calls for kw in c.keywords if kw.arg is not None
                }
                mem.args.kwarg = None
                if upd_stmts:
                    drop_ids = {id(u) for u in upd_stmts}

                    def _drop_upd(
                        stmts_u: list[ast.stmt], _di: set[int] = drop_ids
                    ) -> list[ast.stmt]:
                        out_u: list[ast.stmt] = []
                        for su in stmts_u:
                            if id(su) in _di:
                                continue
                            if isinstance(su, (ast.If, ast.For, ast.While)):
                                su.body = _drop_upd(su.body)
                                su.orelse = _drop_upd(su.orelse)
                            elif isinstance(su, ast.With):
                                su.body = _drop_upd(su.body)
                            elif isinstance(su, ast.Try):
                                su.body = _drop_upd(su.body)
                                for hu in su.handlers:
                                    hu.body = _drop_upd(hu.body)
                                su.orelse = _drop_upd(su.orelse)
                                su.finalbody = _drop_upd(su.finalbody)
                            out_u.append(su)
                        return out_u

                    mem.body = _drop_upd(mem.body)
                for c in forward_calls:
                    c.keywords = [
                        kw
                        for kw in c.keywords
                        if not (
                            kw.arg is None
                            and isinstance(kw.value, ast.Name)
                            and kw.value.id == kw_name
                        )
                    ]
                dict_assigned_keys: set[str] = set()
                if upd_dict_names:
                    for nd in ast.walk(mem):
                        if (
                            isinstance(nd, ast.Assign)
                            and len(nd.targets) == 1
                            and isinstance(nd.targets[0], ast.Subscript)
                            and isinstance(nd.targets[0].value, ast.Name)
                            and nd.targets[0].value.id in upd_dict_names
                            and isinstance(nd.targets[0].slice, ast.Constant)
                            and isinstance(nd.targets[0].slice.value, str)
                        ):
                            dict_assigned_keys.add(nd.targets[0].slice.value)
                        elif (
                            isinstance(nd, ast.Assign)
                            and len(nd.targets) == 1
                            and isinstance(nd.targets[0], ast.Name)
                            and nd.targets[0].id in upd_dict_names
                            and isinstance(nd.value, ast.Dict)
                        ):
                            for dk in nd.value.keys:
                                if isinstance(dk, ast.Constant) and isinstance(dk.value, str):
                                    dict_assigned_keys.add(dk.value)
                for kw_nm in sorted(call_kws.get(st.name, ())):
                    if (
                        kw_nm in existing_p
                        or kw_nm in super_explicit
                        or kw_nm in dict_assigned_keys
                    ):
                        continue
                    found = _base_init_param(st, kw_nm)
                    if found is None:
                        continue
                    b_arg, b_def = found
                    mem.args.args.append(
                        ast.arg(
                            arg=kw_nm,
                            annotation=copy.deepcopy(b_arg.annotation)
                            if b_arg.annotation is not None
                            else None,
                        )
                    )
                    mem.args.defaults.append(copy.deepcopy(b_def))
                    for c in forward_calls:
                        c.keywords.append(
                            ast.keyword(arg=kw_nm, value=ast.Name(id=kw_nm, ctx=ast.Load()))
                        )
                    if not forward_calls and upd_dict_names:
                        dn_first = next(iter(sorted(upd_dict_names)))
                        mem.body.insert(
                            0,
                            ast.Assign(
                                targets=[
                                    ast.Subscript(
                                        value=ast.Name(id=dn_first, ctx=ast.Load()),
                                        slice=ast.Constant(value=kw_nm),
                                        ctx=ast.Store(),
                                    )
                                ],
                                value=ast.Name(id=kw_nm, ctx=ast.Load()),
                            ),
                        )
                ast.fix_missing_locations(mem)


def _expand_local_kwargs_dict_calls(tree: ast.Module) -> None:
    """In --compat, unpack local const-keyed `d` dicts passed via `callee(..., **d)`."""
    counter = [0]

    def _infer_cond_default(key: str, vals: list[ast.expr], anns: dict[str, ast.expr]) -> ast.expr:
        if key == "compresslevel":
            return ast.Constant(value=-1)
        for v in vals:
            if isinstance(v, ast.Constant):
                if isinstance(v.value, bool):
                    return ast.Constant(value=False)
                if isinstance(v.value, int):
                    return ast.Constant(value=0)
                if isinstance(v.value, float):
                    return ast.Constant(value=0.0)
                if isinstance(v.value, str):
                    return ast.Constant(value="")
            elif isinstance(v, ast.Name) and v.id in anns:
                ann_s = ast.unparse(anns[v.id])
                if ann_s in ("int", "Optional[int]", "int | None"):
                    return ast.Constant(value=0)
                if ann_s in ("float", "Optional[float]", "float | None"):
                    return ast.Constant(value=0.0)
                if ann_s in ("bool", "Optional[bool]", "bool | None"):
                    return ast.Constant(value=False)
                if ann_s in ("str", "Optional[str]", "str | None"):
                    return ast.Constant(value="")
        return ast.Constant(value="")

    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        pnames = {a.arg for a in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs)}
        if fn.args.vararg is not None:
            pnames.add(fn.args.vararg.arg)
        if fn.args.kwarg is not None:
            pnames.add(fn.args.kwarg.arg)
        local_anns: dict[str, ast.expr] = {}
        for a in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs):
            if a.annotation is not None:
                local_anns[a.arg] = a.annotation
        for nd in ast.walk(fn):
            if isinstance(nd, ast.AnnAssign) and isinstance(nd.target, ast.Name):
                local_anns[nd.target.id] = nd.annotation

        inits: dict[str, tuple[ast.stmt, dict[str, ast.expr]]] = {}
        sub_assigns: dict[str, dict[str, list[ast.expr]]] = {}
        star_calls: dict[str, list[ast.Call]] = {}
        bad_vars: set[str] = set(pnames)
        allowed_load_ids: dict[str, set[int]] = {}

        for nd in ast.walk(fn):
            if isinstance(nd, ast.Assign) and len(nd.targets) == 1:
                t = nd.targets[0]
                if isinstance(t, ast.Name):
                    if (
                        isinstance(nd.value, ast.Dict)
                        and all(
                            isinstance(k, ast.Constant) and isinstance(k.value, str)
                            for k in nd.value.keys
                        )
                    ):
                        if t.id in inits:
                            bad_vars.add(t.id)
                        else:
                            kv = {
                                str(k.value): v
                                for k, v in zip(nd.value.keys, nd.value.values, strict=True)
                                if isinstance(k, ast.Constant) and isinstance(k.value, str)
                            }
                            inits[t.id] = (nd, kv)
                    else:
                        bad_vars.add(t.id)
                elif (
                    isinstance(t, ast.Subscript)
                    and isinstance(t.value, ast.Name)
                    and isinstance(t.slice, ast.Constant)
                    and isinstance(t.slice.value, str)
                ):
                    sub_assigns.setdefault(t.value.id, {}).setdefault(t.slice.value, []).append(
                        nd.value
                    )
                    allowed_load_ids.setdefault(t.value.id, set()).add(id(t.value))
                elif isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name):
                    bad_vars.add(t.value.id)
            elif isinstance(nd, ast.AnnAssign) and isinstance(nd.target, ast.Name):
                if (
                    nd.value is not None
                    and isinstance(nd.value, ast.Dict)
                    and all(
                        isinstance(k, ast.Constant) and isinstance(k.value, str)
                        for k in nd.value.keys
                    )
                ):
                    if nd.target.id in inits:
                        bad_vars.add(nd.target.id)
                    else:
                        kv = {
                            str(k.value): v
                            for k, v in zip(nd.value.keys, nd.value.values, strict=True)
                            if isinstance(k, ast.Constant) and isinstance(k.value, str)
                        }
                        inits[nd.target.id] = (nd, kv)
                else:
                    bad_vars.add(nd.target.id)
            elif isinstance(nd, ast.Call):
                if isinstance(nd.func, ast.Attribute) and nd.func.attr == "tag_configure":
                    continue
                for kw in nd.keywords:
                    if kw.arg is None and isinstance(kw.value, ast.Name):
                        star_calls.setdefault(kw.value.id, []).append(nd)
                        allowed_load_ids.setdefault(kw.value.id, set()).add(id(kw.value))

        candidates: dict[str, tuple[ast.stmt, dict[str, ast.expr], dict[str, str]]] = {}
        for dname, (init_st, init_kv) in inits.items():
            if dname in bad_vars or dname not in star_calls:
                continue
            cond_map = sub_assigns.get(dname, {})
            all_keys = list(dict.fromkeys([*init_kv.keys(), *cond_map.keys()]))
            if not all_keys:
                continue
            ok_ids = allowed_load_ids.get(dname, set())
            if any(
                isinstance(x, ast.Name)
                and x.id == dname
                and isinstance(x.ctx, (ast.Load, ast.Del))
                and id(x) not in ok_ids
                for x in ast.walk(fn)
            ):
                continue
            counter[0] += 1
            cid = counter[0]
            kmap = {k: f"_kw_{cid}_{k}" for k in all_keys}
            candidates[dname] = (init_st, init_kv, kmap)

        if not candidates:
            continue

        def _rw_kw_stmts(
            stmts_k: list[ast.stmt],
            _cands: dict[str, tuple[ast.stmt, dict[str, ast.expr], dict[str, str]]] = candidates,
            _subs: dict[str, dict[str, list[ast.expr]]] = sub_assigns,
            _anns: dict[str, ast.expr] = local_anns,
        ) -> list[ast.stmt]:
            out_k: list[ast.stmt] = []
            for sk in stmts_k:
                hit_init = next(
                    ((dn, info) for dn, info in _cands.items() if info[0] is sk),
                    None,
                )
                if hit_init is not None:
                    dn, (_ist, init_kv, kmap) = hit_init
                    cond_map = _subs.get(dn, {})
                    for k, vnm in kmap.items():
                        val_e = (
                            init_kv[k]
                            if k in init_kv
                            else _infer_cond_default(k, cond_map.get(k, []), _anns)
                        )
                        asg_k = ast.Assign(
                            targets=[ast.Name(id=vnm, ctx=ast.Store())],
                            value=val_e,
                        )
                        ast.copy_location(asg_k, sk)
                        out_k.append(asg_k)
                    continue
                if (
                    isinstance(sk, ast.Assign)
                    and len(sk.targets) == 1
                    and isinstance(sk.targets[0], ast.Subscript)
                    and isinstance(sk.targets[0].value, ast.Name)
                    and sk.targets[0].value.id in _cands
                    and isinstance(sk.targets[0].slice, ast.Constant)
                    and isinstance(sk.targets[0].slice.value, str)
                    and sk.targets[0].slice.value in _cands[sk.targets[0].value.id][2]
                ):
                    vnm = _cands[sk.targets[0].value.id][2][sk.targets[0].slice.value]
                    repl = ast.Assign(
                        targets=[ast.Name(id=vnm, ctx=ast.Store())],
                        value=sk.value,
                    )
                    ast.copy_location(repl, sk)
                    out_k.append(repl)
                    continue
                if isinstance(sk, (ast.If, ast.For, ast.While)):
                    sk.body = _rw_kw_stmts(sk.body)
                    sk.orelse = _rw_kw_stmts(sk.orelse)
                elif isinstance(sk, ast.With):
                    sk.body = _rw_kw_stmts(sk.body)
                elif isinstance(sk, ast.Try):
                    sk.body = _rw_kw_stmts(sk.body)
                    for hk in sk.handlers:
                        hk.body = _rw_kw_stmts(hk.body)
                    sk.orelse = _rw_kw_stmts(sk.orelse)
                    sk.finalbody = _rw_kw_stmts(sk.finalbody)
                out_k.append(sk)
            return out_k

        fn.body = _rw_kw_stmts(fn.body)
        for dname, (_ist, _ikv, kmap) in candidates.items():
            for call in star_calls[dname]:
                explicit = {kw.arg for kw in call.keywords if kw.arg is not None}
                new_kws = [
                    kw
                    for kw in call.keywords
                    if not (
                        kw.arg is None
                        and isinstance(kw.value, ast.Name)
                        and kw.value.id == dname
                    )
                ]
                for k, vnm in kmap.items():
                    if k not in explicit:
                        new_kws.append(
                            ast.keyword(arg=k, value=ast.Name(id=vnm, ctx=ast.Load()))
                        )
                call.keywords = new_kws
        ast.fix_missing_locations(fn)


def _lower_ctypes_win32_helpers(tree: ast.Module, *, target: str) -> None:
    """Lower safe `ctypes.windll` desktop calls in `--compat` when all uses are supported."""
    aliases: set[str] = set()
    import_nodes: list[ast.Import] = []
    for st in tree.body:
        if isinstance(st, ast.Import) and any(a.name == "ctypes" for a in st.names):
            import_nodes.append(st)
            for a in st.names:
                if a.name == "ctypes":
                    aliases.add(a.asname or a.name)
    if not aliases:
        return

    matched_calls: list[tuple[ast.Call, str]] = []
    matched_name_ids: set[int] = set()
    for nd in ast.walk(tree):
        if (
            isinstance(nd, ast.Call)
            and isinstance(nd.func, ast.Attribute)
            and isinstance(nd.func.value, ast.Attribute)
            and isinstance(nd.func.value.value, ast.Attribute)
            and isinstance(nd.func.value.value.value, ast.Name)
            and nd.func.value.value.value.id in aliases
            and nd.func.value.value.attr == "windll"
            and not nd.keywords
        ):
            dll = nd.func.value.attr
            fn = nd.func.attr
            if dll == "shell32" and fn == "SetCurrentProcessExplicitAppUserModelID" and len(
                nd.args
            ) == 1:
                matched_calls.append((nd, "appid"))
                matched_name_ids.add(id(nd.func.value.value.value))
            elif dll == "user32" and fn in ("MessageBoxW", "MessageBoxA") and len(nd.args) == 4:
                matched_calls.append((nd, "msgbox"))
                matched_name_ids.add(id(nd.func.value.value.value))

    if not matched_calls:
        return
    # Bail if any other reference to `ctypes` exists (keeps unknown ctypes rejected).
    for nd in ast.walk(tree):
        if isinstance(nd, ast.Name) and nd.id in aliases and id(nd) not in matched_name_ids:
            return

    call_map: dict[int, str] = {id(c): kind for c, kind in matched_calls}
    need_msgbox = target == "win64" and any(k == "msgbox" for _, k in matched_calls)

    class _CtypesRw(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            kind = call_map.get(id(node))
            if kind == "appid":
                return ast.copy_location(ast.Constant(0), node)
            if kind == "msgbox":
                if target == "win64":
                    text_a = self.visit(node.args[1])
                    cap_a = self.visit(node.args[2])
                    assert isinstance(text_a, ast.expr) and isinstance(cap_a, ast.expr)
                    return ast.copy_location(
                        ast.Call(
                            func=ast.Name("_pyfasmc_sdk_msgbox", ast.Load()),
                            args=[cap_a, text_a],
                            keywords=[],
                        ),
                        node,
                    )
                return ast.copy_location(ast.Constant(0), node)
            return self.generic_visit(node)

    _CtypesRw().visit(tree)

    new_body: list[ast.stmt] = []
    for st in tree.body:
        if st in import_nodes and isinstance(st, ast.Import):
            kept = [a for a in st.names if a.name != "ctypes"]
            if kept:
                st.names = kept
                new_body.append(st)
        else:
            new_body.append(st)
    if need_msgbox:
        imp_mb = ast.ImportFrom(
            module="pyfasmc_sdk",
            names=[ast.alias(name="message_box", asname="_pyfasmc_sdk_msgbox")],
            level=0,
        )
        ins_at = 0
        while ins_at < len(new_body):
            cur = new_body[ins_at]
            if (
                (isinstance(cur, ast.ImportFrom) and cur.module == "__future__")
                or (isinstance(cur, ast.Expr) and isinstance(cur.value, ast.Constant))
            ):
                ins_at += 1
            else:
                break
        new_body.insert(ins_at, imp_mb)
    tree.body = new_body
    ast.fix_missing_locations(tree)


def _eval_int_cmp(op: ast.cmpop, left: int, right: int) -> bool | None:
    if isinstance(op, ast.Eq):
        return left == right
    if isinstance(op, ast.NotEq):
        return left != right
    if isinstance(op, ast.Lt):
        return left < right
    if isinstance(op, ast.LtE):
        return left <= right
    if isinstance(op, ast.Gt):
        return left > right
    if isinstance(op, ast.GtE):
        return left >= right
    return None


def _fold_const_bool(expr: ast.expr) -> bool | None:
    if isinstance(expr, ast.Constant) and isinstance(expr.value, bool):
        return expr.value
    if isinstance(expr, ast.UnaryOp) and isinstance(expr.op, ast.Not):
        sub = _fold_const_bool(expr.operand)
        return (not sub) if sub is not None else None
    if isinstance(expr, ast.BoolOp):
        vals = [_fold_const_bool(v) for v in expr.values]
        if isinstance(expr.op, ast.And):
            if any(v is False for v in vals):
                return False
            return True if all(v is True for v in vals) else None
        if isinstance(expr.op, ast.Or):
            if any(v is True for v in vals):
                return True
            return False if all(v is False for v in vals) else None
        return None
    if isinstance(expr, ast.Compare):
        if not (isinstance(expr.left, ast.Constant) and type(expr.left.value) is int):
            return None
        cur: int = expr.left.value
        for op, comp in zip(expr.ops, expr.comparators, strict=True):
            if not (isinstance(comp, ast.Constant) and type(comp.value) is int):
                return None
            res = _eval_int_cmp(op, cur, comp.value)
            if res is None:
                return None
            if not res:
                return False
            cur = comp.value
        return True
    return None


def _is_inspect_import_stmt(stmt: ast.AST) -> bool:
    if isinstance(stmt, ast.Import):
        return any(a.name == "inspect" for a in stmt.names)
    if isinstance(stmt, ast.ImportFrom):
        return stmt.level == 0 and stmt.module == "inspect" and all(
            a.name == "signature" for a in stmt.names
        )
    return False


def _is_static_method(fn: ast.FunctionDef) -> bool:
    return any(isinstance(d, ast.Name) and d.id == "staticmethod" for d in fn.decorator_list)


def _def_fixed_arity(fn: ast.FunctionDef | ast.Lambda, *, drop_first: bool = False) -> int | None:
    if fn.args.vararg is not None or fn.args.kwarg is not None:
        return None
    total = len(fn.args.posonlyargs) + len(fn.args.args) + len(fn.args.kwonlyargs)
    if drop_first:
        return total - 1 if total >= 1 else None
    return total


def _bind_call_arg(
    call: ast.Call, fn: ast.FunctionDef, param_name: str, *, is_method: bool
) -> ast.expr | None:
    for kw in call.keywords:
        if kw.arg == param_name:
            return kw.value
    pos_args = [*fn.args.posonlyargs, *fn.args.args]
    if is_method:
        pos_args = pos_args[1:]
    for idx, arg in enumerate(pos_args):
        if arg.arg == param_name:
            if idx < len(call.args):
                return call.args[idx]
            def_offset = len(pos_args) - len(fn.args.defaults)
            if idx >= def_offset:
                return fn.args.defaults[idx - def_offset]
            return None
    kw_defaults = dict(
        zip(
            (a.arg for a in fn.args.kwonlyargs),
            fn.args.kw_defaults,
            strict=True,
        )
    )
    return kw_defaults.get(param_name)


def _lower_inspect_signature(tree: ast.Module) -> None:
    """Lower `import inspect; sig = inspect.signature(cb); len(sig.parameters)` in `--compat`.

    Only lowers scopes where every reference to `inspect` / `signature` / `sig` is strictly
    `len(inspect.signature(expr).parameters)` and every referenced callable's fixed parameter
    count can be determined unambiguously. Otherwise leaves `import inspect` intact so the
    parser rejects it cleanly.
    """
    if not any(_is_inspect_import_stmt(n) for n in ast.walk(tree)):
        return

    # Index top-level functions, classes, methods, __init__ attr bindings, and call sites.
    top_funcs: dict[str, ast.FunctionDef] = {}
    classes: dict[str, ast.ClassDef] = {}
    class_methods: dict[str, dict[str, ast.FunctionDef]] = {}
    cls_init_attr_param: dict[tuple[str, str], str] = {}
    cls_attr_reassigned: set[tuple[str, str]] = set()
    CallCtx = tuple[ast.Call, str | None, tuple[ast.FunctionDef, ...]]
    cls_calls: dict[str, list[CallCtx]] = {}
    fn_calls: dict[str, list[CallCtx]] = {}
    method_calls: dict[tuple[str, str], list[CallCtx]] = {}

    for st in tree.body:
        if isinstance(st, ast.FunctionDef):
            top_funcs[st.name] = st
        elif isinstance(st, ast.ClassDef):
            classes[st.name] = st
            cmap: dict[str, ast.FunctionDef] = {}
            for mem in st.body:
                if isinstance(mem, ast.FunctionDef):
                    cmap[mem.name] = mem
            class_methods[st.name] = cmap

    def _find_method(cls_name: str, method_name: str) -> ast.FunctionDef | None:
        visited: set[str] = set()
        cur: str | None = cls_name
        while cur is not None and cur not in visited:
            visited.add(cur)
            cmap = class_methods.get(cur)
            if cmap and method_name in cmap:
                return cmap[method_name]
            cls_def = classes.get(cur)
            if cls_def and len(cls_def.bases) == 1 and isinstance(cls_def.bases[0], ast.Name):
                cur = cls_def.bases[0].id
            else:
                break
        return None

    for cls_name, cls_def in classes.items():
        init_fn = class_methods[cls_name].get("__init__")
        init_params: set[str] = set()
        if init_fn is not None:
            init_params = {
                a.arg
                for a in (
                    *init_fn.args.posonlyargs,
                    *init_fn.args.args[1:],
                    *init_fn.args.kwonlyargs,
                )
            }
            for node in ast.walk(init_fn):
                if (
                    isinstance(node, ast.Assign)
                    and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Attribute)
                    and isinstance(node.targets[0].value, ast.Name)
                    and node.targets[0].value.id == "self"
                ):
                    attr = node.targets[0].attr
                    if isinstance(node.value, ast.Name) and node.value.id in init_params:
                        cls_init_attr_param[(cls_name, attr)] = node.value.id
                    else:
                        cls_attr_reassigned.add((cls_name, attr))
                elif (
                    isinstance(node, ast.AnnAssign)
                    and isinstance(node.target, ast.Attribute)
                    and isinstance(node.target.value, ast.Name)
                    and node.target.value.id == "self"
                    and node.value is not None
                ):
                    attr = node.target.attr
                    if isinstance(node.value, ast.Name) and node.value.id in init_params:
                        cls_init_attr_param[(cls_name, attr)] = node.value.id
                    else:
                        cls_attr_reassigned.add((cls_name, attr))
        for mem in cls_def.body:
            if isinstance(mem, ast.FunctionDef) and mem.name != "__init__":
                for node in ast.walk(mem):
                    if (
                        isinstance(node, ast.Assign)
                        and any(
                            isinstance(t, ast.Attribute)
                            and isinstance(t.value, ast.Name)
                            and t.value.id == "self"
                            for t in node.targets
                        )
                    ):
                        for t in node.targets:
                            if (
                                isinstance(t, ast.Attribute)
                                and isinstance(t.value, ast.Name)
                                and t.value.id == "self"
                            ):
                                cls_attr_reassigned.add((cls_name, t.attr))
                    elif (
                        isinstance(node, ast.AnnAssign)
                        and isinstance(node.target, ast.Attribute)
                        and isinstance(node.target.value, ast.Name)
                        and node.target.value.id == "self"
                        and node.value is not None
                    ):
                        cls_attr_reassigned.add((cls_name, node.target.attr))

    def _collect_calls(
        stmts: list[ast.stmt], cur_cls: str | None, fn_stack: tuple[ast.FunctionDef, ...]
    ) -> None:
        class _CallVis(ast.NodeVisitor):
            def visit_ClassDef(self, node: ast.ClassDef) -> None:
                _collect_calls(node.body, node.name, ())

            def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
                _collect_calls(node.body, cur_cls, (*fn_stack, node))

            def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
                return

            def visit_Call(self, node: ast.Call) -> None:
                if isinstance(node.func, ast.Name):
                    nm = node.func.id
                    if nm in classes:
                        cls_calls.setdefault(nm, []).append((node, cur_cls, fn_stack))
                    elif nm in top_funcs:
                        fn_calls.setdefault(nm, []).append((node, cur_cls, fn_stack))
                elif (
                    cur_cls is not None
                    and isinstance(node.func, ast.Attribute)
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "self"
                ):
                    method_calls.setdefault((cur_cls, node.func.attr), []).append(
                        (node, cur_cls, fn_stack)
                    )
                self.generic_visit(node)

        vis = _CallVis()
        for st in stmts:
            vis.visit(st)

    _collect_calls(tree.body, None, ())

    def _find_nested_def(
        fn_stack: tuple[ast.FunctionDef, ...], name: str
    ) -> ast.FunctionDef | None:
        for enclosing in reversed(fn_stack):
            for node in ast.walk(enclosing):
                if (
                    isinstance(node, ast.FunctionDef)
                    and node is not enclosing
                    and node.name == name
                ):
                    return node
        return None

    def _find_unique_local_assign(fn: ast.FunctionDef, name: str) -> ast.expr | None:
        vals: list[ast.expr] = []
        for node in ast.walk(fn):
            if (
                isinstance(node, ast.Assign)
                and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == name
            ):
                vals.append(node.value)
            if (
                isinstance(node, ast.AnnAssign)
                and isinstance(node.target, ast.Name)
                and node.target.id == name
                and node.value is not None
            ):
                vals.append(node.value)
        return vals[0] if len(vals) == 1 else None

    def _resolve_expr_arity(
        expr: ast.expr,
        cur_cls: str | None,
        fn_stack: tuple[ast.FunctionDef, ...],
        seen: frozenset[tuple[str, ...]],
    ) -> int | None:
        if isinstance(expr, ast.Lambda):
            return _def_fixed_arity(expr)
        if isinstance(expr, ast.Name):
            nested = _find_nested_def(fn_stack, expr.id)
            if nested is not None:
                return _def_fixed_arity(nested)
            if fn_stack:
                cur_fn = fn_stack[-1]
                key = ("local", cur_cls or "", cur_fn.name, expr.id)
                if key not in seen:
                    local_val = _find_unique_local_assign(cur_fn, expr.id)
                    if local_val is not None:
                        return _resolve_expr_arity(local_val, cur_cls, fn_stack, seen | {key})
                fn_params = {
                    a.arg
                    for a in (
                        *cur_fn.args.posonlyargs,
                        *cur_fn.args.args,
                        *cur_fn.args.kwonlyargs,
                    )
                }
                is_top = len(fn_stack) == 1 and cur_cls is None and cur_fn.name in top_funcs
                is_method = (
                    len(fn_stack) == 1
                    and cur_cls is not None
                    and _find_method(cur_cls, cur_fn.name) is cur_fn
                )
                if expr.id in fn_params and (is_top or is_method):
                    pkey = ("param", cur_cls or "", cur_fn.name, expr.id)
                    if pkey not in seen:
                        sites = (
                            method_calls.get((cur_cls, cur_fn.name), [])
                            if is_method and cur_cls is not None
                            else fn_calls.get(cur_fn.name, [])
                        )
                        drop_self = is_method and not _is_static_method(cur_fn)
                        arities: set[int] = set()
                        for call, c_cls, c_stack in sites:
                            arg_e = _bind_call_arg(call, cur_fn, expr.id, is_method=drop_self)
                            if arg_e is None:
                                return None
                            if isinstance(arg_e, ast.Constant) and arg_e.value is None:
                                continue
                            ar = _resolve_expr_arity(arg_e, c_cls, c_stack, seen | {pkey})
                            if ar is None:
                                return None
                            arities.add(ar)
                        if len(arities) == 1:
                            return next(iter(arities))
                        return None
            top_fn = top_funcs.get(expr.id)
            if top_fn is not None:
                return _def_fixed_arity(top_fn)
            return None
        if (
            isinstance(expr, ast.Attribute)
            and isinstance(expr.value, ast.Name)
            and expr.value.id == "self"
            and cur_cls is not None
        ):
            m_def = _find_method(cur_cls, expr.attr)
            if m_def is not None:
                return _def_fixed_arity(m_def, drop_first=not _is_static_method(m_def))
            attr_key = ("attr", cur_cls, expr.attr)
            if attr_key in seen or (cur_cls, expr.attr) in cls_attr_reassigned:
                return None
            param_name = cls_init_attr_param.get((cur_cls, expr.attr))
            init_fn = class_methods.get(cur_cls, {}).get("__init__")
            if param_name is None or init_fn is None:
                return None
            sites = cls_calls.get(cur_cls, [])
            if not sites:
                return None
            arities = set()
            for call, c_cls, c_stack in sites:
                arg_e = _bind_call_arg(call, init_fn, param_name, is_method=True)
                if arg_e is None:
                    return None
                if isinstance(arg_e, ast.Constant) and arg_e.value is None:
                    continue
                ar = _resolve_expr_arity(arg_e, c_cls, c_stack, seen | {attr_key})
                if ar is None:
                    return None
                arities.add(ar)
            if len(arities) == 1:
                return next(iter(arities))
            return None
        return None

    def _collect_scope_nodes(stmts: list[ast.stmt]) -> list[ast.AST]:
        """Collect all AST nodes inside `stmts` without descending into nested defs/classes."""
        out: list[ast.AST] = []

        def _walk(node: ast.AST) -> None:
            out.append(node)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                return
            for child in ast.iter_child_nodes(node):
                _walk(child)

        for st in stmts:
            _walk(st)
        return out

    def _is_sig_call(
        expr: ast.expr, mod_aliases: set[str], sig_aliases: set[str]
    ) -> tuple[ast.expr, set[int]] | None:
        if not (isinstance(expr, ast.Call) and len(expr.args) == 1 and not expr.keywords):
            return None
        if isinstance(expr.func, ast.Name) and expr.func.id in sig_aliases:
            return expr.args[0], {id(expr.func)}
        if (
            isinstance(expr.func, ast.Attribute)
            and expr.func.attr == "signature"
            and isinstance(expr.func.value, ast.Name)
            and expr.func.value.id in mod_aliases
        ):
            return expr.args[0], {id(expr.func.value)}
        return None

    def _lower_scope(
        stmts: list[ast.stmt], cur_cls: str | None, fn_stack: tuple[ast.FunctionDef, ...]
    ) -> list[ast.stmt]:
        # First recurse into child functions/classes (bottom-up not required, order is independent).
        nodes = _collect_scope_nodes(stmts)
        mod_aliases: set[str] = set()
        sig_aliases: set[str] = set()
        imp_stmt_ids: set[int] = set()
        for nd in nodes:
            if isinstance(nd, ast.Import) and any(a.name == "inspect" for a in nd.names):
                imp_stmt_ids.add(id(nd))
                for a in nd.names:
                    if a.name == "inspect":
                        mod_aliases.add(a.asname or a.name)
            elif (
                isinstance(nd, ast.ImportFrom)
                and nd.level == 0
                and nd.module == "inspect"
                and all(a.name == "signature" for a in nd.names)
            ):
                imp_stmt_ids.add(id(nd))
                for a in nd.names:
                    sig_aliases.add(a.asname or a.name)
        if not imp_stmt_ids:
            return stmts

        # Identify `sig_var = inspect.signature(target)` and inline `len(...parameters)`.
        sig_var_arity: dict[str, int] = {}
        sig_assign_ids: set[int] = set()
        allowed_alias_name_ids: set[int] = set()
        allowed_sig_var_load_ids: set[int] = set()
        inline_len_arity: dict[int, int] = {}
        sig_var_len_arity: dict[int, int] = {}
        sig_var_store_counts: dict[str, int] = {}

        for nd in nodes:
            target_var: str | None = None
            rhs: ast.expr | None = None
            if (
                isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Name)
            ):
                target_var = nd.targets[0].id
                rhs = nd.value
            elif (
                isinstance(nd, ast.AnnAssign)
                and isinstance(nd.target, ast.Name)
                and nd.value is not None
            ):
                target_var = nd.target.id
                rhs = nd.value
            if target_var is not None and rhs is not None:
                matched = _is_sig_call(rhs, mod_aliases, sig_aliases)
                if matched is not None:
                    arg_e, name_ids = matched
                    ar = _resolve_expr_arity(arg_e, cur_cls, fn_stack, frozenset())
                    if ar is None:
                        return stmts
                    sig_var_arity[target_var] = ar
                    sig_assign_ids.add(id(nd))
                    allowed_alias_name_ids.update(name_ids)
                sig_var_store_counts[target_var] = sig_var_store_counts.get(target_var, 0) + 1

        # Reject if any sig_var is assigned more than once or shadows a parameter.
        if fn_stack:
            pnames = {
                a.arg
                for a in (
                    *fn_stack[-1].args.posonlyargs,
                    *fn_stack[-1].args.args,
                    *fn_stack[-1].args.kwonlyargs,
                )
            }
            if any(sv in pnames for sv in sig_var_arity):
                return stmts
        if any(sig_var_store_counts.get(sv, 0) != 1 for sv in sig_var_arity):
            return stmts

        for nd in nodes:
            if (
                isinstance(nd, ast.Call)
                and isinstance(nd.func, ast.Name)
                and nd.func.id == "len"
                and len(nd.args) == 1
                and not nd.keywords
                and isinstance(nd.args[0], ast.Attribute)
                and nd.args[0].attr == "parameters"
            ):
                val = nd.args[0].value
                if isinstance(val, ast.Name) and val.id in sig_var_arity:
                    allowed_sig_var_load_ids.add(id(val))
                    sig_var_len_arity[id(nd)] = sig_var_arity[val.id]
                else:
                    matched = _is_sig_call(val, mod_aliases, sig_aliases)
                    if matched is not None:
                        arg_e, name_ids = matched
                        ar = _resolve_expr_arity(arg_e, cur_cls, fn_stack, frozenset())
                        if ar is None:
                            return stmts
                        allowed_alias_name_ids.update(name_ids)
                        inline_len_arity[id(nd)] = ar

        # Ensure zero stray uses of `inspect`, `signature`, or `sig_var` exist in the scope.
        all_aliases = mod_aliases | sig_aliases
        for nd in nodes:
            if isinstance(nd, ast.Name):
                if nd.id in all_aliases and id(nd) not in allowed_alias_name_ids:
                    return stmts
                if (
                    nd.id in sig_var_arity
                    and isinstance(nd.ctx, ast.Load)
                    and id(nd) not in allowed_sig_var_load_ids
                ):
                    return stmts

        if not sig_var_len_arity and not inline_len_arity and not sig_assign_ids:
            return stmts

        len_map = {**sig_var_len_arity, **inline_len_arity}

        class _ExprRw(ast.NodeTransformer):
            def visit_Call(self, node: ast.Call) -> ast.AST:
                ar = len_map.get(id(node))
                if ar is not None:
                    return ast.copy_location(ast.Constant(ar), node)
                return self.generic_visit(node)

            def visit_IfExp(self, node: ast.IfExp) -> ast.AST:
                node = self.generic_visit(node)  # type: ignore[assignment]
                cond = _fold_const_bool(node.test)
                if cond is True:
                    return node.body
                if cond is False:
                    return node.orelse
                return node

        erw = _ExprRw()

        def _rw_block(block: list[ast.stmt]) -> list[ast.stmt]:
            out: list[ast.stmt] = []
            for st in block:
                if id(st) in sig_assign_ids:
                    continue
                if id(st) in imp_stmt_ids:
                    if isinstance(st, ast.Import):
                        kept = [a for a in st.names if a.name != "inspect"]
                        if kept:
                            st.names = kept
                            out.append(st)
                    continue
                if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    out.append(st)
                    continue
                if isinstance(st, ast.If):
                    new_test = erw.visit(st.test)
                    assert isinstance(new_test, ast.expr)
                    cond = _fold_const_bool(new_test)
                    if cond is True:
                        out.extend(_rw_block(st.body))
                    elif cond is False:
                        out.extend(_rw_block(st.orelse))
                    else:
                        st.test = new_test
                        st.body = _rw_block(st.body) or [ast.copy_location(ast.Pass(), st)]
                        if st.orelse:
                            st.orelse = _rw_block(st.orelse)
                        out.append(st)
                    continue
                if isinstance(st, ast.Try):
                    st.body = _rw_block(st.body) or [ast.copy_location(ast.Pass(), st)]
                    for h in st.handlers:
                        h.body = _rw_block(h.body) or [ast.copy_location(ast.Pass(), h)]
                    if st.orelse:
                        st.orelse = _rw_block(st.orelse)
                    if st.finalbody:
                        st.finalbody = _rw_block(st.finalbody)
                    out.append(st)
                    continue
                if isinstance(st, (ast.For, ast.While)):
                    st.body = _rw_block(st.body) or [ast.copy_location(ast.Pass(), st)]
                    if st.orelse:
                        st.orelse = _rw_block(st.orelse)
                    rewritten = erw.visit(st)
                    assert isinstance(rewritten, ast.stmt)
                    out.append(rewritten)
                    continue
                if isinstance(st, ast.With):
                    st.body = _rw_block(st.body) or [ast.copy_location(ast.Pass(), st)]
                    rewritten = erw.visit(st)
                    assert isinstance(rewritten, ast.stmt)
                    out.append(rewritten)
                    continue
                rewritten = erw.visit(st)
                assert isinstance(rewritten, ast.stmt)
                out.append(rewritten)
            return out

        return _rw_block(stmts)

    def _visit_defs(
        stmts: list[ast.stmt], cur_cls: str | None, fn_stack: tuple[ast.FunctionDef, ...]
    ) -> list[ast.stmt]:
        for st in stmts:
            if isinstance(st, ast.ClassDef):
                st.body = _visit_defs(st.body, st.name, ())
            elif isinstance(st, ast.FunctionDef):
                st.body = _visit_defs(st.body, cur_cls, (*fn_stack, st))
                st.body = _lower_scope(st.body, cur_cls, (*fn_stack, st)) or [
                    ast.copy_location(ast.Pass(), st)
                ]
        return stmts

    _visit_defs(tree.body, None, ())
    tree.body = _lower_scope(tree.body, None, ())


def _inline_top_level_fn_aliases(tree: ast.Module) -> None:
    """In `--compat`, inline top-level `alias = top_fn` assignments respecting local scopes."""
    top_fn_names: set[str] = {
        st.name for st in tree.body if isinstance(st, ast.FunctionDef)
    }
    if not top_fn_names:
        return
    top_defs_count: dict[str, int] = {}
    for st in tree.body:
        if isinstance(st, (ast.FunctionDef, ast.ClassDef)):
            top_defs_count[st.name] = top_defs_count.get(st.name, 0) + 1
        elif isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(
            st.targets[0], ast.Name
        ):
            nm = st.targets[0].id
            top_defs_count[nm] = top_defs_count.get(nm, 0) + 1
        elif isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name):
            nm = st.target.id
            top_defs_count[nm] = top_defs_count.get(nm, 0) + 1

    alias_map: dict[str, str] = {}
    dropped: set[ast.stmt] = set()
    for st in tree.body:
        if (
            isinstance(st, ast.Assign)
            and len(st.targets) == 1
            and isinstance(st.targets[0], ast.Name)
            and isinstance(st.value, ast.Name)
        ):
            anm = st.targets[0].id
            tnm = st.value.id
            if anm != tnm and top_defs_count.get(anm, 0) == 1 and tnm in top_fn_names:
                alias_map[anm] = tnm
                dropped.add(st)
    if not alias_map:
        return

    # Resolve chained aliases cleanly (e.g. `a = f; b = a`).
    changed = True
    while changed:
        changed = False
        for st in tree.body:
            if st in dropped:
                continue
            if (
                isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Name)
                and isinstance(st.value, ast.Name)
            ):
                anm = st.targets[0].id
                tnm = st.value.id
                if anm != tnm and top_defs_count.get(anm, 0) == 1 and tnm in alias_map:
                    alias_map[anm] = alias_map[tnm]
                    dropped.add(st)
                    changed = True

    class _AliasRw(ast.NodeTransformer):
        def __init__(self, amap: dict[str, str]) -> None:
            self._amap = amap
            self._shadow: list[set[str]] = []

        def _is_shad(self, name: str) -> bool:
            return any(name in sc for sc in self._shadow)

        def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
            local: set[str] = {
                a.arg for a in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs)
            }
            if node.args.vararg is not None:
                local.add(node.args.vararg.arg)
            if node.args.kwarg is not None:
                local.add(node.args.kwarg.arg)
            for sub in ast.walk(node):
                if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                    local.add(sub.id)
            self._shadow.append(local)
            node.body = [self.visit(s) for s in node.body]
            self._shadow.pop()
            return node

        def visit_Name(self, node: ast.Name) -> ast.AST:
            if (
                isinstance(node.ctx, ast.Load)
                and node.id in self._amap
                and not self._is_shad(node.id)
            ):
                return ast.copy_location(
                    ast.Name(id=self._amap[node.id], ctx=node.ctx), node
                )
            return node

    rw = _AliasRw(alias_map)
    new_body: list[ast.stmt] = []
    for st in tree.body:
        if st in dropped:
            continue
        new_body.append(rw.visit(st))
    tree.body = new_body


def normalize_compat_ast(tree: ast.Module, *, target: str = "win64") -> ast.Module:
    """Apply static AST rewrites enabling compatibility scripts without weakening core IR."""
    from pyfasmc.frontend.compat_callbacks import defunctionalize_callbacks
    from pyfasmc.frontend.compat_dispatch import (
        defunctionalize_any_dataclass_callbacks,
        lower_command_card_dicts,
    )
    from pyfasmc.frontend.compat_gui import (
        _flatten_pil_line_tuple_coords,
        _inline_local_bound_method_aliases,
        _lower_pil_point_lambdas,
        _lower_tag_configure_kwargs_dicts,
        _rewrite_compat_except_types,
        _widen_pil_grayscale_color_args,
        _widen_rgb_rgba_color_locals,
        lower_remaining_tk_binds,
        rewrite_gui_compat,
    )
    from pyfasmc.frontend.compat_infer import infer_compat_annotations
    from pyfasmc.frontend.compat_oop import (
        hoist_shared_subclass_members,
        synthesize_duck_typed_entity_bases,
    )
    from pyfasmc.frontend.compat_records import rewrite_fixed_schema_dicts
    from pyfasmc.frontend.compat_ribbon import defunctionalize_ribbon_callbacks

    _lower_ctypes_win32_helpers(tree, target=target)
    _lower_inspect_signature(tree)
    _lower_nested_canvasmaker_class(tree)
    _flatten_kwonly_params(tree)
    defunctionalize_ribbon_callbacks(tree)
    rewrite_gui_compat(tree)
    _rewrite_compat_except_types(tree)
    _widen_pil_grayscale_color_args(tree)
    _flatten_pil_line_tuple_coords(tree)
    _lower_pil_point_lambdas(tree)
    _inline_local_bound_method_aliases(tree)
    _lower_tag_configure_kwargs_dicts(tree)
    _strip_super_forwarding_kwargs(tree)
    _expand_local_kwargs_dict_calls(tree)
    _dedupe_top_level_defs(tree)
    _inline_top_level_fn_aliases(tree)
    _rewrite_staticmethod_patches(tree)
    defunctionalize_callbacks(tree)
    synthesize_duck_typed_entity_bases(tree)
    hoist_shared_subclass_members(tree)
    defunctionalize_any_dataclass_callbacks(tree)
    lower_command_card_dicts(tree)
    _rewrite_thread_target_start(tree)
    _lower_ui_queue_dispatch(tree)
    _lower_str_dict_queue(tree)
    _lower_event_dict_queue(tree)
    _expand_chained_assigns(tree)
    _expand_discard_starred_unpack(tree)
    _flatten_nested_tuple_unpack(tree)
    _split_literal_tuple_assigns(tree)
    _freshen_discard_targets(tree)
    _rename_shadowed_for_targets(tree)
    _freshen_except_handler_names(tree)
    _rename_disjoint_block_locals(tree)
    _box_nonlocal_cells(tree)
    _expand_getattr_setattr_params(tree)
    _expand_setattr_getattr_loops(tree)
    _expand_setattr_listcomp_filters(tree)
    _expand_setattr_rect_anchors(tree)
    _split_tagged_renderables_sort(tree)
    _hoist_mutable_cls_attrs(tree)
    _lower_singleton_new(tree)
    _hoist_class_compiled_regexes(tree)
    _hoist_const_container_cls_attrs(tree)
    _normalize_dataclass_kwargs_decorators(tree)
    _lower_sum_ord_utf8(tree)
    _lower_simple_generators(tree)
    _wrap_join_genexp(tree)
    _scalarize_module_const_dicts(tree)
    _widen_rgb_rgba_color_locals(tree)
    _widen_point_lists_to_float(tree)
    _widen_int_float_augassign_locals(tree)
    _rewrite_starred_tuple_for_iters(tree)
    _hoist_walrus_exprs(tree)
    _prune_always_none_guards(tree)
    _rewrite_none_surface_fields(tree)
    _annotate_none_reassigned_calls(tree)
    _annotate_empty_set_listcomps(tree)
    _scalarize_const_key_dicts(tree)
    _inline_const_param_defaults(tree)
    _rewrite_nested_local_defaults(tree)
    _rewrite_and_or_ternary(tree)
    _normalize_bool_str_returns(tree)
    _rewrite_object_ann_to_any(tree)
    _fold_platform_ifexp_class_consts(tree, target)
    _infer_classmethod_const_returns(tree)
    _split_multi_item_with(tree)
    _strip_noop_os_walk_onerror(tree)
    _lower_dataclass_asdict(tree)
    _resolve_dataclass_class_const_defaults(tree)
    _lower_dataclass_nonconst_defaults(tree)
    _strip_unused_dataclass_field(tree)
    _relax_inconsistent_dict_annotations(tree)
    rewrite_fixed_schema_dicts(tree)
    _rewrite_heterogeneous_tuple_cache_dicts(tree)
    _reconcile_tuple_dict_cache_arity(tree)
    _rewrite_var_tuple_annotations(tree)
    _lower_var_tuple_to_list(tree)
    _lower_large_const_tuple_tables(tree)
    _widen_int_tuple_params_from_callers(tree)
    _rewrite_board_signature_tuple_keys(tree)
    _rewrite_mixed_int_str_tuple_lists(tree)
    _inline_fn_or_fallback_aliases(tree)
    _inline_local_fn_aliases(tree)
    _lower_from_bytes_xor_to_bytes(tree)
    _widen_optional_dict_values(tree)
    _hoist_optional_branch_locals(tree)
    _rewrite_frozenset_defaults(tree)
    _widen_implicit_optional_params(tree)
    _rewrite_bytearray_accum(tree)
    _inline_forwarding_helpers(tree)
    _widen_int_to_float_locals(tree)
    _split_path_coerce_params(tree)
    _specialize_any_params_from_callers(tree)
    _specialize_opt_any_ctor_params(tree)
    _widen_empty_bare_tuple_lists(tree)
    _drop_bare_container_annotations(tree)
    _drop_local_bare_ann_assigns(tree)
    _split_json_default_loaders(tree)
    _lower_hashlib_streaming(tree)
    _lower_counter_bytes(tree)
    _expand_dict_unpack(tree)
    _expand_dataclass_dict_unpack(tree)
    _lower_scandir_with(tree)
    _lower_ftplib_compat(tree)
    _lower_dispatch_dict_calls(tree)
    _lower_defaultdict(tree)
    _lower_random_choices_and_shuffle(tree)
    _lower_file_iteration(tree)
    _lower_readline_seek_zero(tree)
    _lower_builtin_hash(tree)
    _lower_urlencode_any_dict(tree)
    _expand_union_type_aliases(tree)
    _normalize_typing_iterable_aliases(tree)
    _rewrite_argparse_compat(tree)
    _fold_u64_pack_and_bitmask_literals(tree)
    _rewrite_struct_unpack_bytes_fields(tree)
    _rewrite_timezone_utc(tree)
    infer_compat_annotations(tree)
    _rewrite_float_key_dicts(tree)
    lower_remaining_tk_binds(tree)
    _prune_unused_typing_imports(tree)
    ast.fix_missing_locations(tree)
    return tree
