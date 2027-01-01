"""Opt-in `--compat` lowering of single-slot callback classes and closures to vtable functors."""

from __future__ import annotations

import ast
import copy


def _unwrap_opt_callable(ann: ast.expr | None) -> tuple[list[ast.expr], ast.expr] | None:
    inner = ann
    is_opt = False
    if isinstance(ann, ast.BinOp) and isinstance(ann.op, ast.BitOr):
        if isinstance(ann.right, ast.Constant) and ann.right.value is None:
            inner = ann.left
            is_opt = True
        elif isinstance(ann.left, ast.Constant) and ann.left.value is None:
            inner = ann.right
            is_opt = True
    elif (
        isinstance(ann, ast.Subscript)
        and isinstance(ann.value, ast.Name)
        and (ann.value.id == "Optional" or ann.value.id.endswith("__Optional"))
    ):
        inner = ann.slice
        is_opt = True
    if not is_opt or not isinstance(inner, ast.Subscript):
        return None
    head_ok = isinstance(inner.value, ast.Name) and (
        inner.value.id == "Callable" or inner.value.id.endswith("__Callable")
    )
    if not head_ok or not isinstance(inner.slice, ast.Tuple) or len(inner.slice.elts) != 2:
        return None
    arg_list, ret_ann = inner.slice.elts
    if not isinstance(arg_list, ast.List):
        return None
    return list(arg_list.elts), ret_ann


def _is_optional_ann(ann: ast.expr) -> bool:
    if isinstance(ann, ast.BinOp) and isinstance(ann.op, ast.BitOr):
        return (isinstance(ann.right, ast.Constant) and ann.right.value is None) or (
            isinstance(ann.left, ast.Constant) and ann.left.value is None
        )
    return (
        isinstance(ann, ast.Subscript)
        and isinstance(ann.value, ast.Name)
        and (ann.value.id == "Optional" or ann.value.id.endswith("__Optional"))
    )


def _match_empty_slot_chain(
    init_fn: ast.FunctionDef,
    t_self: str,
    cb_params: set[str],
) -> tuple[ast.If, str, list[ast.If]] | None:
    """Match `if p1 is not None: self.s = p1 [elif ...]* else: def _e(): ...; self.s = _e`."""
    for st in init_fn.body:
        if not isinstance(st, ast.If):
            continue
        cur: ast.If | None = st
        slot_name = ""
        chain: list[ast.If] = []
        ok = True
        else_body: list[ast.stmt] = []
        while cur is not None:
            if not (
                isinstance(cur.test, ast.Compare)
                and len(cur.test.ops) == 1
                and isinstance(cur.test.ops[0], ast.IsNot)
                and isinstance(cur.test.left, ast.Name)
                and cur.test.left.id in cb_params
                and len(cur.test.comparators) == 1
                and isinstance(cur.test.comparators[0], ast.Constant)
                and cur.test.comparators[0].value is None
                and len(cur.body) == 1
                and isinstance(cur.body[0], ast.Assign)
                and len(cur.body[0].targets) == 1
                and isinstance(cur.body[0].targets[0], ast.Attribute)
                and isinstance(cur.body[0].targets[0].value, ast.Name)
                and cur.body[0].targets[0].value.id == t_self
                and isinstance(cur.body[0].value, ast.Name)
                and cur.body[0].value.id == cur.test.left.id
            ):
                ok = False
                break
            attr = cur.body[0].targets[0].attr
            if not slot_name:
                slot_name = attr
            elif slot_name != attr:
                ok = False
                break
            chain.append(cur)
            if len(cur.orelse) == 1 and isinstance(cur.orelse[0], ast.If):
                cur = cur.orelse[0]
            else:
                else_body = cur.orelse
                cur = None
        if not ok or not slot_name or len(else_body) != 2:
            continue
        fb_def, fb_asg = else_body
        if not (
            isinstance(fb_def, ast.FunctionDef)
            and len(fb_def.body) == 1
            and isinstance(fb_def.body[0], ast.Return)
            and (
                fb_def.body[0].value is None
                or (
                    isinstance(fb_def.body[0].value, ast.Constant)
                    and fb_def.body[0].value.value is None
                )
            )
            and isinstance(fb_asg, ast.Assign)
            and len(fb_asg.targets) == 1
            and isinstance(fb_asg.targets[0], ast.Attribute)
            and isinstance(fb_asg.targets[0].value, ast.Name)
            and fb_asg.targets[0].value.id == t_self
            and fb_asg.targets[0].attr == slot_name
            and isinstance(fb_asg.value, ast.Name)
            and fb_asg.value.id == fb_def.name
        ):
            continue
        return st, slot_name, chain
    return None


def _collect_scope_locals(fn: ast.FunctionDef) -> set[str]:
    names: set[str] = {a.arg for a in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs)}
    if fn.args.vararg is not None:
        names.add(fn.args.vararg.arg)
    if fn.args.kwarg is not None:
        names.add(fn.args.kwarg.arg)

    def _walk(stmts: list[ast.stmt]) -> None:
        for st in stmts:
            if isinstance(st, ast.FunctionDef):
                names.add(st.name)
                continue
            if isinstance(st, ast.ClassDef):
                names.add(st.name)
                continue
            if isinstance(st, ast.Assign):
                for t in st.targets:
                    for sub in ast.walk(t):
                        if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                            names.add(sub.id)
            elif isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name):
                names.add(st.target.id)
            elif isinstance(st, ast.For):
                for sub in ast.walk(st.target):
                    if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                        names.add(sub.id)
                _walk(st.body)
                _walk(st.orelse)
            elif isinstance(st, (ast.If, ast.While)):
                _walk(st.body)
                _walk(st.orelse)
            elif isinstance(st, ast.Try):
                _walk(st.body)
                for h in st.handlers:
                    if h.name is not None:
                        names.add(h.name)
                    _walk(h.body)
                _walk(st.orelse)
                _walk(st.finalbody)
            elif isinstance(st, ast.With):
                for it in st.items:
                    if it.optional_vars is not None:
                        for sub in ast.walk(it.optional_vars):
                            if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                                names.add(sub.id)
                _walk(st.body)

    _walk(fn.body)
    return names


def _collect_free_loads(node: ast.AST, bound: set[str]) -> set[str]:
    loads: set[str] = set()

    def _visit(cur: ast.AST, cur_bound: set[str]) -> None:
        if isinstance(cur, ast.Name):
            if isinstance(cur.ctx, ast.Load) and cur.id not in cur_bound:
                loads.add(cur.id)
            return
        if isinstance(cur, ast.Lambda):
            lb = cur_bound | {
                a.arg for a in (*cur.args.posonlyargs, *cur.args.args, *cur.args.kwonlyargs)
            }
            _visit(cur.body, lb)
            return
        if isinstance(cur, ast.FunctionDef):
            fb = cur_bound | _collect_scope_locals(cur)
            for st in cur.body:
                _visit(st, fb)
            return
        if isinstance(cur, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            cb = set(cur_bound)
            for gen in cur.generators:
                _visit(gen.iter, cb)
                for sub in ast.walk(gen.target):
                    if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                        cb.add(sub.id)
                for cond in gen.ifs:
                    _visit(cond, cb)
            if isinstance(cur, ast.DictComp):
                _visit(cur.key, cb)
                _visit(cur.value, cb)
            else:
                _visit(cur.elt, cb)
            return
        for child in ast.iter_child_nodes(cur):
            _visit(child, cur_bound)

    _visit(node, bound)
    return loads


def _infer_local_ann(
    fn: ast.FunctionDef,
    var_name: str,
    known_classes: set[str],
    param_tys: list[ast.expr],
    fn_returns: dict[str, ast.expr],
    method_owners: dict[str, set[str]],
    method_returns: dict[tuple[str, str], ast.expr],
    cache_inferred: dict[str, ast.expr],
) -> ast.expr:
    if var_name in cache_inferred:
        return copy.deepcopy(cache_inferred[var_name])
    for pa in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs):
        if pa.arg == var_name and pa.annotation is not None:
            return copy.deepcopy(pa.annotation)

    found: ast.expr | None = None
    dict_tuple_key = False

    def _scan(stmts: list[ast.stmt]) -> None:
        nonlocal found, dict_tuple_key
        for st in stmts:
            if isinstance(st, (ast.FunctionDef, ast.ClassDef)):
                continue
            if (
                isinstance(st, ast.AnnAssign)
                and isinstance(st.target, ast.Name)
                and st.target.id == var_name
                and found is None
            ):
                found = copy.deepcopy(st.annotation)
            elif isinstance(st, ast.Assign) and len(st.targets) == 1:
                tgt = st.targets[0]
                if (
                    isinstance(tgt, ast.Name)
                    and tgt.id == var_name
                    and found is None
                    and isinstance(st.value, ast.Call)
                ):
                    if isinstance(st.value.func, ast.Name):
                        if st.value.func.id in known_classes:
                            found = ast.Name(id=st.value.func.id, ctx=ast.Load())
                        elif st.value.func.id in fn_returns:
                            found = copy.deepcopy(fn_returns[st.value.func.id])
                    elif (
                        isinstance(st.value.func, ast.Attribute)
                        and isinstance(st.value.func.value, ast.Name)
                    ):
                        mod_key = f"mod_{st.value.func.value.id}__{st.value.func.attr}"
                        if mod_key in fn_returns:
                            found = copy.deepcopy(fn_returns[mod_key])
                        else:
                            sfx = f"__{st.value.func.attr}"
                            hits = [k for k in fn_returns if k.endswith(sfx)]
                            if len(hits) == 1:
                                found = copy.deepcopy(fn_returns[hits[0]])
                elif (
                    isinstance(tgt, ast.Subscript)
                    and isinstance(tgt.value, ast.Name)
                    and tgt.value.id == var_name
                    and isinstance(tgt.slice, ast.Tuple)
                    and len(tgt.slice.elts) == 2
                ):
                    dict_tuple_key = True
            for attr in ("body", "orelse", "finalbody"):
                sub = getattr(st, attr, None)
                if isinstance(sub, list):
                    _scan(sub)
            if isinstance(st, ast.Try):
                for h in st.handlers:
                    _scan(h.body)

    _scan(fn.body)
    if found is not None:
        cache_inferred[var_name] = copy.deepcopy(found)
        return found
    if dict_tuple_key and len(param_tys) >= 2:
        res_d = ast.Subscript(
            value=ast.Name(id="dict", ctx=ast.Load()),
            slice=ast.Tuple(
                elts=[
                    ast.Subscript(
                        value=ast.Name(id="tuple", ctx=ast.Load()),
                        slice=ast.Tuple(
                            elts=[copy.deepcopy(param_tys[0]), copy.deepcopy(param_tys[1])],
                            ctx=ast.Load(),
                        ),
                        ctx=ast.Load(),
                    ),
                    ast.Name(id="Any", ctx=ast.Load()),
                ],
                ctx=ast.Load(),
            ),
            ctx=ast.Load(),
        )
        cache_inferred[var_name] = copy.deepcopy(res_d)
        return res_d

    # Infer class from unique method owner across `user_classes` for `var_name.<meth>(...)`.
    for nd in ast.walk(fn):
        if (
            isinstance(nd, ast.Call)
            and isinstance(nd.func, ast.Attribute)
            and isinstance(nd.func.value, ast.Name)
            and nd.func.value.id == var_name
            and not nd.func.attr.startswith("__")
        ):
            owners = method_owners.get(nd.func.attr)
            if owners is not None and len(owners) == 1:
                owner_nm = next(iter(owners))
                res_o = ast.Name(id=owner_nm, ctx=ast.Load())
                cache_inferred[var_name] = copy.deepcopy(res_o)
                return res_o

    # Infer type from `IfExp` sibling call: `other.meth(...) if cond else var_name`.
    for nd in ast.walk(fn):
        if not isinstance(nd, ast.IfExp):
            continue
        other: ast.expr | None = None
        if isinstance(nd.orelse, ast.Name) and nd.orelse.id == var_name:
            other = nd.body
        elif isinstance(nd.body, ast.Name) and nd.body.id == var_name:
            other = nd.orelse
        if (
            isinstance(other, ast.Call)
            and isinstance(other.func, ast.Attribute)
            and isinstance(other.func.value, ast.Name)
            and other.func.value.id != var_name
        ):
            recv = other.func.value.id
            owners = method_owners.get(other.func.attr)
            if owners is not None and len(owners) == 1:
                owner_nm = next(iter(owners))
                ret_m = method_returns.get((owner_nm, other.func.attr))
                if ret_m is not None:
                    res_sib = copy.deepcopy(ret_m)
                    cache_inferred[var_name] = copy.deepcopy(res_sib)
                    return res_sib
            cached_recv = cache_inferred.get(recv)
            if isinstance(cached_recv, ast.Name):
                recv_cls = cached_recv.id
                ret_m2 = method_returns.get((recv_cls, other.func.attr))
                if ret_m2 is not None:
                    res_sib2 = copy.deepcopy(ret_m2)
                    cache_inferred[var_name] = copy.deepcopy(res_sib2)
                    return res_sib2

    return ast.Name(id="Any", ctx=ast.Load())


def _is_matching_nested_def(
    nd: ast.FunctionDef, arity: int, param_tys: list[ast.expr]
) -> bool:
    if len(nd.args.args) != arity or nd.args.vararg is not None or nd.args.kwarg is not None:
        return False
    if nd.args.kwonlyargs or nd.args.posonlyargs:
        return False
    if len(nd.args.defaults) > arity:
        return False
    if nd.args.defaults:
        opt_tail = 0
        for i in range(arity - 1, -1, -1):
            if _is_optional_ann(param_tys[i]):
                opt_tail += 1
            else:
                break
        if len(nd.args.defaults) > opt_tail:
            return False
    return True


def _make_call_args_and_defaults(
    orig_args: list[ast.arg],
    orig_defs: list[ast.expr],
    param_tys: list[ast.expr],
) -> tuple[list[ast.arg], list[ast.expr]]:
    arity = len(param_tys)
    call_params: list[ast.arg] = [ast.arg(arg="self")]
    for i, pty in enumerate(param_tys):
        if i < len(orig_args):
            p_ann = (
                copy.deepcopy(orig_args[i].annotation)
                if orig_args[i].annotation is not None
                else copy.deepcopy(pty)
            )
            call_params.append(ast.arg(arg=orig_args[i].arg, annotation=p_ann))
        else:
            call_params.append(ast.arg(arg=f"_p{i}", annotation=copy.deepcopy(pty)))
    if orig_defs:
        call_defs = [copy.deepcopy(d) for d in orig_defs]
    else:
        call_defs = [
            ast.Constant(value=None)
            for i in range(arity)
            if i == arity - 1 and _is_optional_ann(param_tys[i])
        ]
    return call_params, call_defs


def _rewrite_body_captures(
    stmts: list[ast.stmt],
    fn_name: str,
    cap_fields: dict[str, str],
    late_fields: dict[str, str],
) -> list[ast.stmt]:
    class _RwBody(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            node.args = [self.visit(a) for a in node.args]
            node.keywords = [
                ast.keyword(arg=kw.arg, value=self.visit(kw.value)) for kw in node.keywords
            ]
            if isinstance(node.func, ast.Name) and node.func.id == fn_name:
                node.func = ast.Attribute(
                    value=ast.Name(id="self", ctx=ast.Load()),
                    attr="call",
                    ctx=ast.Load(),
                )
                return node
            if (
                isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id in late_fields
            ):
                fld = late_fields[node.func.value.id]
                self_fld = ast.Attribute(
                    value=ast.Name(id="self", ctx=ast.Load()),
                    attr=fld,
                    ctx=ast.Load(),
                )
                node.func = ast.Attribute(value=self_fld, attr=node.func.attr, ctx=ast.Load())
                guard = ast.IfExp(
                    test=ast.Compare(
                        left=copy.deepcopy(self_fld),
                        ops=[ast.IsNot()],
                        comparators=[ast.Constant(value=None)],
                    ),
                    body=node,
                    orelse=ast.Constant(value=0),
                )
                return ast.copy_location(guard, node)
            node.func = self.visit(node.func)
            return node

        def visit_Name(self, node: ast.Name) -> ast.AST:
            if isinstance(node.ctx, ast.Load) and node.id in cap_fields:
                return ast.copy_location(
                    ast.Attribute(
                        value=ast.Name(id="self", ctx=ast.Load()),
                        attr=cap_fields[node.id],
                        ctx=ast.Load(),
                    ),
                    node,
                )
            return node

    rw = _RwBody()
    return [rw.visit(st) for st in stmts]


def _make_functor_class(
    sub_name: str,
    base_name: str,
    param_tys: list[ast.expr],
    ret_ty: ast.expr,
    orig_args: list[ast.arg],
    orig_defs: list[ast.expr],
    body_stmts: list[ast.stmt],
    cap_specs: list[tuple[str, ast.expr, bool]],
) -> ast.ClassDef:
    """Build `_FnSlot_<n>_C<k>(_FnSlot_<n>)` with fields `(field_name, ann, is_late_opt)`."""
    cls_body: list[ast.stmt] = []
    init_args: list[ast.arg] = [ast.arg(arg="self")]
    init_body: list[ast.stmt] = []
    for fld_nm, f_ann, is_late in cap_specs:
        if is_late:
            opt_ann = ast.BinOp(
                left=copy.deepcopy(f_ann), op=ast.BitOr(), right=ast.Constant(value=None)
            )
            cls_body.append(
                ast.AnnAssign(
                    target=ast.Name(id=fld_nm, ctx=ast.Store()),
                    annotation=opt_ann,
                    value=None,
                    simple=1,
                )
            )
            init_body.append(
                ast.Assign(
                    targets=[
                        ast.Attribute(
                            value=ast.Name(id="self", ctx=ast.Load()),
                            attr=fld_nm,
                            ctx=ast.Store(),
                        )
                    ],
                    value=ast.Constant(value=None),
                )
            )
        else:
            cls_body.append(
                ast.AnnAssign(
                    target=ast.Name(id=fld_nm, ctx=ast.Store()),
                    annotation=copy.deepcopy(f_ann),
                    value=None,
                    simple=1,
                )
            )
            init_args.append(ast.arg(arg=fld_nm, annotation=copy.deepcopy(f_ann)))
            init_body.append(
                ast.Assign(
                    targets=[
                        ast.Attribute(
                            value=ast.Name(id="self", ctx=ast.Load()),
                            attr=fld_nm,
                            ctx=ast.Store(),
                        )
                    ],
                    value=ast.Name(id=fld_nm, ctx=ast.Load()),
                )
            )
    if not init_body:
        init_body.append(ast.Pass())
    cls_body.append(
        ast.FunctionDef(
            name="__init__",
            args=ast.arguments(
                posonlyargs=[],
                args=init_args,
                vararg=None,
                kwonlyargs=[],
                kw_defaults=[],
                kwarg=None,
                defaults=[],
            ),
            body=init_body,
            decorator_list=[],
            returns=ast.Constant(value=None),
        )
    )
    call_params, call_defs = _make_call_args_and_defaults(orig_args, orig_defs, param_tys)
    cls_body.append(
        ast.FunctionDef(
            name="call",
            args=ast.arguments(
                posonlyargs=[],
                args=call_params,
                vararg=None,
                kwonlyargs=[],
                kw_defaults=[],
                kwarg=None,
                defaults=call_defs,
            ),
            body=body_stmts,
            decorator_list=[],
            returns=copy.deepcopy(ret_ty),
        )
    )
    sub_cls = ast.ClassDef(
        name=sub_name,
        bases=[ast.Name(id=base_name, ctx=ast.Load())],
        keywords=[],
        body=cls_body,
        decorator_list=[],
    )
    ast.fix_missing_locations(sub_cls)
    return sub_cls


def _convert_inline_lambdas_in_fn(
    fn: ast.FunctionDef,
    cls_nm: str,
    base_name: str,
    param_tys: list[ast.expr],
    ret_ty: ast.expr,
    sub_counter: list[int],
    emitted: list[ast.stmt],
    *,
    is_functor_call: bool,
) -> None:
    arity = len(param_tys)
    fn_locals = _collect_scope_locals(fn)

    class _RwLam(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            self.generic_visit(node)
            if (
                isinstance(node.func, ast.Name)
                and node.func.id == cls_nm
                and node.args
                and isinstance(node.args[0], ast.Lambda)
            ):
                lam = node.args[0]
                if (
                    len(lam.args.args) != arity
                    or lam.args.vararg is not None
                    or lam.args.kwarg is not None
                    or lam.args.posonlyargs
                    or lam.args.kwonlyargs
                ):
                    return node
                lam_params = {a.arg for a in lam.args.args}
                cap_exprs: list[tuple[str, ast.expr, ast.expr]] = []
                seen_dumps: dict[str, str] = {}

                class _CaptureExpr(ast.NodeTransformer):
                    def visit_Attribute(self, attr_nd: ast.Attribute) -> ast.AST:
                        root: ast.expr = attr_nd
                        while isinstance(root, ast.Attribute):
                            root = root.value
                        if (
                            isinstance(root, ast.Name)
                            and root.id not in lam_params
                            and root.id in fn_locals
                            and not (
                                isinstance(attr_nd.value, ast.Name)
                                and attr_nd.value.id == "self"
                                and attr_nd.attr == "call"
                                and is_functor_call
                            )
                        ):
                            key = ast.dump(attr_nd)
                            if key not in seen_dumps:
                                fld = f"_cap_{len(cap_exprs)}"
                                seen_dumps[key] = fld
                                ann: ast.expr = ast.Name(id="Any", ctx=ast.Load())
                                cap_exprs.append((fld, copy.deepcopy(attr_nd), ann))
                            return ast.copy_location(
                                ast.Attribute(
                                    value=ast.Name(id="self", ctx=ast.Load()),
                                    attr=seen_dumps[key],
                                    ctx=ast.Load(),
                                ),
                                attr_nd,
                            )
                        return self.generic_visit(attr_nd)

                    def visit_Name(self, nm_nd: ast.Name) -> ast.AST:
                        if (
                            isinstance(nm_nd.ctx, ast.Load)
                            and nm_nd.id not in lam_params
                            and nm_nd.id in fn_locals
                        ):
                            key = ast.dump(nm_nd)
                            if key not in seen_dumps:
                                fld = f"_cap_{len(cap_exprs)}"
                                seen_dumps[key] = fld
                                ann: ast.expr = (
                                    ast.Name(id=base_name, ctx=ast.Load())
                                    if nm_nd.id == "self" and is_functor_call
                                    else ast.Name(id="Any", ctx=ast.Load())
                                )
                                cap_exprs.append((fld, copy.deepcopy(nm_nd), ann))
                            return ast.copy_location(
                                ast.Attribute(
                                    value=ast.Name(id="self", ctx=ast.Load()),
                                    attr=seen_dumps[key],
                                    ctx=ast.Load(),
                                ),
                                nm_nd,
                            )
                        return nm_nd

                lam_body = _CaptureExpr().visit(copy.deepcopy(lam.body))
                sub_counter[0] += 1
                sub_name = f"{base_name}_L{sub_counter[0]}"
                cap_specs = [(fld, ann, False) for fld, _expr, ann in cap_exprs]
                sub_cls = _make_functor_class(
                    sub_name,
                    base_name,
                    param_tys,
                    ret_ty,
                    lam.args.args,
                    lam.args.defaults,
                    [ast.Return(value=lam_body)],
                    cap_specs,
                )
                emitted.append(sub_cls)
                node.args[0] = ast.copy_location(
                    ast.Call(
                        func=ast.Name(id=sub_name, ctx=ast.Load()),
                        args=[expr for _fld, expr, _ann in cap_exprs],
                        keywords=[],
                    ),
                    lam,
                )
            return node

    rw = _RwLam()
    fn.body = [rw.visit(st) for st in fn.body]


def _lower_nested_slot_closures_in_fn(
    fn: ast.FunctionDef,
    cls_nm: str,
    base_name: str,
    param_tys: list[ast.expr],
    ret_ty: ast.expr,
    known_classes: set[str],
    fn_returns: dict[str, ast.expr],
    method_owners: dict[str, set[str]],
    method_returns: dict[tuple[str, str], ast.expr],
    slot_returning_fns: set[str],
    sub_counter: list[int],
    emitted: list[ast.stmt],
) -> None:
    arity = len(param_tys)
    # 1. Identify local names passed to `cls_nm(name)` or returned nested defs calling `cls_nm`.
    passed_vars: set[str] = set()
    late_assigns: dict[str, set[str]] = {}  # fn_var -> {eng_var}
    for nd in ast.walk(fn):
        if (
            isinstance(nd, ast.Assign)
            and len(nd.targets) == 1
            and isinstance(nd.targets[0], ast.Name)
            and isinstance(nd.value, ast.Call)
            and isinstance(nd.value.func, ast.Name)
            and nd.value.func.id == cls_nm
            and nd.value.args
            and isinstance(nd.value.args[0], ast.Name)
        ):
            passed_vars.add(nd.value.args[0].id)
            late_assigns.setdefault(nd.value.args[0].id, set()).add(nd.targets[0].id)
        elif (
            isinstance(nd, ast.Call)
            and isinstance(nd.func, ast.Name)
            and nd.func.id == cls_nm
            and nd.args
            and isinstance(nd.args[0], ast.Name)
        ):
            passed_vars.add(nd.args[0].id)

    returned_nested: set[str] = set()
    for st in ast.walk(fn):
        if isinstance(st, ast.Return) and isinstance(st.value, ast.Name):
            returned_nested.add(st.value.id)

    nested_names: set[str] = set()
    nested_returns_slot = False
    for st in ast.walk(fn):
        if (
            isinstance(st, ast.FunctionDef)
            and st is not fn
            and _is_matching_nested_def(st, arity, param_tys)
        ):
            if st.name in passed_vars:
                nested_names.add(st.name)
            elif st.name in returned_nested and (
                fn.name in slot_returning_fns
                or any(
                    isinstance(c, ast.Call)
                    and isinstance(c.func, ast.Name)
                    and c.func.id == cls_nm
                    for c in ast.walk(st)
                )
            ):
                nested_names.add(st.name)
                nested_returns_slot = True

    if not nested_names:
        _convert_inline_lambdas_in_fn(
            fn, cls_nm, base_name, param_tys, ret_ty, sub_counter, emitted, is_functor_call=False
        )
        return

    outer_locals = _collect_scope_locals(fn)
    fn_param_names = {a.arg for a in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs)}
    late_map_all: dict[str, dict[str, str]] = {}  # eng_var -> {fn_var: field_name}
    converted_vars: set[str] = set()
    cap_ann_upgrades: dict[str, ast.expr] = {}
    inferred_cache: dict[str, ast.expr] = {}

    def _rw_block(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        for st in stmts:
            # Rewrite `if callable(param): var = param` branches feeding a converted slot var.
            if (
                isinstance(st, ast.If)
                and isinstance(st.test, ast.Call)
                and isinstance(st.test.func, ast.Name)
                and st.test.func.id == "callable"
                and len(st.test.args) == 1
                and not st.test.keywords
                and isinstance(st.test.args[0], ast.Name)
                and st.test.args[0].id in fn_param_names
                and len(st.body) == 1
                and isinstance(st.body[0], ast.Assign)
                and len(st.body[0].targets) == 1
                and isinstance(st.body[0].targets[0], ast.Name)
                and st.body[0].targets[0].id in nested_names
                and isinstance(st.body[0].value, ast.Name)
                and st.body[0].value.id == st.test.args[0].id
            ):
                p_nm = st.test.args[0].id
                v_nm = st.body[0].targets[0].id
                for pa in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs):
                    if pa.arg == p_nm:
                        pa.annotation = ast.Name(id="Any", ctx=ast.Load())
                st.test = ast.copy_location(
                    ast.Call(
                        func=ast.Name(id="isinstance", ctx=ast.Load()),
                        args=[
                            ast.Name(id=p_nm, ctx=ast.Load()),
                            ast.Name(id=base_name, ctx=ast.Load()),
                        ],
                        keywords=[],
                    ),
                    st.test,
                )
                pre_decl = ast.AnnAssign(
                    target=ast.Name(id=v_nm, ctx=ast.Store()),
                    annotation=ast.Name(id=base_name, ctx=ast.Load()),
                    value=ast.Call(
                        func=ast.Name(id=base_name, ctx=ast.Load()), args=[], keywords=[]
                    ),
                    simple=1,
                )
                ast.fix_missing_locations(pre_decl)
                out.append(pre_decl)
                st.body = _rw_block(st.body)
                st.orelse = _rw_block(st.orelse)
                out.append(st)
                continue

            if isinstance(st, ast.FunctionDef) and st.name in nested_names:
                nd_params = {a.arg for a in st.args.args}
                nd_locals = _collect_scope_locals(st) - nd_params
                free_vars = _collect_free_loads(st, nd_params | nd_locals)
                caps = sorted((free_vars - {st.name}) & (outer_locals - {st.name}))
                eng_cands = late_assigns.get(st.name, set())
                cap_specs: list[tuple[str, ast.expr, bool]] = []
                cap_fields: dict[str, str] = {}
                late_fields: dict[str, str] = {}
                ctor_args: list[ast.expr] = []
                for cv in caps:
                    fld = f"_cap_{cv}"
                    is_late = cv in eng_cands
                    if is_late:
                        late_fields[cv] = fld
                        late_map_all.setdefault(cv, {})[st.name] = fld
                        cap_specs.append((fld, ast.Name(id=cls_nm, ctx=ast.Load()), True))
                    else:
                        cap_fields[cv] = fld
                        c_ann = _infer_local_ann(
                            fn,
                            cv,
                            known_classes,
                            param_tys,
                            fn_returns,
                            method_owners,
                            method_returns,
                            inferred_cache,
                        )
                        if not (isinstance(c_ann, ast.Name) and c_ann.id == "Any"):
                            cap_ann_upgrades[cv] = copy.deepcopy(c_ann)
                            for pa in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs):
                                if pa.arg == cv and pa.annotation is None:
                                    pa.annotation = copy.deepcopy(c_ann)
                        cap_specs.append((fld, c_ann, False))
                        ctor_args.append(ast.Name(id=cv, ctx=ast.Load()))
                sub_counter[0] += 1
                sub_name = f"{base_name}_C{sub_counter[0]}"
                rw_body = _rewrite_body_captures(
                    copy.deepcopy(st.body), st.name, cap_fields, late_fields
                )
                sub_cls = _make_functor_class(
                    sub_name,
                    base_name,
                    param_tys,
                    ret_ty,
                    st.args.args,
                    st.args.defaults,
                    rw_body,
                    cap_specs,
                )
                call_m = next(
                    (
                        m
                        for m in sub_cls.body
                        if isinstance(m, ast.FunctionDef) and m.name == "call"
                    ),
                    None,
                )
                if call_m is not None:
                    _convert_inline_lambdas_in_fn(
                        call_m,
                        cls_nm,
                        base_name,
                        param_tys,
                        ret_ty,
                        sub_counter,
                        emitted,
                        is_functor_call=True,
                    )
                emitted.append(sub_cls)
                asg = ast.Assign(
                    targets=[ast.Name(id=st.name, ctx=ast.Store())],
                    value=ast.Call(
                        func=ast.Name(id=sub_name, ctx=ast.Load()),
                        args=ctor_args,
                        keywords=[],
                    ),
                )
                ast.copy_location(asg, st)
                ast.fix_missing_locations(asg)
                out.append(asg)
                converted_vars.add(st.name)
                continue

            if isinstance(st, ast.If):
                st.body = _rw_block(st.body)
                st.orelse = _rw_block(st.orelse)
                out.append(st)
                continue
            if isinstance(st, ast.For):
                st.body = _rw_block(st.body)
                st.orelse = _rw_block(st.orelse)
                out.append(st)
                continue
            if isinstance(st, ast.While):
                st.body = _rw_block(st.body)
                st.orelse = _rw_block(st.orelse)
                out.append(st)
                continue
            if isinstance(st, ast.Try):
                st.body = _rw_block(st.body)
                for h in st.handlers:
                    h.body = _rw_block(h.body)
                st.orelse = _rw_block(st.orelse)
                st.finalbody = _rw_block(st.finalbody)
                out.append(st)
                continue
            if isinstance(st, ast.With):
                st.body = _rw_block(st.body)
                out.append(st)
                continue

            out.append(st)
            if (
                isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Name)
                and st.targets[0].id in late_map_all
            ):
                ev = st.targets[0].id
                for fn_var, fld in late_map_all[ev].items():
                    patch = ast.Assign(
                        targets=[
                            ast.Attribute(
                                value=ast.Name(id=fn_var, ctx=ast.Load()),
                                attr=fld,
                                ctx=ast.Store(),
                            )
                        ],
                        value=ast.Name(id=ev, ctx=ast.Load()),
                    )
                    ast.fix_missing_locations(patch)
                    out.append(patch)
        return out

    fn.body = _rw_block(fn.body)
    if nested_returns_slot:
        fn.returns = ast.Name(id=base_name, ctx=ast.Load())

    if cap_ann_upgrades:

        def _upgrade_empty_dicts(stmts: list[ast.stmt]) -> list[ast.stmt]:
            out_u: list[ast.stmt] = []
            for s in stmts:
                if (
                    isinstance(s, ast.Assign)
                    and len(s.targets) == 1
                    and isinstance(s.targets[0], ast.Name)
                    and s.targets[0].id in cap_ann_upgrades
                    and isinstance(s.value, ast.Dict)
                    and not s.value.keys
                ):
                    ann_s = ast.AnnAssign(
                        target=s.targets[0],
                        annotation=copy.deepcopy(cap_ann_upgrades[s.targets[0].id]),
                        value=s.value,
                        simple=1,
                    )
                    ast.copy_location(ann_s, s)
                    ast.fix_missing_locations(ann_s)
                    out_u.append(ann_s)
                    continue
                if isinstance(s, (ast.If, ast.For, ast.While)):
                    s.body = _upgrade_empty_dicts(s.body)
                    s.orelse = _upgrade_empty_dicts(s.orelse)
                elif isinstance(s, ast.Try):
                    s.body = _upgrade_empty_dicts(s.body)
                    for h in s.handlers:
                        h.body = _upgrade_empty_dicts(h.body)
                    s.orelse = _upgrade_empty_dicts(s.orelse)
                    s.finalbody = _upgrade_empty_dicts(s.finalbody)
                elif isinstance(s, ast.With):
                    s.body = _upgrade_empty_dicts(s.body)
                out_u.append(s)
            return out_u

        fn.body = _upgrade_empty_dicts(fn.body)

    # Rewrite remaining direct calls `resolver(...)` in `fn` to `resolver.call(...)`.
    if converted_vars:

        class _RwDirectCalls(ast.NodeTransformer):
            def visit_Call(self, node: ast.Call) -> ast.AST:
                self.generic_visit(node)
                if isinstance(node.func, ast.Name) and node.func.id in converted_vars:
                    node.func = ast.copy_location(
                        ast.Attribute(
                            value=node.func,
                            attr="call",
                            ctx=ast.Load(),
                        ),
                        node.func,
                    )
                return node

        rw_dc = _RwDirectCalls()
        fn.body = [rw_dc.visit(st) for st in fn.body]

    _convert_inline_lambdas_in_fn(
        fn, cls_nm, base_name, param_tys, ret_ty, sub_counter, emitted, is_functor_call=False
    )


def lower_callback_slot_classes(tree: ast.Module) -> None:
    """Lower single-slot callback classes and nested closures/lambdas to vtable functors."""
    from pyfasmc.frontend.compat import _is_stdlib_mod_sym

    user_classes: dict[str, ast.ClassDef] = {
        st.name: st
        for st in tree.body
        if isinstance(st, ast.ClassDef) and not _is_stdlib_mod_sym(st.name)
    }
    if not user_classes:
        return
    known_classes = {st.name for st in tree.body if isinstance(st, ast.ClassDef)}
    fn_returns: dict[str, ast.expr] = {
        st.name: st.returns
        for st in tree.body
        if isinstance(st, ast.FunctionDef) and st.returns is not None
    }
    method_owners: dict[str, set[str]] = {}
    method_returns: dict[tuple[str, str], ast.expr] = {}
    for uc_nm, uc_cls in user_classes.items():
        for mem in uc_cls.body:
            if isinstance(mem, ast.FunctionDef) and not mem.name.startswith("__"):
                method_owners.setdefault(mem.name, set()).add(uc_nm)
                if mem.returns is not None:
                    method_returns[(uc_nm, mem.name)] = mem.returns

    slot_idx = 0
    sub_idx = 0
    closure_counter = [0]
    insert_before: dict[int, list[ast.stmt]] = {}

    for cls_nm, cls in list(user_classes.items()):
        init_fn = next(
            (m for m in cls.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
            None,
        )
        if init_fn is None or not init_fn.args.args:
            continue
        t_self = init_fn.args.args[0].arg
        all_params = [*init_fn.args.args[1:], *init_fn.args.kwonlyargs]
        cb_map: dict[str, tuple[ast.arg, list[ast.expr], ast.expr]] = {}
        sig_key: str | None = None
        param_tys: list[ast.expr] = []
        ret_ty: ast.expr = ast.Name(id="Any", ctx=ast.Load())
        for pa in all_params:
            sig = _unwrap_opt_callable(pa.annotation)
            if sig is None:
                continue
            k = ",".join(ast.unparse(t) for t in sig[0]) + "->" + ast.unparse(sig[1])
            if sig_key is None:
                sig_key = k
                param_tys, ret_ty = sig
            elif sig_key != k:
                cb_map.clear()
                break
            cb_map[pa.arg] = (pa, sig[0], sig[1])
        if not cb_map or sig_key is None:
            continue

        matched = _match_empty_slot_chain(init_fn, t_self, set(cb_map))
        if matched is None:
            continue
        _root_if, slot_name, chain = matched

        arity = len(param_tys)
        call_sites_in_cls: list[ast.Call] = []
        allowed_ids: set[int] = set()
        for b in chain:
            if isinstance(b.body[0], ast.Assign):
                allowed_ids.add(id(b.body[0].targets[0]))
        tail_asg = chain[-1].orelse[1]
        assert isinstance(tail_asg, ast.Assign)
        allowed_ids.add(id(tail_asg.targets[0]))
        ok_uses = True
        for mem in cls.body:
            if not isinstance(mem, ast.FunctionDef) or not mem.args.args:
                continue
            m_self = mem.args.args[0].arg
            for nd in ast.walk(mem):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Attribute)
                    and isinstance(nd.func.value, ast.Name)
                    and nd.func.value.id == m_self
                    and nd.func.attr == slot_name
                    and len(nd.args) == arity
                    and not nd.keywords
                ):
                    call_sites_in_cls.append(nd)
                    allowed_ids.add(id(nd.func))
            for nd in ast.walk(mem):
                if (
                    isinstance(nd, ast.Attribute)
                    and nd.attr == slot_name
                    and id(nd) not in allowed_ids
                ):
                    ok_uses = False
                    break
            if not ok_uses:
                break
        if not ok_uses or not call_sites_in_cls:
            continue

        slot_idx += 1
        base_name = f"_FnSlot_{slot_idx}"
        call_params, call_defaults = _make_call_args_and_defaults([], [], param_tys)

        base_cls = ast.ClassDef(
            name=base_name,
            bases=[],
            keywords=[],
            body=[
                ast.FunctionDef(
                    name="call",
                    args=ast.arguments(
                        posonlyargs=[],
                        args=call_params,
                        vararg=None,
                        kwonlyargs=[],
                        kw_defaults=[],
                        kwarg=None,
                        defaults=call_defaults,
                    ),
                    body=[ast.Return(value=ast.Constant(value=None))],
                    decorator_list=[],
                    returns=copy.deepcopy(ret_ty),
                )
            ],
            decorator_list=[],
        )
        ast.fix_missing_locations(base_cls)
        emitted_classes: list[ast.stmt] = [base_cls]

        for pa, _ptys, _rty in cb_map.values():
            pa.annotation = ast.BinOp(
                left=ast.Name(id=base_name, ctx=ast.Load()),
                op=ast.BitOr(),
                right=ast.Constant(value=None),
            )
        chain[-1].orelse = [
            ast.Assign(
                targets=[
                    ast.Attribute(
                        value=ast.Name(id=t_self, ctx=ast.Load()),
                        attr=slot_name,
                        ctx=ast.Store(),
                    )
                ],
                value=ast.Call(
                    func=ast.Name(id=base_name, ctx=ast.Load()), args=[], keywords=[]
                ),
            )
        ]
        ast.fix_missing_locations(init_fn)

        for cnode in call_sites_in_cls:
            cnode.func = ast.copy_location(
                ast.Attribute(value=cnode.func, attr="call", ctx=ast.Load()),
                cnode.func,
            )
            ast.fix_missing_locations(cnode)

        # Wrap bound-method call sites `cls(self.<method>)` in functor subclasses.
        for owner_nm, owner_cls in user_classes.items():
            if owner_nm == cls_nm:
                continue
            for mem in owner_cls.body:
                if not isinstance(mem, ast.FunctionDef) or not mem.args.args:
                    continue
                ow_self = mem.args.args[0].arg
                for nd in ast.walk(mem):
                    if not (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Name)
                        and nd.func.id == cls_nm
                    ):
                        continue
                    for idx_a, a_expr in enumerate(nd.args):
                        if (
                            idx_a == 0
                            and isinstance(a_expr, ast.Attribute)
                            and isinstance(a_expr.value, ast.Name)
                            and a_expr.value.id == ow_self
                            and any(
                                isinstance(om, ast.FunctionDef) and om.name == a_expr.attr
                                for om in owner_cls.body
                            )
                        ):
                            sub_idx += 1
                            sub_name = f"{base_name}_M{sub_idx}"
                            sub_fwd: list[ast.expr] = [
                                ast.Name(id=f"_p{i}", ctx=ast.Load()) for i in range(arity)
                            ]
                            sub_cls = _make_functor_class(
                                sub_name,
                                base_name,
                                param_tys,
                                ret_ty,
                                [],
                                [],
                                [
                                    ast.Return(
                                        value=ast.Call(
                                            func=ast.Attribute(
                                                value=ast.Attribute(
                                                    value=ast.Name(id="self", ctx=ast.Load()),
                                                    attr="_owner",
                                                    ctx=ast.Load(),
                                                ),
                                                attr=a_expr.attr,
                                                ctx=ast.Load(),
                                            ),
                                            args=sub_fwd,
                                            keywords=[],
                                        )
                                    )
                                ],
                                [("_owner", ast.Name(id=owner_nm, ctx=ast.Load()), False)],
                            )
                            emitted_classes.append(sub_cls)
                            nd.args[idx_a] = ast.copy_location(
                                ast.Call(
                                    func=ast.Name(id=sub_name, ctx=ast.Load()),
                                    args=[ast.Name(id=ow_self, ctx=ast.Load())],
                                    keywords=[],
                                ),
                                a_expr,
                            )

        # Collect functions/methods whose return value is passed to `cls_nm(var)`.
        slot_returning_fns: set[str] = set()
        for owner_node in ast.walk(tree):
            if not isinstance(owner_node, ast.FunctionDef):
                continue
            pv: set[str] = set()
            for nd in ast.walk(owner_node):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Name)
                    and nd.func.id == cls_nm
                    and nd.args
                    and isinstance(nd.args[0], ast.Name)
                ):
                    pv.add(nd.args[0].id)
            if not pv:
                continue
            for nd in ast.walk(owner_node):
                if (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Name)
                    and nd.targets[0].id in pv
                    and isinstance(nd.value, ast.Call)
                ):
                    if isinstance(nd.value.func, ast.Attribute):
                        slot_returning_fns.add(nd.value.func.attr)
                    elif isinstance(nd.value.func, ast.Name):
                        slot_returning_fns.add(nd.value.func.id)

        # Lower nested `def` closures (incl. mutually recursive & returned) and inline lambdas.
        for st in tree.body:
            if isinstance(st, ast.FunctionDef):
                _lower_nested_slot_closures_in_fn(
                    st,
                    cls_nm,
                    base_name,
                    param_tys,
                    ret_ty,
                    known_classes,
                    fn_returns,
                    method_owners,
                    method_returns,
                    slot_returning_fns,
                    closure_counter,
                    emitted_classes,
                )
            elif isinstance(st, ast.ClassDef) and not _is_stdlib_mod_sym(st.name) and st is not cls:
                for mem in st.body:
                    if isinstance(mem, ast.FunctionDef):
                        _lower_nested_slot_closures_in_fn(
                            mem,
                            cls_nm,
                            base_name,
                            param_tys,
                            ret_ty,
                            known_classes,
                            fn_returns,
                            method_owners,
                            method_returns,
                            slot_returning_fns,
                            closure_counter,
                            emitted_classes,
                        )

        insert_before[id(cls)] = emitted_classes

    if insert_before:
        new_body: list[ast.stmt] = []
        for st in tree.body:
            if id(st) in insert_before:
                new_body.extend(insert_before[id(st)])
            new_body.append(st)
        tree.body = new_body
