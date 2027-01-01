"""Opt-in `--compat` rewrite: fixed-schema bare `dict` records to typed `@dataclass` structs."""

from __future__ import annotations

import ast
import copy


def _is_const_str_dict(node: ast.expr) -> tuple[list[str], list[ast.expr]] | None:
    if not isinstance(node, ast.Dict) or not node.keys:
        return None
    keys: list[str] = []
    vals: list[ast.expr] = []
    for k, v in zip(node.keys, node.values, strict=True):
        if not isinstance(k, ast.Constant) or not isinstance(k.value, str):
            return None
        keys.append(k.value)
        vals.append(v)
    if len(set(keys)) != len(keys):
        return None
    return keys, vals


def _is_bare_dict_name(node: ast.expr) -> bool:
    return isinstance(node, ast.Name) and node.id in ("dict", "Dict")


def _join_simple_ann(a: ast.expr, b: ast.expr) -> ast.expr | None:
    """Join two simple type annotations, widening `int`/`float` including inside tuples/lists."""
    if ast.unparse(a) == ast.unparse(b):
        return copy.deepcopy(a)
    if (
        isinstance(a, ast.Name)
        and isinstance(b, ast.Name)
        and {a.id, b.id} == {"int", "float"}
    ):
        return ast.Name("float", ast.Load())
    if (
        isinstance(a, ast.Subscript)
        and isinstance(b, ast.Subscript)
        and isinstance(a.value, ast.Name)
        and isinstance(b.value, ast.Name)
        and a.value.id == b.value.id == "tuple"
        and isinstance(a.slice, ast.Tuple)
        and isinstance(b.slice, ast.Tuple)
        and len(a.slice.elts) == len(b.slice.elts)
    ):
        joined_t = [
            _join_simple_ann(ea, eb)
            for ea, eb in zip(a.slice.elts, b.slice.elts, strict=True)
        ]
        if all(x is not None for x in joined_t):
            return ast.Subscript(
                ast.Name("tuple", ast.Load()),
                ast.Tuple([x for x in joined_t if x is not None], ast.Load()),
                ast.Load(),
            )
    if (
        isinstance(a, ast.Subscript)
        and isinstance(b, ast.Subscript)
        and isinstance(a.value, ast.Name)
        and isinstance(b.value, ast.Name)
        and a.value.id == b.value.id == "list"
    ):
        j_el = _join_simple_ann(a.slice, b.slice)
        if j_el is not None:
            return ast.Subscript(ast.Name("list", ast.Load()), j_el, ast.Load())
    return None


def _infer_simple_ann(
    expr: ast.expr,
    local_env: dict[str, ast.expr],
    field_env: dict[str, ast.expr],
    mod_dict_vals: dict[str, ast.expr] | None = None,
) -> ast.expr | None:
    if (
        mod_dict_vals
        and isinstance(expr, ast.Subscript)
        and isinstance(expr.value, ast.Name)
        and expr.value.id in mod_dict_vals
    ):
        return copy.deepcopy(mod_dict_vals[expr.value.id])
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
    if isinstance(expr, ast.Name) and expr.id in local_env:
        return copy.deepcopy(local_env[expr.id])
    if (
        isinstance(expr, ast.Attribute)
        and isinstance(expr.value, ast.Name)
        and expr.value.id == "self"
        and expr.attr in field_env
    ):
        return copy.deepcopy(field_env[expr.attr])
    if isinstance(expr, ast.List) and expr.elts:
        sub_l = [_infer_simple_ann(e, local_env, field_env, mod_dict_vals) for e in expr.elts]
        if all(s is not None for s in sub_l):
            acc = sub_l[0]
            assert acc is not None
            for s in sub_l[1:]:
                assert s is not None
                nxt = _join_simple_ann(acc, s)
                if nxt is None:
                    acc = None
                    break
                acc = nxt
            if acc is not None:
                return ast.Subscript(ast.Name("list", ast.Load()), acc, ast.Load())
        return None
    if isinstance(expr, ast.Tuple) and expr.elts:
        sub = [_infer_simple_ann(e, local_env, field_env, mod_dict_vals) for e in expr.elts]
        if all(s is not None for s in sub):
            return ast.Subscript(
                ast.Name("tuple", ast.Load()),
                ast.Tuple([s for s in sub if s is not None], ast.Load()),
                ast.Load(),
            )
        return None
    if isinstance(expr, ast.BinOp) and isinstance(expr.op, (ast.Add, ast.Sub, ast.Mult)):
        lt = _infer_simple_ann(expr.left, local_env, field_env)
        rt = _infer_simple_ann(expr.right, local_env, field_env)
        if isinstance(lt, ast.Name) and lt.id == "float":
            return lt
        if isinstance(rt, ast.Name) and rt.id == "float":
            return rt
        if isinstance(lt, ast.Name) and lt.id == "int":
            return lt
        return rt
    if (
        isinstance(expr, ast.Call)
        and isinstance(expr.func, ast.Name)
        and expr.func.id in ("int", "float", "str", "bool")
    ):
        return ast.Name(expr.func.id, ast.Load())
    if (
        isinstance(expr, ast.Call)
        and isinstance(expr.func, ast.Name)
        and expr.func.id == "list"
        and len(expr.args) == 1
    ):
        arg_ty = _infer_simple_ann(expr.args[0], local_env, field_env)
        if arg_ty is not None:
            return copy.deepcopy(arg_ty)
    if isinstance(expr, ast.ListComp) and len(expr.generators) == 1:
        gen = expr.generators[0]
        if isinstance(gen.target, ast.Name):
            it_ty = _infer_simple_ann(gen.iter, local_env, field_env)
            if (
                isinstance(it_ty, ast.Subscript)
                and isinstance(it_ty.value, ast.Name)
                and it_ty.value.id in ("list", "List")
                and isinstance(expr.elt, ast.Call)
                and isinstance(expr.elt.func, ast.Name)
                and expr.elt.func.id == "list"
            ):
                return ast.Subscript(
                    ast.Name("list", ast.Load()),
                    copy.deepcopy(it_ty.slice),
                    ast.Load(),
                )
    return None


def _make_record_cls(name: str, fields: list[tuple[str, ast.expr]]) -> ast.ClassDef:
    body: list[ast.stmt] = [
        ast.AnnAssign(
            target=ast.Name(id=fn, ctx=ast.Store()),
            annotation=copy.deepcopy(fty),
            value=None,
            simple=1,
        )
        for fn, fty in fields
    ]
    cls = ast.ClassDef(
        name=name,
        bases=[],
        keywords=[],
        body=body,
        decorator_list=[ast.Name(id="dataclass", ctx=ast.Load())],
    )
    ast.fix_missing_locations(cls)
    return cls


def _make_record_call(name: str, vals: list[ast.expr]) -> ast.Call:
    call = ast.Call(func=ast.Name(id=name, ctx=ast.Load()), args=vals, keywords=[])
    ast.fix_missing_locations(call)
    return call


def _ensure_dataclass_import(tree: ast.Module) -> None:
    for st in tree.body:
        if (
            isinstance(st, ast.ImportFrom)
            and st.module == "dataclasses"
            and any(a.name == "dataclass" for a in st.names)
        ):
            return
    imp = ast.ImportFrom(
        module="dataclasses", names=[ast.alias(name="dataclass", asname=None)], level=0
    )
    insert_at = 0
    while insert_at < len(tree.body):
        cur_st = tree.body[insert_at]
        if isinstance(cur_st, ast.Expr) or (
            isinstance(cur_st, ast.ImportFrom) and cur_st.module == "__future__"
        ):
            insert_at += 1
        else:
            break
    tree.body.insert(insert_at, imp)


def _rewrite_module_list_of_dicts(tree: ast.Module) -> list[ast.ClassDef]:
    """Rewrite module `NAME = [{k: v, ...}, ...]` + bare `dict` getters/params."""
    mod_dict_vals: dict[str, ast.expr] = {}
    for st_d in tree.body:
        d_nm: str | None = None
        d_val: ast.expr | None = None
        if (
            isinstance(st_d, ast.Assign)
            and len(st_d.targets) == 1
            and isinstance(st_d.targets[0], ast.Name)
        ):
            d_nm = st_d.targets[0].id
            d_val = st_d.value
        elif (
            isinstance(st_d, ast.AnnAssign)
            and isinstance(st_d.target, ast.Name)
            and st_d.value is not None
        ):
            d_nm = st_d.target.id
            d_val = st_d.value
        if d_nm is not None and isinstance(d_val, ast.Dict) and d_val.values:
            v_anns = [_infer_simple_ann(v, {}, {}) for v in d_val.values]
            if all(a is not None for a in v_anns):
                v_sigs = {ast.unparse(a) for a in v_anns if a is not None}
                if len(v_sigs) == 1 and v_anns[0] is not None:
                    mod_dict_vals[d_nm] = v_anns[0]

    created: list[ast.ClassDef] = []
    rec_names: dict[str, str] = {}
    rec_keys: dict[str, set[str]] = {}

    for i, st in enumerate(tree.body):
        tgt_name: str | None = None
        list_val: ast.expr | None = None
        if (
            isinstance(st, ast.Assign)
            and len(st.targets) == 1
            and isinstance(st.targets[0], ast.Name)
        ):
            tgt_name = st.targets[0].id
            list_val = st.value
        elif (
            isinstance(st, ast.AnnAssign)
            and isinstance(st.target, ast.Name)
            and st.value is not None
            and isinstance(st.annotation, ast.Subscript)
            and isinstance(st.annotation.value, ast.Name)
            and st.annotation.value.id in ("list", "List")
            and _is_bare_dict_name(st.annotation.slice)
        ):
            tgt_name = st.target.id
            list_val = st.value
        if (
            tgt_name is not None
            and isinstance(list_val, ast.List)
            and len(list_val.elts) >= 2
        ):
            parsed = [_is_const_str_dict(e) for e in list_val.elts]
            if not all(p is not None for p in parsed):
                continue
            first = parsed[0]
            assert first is not None
            keys0, _vals0 = first
            if not all(p is not None and p[0] == keys0 for p in parsed[1:]):
                continue
            ftys: list[tuple[str, ast.expr]] = []
            ok = True
            for idx_k, k in enumerate(keys0):
                base_ann: ast.expr | None = None
                base_sig: str | None = None
                has_none = False
                for p in parsed:
                    assert p is not None
                    ev = p[1][idx_k]
                    if isinstance(ev, ast.Constant) and ev.value is None:
                        has_none = True
                        continue
                    if isinstance(ev, ast.List) and not ev.elts:
                        continue
                    ann = _infer_simple_ann(ev, {}, {}, mod_dict_vals)
                    if ann is None:
                        ok = False
                        break
                    sig_a = ast.unparse(ann)
                    if base_ann is None:
                        base_ann = ann
                        base_sig = sig_a
                    elif base_sig != sig_a:
                        joined_ann = _join_simple_ann(base_ann, ann)
                        if joined_ann is None:
                            ok = False
                            break
                        base_ann = joined_ann
                        base_sig = ast.unparse(joined_ann)
                if not ok or base_ann is None:
                    ok = False
                    break
                if has_none:
                    base_ann = ast.BinOp(
                        left=base_ann, op=ast.BitOr(), right=ast.Constant(None)
                    )
                ftys.append((k, base_ann))
            if not ok:
                continue
            rname = f"_CompatRec_{tgt_name}"
            created.append(_make_record_cls(rname, ftys))
            rec_names[tgt_name] = rname
            rec_keys[rname] = set(keys0)
            new_elts: list[ast.expr] = []
            for p in parsed:
                assert p is not None
                new_elts.append(_make_record_call(rname, p[1]))
            list_val.elts = new_elts
            if isinstance(st, ast.AnnAssign):
                st.annotation = ast.Subscript(
                    ast.Name("list", ast.Load()),
                    ast.Name(rname, ast.Load()),
                    ast.Load(),
                )
            tree.body[i] = st

    if not rec_names:
        return []

    def _is_list_bare_dict(ann: ast.expr | None) -> bool:
        return (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and ann.value.id in ("list", "List")
            and _is_bare_dict_name(ann.slice)
        )

    def _is_opt_bare_dict(ann: ast.expr | None) -> bool:
        return (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and ann.value.id == "Optional"
            and _is_bare_dict_name(ann.slice)
        )

    # Track functions/properties returning `NAME[...]` or `list[NAME]` with bare `dict` annotations.
    prop_rec: dict[str, str] = {}
    fn_list_rec: dict[str, str] = {}
    field_list_rec: dict[str, str] = {}  # self.<field> -> rname (for list[rname])
    field_opt_rec: dict[str, str] = {}   # self.<field> -> rname (for Optional[rname])
    cls_field_rec: dict[tuple[str, str], str] = {}  # (cls_name, attr) -> rname
    cls_list_attr: dict[tuple[str, str], str] = {}  # (cls_name, attr) -> elem_cls_name
    for cls_c in tree.body:
        if not isinstance(cls_c, ast.ClassDef):
            continue
        for m_c in cls_c.body:
            if isinstance(m_c, ast.FunctionDef) and m_c.name == "__init__":
                for b_c in m_c.body:
                    if (
                        isinstance(b_c, ast.AnnAssign)
                        and isinstance(b_c.target, ast.Attribute)
                        and isinstance(b_c.target.value, ast.Name)
                        and b_c.target.value.id == "self"
                    ) and (
                        isinstance(b_c.annotation, ast.Subscript)
                        and isinstance(b_c.annotation.value, ast.Name)
                        and b_c.annotation.value.id in ("list", "List")
                        and isinstance(b_c.annotation.slice, ast.Name)
                    ):
                        cls_list_attr[(cls_c.name, b_c.target.attr)] = b_c.annotation.slice.id
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.returns is not None:
            if _is_bare_dict_name(node.returns):
                for b in node.body:
                    if (
                        isinstance(b, ast.Return)
                        and isinstance(b.value, ast.Subscript)
                        and isinstance(b.value.value, ast.Name)
                        and b.value.value.id in rec_names
                    ):
                        rname = rec_names[b.value.value.id]
                        prop_rec[node.name] = rname
                        node.returns = ast.Name(id=rname, ctx=ast.Load())
            elif _is_list_bare_dict(node.returns):
                matched_lr: set[str] = set()
                for ret_nd in ast.walk(node):
                    if not isinstance(ret_nd, ast.Return) or ret_nd.value is None:
                        continue
                    rv = ret_nd.value
                    if (
                        isinstance(rv, ast.Call)
                        and isinstance(rv.func, ast.Name)
                        and rv.func.id == "list"
                        and len(rv.args) == 1
                        and isinstance(rv.args[0], ast.Name)
                        and rv.args[0].id in rec_names
                    ):
                        matched_lr.add(rec_names[rv.args[0].id])
                    elif (
                        isinstance(rv, ast.ListComp)
                        and len(rv.generators) == 1
                        and isinstance(rv.generators[0].iter, ast.Name)
                        and rv.generators[0].iter.id in rec_names
                    ):
                        matched_lr.add(rec_names[rv.generators[0].iter.id])
                if len(matched_lr) == 1:
                    rname_l = next(iter(matched_lr))
                    fn_list_rec[node.name] = rname_l
                    node.returns = ast.Subscript(
                        ast.Name("list", ast.Load()),
                        ast.Name(rname_l, ast.Load()),
                        ast.Load(),
                    )

    # First pass: infer class fields `self.pool: List[Dict]` / `self.x: Optional[Dict]`
    # from assignments involving `rec_names`, `fn_list_rec`, `prop_rec`.
    def _list_rec_of_expr(
        expr: ast.expr, local_recs: dict[str, str], local_lists: dict[str, str]
    ) -> str | None:
        if isinstance(expr, ast.Name):
            if expr.id in rec_names:
                return rec_names[expr.id]
            return local_lists.get(expr.id)
        if (
            isinstance(expr, ast.Attribute)
            and isinstance(expr.value, ast.Name)
            and expr.value.id == "self"
            and expr.attr in field_list_rec
        ):
            return field_list_rec[expr.attr]
        if isinstance(expr, ast.Call):
            if isinstance(expr.func, ast.Attribute):
                if expr.func.attr in fn_list_rec:
                    return fn_list_rec[expr.func.attr]
                if expr.func.attr == "sample" and len(expr.args) == 2:
                    return _list_rec_of_expr(expr.args[0], local_recs, local_lists)
            if isinstance(expr.func, ast.Name):
                if expr.func.id in fn_list_rec:
                    return fn_list_rec[expr.func.id]
                if expr.func.id == "mod_random__sample" and len(expr.args) == 2:
                    return _list_rec_of_expr(expr.args[0], local_recs, local_lists)
                if expr.func.id == "list" and len(expr.args) == 1:
                    return _list_rec_of_expr(expr.args[0], local_recs, local_lists)
        if (
            isinstance(expr, ast.ListComp)
            and len(expr.generators) == 1
        ):
            return _list_rec_of_expr(expr.generators[0].iter, local_recs, local_lists)
        if isinstance(expr, ast.Subscript) and isinstance(expr.slice, ast.Slice):
            return _list_rec_of_expr(expr.value, local_recs, local_lists)
        if isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Add):
            lr = _list_rec_of_expr(expr.left, local_recs, local_lists)
            rr = _list_rec_of_expr(expr.right, local_recs, local_lists)
            if lr is not None and (rr is None or rr == lr):
                return lr
            if rr is not None and lr is None:
                return rr
        if isinstance(expr, ast.List) and len(expr.elts) == 1:
            return _rec_of_expr(expr.elts[0], local_recs, local_lists)
        return None

    def _rec_of_expr(
        expr: ast.expr, local_recs: dict[str, str], local_lists: dict[str, str] | None = None
    ) -> str | None:
        ll = local_lists or {}
        if isinstance(expr, ast.Name) and expr.id in local_recs:
            return local_recs[expr.id]
        if isinstance(expr, ast.Attribute):
            if isinstance(expr.value, ast.Name) and expr.value.id == "self":
                if expr.attr in prop_rec:
                    return prop_rec[expr.attr]
                if expr.attr in field_opt_rec:
                    return field_opt_rec[expr.attr]
            for (_cn, an), rn_a in cls_field_rec.items():
                if expr.attr == an:
                    return rn_a
        if isinstance(expr, ast.Subscript) and not isinstance(expr.slice, ast.Slice):
            if isinstance(expr.value, ast.Name) and expr.value.id in rec_names:
                return rec_names[expr.value.id]
            lr = _list_rec_of_expr(expr.value, local_recs, ll)
            if lr is not None:
                return lr
        if (
            isinstance(expr, ast.Call)
            and isinstance(expr.func, ast.Attribute)
            and expr.func.attr == "pop"
        ):
            return _list_rec_of_expr(expr.func.value, local_recs, ll)
        return None

    # Fixed-point propagation for class fields, local vars, and function parameters.
    param_rec: dict[int, dict[str, str]] = {}
    cls_field_decls: dict[tuple[str, str], ast.AnnAssign] = {}
    cls_method_map: list[tuple[str, ast.FunctionDef, bool]] = []
    for cls_c in tree.body:
        if not isinstance(cls_c, ast.ClassDef):
            continue
        for m_c in cls_c.body:
            if not isinstance(m_c, ast.FunctionDef):
                continue
            is_st = any(
                isinstance(d, ast.Name) and d.id == "staticmethod" for d in m_c.decorator_list
            )
            cls_method_map.append((cls_c.name, m_c, not is_st))
            if m_c.name == "__init__":
                for b_c in m_c.body:
                    if (
                        isinstance(b_c, ast.AnnAssign)
                        and isinstance(b_c.target, ast.Attribute)
                        and isinstance(b_c.target.value, ast.Name)
                        and b_c.target.value.id == "self"
                    ):
                        cls_field_decls[(cls_c.name, b_c.target.attr)] = b_c

    all_fns: list[tuple[str | None, ast.FunctionDef, bool]] = [
        (cn, m, im) for cn, m, im in cls_method_map
    ]
    for st in tree.body:
        if isinstance(st, ast.FunctionDef):
            all_fns.append((None, st, False))

    fn_local_envs: dict[int, tuple[dict[str, str], dict[str, str]]] = {}
    for _ in range(4):
        changed = False
        for cn, fn, _im in all_fns:
            lrecs: dict[str, str] = dict(param_rec.get(id(fn), {}))
            llists: dict[str, str] = {}
            for nd in ast.walk(fn):
                if (
                    isinstance(nd, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp))
                    and len(nd.generators) == 1
                ):
                    gen = nd.generators[0]
                    if isinstance(gen.target, ast.Name):
                        glr = _list_rec_of_expr(gen.iter, lrecs, llists)
                        if glr is not None:
                            lrecs.setdefault(gen.target.id, glr)
                elif isinstance(nd, ast.For):
                    if isinstance(nd.target, ast.Name):
                        flr = _list_rec_of_expr(nd.iter, lrecs, llists)
                        if flr is not None:
                            lrecs[nd.target.id] = flr
                    elif (
                        isinstance(nd.target, ast.Tuple)
                        and isinstance(nd.iter, ast.Call)
                        and isinstance(nd.iter.func, ast.Name)
                        and nd.iter.func.id == "enumerate"
                        and len(nd.target.elts) == 2
                        and nd.iter.args
                        and isinstance(nd.target.elts[1], ast.Name)
                    ):
                        elr = _list_rec_of_expr(nd.iter.args[0], lrecs, llists)
                        if elr is not None:
                            lrecs[nd.target.elts[1].id] = elr
                    elif (
                        isinstance(nd.target, ast.Tuple)
                        and isinstance(nd.iter, ast.Call)
                        and isinstance(nd.iter.func, ast.Name)
                        and nd.iter.func.id == "zip"
                    ):
                        for te, ze in zip(nd.target.elts, nd.iter.args, strict=False):
                            if isinstance(te, ast.Name):
                                zlr = _list_rec_of_expr(ze, lrecs, llists)
                                if zlr is not None:
                                    lrecs[te.id] = zlr
                elif (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                ):
                    tgt = nd.targets[0]
                    if isinstance(tgt, ast.Name):
                        lr_v = _list_rec_of_expr(nd.value, lrecs, llists)
                        if lr_v is not None:
                            llists[tgt.id] = lr_v
                        else:
                            rr_v = _rec_of_expr(nd.value, lrecs, llists)
                            if rr_v is not None:
                                lrecs[tgt.id] = rr_v
                    elif (
                        isinstance(tgt, ast.Attribute)
                        and isinstance(tgt.value, ast.Name)
                        and tgt.value.id == "self"
                        and cn is not None
                    ):
                        decl = cls_field_decls.get((cn, tgt.attr))
                        if decl is not None:
                            if _is_list_bare_dict(decl.annotation):
                                lr_f = _list_rec_of_expr(nd.value, lrecs, llists)
                                if lr_f is not None and tgt.attr not in field_list_rec:
                                    field_list_rec[tgt.attr] = lr_f
                                    decl.annotation = ast.Subscript(
                                        ast.Name("list", ast.Load()),
                                        ast.Name(lr_f, ast.Load()),
                                        ast.Load(),
                                    )
                                    changed = True
                            elif _is_opt_bare_dict(decl.annotation):
                                rr_f = _rec_of_expr(nd.value, lrecs, llists)
                                if rr_f is not None and tgt.attr not in field_opt_rec:
                                    field_opt_rec[tgt.attr] = rr_f
                                    cls_field_rec[(cn, tgt.attr)] = rr_f
                                    decl.annotation = ast.Subscript(
                                        ast.Name("Optional", ast.Load()),
                                        ast.Name(rr_f, ast.Load()),
                                        ast.Load(),
                                    )
                                    changed = True
                        else:
                            rr_f = _rec_of_expr(nd.value, lrecs, llists)
                            if rr_f is not None and (cn, tgt.attr) not in cls_field_rec:
                                cls_field_rec[(cn, tgt.attr)] = rr_f
                                changed = True
            fn_local_envs[id(fn)] = (lrecs, llists)

        # Propagate through call sites to bare `param: dict` / `Dict` parameters.
        for call in ast.walk(tree):
            if not isinstance(call, ast.Call):
                continue
            target_fn: str | None = None
            is_method = False
            if isinstance(call.func, ast.Attribute):
                target_fn = call.func.attr
                is_method = True
            elif isinstance(call.func, ast.Name):
                target_fn = call.func.id
            if target_fn is None:
                continue
            # Find enclosing caller local env.
            caller_recs: dict[str, str] = {}
            caller_lists: dict[str, str] = {}
            for _cn, fn_c, _im in all_fns:
                if any(n is call for n in ast.walk(fn_c)):
                    caller_recs, caller_lists = fn_local_envs.get(id(fn_c), ({}, {}))
                    break
            for a_idx, arg in enumerate(call.args):
                rn = _rec_of_expr(arg, caller_recs, caller_lists)
                if rn is None:
                    continue
                for _cn2, fn_t, im_t in all_fns:
                    if fn_t.name != target_fn:
                        continue
                    p_idx = a_idx + (1 if (is_method and im_t) else 0)
                    if p_idx < len(fn_t.args.args):
                        param = fn_t.args.args[p_idx]
                        if param.annotation is not None and _is_bare_dict_name(param.annotation):
                            param.annotation = ast.Name(id=rn, ctx=ast.Load())
                            param_rec.setdefault(id(fn_t), {})[param.arg] = rn
                            changed = True
        if not changed:
            break

    def _rewrite_subscripts(
        stmts: list[ast.stmt], local_recs: dict[str, str], local_lists: dict[str, str]
    ) -> None:
        class _Sub(ast.NodeTransformer):
            def __init__(self, env: dict[str, str], lenv: dict[str, str]) -> None:
                self._env = env
                self._lenv = lenv

            def _visit_comp(
                self, node: ast.ListComp | ast.SetComp | ast.DictComp | ast.GeneratorExp
            ) -> ast.AST:
                prev = self._env
                nxt = dict(prev)
                for gen in node.generators:
                    if isinstance(gen.target, ast.Name):
                        glr = _list_rec_of_expr(gen.iter, prev, self._lenv)
                        if glr is not None:
                            nxt[gen.target.id] = glr
                self._env = nxt
                res = self.generic_visit(node)
                self._env = prev
                return res

            def visit_ListComp(self, node: ast.ListComp) -> ast.AST:
                return self._visit_comp(node)

            def visit_SetComp(self, node: ast.SetComp) -> ast.AST:
                return self._visit_comp(node)

            def visit_DictComp(self, node: ast.DictComp) -> ast.AST:
                return self._visit_comp(node)

            def visit_GeneratorExp(self, node: ast.GeneratorExp) -> ast.AST:
                return self._visit_comp(node)

            def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
                node = self.generic_visit(node)  # type: ignore[assignment]
                if not (isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str)):
                    return node
                key = node.slice.value
                rn = _rec_of_expr(node.value, self._env, self._lenv)
                if rn is not None and key in rec_keys[rn]:
                    rep = ast.Attribute(value=node.value, attr=key, ctx=node.ctx)
                    return ast.copy_location(rep, node)
                return node

            def visit_Call(self, node: ast.Call) -> ast.AST:
                node = self.generic_visit(node)  # type: ignore[assignment]
                if (
                    isinstance(node.func, ast.Attribute)
                    and node.func.attr == "get"
                    and node.args
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)
                ):
                    key = node.args[0].value
                    rn = _rec_of_expr(node.func.value, self._env, self._lenv)
                    if rn is not None and key in rec_keys[rn]:
                        rep = ast.Attribute(value=node.func.value, attr=key, ctx=ast.Load())
                        return ast.copy_location(rep, node)
                return node

        sub = _Sub(local_recs, local_lists)
        for st in stmts:
            if isinstance(st, ast.Assign):
                st.value = sub.visit(st.value)
                if len(st.targets) == 1 and isinstance(st.targets[0], ast.Name):
                    lv = _list_rec_of_expr(st.value, local_recs, local_lists)
                    if lv is not None:
                        local_lists[st.targets[0].id] = lv
                        local_recs.pop(st.targets[0].id, None)
                    else:
                        rn = _rec_of_expr(st.value, local_recs, local_lists)
                        if rn is not None:
                            local_recs[st.targets[0].id] = rn
                            local_lists.pop(st.targets[0].id, None)
                        else:
                            local_recs.pop(st.targets[0].id, None)
                            local_lists.pop(st.targets[0].id, None)
                else:
                    for tgt in st.targets:
                        sub.visit(tgt)
            elif isinstance(st, ast.AnnAssign):
                if st.value is not None:
                    st.value = sub.visit(st.value)
                    if isinstance(st.target, ast.Name):
                        lv = _list_rec_of_expr(st.value, local_recs, local_lists)
                        if lv is not None:
                            local_lists[st.target.id] = lv
                            if _is_list_bare_dict(st.annotation):
                                st.annotation = ast.Subscript(
                                    ast.Name("list", ast.Load()),
                                    ast.Name(lv, ast.Load()),
                                    ast.Load(),
                                )
                        else:
                            rn = _rec_of_expr(st.value, local_recs, local_lists)
                            if rn is not None:
                                local_recs[st.target.id] = rn
                                if _is_bare_dict_name(st.annotation):
                                    st.annotation = ast.Name(id=rn, ctx=ast.Load())
                            else:
                                local_recs.pop(st.target.id, None)
            elif isinstance(st, ast.For):
                st.iter = sub.visit(st.iter)
                body_env = dict(local_recs)
                body_lenv = dict(local_lists)
                if isinstance(st.target, ast.Name):
                    flr = _list_rec_of_expr(st.iter, local_recs, local_lists)
                    if flr is not None:
                        body_env[st.target.id] = flr
                elif (
                    isinstance(st.target, ast.Tuple)
                    and isinstance(st.iter, ast.Call)
                    and isinstance(st.iter.func, ast.Name)
                    and st.iter.func.id == "enumerate"
                    and len(st.target.elts) == 2
                    and st.iter.args
                    and isinstance(st.target.elts[1], ast.Name)
                ):
                    elr = _list_rec_of_expr(st.iter.args[0], local_recs, local_lists)
                    if elr is not None:
                        body_env[st.target.elts[1].id] = elr
                elif (
                    isinstance(st.target, ast.Tuple)
                    and isinstance(st.iter, ast.Call)
                    and isinstance(st.iter.func, ast.Name)
                    and st.iter.func.id == "zip"
                ):
                    for te, ze in zip(st.target.elts, st.iter.args, strict=False):
                        if isinstance(te, ast.Name):
                            zlr = _list_rec_of_expr(ze, local_recs, local_lists)
                            if zlr is not None:
                                body_env[te.id] = zlr
                _rewrite_subscripts(st.body, body_env, body_lenv)
                _rewrite_subscripts(st.orelse, dict(local_recs), dict(local_lists))
            elif isinstance(st, (ast.If, ast.While)):
                st.test = sub.visit(st.test)
                _rewrite_subscripts(st.body, dict(local_recs), dict(local_lists))
                _rewrite_subscripts(st.orelse, dict(local_recs), dict(local_lists))
            elif isinstance(st, ast.With):
                for item in st.items:
                    item.context_expr = sub.visit(item.context_expr)
                _rewrite_subscripts(st.body, dict(local_recs), dict(local_lists))
            elif isinstance(st, ast.Try):
                _rewrite_subscripts(st.body, dict(local_recs), dict(local_lists))
                for h in st.handlers:
                    _rewrite_subscripts(h.body, dict(local_recs), dict(local_lists))
                _rewrite_subscripts(st.orelse, dict(local_recs), dict(local_lists))
                _rewrite_subscripts(st.finalbody, dict(local_recs), dict(local_lists))
            else:
                sub.visit(st)

    for _cn, node, _im in all_fns:
        lmap = dict(param_rec.get(id(node), {}))
        _rewrite_subscripts(node.body, lmap, {})

    return created


def _collect_class_field_anns(cls: ast.ClassDef) -> dict[str, ast.expr]:
    env: dict[str, ast.expr] = {}
    for st in cls.body:
        if isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name):
            env[st.target.id] = st.annotation
        elif isinstance(st, ast.FunctionDef) and st.name == "__init__":
            for b in st.body:
                if (
                    isinstance(b, ast.AnnAssign)
                    and isinstance(b.target, ast.Attribute)
                    and isinstance(b.target.value, ast.Name)
                    and b.target.value.id == "self"
                ):
                    env[b.target.attr] = b.annotation
    return env


def _default_expr_for_ann(ann: ast.expr) -> ast.expr | None:
    if isinstance(ann, ast.Name):
        if ann.id == "int":
            return ast.Constant(0)
        if ann.id == "float":
            return ast.Constant(0.0)
        if ann.id == "bool":
            return ast.Constant(False)
        if ann.id == "str":
            return ast.Constant("")
        return None
    if (
        isinstance(ann, ast.Subscript)
        and isinstance(ann.value, ast.Name)
        and ann.value.id in ("tuple", "Tuple")
        and isinstance(ann.slice, ast.Tuple)
        and ann.slice.elts
    ):
        parts: list[ast.expr] = []
        for elt in ann.slice.elts:
            d_elt = _default_expr_for_ann(elt)
            if d_elt is None:
                return None
            parts.append(d_elt)
        return ast.Tuple(elts=parts, ctx=ast.Load())
    return None


def _rewrite_class_dict_fields(tree: ast.Module) -> list[ast.ClassDef]:
    """Rewrite class `self.x: list[dict]` and `self.y: Optional[dict]` fixed-schema fields."""
    # Build lightweight class field/method return tables for list-comprehension inference.
    cls_field_anns: dict[str, dict[str, ast.expr]] = {}
    cls_method_rets: dict[str, dict[str, ast.expr]] = {}
    for cls_nd in tree.body:
        if not isinstance(cls_nd, ast.ClassDef) or cls_nd.name.startswith("mod_"):
            continue
        fmap = _collect_class_field_anns(cls_nd)
        mrets: dict[str, ast.expr] = {}
        for m_nd in cls_nd.body:
            if isinstance(m_nd, ast.FunctionDef):
                if m_nd.returns is not None:
                    mrets[m_nd.name] = m_nd.returns
                if m_nd.name == "__init__":
                    for b_st in m_nd.body:
                        if (
                            isinstance(b_st, ast.Assign)
                            and len(b_st.targets) == 1
                            and isinstance(b_st.targets[0], ast.Attribute)
                            and isinstance(b_st.targets[0].value, ast.Name)
                            and b_st.targets[0].value.id == "self"
                            and isinstance(b_st.value, ast.Call)
                            and isinstance(b_st.value.func, ast.Name)
                            and b_st.targets[0].attr not in fmap
                        ):
                            fmap[b_st.targets[0].attr] = ast.Name(
                                b_st.value.func.id, ast.Load()
                            )
        cls_field_anns[cls_nd.name] = fmap
        cls_method_rets[cls_nd.name] = mrets

    def _unwrap_opt_ann(ann: ast.expr | None) -> ast.expr | None:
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

    def _resolve_field_ann(
        expr: ast.expr, lenv: dict[str, ast.expr], fenv: dict[str, ast.expr]
    ) -> ast.expr | None:
        if isinstance(expr, ast.Name) and expr.id in lenv:
            return _unwrap_opt_ann(lenv[expr.id]) or lenv[expr.id]
        if isinstance(expr, ast.Attribute):
            if isinstance(expr.value, ast.Name) and expr.value.id == "self":
                fa = fenv.get(expr.attr)
                return (_unwrap_opt_ann(fa) or fa) if fa is not None else None
            base_ann = _resolve_field_ann(expr.value, lenv, fenv)
            if isinstance(base_ann, ast.Name) and base_ann.id in cls_field_anns:
                return cls_field_anns[base_ann.id].get(expr.attr)
        return None

    def _infer_rich_ann(
        expr: ast.expr,
        lenv: dict[str, ast.expr],
        fenv: dict[str, ast.expr],
    ) -> ast.expr | None:
        simple = _infer_simple_ann(expr, lenv, fenv)
        if simple is not None:
            return simple
        if (
            isinstance(expr, ast.Call)
            and isinstance(expr.func, ast.Attribute)
            and not expr.keywords
        ):
            recv_ann = _resolve_field_ann(expr.func.value, lenv, fenv)
            if isinstance(recv_ann, ast.Name) and recv_ann.id in cls_method_rets:
                ret_a = cls_method_rets[recv_ann.id].get(expr.func.attr)
                if ret_a is not None:
                    return copy.deepcopy(ret_a)
        if isinstance(expr, ast.ListComp) and len(expr.generators) == 1:
            gen = expr.generators[0]
            if isinstance(gen.target, ast.Name) and not gen.ifs:
                it_ann = _resolve_field_ann(gen.iter, lenv, fenv)
                if (
                    isinstance(it_ann, ast.Subscript)
                    and isinstance(it_ann.value, ast.Name)
                    and it_ann.value.id in ("list", "List")
                ):
                    inner_lenv = dict(lenv)
                    inner_lenv[gen.target.id] = it_ann.slice
                    elt_ann = _infer_rich_ann(expr.elt, inner_lenv, fenv)
                    if elt_ann is not None:
                        return ast.Subscript(
                            ast.Name("list", ast.Load()),
                            elt_ann,
                            ast.Load(),
                        )
        return None

    created: list[ast.ClassDef] = []
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef) or cls.name.startswith("mod_"):
            continue
        field_env = _collect_class_field_anns(cls)
        list_fields: dict[str, ast.AnnAssign] = {}
        opt_fields: dict[str, ast.AnnAssign] = {}
        none_assigns_init: list[tuple[int, ast.FunctionDef, ast.Assign, str]] = []
        for st in cls.body:
            if isinstance(st, ast.FunctionDef) and st.name == "__init__":
                for bi, b in enumerate(st.body):
                    if (
                        isinstance(b, ast.Assign)
                        and len(b.targets) == 1
                        and isinstance(b.targets[0], ast.Attribute)
                        and isinstance(b.targets[0].value, ast.Name)
                        and b.targets[0].value.id == "self"
                        and isinstance(b.value, ast.Constant)
                        and b.value.value is None
                    ):
                        none_assigns_init.append((bi, st, b, b.targets[0].attr))
                        continue
                    if not (
                        isinstance(b, ast.AnnAssign)
                        and isinstance(b.target, ast.Attribute)
                        and isinstance(b.target.value, ast.Name)
                        and b.target.value.id == "self"
                    ):
                        continue
                    ann = b.annotation
                    if (
                        isinstance(ann, ast.Subscript)
                        and isinstance(ann.value, ast.Name)
                        and ann.value.id in ("list", "List")
                        and _is_bare_dict_name(ann.slice)
                    ):
                        list_fields[b.target.attr] = b
                    elif (
                        isinstance(ann, ast.Subscript)
                        and isinstance(ann.value, ast.Name)
                        and ann.value.id == "Optional"
                        and _is_bare_dict_name(ann.slice)
                    ):
                        opt_fields[b.target.attr] = b

        # Also convert unannotated `self.x = None` when every non-None assignment in `cls`
        # is a const-str dict literal (so heterogeneous snapshots become typed dataclasses).
        for bi, init_fn, asg_b, anm in none_assigns_init:
            if anm in opt_fields or anm in field_env:
                continue
            other_vals: list[ast.expr] = []
            for m in cls.body:
                if not isinstance(m, ast.FunctionDef):
                    continue
                for nd in ast.walk(m):
                    if (
                        isinstance(nd, ast.Assign)
                        and len(nd.targets) == 1
                        and isinstance(nd.targets[0], ast.Attribute)
                        and isinstance(nd.targets[0].value, ast.Name)
                        and nd.targets[0].value.id == "self"
                        and nd.targets[0].attr == anm
                        and nd is not asg_b
                        and not (isinstance(nd.value, ast.Constant) and nd.value.value is None)
                    ):
                        other_vals.append(nd.value)
            if other_vals and all(_is_const_str_dict(v) is not None for v in other_vals):
                tgt_attr = asg_b.targets[0]
                assert isinstance(tgt_attr, (ast.Name, ast.Attribute, ast.Subscript))
                ann_node = ast.AnnAssign(
                    target=tgt_attr,
                    annotation=ast.Subscript(
                        ast.Name("Optional", ast.Load()),
                        ast.Name("dict", ast.Load()),
                        ast.Load(),
                    ),
                    value=asg_b.value,
                    simple=0,
                )
                ast.copy_location(ann_node, asg_b)
                init_fn.body[bi] = ann_node
                opt_fields[anm] = ann_node

        rec_info: dict[str, tuple[str, set[str], bool]] = {}  # field -> (rname, keys, is_list)

        # 1. Process list[dict] fields populated by `.append({...})` or single-assign local dict.
        for fname, decl in list_fields.items():
            appends: list[tuple[ast.Call, list[str], list[ast.expr], ast.Assign | None]] = []
            for m in cls.body:
                if not isinstance(m, ast.FunctionDef):
                    continue
                local_dicts: dict[str, tuple[ast.Assign, list[str], list[ast.expr]]] = {}
                local_assign_cnt: dict[str, int] = {}
                for nd in ast.walk(m):
                    if (
                        isinstance(nd, ast.Assign)
                        and len(nd.targets) == 1
                        and isinstance(nd.targets[0], ast.Name)
                    ):
                        nm_l = nd.targets[0].id
                        local_assign_cnt[nm_l] = local_assign_cnt.get(nm_l, 0) + 1
                        p_l = _is_const_str_dict(nd.value)
                        if p_l is not None:
                            local_dicts[nm_l] = (nd, p_l[0], p_l[1])
                for nd in ast.walk(m):
                    if (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Attribute)
                        and nd.func.attr == "append"
                        and isinstance(nd.func.value, ast.Attribute)
                        and isinstance(nd.func.value.value, ast.Name)
                        and nd.func.value.value.id == "self"
                        and nd.func.value.attr == fname
                        and len(nd.args) == 1
                    ):
                        p = _is_const_str_dict(nd.args[0])
                        if p is not None:
                            appends.append((nd, p[0], p[1], None))
                        elif (
                            isinstance(nd.args[0], ast.Name)
                            and nd.args[0].id in local_dicts
                            and local_assign_cnt.get(nd.args[0].id, 0) == 1
                        ):
                            asg_src, ks_l, vs_l = local_dicts[nd.args[0].id]
                            # Ensure local var is only read at this append call.
                            reads = [
                                n
                                for n in ast.walk(m)
                                if isinstance(n, ast.Name)
                                and n.id == nd.args[0].id
                                and isinstance(n.ctx, ast.Load)
                            ]
                            if len(reads) == 1:
                                appends.append((nd, ks_l, vs_l, asg_src))
            if not appends:
                continue
            keys0 = appends[0][1]
            if not all(a[1] == keys0 for a in appends[1:]):
                continue
            ftys: list[tuple[str, ast.expr]] = []
            ok = True
            rich_fenv = cls_field_anns.get(cls.name, field_env)
            for k, v in zip(keys0, appends[0][2], strict=True):
                ann_opt = _infer_rich_ann(v, {}, rich_fenv)
                if ann_opt is None:
                    ok = False
                    break
                ftys.append((k, ann_opt))
            if not ok:
                continue
            rname = f"_CompatRec_{cls.name}_{fname}"
            created.append(_make_record_cls(rname, ftys))
            decl.annotation = ast.Subscript(
                ast.Name("list", ast.Load()), ast.Name(rname, ast.Load()), ast.Load()
            )
            field_env[fname] = decl.annotation
            for call_nd, _ks, vs, src_asg in appends:
                if src_asg is not None:
                    src_asg.value = _make_record_call(rname, vs)
                else:
                    call_nd.args = [_make_record_call(rname, vs)]
            rec_info[fname] = (rname, set(keys0), True)

        # 2. Process Optional[dict] fields assigned `{...}`.
        for fname, decl in opt_fields.items():
            assigns: list[tuple[ast.Assign, dict[str, ast.expr], list[str], list[ast.expr]]] = []
            for m in cls.body:
                if not isinstance(m, ast.FunctionDef):
                    continue
                l_env: dict[str, ast.expr] = {}
                for arg in m.args.args:
                    if arg.annotation is not None:
                        l_env[arg.arg] = arg.annotation
                for nd in ast.walk(m):
                    if isinstance(nd, ast.Assign) and len(nd.targets) == 1:
                        t = nd.targets[0]
                        if (
                            isinstance(t, ast.Attribute)
                            and isinstance(t.value, ast.Name)
                            and t.value.id == "self"
                            and t.attr == fname
                        ):
                            p = _is_const_str_dict(nd.value)
                            if p is not None:
                                assigns.append((nd, l_env, p[0], p[1]))
                        elif (
                            isinstance(t, ast.Name)
                            and isinstance(nd.value, ast.Attribute)
                            and isinstance(nd.value.value, ast.Name)
                            and nd.value.value.id == "self"
                            and nd.value.attr in field_env
                        ):
                            l_env[t.id] = field_env[nd.value.attr]
                # Also seed local vars assigned from annotated calls or return annotations.
                for nd in ast.walk(m):
                    if (
                        isinstance(nd, ast.Assign)
                        and len(nd.targets) == 1
                        and isinstance(nd.targets[0], ast.Name)
                    ):
                        tnm = nd.targets[0].id
                        if tnm in l_env:
                            continue
                        if (
                            isinstance(nd.value, ast.Attribute)
                            and isinstance(nd.value.value, ast.Name)
                            and nd.value.value.id == "event"
                            and nd.value.attr == "pos"
                        ):
                            l_env[tnm] = ast.Subscript(
                                ast.Name("tuple", ast.Load()),
                                ast.Tuple(
                                    [ast.Name("int", ast.Load()), ast.Name("int", ast.Load())],
                                    ast.Load(),
                                ),
                                ast.Load(),
                            )
                        elif (
                            isinstance(nd.value, ast.Call)
                            and isinstance(nd.value.func, ast.Attribute)
                            and nd.value.func.attr == "get"
                        ):
                            dict_ann = _resolve_field_ann(nd.value.func.value, l_env, field_env)
                            if (
                                isinstance(dict_ann, ast.Subscript)
                                and isinstance(dict_ann.value, ast.Name)
                                and dict_ann.value.id in ("dict", "Dict")
                                and isinstance(dict_ann.slice, ast.Tuple)
                                and len(dict_ann.slice.elts) == 2
                            ):
                                l_env[tnm] = dict_ann.slice.elts[1]
                        elif (
                            isinstance(nd.value, ast.Call)
                            and isinstance(nd.value.func, ast.Attribute)
                            and isinstance(nd.value.func.value, ast.Name)
                            and nd.value.func.value.id == "self"
                        ):
                            for cm in cls.body:
                                if (
                                    isinstance(cm, ast.FunctionDef)
                                    and cm.name == nd.value.func.attr
                                    and cm.returns is not None
                                ):
                                    l_env[tnm] = cm.returns
                        elif isinstance(nd.value, ast.Tuple) and len(nd.value.elts) == 3:
                            pass
                # Seed tuple unpack `a, b = expr` where `expr` has tuple/Optional[tuple] type.
                for nd in ast.walk(m):
                    if (
                        isinstance(nd, ast.Assign)
                        and len(nd.targets) == 1
                        and isinstance(nd.targets[0], ast.Tuple)
                    ):
                        vt: ast.expr | None = None
                        if isinstance(nd.value, ast.Name) and nd.value.id in l_env:
                            vt = l_env[nd.value.id]
                        elif (
                            isinstance(nd.value, ast.Call)
                            and isinstance(nd.value.func, ast.Attribute)
                            and nd.value.func.attr == "get"
                        ):
                            dict_ann = _resolve_field_ann(nd.value.func.value, l_env, field_env)
                            if (
                                isinstance(dict_ann, ast.Subscript)
                                and isinstance(dict_ann.value, ast.Name)
                                and dict_ann.value.id in ("dict", "Dict")
                                and isinstance(dict_ann.slice, ast.Tuple)
                                and len(dict_ann.slice.elts) == 2
                            ):
                                vt = dict_ann.slice.elts[1]
                        elif (
                            isinstance(nd.value, ast.Call)
                            and isinstance(nd.value.func, ast.Attribute)
                            and isinstance(nd.value.func.value, ast.Name)
                            and nd.value.func.value.id == "self"
                        ):
                            for cm in cls.body:
                                if (
                                    isinstance(cm, ast.FunctionDef)
                                    and cm.name == nd.value.func.attr
                                    and cm.returns is not None
                                ):
                                    vt = cm.returns
                        if vt is None:
                            continue
                        if (
                            isinstance(vt, ast.Subscript)
                            and isinstance(vt.value, ast.Name)
                            and vt.value.id == "Optional"
                        ):
                            vt = vt.slice
                        if (
                            isinstance(vt, ast.Subscript)
                            and isinstance(vt.value, ast.Name)
                            and vt.value.id in ("tuple", "Tuple")
                            and isinstance(vt.slice, ast.Tuple)
                            and len(vt.slice.elts) == len(nd.targets[0].elts)
                        ):
                            for te, ty_e in zip(nd.targets[0].elts, vt.slice.elts, strict=True):
                                if isinstance(te, ast.Name) and te.id not in l_env:
                                    l_env[te.id] = ty_e
            if not assigns:
                continue
            def _infer_modal_ann(
                expr: ast.expr, lenv: dict[str, ast.expr], fenv: dict[str, ast.expr]
            ) -> ast.expr | None:
                res_s = _infer_simple_ann(expr, lenv, fenv)
                if res_s is not None:
                    return res_s
                return _resolve_field_ann(expr, lenv, fenv)

            keys0 = assigns[0][2]
            if all(a[2] == keys0 for a in assigns[1:]):
                ftys = []
                ok = True
                for k, v in zip(keys0, assigns[0][3], strict=True):
                    ann_opt2 = _infer_modal_ann(v, assigns[0][1], field_env)
                    if ann_opt2 is None:
                        ok = False
                        break
                    ftys.append((k, ann_opt2))
                if not ok:
                    continue
                rname = f"_CompatRec_{cls.name}_{fname}"
                created.append(_make_record_cls(rname, ftys))
                decl.annotation = ast.Subscript(
                    ast.Name("Optional", ast.Load()), ast.Name(rname, ast.Load()), ast.Load()
                )
                for asg_nd, _le, _ks, vs in assigns:
                    asg_nd.value = _make_record_call(rname, vs)
                rec_info[fname] = (rname, set(keys0), False)
            else:
                # Tagged-union record: union of keys with consistent static types and defaults.
                all_keys: list[str] = []
                key_types: dict[str, ast.expr] = {}
                key_sigs: dict[str, str] = {}
                ok_u = True
                for _asg_nd, le, ks, vs in assigns:
                    if not all(k.isidentifier() for k in ks):
                        ok_u = False
                        break
                    for k, v in zip(ks, vs, strict=True):
                        if k not in key_types:
                            all_keys.append(k)
                        ann_k = _infer_modal_ann(v, le, field_env)
                        if ann_k is None:
                            ok_u = False
                            break
                        sig_k = ast.unparse(ann_k)
                        if k not in key_types:
                            key_types[k] = ann_k
                            key_sigs[k] = sig_k
                        elif key_sigs[k] != sig_k:
                            ok_u = False
                            break
                    if not ok_u:
                        break
                if not ok_u or len(all_keys) < 2:
                    continue
                # Verify every key missing in at least one assignment has a static default.
                common_keys = set(assigns[0][2])
                for _asg_nd, _le, ks, _vs in assigns[1:]:
                    common_keys &= set(ks)
                defaults_map: dict[str, ast.expr] = {}
                for k in all_keys:
                    if k not in common_keys:
                        def_e = _default_expr_for_ann(key_types[k])
                        if def_e is None:
                            ok_u = False
                            break
                        defaults_map[k] = def_e
                if not ok_u:
                    continue
                ftys = [(k, key_types[k]) for k in all_keys]
                rname = f"_CompatRec_{cls.name}_{fname}"
                created.append(_make_record_cls(rname, ftys))
                decl.annotation = ast.Subscript(
                    ast.Name("Optional", ast.Load()), ast.Name(rname, ast.Load()), ast.Load()
                )
                for asg_nd, _le, ks, vs in assigns:
                    kv = dict(zip(ks, vs, strict=True))
                    ordered_vals = [
                        kv[k] if k in kv else copy.deepcopy(defaults_map[k]) for k in all_keys
                    ]
                    asg_nd.value = _make_record_call(rname, ordered_vals)
                rec_info[fname] = (rname, set(all_keys), False)

        if not rec_info:
            continue

        # Rewrite subscript reads `snap["k"]` (`snap = self.<list>.pop()`) and `self.<opt>["k"]`.
        for m in cls.body:
            if not isinstance(m, ast.FunctionDef):
                continue
            pop_vars: dict[str, tuple[str, set[str]]] = {}
            for nd in ast.walk(m):
                if (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Name)
                    and isinstance(nd.value, ast.Call)
                    and isinstance(nd.value.func, ast.Attribute)
                    and nd.value.func.attr == "pop"
                    and isinstance(nd.value.func.value, ast.Attribute)
                    and isinstance(nd.value.func.value.value, ast.Name)
                    and nd.value.func.value.value.id == "self"
                    and nd.value.func.value.attr in rec_info
                ):
                    rn, ks_set, is_lst = rec_info[nd.value.func.value.attr]
                    if is_lst:
                        pop_vars[nd.targets[0].id] = (rn, ks_set)
                elif (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Name)
                    and isinstance(nd.value, ast.Attribute)
                    and isinstance(nd.value.value, ast.Name)
                    and nd.value.value.id == "self"
                    and nd.value.attr in rec_info
                ):
                    rn, ks_set, is_lst = rec_info[nd.value.attr]
                    if not is_lst:
                        pop_vars[nd.targets[0].id] = (rn, ks_set)
                elif (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Name)
                    and isinstance(nd.value, ast.Call)
                    and isinstance(nd.value.func, ast.Name)
                    and nd.value.func.id == "dict"
                    and len(nd.value.args) == 1
                    and not nd.value.keywords
                    and isinstance(nd.value.args[0], ast.Attribute)
                    and isinstance(nd.value.args[0].value, ast.Name)
                    and nd.value.args[0].value.id == "self"
                    and nd.value.args[0].attr in rec_info
                ):
                    rn, ks_set, is_lst = rec_info[nd.value.args[0].attr]
                    if not is_lst:
                        nd.value = nd.value.args[0]
                        pop_vars[nd.targets[0].id] = (rn, ks_set)

            _rewrite_field_subscripts(m, pop_vars, rec_info)

    return created


def _rewrite_field_subscripts(
    method: ast.FunctionDef,
    pop_vars: dict[str, tuple[str, set[str]]],
    rec_info: dict[str, tuple[str, set[str], bool]],
) -> None:
    class _FieldSub(ast.NodeTransformer):
        def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if not (isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str)):
                return node
            key = node.slice.value
            if isinstance(node.value, ast.Name) and node.value.id in pop_vars:
                _rn, ks = pop_vars[node.value.id]
                if key in ks:
                    return ast.copy_location(ast.Attribute(node.value, key, node.ctx), node)
            elif (
                isinstance(node.value, ast.Attribute)
                and isinstance(node.value.value, ast.Name)
                and node.value.value.id == "self"
                and node.value.attr in rec_info
            ):
                _rn, ks, is_lst = rec_info[node.value.attr]
                if not is_lst and key in ks:
                    return ast.copy_location(ast.Attribute(node.value, key, node.ctx), node)
            return node

    _FieldSub().visit(method)


def _infer_dict_or_simple_ann(
    expr: ast.expr,
    local_env: dict[str, ast.expr],
    field_env: dict[str, ast.expr],
) -> ast.expr | None:
    simple = _infer_simple_ann(expr, local_env, field_env)
    if simple is not None:
        return simple
    if isinstance(expr, ast.Dict) and expr.keys and expr.values:
        k_anns = [_infer_simple_ann(k, local_env, field_env) for k in expr.keys if k is not None]
        v_anns = [_infer_simple_ann(v, local_env, field_env) for v in expr.values]
        if (
            len(k_anns) == len(expr.keys)
            and all(k is not None for k in k_anns)
            and all(v is not None for v in v_anns)
        ):
            k_sig = {ast.unparse(k) for k in k_anns if k is not None}
            v_sig = {ast.unparse(v) for v in v_anns if v is not None}
            if (
                len(k_sig) == 1
                and len(v_sig) == 1
                and k_anns[0] is not None
                and v_anns[0] is not None
            ):
                return ast.Subscript(
                    ast.Name("dict", ast.Load()),
                    ast.Tuple(
                        [copy.deepcopy(k_anns[0]), copy.deepcopy(v_anns[0])],
                        ast.Load(),
                    ),
                    ast.Load(),
                )
    return None


def _is_generic_dict_ann(node: ast.expr | None) -> bool:
    if node is None:
        return False
    if _is_bare_dict_name(node):
        return True
    return (
        isinstance(node, ast.Subscript)
        and isinstance(node.value, ast.Name)
        and node.value.id in ("dict", "Dict")
        and isinstance(node.slice, ast.Tuple)
        and len(node.slice.elts) == 2
        and isinstance(node.slice.elts[0], ast.Name)
        and node.slice.elts[0].id == "str"
        and isinstance(node.slice.elts[1], ast.Name)
        and node.slice.elts[1].id in ("object", "Any")
    )


def _rewrite_module_dict_of_dicts(tree: ast.Module) -> list[ast.ClassDef]:
    """Rewrite module-level heterogeneous `NAME = {'k': {...}, ...}` to typed `@dataclass`."""
    created: list[ast.ClassDef] = []
    rec_names: dict[str, str] = {}
    rec_keys: dict[str, set[str]] = {}
    rec_def_indices: dict[str, int] = {}

    mod_consts: dict[str, ast.expr] = {}
    for _sc in tree.body:
        if (
            isinstance(_sc, ast.Assign)
            and len(_sc.targets) == 1
            and isinstance(_sc.targets[0], ast.Name)
            and isinstance(_sc.value, ast.Constant)
        ):
            if isinstance(_sc.value.value, bool):
                mod_consts[_sc.targets[0].id] = ast.Name("bool", ast.Load())
            elif isinstance(_sc.value.value, int):
                mod_consts[_sc.targets[0].id] = ast.Name("int", ast.Load())
            elif isinstance(_sc.value.value, float):
                mod_consts[_sc.targets[0].id] = ast.Name("float", ast.Load())
            elif isinstance(_sc.value.value, str):
                mod_consts[_sc.targets[0].id] = ast.Name("str", ast.Load())

    def _default_for_ann(ann: ast.expr) -> ast.expr:
        s = ast.unparse(ann)
        if s == "int":
            return ast.Constant(0)
        if s == "float":
            return ast.Constant(0.0)
        if s == "bool":
            return ast.Constant(False)
        if s == "str":
            return ast.Constant("")
        if s.startswith("list["):
            return ast.List(elts=[], ctx=ast.Load())
        return ast.Constant(None)

    for i, st in enumerate(tree.body):
        target_name: str | None = None
        dict_val: ast.expr | None = None
        if (
            isinstance(st, ast.Assign)
            and len(st.targets) == 1
            and isinstance(st.targets[0], ast.Name)
        ):
            target_name = st.targets[0].id
            dict_val = st.value
        elif (
            isinstance(st, ast.AnnAssign)
            and isinstance(st.target, ast.Name)
            and st.value is not None
        ):
            target_name = st.target.id
            dict_val = st.value
        is_ann_dict = isinstance(st, ast.AnnAssign) and (
            isinstance(st.annotation, ast.Subscript)
            and isinstance(st.annotation.value, ast.Name)
            and st.annotation.value.id in ("dict", "Dict")
            and isinstance(st.annotation.slice, ast.Tuple)
            and len(st.annotation.slice.elts) == 2
            and _is_generic_dict_ann(st.annotation.slice.elts[1])
        )
        if (
            target_name is None
            or target_name.startswith("mod_")
            or (isinstance(st, ast.AnnAssign) and not is_ann_dict)
            or not isinstance(dict_val, ast.Dict)
            or len(dict_val.keys) < 1
            or any(k is None for k in dict_val.keys)
        ):
            continue
        key_ann: ast.expr | None = None
        if (
            isinstance(st, ast.AnnAssign)
            and isinstance(st.annotation, ast.Subscript)
            and isinstance(st.annotation.slice, ast.Tuple)
        ):
            key_ann = copy.deepcopy(st.annotation.slice.elts[0])
        else:
            dkeys = [k for k in dict_val.keys if k is not None]
            if all(isinstance(k, ast.Constant) and isinstance(k.value, str) for k in dkeys):
                key_ann = ast.Name("str", ast.Load())
            elif all(
                isinstance(k, ast.Constant) and type(k.value) is int for k in dkeys
            ):
                key_ann = ast.Name("int", ast.Load())
            elif all(
                isinstance(k, ast.Attribute) and isinstance(k.value, ast.Name) for k in dkeys
            ):
                bases = {
                    k.value.id
                    for k in dkeys
                    if isinstance(k, ast.Attribute) and isinstance(k.value, ast.Name)
                }
                if len(bases) == 1:
                    key_ann = ast.Name(next(iter(bases)), ast.Load())
        if key_ann is None:
            continue
        inner_parsed = [_is_const_str_dict(v) for v in dict_val.values]
        if not all(p is not None for p in inner_parsed):
            continue
        keys0: list[str] = []
        for p in inner_parsed:
            assert p is not None
            for k in p[0]:
                if k not in keys0:
                    keys0.append(k)
        if not all(k.isidentifier() for k in keys0):
            continue
        parsed_maps = [
            dict(zip(p[0], p[1], strict=True)) for p in inner_parsed if p is not None
        ]
        ftys: list[tuple[str, ast.expr]] = []
        ok = True
        for k in keys0:
            base_ann: ast.expr | None = None
            base_sig: str | None = None
            for pm in parsed_maps:
                if k not in pm:
                    continue
                ev = pm[k]
                if isinstance(ev, ast.List) and not ev.elts:
                    continue
                ann = _infer_dict_or_simple_ann(ev, mod_consts, {})
                if ann is None:
                    ok = False
                    break
                sig_a = ast.unparse(ann)
                if base_ann is None:
                    base_ann = ann
                    base_sig = sig_a
                elif base_sig != sig_a:
                    ok = False
                    break
            if not ok or base_ann is None:
                ok = False
                break
            ftys.append((k, base_ann))
        if not ok or len({ast.unparse(a) for _, a in ftys}) < 2:
            continue
        # Check that NAME is only subscripted (no reassignment, no .values()/.items()/.get()).
        safe_uses = True
        for nd in ast.walk(tree):
            if nd is st:
                continue
            if (
                isinstance(nd, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == target_name for t in nd.targets)
            ):
                safe_uses = False
                break
            if (
                isinstance(nd, ast.Attribute)
                and isinstance(nd.value, ast.Name)
                and nd.value.id == target_name
            ):
                safe_uses = False
                break
        if not safe_uses:
            continue
        rname = f"_CompatRec_{target_name}"
        created.append(_make_record_cls(rname, ftys))
        rec_names[target_name] = rname
        rec_keys[rname] = set(keys0)
        rec_def_indices[target_name] = i
        ftys_map = dict(ftys)
        new_vals: list[ast.expr] = []
        for pm in parsed_maps:
            row_vals = [
                pm[k] if k in pm else _default_for_ann(ftys_map[k]) for k in keys0
            ]
            new_vals.append(_make_record_call(rname, row_vals))
        dict_val.values = new_vals
        new_ann = ast.Subscript(
            ast.Name("dict", ast.Load()),
            ast.Tuple([key_ann, ast.Name(rname, ast.Load())], ast.Load()),
            ast.Load(),
        )
        new_stmt = ast.AnnAssign(
            target=ast.Name(target_name, ast.Store()),
            annotation=new_ann,
            value=dict_val,
            simple=1,
        )
        ast.copy_location(new_stmt, st)
        tree.body[i] = new_stmt

    if not rec_names:
        return []

    # Track functions/properties returning `NAME[k]` with generic dict annotation.
    prop_rec: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and _is_generic_dict_ann(node.returns):
            for b in node.body:
                if (
                    isinstance(b, ast.Return)
                    and isinstance(b.value, ast.Subscript)
                    and isinstance(b.value.value, ast.Name)
                    and b.value.value.id in rec_names
                ):
                    rname = rec_names[b.value.value.id]
                    prop_rec[node.name] = rname
                    node.returns = ast.Name(id=rname, ctx=ast.Load())

    def _expr_rec_name(arg: ast.expr) -> str | None:
        if (
            isinstance(arg, ast.Attribute)
            and isinstance(arg.value, ast.Name)
            and arg.value.id == "self"
            and arg.attr in prop_rec
        ):
            return prop_rec[arg.attr]
        if (
            isinstance(arg, ast.Subscript)
            and isinstance(arg.value, ast.Name)
            and arg.value.id in rec_names
        ):
            return rec_names[arg.value.id]
        return None

    # Freshen local vars assigned records from multiple distinct dicts inside separate `for` loops
    # (e.g. `sp = UNIT_SPECS[uk]` vs `sp = UPGRADE_SPECS[k]` vs `sp = BUILDING_SPECS[bk]`).
    rf_ctr = [0]

    def _freshen_rec_for_loops(stmts: list[ast.stmt]) -> None:
        for st in stmts:
            if isinstance(st, ast.For):
                local_rn: dict[str, str] = {}
                for b in st.body:
                    if (
                        isinstance(b, ast.Assign)
                        and len(b.targets) == 1
                        and isinstance(b.targets[0], ast.Name)
                    ):
                        rn_b = _expr_rec_name(b.value)
                        if rn_b is not None:
                            local_rn[b.targets[0].id] = rn_b
                if local_rn:
                    ren_map = {k: f"_rec_{k}_{rf_ctr[0] + j}" for j, k in enumerate(local_rn)}
                    rf_ctr[0] += len(local_rn)

                    class _RenF(ast.NodeTransformer):
                        def __init__(self, mp: dict[str, str]) -> None:
                            self._mp = mp

                        def visit_Name(self, node: ast.Name) -> ast.AST:
                            if node.id in self._mp:
                                rep = ast.Name(self._mp[node.id], node.ctx)
                                return ast.copy_location(rep, node)
                            return node

                    rf = _RenF(ren_map)
                    for idx_b, b in enumerate(st.body):
                        res_b = rf.visit(b)
                        if isinstance(res_b, ast.stmt):
                            st.body[idx_b] = res_b
                _freshen_rec_for_loops(st.body)
                _freshen_rec_for_loops(st.orelse)
            elif isinstance(st, (ast.If, ast.While, ast.With)):
                _freshen_rec_for_loops(st.body)
                if isinstance(st, (ast.If, ast.While)):
                    _freshen_rec_for_loops(st.orelse)

    for top_fn in ast.walk(tree):
        if isinstance(top_fn, ast.FunctionDef):
            _freshen_rec_for_loops(top_fn.body)

    # Track single-assign local aliases (`t = self.theme` / `t = NAME[k]`) and parameter types.
    fn_local_recs: dict[int, dict[str, str]] = {}
    calls_by_fn_all: dict[str, list[tuple[int, ast.Call]]] = {}
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        loc_r: dict[str, str] = {}
        loc_cnt: dict[str, int] = {}
        for nd in ast.walk(fn):
            if (
                isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Name)
            ):
                nm_l = nd.targets[0].id
                loc_cnt[nm_l] = loc_cnt.get(nm_l, 0) + 1
                rn_l = _expr_rec_name(nd.value)
                if rn_l is not None:
                    loc_r[nm_l] = rn_l
            elif isinstance(nd, ast.Call):
                if isinstance(nd.func, ast.Attribute):
                    calls_by_fn_all.setdefault(nd.func.attr, []).append((id(fn), nd))
                elif isinstance(nd.func, ast.Name):
                    calls_by_fn_all.setdefault(nd.func.id, []).append((id(fn), nd))
        fn_local_recs[id(fn)] = {k: v for k, v in loc_r.items() if loc_cnt.get(k, 0) == 1}

    param_rec: dict[int, dict[str, str]] = {}  # id(FunctionDef) -> {param_name: rname}
    cls_method_ids: set[int] = set()
    for cls in tree.body:
        if isinstance(cls, ast.ClassDef):
            for m in cls.body:
                if isinstance(m, ast.FunctionDef):
                    is_static = any(
                        isinstance(d, ast.Name) and d.id == "staticmethod"
                        for d in m.decorator_list
                    )
                    if not is_static:
                        cls_method_ids.add(id(m))

    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        is_inst_m = id(fn) in cls_method_ids
        sites = calls_by_fn_all.get(fn.name, [])
        if not sites:
            continue
        for idx, arg in enumerate(fn.args.args):
            if not _is_generic_dict_ann(arg.annotation):
                continue
            call_pos = idx - 1 if is_inst_m else idx
            if call_pos < 0:
                continue
            matched_rns: set[str] = set()
            for caller_id, c_nd in sites:
                a_expr: ast.expr | None = None
                if call_pos < len(c_nd.args):
                    a_expr = c_nd.args[call_pos]
                else:
                    for kw in c_nd.keywords:
                        if kw.arg == arg.arg:
                            a_expr = kw.value
                            break
                if a_expr is not None:
                    rn = _expr_rec_name(a_expr)
                    if rn is None and isinstance(a_expr, ast.Name):
                        rn = fn_local_recs.get(caller_id, {}).get(a_expr.id)
                    if rn is not None:
                        matched_rns.add(rn)
            if len(matched_rns) == 1:
                rn_one = next(iter(matched_rns))
                arg.annotation = ast.Name(id=rn_one, ctx=ast.Load())
                param_rec.setdefault(id(fn), {})[arg.arg] = rn_one

    # Also track `self.<attr> = <rec_local>` per class (e.g. `Unit.spec = UNIT_SPECS[kind]`).
    cls_field_rec: dict[tuple[str, str], str] = {}
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef) or cls.name.startswith("mod_"):
            continue
        for m in cls.body:
            if not isinstance(m, ast.FunctionDef):
                continue
            lmap = fn_local_recs.get(id(m), {})
            pmap = param_rec.get(id(m), {})
            for nd in ast.walk(m):
                if (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Attribute)
                    and isinstance(nd.targets[0].value, ast.Name)
                    and nd.targets[0].value.id == "self"
                ):
                    rn_s = _expr_rec_name(nd.value)
                    if rn_s is None and isinstance(nd.value, ast.Name):
                        rn_s = lmap.get(nd.value.id) or pmap.get(nd.value.id)
                    if rn_s is not None:
                        cls_field_rec.setdefault((cls.name, nd.targets[0].attr), rn_s)

    # Rewrite const-str subscripts on `NAME[k]["f"]`, `self.<prop/field>["f"]`, aliases, params.
    class _DictRecSub(ast.NodeTransformer):
        def __init__(self) -> None:
            self._env: dict[str, str] = {}
            self._cls: str | None = None

        def visit_ClassDef(self, node: ast.ClassDef) -> ast.AST:
            prev_c = self._cls
            self._cls = node.name
            res = self.generic_visit(node)
            self._cls = prev_c
            return res

        def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
            prev = self._env
            nxt = dict(prev)
            nxt.update(fn_local_recs.get(id(node), {}))
            nxt.update(param_rec.get(id(node), {}))
            self._env = nxt
            res = self.generic_visit(node)
            self._env = prev
            return res

        def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if not (isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str)):
                return node
            key = node.slice.value
            if isinstance(node.value, ast.Name) and node.value.id in self._env:
                rn = self._env[node.value.id]
                if key in rec_keys.get(rn, set()):
                    return ast.copy_location(ast.Attribute(node.value, key, node.ctx), node)
            if (
                isinstance(node.value, ast.Attribute)
                and isinstance(node.value.value, ast.Name)
                and node.value.value.id == "self"
                and self._cls is not None
                and (self._cls, node.value.attr) in cls_field_rec
            ):
                rn_f = cls_field_rec[(self._cls, node.value.attr)]
                if key in rec_keys.get(rn_f, set()):
                    return ast.copy_location(ast.Attribute(node.value, key, node.ctx), node)
            if (
                isinstance(node.value, ast.Attribute)
                and not (isinstance(node.value.value, ast.Name) and node.value.value.id == "self")
            ):
                # Also rewrite `<other>.spec["food"]` when every class holding `.<attr>` maps to a
                # record that defines `key` (or matches a unique class record field).
                cand_rns = {
                    rn_c
                    for (_cn_c, an_c), rn_c in cls_field_rec.items()
                    if an_c == node.value.attr and key in rec_keys.get(rn_c, set())
                }
                if len(cand_rns) >= 1:
                    return ast.copy_location(ast.Attribute(node.value, key, node.ctx), node)
            rn_expr = _expr_rec_name(node.value)
            if rn_expr is not None and key in rec_keys.get(rn_expr, set()):
                return ast.copy_location(ast.Attribute(node.value, key, node.ctx), node)
            return node

    _DictRecSub().visit(tree)
    return created


def _rewrite_class_const_dict_attrs(tree: ast.Module) -> list[ast.ClassDef]:
    """Rewrite `self.<attr> = {'k': v, ...}` initialized in `__init__` to typed dataclasses."""
    created: list[ast.ClassDef] = []
    # Map field_name -> (record_cls_name, set_of_keys) per owning class name.
    cls_recs: dict[str, dict[str, tuple[str, list[tuple[str, ast.expr]]]]] = {}
    attr_owners: dict[str, str] = {}
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        init_fn: ast.FunctionDef | None = None
        for b in cls.body:
            if isinstance(b, ast.FunctionDef) and b.name == "__init__":
                init_fn = b
                break
        if init_fn is None:
            continue
        for st in init_fn.body:
            if not (
                isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Attribute)
                and isinstance(st.targets[0].value, ast.Name)
                and st.targets[0].value.id == "self"
            ):
                continue
            fname = st.targets[0].attr
            parsed = _is_const_str_dict(st.value)
            if parsed is None:
                continue
            keys, vals = parsed
            ftys: list[tuple[str, ast.expr]] = []
            ok = True
            for k, v in zip(keys, vals, strict=True):
                ann = _infer_dict_or_simple_ann(v, {}, {})
                if ann is None or not k.isidentifier():
                    ok = False
                    break
                ftys.append((k, ann))
            if not ok or len({ast.unparse(a) for _, a in ftys}) < 2:
                # Only rewrite heterogeneous dicts (homogeneous dicts stay `dict[K, V]`).
                continue
            rname = f"_CompatRec_{cls.name}_{fname}"
            rec_body: list[ast.stmt] = [
                ast.AnnAssign(
                    target=ast.Name(id=fn, ctx=ast.Store()),
                    annotation=copy.deepcopy(fty),
                    value=None,
                    simple=1,
                )
                for fn, fty in ftys
            ]
            rec_body.append(
                ast.FunctionDef(
                    name="__init__",
                    args=ast.arguments(
                        posonlyargs=[],
                        args=[
                            ast.arg(arg="self"),
                            *[
                                ast.arg(arg=fn, annotation=copy.deepcopy(fty))
                                for fn, fty in ftys
                            ],
                        ],
                        vararg=None,
                        kwonlyargs=[],
                        kw_defaults=[],
                        kwarg=None,
                        defaults=[],
                    ),
                    body=[
                        ast.Assign(
                            targets=[
                                ast.Attribute(
                                    ast.Name("self", ast.Load()), fn, ast.Store()
                                )
                            ],
                            value=ast.Name(fn, ast.Load()),
                        )
                        for fn, _fty in ftys
                    ],
                    decorator_list=[],
                    returns=ast.Constant(value=None),
                )
            )
            rec_cls = ast.ClassDef(
                name=rname, bases=[], keywords=[], body=rec_body, decorator_list=[]
            )
            ast.fix_missing_locations(rec_cls)
            created.append(rec_cls)
            st.value = _make_record_call(rname, vals)
            cls_recs.setdefault(cls.name, {})[fname] = (rname, ftys)

    if not cls_recs:
        return created

    # Track `self.<owner> = <Cls>(...)` so external `self.<owner>.<attr>["k"]` rewrites too.
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        for m in cls.body:
            if not isinstance(m, ast.FunctionDef):
                continue
            for nd in ast.walk(m):
                if (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Attribute)
                    and isinstance(nd.targets[0].value, ast.Name)
                    and nd.targets[0].value.id == "self"
                    and isinstance(nd.value, ast.Call)
                    and isinstance(nd.value.func, ast.Name)
                    and nd.value.func.id in cls_recs
                ):
                    attr_owners[nd.targets[0].attr] = nd.value.func.id

    def _lookup_rec(node: ast.expr, cur_cls: str) -> tuple[str, list[tuple[str, ast.expr]]] | None:
        if (
            isinstance(node, ast.Attribute)
            and isinstance(node.value, ast.Name)
            and node.value.id == "self"
            and cur_cls in cls_recs
            and node.attr in cls_recs[cur_cls]
        ):
            return cls_recs[cur_cls][node.attr]
        if (
            isinstance(node, ast.Attribute)
            and isinstance(node.value, ast.Attribute)
            and isinstance(node.value.value, ast.Name)
            and node.value.value.id == "self"
            and node.value.attr in attr_owners
        ):
            owner_cls = attr_owners[node.value.attr]
            if node.attr in cls_recs.get(owner_cls, {}):
                return cls_recs[owner_cls][node.attr]
        return None

    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue

        class _RecAttrSub(ast.NodeTransformer):
            def __init__(self, cur_cls: str) -> None:
                self._cur_cls = cur_cls

            def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
                node = self.generic_visit(node)  # type: ignore[assignment]
                if not (isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str)):
                    return node
                rec = _lookup_rec(node.value, self._cur_cls)
                if rec is None:
                    return node
                _rn, ftys = rec
                if node.slice.value in {k for k, _ in ftys}:
                    return ast.copy_location(
                        ast.Attribute(node.value, node.slice.value, node.ctx), node
                    )
                return node

            def visit_Call(self, node: ast.Call) -> ast.AST:
                node = self.generic_visit(node)  # type: ignore[assignment]
                is_json_dump = (
                    isinstance(node.func, ast.Name)
                    and node.func.id in ("__pyfasmc_json_dump", "mod_json__dump")
                ) or (
                    isinstance(node.func, ast.Attribute)
                    and node.func.attr == "dump"
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id in ("mod_json", "json")
                )
                if is_json_dump and len(node.args) == 2:
                    rec = _lookup_rec(node.args[0], self._cur_cls)
                    if rec is not None:
                        _rn, ftys = rec
                        if isinstance(node.func, ast.Name):
                            dumps_func: ast.expr = ast.Name(
                                "__pyfasmc_json_dumps"
                                if node.func.id == "__pyfasmc_json_dump"
                                else "mod_json__dumps",
                                ast.Load(),
                            )
                        else:
                            assert isinstance(node.func, ast.Attribute)
                            dumps_func = ast.Attribute(
                                copy.deepcopy(node.func.value),
                                "dumps",
                                ast.Load(),
                            )
                        parts: list[ast.expr] = [ast.Constant(value="{")]
                        for idx, (fk, _fty) in enumerate(ftys):
                            prefix = f'"{fk}": ' if idx == 0 else f', "{fk}": '
                            parts.append(ast.Constant(value=prefix))
                            parts.append(
                                ast.Call(
                                    func=copy.deepcopy(dumps_func),
                                    args=[
                                        ast.Attribute(
                                            copy.deepcopy(node.args[0]), fk, ast.Load()
                                        )
                                    ],
                                    keywords=[],
                                )
                            )
                        parts.append(ast.Constant(value="}"))
                        expr: ast.expr = parts[0]
                        for p in parts[1:]:
                            expr = ast.BinOp(left=expr, op=ast.Add(), right=p)
                        rep = ast.Call(
                            func=ast.Attribute(node.args[1], "write", ast.Load()),
                            args=[expr],
                            keywords=[],
                        )
                        return ast.copy_location(rep, node)
                return node

        rw = _RecAttrSub(cls.name)
        for m in cls.body:
            if isinstance(m, ast.FunctionDef):
                rw.visit(m)

    return created


def _rewrite_local_json_dump_dicts(tree: ast.Module) -> None:
    """Rewrite single-assign local heterogeneous dicts passed only to `json.dump(d, f, ...)`."""
    import json as _py_json

    counter = [0]

    def _is_json_dump_call(node: ast.Call) -> bool:
        if len(node.args) != 2 or any(
            kw.arg not in ("indent", "ensure_ascii") for kw in node.keywords
        ):
            return False
        return (
            isinstance(node.func, ast.Name)
            and node.func.id in ("__pyfasmc_json_dump", "mod_json__dump")
        ) or (
            isinstance(node.func, ast.Attribute)
            and node.func.attr == "dump"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id in ("mod_json", "json")
        )

    def _dumps_func_for(call: ast.Call) -> ast.expr:
        if isinstance(call.func, ast.Name):
            return ast.Name(
                "__pyfasmc_json_dumps"
                if call.func.id == "__pyfasmc_json_dump"
                else "mod_json__dumps",
                ast.Load(),
            )
        assert isinstance(call.func, ast.Attribute)
        return ast.Attribute(copy.deepcopy(call.func.value), "dumps", ast.Load())

    def _rw_fn(fn: ast.FunctionDef) -> None:
        param_names = {a.arg for a in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs)}
        assigns: dict[str, list[ast.Assign]] = {}
        store_counts: dict[str, int] = {}
        load_counts: dict[str, int] = {}
        dump_loads: dict[str, list[ast.Call]] = {}

        def _count_names(node: ast.AST) -> None:
            for nd in ast.walk(node):
                if isinstance(nd, ast.Name):
                    if isinstance(nd.ctx, ast.Store):
                        store_counts[nd.id] = store_counts.get(nd.id, 0) + 1
                    elif isinstance(nd.ctx, ast.Load):
                        load_counts[nd.id] = load_counts.get(nd.id, 0) + 1

        def _walk_body(stmts: list[ast.stmt]) -> None:
            for st in stmts:
                if isinstance(st, (ast.FunctionDef, ast.ClassDef)):
                    continue
                if (
                    isinstance(st, ast.Assign)
                    and len(st.targets) == 1
                    and isinstance(st.targets[0], ast.Name)
                ):
                    assigns.setdefault(st.targets[0].id, []).append(st)
                    _count_names(st)
                elif isinstance(st, (ast.If, ast.While, ast.For)):
                    if isinstance(st, (ast.If, ast.While)):
                        _count_names(st.test)
                    else:
                        _count_names(st.target)
                        _count_names(st.iter)
                    _walk_body(st.body)
                    _walk_body(st.orelse)
                elif isinstance(st, ast.With):
                    for item in st.items:
                        _count_names(item)
                    _walk_body(st.body)
                elif isinstance(st, ast.Try):
                    _walk_body(st.body)
                    for h in st.handlers:
                        if h.name is not None:
                            store_counts[h.name] = store_counts.get(h.name, 0) + 1
                        _walk_body(h.body)
                    _walk_body(st.orelse)
                    _walk_body(st.finalbody)
                else:
                    _count_names(st)
                    for nd in ast.walk(st):
                        if (
                            isinstance(nd, ast.Call)
                            and _is_json_dump_call(nd)
                            and isinstance(nd.args[0], ast.Name)
                        ):
                            dump_loads.setdefault(nd.args[0].id, []).append(nd)

        _walk_body(fn.body)
        targets: dict[str, tuple[list[str], list[str]]] = {}
        for nm, a_list in assigns.items():
            if nm in param_names or len(a_list) != 1 or store_counts.get(nm, 0) != 1:
                continue
            d_calls = dump_loads.get(nm, [])
            if not d_calls or load_counts.get(nm, 0) != len(d_calls):
                continue
            parsed = _is_const_str_dict(a_list[0].value)
            if parsed is None:
                continue
            keys, _vals = parsed
            cid = counter[0]
            counter[0] += 1
            tmps = [f"_jpay_{cid}_{i}" for i in range(len(keys))]
            targets[nm] = (keys, tmps)

        if not targets:
            return

        def _rw_stmts(stmts: list[ast.stmt]) -> list[ast.stmt]:
            out: list[ast.stmt] = []
            for st in stmts:
                if isinstance(st, (ast.FunctionDef, ast.ClassDef)):
                    out.append(st)
                    continue
                if (
                    isinstance(st, ast.Assign)
                    and len(st.targets) == 1
                    and isinstance(st.targets[0], ast.Name)
                    and st.targets[0].id in targets
                ):
                    _keys, tmps = targets[st.targets[0].id]
                    parsed = _is_const_str_dict(st.value)
                    assert parsed is not None
                    _, vals = parsed
                    for tname, vexpr in zip(tmps, vals, strict=True):
                        tmp_st = ast.copy_location(
                            ast.Assign(
                                targets=[ast.Name(id=tname, ctx=ast.Store())],
                                value=vexpr,
                            ),
                            st,
                        )
                        out.append(tmp_st)
                    continue
                if (
                    isinstance(st, ast.Expr)
                    and isinstance(st.value, ast.Call)
                    and _is_json_dump_call(st.value)
                    and isinstance(st.value.args[0], ast.Name)
                    and st.value.args[0].id in targets
                ):
                    call_nd = st.value
                    assert isinstance(call_nd.args[0], ast.Name)
                    keys, tmps = targets[call_nd.args[0].id]
                    dumps_fn = _dumps_func_for(call_nd)
                    parts: list[ast.expr] = [ast.Constant(value="{")]
                    for idx, (fk, tname) in enumerate(zip(keys, tmps, strict=True)):
                        key_json = _py_json.dumps(fk)
                        prefix = f"{key_json}: " if idx == 0 else f", {key_json}: "
                        parts.append(ast.Constant(value=prefix))
                        parts.append(
                            ast.Call(
                                func=copy.deepcopy(dumps_fn),
                                args=[ast.Name(id=tname, ctx=ast.Load())],
                                keywords=[],
                            )
                        )
                    parts.append(ast.Constant(value="}"))
                    expr: ast.expr = parts[0]
                    for p in parts[1:]:
                        expr = ast.BinOp(left=expr, op=ast.Add(), right=p)
                    rep = ast.Expr(
                        value=ast.Call(
                            func=ast.Attribute(call_nd.args[1], "write", ast.Load()),
                            args=[expr],
                            keywords=[],
                        )
                    )
                    ast.copy_location(rep, st)
                    ast.fix_missing_locations(rep)
                    out.append(rep)
                    continue
                if isinstance(st, (ast.If, ast.While, ast.For)):
                    st.body = _rw_stmts(st.body)
                    st.orelse = _rw_stmts(st.orelse)
                elif isinstance(st, ast.With):
                    st.body = _rw_stmts(st.body)
                elif isinstance(st, ast.Try):
                    st.body = _rw_stmts(st.body)
                    for h in st.handlers:
                        h.body = _rw_stmts(h.body)
                    st.orelse = _rw_stmts(st.orelse)
                    st.finalbody = _rw_stmts(st.finalbody)
                out.append(st)
            return out

        fn.body = _rw_stmts(fn.body)

    for st in tree.body:
        if isinstance(st, ast.FunctionDef):
            _rw_fn(st)
        elif isinstance(st, ast.ClassDef):
            for m in st.body:
                if isinstance(m, ast.FunctionDef):
                    _rw_fn(m)


def _rewrite_module_const_dict_group(tree: ast.Module) -> list[ast.ClassDef]:
    """Rewrite same-schema module const-str dicts returned via `dict` getters to a dataclass."""
    groups: dict[
        tuple[tuple[str, ...], tuple[str, ...]],
        list[tuple[int, str, list[str], list[ast.expr], list[tuple[str, ast.expr]]]],
    ] = {}
    for i, st in enumerate(tree.body):
        if not (
            isinstance(st, ast.Assign)
            and len(st.targets) == 1
            and isinstance(st.targets[0], ast.Name)
        ):
            continue
        name = st.targets[0].id
        if name.startswith("mod_"):
            continue
        parsed = _is_const_str_dict(st.value)
        if parsed is None:
            continue
        keys, vals = parsed
        if len(keys) < 2 or not all(k.isidentifier() for k in keys):
            continue
        ftys: list[tuple[str, ast.expr]] = []
        ok = True
        for k, v in zip(keys, vals, strict=True):
            ann = _infer_dict_or_simple_ann(v, {}, {})
            if ann is None:
                ok = False
                break
            ftys.append((k, ann))
        if not ok:
            continue
        type_sigs = tuple(ast.unparse(a) for _, a in ftys)
        if len(set(type_sigs)) < 2:
            continue
        # Ensure `name` is never reassigned or mutated via dict methods.
        safe = True
        for nd in ast.walk(tree):
            if (
                isinstance(nd, ast.Assign)
                and nd is not st
                and any(isinstance(t, ast.Name) and t.id == name for t in nd.targets)
            ):
                safe = False
                break
            if (
                isinstance(nd, ast.Attribute)
                and isinstance(nd.value, ast.Name)
                and nd.value.id == name
            ):
                safe = False
                break
        if not safe:
            continue
        groups.setdefault((tuple(keys), type_sigs), []).append((i, name, keys, vals, ftys))

    # Only convert groups with >= 2 dicts returned by a bare `dict` function/property.
    created: list[ast.ClassDef] = []
    var_rec: dict[str, str] = {}
    rec_keys: dict[str, set[str]] = {}
    prop_rec: dict[str, str] = {}
    grp_idx = 0

    for (keys_t, _sigs), members in groups.items():
        if len(members) < 2:
            continue
        member_names = {m[1] for m in members}
        matching_fns: list[ast.FunctionDef] = []
        for nd in ast.walk(tree):
            if isinstance(nd, ast.FunctionDef) and _is_generic_dict_ann(nd.returns):
                for b in nd.body:
                    if not isinstance(b, ast.Return) or b.value is None:
                        continue
                    rv = b.value
                    if isinstance(rv, ast.Name) and rv.id in member_names:
                        matching_fns.append(nd)
                        break
                    if (
                        isinstance(rv, ast.IfExp)
                        and isinstance(rv.body, ast.Name)
                        and isinstance(rv.orelse, ast.Name)
                        and rv.body.id in member_names
                        and rv.orelse.id in member_names
                    ):
                        matching_fns.append(nd)
                        break
        if not matching_fns:
            continue
        grp_idx += 1
        rname = f"_CompatRec_Grp{grp_idx}"
        created.append(_make_record_cls(rname, members[0][4]))
        rec_keys[rname] = set(keys_t)
        for st_i, mname, _ks, vals, _ft in members:
            var_rec[mname] = rname
            old_st = tree.body[st_i]
            new_st = ast.AnnAssign(
                target=ast.Name(mname, ast.Store()),
                annotation=ast.Name(rname, ast.Load()),
                value=_make_record_call(rname, vals),
                simple=1,
            )
            ast.copy_location(new_st, old_st)
            tree.body[st_i] = new_st
        for fn in matching_fns:
            prop_rec[fn.name] = rname
            fn.returns = ast.Name(rname, ast.Load())

    if not created:
        return []

    def _grp_rec_of(arg: ast.expr) -> str | None:
        if isinstance(arg, ast.Name) and arg.id in var_rec:
            return var_rec[arg.id]
        if isinstance(arg, ast.Attribute) and arg.attr in prop_rec:
            return prop_rec[arg.attr]
        return None

    fn_local_recs: dict[int, dict[str, str]] = {}
    calls_by_fn: dict[str, list[tuple[int, ast.Call]]] = {}
    cls_method_ids: set[int] = set()
    for cls in tree.body:
        if isinstance(cls, ast.ClassDef):
            for m in cls.body:
                if isinstance(m, ast.FunctionDef) and not any(
                    isinstance(d, ast.Name) and d.id == "staticmethod"
                    for d in m.decorator_list
                ):
                    cls_method_ids.add(id(m))
    for fn_nd in ast.walk(tree):
        if not isinstance(fn_nd, ast.FunctionDef):
            continue
        loc_r: dict[str, str] = {}
        loc_cnt: dict[str, int] = {}
        for nd in ast.walk(fn_nd):
            if (
                isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Name)
            ):
                nm = nd.targets[0].id
                loc_cnt[nm] = loc_cnt.get(nm, 0) + 1
                rn = _grp_rec_of(nd.value)
                if rn is not None:
                    loc_r[nm] = rn
            elif isinstance(nd, ast.Call):
                if isinstance(nd.func, ast.Attribute):
                    calls_by_fn.setdefault(nd.func.attr, []).append((id(fn_nd), nd))
                elif isinstance(nd.func, ast.Name):
                    calls_by_fn.setdefault(nd.func.id, []).append((id(fn_nd), nd))
        fn_local_recs[id(fn_nd)] = {k: v for k, v in loc_r.items() if loc_cnt.get(k, 0) == 1}

    param_rec: dict[int, dict[str, str]] = {}
    for fn_nd2 in ast.walk(tree):
        if not isinstance(fn_nd2, ast.FunctionDef):
            continue
        is_inst_m = id(fn_nd2) in cls_method_ids
        sites = calls_by_fn.get(fn_nd2.name, [])
        if not sites:
            continue
        for idx, arg in enumerate(fn_nd2.args.args):
            if not _is_generic_dict_ann(arg.annotation):
                continue
            call_pos = idx - 1 if is_inst_m else idx
            if call_pos < 0:
                continue
            matched: set[str] = set()
            for caller_id, c_nd in sites:
                a_expr: ast.expr | None = None
                if call_pos < len(c_nd.args):
                    a_expr = c_nd.args[call_pos]
                else:
                    for kw in c_nd.keywords:
                        if kw.arg == arg.arg:
                            a_expr = kw.value
                            break
                if a_expr is not None:
                    rn = _grp_rec_of(a_expr)
                    if rn is None and isinstance(a_expr, ast.Name):
                        rn = fn_local_recs.get(caller_id, {}).get(a_expr.id)
                    if rn is not None:
                        matched.add(rn)
            if len(matched) == 1:
                rn_one = next(iter(matched))
                arg.annotation = ast.Name(rn_one, ast.Load())
                param_rec.setdefault(id(fn_nd2), {})[arg.arg] = rn_one

    class _GrpSub(ast.NodeTransformer):
        def __init__(self) -> None:
            self._env: dict[str, str] = {}

        def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
            prev = self._env
            nxt = dict(prev)
            nxt.update(fn_local_recs.get(id(node), {}))
            nxt.update(param_rec.get(id(node), {}))
            self._env = nxt
            res = self.generic_visit(node)
            self._env = prev
            return res

        def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if not (isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str)):
                return node
            key = node.slice.value
            rn: str | None = None
            if isinstance(node.value, ast.Name):
                rn = self._env.get(node.value.id) or var_rec.get(node.value.id)
            else:
                rn = _grp_rec_of(node.value)
            if rn is not None and key in rec_keys.get(rn, set()):
                return ast.copy_location(ast.Attribute(node.value, key, node.ctx), node)
            return node

    _GrpSub().visit(tree)
    return created


def _rewrite_json_save_dict_schema(tree: ast.Module) -> list[ast.ClassDef]:
    """Rewrite `load() -> dict` (`default={...}`, `json.load`) + `save(d: dict)`."""
    created: list[ast.ClassDef] = []
    for fn in tree.body:
        if not (
            isinstance(fn, ast.FunctionDef)
            and fn.returns is not None
            and _is_bare_dict_name(fn.returns)
        ):
            continue
        def_asg = next(
            (
                st
                for st in fn.body
                if isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Name)
                and _is_const_str_dict(st.value) is not None
            ),
            None,
        )
        if def_asg is None or not isinstance(def_asg.targets[0], ast.Name):
            continue
        def_nm = def_asg.targets[0].id
        parsed = _is_const_str_dict(def_asg.value)
        assert parsed is not None
        keys, vals = parsed
        if not all(k.isidentifier() for k in keys):
            continue
        # Confirm `mod_json__load` / `json.load` and `default.update(...)` exist in `fn`.
        has_load = any(
            isinstance(n, ast.Call)
            and (
                (isinstance(n.func, ast.Name) and n.func.id == "mod_json__load")
                or (isinstance(n.func, ast.Attribute) and n.func.attr == "load")
            )
            for n in ast.walk(fn)
        )
        has_update = any(
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Attribute)
            and isinstance(n.func.value, ast.Name)
            and n.func.value.id == def_nm
            and n.func.attr == "update"
            for n in ast.walk(fn)
        )
        if not (has_load and has_update):
            continue
        # Infer scalar and list field types (empty list `[]` defaults to `list[int]`).
        ftys: list[tuple[str, ast.expr]] = []
        fkinds: dict[str, str] = {}
        ok = True
        for k, v in zip(keys, vals, strict=True):
            if isinstance(v, ast.Constant) and isinstance(v.value, bool):
                ftys.append((k, ast.Name("bool", ast.Load())))
                fkinds[k] = "bool"
            elif isinstance(v, ast.Constant) and type(v.value) is int:
                ftys.append((k, ast.Name("int", ast.Load())))
                fkinds[k] = "int"
            elif isinstance(v, ast.Constant) and isinstance(v.value, float):
                ftys.append((k, ast.Name("float", ast.Load())))
                fkinds[k] = "float"
            elif isinstance(v, ast.Constant) and isinstance(v.value, str):
                ftys.append((k, ast.Name("str", ast.Load())))
                fkinds[k] = "str"
            elif isinstance(v, ast.List) and not v.elts:
                ftys.append(
                    (
                        k,
                        ast.Subscript(
                            ast.Name("list", ast.Load()),
                            ast.Name("int", ast.Load()),
                            ast.Load(),
                        ),
                    )
                )
                fkinds[k] = "list[int]"
            else:
                ok = False
                break
        if not ok:
            continue
        rname = f"_CompatSave_{fn.name}"
        created.append(_make_record_cls(rname, ftys))
        key_set = set(keys)
        fn.returns = ast.Name(rname, ast.Load())
        def_asg.value = _make_record_call(rname, vals)

        # Find companion `save_fn(data: dict)` calling `__pyfasmc_json_dump` / `json.dump`.
        save_fns: list[ast.FunctionDef] = []
        for sfn in tree.body:
            if (
                isinstance(sfn, ast.FunctionDef)
                and len(sfn.args.args) == 1
                and sfn.args.args[0].annotation is not None
                and _is_bare_dict_name(sfn.args.args[0].annotation)
            ):
                p_nm = sfn.args.args[0].arg
                dump_calls = [
                    n
                    for n in ast.walk(sfn)
                    if isinstance(n, ast.Call)
                    and (
                        (isinstance(n.func, ast.Name) and n.func.id == "__pyfasmc_json_dump")
                        or (isinstance(n.func, ast.Attribute) and n.func.attr == "dump")
                    )
                    and len(n.args) >= 2
                    and isinstance(n.args[0], ast.Name)
                    and n.args[0].id == p_nm
                ]
                if dump_calls:
                    save_fns.append(sfn)
                    sfn.args.args[0].annotation = ast.Name(rname, ast.Load())
                    # Rewrite dump call to `f.write("{" + ... + "}")`.
                    for dc in dump_calls:
                        f_arg = copy.deepcopy(dc.args[1])
                        parts: list[ast.expr] = [ast.Constant("{")]
                        for ki, k in enumerate(keys):
                            if ki > 0:
                                parts.append(ast.Constant(", "))
                            parts.append(ast.Constant(f'"{k}": '))
                            f_acc = ast.Attribute(ast.Name(p_nm, ast.Load()), k, ast.Load())
                            kd = fkinds[k]
                            if kd == "int":
                                ser: ast.expr = ast.Call(
                                    ast.Name("mod_json__dumps_int", ast.Load()), [f_acc], []
                                )
                            elif kd == "bool":
                                ser = ast.Call(
                                    ast.Name("mod_json__dumps_bool", ast.Load()), [f_acc], []
                                )
                            elif kd == "float":
                                ser = ast.Call(
                                    ast.Name("mod_json__dumps_float", ast.Load()), [f_acc], []
                                )
                            elif kd == "str":
                                ser = ast.Call(
                                    ast.Name("mod_json__dumps_str", ast.Load()), [f_acc], []
                                )
                            else:
                                ser = ast.BinOp(
                                    ast.BinOp(
                                        ast.Constant("["),
                                        ast.Add(),
                                        ast.Call(
                                            ast.Attribute(
                                                ast.Constant(", "), "join", ast.Load()
                                            ),
                                            [
                                                ast.ListComp(
                                                    elt=ast.Call(
                                                        ast.Name("str", ast.Load()),
                                                        [ast.Name("_sv_x", ast.Load())],
                                                        [],
                                                    ),
                                                    generators=[
                                                        ast.comprehension(
                                                            target=ast.Name(
                                                                "_sv_x", ast.Store()
                                                            ),
                                                            iter=f_acc,
                                                            ifs=[],
                                                            is_async=0,
                                                        )
                                                    ],
                                                )
                                            ],
                                            [],
                                        ),
                                    ),
                                    ast.Add(),
                                    ast.Constant("]"),
                                )
                            parts.append(ser)
                        parts.append(ast.Constant("}"))
                        acc_expr: ast.expr = parts[0]
                        for pe in parts[1:]:
                            acc_expr = ast.BinOp(acc_expr, ast.Add(), pe)
                        dc.func = ast.Attribute(f_arg, "write", ast.Load())
                        dc.args = [acc_expr]
                        dc.keywords = []
                        ast.fix_missing_locations(dc)

        # Rewrite `load_fn` body to parse via `mod_json__loads(f.read())` into `def_nm.<k>`.
        for st_t in fn.body:
            if not isinstance(st_t, ast.Try):
                continue
            for inner_st in st_t.body:
                if not isinstance(inner_st, ast.If):
                    continue
                new_if_body: list[ast.stmt] = []
                for w_st in inner_st.body:
                    if isinstance(w_st, ast.With):
                        w_st.body = [
                            ast.Assign(
                                targets=[ast.Name("_sv_raw", ast.Store())],
                                value=ast.Call(
                                    ast.Attribute(
                                        ast.Name("f", ast.Load()), "read", ast.Load()
                                    ),
                                    [],
                                    [],
                                ),
                            )
                        ]
                        new_if_body.append(w_st)
                        new_if_body.append(
                            ast.Assign(
                                targets=[ast.Name("_sv_obj", ast.Store())],
                                value=ast.Call(
                                    ast.Name("mod_json__loads", ast.Load()),
                                    [ast.Name("_sv_raw", ast.Load())],
                                    [],
                                ),
                            )
                        )
                        for k in keys:
                            kd = fkinds[k]
                            tgt_a = ast.Attribute(
                                ast.Name(def_nm, ast.Load()), k, ast.Store()
                            )
                            cur_a = ast.Attribute(
                                ast.Name(def_nm, ast.Load()), k, ast.Load()
                            )
                            if kd == "int":
                                new_if_body.append(
                                    ast.Assign(
                                        [tgt_a],
                                        ast.Call(
                                            ast.Attribute(
                                                ast.Name("_sv_obj", ast.Load()),
                                                "get_int",
                                                ast.Load(),
                                            ),
                                            [ast.Constant(k), cur_a],
                                            [],
                                        ),
                                    )
                                )
                            elif kd == "bool":
                                new_if_body.append(
                                    ast.Assign(
                                        [tgt_a],
                                        ast.Call(
                                            ast.Attribute(
                                                ast.Name("_sv_obj", ast.Load()),
                                                "get_bool",
                                                ast.Load(),
                                            ),
                                            [ast.Constant(k), cur_a],
                                            [],
                                        ),
                                    )
                                )
                            elif kd == "str":
                                new_if_body.append(
                                    ast.Assign(
                                        [tgt_a],
                                        ast.Call(
                                            ast.Attribute(
                                                ast.Name("_sv_obj", ast.Load()),
                                                "get_str",
                                                ast.Load(),
                                            ),
                                            [ast.Constant(k), cur_a],
                                            [],
                                        ),
                                    )
                                )
                            elif kd == "float":
                                new_if_body.append(
                                    ast.Assign(
                                        [tgt_a],
                                        ast.Call(
                                            ast.Attribute(
                                                ast.Name("_sv_obj", ast.Load()),
                                                "get_float",
                                                ast.Load(),
                                            ),
                                            [ast.Constant(k), cur_a],
                                            [],
                                        ),
                                    )
                                )
                            else:
                                new_if_body.append(
                                    ast.If(
                                        test=ast.Call(
                                            ast.Attribute(
                                                ast.Name("_sv_obj", ast.Load()),
                                                "has_key",
                                                ast.Load(),
                                            ),
                                            [ast.Constant(k)],
                                            [],
                                        ),
                                        body=[
                                            ast.Assign(
                                                [ast.Name("_sv_arr", ast.Store())],
                                                ast.Call(
                                                    ast.Attribute(
                                                        ast.Name("_sv_obj", ast.Load()),
                                                        "get_obj",
                                                        ast.Load(),
                                                    ),
                                                    [ast.Constant(k)],
                                                    [],
                                                ),
                                            ),
                                            ast.For(
                                                target=ast.Name("_sv_i", ast.Store()),
                                                iter=ast.Call(
                                                    ast.Name("range", ast.Load()),
                                                    [
                                                        ast.Call(
                                                            ast.Name("len", ast.Load()),
                                                            [ast.Name("_sv_arr", ast.Load())],
                                                            [],
                                                        )
                                                    ],
                                                    [],
                                                ),
                                                body=[
                                                    ast.Expr(
                                                        ast.Call(
                                                            ast.Attribute(
                                                                cur_a, "append", ast.Load()
                                                            ),
                                                            [
                                                                ast.Call(
                                                                    ast.Attribute(
                                                                        ast.Call(
                                                                            ast.Attribute(
                                                                                ast.Name(
                                                                                    "_sv_arr",
                                                                                    ast.Load(),
                                                                                ),
                                                                                "at",
                                                                                ast.Load(),
                                                                            ),
                                                                            [
                                                                                ast.Name(
                                                                                    "_sv_i",
                                                                                    ast.Load(),
                                                                                )
                                                                            ],
                                                                            [],
                                                                        ),
                                                                        "as_int",
                                                                        ast.Load(),
                                                                    ),
                                                                    [],
                                                                    [],
                                                                )
                                                            ],
                                                            [],
                                                        )
                                                    )
                                                ],
                                                orelse=[],
                                            ),
                                        ],
                                        orelse=[],
                                    )
                                )
                if new_if_body:
                    inner_st.body = new_if_body
                    ast.fix_missing_locations(inner_st)

        # Find class attributes assigned `self.<attr> = load_fn()`.
        save_attrs: set[str] = {
            nd.targets[0].attr
            for nd in ast.walk(tree)
            if isinstance(nd, ast.Assign)
            and len(nd.targets) == 1
            and isinstance(nd.targets[0], ast.Attribute)
            and isinstance(nd.targets[0].value, ast.Name)
            and nd.targets[0].value.id == "self"
            and isinstance(nd.value, ast.Call)
            and isinstance(nd.value.func, ast.Name)
            and nd.value.func.id == fn.name
        }
        if not save_attrs:
            continue

        class _SaveAttrSub(ast.NodeTransformer):
            def __init__(self, attrs: set[str], keys_s: set[str]) -> None:
                self._attrs = attrs
                self._keys = keys_s

            def visit_Call(self, node: ast.Call) -> ast.AST:
                node = self.generic_visit(node)  # type: ignore[assignment]
                if (
                    isinstance(node.func, ast.Attribute)
                    and node.func.attr == "get"
                    and isinstance(node.func.value, ast.Attribute)
                    and isinstance(node.func.value.value, ast.Name)
                    and node.func.value.value.id == "self"
                    and node.func.value.attr in self._attrs
                    and len(node.args) in (1, 2)
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)
                    and node.args[0].value in self._keys
                ):
                    return ast.copy_location(
                        ast.Attribute(node.func.value, node.args[0].value, ast.Load()),
                        node,
                    )
                return node

            def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
                node = self.generic_visit(node)  # type: ignore[assignment]
                if (
                    isinstance(node.value, ast.Attribute)
                    and isinstance(node.value.value, ast.Name)
                    and node.value.value.id == "self"
                    and node.value.attr in self._attrs
                    and isinstance(node.slice, ast.Constant)
                    and isinstance(node.slice.value, str)
                    and node.slice.value in self._keys
                ):
                    return ast.copy_location(
                        ast.Attribute(node.value, node.slice.value, node.ctx),
                        node,
                    )
                return node

        _SaveAttrSub(save_attrs, key_set).visit(tree)
    return created


def _rewrite_search_state_dict(tree: ast.Module) -> list[ast.ClassDef]:
    """Lower `state: Dict[str, object]` holding scalars + `lambda: id != self.attr` to dataclass."""
    created: list[ast.ClassDef] = []
    cls_defs = {
        st.name: st
        for st in tree.body
        if isinstance(st, ast.ClassDef) and not st.name.startswith("mod_")
    }
    for cls in list(cls_defs.values()):
        for fn in cls.body:
            if not isinstance(fn, ast.FunctionDef):
                continue
            # Find `state: Dict[str, object] = {..., "cb": cb_param}`.
            state_decl: ast.AnnAssign | None = None
            cb_key: str | None = None
            cb_param: str | None = None
            scalar_fields: list[tuple[str, ast.expr]] = []
            for nd in fn.body:
                if not (
                    isinstance(nd, ast.AnnAssign)
                    and isinstance(nd.target, ast.Name)
                    and nd.value is not None
                    and _is_generic_dict_ann(nd.annotation)
                ):
                    continue
                parsed = _is_const_str_dict(nd.value)
                if parsed is None:
                    continue
                ks, vs = parsed
                sc_tmp: list[tuple[str, ast.expr]] = []
                cb_tmp: tuple[str, str] | None = None
                ok = True
                for k, v in zip(ks, vs, strict=True):
                    if isinstance(v, ast.Name) and any(
                        a.arg == v.id and a.annotation is None for a in fn.args.args
                    ):
                        if cb_tmp is not None:
                            ok = False
                            break
                        cb_tmp = (k, v.id)
                    else:
                        ann = _infer_simple_ann(v, {}, {})
                        if ann is None and isinstance(v, ast.BinOp):
                            ann = ast.Name("float", ast.Load())
                        if ann is None:
                            ok = False
                            break
                        sc_tmp.append((k, ann))
                if ok and cb_tmp is not None and sc_tmp:
                    state_decl = nd
                    scalar_fields = sc_tmp
                    cb_key, cb_param = cb_tmp
                    break
            if state_decl is None or cb_key is None or cb_param is None:
                continue
            assert isinstance(state_decl.target, ast.Name)
            state_nm = state_decl.target.id
            # Find the unique lambda `lambda: req_id != self.<attr>` passed to `cb_param`.
            owner_cls_nm: str | None = None
            req_var_nm: str | None = None
            owner_attr_nm: str | None = None
            lambda_calls: list[tuple[ast.Call, ast.keyword]] = []
            ok_call = True
            for o_cls in cls_defs.values():
                for o_m in o_cls.body:
                    if not isinstance(o_m, ast.FunctionDef):
                        continue
                    for c_nd in ast.walk(o_m):
                        if (
                            isinstance(c_nd, ast.Call)
                            and isinstance(c_nd.func, ast.Attribute)
                            and c_nd.func.attr == fn.name
                        ):
                            for kw in c_nd.keywords:
                                if kw.arg != cb_param:
                                    continue
                                if (
                                    isinstance(kw.value, ast.Lambda)
                                    and not kw.value.args.args
                                    and isinstance(kw.value.body, ast.Compare)
                                    and len(kw.value.body.ops) == 1
                                    and isinstance(kw.value.body.ops[0], ast.NotEq)
                                    and isinstance(kw.value.body.left, ast.Name)
                                    and isinstance(kw.value.body.comparators[0], ast.Attribute)
                                    and isinstance(
                                        kw.value.body.comparators[0].value, ast.Name
                                    )
                                    and kw.value.body.comparators[0].value.id == "self"
                                ):
                                    if owner_cls_nm is not None:
                                        ok_call = False
                                        break
                                    owner_cls_nm = o_cls.name
                                    req_var_nm = kw.value.body.left.id
                                    owner_attr_nm = kw.value.body.comparators[0].attr
                                    lambda_calls.append((c_nd, kw))
                                else:
                                    ok_call = False
                                    break
                        if not ok_call:
                            break
            if (
                not ok_call
                or owner_cls_nm is None
                or req_var_nm is None
                or owner_attr_nm is None
            ):
                continue
            rname = f"_CompatState_{fn.name}"
            dc_fields = [
                *scalar_fields,
                ("has_cancel", ast.Name("bool", ast.Load())),
                (
                    "cancel_owner",
                    ast.Subscript(
                        ast.Name("Optional", ast.Load()),
                        ast.Name(owner_cls_nm, ast.Load()),
                        ast.Load(),
                    ),
                ),
                ("cancel_id", ast.Name("int", ast.Load())),
            ]
            created.append(_make_record_cls(rname, dc_fields))
            # Rewrite `fn` param `cancel_fn=None` -> `has_cancel, cancel_owner, cancel_id`.
            p_idx = next(i for i, a in enumerate(fn.args.args) if a.arg == cb_param)
            d_start = len(fn.args.args) - len(fn.args.defaults)
            if p_idx >= d_start:
                fn.args.defaults.pop(p_idx - d_start)
            fn.args.args[p_idx : p_idx + 1] = [
                ast.arg("has_cancel", ast.Name("bool", ast.Load())),
                ast.arg(
                    "cancel_owner",
                    ast.Subscript(
                        ast.Name("Optional", ast.Load()),
                        ast.Name(owner_cls_nm, ast.Load()),
                        ast.Load(),
                    ),
                ),
                ast.arg("cancel_id", ast.Name("int", ast.Load())),
            ]
            fn.args.defaults.extend(
                [ast.Constant(False), ast.Constant(None), ast.Constant(0)]
            )
            # Rewrite `state_decl` constructor call.
            assert state_decl.value is not None
            parsed_d = _is_const_str_dict(state_decl.value)
            assert parsed_d is not None
            val_map = dict(zip(parsed_d[0], parsed_d[1], strict=True))
            ctor_args = [val_map[k] for k, _ in scalar_fields] + [
                ast.Name("has_cancel", ast.Load()),
                ast.Name("cancel_owner", ast.Load()),
                ast.Name("cancel_id", ast.Load()),
            ]
            state_decl.annotation = ast.Name(rname, ast.Load())
            state_decl.value = _make_record_call(rname, ctor_args)
            ast.fix_missing_locations(state_decl)
            # Rewrite call site passing `cancel_fn=lambda: ...`.
            for c_nd, kw in lambda_calls:
                c_nd.keywords.remove(kw)
                c_nd.keywords.extend(
                    [
                        ast.keyword("has_cancel", ast.Constant(True)),
                        ast.keyword("cancel_owner", ast.Name("self", ast.Load())),
                        ast.keyword("cancel_id", ast.Name(req_var_nm, ast.Load())),
                    ]
                )
                ast.fix_missing_locations(c_nd)
            # Rewrite sibling methods taking `state: Dict[str, object]`.
            sk_set = {k for k, _ in scalar_fields}
            target_fns: list[ast.FunctionDef] = [fn]
            for sib in cls.body:
                if not isinstance(sib, ast.FunctionDef) or sib is fn:
                    continue
                for s_arg in sib.args.args:
                    if s_arg.arg == state_nm and _is_generic_dict_ann(s_arg.annotation):
                        s_arg.annotation = ast.Name(rname, ast.Load())
                        target_fns.append(sib)
            for tfn in target_fns:
                # Drop `cancel_fn = state.get("cancel_fn")` and rewrite `cancel_fn` check.
                class _StRw(ast.NodeTransformer):
                    def __init__(
                        self, sn: str, ck: str, cp: str, sk: set[str], o_attr: str
                    ) -> None:
                        self._sn = sn
                        self._ck = ck
                        self._cp = cp
                        self._sk = sk
                        self._o_attr = o_attr

                    def visit_Assign(self, node: ast.Assign) -> ast.AST | None:
                        if (
                            len(node.targets) == 1
                            and isinstance(node.targets[0], ast.Name)
                            and node.targets[0].id == self._cp
                            and isinstance(node.value, ast.Call)
                            and isinstance(node.value.func, ast.Attribute)
                            and isinstance(node.value.func.value, ast.Name)
                            and node.value.func.value.id == self._sn
                            and node.value.func.attr == "get"
                            and len(node.value.args) == 1
                            and isinstance(node.value.args[0], ast.Constant)
                            and node.value.args[0].value == self._ck
                        ):
                            return None
                        return self.generic_visit(node)

                    def visit_BoolOp(self, node: ast.BoolOp) -> ast.AST:
                        node = self.generic_visit(node)  # type: ignore[assignment]
                        if (
                            isinstance(node.op, ast.And)
                            and len(node.values) == 2
                            and isinstance(node.values[0], ast.Compare)
                            and isinstance(node.values[0].left, ast.Name)
                            and node.values[0].left.id == self._cp
                            and isinstance(node.values[1], ast.Call)
                            and isinstance(node.values[1].func, ast.Name)
                            and node.values[1].func.id == self._cp
                        ):
                            return ast.BoolOp(
                                op=ast.And(),
                                values=[
                                    ast.Attribute(
                                        ast.Name(self._sn, ast.Load()),
                                        "has_cancel",
                                        ast.Load(),
                                    ),
                                    ast.Compare(
                                        left=ast.Attribute(
                                            ast.Name(self._sn, ast.Load()),
                                            "cancel_owner",
                                            ast.Load(),
                                        ),
                                        ops=[ast.IsNot()],
                                        comparators=[ast.Constant(None)],
                                    ),
                                    ast.Compare(
                                        left=ast.Attribute(
                                            ast.Name(self._sn, ast.Load()),
                                            "cancel_id",
                                            ast.Load(),
                                        ),
                                        ops=[ast.NotEq()],
                                        comparators=[
                                            ast.Attribute(
                                                ast.Attribute(
                                                    ast.Name(self._sn, ast.Load()),
                                                    "cancel_owner",
                                                    ast.Load(),
                                                ),
                                                self._o_attr,
                                                ast.Load(),
                                            )
                                        ],
                                    ),
                                ],
                            )
                        return node

                    def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
                        node = self.generic_visit(node)  # type: ignore[assignment]
                        if (
                            isinstance(node.value, ast.Name)
                            and node.value.id == self._sn
                            and isinstance(node.slice, ast.Constant)
                            and isinstance(node.slice.value, str)
                            and node.slice.value in self._sk
                        ):
                            return ast.copy_location(
                                ast.Attribute(node.value, node.slice.value, node.ctx),
                                node,
                            )
                        return node

                _StRw(state_nm, cb_key, cb_param, sk_set, owner_attr_nm).visit(tfn)
                ast.fix_missing_locations(tfn)
    return created


def _rewrite_fn_return_dict_records(tree: ast.Module) -> list[ast.ClassDef]:
    """Lower factory functions returning a fixed-schema dict (e.g. `build_level`) to dataclasses."""
    known_classes = {st.name for st in tree.body if isinstance(st, ast.ClassDef)}
    created: list[ast.ClassDef] = []

    def _infer_fn_local_anns(fn: ast.FunctionDef) -> dict[str, ast.expr]:
        anns: dict[str, ast.expr] = {}
        opt_cls: dict[str, str] = {}
        has_none: set[str] = set()
        list_elems: dict[str, ast.expr] = {}
        for nd in ast.walk(fn):
            if isinstance(nd, ast.Assign) and len(nd.targets) == 1 and isinstance(
                nd.targets[0], ast.Name
            ):
                nm = nd.targets[0].id
                val = nd.value
                if isinstance(val, ast.Constant):
                    if val.value is None:
                        has_none.add(nm)
                    elif isinstance(val.value, bool):
                        anns[nm] = ast.Name("bool", ast.Load())
                    elif isinstance(val.value, int):
                        anns[nm] = ast.Name("int", ast.Load())
                    elif isinstance(val.value, float):
                        anns[nm] = ast.Name("float", ast.Load())
                    elif isinstance(val.value, str):
                        anns[nm] = ast.Name("str", ast.Load())
                elif (
                    isinstance(val, ast.Call)
                    and isinstance(val.func, ast.Name)
                    and val.func.id in known_classes
                ):
                    opt_cls[nm] = val.func.id
                    anns[nm] = ast.Name(val.func.id, ast.Load())
                elif isinstance(val, ast.Tuple) and val.elts:
                    etys = [_infer_simple_ann(e, anns, {}) for e in val.elts]
                    if all(t is not None for t in etys):
                        anns[nm] = ast.Subscript(
                            value=ast.Name("tuple", ast.Load()),
                            slice=ast.Tuple(
                                elts=[t for t in etys if t is not None], ctx=ast.Load()
                            ),
                            ctx=ast.Load(),
                        )
                elif isinstance(val, ast.List) and val.elts:
                    e0 = _infer_simple_ann(val.elts[0], anns, {})
                    if e0 is not None and all(
                        ast.dump(_infer_simple_ann(el, anns, {}) or ast.Name("?", ast.Load()))
                        == ast.dump(e0)
                        for el in val.elts[1:]
                    ):
                        list_elems[nm] = e0
            elif (
                isinstance(nd, ast.Call)
                and isinstance(nd.func, ast.Attribute)
                and nd.func.attr == "append"
                and isinstance(nd.func.value, ast.Name)
                and len(nd.args) == 1
            ):
                lnm = nd.func.value.id
                a0 = nd.args[0]
                if (
                    isinstance(a0, ast.Call)
                    and isinstance(a0.func, ast.Name)
                    and a0.func.id in known_classes
                ):
                    list_elems.setdefault(lnm, ast.Name(a0.func.id, ast.Load()))
                else:
                    ea = _infer_simple_ann(a0, anns, {})
                    if ea is not None:
                        list_elems.setdefault(lnm, ea)
        for nm, ety in list_elems.items():
            anns[nm] = ast.Subscript(
                value=ast.Name("list", ast.Load()),
                slice=copy.deepcopy(ety),
                ctx=ast.Load(),
            )
        for nm in has_none:
            if nm in opt_cls:
                anns[nm] = ast.BinOp(
                    left=ast.Name(opt_cls[nm], ast.Load()),
                    op=ast.BitOr(),
                    right=ast.Constant(None),
                )
        return anns

    for fn in list(tree.body):
        if not isinstance(fn, ast.FunctionDef) or fn.name.startswith("mod_"):
            continue
        if fn.returns is None or not _is_bare_dict_name(fn.returns):
            continue
        returns = [
            nd
            for nd in ast.walk(fn)
            if isinstance(nd, ast.Return) and nd.value is not None
        ]
        if not returns:
            continue
        parsed_rets: list[tuple[ast.Return, list[str], list[ast.expr]]] = []
        ok_rets = True
        for rt in returns:
            assert rt.value is not None
            p = _is_const_str_dict(rt.value)
            if p is None or len(p[0]) < 2 or not all(k.isidentifier() for k in p[0]):
                ok_rets = False
                break
            parsed_rets.append((rt, p[0], p[1]))
        if not ok_rets:
            continue
        keys0 = parsed_rets[0][1]
        if any(ks != keys0 for _, ks, _ in parsed_rets[1:]):
            continue
        key_set = set(keys0)

        local_anns = _infer_fn_local_anns(fn)
        field_anns: list[ast.expr | None] = []
        for idx_k in range(len(keys0)):
            ft: ast.expr | None = None
            for _, _, vals in parsed_rets:
                vt = _infer_simple_ann(vals[idx_k], local_anns, {})
                if vt is None:
                    ft = None
                    break
                if ft is None:
                    ft = vt
                elif ast.dump(ft) != ast.dump(vt):
                    ft = None
                    break
            field_anns.append(ft)
        if any(t is None for t in field_anns):
            continue

        # Ensure every call to `fn` assigns to `self.<attr>` or a local var, and every use
        # of those targets is strictly `target["known_key"]` read.
        self_holders: set[tuple[str, str]] = set()
        local_holders: list[tuple[ast.FunctionDef, str]] = []
        parents: dict[ast.AST, ast.AST] = {}
        for par in ast.walk(tree):
            for ch in ast.iter_child_nodes(par):
                parents[ch] = par
        fn_refs_ok = True
        for nd in ast.walk(tree):
            if isinstance(nd, ast.Name) and nd.id == fn.name and isinstance(nd.ctx, ast.Load):
                par_f = parents.get(nd)
                if not (isinstance(par_f, ast.Call) and par_f.func is nd):
                    fn_refs_ok = False
                    break
                gpar = parents.get(par_f)
                if not (
                    isinstance(gpar, ast.Assign)
                    and len(gpar.targets) == 1
                    and gpar.value is par_f
                ):
                    fn_refs_ok = False
                    break
                tgt = gpar.targets[0]
                if (
                    isinstance(tgt, ast.Attribute)
                    and isinstance(tgt.value, ast.Name)
                    and tgt.value.id == "self"
                ):
                    owner_cls = ""
                    cur: ast.AST | None = gpar
                    while cur is not None:
                        if isinstance(cur, ast.ClassDef):
                            owner_cls = cur.name
                            break
                        cur = parents.get(cur)
                    if not owner_cls:
                        fn_refs_ok = False
                        break
                    self_holders.add((owner_cls, tgt.attr))
                elif isinstance(tgt, ast.Name):
                    owner_fn: ast.FunctionDef | None = None
                    cur_f: ast.AST | None = gpar
                    while cur_f is not None:
                        if isinstance(cur_f, ast.FunctionDef):
                            owner_fn = cur_f
                            break
                        cur_f = parents.get(cur_f)
                    if owner_fn is None:
                        fn_refs_ok = False
                        break
                    local_holders.append((owner_fn, tgt.id))
                else:
                    fn_refs_ok = False
                    break
        if not fn_refs_ok or (not self_holders and not local_holders):
            continue

        # Validate all uses of `self.<attr>` holders.
        cls_map = {st.name: st for st in tree.body if isinstance(st, ast.ClassDef)}
        holders_ok = True
        for cnm, anm in self_holders:
            cls_nd = cls_map.get(cnm)
            if cls_nd is None:
                holders_ok = False
                break
            c_parents: dict[ast.AST, ast.AST] = {}
            for par in ast.walk(cls_nd):
                for ch in ast.iter_child_nodes(par):
                    c_parents[ch] = par
            for nd in ast.walk(cls_nd):
                if (
                    isinstance(nd, ast.Attribute)
                    and isinstance(nd.value, ast.Name)
                    and nd.value.id == "self"
                    and nd.attr == anm
                ):
                    par_c = c_parents.get(nd)
                    if isinstance(nd.ctx, ast.Store):
                        if not (
                            isinstance(par_c, ast.Assign)
                            and len(par_c.targets) == 1
                            and (
                                (
                                    isinstance(par_c.value, ast.Constant)
                                    and par_c.value.value is None
                                )
                                or (
                                    isinstance(par_c.value, ast.Call)
                                    and isinstance(par_c.value.func, ast.Name)
                                    and par_c.value.func.id == fn.name
                                )
                            )
                        ):
                            holders_ok = False
                            break
                    elif (
                        isinstance(par_c, ast.Subscript)
                        and par_c.value is nd
                        and isinstance(par_c.ctx, ast.Load)
                        and isinstance(par_c.slice, ast.Constant)
                        and isinstance(par_c.slice.value, str)
                        and par_c.slice.value in key_set
                    ):
                        continue
                    else:
                        holders_ok = False
                        break
            if not holders_ok:
                break
        if not holders_ok:
            continue

        for owner_fn, lnm in local_holders:
            f_parents: dict[ast.AST, ast.AST] = {}
            for par in ast.walk(owner_fn):
                for ch in ast.iter_child_nodes(par):
                    f_parents[ch] = par
            for nd in ast.walk(owner_fn):
                if isinstance(nd, ast.Name) and nd.id == lnm:
                    par_l = f_parents.get(nd)
                    if isinstance(nd.ctx, ast.Store):
                        if not (
                            isinstance(par_l, ast.Assign)
                            and len(par_l.targets) == 1
                            and (
                                (
                                    isinstance(par_l.value, ast.Constant)
                                    and par_l.value.value is None
                                )
                                or (
                                    isinstance(par_l.value, ast.Call)
                                    and isinstance(par_l.value.func, ast.Name)
                                    and par_l.value.func.id == fn.name
                                )
                            )
                        ):
                            holders_ok = False
                            break
                    elif (
                        isinstance(par_l, ast.Subscript)
                        and par_l.value is nd
                        and isinstance(par_l.ctx, ast.Load)
                        and isinstance(par_l.slice, ast.Constant)
                        and isinstance(par_l.slice.value, str)
                        and par_l.slice.value in key_set
                    ):
                        continue
                    else:
                        holders_ok = False
                        break
            if not holders_ok:
                break
        if not holders_ok:
            continue

        rname = f"_CompatRet_{fn.name}"
        fields = [
            (k, t) for k, t in zip(keys0, field_anns, strict=True) if t is not None
        ]
        created.append(_make_record_cls(rname, fields))
        fn.returns = ast.Name(rname, ast.Load())
        for rt, _, vals in parsed_rets:
            rt.value = _make_record_call(rname, vals)

        for cnm, anm in self_holders:
            cls_nd = cls_map[cnm]
            # Annotate `self.<anm> = None` as `Optional[rname]`.
            for mem in cls_nd.body:
                if isinstance(mem, ast.FunctionDef) and mem.name == "__init__":
                    for bi, b in enumerate(mem.body):
                        if (
                            isinstance(b, ast.Assign)
                            and len(b.targets) == 1
                            and isinstance(b.targets[0], ast.Attribute)
                            and isinstance(b.targets[0].value, ast.Name)
                            and b.targets[0].value.id == "self"
                            and b.targets[0].attr == anm
                            and isinstance(b.value, ast.Constant)
                            and b.value.value is None
                        ):
                            ann_s = ast.AnnAssign(
                                target=b.targets[0],
                                annotation=ast.BinOp(
                                    left=ast.Name(rname, ast.Load()),
                                    op=ast.BitOr(),
                                    right=ast.Constant(None),
                                ),
                                value=b.value,
                                simple=0,
                            )
                            ast.copy_location(ann_s, b)
                            mem.body[bi] = ann_s
            for mem in cls_nd.body:
                if isinstance(mem, ast.FunctionDef):
                    _rewrite_field_subscripts(mem, {}, {anm: (rname, key_set, False)})

        for owner_fn, lnm in local_holders:

            class _LocSubRw(ast.NodeTransformer):
                def __init__(self, nm: str, ks: set[str]) -> None:
                    self._nm = nm
                    self._ks = ks

                def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
                    node = self.generic_visit(node)  # type: ignore[assignment]
                    if (
                        isinstance(node.value, ast.Name)
                        and node.value.id == self._nm
                        and isinstance(node.slice, ast.Constant)
                        and isinstance(node.slice.value, str)
                        and node.slice.value in self._ks
                    ):
                        rep = ast.Attribute(
                            value=node.value, attr=node.slice.value, ctx=node.ctx
                        )
                        return ast.copy_location(rep, node)
                    return node

            _LocSubRw(lnm, key_set).visit(owner_fn)
    return created


def _rewrite_json_dataclass_serde(tree: ast.Module) -> None:
    """Rewrite `@dataclass` `to_dict`/`from_dict` + JSON override helpers to `JsonValue`."""
    dc_classes: dict[str, ast.ClassDef] = {}
    for st in tree.body:
        if (
            isinstance(st, ast.ClassDef)
            and not st.name.startswith("mod_")
            and any(
                (isinstance(d, ast.Name) and d.id == "dataclass")
                or (
                    isinstance(d, ast.Call)
                    and isinstance(d.func, ast.Name)
                    and d.func.id == "dataclass"
                )
                for d in st.decorator_list
            )
        ):
            dc_classes[st.name] = st
    if not dc_classes:
        return

    # Find dataclasses with both `to_dict(self) -> dict` and `@staticmethod from_dict(d: dict)`.
    serde_classes: dict[str, tuple[ast.FunctionDef, ast.FunctionDef, dict[str, ast.expr]]] = {}
    for cname, cls in dc_classes.items():
        to_fn: ast.FunctionDef | None = None
        from_fn: ast.FunctionDef | None = None
        for m in cls.body:
            if not isinstance(m, ast.FunctionDef):
                continue
            if (
                m.name == "to_dict"
                and len(m.args.args) == 1
                and m.returns is not None
                and _is_bare_dict_name(m.returns)
                and len(m.body) == 1
                and isinstance(m.body[0], ast.Return)
                and isinstance(m.body[0].value, ast.Dict)
            ):
                to_fn = m
            elif (
                m.name == "from_dict"
                and len(m.args.args) == 1
                and m.args.args[0].annotation is not None
                and _is_bare_dict_name(m.args.args[0].annotation)
                and any(
                    isinstance(d, ast.Name) and d.id == "staticmethod" for d in m.decorator_list
                )
            ):
                from_fn = m
        if to_fn is not None and from_fn is not None:
            f_anns = {
                b.target.id: b.annotation
                for b in cls.body
                if isinstance(b, ast.AnnAssign) and isinstance(b.target, ast.Name)
            }
            serde_classes[cname] = (to_fn, from_fn, f_anns)
    if not serde_classes:
        return

    def _json_ser_expr(k: str, val_e: ast.expr, f_anns: dict[str, ast.expr]) -> ast.expr | None:
        key_lit = ast.Constant(f'"{k}":')
        # Direct `self.<field>`, `list(self.<field>)`, or `[r.to_dict() for r in self.<f>.values()]`
        f_nm: str | None = None
        if (
            isinstance(val_e, ast.Attribute)
            and isinstance(val_e.value, ast.Name)
            and val_e.value.id == "self"
        ):
            f_nm = val_e.attr
        elif (
            isinstance(val_e, ast.Call)
            and isinstance(val_e.func, ast.Name)
            and val_e.func.id == "list"
            and len(val_e.args) == 1
            and isinstance(val_e.args[0], ast.Attribute)
            and isinstance(val_e.args[0].value, ast.Name)
            and val_e.args[0].value.id == "self"
        ):
            f_nm = val_e.args[0].attr
        if f_nm is not None and f_nm in f_anns:
            ann_s = ast.unparse(f_anns[f_nm]).replace("List[", "list[").replace("Tuple[", "tuple[")
            acc = ast.Attribute(ast.Name("self", ast.Load()), f_nm, ast.Load())
            if ann_s == "int":
                ser: ast.expr = ast.Call(ast.Name("mod_json__dumps_int", ast.Load()), [acc], [])
            elif ann_s == "bool":
                ser = ast.Call(ast.Name("mod_json__dumps_bool", ast.Load()), [acc], [])
            elif ann_s == "float":
                ser = ast.Call(ast.Name("mod_json__dumps_float", ast.Load()), [acc], [])
            elif ann_s == "str":
                ser = ast.Call(ast.Name("mod_json__dumps_str", ast.Load()), [acc], [])
            elif ann_s == "list[str]":
                ser = ast.Call(ast.Name("mod_json__dumps_list_str", ast.Load()), [acc], [])
            elif ann_s == "list[int]":
                ser = ast.Call(ast.Name("mod_json__dumps_list_int", ast.Load()), [acc], [])
            elif ann_s == "tuple[int, int, int]":
                ser = ast.Call(
                    ast.Name("mod_json__dumps_list_int", ast.Load()),
                    [
                        ast.List(
                            elts=[
                                ast.Subscript(copy.deepcopy(acc), ast.Constant(i), ast.Load())
                                for i in range(3)
                            ],
                            ctx=ast.Load(),
                        )
                    ],
                    [],
                )
            else:
                return None
            return ast.BinOp(key_lit, ast.Add(), ser)
        if (
            isinstance(val_e, ast.ListComp)
            and len(val_e.generators) == 1
            and isinstance(val_e.elt, ast.Call)
            and isinstance(val_e.elt.func, ast.Attribute)
            and val_e.elt.func.attr == "to_dict"
            and not val_e.elt.args
        ):
            inner_str = ast.Call(
                ast.Attribute(ast.Constant(","), "join", ast.Load()),
                [copy.deepcopy(val_e)],
                [],
            )
            arr_expr = ast.BinOp(
                ast.BinOp(ast.Constant("["), ast.Add(), inner_str),
                ast.Add(),
                ast.Constant("]"),
            )
            return ast.BinOp(key_lit, ast.Add(), arr_expr)
        return None

    rewritten_classes: set[str] = set()
    for cname, (to_fn, from_fn, f_anns) in serde_classes.items():
        ret_st = to_fn.body[0]
        assert isinstance(ret_st, ast.Return) and isinstance(ret_st.value, ast.Dict)
        parts: list[ast.expr] = []
        ok_to = True
        for dk, dv in zip(ret_st.value.keys, ret_st.value.values, strict=True):
            if not (isinstance(dk, ast.Constant) and isinstance(dk.value, str)):
                ok_to = False
                break
            part = _json_ser_expr(dk.value, dv, f_anns)
            if part is None:
                ok_to = False
                break
            parts.append(part)
        if not ok_to or not parts:
            continue

        # Rewrite `to_dict(self) -> str`.
        joined_expr = parts[0]
        for p_e in parts[1:]:
            joined_expr = ast.BinOp(
                ast.BinOp(joined_expr, ast.Add(), ast.Constant(",")), ast.Add(), p_e
            )
        to_fn.returns = ast.Name("str", ast.Load())
        to_fn.body = [
            ast.Return(
                value=ast.BinOp(
                    ast.BinOp(ast.Constant("{"), ast.Add(), joined_expr),
                    ast.Add(),
                    ast.Constant("}"),
                )
            )
        ]
        ast.fix_missing_locations(to_fn)

        # Rewrite `from_dict(d: mod_json__JsonValue) -> Cls`.
        p_nm = from_fn.args.args[0].arg
        from_fn.args.args[0].annotation = ast.Name("mod_json__JsonValue", ast.Load())

        # Extract default expressions from original `from_dict` calls (`d.get("k", def)`).
        orig_defaults: dict[str, ast.expr] = {}
        nested_calls: dict[str, str] = {}
        for nd in ast.walk(from_fn):
            if (
                isinstance(nd, ast.Call)
                and isinstance(nd.func, ast.Attribute)
                and nd.func.attr == "get"
                and isinstance(nd.func.value, ast.Name)
                and nd.func.value.id == p_nm
                and len(nd.args) >= 1
                and isinstance(nd.args[0], ast.Constant)
                and isinstance(nd.args[0].value, str)
            ):
                if len(nd.args) == 2:
                    orig_defaults[nd.args[0].value] = copy.deepcopy(nd.args[1])
            elif (
                isinstance(nd, ast.For)
                and isinstance(nd.iter, ast.Call)
                and isinstance(nd.iter.func, ast.Attribute)
                and nd.iter.func.attr == "get"
                and nd.iter.args
                and isinstance(nd.iter.args[0], ast.Constant)
                and isinstance(nd.iter.args[0].value, str)
            ):
                for s_b in nd.body:
                    if (
                        isinstance(s_b, ast.Assign)
                        and isinstance(s_b.value, ast.Call)
                        and isinstance(s_b.value.func, ast.Attribute)
                        and s_b.value.func.attr == "from_dict"
                        and isinstance(s_b.value.func.value, ast.Name)
                        and s_b.value.func.value.id in serde_classes
                    ):
                        nested_calls[nd.iter.args[0].value] = s_b.value.func.value.id

        # Rewrite `d["k"]`, `d.get("k", def)`, and `int`/`str`/`bool` calls in `from_dict`.
        class _FromRw(ast.NodeTransformer):
            def __init__(self, pn: str, fa: dict[str, ast.expr], nc: dict[str, str]) -> None:
                self._p = pn
                self._fa = fa
                self._nc = nc

            def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
                if (
                    isinstance(node.value, ast.Name)
                    and node.value.id == self._p
                    and isinstance(node.slice, ast.Constant)
                    and isinstance(node.slice.value, str)
                ):
                    k = node.slice.value
                    ann_s = ast.unparse(self._fa.get(k, ast.Name("int", ast.Load())))
                    m_nm = (
                        "get_str"
                        if ann_s == "str"
                        else (
                            "get_bool"
                            if ann_s == "bool"
                            else ("get_float" if ann_s == "float" else "get_int")
                        )
                    )
                    def_v: ast.expr = (
                        ast.Constant("")
                        if m_nm == "get_str"
                        else (
                            ast.Constant(False)
                            if m_nm == "get_bool"
                            else (ast.Constant(0.0) if m_nm == "get_float" else ast.Constant(0))
                        )
                    )
                    return ast.copy_location(
                        ast.Call(
                            ast.Attribute(ast.Name(self._p, ast.Load()), m_nm, ast.Load()),
                            [ast.Constant(k), def_v],
                            [],
                        ),
                        node,
                    )
                return self.generic_visit(node)

            def visit_Call(self, node: ast.Call) -> ast.AST:
                if (
                    isinstance(node.func, ast.Name)
                    and node.func.id == "tuple"
                    and len(node.args) == 1
                    and isinstance(node.args[0], ast.GeneratorExp)
                ):
                    gen = node.args[0]
                    lc = ast.ListComp(
                        elt=self.visit(gen.elt),
                        generators=[
                            ast.comprehension(
                                target=g.target,
                                iter=self.visit(g.iter),
                                ifs=[self.visit(x) for x in g.ifs],
                                is_async=g.is_async,
                            )
                            for g in gen.generators
                        ],
                    )
                    return ast.copy_location(lc, node)
                if (
                    isinstance(node.func, ast.Attribute)
                    and node.func.attr == "get"
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == self._p
                    and node.args
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)
                ):
                    k = node.args[0].value
                    def_e = node.args[1] if len(node.args) == 2 else ast.Constant(0)
                    ann_s = ast.unparse(self._fa.get(k, ast.Name("str", ast.Load()))).replace(
                        "List[", "list["
                    ).replace("Tuple[", "tuple[").replace("Dict[", "dict[")
                    if k in self._nc or ann_s.startswith("dict["):
                        return ast.copy_location(
                            ast.Attribute(
                                ast.Call(
                                    ast.Attribute(
                                        ast.Name(self._p, ast.Load()), "get_obj", ast.Load()
                                    ),
                                    [ast.Constant(k)],
                                    [],
                                ),
                                "arr_val",
                                ast.Load(),
                            ),
                            node,
                        )
                    if ann_s == "list[str]":
                        return ast.copy_location(
                            ast.IfExp(
                                test=ast.Call(
                                    ast.Attribute(
                                        ast.Name(self._p, ast.Load()), "has_key", ast.Load()
                                    ),
                                    [ast.Constant(k)],
                                    [],
                                ),
                                body=ast.ListComp(
                                    elt=ast.Call(
                                        ast.Attribute(
                                            ast.Name("_ji", ast.Load()), "as_str", ast.Load()
                                        ),
                                        [],
                                        [],
                                    ),
                                    generators=[
                                        ast.comprehension(
                                            target=ast.Name("_ji", ast.Store()),
                                            iter=ast.Attribute(
                                                ast.Call(
                                                    ast.Attribute(
                                                        ast.Name(self._p, ast.Load()),
                                                        "get_obj",
                                                        ast.Load(),
                                                    ),
                                                    [ast.Constant(k)],
                                                    [],
                                                ),
                                                "arr_val",
                                                ast.Load(),
                                            ),
                                            ifs=[],
                                            is_async=0,
                                        )
                                    ],
                                ),
                                orelse=def_e,
                            ),
                            node,
                        )
                    if ann_s == "tuple[int, int, int]":
                        return ast.copy_location(
                            ast.IfExp(
                                test=ast.Call(
                                    ast.Attribute(
                                        ast.Name(self._p, ast.Load()), "has_key", ast.Load()
                                    ),
                                    [ast.Constant(k)],
                                    [],
                                ),
                                body=ast.ListComp(
                                    elt=ast.Call(
                                        ast.Attribute(
                                            ast.Name("_ji", ast.Load()), "as_int", ast.Load()
                                        ),
                                        [],
                                        [],
                                    ),
                                    generators=[
                                        ast.comprehension(
                                            target=ast.Name("_ji", ast.Store()),
                                            iter=ast.Attribute(
                                                ast.Call(
                                                    ast.Attribute(
                                                        ast.Name(self._p, ast.Load()),
                                                        "get_obj",
                                                        ast.Load(),
                                                    ),
                                                    [ast.Constant(k)],
                                                    [],
                                                ),
                                                "arr_val",
                                                ast.Load(),
                                            ),
                                            ifs=[],
                                            is_async=0,
                                        )
                                    ],
                                ),
                                orelse=def_e,
                            ),
                            node,
                        )
                    if ann_s == "str":
                        return ast.copy_location(
                            ast.Call(
                                ast.Attribute(ast.Name(self._p, ast.Load()), "get_str", ast.Load()),
                                [ast.Constant(k), def_e],
                                [],
                            ),
                            node,
                        )
                    if ann_s == "bool":
                        return ast.copy_location(
                            ast.Call(
                                ast.Attribute(
                                    ast.Name(self._p, ast.Load()), "get_bool", ast.Load()
                                ),
                                [ast.Constant(k), def_e],
                                [],
                            ),
                            node,
                        )
                    if ann_s == "float":
                        return ast.copy_location(
                            ast.Call(
                                ast.Attribute(
                                    ast.Name(self._p, ast.Load()), "get_float", ast.Load()
                                ),
                                [ast.Constant(k), def_e],
                                [],
                            ),
                            node,
                        )
                    return ast.copy_location(
                        ast.Call(
                            ast.Attribute(ast.Name(self._p, ast.Load()), "get_int", ast.Load()),
                            [ast.Constant(k), def_e],
                            [],
                        ),
                        node,
                    )
                return self.generic_visit(node)

        _FromRw(p_nm, f_anns, nested_calls).visit(from_fn)
        ast.fix_missing_locations(from_fn)
        rewritten_classes.add(cname)

    if not rewritten_classes:
        return

    # Rewrite companion module-level JSON load/save/delete override functions.
    for fn in tree.body:
        if not isinstance(fn, ast.FunctionDef):
            continue
        has_json_load = any(
            isinstance(n, ast.Call)
            and (
                (isinstance(n.func, ast.Name) and n.func.id == "mod_json__load")
                or (
                    isinstance(n.func, ast.Attribute)
                    and isinstance(n.func.value, ast.Name)
                    and n.func.value.id in ("json", "mod_json")
                    and n.func.attr == "load"
                )
            )
            for n in ast.walk(fn)
        )
        has_json_dump = any(
            isinstance(n, ast.Call)
            and (
                (
                    isinstance(n.func, ast.Name)
                    and n.func.id in ("__pyfasmc_json_dump", "mod_json__dump")
                )
                or (
                    isinstance(n.func, ast.Attribute)
                    and isinstance(n.func.value, ast.Name)
                    and n.func.value.id in ("json", "mod_json")
                    and n.func.attr == "dump"
                )
            )
            for n in ast.walk(fn)
        )
        if not has_json_load and not has_json_dump:
            continue
        uses_from_dict = any(
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Attribute)
            and n.func.attr == "from_dict"
            and isinstance(n.func.value, ast.Name)
            and n.func.value.id in rewritten_classes
            for n in ast.walk(fn)
        )
        uses_to_dict = any(
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Attribute)
            and n.func.attr == "to_dict"
            for n in ast.walk(fn)
        )
        if uses_from_dict and not has_json_dump:
            # Replace `isinstance(raw, dict)` with `raw.kind == "object"`.
            class _LoadOvRw(ast.NodeTransformer):
                def visit_Call(self, node: ast.Call) -> ast.AST:
                    if (
                        isinstance(node.func, ast.Name)
                        and node.func.id == "isinstance"
                        and len(node.args) == 2
                        and isinstance(node.args[1], ast.Name)
                        and node.args[1].id == "dict"
                    ):
                        return ast.copy_location(
                            ast.Compare(
                                left=ast.Attribute(node.args[0], "kind", ast.Load()),
                                ops=[ast.Eq()],
                                comparators=[ast.Constant("object")],
                            ),
                            node,
                        )
                    return self.generic_visit(node)

            _LoadOvRw().visit(fn)
            ast.fix_missing_locations(fn)
        elif has_json_load and has_json_dump and (
            uses_to_dict
            or any(isinstance(n, ast.Delete) for n in ast.walk(fn))
        ):
            # Rewrite `save_*` / `delete_*` override helpers via `dict[str, str]`.
            if uses_to_dict and len(fn.args.args) == 1:
                param_nm = fn.args.args[0].arg
                file_sym = next(
                    (
                        n.args[0]
                        for n in ast.walk(fn)
                        if isinstance(n, ast.Call)
                        and (
                            (isinstance(n.func, ast.Attribute) and n.func.attr == "exists")
                            or (
                                isinstance(n.func, ast.Name)
                                and n.func.id == "mod_os__path__exists"
                            )
                        )
                        and n.args
                    ),
                    None,
                )
                if file_sym is not None:
                    fs_s = ast.unparse(file_sym)
                    new_src = (
                        f"def _tmp():\n"
                        f"    try:\n"
                        f"        _d: dict[str, str] = {{}}\n"
                        f"        if mod_os__path__exists({fs_s}):\n"
                        f"            with open({fs_s}, 'r', encoding='utf-8') as _f:\n"
                        f"                _ld = mod_json__load(_f)\n"
                        f"            if _ld.kind == 'object':\n"
                        f"                for _k, _v in _ld.items():\n"
                        f"                    _d[_k] = mod_json__dumps_value(_v)\n"
                        f"        _d[str({param_nm}.number)] = {param_nm}.to_dict()\n"
                        f"        with open({fs_s}, 'w', encoding='utf-8') as _f2:\n"
                        f"            _f2.write('{{' + ','.join("
                        f"[mod_json__dumps_str(_k) + ':' + _v for _k, _v in _d.items()]) + '}}')\n"
                        f"        return True\n"
                        f"    except Exception:\n"
                        f"        return False\n"
                    )
                    parsed_fn = ast.parse(new_src).body[0]
                    assert isinstance(parsed_fn, ast.FunctionDef)
                    fn.body = parsed_fn.body
                    ast.fix_missing_locations(fn)
            elif any(isinstance(n, ast.Delete) for n in ast.walk(fn)) and len(fn.args.args) == 1:
                param_nm = fn.args.args[0].arg
                file_sym = next(
                    (
                        n.args[0]
                        for n in ast.walk(fn)
                        if isinstance(n, ast.Call)
                        and (
                            (isinstance(n.func, ast.Attribute) and n.func.attr == "exists")
                            or (
                                isinstance(n.func, ast.Name)
                                and n.func.id == "mod_os__path__exists"
                            )
                        )
                        and n.args
                    ),
                    None,
                )
                if file_sym is not None:
                    fs_s = ast.unparse(file_sym)
                    new_src = (
                        f"def _tmp():\n"
                        f"    try:\n"
                        f"        if not mod_os__path__exists({fs_s}):\n"
                        f"            return\n"
                        f"        with open({fs_s}, 'r', encoding='utf-8') as _f:\n"
                        f"            _ld = mod_json__load(_f)\n"
                        f"        if _ld.kind == 'object' and _ld.has_key(str({param_nm})):\n"
                        f"            _d: dict[str, str] = {{}}\n"
                        f"            for _k, _v in _ld.items():\n"
                        f"                if _k != str({param_nm}):\n"
                        f"                    _d[_k] = mod_json__dumps_value(_v)\n"
                        f"            with open({fs_s}, 'w', encoding='utf-8') as _f2:\n"
                        f"                _f2.write('{{' + ','.join("
                        f"[mod_json__dumps_str(_k) + ':' + _v for _k, _v in _d.items()]) + '}}')\n"
                        f"    except Exception:\n"
                        f"        pass\n"
                    )
                    parsed_fn = ast.parse(new_src).body[0]
                    assert isinstance(parsed_fn, ast.FunctionDef)
                    fn.body = parsed_fn.body
                    ast.fix_missing_locations(fn)


def _rewrite_dict_record_params(tree: ast.Module) -> list[ast.ClassDef]:
    """Rewrite params `p: Dict[K, dict]` whose callers pass fixed-schema const-str dicts."""
    created: list[ast.ClassDef] = []
    for owner in ast.walk(tree):
        if not isinstance(owner, (ast.Module, ast.FunctionDef, ast.ClassDef)):
            continue
        for fn in owner.body:
            if not isinstance(fn, ast.FunctionDef):
                continue
            for p_idx, arg in enumerate(fn.args.args):
                if (
                    arg.annotation is None
                    or not (
                        isinstance(arg.annotation, ast.Subscript)
                        and isinstance(arg.annotation.value, ast.Name)
                        and arg.annotation.value.id in ("dict", "Dict")
                        and isinstance(arg.annotation.slice, ast.Tuple)
                        and len(arg.annotation.slice.elts) == 2
                        and _is_bare_dict_name(arg.annotation.slice.elts[1])
                    )
                ):
                    continue
                # Find all calls to `fn.name` inside `owner`.
                call_dicts: list[ast.Dict] = []
                ok_calls = True
                for nd in ast.walk(owner):
                    if not (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Name)
                        and nd.func.id == fn.name
                    ):
                        continue
                    a_expr: ast.expr | None = None
                    if p_idx < len(nd.args):
                        a_expr = nd.args[p_idx]
                    else:
                        for kw in nd.keywords:
                            if kw.arg == arg.arg:
                                a_expr = kw.value
                                break
                    if a_expr is None or not isinstance(a_expr, ast.Dict) or not a_expr.values:
                        ok_calls = False
                        break
                    call_dicts.append(a_expr)
                if not ok_calls or not call_dicts:
                    continue
                all_inner: list[tuple[list[str], list[ast.expr]]] = []
                for cd in call_dicts:
                    for dv in cd.values:
                        pd = _is_const_str_dict(dv)
                        if pd is None or not all(k.isidentifier() for k in pd[0]):
                            ok_calls = False
                            break
                        all_inner.append(pd)
                    if not ok_calls:
                        break
                if not ok_calls or not all_inner:
                    continue
                keys0: list[str] = []
                for ks, _vs in all_inner:
                    for k in ks:
                        if k not in keys0:
                            keys0.append(k)
                # Infer field types from call values + `cfg.get(k, default)` defaults in `fn`.
                get_defaults: dict[str, ast.expr] = {}
                iter_vars: set[str] = set()
                for nd in ast.walk(fn):
                    if (
                        isinstance(nd, ast.For)
                        and isinstance(nd.iter, ast.Call)
                        and isinstance(nd.iter.func, ast.Attribute)
                        and nd.iter.func.attr == "items"
                        and isinstance(nd.iter.func.value, ast.Name)
                        and nd.iter.func.value.id == arg.arg
                        and isinstance(nd.target, ast.Tuple)
                        and len(nd.target.elts) == 2
                        and isinstance(nd.target.elts[1], ast.Name)
                    ):
                        iter_vars.add(nd.target.elts[1].id)
                if not iter_vars:
                    continue
                for nd in ast.walk(fn):
                    if (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Attribute)
                        and nd.func.attr == "get"
                        and isinstance(nd.func.value, ast.Name)
                        and nd.func.value.id in iter_vars
                        and nd.args
                        and isinstance(nd.args[0], ast.Constant)
                        and isinstance(nd.args[0].value, str)
                    ):
                        if len(nd.args) == 2:
                            get_defaults[nd.args[0].value] = nd.args[1]
                        else:
                            get_defaults.setdefault(nd.args[0].value, ast.Constant(None))

                parsed_maps = [dict(zip(ks, vs, strict=True)) for ks, vs in all_inner]
                ftys: list[tuple[str, ast.expr]] = []
                defaults_by_k: dict[str, ast.expr] = {}
                ok_f = True
                for k in keys0:
                    base_ann: ast.expr | None = None
                    base_sig: str | None = None
                    for pm in parsed_maps:
                        if k not in pm:
                            continue
                        ann_v = _infer_simple_ann(pm[k], {}, {})
                        if ann_v is None:
                            ok_f = False
                            break
                        sg = ast.unparse(ann_v)
                        if base_ann is None:
                            base_ann = ann_v
                            base_sig = sg
                        elif base_sig != sg:
                            ok_f = False
                            break
                    if not ok_f or base_ann is None:
                        ok_f = False
                        break
                    present_all = all(k in pm for pm in parsed_maps)
                    def_e = get_defaults.get(k)
                    if not present_all:
                        if def_e is None or (
                            isinstance(def_e, ast.Constant) and def_e.value is None
                        ):
                            base_ann = ast.BinOp(base_ann, ast.BitOr(), ast.Constant(None))
                            defaults_by_k[k] = ast.Constant(None)
                        else:
                            defaults_by_k[k] = copy.deepcopy(def_e)
                    ftys.append((k, base_ann))
                if not ok_f or not ftys:
                    continue
                rname = f"_CompatRec_{fn.name}_{arg.arg}"
                created.append(_make_record_cls(rname, ftys))
                for cd in call_dicts:
                    new_vs: list[ast.expr] = []
                    for dv in cd.values:
                        pd = _is_const_str_dict(dv)
                        assert pd is not None
                        pm = dict(zip(pd[0], pd[1], strict=True))
                        row_vs = [
                            pm[k] if k in pm else copy.deepcopy(defaults_by_k[k])
                            for k in keys0
                        ]
                        new_vs.append(_make_record_call(rname, row_vs))
                    cd.values = new_vs
                assert isinstance(arg.annotation, ast.Subscript)
                assert isinstance(arg.annotation.slice, ast.Tuple)
                arg.annotation.slice.elts[1] = ast.Name(rname, ast.Load())
                k_set = set(keys0)

                class _ParamRecRw(ast.NodeTransformer):
                    def __init__(self, ivs: set[str], ks: set[str]) -> None:
                        self._ivs = ivs
                        self._ks = ks

                    def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
                        node = self.generic_visit(node)  # type: ignore[assignment]
                        if (
                            isinstance(node.value, ast.Name)
                            and node.value.id in self._ivs
                            and isinstance(node.slice, ast.Constant)
                            and isinstance(node.slice.value, str)
                            and node.slice.value in self._ks
                        ):
                            return ast.copy_location(
                                ast.Attribute(node.value, node.slice.value, node.ctx), node
                            )
                        return node

                    def visit_Call(self, node: ast.Call) -> ast.AST:
                        node = self.generic_visit(node)  # type: ignore[assignment]
                        if (
                            isinstance(node.func, ast.Attribute)
                            and node.func.attr == "get"
                            and isinstance(node.func.value, ast.Name)
                            and node.func.value.id in self._ivs
                            and node.args
                            and isinstance(node.args[0], ast.Constant)
                            and isinstance(node.args[0].value, str)
                            and node.args[0].value in self._ks
                        ):
                            return ast.copy_location(
                                ast.Attribute(
                                    node.func.value, node.args[0].value, ast.Load()
                                ),
                                node,
                            )
                        return node

                _ParamRecRw(iter_vars, k_set).visit(fn)
    return created


def _rewrite_soa_list_dicts(tree: ast.Module) -> None:
    """Split local `d[k] = [v0, v1, ...]` dicts of mixed-type fixed lists into parallel dicts."""
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        empty_decls: dict[str, ast.Assign | ast.AnnAssign] = {}
        for st in ast.walk(fn):
            if (
                isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Name)
                and isinstance(st.value, ast.Dict)
                and not st.value.keys
            ):
                empty_decls[st.targets[0].id] = st
            elif (
                isinstance(st, ast.AnnAssign)
                and isinstance(st.target, ast.Name)
                and isinstance(st.value, ast.Dict)
                and not st.value.keys
            ):
                empty_decls[st.target.id] = st
        for d_nm in list(empty_decls):
            val_assigns: list[ast.Assign] = []
            arities: set[int] = set()
            ok = True
            for nd in ast.walk(fn):
                if (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Subscript)
                    and isinstance(nd.targets[0].value, ast.Name)
                    and nd.targets[0].value.id == d_nm
                ):
                    if isinstance(nd.value, ast.List) and len(nd.value.elts) >= 2:
                        arities.add(len(nd.value.elts))
                        val_assigns.append(nd)
                    else:
                        ok = False
                        break
            if not ok or len(arities) != 1 or not val_assigns:
                continue
            arity = next(iter(arities))
            # Check that all value assignments are heterogeneous (at least 2 literal kinds).
            # Check subscripts `d[k][i]` always use constant int index `0 <= i < arity`.
            parents: dict[ast.AST, ast.AST] = {}
            for p in ast.walk(fn):
                for ch in ast.iter_child_nodes(p):
                    parents[ch] = p
            has_nested_sub = False
            for nd in ast.walk(fn):
                if (
                    isinstance(nd, ast.Subscript)
                    and isinstance(nd.value, ast.Name)
                    and nd.value.id == d_nm
                ):
                    par = parents.get(nd)
                    if isinstance(par, ast.Subscript) and par.value is nd:
                            if not (
                                isinstance(par.slice, ast.Constant)
                                and type(par.slice.value) is int
                                and 0 <= par.slice.value < arity
                            ):
                                ok = False
                                break
                            has_nested_sub = True
            if not ok or not has_nested_sub:
                continue

            # Replace `d = {}` with `d_0 = {}; d_1 = {}; ...`
            def _rw_soa_stmts(
                stmts: list[ast.stmt],
                dn: str = d_nm,
                ar: int = arity,
                ed: dict[str, ast.Assign | ast.AnnAssign] = empty_decls,
            ) -> list[ast.stmt]:
                out_s: list[ast.stmt] = []
                for s in stmts:
                    if s is ed[dn]:
                        for idx_a in range(ar):
                            ini = ast.Assign(
                                targets=[ast.Name(f"_{dn}_{idx_a}", ast.Store())],
                                value=ast.Dict(keys=[], values=[]),
                            )
                            ast.copy_location(ini, s)
                            ast.fix_missing_locations(ini)
                            out_s.append(ini)
                        continue
                    if (
                        isinstance(s, ast.Assign)
                        and len(s.targets) == 1
                        and isinstance(s.targets[0], ast.Subscript)
                        and isinstance(s.targets[0].value, ast.Name)
                        and s.targets[0].value.id == dn
                        and isinstance(s.value, ast.List)
                        and len(s.value.elts) == ar
                    ):
                        key_e = s.targets[0].slice
                        for idx_a, elt_e in enumerate(s.value.elts):
                            sub_a = ast.Assign(
                                targets=[
                                    ast.Subscript(
                                        value=ast.Name(f"_{dn}_{idx_a}", ast.Load()),
                                        slice=copy.deepcopy(key_e),
                                        ctx=ast.Store(),
                                    )
                                ],
                                value=elt_e,
                            )
                            ast.copy_location(sub_a, s)
                            ast.fix_missing_locations(sub_a)
                            out_s.append(sub_a)
                        continue
                    if (
                        isinstance(s, ast.For)
                        and isinstance(s.iter, ast.Call)
                        and isinstance(s.iter.func, ast.Attribute)
                        and s.iter.func.attr == "items"
                        and isinstance(s.iter.func.value, ast.Name)
                        and s.iter.func.value.id == dn
                        and isinstance(s.target, ast.Tuple)
                        and len(s.target.elts) == 2
                        and isinstance(s.target.elts[1], ast.Name)
                    ):
                        k_tgt = s.target.elts[0]
                        info_nm = s.target.elts[1].id
                        s.target = k_tgt
                        s.iter = ast.Name(f"_{dn}_0", ast.Load())

                        class _InfoRw(ast.NodeTransformer):
                            def __init__(self, inm: str, kt: ast.expr, base: str) -> None:
                                self._inm = inm
                                self._kt = kt
                                self._base = base

                            def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
                                node = self.generic_visit(node)  # type: ignore[assignment]
                                if (
                                    isinstance(node.value, ast.Name)
                                    and node.value.id == self._inm
                                    and isinstance(node.slice, ast.Constant)
                                    and type(node.slice.value) is int
                                ):
                                    rep = ast.Subscript(
                                        value=ast.Name(
                                            f"_{self._base}_{node.slice.value}", ast.Load()
                                        ),
                                        slice=copy.deepcopy(self._kt),
                                        ctx=node.ctx,
                                    )
                                    return ast.copy_location(rep, node)
                                return node

                        irw = _InfoRw(info_nm, copy.deepcopy(k_tgt), dn)
                        s.body = [irw.visit(bs) for bs in s.body if isinstance(bs, ast.stmt)]
                        ast.fix_missing_locations(s)
                        out_s.append(s)
                        continue
                    if isinstance(s, (ast.If, ast.While, ast.For, ast.With)):
                        s.body = _rw_soa_stmts(s.body)
                        if isinstance(s, (ast.If, ast.While, ast.For)):
                            s.orelse = _rw_soa_stmts(s.orelse)
                    out_s.append(s)
                return out_s

            fn.body = _rw_soa_stmts(fn.body)

            class _SoaExprRw(ast.NodeTransformer):
                def __init__(self, dn: str) -> None:
                    self._dn = dn

                def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
                    if (
                        isinstance(node.value, ast.Subscript)
                        and isinstance(node.value.value, ast.Name)
                        and node.value.value.id == self._dn
                        and isinstance(node.slice, ast.Constant)
                        and type(node.slice.value) is int
                    ):
                        k_inner = self.visit(node.value.slice)
                        rep = ast.Subscript(
                            value=ast.Name(f"_{self._dn}_{node.slice.value}", ast.Load()),
                            slice=k_inner,
                            ctx=node.ctx,
                        )
                        return ast.copy_location(rep, node)
                    return self.generic_visit(node)

                def visit_Name(self, node: ast.Name) -> ast.AST:
                    if node.id == self._dn and isinstance(node.ctx, ast.Load):
                        return ast.copy_location(ast.Name(f"_{self._dn}_0", ast.Load()), node)
                    return node

            _SoaExprRw(d_nm).visit(fn)


def rewrite_fixed_schema_dicts(tree: ast.Module) -> None:
    """Convert fixed-schema bare `dict` lists and class fields to typed `@dataclass` records."""
    created: list[ast.ClassDef] = []
    created.extend(_rewrite_module_list_of_dicts(tree))
    created.extend(_rewrite_module_dict_of_dicts(tree))
    created.extend(_rewrite_module_const_dict_group(tree))
    created.extend(_rewrite_json_save_dict_schema(tree))
    created.extend(_rewrite_search_state_dict(tree))
    created.extend(_rewrite_fn_return_dict_records(tree))
    created.extend(_rewrite_class_dict_fields(tree))
    created.extend(_rewrite_class_const_dict_attrs(tree))
    created.extend(_rewrite_dict_record_params(tree))
    _rewrite_soa_list_dicts(tree)
    _rewrite_local_json_dump_dicts(tree)
    _rewrite_json_dataclass_serde(tree)
    if not created:
        return
    _ensure_dataclass_import(tree)
    insert_at = 0
    while insert_at < len(tree.body):
        cur_st = tree.body[insert_at]
        if isinstance(cur_st, (ast.Import, ast.ImportFrom)) or (
            isinstance(cur_st, ast.Expr) and isinstance(cur_st.value, ast.Constant)
        ):
            insert_at += 1
        else:
            break
    tree.body[insert_at:insert_at] = created
