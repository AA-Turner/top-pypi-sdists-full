"""Opt-in `--compat` synthesis of shared base classes for duck-typed sibling entities."""

from __future__ import annotations

import ast
import copy


def _is_dataclass(cls: ast.ClassDef) -> bool:
    for d in cls.decorator_list:
        if isinstance(d, ast.Name) and d.id == "dataclass":
            return True
        if isinstance(d, ast.Call) and isinstance(d.func, ast.Name) and d.func.id == "dataclass":
            return True
    return False


def _is_property(fn: ast.FunctionDef) -> bool:
    return any(isinstance(d, ast.Name) and d.id == "property" for d in fn.decorator_list)


def _zero_expr_for_ann(ann: ast.expr) -> ast.expr:
    if isinstance(ann, ast.Name):
        if ann.id == "int":
            return ast.Constant(0)
        if ann.id == "float":
            return ast.Constant(0.0)
        if ann.id == "bool":
            return ast.Constant(False)
        if ann.id == "str":
            return ast.Constant("")
        if ann.id == "mod_pygame___core__Rect":
            return ast.Call(
                func=ast.Name(id="mod_pygame___core__Rect", ctx=ast.Load()),
                args=[ast.Constant(0), ast.Constant(0), ast.Constant(0), ast.Constant(0)],
                keywords=[],
            )
    if (
        isinstance(ann, ast.Attribute)
        and isinstance(ann.value, ast.Name)
        and ann.value.id in ("pygame", "mod_pygame")
        and ann.attr == "Rect"
    ):
        return ast.Call(
            func=copy.deepcopy(ann),
            args=[ast.Constant(0), ast.Constant(0), ast.Constant(0), ast.Constant(0)],
            keywords=[],
        )
    if isinstance(ann, ast.Subscript) and isinstance(ann.value, ast.Name):
        if ann.value.id in ("Optional",):
            return ast.Constant(None)
        if ann.value.id in ("set", "Set"):
            return ast.Call(func=ast.Name(id="set", ctx=ast.Load()), args=[], keywords=[])
        if ann.value.id in ("list", "List"):
            return ast.List(elts=[], ctx=ast.Load())
    return ast.Constant(None)


def _infer_simple_ann(
    expr: ast.expr,
    param_anns: dict[str, ast.expr],
    mod_consts: dict[str, ast.expr],
    cls_field_anns: dict[tuple[str, str], ast.expr],
) -> ast.expr | None:
    if isinstance(expr, ast.Constant):
        if isinstance(expr.value, bool):
            return ast.Name("bool", ast.Load())
        if isinstance(expr.value, int):
            return ast.Name("int", ast.Load())
        if isinstance(expr.value, float):
            return ast.Name("float", ast.Load())
        if isinstance(expr.value, str):
            return ast.Name("str", ast.Load())
        return None
    if isinstance(expr, ast.Name):
        if expr.id in param_anns:
            return copy.deepcopy(param_anns[expr.id])
        if expr.id in mod_consts:
            return copy.deepcopy(mod_consts[expr.id])
        return None
    if isinstance(expr, ast.Attribute) and isinstance(expr.value, ast.Name):
        pa = param_anns.get(expr.value.id)
        if isinstance(pa, ast.Name) and (pa.id, expr.attr) in cls_field_anns:
            return copy.deepcopy(cls_field_anns[(pa.id, expr.attr)])
    if isinstance(expr, ast.Call):
        if isinstance(expr.func, ast.Name) and expr.func.id == "set":
            if not expr.args:
                return None
            inner = _infer_simple_ann(expr.args[0], param_anns, mod_consts, cls_field_anns)
            if (
                isinstance(inner, ast.Subscript)
                and isinstance(inner.value, ast.Name)
                and inner.value.id in ("set", "Set", "list", "List", "tuple", "Tuple")
            ):
                elem_sl = inner.slice
                if (
                    isinstance(elem_sl, ast.Tuple)
                    and len(elem_sl.elts) == 2
                    and isinstance(elem_sl.elts[1], ast.Constant)
                    and elem_sl.elts[1].value is Ellipsis
                ):
                    elem_sl = elem_sl.elts[0]
                return ast.Subscript(
                    value=ast.Name("set", ast.Load()),
                    slice=copy.deepcopy(elem_sl),
                    ctx=ast.Load(),
                )
            return inner
        if (
            isinstance(expr.func, ast.Attribute)
            and expr.func.attr == "randint"
        ):
            return ast.Name("int", ast.Load())
    if isinstance(expr, ast.UnaryOp) and isinstance(expr.op, ast.Not):
        return ast.Name("bool", ast.Load())
    return None


def _collect_cls_field_anns(
    tree: ast.Module,
) -> tuple[dict[str, ast.expr], dict[tuple[str, str], ast.expr]]:
    mod_consts: dict[str, ast.expr] = {}
    for st in tree.body:
        if (
            isinstance(st, ast.Assign)
            and len(st.targets) == 1
            and isinstance(st.targets[0], ast.Name)
            and isinstance(st.value, ast.Constant)
        ):
            if isinstance(st.value.value, bool):
                mod_consts[st.targets[0].id] = ast.Name("bool", ast.Load())
            elif isinstance(st.value.value, int):
                mod_consts[st.targets[0].id] = ast.Name("int", ast.Load())
            elif isinstance(st.value.value, float):
                mod_consts[st.targets[0].id] = ast.Name("float", ast.Load())
            elif isinstance(st.value.value, str):
                mod_consts[st.targets[0].id] = ast.Name("str", ast.Load())
        elif isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name):
            mod_consts[st.target.id] = copy.deepcopy(st.annotation)

    cls_field_anns: dict[tuple[str, str], ast.expr] = {}
    for _pass in range(2):
        for st in tree.body:
            if not isinstance(st, ast.ClassDef) or st.name.startswith("mod_"):
                continue
            for m in st.body:
                if isinstance(m, ast.AnnAssign) and isinstance(m.target, ast.Name):
                    cls_field_anns[(st.name, m.target.id)] = copy.deepcopy(m.annotation)
            init = next(
                (m for m in st.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
                None,
            )
            if init is None:
                continue
            p_anns = {
                a.arg: a.annotation for a in init.args.args if a.annotation is not None
            }
            for b in init.body:
                if (
                    isinstance(b, ast.AnnAssign)
                    and isinstance(b.target, ast.Attribute)
                    and isinstance(b.target.value, ast.Name)
                    and b.target.value.id == "self"
                ):
                    cls_field_anns[(st.name, b.target.attr)] = copy.deepcopy(b.annotation)
                elif (
                    isinstance(b, ast.Assign)
                    and len(b.targets) == 1
                    and isinstance(b.targets[0], ast.Attribute)
                    and isinstance(b.targets[0].value, ast.Name)
                    and b.targets[0].value.id == "self"
                ):
                    inferred = _infer_simple_ann(b.value, p_anns, mod_consts, cls_field_anns)
                    if inferred is not None:
                        cls_field_anns.setdefault((st.name, b.targets[0].attr), inferred)
    return mod_consts, cls_field_anns


def _norm_ann(ann: ast.expr) -> str:
    s = ast.unparse(ann)
    return (
        s.replace("List[", "list[")
        .replace("Set[", "set[")
        .replace("Dict[", "dict[")
        .replace("Tuple[", "tuple[")
    )


def _find_typeof_pairs(
    tree: ast.Module,
    cls_names: set[str],
    cls_field_anns: dict[tuple[str, str], ast.expr],
) -> tuple[set[tuple[str, str]], set[tuple[str, str]]]:
    """Return (all_union_pairs, isinstance_tuple_pairs) ordered canonically."""
    pair_set: set[tuple[str, str]] = set()
    isinstance_pairs: set[tuple[str, str]] = set()

    # Signal 1: `isinstance(x, (A, B))`
    for nd in ast.walk(tree):
        if (
            isinstance(nd, ast.Call)
            and isinstance(nd.func, ast.Name)
            and nd.func.id == "isinstance"
            and len(nd.args) == 2
            and isinstance(nd.args[1], ast.Tuple)
            and len(nd.args[1].elts) == 2
            and all(
                isinstance(e, ast.Name) and e.id in cls_names for e in nd.args[1].elts
            )
        ):
            n1 = nd.args[1].elts[0].id  # type: ignore[attr-defined]
            n2 = nd.args[1].elts[1].id  # type: ignore[attr-defined]
            if n1 != n2:
                pair = (min(n1, n2), max(n1, n2))
                pair_set.add(pair)
                isinstance_pairs.add(pair)

    # Signal 2: local var assigned `Optional[A]` / `A` and `Optional[B]` / `B` in same function,
    # or list `[x, *ys]` mixing `A` and `list[B]`.
    def _unwrap_cls(ann: ast.expr | None) -> str | None:
        if ann is None:
            return None
        if isinstance(ann, ast.Name) and ann.id in cls_names:
            return ann.id
        if (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and ann.value.id in ("Optional", "list", "List")
        ):
            return _unwrap_cls(ann.slice)
        return None

    def _expr_cls(
        expr: ast.expr, env: dict[str, str], method_rets: dict[str, str]
    ) -> str | None:
        if isinstance(expr, ast.Name) and expr.id in env:
            return env[expr.id]
        if isinstance(expr, ast.Subscript):
            return _expr_cls(expr.value, env, method_rets)
        if isinstance(expr, ast.Attribute):
            recv = _expr_cls(expr.value, env, method_rets)
            if recv is not None and (recv, expr.attr) in cls_field_anns:
                return _unwrap_cls(cls_field_anns[(recv, expr.attr)])
        if (
            isinstance(expr, ast.Call)
            and isinstance(expr.func, ast.Attribute)
            and expr.func.attr in method_rets
        ):
            return method_rets[expr.func.attr]
        if isinstance(expr, ast.Starred):
            return _expr_cls(expr.value, env, method_rets)
        return None

    method_rets: dict[str, str] = {}
    for st in tree.body:
        if isinstance(st, ast.ClassDef) and not st.name.startswith("mod_"):
            for m in st.body:
                if isinstance(m, ast.FunctionDef) and m.returns is not None:
                    rc = _unwrap_cls(m.returns)
                    if rc is not None:
                        method_rets[m.name] = rc

    for st in tree.body:
        if not isinstance(st, ast.ClassDef) or st.name.startswith("mod_"):
            continue
        for m in st.body:
            if not isinstance(m, ast.FunctionDef):
                continue
            env: dict[str, str] = {"self": st.name}
            for a in m.args.args:
                ac = _unwrap_cls(a.annotation)
                if ac is not None:
                    env[a.arg] = ac
            assigned_cls: dict[str, set[str]] = {}
            for nd in ast.walk(m):
                if (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Name)
                ):
                    nm = nd.targets[0].id
                    if isinstance(nd.value, ast.IfExp):
                        c1 = _expr_cls(nd.value.body, env, method_rets)
                        c2 = _expr_cls(nd.value.orelse, env, method_rets)
                        if c1 and c2 and c1 != c2:
                            pair_set.add((min(c1, c2), max(c1, c2)))
                    else:
                        ec = _expr_cls(nd.value, env, method_rets)
                        if ec is not None:
                            env.setdefault(nm, ec)
                            assigned_cls.setdefault(nm, set()).add(ec)
                elif isinstance(nd, ast.List) and len(nd.elts) >= 2:
                    l_clss: set[str] = set()
                    for el in nd.elts:
                        ec = _expr_cls(el, env, method_rets)
                        if ec is not None:
                            l_clss.add(ec)
                    if len(l_clss) == 2:
                        s1, s2 = sorted(l_clss)
                        pair_set.add((s1, s2))
            for cset in assigned_cls.values():
                if len(cset) == 2:
                    s1, s2 = sorted(cset)
                    pair_set.add((s1, s2))

    return pair_set, isinstance_pairs


def _replace_any_for_base(
    tree: ast.Module, base_name: str, a_name: str, b_name: str
) -> None:
    """Replace `Any` annotations tied to `(a_name, b_name)` entities with `base_name`."""
    any_refs_left = False

    def _is_any(ann: ast.expr | None) -> bool:
        return isinstance(ann, ast.Name) and ann.id == "Any"

    def _is_list_any(ann: ast.expr | None) -> bool:
        return (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and ann.value.id in ("list", "List")
            and _is_any(ann.slice)
        )

    def _has_none_return(fn: ast.FunctionDef) -> bool:
        for nd in ast.walk(fn):
            if (
                isinstance(nd, ast.Return)
                and isinstance(nd.value, ast.Constant)
                and nd.value.value is None
            ):
                return True
        return False

    def _opt_base() -> ast.expr:
        return ast.Subscript(
            value=ast.Name("Optional", ast.Load()),
            slice=ast.Name(base_name, ast.Load()),
            ctx=ast.Load(),
        )

    for st in tree.body:
        if not isinstance(st, ast.ClassDef) or st.name.startswith("mod_"):
            continue
        for item in st.body:
            if (
                isinstance(item, ast.AnnAssign)
                and isinstance(item.target, ast.Name)
                and _is_any(item.annotation)
                and not item.target.id.startswith("on_")
            ):
                item.annotation = (
                    _opt_base()
                    if isinstance(item.value, ast.Constant) and item.value.value is None
                    else ast.Name(base_name, ast.Load())
                )
            elif (
                isinstance(item, ast.AnnAssign)
                and isinstance(item.target, ast.Name)
                and _is_list_any(item.annotation)
            ):
                assert isinstance(item.annotation, ast.Subscript)
                item.annotation.slice = ast.Name(base_name, ast.Load())
            elif isinstance(item, ast.FunctionDef):
                d_off = len(item.args.args) - len(item.args.defaults)
                for i, a in enumerate(item.args.args):
                    if _is_any(a.annotation) and not a.arg.startswith("on_"):
                        d_idx = i - d_off
                        def_expr = (
                            item.args.defaults[d_idx]
                            if 0 <= d_idx < len(item.args.defaults)
                            else None
                        )
                        is_none_def = isinstance(def_expr, ast.Constant) and def_expr.value is None
                        is_none_passed = False
                        for nc in ast.walk(tree):
                            if not isinstance(nc, ast.Call):
                                continue
                            is_attr_call = (
                                isinstance(nc.func, ast.Attribute) and nc.func.attr == item.name
                            )
                            is_name_call = (
                                isinstance(nc.func, ast.Name) and nc.func.id == item.name
                            )
                            if not (is_attr_call or is_name_call):
                                continue
                            if any(
                                kw.arg == a.arg
                                and isinstance(kw.value, ast.Constant)
                                and kw.value.value is None
                                for kw in nc.keywords
                            ):
                                is_none_passed = True
                                break
                            pos_idx = i - (1 if is_attr_call else 0)
                            if 0 <= pos_idx < len(nc.args):
                                arg_e = nc.args[pos_idx]
                                if isinstance(arg_e, ast.Constant) and arg_e.value is None:
                                    is_none_passed = True
                                    break
                        a.annotation = (
                            _opt_base()
                            if (is_none_def or is_none_passed)
                            else ast.Name(base_name, ast.Load())
                        )
                    elif _is_list_any(a.annotation):
                        assert isinstance(a.annotation, ast.Subscript)
                        a.annotation.slice = ast.Name(base_name, ast.Load())
                if _is_any(item.returns):
                    item.returns = (
                        _opt_base()
                        if _has_none_return(item)
                        else ast.Name(base_name, ast.Load())
                    )
                for nd in ast.walk(item):
                    if isinstance(nd, ast.AnnAssign) and _is_list_any(nd.annotation):
                        assert isinstance(nd.annotation, ast.Subscript)
                        nd.annotation.slice = ast.Name(base_name, ast.Load())
                    elif (
                        isinstance(nd, ast.AnnAssign)
                        and _is_any(nd.annotation)
                        and isinstance(nd.target, ast.Name)
                        and not nd.target.id.startswith("on_")
                    ):
                        nd.annotation = _opt_base()

    for nd in ast.walk(tree):
        if isinstance(nd, ast.Name) and nd.id == "Any":
            any_refs_left = True
            break

    if not any_refs_left:
        new_body: list[ast.stmt] = []
        for st in tree.body:
            if isinstance(st, ast.ImportFrom) and st.module == "typing":
                kept = [al for al in st.names if al.name != "Any"]
                if kept:
                    st.names = kept
                    new_body.append(st)
            else:
                new_body.append(st)
        tree.body = new_body


def _hoist_branch_union_locals(
    tree: ast.Module, base_name: str, a_name: str, b_name: str,
    cls_field_anns: dict[tuple[str, str], ast.expr],
) -> None:
    """Pre-declare `var: Optional[Base] = None` when `if/else` assigns `A` and `Optional[B]`."""
    pair_set = {a_name, b_name}

    def _unwrap_c(ann: ast.expr | None) -> str | None:
        if ann is None:
            return None
        if isinstance(ann, ast.Name) and ann.id in pair_set:
            return ann.id
        if (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and ann.value.id in ("Optional", "list", "List")
        ):
            return _unwrap_c(ann.slice)
        return None

    def _e_cls(expr: ast.expr, env: dict[str, str]) -> str | None:
        if isinstance(expr, ast.Name):
            return env.get(expr.id)
        if isinstance(expr, ast.Subscript):
            return _e_cls(expr.value, env)
        if isinstance(expr, ast.Attribute):
            rv = _e_any_cls(expr.value, env)
            if rv is not None and (rv, expr.attr) in cls_field_anns:
                return _unwrap_c(cls_field_anns[(rv, expr.attr)])
        return None

    def _unwrap_any_cls(ann: ast.expr | None) -> str | None:
        if ann is None:
            return None
        if isinstance(ann, ast.Name) and not ann.id.startswith("mod_"):
            return ann.id
        if (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and ann.value.id in ("Optional", "list", "List")
        ):
            return _unwrap_any_cls(ann.slice)
        return None

    def _e_any_cls(expr: ast.expr, env: dict[str, str]) -> str | None:
        if isinstance(expr, ast.Name):
            return env.get(expr.id)
        if isinstance(expr, ast.Subscript):
            return _e_any_cls(expr.value, env)
        if isinstance(expr, ast.Attribute):
            rv = _e_any_cls(expr.value, env)
            if rv is not None and (rv, expr.attr) in cls_field_anns:
                return _unwrap_any_cls(cls_field_anns[(rv, expr.attr)])
        return None

    def _first_assigns(stmts: list[ast.stmt], env: dict[str, str]) -> dict[str, str]:
        out: dict[str, str] = {}
        for s in stmts:
            if (
                isinstance(s, ast.Assign)
                and len(s.targets) == 1
                and isinstance(s.targets[0], ast.Name)
            ):
                ec = _e_cls(s.value, env)
                if ec is not None:
                    out.setdefault(s.targets[0].id, ec)
        return out

    for st in tree.body:
        if not isinstance(st, ast.ClassDef) or st.name.startswith("mod_"):
            continue
        for m in st.body:
            if not isinstance(m, ast.FunctionDef):
                continue
            env: dict[str, str] = {"self": st.name}
            for a in m.args.args:
                ac = _unwrap_any_cls(a.annotation)
                if ac is not None:
                    env[a.arg] = ac
            new_body: list[ast.stmt] = []
            hoisted: set[str] = set()
            for b in m.body:
                if (
                    isinstance(b, ast.Assign)
                    and len(b.targets) == 1
                    and isinstance(b.targets[0], ast.Name)
                ):
                    ec = _e_any_cls(b.value, env)
                    if ec is not None:
                        env[b.targets[0].id] = ec
                elif isinstance(b, ast.If) and b.orelse:
                    ta = _first_assigns(b.body, env)
                    ea = _first_assigns(b.orelse, env)
                    for nm in set(ta) & set(ea):
                        if nm not in hoisted and {ta[nm], ea[nm]} == pair_set:
                            decl = ast.AnnAssign(
                                target=ast.Name(nm, ast.Store()),
                                annotation=ast.Subscript(
                                    value=ast.Name("Optional", ast.Load()),
                                    slice=ast.Name(base_name, ast.Load()),
                                    ctx=ast.Load(),
                                ),
                                value=ast.Constant(None),
                                simple=1,
                            )
                            ast.copy_location(decl, b)
                            new_body.append(decl)
                            hoisted.add(nm)
                new_body.append(b)
            m.body = new_body


def synthesize_duck_typed_entity_bases(tree: ast.Module) -> None:
    """Synthesize a common base class for duck-typed sibling entity pairs under `--compat`."""
    cls_map: dict[str, ast.ClassDef] = {
        st.name: st
        for st in tree.body
        if isinstance(st, ast.ClassDef)
        and not st.name.startswith("mod_")
        and not st.bases
        and not _is_dataclass(st)
    }
    if len(cls_map) < 2:
        return
    _mod_consts, cls_field_anns = _collect_cls_field_anns(tree)
    all_cls_names = {
        st.name
        for st in tree.body
        if isinstance(st, ast.ClassDef) and not st.name.startswith("mod_")
    }
    raw_pairs, isinstance_pairs = _find_typeof_pairs(tree, all_cls_names, cls_field_anns)
    pairs = {(a, b) for a, b in raw_pairs if a in cls_map and b in cls_map}
    if not pairs:
        return

    used_classes: set[str] = set()
    for a_name, b_name in sorted(pairs):
        if a_name in used_classes or b_name in used_classes:
            continue
        a_cls = cls_map[a_name]
        b_cls = cls_map[b_name]

        a_fields = {k[1]: v for k, v in cls_field_anns.items() if k[0] == a_name}
        b_fields = {k[1]: v for k, v in cls_field_anns.items() if k[0] == b_name}
        a_methods = {
            m.name: m for m in a_cls.body if isinstance(m, ast.FunctionDef) and m.name != "__init__"
        }
        b_methods = {
            m.name: m for m in b_cls.body if isinstance(m, ast.FunctionDef) and m.name != "__init__"
        }
        a_props = {nm: fn for nm, fn in a_methods.items() if _is_property(fn)}
        b_props = {nm: fn for nm, fn in b_methods.items() if _is_property(fn)}

        shared_fields: list[tuple[str, ast.expr]] = []
        for fnm, fann in a_fields.items():
            if fnm in b_fields and _norm_ann(fann) == _norm_ann(b_fields[fnm]):
                shared_fields.append((fnm, copy.deepcopy(fann)))

        shared_methods: list[ast.FunctionDef] = []
        for mnm, am in a_methods.items():
            if mnm in a_props or mnm in b_props or mnm not in b_methods:
                continue
            bm = b_methods[mnm]
            if len(am.args.args) != len(bm.args.args):
                continue
            if am.returns is None or bm.returns is None:
                continue
            if _norm_ann(am.returns) != _norm_ann(bm.returns):
                continue
            if any(
                pa.annotation is None
                or pb.annotation is None
                or _norm_ann(pa.annotation) != _norm_ann(pb.annotation)
                for pa, pb in zip(am.args.args[1:], bm.args.args[1:], strict=True)
            ):
                continue
            stub_m = ast.FunctionDef(
                name=mnm,
                args=copy.deepcopy(am.args),
                body=[ast.Return(value=_zero_expr_for_ann(am.returns))],
                decorator_list=[],
                returns=copy.deepcopy(am.returns),
            )
            shared_methods.append(stub_m)

        # Bridge attrs that are a field on one sibling and a read-only `@property` on the other.
        bridged_props: list[tuple[str, ast.expr, ast.ClassDef]] = []
        for fnm, fann in a_fields.items():
            b_prop_ret = b_props[fnm].returns if fnm in b_props else None
            if b_prop_ret is not None and _norm_ann(fann) == _norm_ann(b_prop_ret):
                bridged_props.append((fnm, copy.deepcopy(fann), a_cls))
        for fnm, fann in b_fields.items():
            a_prop_ret = a_props[fnm].returns if fnm in a_props else None
            if a_prop_ret is not None and _norm_ann(fann) == _norm_ann(a_prop_ret):
                bridged_props.append((fnm, copy.deepcopy(fann), b_cls))

        if len(shared_fields) < 3 and (len(shared_fields) < 2 or not shared_methods):
            continue

        base_name = f"_CompatBase_{a_name}_{b_name}"
        base_body: list[ast.stmt] = []
        for fnm, fann in shared_fields:
            base_body.append(
                ast.AnnAssign(
                    target=ast.Name(fnm, ast.Store()),
                    annotation=fann,
                    value=None,
                    simple=1,
                )
            )
        for pnm, pann, field_owner in bridged_props:
            priv_nm = f"_{pnm}"
            base_body.append(
                ast.FunctionDef(
                    name=pnm,
                    args=ast.arguments(
                        posonlyargs=[],
                        args=[ast.arg(arg="self")],
                        vararg=None,
                        kwonlyargs=[],
                        kw_defaults=[],
                        kwarg=None,
                        defaults=[],
                    ),
                    body=[ast.Return(value=_zero_expr_for_ann(pann))],
                    decorator_list=[ast.Name("property", ast.Load())],
                    returns=copy.deepcopy(pann),
                )
            )
            # Store bridged field under `_<name>` on the field-owning sibling + expose `@property`.
            for m_own in field_owner.body:
                if (
                    isinstance(m_own, ast.AnnAssign)
                    and isinstance(m_own.target, ast.Name)
                    and m_own.target.id == pnm
                ):
                    m_own.target.id = priv_nm
                    continue
                if not isinstance(m_own, ast.FunctionDef):
                    continue
                for nd in ast.walk(m_own):
                    if (
                        isinstance(nd, ast.Attribute)
                        and isinstance(nd.value, ast.Name)
                        and nd.value.id == "self"
                        and nd.attr == pnm
                    ):
                        nd.attr = priv_nm
            field_owner.body.append(
                ast.FunctionDef(
                    name=pnm,
                    args=ast.arguments(
                        posonlyargs=[],
                        args=[ast.arg(arg="self")],
                        vararg=None,
                        kwonlyargs=[],
                        kw_defaults=[],
                        kwarg=None,
                        defaults=[],
                    ),
                    body=[
                        ast.Return(
                            value=ast.Attribute(
                                ast.Name("self", ast.Load()), priv_nm, ast.Load()
                            )
                        )
                    ],
                    decorator_list=[ast.Name("property", ast.Load())],
                    returns=copy.deepcopy(pann),
                )
            )
            # Rewrite external writes `x.<pnm> = ...` / `x.<pnm> += ...` to `x._<pnm>` since
            # the other sibling's `<pnm>` is a read-only `@property`.
            for nd in ast.walk(tree):
                if isinstance(nd, ast.AugAssign) and isinstance(nd.target, ast.Attribute):
                    if nd.target.attr == pnm:
                        nd.target.attr = priv_nm
                elif isinstance(nd, ast.Assign):
                    for tgt in nd.targets:
                        if isinstance(tgt, ast.Attribute) and tgt.attr == pnm:
                            tgt.attr = priv_nm

        base_body.extend(shared_methods)
        base_cls = ast.ClassDef(
            name=base_name,
            bases=[],
            keywords=[],
            body=base_body,
            decorator_list=[],
        )
        ast.fix_missing_locations(base_cls)
        a_cls.bases.append(ast.Name(base_name, ast.Load()))
        b_cls.bases.append(ast.Name(base_name, ast.Load()))
        ast.fix_missing_locations(a_cls)
        ast.fix_missing_locations(b_cls)
        idx_ins = min(tree.body.index(a_cls), tree.body.index(b_cls))
        tree.body.insert(idx_ins, base_cls)
        used_classes.add(a_name)
        used_classes.add(b_name)

        _hoist_branch_union_locals(tree, base_name, a_name, b_name, cls_field_anns)
        if (a_name, b_name) in isinstance_pairs:
            _replace_any_for_base(tree, base_name, a_name, b_name)


def hoist_shared_subclass_members(tree: ast.Module) -> None:
    """Hoist fields and `@property`/methods declared in all subclasses onto their shared base."""
    cls_map: dict[str, ast.ClassDef] = {
        st.name: st
        for st in tree.body
        if isinstance(st, ast.ClassDef) and not st.name.startswith("mod_")
    }
    subs_of: dict[str, list[ast.ClassDef]] = {}
    for cls in cls_map.values():
        if (
            len(cls.bases) == 1
            and isinstance(cls.bases[0], ast.Name)
            and cls.bases[0].id in cls_map
        ):
            subs_of.setdefault(cls.bases[0].id, []).append(cls)
    if not subs_of:
        return
    _mod_consts, cls_field_anns = _collect_cls_field_anns(tree)
    for b_name, subs in subs_of.items():
        if len(subs) < 2:
            continue
        base_cls = cls_map[b_name]
        existing_fields = {
            st.target.id
            for st in base_cls.body
            if isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name)
        }
        init_b = next(
            (m for m in base_cls.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
            None,
        )
        if init_b is not None:
            for nd in ast.walk(init_b):
                if (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Attribute)
                    and isinstance(nd.targets[0].value, ast.Name)
                    and nd.targets[0].value.id == "self"
                ):
                    existing_fields.add(nd.targets[0].attr)
        existing_methods = {
            m.name for m in base_cls.body if isinstance(m, ast.FunctionDef)
        }

        # Hoist fields shared across all direct subclasses with matching types.
        first_sub_fields = {
            k[1]: v for k, v in cls_field_anns.items() if k[0] == subs[0].name
        }
        for fnm, fann in first_sub_fields.items():
            if fnm in existing_fields:
                continue
            fsig = _norm_ann(fann)
            if all(
                (s.name, fnm) in cls_field_anns and _norm_ann(cls_field_anns[(s.name, fnm)]) == fsig
                for s in subs[1:]
            ):
                base_cls.body.insert(
                    0,
                    ast.AnnAssign(
                        target=ast.Name(fnm, ast.Store()),
                        annotation=copy.deepcopy(fann),
                        value=None,
                        simple=1,
                    ),
                )
                existing_fields.add(fnm)

        # Hoist `@property` / methods shared across all direct subclasses with matching signatures.
        first_methods = {
            m.name: m
            for m in subs[0].body
            if isinstance(m, ast.FunctionDef) and m.name != "__init__"
        }
        for mnm, fm in first_methods.items():
            if mnm in existing_methods or fm.returns is None:
                continue
            is_p = _is_property(fm)
            ok_m = True
            for s in subs[1:]:
                sm = next(
                    (
                        x
                        for x in s.body
                        if isinstance(x, ast.FunctionDef) and x.name == mnm
                    ),
                    None,
                )
                if (
                    sm is None
                    or _is_property(sm) != is_p
                    or sm.returns is None
                    or _norm_ann(sm.returns) != _norm_ann(fm.returns)
                    or len(sm.args.args) != len(fm.args.args)
                ):
                    ok_m = False
                    break
            if ok_m:
                stub = ast.FunctionDef(
                    name=mnm,
                    args=copy.deepcopy(fm.args),
                    body=[ast.Return(value=_zero_expr_for_ann(fm.returns))],
                    decorator_list=[ast.Name("property", ast.Load())] if is_p else [],
                    returns=copy.deepcopy(fm.returns),
                )
                base_cls.body.append(stub)
                existing_methods.add(mnm)
        ast.fix_missing_locations(base_cls)
