"""Opt-in `--compat` static defunctionalization for callback parameters and pure lambdas."""

from __future__ import annotations

import ast
import copy


def _collect_local_names(fn: ast.FunctionDef) -> set[str]:
    names: set[str] = {a.arg for a in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs)}
    if fn.args.vararg is not None:
        names.add(fn.args.vararg.arg)
    if fn.args.kwarg is not None:
        names.add(fn.args.kwarg.arg)
    for st in fn.body:
        for nd in ast.walk(st):
            if isinstance(nd, ast.Name) and isinstance(nd.ctx, ast.Store):
                names.add(nd.id)
            elif isinstance(nd, ast.FunctionDef) and nd is not fn:
                names.add(nd.name)
    return names


def _collect_loaded_names(node: ast.AST) -> set[str]:
    loaded: set[str] = set()
    stack: list[ast.AST] = [node]
    bound: set[str] = set()
    if isinstance(node, (ast.FunctionDef, ast.Lambda)):
        bound.update(
            a.arg for a in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs)
        )
        if node.args.vararg is not None:
            bound.add(node.args.vararg.arg)
        if node.args.kwarg is not None:
            bound.add(node.args.kwarg.arg)
    if isinstance(node, ast.FunctionDef):
        for st in node.body:
            for sub in ast.walk(st):
                if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                    bound.add(sub.id)
                elif isinstance(sub, ast.FunctionDef) and sub is not node:
                    bound.add(sub.name)
    while stack:
        cur = stack.pop()
        if isinstance(cur, ast.Name) and isinstance(cur.ctx, ast.Load) and cur.id not in bound:
            loaded.add(cur.id)
            continue
        if isinstance(cur, ast.Lambda) and cur is not node:
            lam_bound = bound | {a.arg for a in (*cur.args.posonlyargs, *cur.args.args)}
            for sub in ast.walk(cur.body):
                if (
                    isinstance(sub, ast.Name)
                    and isinstance(sub.ctx, ast.Load)
                    and sub.id not in lam_bound
                ):
                    loaded.add(sub.id)
            continue
        if isinstance(cur, ast.comprehension):
            for tgt in ast.walk(cur.target):
                if isinstance(tgt, ast.Name) and isinstance(tgt.ctx, ast.Store):
                    bound.add(tgt.id)
        if isinstance(cur, ast.FunctionDef) and cur is not node:
            continue
        stack.extend(ast.iter_child_nodes(cur))
    return loaded


def _fn_has_value_return(fn: ast.FunctionDef) -> bool:
    for st in fn.body:
        for nd in ast.walk(st):
            if isinstance(nd, ast.FunctionDef) and nd is not fn:
                continue
            if (
                isinstance(nd, ast.Return)
                and nd.value is not None
                and not (isinstance(nd.value, ast.Constant) and nd.value.value is None)
            ):
                return True
    return False


def _param_call_arity(fn: ast.FunctionDef, param_name: str) -> int | None:
    """Return fixed positional arity if `param_name` is only directly called inside `fn`."""
    arities: set[int] = set()
    call_nodes: set[int] = set()
    for st in fn.body:
        for nd in ast.walk(st):
            if isinstance(nd, ast.FunctionDef) and nd is not fn:
                continue
            if (
                isinstance(nd, ast.Call)
                and isinstance(nd.func, ast.Name)
                and nd.func.id == param_name
            ):
                if nd.keywords or any(isinstance(a, ast.Starred) for a in nd.args):
                    return None
                arities.add(len(nd.args))
                call_nodes.add(id(nd.func))
            elif (
                isinstance(nd, ast.Name)
                and nd.id == param_name
                and isinstance(nd.ctx, ast.Load)
                and id(nd) not in call_nodes
            ):
                return None
    if len(arities) != 1:
        return None
    return next(iter(arities))


def _rename_loads(node: ast.AST, mapping: dict[str, str]) -> None:
    if not mapping:
        return
    for nd in ast.walk(node):
        if isinstance(nd, ast.Name) and isinstance(nd.ctx, ast.Load) and nd.id in mapping:
            nd.id = mapping[nd.id]


def _make_dispatch_fn(
    name: str,
    arity: int,
    target_names: list[str],
    returns_value: bool,
    loc: ast.AST,
) -> ast.FunctionDef:
    p_names = [f"_cp_{i}" for i in range(arity)]
    args = ast.arguments(
        posonlyargs=[],
        args=[ast.arg(arg="_cb_id", annotation=ast.Name("int", ast.Load()))]
        + [ast.arg(arg=pn) for pn in p_names],
        vararg=None,
        kwonlyargs=[],
        kw_defaults=[],
        kwarg=None,
        defaults=[],
    )

    def _call_stmt(tgt: str) -> ast.stmt:
        c = ast.Call(
            func=ast.Name(id=tgt, ctx=ast.Load()),
            args=[ast.Name(id=pn, ctx=ast.Load()) for pn in p_names],
            keywords=[],
        )
        return ast.Return(value=c) if returns_value else ast.Expr(value=c)

    if len(target_names) == 1:
        body: list[ast.stmt] = [_call_stmt(target_names[0])]
    else:
        body = []
        cur_if: ast.If | None = None
        for idx, tgt in enumerate(target_names[:-1]):
            branch = ast.If(
                test=ast.Compare(
                    left=ast.Name(id="_cb_id", ctx=ast.Load()),
                    ops=[ast.Eq()],
                    comparators=[ast.Constant(value=idx)],
                ),
                body=[_call_stmt(tgt)],
                orelse=[],
            )
            if cur_if is None:
                body.append(branch)
            else:
                cur_if.orelse = [branch]
            cur_if = branch
        assert cur_if is not None
        cur_if.orelse = [_call_stmt(target_names[-1])]

    fn = ast.FunctionDef(
        name=name,
        args=args,
        body=body,
        decorator_list=[],
        returns=None,
    )
    ast.copy_location(fn, loc)
    ast.fix_missing_locations(fn)
    return fn


def _make_lifted_from_lambda(
    name: str,
    lam: ast.Lambda,
    arity: int,
    loc: ast.AST,
) -> ast.FunctionDef | None:
    if (
        lam.args.vararg is not None
        or lam.args.kwarg is not None
        or lam.args.kwonlyargs
        or lam.args.defaults
    ):
        return None
    if len(lam.args.posonlyargs) + len(lam.args.args) != arity:
        return None
    fn = ast.FunctionDef(
        name=name,
        args=copy.deepcopy(lam.args),
        body=[ast.Return(value=copy.deepcopy(lam.body))],
        decorator_list=[],
        returns=None,
    )
    ast.copy_location(fn, loc)
    ast.fix_missing_locations(fn)
    return fn


def _process_callback_helper(
    helper: ast.FunctionDef,
    search_scopes: list[tuple[ast.AST, dict[str, ast.FunctionDef], set[str], bool]],
    is_method: bool,
    owner_cls: ast.ClassDef | None,
    tree: ast.Module,
    generated: list[ast.FunctionDef],
    counter: list[int],
    top_defs: dict[str, ast.FunctionDef],
) -> None:
    """Try to defunctionalize a single callback parameter of `helper`."""
    all_args = (*helper.args.posonlyargs, *helper.args.args)
    if not all_args:
        return
    start_idx = 1 if is_method else 0
    if start_idx >= len(all_args):
        return

    # Find calls to `helper` across `search_scopes`.
    calls: list[tuple[ast.Call, dict[str, ast.FunctionDef], set[str]]] = []
    for scope_node, local_fns, local_vars, want_self_attr in search_scopes:
        for nd in ast.walk(scope_node):
            if not isinstance(nd, ast.Call):
                continue
            if want_self_attr:
                if (
                    isinstance(nd.func, ast.Attribute)
                    and isinstance(nd.func.value, ast.Name)
                    and nd.func.value.id == "self"
                    and nd.func.attr == helper.name
                ):
                    calls.append((nd, local_fns, local_vars))
            elif isinstance(nd.func, ast.Name) and nd.func.id == helper.name:
                calls.append((nd, local_fns, local_vars))
    if not calls:
        return

    # Reject if external non-self attribute call targets the same method name.
    if is_method and owner_cls is not None:
        for nd in ast.walk(tree):
            if (
                isinstance(nd, ast.Call)
                and isinstance(nd.func, ast.Attribute)
                and nd.func.attr == helper.name
                and not (isinstance(nd.func.value, ast.Name) and nd.func.value.id == "self")
            ):
                return

    pos_count = len(all_args)
    for p_idx in range(start_idx, pos_count):
        arg = all_args[p_idx]
        p_name = arg.arg
        arity = _param_call_arity(helper, p_name)
        if arity is None:
            continue
        call_pos = p_idx - (1 if is_method else 0)
        cb_exprs: list[tuple[ast.Call, ast.expr, dict[str, ast.FunctionDef], set[str], bool]] = []
        valid = True
        for c_nd, l_fns, l_vars in calls:
            arg_expr: ast.expr | None = None
            is_kw = False
            if call_pos < len(c_nd.args):
                arg_expr = c_nd.args[call_pos]
            else:
                for kw in c_nd.keywords:
                    if kw.arg == p_name:
                        arg_expr = kw.value
                        is_kw = True
                        break
            if arg_expr is None:
                valid = False
                break
            cb_exprs.append((c_nd, arg_expr, l_fns, l_vars, is_kw))
        if not valid or not cb_exprs:
            continue

        # Validate every callback argument is a pure lambda or known def with matching arity.
        lifted_map: dict[int, tuple[str, ast.FunctionDef]] = {}
        sibling_lifted: dict[str, str] = {}
        ordered_targets: list[str] = []
        call_cb_ids: list[tuple[ast.Call, int, bool]] = []
        name_to_id: dict[int, int] = {}
        all_ok = True

        # Pre-collect sibling nested defs that could be called by callbacks in the same scope.
        for _c_nd, a_ex, l_fns, l_vars, _is_kw in cb_exprs:
            if isinstance(a_ex, ast.Name) and a_ex.id in l_fns:
                fn_def = l_fns[a_ex.id]
                if fn_def.decorator_list or fn_def.args.vararg or fn_def.args.kwarg:
                    all_ok = False
                    break
                if len(fn_def.args.posonlyargs) + len(fn_def.args.args) != arity:
                    all_ok = False
                    break
                free = _collect_loaded_names(fn_def) & (l_vars - set(l_fns.keys()))
                if free:
                    all_ok = False
                    break
                if id(fn_def) not in lifted_map:
                    cid = counter[0]
                    counter[0] += 1
                    l_name = f"_cb_fn_{cid}"
                    lifted_map[id(fn_def)] = (l_name, fn_def)
                    sibling_lifted[fn_def.name] = l_name
            elif isinstance(a_ex, ast.Name) and a_ex.id in top_defs:
                fn_def = top_defs[a_ex.id]
                if len(fn_def.args.posonlyargs) + len(fn_def.args.args) != arity:
                    all_ok = False
                    break
            elif isinstance(a_ex, ast.Lambda):
                free = _collect_loaded_names(a_ex) & (l_vars - set(l_fns.keys()))
                if free:
                    all_ok = False
                    break
                if (
                    a_ex.args.vararg is not None
                    or a_ex.args.kwarg is not None
                    or a_ex.args.kwonlyargs
                    or a_ex.args.defaults
                    or len(a_ex.args.posonlyargs) + len(a_ex.args.args) != arity
                ):
                    all_ok = False
                    break
            else:
                all_ok = False
                break

        if not all_ok:
            continue

        # Also check transitive sibling defs called inside lifted nested callbacks.
        extra_pending = [fn_def for _ln, fn_def in lifted_map.values()]
        while extra_pending and all_ok:
            cur_def = extra_pending.pop()
            for _c_nd, _a_ex, l_fns, l_vars, _is_kw in cb_exprs:
                if cur_def.name in l_fns and l_fns[cur_def.name] is cur_def:
                    referenced = _collect_loaded_names(cur_def)
                    for ref_nm in referenced:
                        if ref_nm in l_fns and ref_nm not in sibling_lifted:
                            ref_def = l_fns[ref_nm]
                            ref_free = _collect_loaded_names(ref_def) & (l_vars - set(l_fns.keys()))
                            if ref_free or ref_def.decorator_list:
                                all_ok = False
                                break
                            cid = counter[0]
                            counter[0] += 1
                            l_name = f"_cb_fn_{cid}"
                            lifted_map[id(ref_def)] = (l_name, ref_def)
                            sibling_lifted[ref_def.name] = l_name
                            extra_pending.append(ref_def)
        if not all_ok:
            continue

        # Build lifted module-level functions and assign dispatch IDs.
        emitted_defs: dict[int, ast.FunctionDef] = {}
        for fn_id, (l_name, orig_def) in lifted_map.items():
            cloned = copy.deepcopy(orig_def)
            cloned.name = l_name
            _rename_loads(cloned, sibling_lifted)
            ast.fix_missing_locations(cloned)
            emitted_defs[fn_id] = cloned
            generated.append(cloned)

        returns_value = False
        for c_nd, a_ex, l_fns, _l_vars, is_kw in cb_exprs:
            if isinstance(a_ex, ast.Name) and a_ex.id in l_fns:
                fn_def = l_fns[a_ex.id]
                key_id = id(fn_def)
                if key_id not in name_to_id:
                    name_to_id[key_id] = len(ordered_targets)
                    l_name, _ = lifted_map[key_id]
                    ordered_targets.append(l_name)
                    if _fn_has_value_return(emitted_defs[key_id]):
                        returns_value = True
                call_cb_ids.append((c_nd, name_to_id[key_id], is_kw))
            elif isinstance(a_ex, ast.Name) and a_ex.id in top_defs:
                fn_def = top_defs[a_ex.id]
                key_id = id(fn_def)
                if key_id not in name_to_id:
                    name_to_id[key_id] = len(ordered_targets)
                    ordered_targets.append(fn_def.name)
                    if _fn_has_value_return(fn_def):
                        returns_value = True
                call_cb_ids.append((c_nd, name_to_id[key_id], is_kw))
            else:
                assert isinstance(a_ex, ast.Lambda)
                cid = counter[0]
                counter[0] += 1
                l_name = f"_cb_lam_{cid}"
                l_fn = _make_lifted_from_lambda(l_name, a_ex, arity, c_nd)
                if l_fn is None:
                    all_ok = False
                    break
                _rename_loads(l_fn, sibling_lifted)
                generated.append(l_fn)
                cb_idx = len(ordered_targets)
                ordered_targets.append(l_name)
                returns_value = True
                call_cb_ids.append((c_nd, cb_idx, is_kw))

        if not all_ok or not ordered_targets:
            continue

        disp_id = counter[0]
        counter[0] += 1
        disp_name = f"_cb_dispatch_{disp_id}"
        generated.append(_make_dispatch_fn(disp_name, arity, ordered_targets, returns_value, arg))

        # Rewrite helper param annotation to `int` and calls `p(...)` -> `disp(p, ...)`.
        arg.annotation = ast.copy_location(ast.Name(id="int", ctx=ast.Load()), arg)

        class _BodyRw(ast.NodeTransformer):
            def __init__(self, target_p: str, disp: str) -> None:
                self._p = target_p
                self._disp = disp

            def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
                return node if node is not helper else self.generic_visit(node)

            def visit_Call(self, node: ast.Call) -> ast.AST:
                node = self.generic_visit(node)  # type: ignore[assignment]
                if isinstance(node.func, ast.Name) and node.func.id == self._p:
                    rep = ast.Call(
                        func=ast.Name(id=self._disp, ctx=ast.Load()),
                        args=[ast.Name(id=self._p, ctx=ast.Load()), *node.args],
                        keywords=[],
                    )
                    return ast.copy_location(rep, node)
                return node

        _BodyRw(p_name, disp_name).visit(helper)

        # Rewrite call sites to pass integer callback IDs.
        for c_nd, cb_idx, is_kw in call_cb_ids:
            const_id = ast.Constant(value=cb_idx)
            if is_kw:
                for kw in c_nd.keywords:
                    if kw.arg == p_name:
                        ast.copy_location(const_id, kw.value)
                        kw.value = const_id
                        break
            else:
                ast.copy_location(const_id, c_nd.args[call_pos])
                c_nd.args[call_pos] = const_id

        # Remove lifted nested def statements from their original scopes if no longer referenced.
        for scope_node, _l_fns, _l_vars, _want_self in search_scopes:
            if isinstance(scope_node, ast.FunctionDef):
                scope_node.body = [
                    st
                    for st in scope_node.body
                    if not (isinstance(st, ast.FunctionDef) and id(st) in lifted_map)
                ]


def _match_re_sub_call(call: ast.Call) -> ast.expr | None:
    """Return matching `finditer` callable expression for `re.sub` / `mod_re__sub` calls."""
    fn = call.func
    if isinstance(fn, ast.Name) and fn.id == "mod_re__sub":
        return ast.Name("mod_re__finditer", ast.Load())
    if (
        isinstance(fn, ast.Attribute)
        and fn.attr == "sub"
        and isinstance(fn.value, ast.Name)
        and fn.value.id == "re"
    ):
        return ast.Attribute(ast.Name("re", ast.Load()), "finditer", ast.Load())
    return None


def _lift_nested_self_callbacks(tree: ast.Module) -> None:
    """Lift nested `def cb(...)` capturing only `self` into methods when passed to a ctor."""
    from pyfasmc.frontend.compat import _is_stdlib_mod_sym

    user_classes: dict[str, ast.ClassDef] = {
        st.name: st
        for st in tree.body
        if isinstance(st, ast.ClassDef) and not _is_stdlib_mod_sym(st.name)
    }
    if not user_classes:
        return

    def _bound_names(fn: ast.FunctionDef) -> set[str]:
        names: set[str] = {
            a.arg for a in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs)
        }
        if fn.args.vararg is not None:
            names.add(fn.args.vararg.arg)
        if fn.args.kwarg is not None:
            names.add(fn.args.kwarg.arg)
        for nd in ast.walk(fn):
            if isinstance(nd, ast.Name) and isinstance(nd.ctx, ast.Store):
                names.add(nd.id)
            if isinstance(nd, ast.FunctionDef) and nd is not fn:
                names.add(nd.name)
            if isinstance(nd, ast.ExceptHandler) and nd.name:
                names.add(nd.name)
        return names

    for owner_cls in user_classes.values():
        existing_methods = {
            st.name for st in owner_cls.body if isinstance(st, ast.FunctionDef)
        }
        lifted_methods: list[ast.FunctionDef] = []
        for mem in list(owner_cls.body):
            if not isinstance(mem, ast.FunctionDef) or not mem.args.args:
                continue
            ow_self = mem.args.args[0].arg
            nested_defs = [st for st in mem.body if isinstance(st, ast.FunctionDef)]
            if not nested_defs:
                continue
            outer_locals: set[str] = {
                a.arg for a in (*mem.args.posonlyargs, *mem.args.args[1:], *mem.args.kwonlyargs)
            }
            for st in mem.body:
                if isinstance(st, ast.FunctionDef):
                    continue
                for nd in ast.walk(st):
                    if isinstance(nd, ast.Name) and isinstance(nd.ctx, ast.Store):
                        outer_locals.add(nd.id)

            ctor_arg_name_ids: dict[str, set[int]] = {}
            for st in mem.body:
                if isinstance(st, ast.FunctionDef):
                    continue
                for nd in ast.walk(st):
                    if (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Name)
                        and nd.func.id in user_classes
                    ):
                        for a in nd.args:
                            if isinstance(a, ast.Name):
                                ctor_arg_name_ids.setdefault(a.id, set()).add(id(a))
                        for kw in nd.keywords:
                            if isinstance(kw.value, ast.Name):
                                ctor_arg_name_ids.setdefault(kw.value.id, set()).add(id(kw.value))

            nested_names = {n.name for n in nested_defs}
            nested_by_name = {n.name: n for n in nested_defs}
            candidates: dict[str, ast.FunctionDef] = {}
            sib_deps: dict[str, set[str]] = {}
            for nfn in nested_defs:
                if nfn.decorator_list or nfn.args.vararg or nfn.args.kwarg:
                    continue
                if any(isinstance(nd, (ast.Nonlocal, ast.Global)) for nd in ast.walk(nfn)):
                    continue
                n_bound = _bound_names(nfn)
                disallowed_outer = outer_locals - n_bound
                if any(
                    isinstance(nd, ast.Name)
                    and isinstance(nd.ctx, ast.Load)
                    and nd.id in disallowed_outer
                    for nd in ast.walk(nfn)
                ):
                    continue
                # Collect sibling nested-def references; only direct calls are allowed.
                call_func_ids = {
                    id(nd.func)
                    for nd in ast.walk(nfn)
                    if isinstance(nd, ast.Call) and isinstance(nd.func, ast.Name)
                }
                deps: set[str] = set()
                bad_sib = False
                for nd in ast.walk(nfn):
                    if (
                        isinstance(nd, ast.Name)
                        and isinstance(nd.ctx, ast.Load)
                        and nd.id in (nested_names - n_bound)
                    ):
                        if id(nd) not in call_func_ids:
                            bad_sib = True
                            break
                        deps.add(nd.id)
                if bad_sib:
                    continue
                candidates[nfn.name] = nfn
                sib_deps[nfn.name] = deps

            # Prune candidates until every dependency is lifted and none escape.
            pruned = True
            while pruned:
                pruned = False
                for nm in list(candidates):
                    nfn = candidates[nm]
                    if not (sib_deps[nm] <= set(candidates)):
                        del candidates[nm]
                        pruned = True
                        continue
                    allowed_ids = ctor_arg_name_ids.get(nm, set())
                    escaped = False
                    used = bool(allowed_ids)
                    for st in mem.body:
                        if st is nfn:
                            continue
                        if isinstance(st, ast.FunctionDef) and st.name in candidates:
                            if nm in sib_deps[st.name]:
                                used = True
                            continue
                        for nd in ast.walk(st):
                            if (
                                isinstance(nd, ast.Name)
                                and nd.id == nm
                                and id(nd) not in allowed_ids
                            ):
                                escaped = True
                                break
                        if escaped:
                            break
                    if escaped or not used:
                        del candidates[nm]
                        pruned = True

            to_lift: dict[str, tuple[ast.FunctionDef, str]] = {}
            for nm in nested_by_name:
                if nm not in candidates:
                    continue
                nfn = candidates[nm]
                base_nm = f"_lifted_cb_{mem.name}_{nfn.name}"
                lifted_nm = base_nm
                suffix = 1
                while lifted_nm in existing_methods:
                    lifted_nm = f"{base_nm}_{suffix}"
                    suffix += 1
                existing_methods.add(lifted_nm)
                to_lift[nm] = (nfn, lifted_nm)

            if not to_lift:
                continue
            sib_lifted_map = {orig: lnm for orig, (_, lnm) in to_lift.items()}

            class _ReplSibCall(ast.NodeTransformer):
                def __init__(self, smap: dict[str, str], self_nm: str) -> None:
                    self._smap = smap
                    self._self_nm = self_nm

                def visit_Call(self, node: ast.Call) -> ast.AST:
                    node = self.generic_visit(node)  # type: ignore[assignment]
                    if isinstance(node.func, ast.Name) and node.func.id in self._smap:
                        node.func = ast.copy_location(
                            ast.Attribute(
                                ast.Name(self._self_nm, ast.Load()),
                                self._smap[node.func.id],
                                ast.Load(),
                            ),
                            node.func,
                        )
                    return node

            sib_rw = _ReplSibCall(sib_lifted_map, ow_self)
            for nfn, lifted_nm in to_lift.values():
                m_args = copy.deepcopy(nfn.args)
                m_args.args.insert(0, ast.arg(arg=ow_self))
                m_body = [sib_rw.visit(st) for st in nfn.body]
                m_fn = ast.FunctionDef(
                    name=lifted_nm,
                    args=m_args,
                    body=m_body,
                    decorator_list=[],
                    returns=copy.deepcopy(nfn.returns),
                    type_comment=None,
                )
                ast.copy_location(m_fn, nfn)
                ast.fix_missing_locations(m_fn)
                lifted_methods.append(m_fn)

            lifted_nodes = {nfn for nfn, _ in to_lift.values()}
            mem.body = [st for st in mem.body if st not in lifted_nodes]
            replace_ids: dict[int, str] = {}
            for orig_nm, (_, lifted_nm) in to_lift.items():
                for nid in ctor_arg_name_ids.get(orig_nm, set()):
                    replace_ids[nid] = lifted_nm

            class _ReplCtorCb(ast.NodeTransformer):
                def __init__(self, rmap: dict[int, str], self_nm: str) -> None:
                    self._rmap = rmap
                    self._self_nm = self_nm

                def visit_Name(self, node: ast.Name) -> ast.AST:
                    lnm = self._rmap.get(id(node))
                    if lnm is not None:
                        return ast.copy_location(
                            ast.Attribute(
                                ast.Name(self._self_nm, ast.Load()), lnm, ast.Load()
                            ),
                            node,
                        )
                    return node

            replacer = _ReplCtorCb(replace_ids, ow_self)
            mem.body = [replacer.visit(st) for st in mem.body]
        owner_cls.body.extend(lifted_methods)


def _lower_single_target_top_fn_attrs(tree: ast.Module) -> None:
    """Lower `Cls(fn=top_fn)` when all call sites pass the exact same top-level function."""
    from pyfasmc.frontend.compat import _is_stdlib_mod_sym

    top_fns: dict[str, ast.FunctionDef] = {
        st.name: st for st in tree.body if isinstance(st, ast.FunctionDef)
    }
    user_classes: dict[str, ast.ClassDef] = {
        st.name: st
        for st in tree.body
        if isinstance(st, ast.ClassDef) and not _is_stdlib_mod_sym(st.name)
    }
    if not top_fns or not user_classes:
        return
    ctor_sites: dict[str, list[ast.Call]] = {cn: [] for cn in user_classes}
    for nd in ast.walk(tree):
        if (
            isinstance(nd, ast.Call)
            and isinstance(nd.func, ast.Name)
            and nd.func.id in user_classes
        ):
            ctor_sites[nd.func.id].append(nd)

    for cls_nm, target_cls in user_classes.items():
        sites = ctor_sites[cls_nm]
        if not sites:
            continue
        init_fn = next(
            (m for m in target_cls.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
            None,
        )
        if init_fn is None or len(init_fn.args.args) < 2:
            continue
        t_self = init_fn.args.args[0].arg
        init_params = [a.arg for a in init_fn.args.args[1:]]
        for p_idx, p_name in enumerate(init_params):
            assigned = [
                nd.targets[0].attr
                for nd in ast.walk(init_fn)
                if isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Attribute)
                and isinstance(nd.targets[0].value, ast.Name)
                and nd.targets[0].value.id == t_self
                and isinstance(nd.value, ast.Name)
                and nd.value.id == p_name
            ]
            if len(assigned) != 1:
                continue
            cb_attr = assigned[0]
            call_exprs: list[ast.Call] = []
            allowed_ids: set[int] = set()
            valid = True
            for mem in target_cls.body:
                if not isinstance(mem, ast.FunctionDef):
                    continue
                m_self = mem.args.args[0].arg if mem.args.args else ""
                for nd in ast.walk(mem):
                    if (
                        mem is init_fn
                        and isinstance(nd, ast.Assign)
                        and len(nd.targets) == 1
                        and isinstance(nd.targets[0], ast.Attribute)
                        and isinstance(nd.targets[0].value, ast.Name)
                        and nd.targets[0].value.id == m_self
                        and nd.targets[0].attr == cb_attr
                        and isinstance(nd.value, ast.Name)
                        and nd.value.id == p_name
                    ):
                        allowed_ids.add(id(nd.targets[0]))
                    elif (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Attribute)
                        and isinstance(nd.func.value, ast.Name)
                        and nd.func.value.id == m_self
                        and nd.func.attr == cb_attr
                        and not nd.keywords
                    ):
                        call_exprs.append(nd)
                        allowed_ids.add(id(nd.func))
                    elif (
                        isinstance(nd, (ast.If, ast.IfExp))
                        and isinstance(nd.test, ast.Attribute)
                        and isinstance(nd.test.value, ast.Name)
                        and nd.test.value.id == m_self
                        and nd.test.attr == cb_attr
                    ):
                        allowed_ids.add(id(nd.test))
                    elif (
                        isinstance(nd, (ast.If, ast.IfExp))
                        and isinstance(nd.test, ast.UnaryOp)
                        and isinstance(nd.test.op, ast.Not)
                        and isinstance(nd.test.operand, ast.Attribute)
                        and isinstance(nd.test.operand.value, ast.Name)
                        and nd.test.operand.value.id == m_self
                        and nd.test.operand.attr == cb_attr
                    ):
                        allowed_ids.add(id(nd.test.operand))
                    elif (
                        isinstance(nd, (ast.If, ast.IfExp))
                        and isinstance(nd.test, ast.BoolOp)
                        and isinstance(nd.test.op, ast.And)
                    ):
                        for val_t in nd.test.values:
                            if (
                                isinstance(val_t, ast.Attribute)
                                and isinstance(val_t.value, ast.Name)
                                and val_t.value.id == m_self
                                and val_t.attr == cb_attr
                            ):
                                allowed_ids.add(id(val_t))
                if any(
                    isinstance(nd, ast.Attribute)
                    and nd.attr == cb_attr
                    and id(nd) not in allowed_ids
                    for nd in ast.walk(mem)
                ):
                    valid = False
                    break
            if not valid or not call_exprs:
                continue
            targets: set[str] = set()
            refs: list[ast.keyword | int] = []
            for c_nd in sites:
                kw_hit = next((kw for kw in c_nd.keywords if kw.arg == p_name), None)
                if kw_hit is not None and isinstance(kw_hit.value, ast.Name):
                    targets.add(kw_hit.value.id)
                    refs.append(kw_hit)
                elif p_idx < len(c_nd.args) and isinstance(c_nd.args[p_idx], ast.Name):
                    targets.add(c_nd.args[p_idx].id)  # type: ignore[attr-defined]
                    refs.append(p_idx)
                else:
                    valid = False
                    break
            if not valid or len(targets) != 1:
                continue
            fn_nm = next(iter(targets))
            t_fn = top_fns.get(fn_nm)
            if t_fn is None:
                continue
            max_a = len(t_fn.args.args)
            min_a = max_a - len(t_fn.args.defaults)
            if any(not (min_a <= len(ce.args) <= max_a) for ce in call_exprs):
                continue
            init_fn.args.args[p_idx + 1].annotation = ast.Name("int", ast.Load())
            for c_nd, loc_ref in zip(sites, refs, strict=True):
                if isinstance(loc_ref, ast.keyword):
                    loc_ref.value = ast.copy_location(ast.Constant(0), loc_ref.value)
                else:
                    c_nd.args[loc_ref] = ast.copy_location(ast.Constant(0), c_nd.args[loc_ref])
            for ce in call_exprs:
                ce.func = ast.copy_location(ast.Name(fn_nm, ast.Load()), ce.func)
            for mem in target_cls.body:
                if not isinstance(mem, ast.FunctionDef):
                    continue
                m_self = mem.args.args[0].arg if mem.args.args else ""
                for nd in ast.walk(mem):
                    if (
                        isinstance(nd, (ast.If, ast.IfExp))
                        and isinstance(nd.test, ast.Attribute)
                        and isinstance(nd.test.value, ast.Name)
                        and nd.test.value.id == m_self
                        and nd.test.attr == cb_attr
                    ):
                        nd.test = ast.copy_location(ast.Constant(True), nd.test)
                    elif (
                        isinstance(nd, (ast.If, ast.IfExp))
                        and isinstance(nd.test, ast.UnaryOp)
                        and isinstance(nd.test.op, ast.Not)
                        and isinstance(nd.test.operand, ast.Attribute)
                        and isinstance(nd.test.operand.value, ast.Name)
                        and nd.test.operand.value.id == m_self
                        and nd.test.operand.attr == cb_attr
                    ):
                        nd.test = ast.copy_location(ast.Constant(False), nd.test)
            ast.fix_missing_locations(target_cls)


def _lower_single_owner_cb_lambdas(tree: ast.Module) -> None:
    """Lower `Cls(..., cb=lambda a, c=v: self.m(a, c))` to direct typed owner method calls."""
    from pyfasmc.frontend.compat import _is_stdlib_mod_sym

    user_classes: dict[str, ast.ClassDef] = {
        st.name: st
        for st in tree.body
        if isinstance(st, ast.ClassDef) and not _is_stdlib_mod_sym(st.name)
    }
    if not user_classes:
        return

    # Map each call node constructing a user class to (enclosing_class_name, enclosing_fn_self).
    ctor_sites: dict[str, list[tuple[ast.Call, str, str]]] = {cn: [] for cn in user_classes}
    for owner_name, owner_cls in user_classes.items():
        for mem in owner_cls.body:
            if not isinstance(mem, ast.FunctionDef) or not mem.args.args:
                continue
            self_nm = mem.args.args[0].arg
            for nd in ast.walk(mem):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Name)
                    and nd.func.id in user_classes
                ):
                    ctor_sites[nd.func.id].append((nd, owner_name, self_nm))
    # Also detect constructor calls outside class methods so we bail if any exist.
    outside_ctors: set[str] = set()
    for st in tree.body:
        if isinstance(st, ast.ClassDef) and st.name in user_classes:
            for mem in st.body:
                if not isinstance(mem, ast.FunctionDef):
                    for nd in ast.walk(mem):
                        if (
                            isinstance(nd, ast.Call)
                            and isinstance(nd.func, ast.Name)
                            and nd.func.id in user_classes
                        ):
                            outside_ctors.add(nd.func.id)
        else:
            for nd in ast.walk(st):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Name)
                    and nd.func.id in user_classes
                ):
                    outside_ctors.add(nd.func.id)

    for cls_nm, target_cls in user_classes.items():
        if cls_nm in outside_ctors:
            continue
        sites = ctor_sites[cls_nm]
        if not sites:
            continue
        init_fn = next(
            (m for m in target_cls.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
            None,
        )
        if init_fn is None or len(init_fn.args.args) < 2:
            continue
        t_self = init_fn.args.args[0].arg
        init_params = [a.arg for a in init_fn.args.args[1:]]

        for p_idx, p_name in enumerate(init_params):
            # Find `self.<cb_attr> = <p_name>` in `__init__`.
            assigned_attrs: list[str] = []
            for nd in ast.walk(init_fn):
                if (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Attribute)
                    and isinstance(nd.targets[0].value, ast.Name)
                    and nd.targets[0].value.id == t_self
                    and isinstance(nd.value, ast.Name)
                    and nd.value.id == p_name
                ):
                    assigned_attrs.append(nd.targets[0].attr)
            if len(assigned_attrs) != 1:
                continue
            cb_attr = assigned_attrs[0]

            # Confirm `self.<cb_attr>` is only called or truthiness-tested across `target_cls`.
            call_exprs: list[ast.Call] = []
            allowed_attr_ids: set[int] = set()
            valid_attr = True
            for mem in target_cls.body:
                if not isinstance(mem, ast.FunctionDef):
                    continue
                m_self = mem.args.args[0].arg if mem.args.args else ""
                for nd in ast.walk(mem):
                    if isinstance(nd, ast.Assign) and mem is init_fn:
                        if (
                            len(nd.targets) == 1
                            and isinstance(nd.targets[0], ast.Attribute)
                            and isinstance(nd.targets[0].value, ast.Name)
                            and nd.targets[0].value.id == m_self
                            and nd.targets[0].attr == cb_attr
                            and isinstance(nd.value, ast.Name)
                            and nd.value.id == p_name
                        ):
                            allowed_attr_ids.add(id(nd.targets[0]))
                    elif (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Attribute)
                        and isinstance(nd.func.value, ast.Name)
                        and nd.func.value.id == m_self
                        and nd.func.attr == cb_attr
                        and not nd.keywords
                    ):
                        call_exprs.append(nd)
                        allowed_attr_ids.add(id(nd.func))
                    elif isinstance(nd, (ast.If, ast.IfExp)) and (
                        isinstance(nd.test, ast.Attribute)
                        and isinstance(nd.test.value, ast.Name)
                        and nd.test.value.id == m_self
                        and nd.test.attr == cb_attr
                    ):
                        allowed_attr_ids.add(id(nd.test))
                    elif (
                        isinstance(nd, (ast.If, ast.IfExp))
                        and isinstance(nd.test, ast.UnaryOp)
                        and isinstance(nd.test.op, ast.Not)
                        and isinstance(nd.test.operand, ast.Attribute)
                        and isinstance(nd.test.operand.value, ast.Name)
                        and nd.test.operand.value.id == m_self
                        and nd.test.operand.attr == cb_attr
                    ):
                        allowed_attr_ids.add(id(nd.test.operand))
                for nd in ast.walk(mem):
                    if (
                        isinstance(nd, ast.Attribute)
                        and nd.attr == cb_attr
                        and id(nd) not in allowed_attr_ids
                    ):
                        valid_attr = False
                        break
                if not valid_attr:
                    break
            if not valid_attr or not call_exprs:
                continue

            # Validate every constructor call site supplies a compatible single-owner lambda.
            owner_cls_nm: str | None = None
            target_method: str | None = None
            norm_key: str | None = None
            cap_names: tuple[str, ...] = ()
            free_arity = -1
            body_arg_specs: list[tuple[str, int]] = []
            site_updates: list[tuple[ast.Call, ast.keyword | int, list[ast.expr], str]] = []
            ok_sites = True
            for c_nd, ow_nm, ow_self in sites:
                kw_hit = next((kw for kw in c_nd.keywords if kw.arg == p_name), None)
                loc_ref: ast.keyword | int | None = None
                cb_expr: ast.expr | None = None
                if kw_hit is not None:
                    loc_ref = kw_hit
                    cb_expr = kw_hit.value
                elif p_idx < len(c_nd.args):
                    loc_ref = p_idx
                    cb_expr = c_nd.args[p_idx]
                if loc_ref is None:
                    ok_sites = False
                    break
                cap_defs: list[ast.expr]
                if isinstance(cb_expr, ast.Lambda):
                    la = cb_expr.args
                    if la.posonlyargs or la.vararg or la.kwonlyargs or la.kwarg:
                        ok_sites = False
                        break
                    n_def = len(la.defaults)
                    n_free = len(la.args) - n_def
                    free_p = [a.arg for a in la.args[:n_free]]
                    cap_p = tuple(a.arg for a in la.args[n_free:])
                    body = cb_expr.body
                    if (
                        not isinstance(body, ast.Call)
                        or body.keywords
                        or not isinstance(body.func, ast.Attribute)
                        or not isinstance(body.func.value, ast.Name)
                        or body.func.value.id != ow_self
                    ):
                        ok_sites = False
                        break
                    specs = []
                    for ba in body.args:
                        if not isinstance(ba, ast.Name):
                            ok_sites = False
                            break
                        if ba.id in free_p:
                            specs.append(("free", free_p.index(ba.id)))
                        elif ba.id in cap_p:
                            specs.append(("cap", cap_p.index(ba.id)))
                        else:
                            ok_sites = False
                            break
                    if not ok_sites:
                        break
                    meth_nm = body.func.attr
                    cap_defs = list(la.defaults)
                elif (
                    isinstance(cb_expr, ast.Attribute)
                    and isinstance(cb_expr.value, ast.Name)
                    and cb_expr.value.id == ow_self
                    and any(
                        isinstance(om, ast.FunctionDef) and om.name == cb_expr.attr
                        for om in user_classes[ow_nm].body
                    )
                    and len({len(ce.args) for ce in call_exprs}) == 1
                ):
                    n_free = len(call_exprs[0].args)
                    cap_p = ()
                    specs = [("free", i) for i in range(n_free)]
                    meth_nm = cb_expr.attr
                    cap_defs = []
                else:
                    ok_sites = False
                    break
                sig_key = f"{ow_nm}.{meth_nm}|{n_free}|{cap_p}|{specs}"
                if owner_cls_nm is None:
                    owner_cls_nm = ow_nm
                    target_method = meth_nm
                    norm_key = sig_key
                    cap_names = cap_p
                    free_arity = n_free
                    body_arg_specs = specs
                elif sig_key != norm_key:
                    ok_sites = False
                    break
                site_updates.append((c_nd, loc_ref, cap_defs, ow_self))

            if (
                not ok_sites
                or owner_cls_nm is None
                or target_method is None
                or any(len(ce.args) != free_arity for ce in call_exprs)
            ):
                continue

            # Rewrite `__init__` signature & body, call sites, and invocation sites.
            cap_param_names = [f"_cb_{cb_attr}_{cn}" for cn in cap_names]
            cap_attr_names = [f"{cb_attr}_{cn}" for cn in cap_names]
            init_fn.args.args[p_idx + 1].annotation = ast.Name(owner_cls_nm, ast.Load())
            owner_cls_nd = next(
                (
                    s
                    for s in tree.body
                    if isinstance(s, ast.ClassDef) and s.name == owner_cls_nm
                ),
                None,
            )
            target_m_nd = (
                next(
                    (
                        m
                        for m in owner_cls_nd.body
                        if isinstance(m, ast.FunctionDef) and m.name == target_method
                    ),
                    None,
                )
                if owner_cls_nd is not None
                else None
            )
            cap_ann_map: dict[int, ast.expr] = {}
            if target_m_nd is not None:
                for pos_i, (spec_k, spec_idx) in enumerate(body_arg_specs):
                    if spec_k == "cap" and pos_i + 1 < len(target_m_nd.args.args):
                        m_ann = target_m_nd.args.args[pos_i + 1].annotation
                        if m_ann is not None:
                            cap_ann_map[spec_idx] = copy.deepcopy(m_ann)
            has_defs = bool(init_fn.args.defaults)
            for c_i, cp_nm in enumerate(cap_param_names):
                cp_ann = cap_ann_map.get(c_i)
                if cp_ann is not None and has_defs:
                    cp_ann = ast.BinOp(
                        left=cp_ann, op=ast.BitOr(), right=ast.Constant(value=None)
                    )
                init_fn.args.args.append(ast.arg(arg=cp_nm, annotation=cp_ann))
                if has_defs:
                    init_fn.args.defaults.append(ast.Constant(value=None))
            # Insert `self.<cb_attr>_<cn> = _cb_<cb_attr>_<cn>` right after `self.<cb_attr> = ...`.
            new_init_body: list[ast.stmt] = []
            for st in init_fn.body:
                new_init_body.append(st)
                if (
                    isinstance(st, ast.Assign)
                    and len(st.targets) == 1
                    and isinstance(st.targets[0], ast.Attribute)
                    and st.targets[0].attr == cb_attr
                ):
                    for ca_nm, cp_nm in zip(cap_attr_names, cap_param_names, strict=True):
                        new_init_body.append(
                            ast.Assign(
                                targets=[
                                    ast.Attribute(
                                        ast.Name(t_self, ast.Load()), ca_nm, ast.Store()
                                    )
                                ],
                                value=ast.Name(cp_nm, ast.Load()),
                            )
                        )
            init_fn.body = new_init_body

            for c_nd, loc_ref, cap_defs, ow_self in site_updates:
                owner_ref = ast.Name(ow_self, ast.Load())
                if isinstance(loc_ref, ast.keyword):
                    loc_ref.value = owner_ref
                else:
                    c_nd.args[loc_ref] = owner_ref
                for cp_nm, dv in zip(cap_param_names, cap_defs, strict=True):
                    c_nd.keywords.append(ast.keyword(arg=cp_nm, value=dv))
                ast.fix_missing_locations(c_nd)

            for ce in call_exprs:
                assert isinstance(ce.func, ast.Attribute)
                recv_val = ce.func.value
                orig_call_args = list(ce.args)
                rebuilt_args: list[ast.expr] = []
                for kind, idx_a in body_arg_specs:
                    if kind == "free":
                        rebuilt_args.append(copy.deepcopy(orig_call_args[idx_a]))
                    else:
                        rebuilt_args.append(
                            ast.Attribute(
                                copy.deepcopy(recv_val), cap_attr_names[idx_a], ast.Load()
                            )
                        )
                ce.func = ast.Attribute(
                    ast.Attribute(copy.deepcopy(recv_val), cb_attr, ast.Load()),
                    target_method,
                    ast.Load(),
                )
                ce.args = rebuilt_args
                ast.fix_missing_locations(ce)

            ast.fix_missing_locations(target_cls)


def _is_nullary_void_callable(ann: ast.expr | None) -> bool:
    """True for `Callable[[], None]` (or `typing.Callable[[], None]`)."""
    if not isinstance(ann, ast.Subscript):
        return False
    is_cb = (isinstance(ann.value, ast.Name) and ann.value.id == "Callable") or (
        isinstance(ann.value, ast.Attribute) and ann.value.attr == "Callable"
    )
    if not is_cb or not isinstance(ann.slice, ast.Tuple) or len(ann.slice.elts) != 2:
        return False
    params_e, ret_e = ann.slice.elts
    return (
        isinstance(params_e, ast.List)
        and len(params_e.elts) == 0
        and isinstance(ret_e, ast.Constant)
        and ret_e.value is None
    )


def _is_list_of_nullary_callable(ann: ast.expr | None) -> bool:
    """True for `list[Callable[[], None]]` or `List[Callable[[], None]]`."""
    return (
        isinstance(ann, ast.Subscript)
        and isinstance(ann.value, ast.Name)
        and ann.value.id in ("list", "List")
        and _is_nullary_void_callable(ann.slice)
    )


def _is_self_attr(expr: ast.expr, attr: str) -> bool:
    return (
        isinstance(expr, ast.Attribute)
        and isinstance(expr.value, ast.Name)
        and expr.value.id == "self"
        and expr.attr == attr
    )


def _lower_nullary_listener_lists(tree: ast.Module) -> None:
    """Defunctionalize `self.<listeners>: list[Callable[[], None]]` bound-method registries."""
    class_defs = {st.name: st for st in tree.body if isinstance(st, ast.ClassDef)}
    if not class_defs:
        return

    # Map `self.attr` / local var -> class name from simple `x = Cls(...)` constructors.
    self_attr_cls: dict[tuple[str, str], str] = {}
    for cls in class_defs.values():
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
                    and nd.value.func.id in class_defs
                ):
                    self_attr_cls[(cls.name, nd.targets[0].attr)] = nd.value.func.id

    def _resolve_owner_cls(
        expr: ast.expr, enc_cls: str | None, local_cls: dict[str, str]
    ) -> str | None:
        if isinstance(expr, ast.Name):
            if expr.id == "self" and enc_cls is not None:
                return enc_cls
            return local_cls.get(expr.id)
        if (
            isinstance(expr, ast.Attribute)
            and isinstance(expr.value, ast.Name)
            and expr.value.id == "self"
            and enc_cls is not None
        ):
            return self_attr_cls.get((enc_cls, expr.attr))
        return None

    def _local_ctor_map(fn: ast.FunctionDef) -> dict[str, str]:
        lmap: dict[str, str] = {}
        for nd in ast.walk(fn):
            if (
                isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Name)
                and isinstance(nd.value, ast.Call)
                and isinstance(nd.value.func, ast.Name)
                and nd.value.func.id in class_defs
            ):
                lmap[nd.targets[0].id] = nd.value.func.id
        return lmap

    def _build_listener_dispatch(
        obj_name: str, id_name: str, methods: list[str]
    ) -> list[ast.stmt]:
        if len(methods) == 1:
            return [
                ast.Expr(
                    ast.Call(
                        func=ast.Attribute(ast.Name(obj_name, ast.Load()), methods[0], ast.Load()),
                        args=[],
                        keywords=[],
                    )
                )
            ]
        stmts: list[ast.stmt] = []
        cur_if: ast.If | None = None
        for idx, m_nm in enumerate(methods):
            call_st: ast.stmt = ast.Expr(
                ast.Call(
                    func=ast.Attribute(ast.Name(obj_name, ast.Load()), m_nm, ast.Load()),
                    args=[],
                    keywords=[],
                )
            )
            if idx == len(methods) - 1 and cur_if is not None:
                cur_if.orelse = [call_st]
            else:
                br = ast.If(
                    test=ast.Compare(
                        left=ast.Name(id_name, ast.Load()),
                        ops=[ast.Eq()],
                        comparators=[ast.Constant(idx)],
                    ),
                    body=[call_st],
                    orelse=[],
                )
                if cur_if is None:
                    stmts.append(br)
                else:
                    cur_if.orelse = [br]
                cur_if = br
        return stmts

    def _match_add_or_rem(
        fn: ast.FunctionDef, field_nm: str, op_nm: str
    ) -> str | None:
        if (
            len(fn.args.args) != 2
            or fn.args.posonlyargs
            or fn.args.vararg
            or fn.args.kwonlyargs
            or fn.args.kwarg
            or fn.args.defaults
        ):
            return None
        p_arg = fn.args.args[1]
        if not _is_nullary_void_callable(p_arg.annotation):
            return None
        p_nm = p_arg.arg
        body = [
            s
            for s in fn.body
            if not (
                isinstance(s, ast.Expr)
                and isinstance(s.value, ast.Constant)
                and isinstance(s.value.value, str)
            )
        ]
        if len(body) != 1:
            return None
        only = body[0]

        def _is_op_call(st: ast.stmt) -> bool:
            return (
                isinstance(st, ast.Expr)
                and isinstance(st.value, ast.Call)
                and isinstance(st.value.func, ast.Attribute)
                and _is_self_attr(st.value.func.value, field_nm)
                and st.value.func.attr == op_nm
                and len(st.value.args) == 1
                and not st.value.keywords
                and isinstance(st.value.args[0], ast.Name)
                and st.value.args[0].id == p_nm
            )

        if _is_op_call(only):
            return p_nm
        if (
            isinstance(only, ast.If)
            and not only.orelse
            and len(only.body) == 1
            and _is_op_call(only.body[0])
            and isinstance(only.test, ast.Compare)
            and len(only.test.ops) == 1
            and len(only.test.comparators) == 1
            and isinstance(only.test.left, ast.Name)
            and only.test.left.id == p_nm
            and _is_self_attr(only.test.comparators[0], field_nm)
            and (
                (op_nm == "append" and isinstance(only.test.ops[0], ast.NotIn))
                or (op_nm == "remove" and isinstance(only.test.ops[0], ast.In))
            )
        ):
            return p_nm
        return None

    for cls_def in class_defs.values():
        # 1. Discover `self.<field>: list[Callable[[], None]] = []` declarations.
        cand_fields: dict[str, tuple[ast.FunctionDef, ast.AnnAssign]] = {}
        for m in cls_def.body:
            if not isinstance(m, ast.FunctionDef):
                continue
            for st in m.body:
                if (
                    isinstance(st, ast.AnnAssign)
                    and isinstance(st.target, ast.Attribute)
                    and isinstance(st.target.value, ast.Name)
                    and st.target.value.id == "self"
                    and _is_list_of_nullary_callable(st.annotation)
                    and isinstance(st.value, ast.List)
                    and not st.value.elts
                ):
                    cand_fields[st.target.attr] = (m, st)

        for field_nm, (init_fn, field_stmt) in cand_fields.items():
            ids_field = f"{field_nm}_ids"
            add_methods: list[tuple[ast.FunctionDef, str]] = []
            rem_methods: list[tuple[ast.FunctionDef, str]] = []
            notify_loops: list[tuple[ast.FunctionDef, ast.For, str]] = []
            bad_use = False
            for m in cls_def.body:
                if not isinstance(m, ast.FunctionDef):
                    continue
                if m is init_fn:
                    continue
                ap = _match_add_or_rem(m, field_nm, "append")
                if ap is not None:
                    add_methods.append((m, ap))
                    continue
                rp = _match_add_or_rem(m, field_nm, "remove")
                if rp is not None:
                    rem_methods.append((m, rp))
                    continue
                for nd in ast.walk(m):
                    if isinstance(nd, ast.For) and isinstance(nd.target, ast.Name):
                        it = nd.iter
                        is_copy_iter = (
                            isinstance(it, ast.Call)
                            and isinstance(it.func, ast.Name)
                            and it.func.id == "list"
                            and len(it.args) == 1
                            and not it.keywords
                            and _is_self_attr(it.args[0], field_nm)
                        )
                        if is_copy_iter or _is_self_attr(it, field_nm):
                            lvar = nd.target.id
                            c_ids = {
                                id(sub.func)
                                for sub in ast.walk(nd)
                                if isinstance(sub, ast.Call)
                                and isinstance(sub.func, ast.Name)
                                and sub.func.id == lvar
                                and not sub.args
                                and not sub.keywords
                            }
                            if not c_ids:
                                bad_use = True
                                break
                            if any(
                                isinstance(sub, ast.Name)
                                and sub.id == lvar
                                and isinstance(sub.ctx, ast.Load)
                                and id(sub) not in c_ids
                                for sub in ast.walk(nd)
                            ):
                                bad_use = True
                                break
                            notify_loops.append((m, nd, lvar))
                if bad_use:
                    break
            if bad_use or not add_methods or not notify_loops:
                continue

            # Ensure no other unrewritten reference to `self.<field>` exists in `cls_def`.
            allowed_field_refs: set[int] = {id(field_stmt.target)}
            for m, _ in (*add_methods, *rem_methods):
                for sub in ast.walk(m):
                    if isinstance(sub, ast.Attribute) and _is_self_attr(sub, field_nm):
                        allowed_field_refs.add(id(sub))
            for _m, lp, _lv in notify_loops:
                for sub in ast.walk(lp.iter):
                    if isinstance(sub, ast.Attribute) and _is_self_attr(sub, field_nm):
                        allowed_field_refs.add(id(sub))
            for m in cls_def.body:
                if not isinstance(m, ast.FunctionDef):
                    continue
                for sub in ast.walk(m):
                    if (
                        isinstance(sub, ast.Attribute)
                        and _is_self_attr(sub, field_nm)
                        and id(sub) not in allowed_field_refs
                    ):
                        # `len(self.<field>)` remains valid on `list[OwnerCls]`.
                        bad_use = True
                        break
                if bad_use:
                    break
            if bad_use:
                continue

            mut_names = {m.name for m, _ in (*add_methods, *rem_methods)}
            call_sites: list[tuple[ast.Call, ast.expr, str]] = []
            owner_cls_name: str | None = None
            site_ok = True

            def _scan_sites(
                stmts: list[ast.stmt],
                enc_cls: str | None,
                lmap: dict[str, str],
                *,
                m_names: set[str] = mut_names,
                c_sites: list[tuple[ast.Call, ast.expr, str]] = call_sites,
            ) -> None:
                nonlocal owner_cls_name, site_ok
                for st in stmts:
                    for nd in ast.walk(st):
                        if not (
                            isinstance(nd, ast.Call)
                            and isinstance(nd.func, ast.Attribute)
                            and nd.func.attr in m_names
                            and len(nd.args) == 1
                            and not nd.keywords
                        ):
                            continue
                        arg0 = nd.args[0]
                        if not isinstance(arg0, ast.Attribute):
                            site_ok = False
                            return
                        ocls = _resolve_owner_cls(arg0.value, enc_cls, lmap)
                        if ocls is None or ocls not in class_defs:
                            site_ok = False
                            return
                        if not any(
                            isinstance(cm, ast.FunctionDef) and cm.name == arg0.attr
                            for cm in class_defs[ocls].body
                        ):
                            site_ok = False
                            return
                        if owner_cls_name is None:
                            owner_cls_name = ocls
                        elif owner_cls_name != ocls:
                            site_ok = False
                            return
                        c_sites.append((nd, arg0.value, arg0.attr))

            for top_st in tree.body:
                if isinstance(top_st, ast.ClassDef):
                    for cm in top_st.body:
                        if isinstance(cm, ast.FunctionDef):
                            _scan_sites(cm.body, top_st.name, _local_ctor_map(cm))
                elif isinstance(top_st, ast.FunctionDef):
                    _scan_sites(top_st.body, None, _local_ctor_map(top_st))
                else:
                    _scan_sites([top_st], None, {})
                if not site_ok:
                    break
            if not site_ok or owner_cls_name is None or not call_sites:
                continue

            ordered_methods: list[str] = []
            meth_to_id: dict[str, int] = {}
            for _c, _ow, m_nm in call_sites:
                if m_nm not in meth_to_id:
                    meth_to_id[m_nm] = len(ordered_methods)
                    ordered_methods.append(m_nm)

            # Rewrite field declaration and insert parallel ID list.
            field_stmt.annotation = ast.Subscript(
                value=ast.Name("list", ast.Load()),
                slice=ast.Name(owner_cls_name, ast.Load()),
                ctx=ast.Load(),
            )
            ids_stmt = ast.AnnAssign(
                target=ast.Attribute(ast.Name("self", ast.Load()), ids_field, ast.Store()),
                annotation=ast.Subscript(
                    value=ast.Name("list", ast.Load()),
                    slice=ast.Name("int", ast.Load()),
                    ctx=ast.Load(),
                ),
                value=ast.List(elts=[], ctx=ast.Load()),
                simple=0,
            )
            ast.copy_location(ids_stmt, field_stmt)
            idx_f = init_fn.body.index(field_stmt)
            init_fn.body.insert(idx_f + 1, ids_stmt)

            # Rewrite `add` methods.
            for m, p_nm in add_methods:
                m.args.args[1].annotation = ast.Name(owner_cls_name, ast.Load())
                m.args.args.append(
                    ast.arg(arg="_cb_id", annotation=ast.Name("int", ast.Load()))
                )
                m.body = [
                    ast.Assign(
                        targets=[ast.Name("_l_found", ast.Store())],
                        value=ast.Constant(False),
                    ),
                    ast.For(
                        target=ast.Name("_li", ast.Store()),
                        iter=ast.Call(
                            func=ast.Name("range", ast.Load()),
                            args=[
                                ast.Call(
                                    func=ast.Name("len", ast.Load()),
                                    args=[
                                        ast.Attribute(
                                            ast.Name("self", ast.Load()), field_nm, ast.Load()
                                        )
                                    ],
                                    keywords=[],
                                )
                            ],
                            keywords=[],
                        ),
                        body=[
                            ast.If(
                                test=ast.BoolOp(
                                    op=ast.And(),
                                    values=[
                                        ast.Compare(
                                            left=ast.Subscript(
                                                value=ast.Attribute(
                                                    ast.Name("self", ast.Load()),
                                                    field_nm,
                                                    ast.Load(),
                                                ),
                                                slice=ast.Name("_li", ast.Load()),
                                                ctx=ast.Load(),
                                            ),
                                            ops=[ast.Is()],
                                            comparators=[ast.Name(p_nm, ast.Load())],
                                        ),
                                        ast.Compare(
                                            left=ast.Subscript(
                                                value=ast.Attribute(
                                                    ast.Name("self", ast.Load()),
                                                    ids_field,
                                                    ast.Load(),
                                                ),
                                                slice=ast.Name("_li", ast.Load()),
                                                ctx=ast.Load(),
                                            ),
                                            ops=[ast.Eq()],
                                            comparators=[ast.Name("_cb_id", ast.Load())],
                                        ),
                                    ],
                                ),
                                body=[
                                    ast.Assign(
                                        targets=[ast.Name("_l_found", ast.Store())],
                                        value=ast.Constant(True),
                                    ),
                                    ast.Break(),
                                ],
                                orelse=[],
                            )
                        ],
                        orelse=[],
                    ),
                    ast.If(
                        test=ast.UnaryOp(
                            op=ast.Not(), operand=ast.Name("_l_found", ast.Load())
                        ),
                        body=[
                            ast.Expr(
                                ast.Call(
                                    func=ast.Attribute(
                                        ast.Attribute(
                                            ast.Name("self", ast.Load()), field_nm, ast.Load()
                                        ),
                                        "append",
                                        ast.Load(),
                                    ),
                                    args=[ast.Name(p_nm, ast.Load())],
                                    keywords=[],
                                )
                            ),
                            ast.Expr(
                                ast.Call(
                                    func=ast.Attribute(
                                        ast.Attribute(
                                            ast.Name("self", ast.Load()), ids_field, ast.Load()
                                        ),
                                        "append",
                                        ast.Load(),
                                    ),
                                    args=[ast.Name("_cb_id", ast.Load())],
                                    keywords=[],
                                )
                            ),
                        ],
                        orelse=[],
                    ),
                ]
                ast.fix_missing_locations(m)

            # Rewrite `remove` methods.
            for m, p_nm in rem_methods:
                m.args.args[1].annotation = ast.Name(owner_cls_name, ast.Load())
                m.args.args.append(
                    ast.arg(arg="_cb_id", annotation=ast.Name("int", ast.Load()))
                )
                m.body = [
                    ast.For(
                        target=ast.Name("_li", ast.Store()),
                        iter=ast.Call(
                            func=ast.Name("range", ast.Load()),
                            args=[
                                ast.Call(
                                    func=ast.Name("len", ast.Load()),
                                    args=[
                                        ast.Attribute(
                                            ast.Name("self", ast.Load()), field_nm, ast.Load()
                                        )
                                    ],
                                    keywords=[],
                                )
                            ],
                            keywords=[],
                        ),
                        body=[
                            ast.If(
                                test=ast.BoolOp(
                                    op=ast.And(),
                                    values=[
                                        ast.Compare(
                                            left=ast.Subscript(
                                                value=ast.Attribute(
                                                    ast.Name("self", ast.Load()),
                                                    field_nm,
                                                    ast.Load(),
                                                ),
                                                slice=ast.Name("_li", ast.Load()),
                                                ctx=ast.Load(),
                                            ),
                                            ops=[ast.Is()],
                                            comparators=[ast.Name(p_nm, ast.Load())],
                                        ),
                                        ast.Compare(
                                            left=ast.Subscript(
                                                value=ast.Attribute(
                                                    ast.Name("self", ast.Load()),
                                                    ids_field,
                                                    ast.Load(),
                                                ),
                                                slice=ast.Name("_li", ast.Load()),
                                                ctx=ast.Load(),
                                            ),
                                            ops=[ast.Eq()],
                                            comparators=[ast.Name("_cb_id", ast.Load())],
                                        ),
                                    ],
                                ),
                                body=[
                                    ast.Expr(
                                        ast.Call(
                                            func=ast.Attribute(
                                                ast.Attribute(
                                                    ast.Name("self", ast.Load()),
                                                    field_nm,
                                                    ast.Load(),
                                                ),
                                                "pop",
                                                ast.Load(),
                                            ),
                                            args=[ast.Name("_li", ast.Load())],
                                            keywords=[],
                                        )
                                    ),
                                    ast.Expr(
                                        ast.Call(
                                            func=ast.Attribute(
                                                ast.Attribute(
                                                    ast.Name("self", ast.Load()),
                                                    ids_field,
                                                    ast.Load(),
                                                ),
                                                "pop",
                                                ast.Load(),
                                            ),
                                            args=[ast.Name("_li", ast.Load())],
                                            keywords=[],
                                        )
                                    ),
                                    ast.Break(),
                                ],
                                orelse=[],
                            )
                        ],
                        orelse=[],
                    )
                ]
                ast.fix_missing_locations(m)

            # Rewrite notify loops.
            for m, lp, lvar in notify_loops:

                class _CallRw(ast.NodeTransformer):
                    def __init__(self, target_v: str, meths: list[str]) -> None:
                        self._v = target_v
                        self._meths = meths

                    def visit_Expr(self, node: ast.Expr) -> ast.AST:
                        if (
                            isinstance(node.value, ast.Call)
                            and isinstance(node.value.func, ast.Name)
                            and node.value.func.id == self._v
                            and not node.value.args
                            and not node.value.keywords
                        ):
                            disp = _build_listener_dispatch(self._v, "_lid", self._meths)
                            if len(disp) == 1:
                                return ast.copy_location(disp[0], node)
                            return ast.copy_location(
                                ast.If(test=ast.Constant(True), body=disp, orelse=[]), node
                            )
                        return self.generic_visit(node)

                rw_lp = _CallRw(lvar, ordered_methods)
                new_lp_body: list[ast.stmt] = [
                    ast.Assign(
                        targets=[ast.Name(lvar, ast.Store())],
                        value=ast.Subscript(
                            value=ast.Name("_l_objs", ast.Load()),
                            slice=ast.Name("_li", ast.Load()),
                            ctx=ast.Load(),
                        ),
                    ),
                    ast.Assign(
                        targets=[ast.Name("_lid", ast.Store())],
                        value=ast.Subscript(
                            value=ast.Name("_l_ids", ast.Load()),
                            slice=ast.Name("_li", ast.Load()),
                            ctx=ast.Load(),
                        ),
                    ),
                ]
                for b_st in lp.body:
                    new_lp_body.append(rw_lp.visit(b_st))
                snap_stmts: list[ast.stmt] = [
                    ast.Assign(
                        targets=[ast.Name("_l_objs", ast.Store())],
                        value=ast.Call(
                            func=ast.Attribute(
                                ast.Attribute(ast.Name("self", ast.Load()), field_nm, ast.Load()),
                                "copy",
                                ast.Load(),
                            ),
                            args=[],
                            keywords=[],
                        ),
                    ),
                    ast.Assign(
                        targets=[ast.Name("_l_ids", ast.Store())],
                        value=ast.Call(
                            func=ast.Attribute(
                                ast.Attribute(ast.Name("self", ast.Load()), ids_field, ast.Load()),
                                "copy",
                                ast.Load(),
                            ),
                            args=[],
                            keywords=[],
                        ),
                    ),
                    ast.For(
                        target=ast.Name("_li", ast.Store()),
                        iter=ast.Call(
                            func=ast.Name("range", ast.Load()),
                            args=[
                                ast.Call(
                                    func=ast.Name("len", ast.Load()),
                                    args=[ast.Name("_l_objs", ast.Load())],
                                    keywords=[],
                                )
                            ],
                            keywords=[],
                        ),
                        body=new_lp_body,
                        orelse=lp.orelse,
                    ),
                ]
                # Splice snapshot + loop in place of `lp`.
                for par in ast.walk(m):
                    for attr_b in ("body", "orelse", "finalbody"):
                        lst_b = getattr(par, attr_b, None)
                        if isinstance(lst_b, list) and lp in lst_b:
                            pos = lst_b.index(lp)
                            lst_b[pos : pos + 1] = snap_stmts
                            break
                ast.fix_missing_locations(m)

            # Rewrite call sites `<recv>.add_listener(<owner>.<meth>)` -> `(owner, id)`.
            for call_nd, owner_expr, m_nm in call_sites:
                call_nd.args = [owner_expr, ast.Constant(meth_to_id[m_nm])]
                ast.fix_missing_locations(call_nd)


def _lower_re_sub_callbacks(tree: ast.Module) -> None:
    """Lower `re.sub(pat, cb, text[, count][, flags])` into a typed `finditer` loop."""
    top_fns: set[str] = {s.name for s in tree.body if isinstance(s, ast.FunctionDef)}
    counter = 0

    def _expand_call(
        call: ast.Call, local_fns: set[str]
    ) -> tuple[list[ast.stmt], ast.expr] | None:
        nonlocal counter
        finditer_fn = _match_re_sub_call(call)
        is_pat_method = False
        if finditer_fn is None:
            if (
                isinstance(call.func, ast.Attribute)
                and call.func.attr == "sub"
                and 2 <= len(call.args) <= 3
                and not any(isinstance(a, ast.Starred) for a in call.args)
                and not any(kw.arg != "count" for kw in call.keywords)
            ):
                finditer_fn = ast.Attribute(
                    copy.deepcopy(call.func.value), "finditer", ast.Load()
                )
                is_pat_method = True
            else:
                return None
        else:
            if len(call.args) < 3 or len(call.args) > 5:
                return None
            if any(isinstance(a, ast.Starred) for a in call.args):
                return None
            if any(kw.arg not in ("count", "flags") for kw in call.keywords):
                return None
        cb_node = call.args[0] if is_pat_method else call.args[1]
        inlined_lam_expr: ast.expr | None = None
        if isinstance(cb_node, ast.Name):
            if cb_node.id not in local_fns and cb_node.id not in top_fns:
                return None
        elif (
            isinstance(cb_node, ast.Lambda)
            and len(cb_node.args.args) == 1
            and not cb_node.args.posonlyargs
            and not cb_node.args.kwonlyargs
            and cb_node.args.vararg is None
            and cb_node.args.kwarg is None
        ):
            inlined_lam_expr = copy.deepcopy(cb_node.body)
            lam_param = cb_node.args.args[0].arg
        else:
            return None
        pat_expr: ast.expr | None = None if is_pat_method else call.args[0]
        txt_expr = call.args[1] if is_pat_method else call.args[2]
        if is_pat_method:
            count_expr: ast.expr | None = call.args[2] if len(call.args) >= 3 else None
            flags_expr: ast.expr | None = None
        else:
            count_expr = call.args[3] if len(call.args) >= 4 else None
            flags_expr = call.args[4] if len(call.args) >= 5 else None
        for kw in call.keywords:
            if kw.arg == "count":
                count_expr = kw.value
            elif kw.arg == "flags":
                flags_expr = kw.value

        counter += 1
        tag = f"_rsub{counter}"
        t_txt = f"{tag}_t"
        t_parts = f"{tag}_p"
        t_pos = f"{tag}_i"
        t_m = f"{tag}_m"
        t_n = f"{tag}_n"
        t_cnt = f"{tag}_c"

        fi_args: list[ast.expr] = (
            [ast.Name(t_txt, ast.Load())]
            if pat_expr is None
            else [pat_expr, ast.Name(t_txt, ast.Load())]
        )
        if flags_expr is not None:
            fi_args.append(flags_expr)

        loop_body: list[ast.stmt] = []
        if count_expr is not None:
            loop_body.append(
                ast.If(
                    test=ast.BoolOp(
                        op=ast.And(),
                        values=[
                            ast.Compare(
                                left=ast.Name(t_cnt, ast.Load()),
                                ops=[ast.Gt()],
                                comparators=[ast.Constant(0)],
                            ),
                            ast.Compare(
                                left=ast.Name(t_n, ast.Load()),
                                ops=[ast.GtE()],
                                comparators=[ast.Name(t_cnt, ast.Load())],
                            ),
                        ],
                    ),
                    body=[ast.Break()],
                    orelse=[],
                )
            )
        if inlined_lam_expr is not None:
            class _RenMatchArg(ast.NodeTransformer):
                def __init__(self, old_nm: str, new_nm: str) -> None:
                    self._old = old_nm
                    self._new = new_nm

                def visit_Name(self, node: ast.Name) -> ast.AST:
                    if node.id == self._old:
                        return ast.copy_location(ast.Name(self._new, node.ctx), node)
                    return node

            repl_expr: ast.expr = _RenMatchArg(lam_param, t_m).visit(inlined_lam_expr)
        else:
            assert isinstance(cb_node, ast.Name)
            repl_expr = ast.Call(
                func=ast.Name(cb_node.id, ast.Load()),
                args=[ast.Name(t_m, ast.Load())],
                keywords=[],
            )
        loop_body.extend(
            [
                ast.Expr(
                    ast.Call(
                        func=ast.Attribute(ast.Name(t_parts, ast.Load()), "append", ast.Load()),
                        args=[
                            ast.Subscript(
                                value=ast.Name(t_txt, ast.Load()),
                                slice=ast.Slice(
                                    lower=ast.Name(t_pos, ast.Load()),
                                    upper=ast.Call(
                                        func=ast.Attribute(
                                            ast.Name(t_m, ast.Load()), "start", ast.Load()
                                        ),
                                        args=[ast.Constant(0)],
                                        keywords=[],
                                    ),
                                    step=None,
                                ),
                                ctx=ast.Load(),
                            )
                        ],
                        keywords=[],
                    )
                ),
                ast.Expr(
                    ast.Call(
                        func=ast.Attribute(ast.Name(t_parts, ast.Load()), "append", ast.Load()),
                        args=[repl_expr],
                        keywords=[],
                    )
                ),
                ast.Assign(
                    targets=[ast.Name(t_pos, ast.Store())],
                    value=ast.Call(
                        func=ast.Attribute(ast.Name(t_m, ast.Load()), "end", ast.Load()),
                        args=[ast.Constant(0)],
                        keywords=[],
                    ),
                ),
            ]
        )
        if count_expr is not None:
            loop_body.append(
                ast.AugAssign(
                    target=ast.Name(t_n, ast.Store()),
                    op=ast.Add(),
                    value=ast.Constant(1),
                )
            )

        stmts: list[ast.stmt] = [
            ast.AnnAssign(
                target=ast.Name(t_txt, ast.Store()),
                annotation=ast.Name("str", ast.Load()),
                value=txt_expr,
                simple=1,
            ),
            ast.AnnAssign(
                target=ast.Name(t_parts, ast.Store()),
                annotation=ast.Subscript(
                    ast.Name("list", ast.Load()), ast.Name("str", ast.Load()), ast.Load()
                ),
                value=ast.List(elts=[], ctx=ast.Load()),
                simple=1,
            ),
            ast.AnnAssign(
                target=ast.Name(t_pos, ast.Store()),
                annotation=ast.Name("int", ast.Load()),
                value=ast.Constant(0),
                simple=1,
            ),
        ]
        if count_expr is not None:
            stmts.append(
                ast.AnnAssign(
                    target=ast.Name(t_cnt, ast.Store()),
                    annotation=ast.Name("int", ast.Load()),
                    value=count_expr,
                    simple=1,
                )
            )
            stmts.append(
                ast.AnnAssign(
                    target=ast.Name(t_n, ast.Store()),
                    annotation=ast.Name("int", ast.Load()),
                    value=ast.Constant(0),
                    simple=1,
                )
            )
        stmts.append(
            ast.For(
                target=ast.Name(t_m, ast.Store()),
                iter=ast.Call(func=finditer_fn, args=fi_args, keywords=[]),
                body=loop_body,
                orelse=[],
            )
        )
        stmts.append(
            ast.Expr(
                ast.Call(
                    func=ast.Attribute(ast.Name(t_parts, ast.Load()), "append", ast.Load()),
                    args=[
                        ast.Subscript(
                            value=ast.Name(t_txt, ast.Load()),
                            slice=ast.Slice(
                                lower=ast.Name(t_pos, ast.Load()), upper=None, step=None
                            ),
                            ctx=ast.Load(),
                        )
                    ],
                    keywords=[],
                )
            )
        )
        joined = ast.Call(
            func=ast.Attribute(ast.Constant(""), "join", ast.Load()),
            args=[ast.Name(t_parts, ast.Load())],
            keywords=[],
        )
        for s in stmts:
            ast.copy_location(s, call)
            ast.fix_missing_locations(s)
        ast.copy_location(joined, call)
        ast.fix_missing_locations(joined)
        return stmts, joined

    def _walk_body(stmts: list[ast.stmt], local_fns: set[str]) -> list[ast.stmt]:
        seen = set(local_fns)
        out: list[ast.stmt] = []
        for st in stmts:
            if isinstance(st, ast.FunctionDef):
                seen.add(st.name)
                st.body = _walk_body(st.body, seen)
                out.append(st)
                continue
            if isinstance(st, ast.Assign) and isinstance(st.value, ast.Call):
                exp = _expand_call(st.value, seen)
                if exp is not None:
                    pre, joined = exp
                    st.value = joined
                    out.extend(pre)
                    out.append(st)
                    continue
            if isinstance(st, ast.AnnAssign) and isinstance(st.value, ast.Call):
                exp = _expand_call(st.value, seen)
                if exp is not None:
                    pre, joined = exp
                    st.value = joined
                    out.extend(pre)
                    out.append(st)
                    continue
            if isinstance(st, ast.Return) and isinstance(st.value, ast.Call):
                exp = _expand_call(st.value, seen)
                if exp is not None:
                    pre, joined = exp
                    st.value = joined
                    out.extend(pre)
                    out.append(st)
                    continue
            if isinstance(st, (ast.If, ast.For, ast.While)):
                st.body = _walk_body(st.body, seen)
                st.orelse = _walk_body(st.orelse, seen)
            elif isinstance(st, ast.With):
                st.body = _walk_body(st.body, seen)
            elif isinstance(st, ast.Try):
                st.body = _walk_body(st.body, seen)
                for h in st.handlers:
                    h.body = _walk_body(h.body, seen)
                st.orelse = _walk_body(st.orelse, seen)
                st.finalbody = _walk_body(st.finalbody, seen)
            out.append(st)
        return out

    tree.body = _walk_body(tree.body, set())
    for st in tree.body:
        if isinstance(st, ast.ClassDef):
            st.body = _walk_body(st.body, set())


def _defunctionalize_method_dispatch_dicts(tree: ast.Module) -> None:
    """Lower `self._tbl = self._build()` dicts mapping string keys to lambdas/bound methods."""

    def _is_callable_dict_ann(ann: ast.expr | None) -> bool:
        if (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and ann.value.id == "dict"
            and isinstance(ann.slice, ast.Tuple)
            and len(ann.slice.elts) == 2
            and isinstance(ann.slice.elts[0], ast.Name)
            and ann.slice.elts[0].id == "str"
        ):
            vt = ann.slice.elts[1]
            if isinstance(vt, ast.Name) and vt.id == "Callable":
                return True
            if (
                isinstance(vt, ast.Subscript)
                and isinstance(vt.value, ast.Name)
                and vt.value.id == "Callable"
            ):
                return True
        return False

    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        method_map: dict[str, ast.FunctionDef] = {
            st.name: st for st in cls.body if isinstance(st, ast.FunctionDef)
        }
        new_methods: list[ast.FunctionDef] = []
        for builder in list(method_map.values()):
            if len(builder.args.args) != 1 or not _is_callable_dict_ann(builder.returns):
                continue
            self_nm = builder.args.args[0].arg
            if len(builder.body) < 3:
                continue
            first = builder.body[0]
            last = builder.body[-1]
            if not (
                isinstance(first, ast.AnnAssign)
                and isinstance(first.target, ast.Name)
                and _is_callable_dict_ann(first.annotation)
                and isinstance(first.value, ast.Dict)
                and not first.value.keys
            ):
                continue
            map_var = first.target.id
            if not (
                isinstance(last, ast.Return)
                and isinstance(last.value, ast.Name)
                and last.value.id == map_var
            ):
                continue

            entries_1: list[tuple[int, str, ast.expr]] = []
            entries_3: list[tuple[int, str, str]] = []
            valid = True
            next_id = 1
            rewritten_mid: list[ast.stmt] = []
            for st in builder.body[1:-1]:
                if not (
                    isinstance(st, ast.Assign)
                    and len(st.targets) == 1
                    and isinstance(st.targets[0], ast.Subscript)
                    and isinstance(st.targets[0].value, ast.Name)
                    and st.targets[0].value.id == map_var
                    and isinstance(st.targets[0].slice, ast.Constant)
                    and isinstance(st.targets[0].slice.value, str)
                ):
                    valid = False
                    break
                key_str = st.targets[0].slice.value
                rhs = st.value
                fid = next_id
                next_id += 1
                if (
                    isinstance(rhs, ast.Lambda)
                    and len(rhs.args.args) == 1
                    and not rhs.args.posonlyargs
                    and not rhs.args.kwonlyargs
                    and rhs.args.vararg is None
                    and rhs.args.kwarg is None
                ):
                    param_nm = rhs.args.args[0].arg
                    body_e = copy.deepcopy(rhs.body)
                    if param_nm != "args":
                        class _RenArg(ast.NodeTransformer):
                            def __init__(self, old_nm: str) -> None:
                                self._old = old_nm

                            def visit_Name(self, node: ast.Name) -> ast.AST:
                                if node.id == self._old:
                                    return ast.copy_location(
                                        ast.Name("args", node.ctx), node
                                    )
                                return node

                        body_e = _RenArg(param_nm).visit(body_e)
                    entries_1.append((fid, key_str, body_e))
                elif (
                    isinstance(rhs, ast.Attribute)
                    and isinstance(rhs.value, ast.Name)
                    and rhs.value.id == self_nm
                    and rhs.attr in method_map
                ):
                    m_def = method_map[rhs.attr]
                    m_arity = len(m_def.args.args) - 1
                    if m_arity == 1:
                        entries_1.append(
                            (
                                fid,
                                key_str,
                                ast.Call(
                                    func=ast.Attribute(
                                        ast.Name(self_nm, ast.Load()),
                                        rhs.attr,
                                        ast.Load(),
                                    ),
                                    args=[ast.Name("args", ast.Load())],
                                    keywords=[],
                                ),
                            )
                        )
                    elif m_arity == 3:
                        entries_3.append((fid, key_str, rhs.attr))
                    else:
                        valid = False
                        break
                else:
                    valid = False
                    break
                rewritten_mid.append(
                    ast.copy_location(
                        ast.Assign(
                            targets=[copy.deepcopy(st.targets[0])],
                            value=ast.Constant(fid),
                        ),
                        st,
                    )
                )
            if not valid or (not entries_1 and not entries_3):
                continue

            # Find single `self.<attr> = self.<builder>()` assignment in the class.
            attr_hits: list[str] = []
            for m_cand in method_map.values():
                if m_cand is builder:
                    continue
                for nd in ast.walk(m_cand):
                    if (
                        isinstance(nd, ast.Assign)
                        and len(nd.targets) == 1
                        and isinstance(nd.targets[0], ast.Attribute)
                        and isinstance(nd.targets[0].value, ast.Name)
                        and nd.targets[0].value.id == self_nm
                        and isinstance(nd.value, ast.Call)
                        and isinstance(nd.value.func, ast.Attribute)
                        and isinstance(nd.value.func.value, ast.Name)
                        and nd.value.func.value.id == self_nm
                        and nd.value.func.attr == builder.name
                        and not nd.value.args
                        and not nd.value.keywords
                    ):
                        attr_hits.append(nd.targets[0].attr)
            if len(attr_hits) != 1:
                continue
            tbl_attr = attr_hits[0]

            # Collect `fn = self.<tbl_attr>.get(...)` locals and verify all uses.
            d1_name = f"_dispatch1_{builder.name}"
            d3_name = f"_dispatch3_{builder.name}"
            get_rewrites: list[tuple[ast.FunctionDef, str, ast.Call]] = []
            for m_cand in method_map.values():
                if m_cand is builder:
                    continue
                for nd in ast.walk(m_cand):
                    if (
                        isinstance(nd, ast.Assign)
                        and len(nd.targets) == 1
                        and isinstance(nd.targets[0], ast.Name)
                        and isinstance(nd.value, ast.Call)
                        and isinstance(nd.value.func, ast.Attribute)
                        and nd.value.func.attr == "get"
                        and isinstance(nd.value.func.value, ast.Attribute)
                        and isinstance(nd.value.func.value.value, ast.Name)
                        and nd.value.func.value.value.id == self_nm
                        and nd.value.func.value.attr == tbl_attr
                        and len(nd.value.args) == 1
                        and not nd.value.keywords
                    ):
                        get_rewrites.append((m_cand, nd.targets[0].id, nd.value))
            if not get_rewrites:
                continue

            calls_ok = True
            for m_cand, fn_var, _ in get_rewrites:
                for nd in ast.walk(m_cand):
                    if (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Name)
                        and nd.func.id == fn_var
                    ):
                        if nd.keywords or len(nd.args) not in (1, 3):
                            calls_ok = False
                            break
                        if len(nd.args) == 3 and not entries_3:
                            calls_ok = False
                            break
                        if len(nd.args) == 1 and not entries_1:
                            calls_ok = False
                            break
                if not calls_ok:
                    break
            if not calls_ok:
                continue

            # Apply rewrites: dict[str, int], `.get(name, 0)`, dispatcher calls, generated methods.
            int_dict_ann = ast.Subscript(
                value=ast.Name("dict", ast.Load()),
                slice=ast.Tuple(
                    [ast.Name("str", ast.Load()), ast.Name("int", ast.Load())],
                    ast.Load(),
                ),
                ctx=ast.Load(),
            )
            builder.returns = copy.deepcopy(int_dict_ann)
            first.annotation = copy.deepcopy(int_dict_ann)
            builder.body = [first, *rewritten_mid, last]

            for m_cand, fn_var, get_call in get_rewrites:
                get_call.args.append(ast.Constant(0))
                for nd in ast.walk(m_cand):
                    if (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Name)
                        and nd.func.id == fn_var
                    ):
                        if len(nd.args) == 1:
                            nd.func = ast.copy_location(
                                ast.Attribute(
                                    ast.Name(self_nm, ast.Load()), d1_name, ast.Load()
                                ),
                                nd.func,
                            )
                            nd.args.insert(0, ast.Name(fn_var, ast.Load()))
                        else:
                            nd.func = ast.copy_location(
                                ast.Attribute(
                                    ast.Name(self_nm, ast.Load()), d3_name, ast.Load()
                                ),
                                nd.func,
                            )
                            nd.args.insert(0, ast.Name(fn_var, ast.Load()))

            if entries_1:
                chain_1: list[ast.stmt] = [ast.Return(ast.Constant(None))]
                for fid, _k, expr in reversed(entries_1):
                    chain_1 = [
                        ast.If(
                            test=ast.Compare(
                                left=ast.Name("_fid", ast.Load()),
                                ops=[ast.Eq()],
                                comparators=[ast.Constant(fid)],
                            ),
                            body=[ast.Return(expr)],
                            orelse=chain_1,
                        )
                    ]
                d1_fn = ast.FunctionDef(
                    name=d1_name,
                    args=ast.arguments(
                        posonlyargs=[],
                        args=[
                            ast.arg(arg=self_nm),
                            ast.arg(arg="_fid", annotation=ast.Name("int", ast.Load())),
                            ast.arg(
                                arg="args",
                                annotation=ast.Subscript(
                                    ast.Name("list", ast.Load()),
                                    ast.Name("Any", ast.Load()),
                                    ast.Load(),
                                ),
                            ),
                        ],
                        kwonlyargs=[],
                        kw_defaults=[],
                        defaults=[],
                    ),
                    body=chain_1,
                    decorator_list=[],
                    returns=ast.Name("Any", ast.Load()),
                )
                ast.fix_missing_locations(d1_fn)
                new_methods.append(d1_fn)

            if entries_3:
                chain_3: list[ast.stmt] = [ast.Return(ast.Constant(None))]
                for fid, _k, m_nm in reversed(entries_3):
                    chain_3 = [
                        ast.If(
                            test=ast.Compare(
                                left=ast.Name("_fid", ast.Load()),
                                ops=[ast.Eq()],
                                comparators=[ast.Constant(fid)],
                            ),
                            body=[
                                ast.Return(
                                    ast.Call(
                                        func=ast.Attribute(
                                            ast.Name(self_nm, ast.Load()),
                                            m_nm,
                                            ast.Load(),
                                        ),
                                        args=[
                                            ast.Name("_a1", ast.Load()),
                                            ast.Name("_a2", ast.Load()),
                                            ast.Name("_a3", ast.Load()),
                                        ],
                                        keywords=[],
                                    )
                                )
                            ],
                            orelse=chain_3,
                        )
                    ]
                a_anns: list[ast.expr] = [
                    ast.Subscript(
                        ast.Name("list", ast.Load()),
                        ast.Name("Any", ast.Load()),
                        ast.Load(),
                    ),
                    ast.Name("Any", ast.Load()),
                    ast.Name("Any", ast.Load()),
                ]
                for slot_i in range(3):
                    first_ann = method_map[entries_3[0][2]].args.args[slot_i + 1].annotation
                    if first_ann is None:
                        continue
                    first_dump = ast.dump(first_ann)
                    if all(
                        (cand := method_map[m_nm].args.args[slot_i + 1].annotation) is not None
                        and ast.dump(cand) == first_dump
                        for _fid, _k, m_nm in entries_3[1:]
                    ):
                        a_anns[slot_i] = copy.deepcopy(first_ann)
                d3_fn = ast.FunctionDef(
                    name=d3_name,
                    args=ast.arguments(
                        posonlyargs=[],
                        args=[
                            ast.arg(arg=self_nm),
                            ast.arg(arg="_fid", annotation=ast.Name("int", ast.Load())),
                            ast.arg(arg="_a1", annotation=a_anns[0]),
                            ast.arg(arg="_a2", annotation=a_anns[1]),
                            ast.arg(arg="_a3", annotation=a_anns[2]),
                        ],
                        kwonlyargs=[],
                        kw_defaults=[],
                        defaults=[],
                    ),
                    body=chain_3,
                    decorator_list=[],
                    returns=ast.Name("Any", ast.Load()),
                )
                ast.fix_missing_locations(d3_fn)
                new_methods.append(d3_fn)

            ast.fix_missing_locations(cls)
        cls.body.extend(new_methods)


def _inline_single_call_higher_order_methods(tree: ast.Module) -> None:
    """Inline `self.<m>(updater)` when `updater` is a 1-arg nested def or lambda (incl. setattr)."""
    import copy

    from pyfasmc.frontend.compat import _is_stdlib_mod_sym

    def _is_callable_1_none(ann: ast.expr | None) -> tuple[bool, ast.expr | None]:
        if not isinstance(ann, ast.Subscript):
            return False, None
        head_ok = (isinstance(ann.value, ast.Name) and ann.value.id == "Callable") or (
            isinstance(ann.value, ast.Name) and ann.value.id.endswith("__Callable")
        )
        if not head_ok or not isinstance(ann.slice, ast.Tuple) or len(ann.slice.elts) != 2:
            return False, None
        arg_list, ret_ann = ann.slice.elts
        if not (isinstance(arg_list, ast.List) and len(arg_list.elts) == 1):
            return False, None
        if not (isinstance(ret_ann, ast.Constant) and ret_ann.value is None):
            return False, None
        return True, arg_list.elts[0]

    def _is_void_return(ret: ast.expr | None) -> bool:
        return ret is None or (isinstance(ret, ast.Constant) and ret.value is None)

    def _is_simple_1arg_lambda(expr: ast.expr) -> bool:
        if not isinstance(expr, ast.Lambda):
            return False
        a = expr.args
        if (
            a.posonlyargs
            or a.vararg
            or a.kwonlyargs
            or a.kwarg
            or a.defaults
            or len(a.args) != 1
        ):
            return False
        return not any(
            isinstance(sub, (ast.Lambda, ast.NamedExpr, ast.Yield, ast.YieldFrom, ast.Await))
            for sub in ast.walk(expr.body)
        )

    def _cb_param_only_direct_void_calls(m: ast.FunctionDef, pname: str) -> bool:
        call_funcs: set[int] = set()
        for nd in ast.walk(m):
            if (
                isinstance(nd, ast.Expr)
                and isinstance(nd.value, ast.Call)
                and isinstance(nd.value.func, ast.Name)
                and nd.value.func.id == pname
                and len(nd.value.args) == 1
                and not nd.value.keywords
            ):
                call_funcs.add(id(nd.value.func))
        if not call_funcs:
            return False
        for nd in ast.walk(m):
            if isinstance(nd, ast.Name) and nd.id == pname and id(nd) not in call_funcs:
                return False
        return True

    def _rename_vars(node: ast.AST, mapping: dict[str, str]) -> ast.AST:
        class _Rw(ast.NodeTransformer):
            def visit_Name(self, n: ast.Name) -> ast.AST:
                if n.id in mapping:
                    return ast.copy_location(ast.Name(id=mapping[n.id], ctx=n.ctx), n)
                return n

            def visit_arg(self, n: ast.arg) -> ast.AST:
                return n

            def visit_Attribute(self, n: ast.Attribute) -> ast.AST:
                n.value = self.visit(n.value)
                return n

        out: ast.AST = _Rw().visit(node)
        return out

    def _rename_expr(expr: ast.expr, mapping: dict[str, str]) -> ast.expr:
        out = _rename_vars(expr, mapping)
        assert isinstance(out, ast.expr)
        return out

    def _rename_stmt(st: ast.stmt, mapping: dict[str, str]) -> ast.stmt:
        out = _rename_vars(st, mapping)
        assert isinstance(out, ast.stmt)
        return out

    def _expand_updater_lambda(
        lam: ast.Lambda, arg_expr: ast.expr, elem_ty: ast.expr | None, pvar: str
    ) -> list[ast.stmt]:
        orig_p = lam.args.args[0].arg
        body = _rename_expr(copy.deepcopy(lam.body), {orig_p: pvar})
        bind_st: ast.stmt
        if elem_ty is not None:
            bind_st = ast.AnnAssign(
                target=ast.Name(id=pvar, ctx=ast.Store()),
                annotation=copy.deepcopy(elem_ty),
                value=copy.deepcopy(arg_expr),
                simple=1,
            )
        else:
            bind_st = ast.Assign(
                targets=[ast.Name(id=pvar, ctx=ast.Store())],
                value=copy.deepcopy(arg_expr),
            )
        if (
            isinstance(body, ast.Call)
            and isinstance(body.func, ast.Name)
            and body.func.id == "setattr"
            and len(body.args) == 3
            and not body.keywords
            and isinstance(body.args[1], ast.Constant)
            and isinstance(body.args[1].value, str)
        ):
            tgt_obj = body.args[0]
            attr_name = body.args[1].value
            val_expr = body.args[2]
            store_attr = ast.Attribute(value=tgt_obj, attr=attr_name, ctx=ast.Store())
            ast.copy_location(store_attr, body)
            assign_st = ast.Assign(targets=[store_attr], value=val_expr)
            ast.copy_location(assign_st, body)
            return [bind_st, assign_st]
        expr_st = ast.Expr(value=body)
        ast.copy_location(expr_st, body)
        return [bind_st, expr_st]

    def _expand_updater_nested(
        nfn: ast.FunctionDef, arg_expr: ast.expr, elem_ty: ast.expr | None, pvar: str
    ) -> list[ast.stmt]:
        orig_p = nfn.args.args[0].arg
        ann = nfn.args.args[0].annotation
        if ann is None:
            ann = elem_ty
        bind_st: ast.stmt
        if ann is not None:
            bind_st = ast.AnnAssign(
                target=ast.Name(id=pvar, ctx=ast.Store()),
                annotation=copy.deepcopy(ann),
                value=copy.deepcopy(arg_expr),
                simple=1,
            )
        else:
            bind_st = ast.Assign(
                targets=[ast.Name(id=pvar, ctx=ast.Store())],
                value=copy.deepcopy(arg_expr),
            )
        cloned_body = [_rename_stmt(copy.deepcopy(s), {orig_p: pvar}) for s in nfn.body]
        return [bind_st, *cloned_body]

    counter = 0
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef) or _is_stdlib_mod_sym(cls.name):
            continue
        methods = [m for m in cls.body if isinstance(m, ast.FunctionDef)]
        inline_targets: dict[str, tuple[ast.FunctionDef, str, ast.expr | None]] = {}
        for m in methods:
            if (
                m.decorator_list
                or m.args.posonlyargs
                or m.args.vararg
                or m.args.kwonlyargs
                or m.args.kwarg
                or m.args.defaults
                or len(m.args.args) != 2
                or m.args.args[0].arg != "self"
                or not _is_void_return(m.returns)
            ):
                continue
            ok, elem_ty = _is_callable_1_none(m.args.args[1].annotation)
            if not ok:
                continue
            if any(isinstance(nd, ast.Return) for nd in ast.walk(m)):
                continue
            pname = m.args.args[1].arg
            if not _cb_param_only_direct_void_calls(m, pname):
                continue
            inline_targets[m.name] = (m, pname, elem_ty)
        if not inline_targets:
            continue

        # Reject any candidate method referenced outside `cls` or non-call-site inside `cls`.
        ext_bad: set[str] = set()
        for top in tree.body:
            if top is cls:
                continue
            for nd in ast.walk(top):
                if isinstance(nd, ast.Attribute) and nd.attr in inline_targets:
                    ext_bad.add(nd.attr)
        for cand in list(inline_targets):
            if cand in ext_bad:
                inline_targets.pop(cand, None)
        if not inline_targets:
            continue

        for mname in list(inline_targets):
            helper_m, _pname, _elem_ty = inline_targets[mname]
            call_count = 0
            valid = True
            for m in methods:
                if m is helper_m:
                    for nd in ast.walk(m):
                        if isinstance(nd, ast.Attribute) and nd.attr == mname:
                            valid = False
                    continue
                if not m.args.args or m.args.args[0].arg != "self":
                    for nd in ast.walk(m):
                        if isinstance(nd, ast.Attribute) and nd.attr == mname:
                            valid = False
                    continue
                nested_map = {s.name: s for s in m.body if isinstance(s, ast.FunctionDef)}
                void_call_ids: set[int] = set()
                for nd in ast.walk(m):
                    if (
                        isinstance(nd, ast.Expr)
                        and isinstance(nd.value, ast.Call)
                        and isinstance(nd.value.func, ast.Attribute)
                        and isinstance(nd.value.func.value, ast.Name)
                        and nd.value.func.value.id == "self"
                        and nd.value.func.attr == mname
                        and len(nd.value.args) == 1
                        and not nd.value.keywords
                    ):
                        cb_arg = nd.value.args[0]
                        if _is_simple_1arg_lambda(cb_arg):
                            void_call_ids.add(id(nd.value.func))
                            call_count += 1
                        elif isinstance(cb_arg, ast.Name) and cb_arg.id in nested_map:
                            nfn = nested_map[cb_arg.id]
                            if (
                                nfn.decorator_list
                                or nfn.args.posonlyargs
                                or nfn.args.vararg
                                or nfn.args.kwonlyargs
                                or nfn.args.kwarg
                                or nfn.args.defaults
                                or len(nfn.args.args) != 1
                                or not _is_void_return(nfn.returns)
                                or any(isinstance(x, ast.Return) for x in ast.walk(nfn))
                            ):
                                valid = False
                            else:
                                n_loads = sum(
                                    1
                                    for x in ast.walk(m)
                                    if isinstance(x, ast.Name)
                                    and x.id == nfn.name
                                    and isinstance(x.ctx, ast.Load)
                                )
                                if n_loads != 1:
                                    valid = False
                                else:
                                    void_call_ids.add(id(nd.value.func))
                                    call_count += 1
                        else:
                            valid = False
                for nd in ast.walk(m):
                    if (
                        isinstance(nd, ast.Attribute)
                        and nd.attr == mname
                        and id(nd) not in void_call_ids
                    ):
                        valid = False
                # Also reject calls nested inside a local def within `m`.
                for nfn in nested_map.values():
                    for nd in ast.walk(nfn):
                        if isinstance(nd, ast.Attribute) and nd.attr == mname:
                            valid = False
            if not valid or call_count == 0:
                inline_targets.pop(mname, None)
        if not inline_targets:
            continue

        removed_methods: set[ast.FunctionDef] = set()
        for mname, (helper_m, pname, elem_ty) in inline_targets.items():
            removed_methods.add(helper_m)
            helper_locals = _collect_local_names(helper_m) - {pname, "self"}
            for m in methods:
                if m in removed_methods:
                    continue
                nested_map = {s.name: s for s in m.body if isinstance(s, ast.FunctionDef)}
                dropped_nested: set[str] = set()

                def _inline_block(
                    stmts: list[ast.stmt],
                    _mname: str = mname,
                    _hm: ast.FunctionDef = helper_m,
                    _pname: str = pname,
                    _elem_ty: ast.expr | None = elem_ty,
                    _hlocals: set[str] = helper_locals,
                    _nmap: dict[str, ast.FunctionDef] = nested_map,
                    _drop: set[str] = dropped_nested,
                ) -> list[ast.stmt]:
                    nonlocal counter
                    out: list[ast.stmt] = []
                    for st in stmts:
                        if (
                            isinstance(st, ast.Expr)
                            and isinstance(st.value, ast.Call)
                            and isinstance(st.value.func, ast.Attribute)
                            and isinstance(st.value.func.value, ast.Name)
                            and st.value.func.value.id == "self"
                            and st.value.func.attr == _mname
                            and len(st.value.args) == 1
                            and not st.value.keywords
                        ):
                            counter += 1
                            cid = counter
                            lmap = {nm: f"_ho_{cid}_{nm}" for nm in _hlocals}
                            pvar = f"_ho_p_{cid}"
                            cb_arg = st.value.args[0]

                            def _expand_body(
                                bstmts: list[ast.stmt],
                                _lmap: dict[str, str] = lmap,
                                _pvar: str = pvar,
                                _cb_arg: ast.expr = cb_arg,
                                _pn: str = _pname,
                                _et: ast.expr | None = _elem_ty,
                                _nm: dict[str, ast.FunctionDef] = _nmap,
                                _dr: set[str] = _drop,
                            ) -> list[ast.stmt]:
                                res: list[ast.stmt] = []
                                for bs in bstmts:
                                    if (
                                        isinstance(bs, ast.Expr)
                                        and isinstance(bs.value, ast.Call)
                                        and isinstance(bs.value.func, ast.Name)
                                        and bs.value.func.id == _pn
                                        and len(bs.value.args) == 1
                                        and not bs.value.keywords
                                    ):
                                        arg_e = _rename_expr(copy.deepcopy(bs.value.args[0]), _lmap)
                                        if isinstance(_cb_arg, ast.Lambda):
                                            res.extend(
                                                _expand_updater_lambda(_cb_arg, arg_e, _et, _pvar)
                                            )
                                        elif (
                                            isinstance(_cb_arg, ast.Name)
                                            and _cb_arg.id in _nm
                                        ):
                                            _dr.add(_cb_arg.id)
                                            res.extend(
                                                _expand_updater_nested(
                                                    _nm[_cb_arg.id], arg_e, _et, _pvar
                                                )
                                            )
                                        continue
                                    cloned = copy.deepcopy(bs)
                                    if isinstance(cloned, ast.For):
                                        cloned.target = _rename_expr(cloned.target, _lmap)
                                        cloned.iter = _rename_expr(cloned.iter, _lmap)
                                        cloned.body = _expand_body(cloned.body)
                                        cloned.orelse = _expand_body(cloned.orelse)
                                    elif isinstance(cloned, (ast.While, ast.If)):
                                        cloned.test = _rename_expr(cloned.test, _lmap)
                                        cloned.body = _expand_body(cloned.body)
                                        cloned.orelse = _expand_body(cloned.orelse)
                                    elif isinstance(cloned, ast.With):
                                        for item in cloned.items:
                                            item.context_expr = _rename_expr(
                                                item.context_expr, _lmap
                                            )
                                            if item.optional_vars is not None:
                                                item.optional_vars = _rename_expr(
                                                    item.optional_vars, _lmap
                                                )
                                        cloned.body = _expand_body(cloned.body)
                                    elif isinstance(cloned, ast.Try):
                                        cloned.body = _expand_body(cloned.body)
                                        for h in cloned.handlers:
                                            h.body = _expand_body(h.body)
                                        cloned.orelse = _expand_body(cloned.orelse)
                                        cloned.finalbody = _expand_body(cloned.finalbody)
                                    else:
                                        cloned = _rename_stmt(cloned, _lmap)
                                    res.append(cloned)
                                return res

                            expanded = _expand_body(_hm.body)
                            for ex in expanded:
                                ast.fix_missing_locations(ex)
                            out.extend(expanded)
                            continue
                        if isinstance(st, (ast.If, ast.For, ast.While)):
                            st.body = _inline_block(st.body)
                            st.orelse = _inline_block(st.orelse)
                        elif isinstance(st, ast.With):
                            st.body = _inline_block(st.body)
                        elif isinstance(st, ast.Try):
                            st.body = _inline_block(st.body)
                            for h in st.handlers:
                                h.body = _inline_block(h.body)
                            st.orelse = _inline_block(st.orelse)
                            st.finalbody = _inline_block(st.finalbody)
                        out.append(st)
                    return out

                m.body = _inline_block(m.body)
                if dropped_nested:
                    m.body = [
                        s
                        for s in m.body
                        if not (isinstance(s, ast.FunctionDef) and s.name in dropped_nested)
                    ]
                ast.fix_missing_locations(m)
        cls.body = [
            s
            for s in cls.body
            if not (isinstance(s, ast.FunctionDef) and s in removed_methods)
        ]


def _lower_single_owner_attr_cb_lambdas(tree: ast.Module) -> None:
    """Lift `self.<child>.<cb> = lambda p: ...` to a typed owner method + `Owner | None`."""
    import copy

    from pyfasmc.frontend.compat import _is_stdlib_mod_sym

    def _is_opt_callable_1_none(ann: ast.expr | None) -> ast.expr | None:
        inner: ast.expr | None = None
        if isinstance(ann, ast.BinOp) and isinstance(ann.op, ast.BitOr):
            if isinstance(ann.right, ast.Constant) and ann.right.value is None:
                inner = ann.left
            elif isinstance(ann.left, ast.Constant) and ann.left.value is None:
                inner = ann.right
        elif (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and (ann.value.id == "Optional" or ann.value.id.endswith("__Optional"))
        ):
            inner = ann.slice
        if not isinstance(inner, ast.Subscript):
            return None
        head_ok = isinstance(inner.value, ast.Name) and (
            inner.value.id == "Callable" or inner.value.id.endswith("__Callable")
        )
        if not head_ok or not isinstance(inner.slice, ast.Tuple) or len(inner.slice.elts) != 2:
            return None
        arg_list, ret_ann = inner.slice.elts
        if not (isinstance(arg_list, ast.List) and len(arg_list.elts) == 1):
            return None
        if not (isinstance(ret_ann, ast.Constant) and ret_ann.value is None):
            return None
        return arg_list.elts[0]

    def _is_1arg_lambda(expr: ast.expr) -> bool:
        if not isinstance(expr, ast.Lambda):
            return False
        a = expr.args
        if (
            a.posonlyargs
            or a.vararg
            or a.kwonlyargs
            or a.kwarg
            or a.defaults
            or len(a.args) != 1
        ):
            return False
        return not any(
            isinstance(sub, (ast.Lambda, ast.NamedExpr, ast.Yield, ast.YieldFrom, ast.Await))
            for sub in ast.walk(expr.body)
        )

    # Gather `self.<child>.<cb> = lambda p: ...` assignments across non-stdlib classes.
    assigns_by_attr: dict[str, list[tuple[ast.ClassDef, ast.Assign, ast.Lambda]]] = {}
    all_non_none_assigns: dict[str, int] = {}
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef) or _is_stdlib_mod_sym(cls.name):
            continue
        for nd in ast.walk(cls):
            if isinstance(nd, ast.Assign) and len(nd.targets) == 1:
                t = nd.targets[0]
                if isinstance(t, ast.Attribute):
                    all_non_none_assigns[t.attr] = all_non_none_assigns.get(t.attr, 0) + 1
                    if (
                        isinstance(t.value, ast.Attribute)
                        and isinstance(t.value.value, ast.Name)
                        and t.value.value.id == "self"
                        and _is_1arg_lambda(nd.value)
                    ):
                        assert isinstance(nd.value, ast.Lambda)
                        assigns_by_attr.setdefault(t.attr, []).append((cls, nd, nd.value))
            elif (
                isinstance(nd, ast.AnnAssign)
                and isinstance(nd.target, ast.Attribute)
                and nd.value is not None
                and not (isinstance(nd.value, ast.Constant) and nd.value.value is None)
            ):
                all_non_none_assigns[nd.target.attr] = (
                    all_non_none_assigns.get(nd.target.attr, 0) + 1
                )

    if not assigns_by_attr:
        return

    # Find declaring class `ChildCls` with `self.<attr>: Optional[Callable[[T], None]] = None`.
    counter = 0
    for cb_attr, items in assigns_by_attr.items():
        if len(items) != 1 or all_non_none_assigns.get(cb_attr, 0) != 1:
            continue
        owner_cls, assign_node, lam = items[0]
        decl_matches: list[tuple[ast.ClassDef, ast.AnnAssign, ast.expr]] = []
        for cls in tree.body:
            if not isinstance(cls, ast.ClassDef) or _is_stdlib_mod_sym(cls.name):
                continue
            for nd in ast.walk(cls):
                if (
                    isinstance(nd, ast.AnnAssign)
                    and isinstance(nd.target, ast.Attribute)
                    and isinstance(nd.target.value, ast.Name)
                    and nd.target.value.id == "self"
                    and nd.target.attr == cb_attr
                    and isinstance(nd.value, ast.Constant)
                    and nd.value.value is None
                ):
                    arg_ty = _is_opt_callable_1_none(nd.annotation)
                    if arg_ty is not None:
                        decl_matches.append((cls, nd, arg_ty))
        if len(decl_matches) != 1:
            continue
        child_cls, decl_node, arg_ty = decl_matches[0]
        if child_cls is owner_cls:
            continue

        # Verify every call `self.<cb_attr>(x)` in `child_cls` is 1-arg with no kwargs.
        ok_calls = True
        call_nodes: list[ast.Call] = []
        for nd in ast.walk(child_cls):
            if (
                isinstance(nd, ast.Call)
                and isinstance(nd.func, ast.Attribute)
                and isinstance(nd.func.value, ast.Name)
                and nd.func.value.id == "self"
                and nd.func.attr == cb_attr
            ):
                if len(nd.args) != 1 or nd.keywords:
                    ok_calls = False
                    break
                call_nodes.append(nd)
        if not ok_calls:
            continue

        counter += 1
        lifted_name = f"_attr_cb_{counter}"
        p_name = lam.args.args[0].arg
        lifted_fn = ast.FunctionDef(
            name=lifted_name,
            args=ast.arguments(
                posonlyargs=[],
                args=[
                    ast.arg(arg="self"),
                    ast.arg(arg=p_name, annotation=copy.deepcopy(arg_ty)),
                ],
                vararg=None,
                kwonlyargs=[],
                kw_defaults=[],
                kwarg=None,
                defaults=[],
            ),
            body=[ast.Expr(value=copy.deepcopy(lam.body))],
            decorator_list=[],
            returns=ast.Constant(value=None),
        )
        ast.copy_location(lifted_fn, assign_node)
        ast.fix_missing_locations(lifted_fn)
        owner_cls.body.append(lifted_fn)

        decl_node.annotation = ast.BinOp(
            left=ast.Name(id=owner_cls.name, ctx=ast.Load()),
            op=ast.BitOr(),
            right=ast.Constant(value=None),
        )
        ast.fix_missing_locations(decl_node)
        assign_node.value = ast.copy_location(
            ast.Name(id="self", ctx=ast.Load()), assign_node.value
        )
        for cnode in call_nodes:
            cnode.func = ast.copy_location(
                ast.Attribute(value=cnode.func, attr=lifted_name, ctx=ast.Load()),
                cnode.func,
            )
            ast.fix_missing_locations(cnode)


def _lower_single_owner_bound_method_attr_cbs(tree: ast.Module) -> None:
    """Lower `self.<child>.<cb> = self.<method>` to `Owner | None` + direct method dispatch."""
    from pyfasmc.frontend.compat import _is_stdlib_mod_sym

    def _opt_callable_arity(ann: ast.expr | None) -> int | None:
        inner: ast.expr | None = None
        if isinstance(ann, ast.BinOp) and isinstance(ann.op, ast.BitOr):
            if isinstance(ann.right, ast.Constant) and ann.right.value is None:
                inner = ann.left
            elif isinstance(ann.left, ast.Constant) and ann.left.value is None:
                inner = ann.right
        elif (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and (ann.value.id == "Optional" or ann.value.id.endswith("__Optional"))
        ):
            inner = ann.slice
        if not (
            isinstance(inner, ast.Subscript)
            and isinstance(inner.value, ast.Name)
            and (inner.value.id == "Callable" or inner.value.id.endswith("__Callable"))
            and isinstance(inner.slice, ast.Tuple)
            and len(inner.slice.elts) == 2
            and isinstance(inner.slice.elts[0], ast.List)
            and isinstance(inner.slice.elts[1], ast.Constant)
            and inner.slice.elts[1].value is None
        ):
            return None
        return len(inner.slice.elts[0].elts)

    user_classes: dict[str, ast.ClassDef] = {
        st.name: st
        for st in tree.body
        if isinstance(st, ast.ClassDef) and not _is_stdlib_mod_sym(st.name)
    }
    if not user_classes:
        return

    # Infer `self.<child>` class types inside each user class.
    child_types: dict[str, dict[str, str]] = {}
    class_methods: dict[str, set[str]] = {}
    for cls_nm, cls in user_classes.items():
        cm: dict[str, str] = {}
        methods: set[str] = set()
        for mem in cls.body:
            if not isinstance(mem, ast.FunctionDef):
                continue
            methods.add(mem.name)
            if not mem.args.args:
                continue
            ms = mem.args.args[0].arg
            for nd in ast.walk(mem):
                if (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Attribute)
                    and isinstance(nd.targets[0].value, ast.Name)
                    and nd.targets[0].value.id == ms
                    and isinstance(nd.value, ast.Call)
                    and isinstance(nd.value.func, ast.Name)
                    and nd.value.func.id in user_classes
                ):
                    cm[nd.targets[0].attr] = nd.value.func.id
                elif (
                    isinstance(nd, ast.AnnAssign)
                    and isinstance(nd.target, ast.Attribute)
                    and isinstance(nd.target.value, ast.Name)
                    and nd.target.value.id == ms
                    and isinstance(nd.annotation, ast.Name)
                    and nd.annotation.id in user_classes
                ):
                    cm[nd.target.attr] = nd.annotation.id
        child_types[cls_nm] = cm
        class_methods[cls_nm] = methods

    # Collect `self.<cb>: Callable[...] | None = None` declarations per `(child_cls, cb_attr)`.
    decls: dict[tuple[str, str], tuple[ast.FunctionDef, ast.AnnAssign, int]] = {}
    for cls_nm, cls in user_classes.items():
        for mem in cls.body:
            if not isinstance(mem, ast.FunctionDef) or not mem.args.args:
                continue
            ms = mem.args.args[0].arg
            for nd in ast.walk(mem):
                if (
                    isinstance(nd, ast.AnnAssign)
                    and isinstance(nd.target, ast.Attribute)
                    and isinstance(nd.target.value, ast.Name)
                    and nd.target.value.id == ms
                    and isinstance(nd.value, ast.Constant)
                    and nd.value.value is None
                ):
                    ar = _opt_callable_arity(nd.annotation)
                    if ar is not None and (cls_nm, nd.target.attr) not in decls:
                        decls[(cls_nm, nd.target.attr)] = (mem, nd, ar)
    if not decls:
        return

    decl_attrs = {attr for (_c, attr) in decls}
    writes: dict[tuple[str, str], list[tuple[ast.ClassDef, str, ast.Assign]]] = {}
    bad_attrs: set[str] = set()
    for cls_nm, cls in user_classes.items():
        cm = child_types[cls_nm]
        mset = class_methods[cls_nm]
        for mem in cls.body:
            if not isinstance(mem, ast.FunctionDef) or not mem.args.args:
                continue
            ms = mem.args.args[0].arg
            for nd in ast.walk(mem):
                if isinstance(nd, ast.Assign) and len(nd.targets) == 1:
                    tgt = nd.targets[0]
                    if not isinstance(tgt, ast.Attribute) or tgt.attr not in decl_attrs:
                        continue
                    if isinstance(nd.value, ast.Constant) and nd.value.value is None:
                        continue
                    if (
                        isinstance(tgt.value, ast.Attribute)
                        and isinstance(tgt.value.value, ast.Name)
                        and tgt.value.value.id == ms
                        and tgt.value.attr in cm
                        and isinstance(nd.value, ast.Attribute)
                        and isinstance(nd.value.value, ast.Name)
                        and nd.value.value.id == ms
                        and nd.value.attr in mset
                    ):
                        key = (cm[tgt.value.attr], tgt.attr)
                        if key in decls:
                            writes.setdefault(key, []).append((cls, nd.value.attr, nd))
                        else:
                            bad_attrs.add(tgt.attr)
                    else:
                        bad_attrs.add(tgt.attr)

    for (child_nm, cb_attr), (decl_fn, decl_aa, arity) in decls.items():
        if cb_attr in bad_attrs:
            continue
        wlist = writes.get((child_nm, cb_attr))
        if not wlist:
            continue
        owner_cls = wlist[0][0]
        owner_m = wlist[0][1]
        if any(oc is not owner_cls or om != owner_m for oc, om, _a in wlist):
            continue
        child_cls = user_classes[child_nm]
        call_nodes: list[ast.Call] = []
        allowed_ids: set[int] = {id(decl_aa.target)}
        ok_child = True
        for mem in child_cls.body:
            if not isinstance(mem, ast.FunctionDef) or not mem.args.args:
                continue
            ms = mem.args.args[0].arg
            for nd in ast.walk(mem):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Attribute)
                    and isinstance(nd.func.value, ast.Name)
                    and nd.func.value.id == ms
                    and nd.func.attr == cb_attr
                    and len(nd.args) == arity
                    and not nd.keywords
                ):
                    call_nodes.append(nd)
                    allowed_ids.add(id(nd.func))
                elif (
                    isinstance(nd, (ast.If, ast.IfExp))
                    and isinstance(nd.test, ast.Attribute)
                    and isinstance(nd.test.value, ast.Name)
                    and nd.test.value.id == ms
                    and nd.test.attr == cb_attr
                ):
                    allowed_ids.add(id(nd.test))
                elif (
                    isinstance(nd, (ast.If, ast.IfExp))
                    and isinstance(nd.test, ast.UnaryOp)
                    and isinstance(nd.test.op, ast.Not)
                    and isinstance(nd.test.operand, ast.Attribute)
                    and isinstance(nd.test.operand.value, ast.Name)
                    and nd.test.operand.value.id == ms
                    and nd.test.operand.attr == cb_attr
                ):
                    allowed_ids.add(id(nd.test.operand))
            for nd in ast.walk(mem):
                if (
                    isinstance(nd, ast.Attribute)
                    and nd.attr == cb_attr
                    and id(nd) not in allowed_ids
                ):
                    ok_child = False
                    break
            if not ok_child:
                break
        if not ok_child or not call_nodes:
            continue

        opt_owner: ast.expr = ast.BinOp(
            left=ast.Name(id=owner_cls.name, ctx=ast.Load()),
            op=ast.BitOr(),
            right=ast.Constant(value=None),
        )
        decl_aa.annotation = opt_owner
        if decl_fn.name != "__init__":
            init_fn = next(
                (
                    m
                    for m in child_cls.body
                    if isinstance(m, ast.FunctionDef) and m.name == "__init__"
                ),
                None,
            )
            if init_fn is not None and init_fn.args.args:
                init_self = init_fn.args.args[0].arg
                has_decl = any(
                    isinstance(s, ast.AnnAssign)
                    and isinstance(s.target, ast.Attribute)
                    and s.target.attr == cb_attr
                    for s in init_fn.body
                )
                if not has_decl:
                    ins_at = (
                        1
                        if init_fn.body
                        and isinstance(init_fn.body[0], ast.Expr)
                        and isinstance(init_fn.body[0].value, ast.Call)
                        and isinstance(init_fn.body[0].value.func, ast.Attribute)
                        and init_fn.body[0].value.func.attr == "__init__"
                        else 0
                    )
                    init_fn.body.insert(
                        ins_at,
                        ast.AnnAssign(
                            target=ast.Attribute(
                                value=ast.Name(id=init_self, ctx=ast.Load()),
                                attr=cb_attr,
                                ctx=ast.Store(),
                            ),
                            annotation=ast.BinOp(
                                left=ast.Name(id=owner_cls.name, ctx=ast.Load()),
                                op=ast.BitOr(),
                                right=ast.Constant(value=None),
                            ),
                            value=ast.Constant(value=None),
                            simple=0,
                        ),
                    )
                    ast.fix_missing_locations(init_fn)
        ast.fix_missing_locations(decl_aa)
        for _oc, _om, a_nd in wlist:
            assert isinstance(a_nd.value, ast.Attribute)
            assert isinstance(a_nd.value.value, ast.Name)
            a_nd.value = ast.Name(id=a_nd.value.value.id, ctx=ast.Load())
            ast.fix_missing_locations(a_nd)
        for cn in call_nodes:
            cn.func = ast.Attribute(value=cn.func, attr=owner_m, ctx=ast.Load())
            ast.fix_missing_locations(cn)


def _lift_single_site_ctor_cb_lambdas(tree: ast.Module) -> None:
    """Lift single-site `Cls(..., cb=lambda s: self.x.y(s))` to a typed owner method."""
    import copy

    from pyfasmc.frontend.compat import _is_stdlib_mod_sym

    def _is_callable_1_none(ann: ast.expr | None) -> ast.expr | None:
        if not isinstance(ann, ast.Subscript):
            return None
        head_ok = isinstance(ann.value, ast.Name) and (
            ann.value.id == "Callable" or ann.value.id.endswith("__Callable")
        )
        if not head_ok or not isinstance(ann.slice, ast.Tuple) or len(ann.slice.elts) != 2:
            return None
        arg_list, ret_ann = ann.slice.elts
        if not (isinstance(arg_list, ast.List) and len(arg_list.elts) == 1):
            return None
        if not (isinstance(ret_ann, ast.Constant) and ret_ann.value is None):
            return None
        return arg_list.elts[0]

    user_classes: dict[str, ast.ClassDef] = {
        st.name: st
        for st in tree.body
        if isinstance(st, ast.ClassDef) and not _is_stdlib_mod_sym(st.name)
    }
    if not user_classes:
        return

    ctor_sites: dict[str, list[tuple[ast.Call, ast.ClassDef, ast.FunctionDef, str]]] = {
        cn: [] for cn in user_classes
    }
    outside_ctors: set[str] = set()
    for st in tree.body:
        if isinstance(st, ast.ClassDef) and st.name in user_classes:
            for mem in st.body:
                if isinstance(mem, ast.FunctionDef) and mem.args.args:
                    ow_self = mem.args.args[0].arg
                    for nd in ast.walk(mem):
                        if (
                            isinstance(nd, ast.Call)
                            and isinstance(nd.func, ast.Name)
                            and nd.func.id in user_classes
                        ):
                            ctor_sites[nd.func.id].append((nd, st, mem, ow_self))
                else:
                    for nd in ast.walk(mem):
                        if (
                            isinstance(nd, ast.Call)
                            and isinstance(nd.func, ast.Name)
                            and nd.func.id in user_classes
                        ):
                            outside_ctors.add(nd.func.id)
        else:
            for nd in ast.walk(st):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Name)
                    and nd.func.id in user_classes
                ):
                    outside_ctors.add(nd.func.id)

    counter = 0
    for cls_nm, target_cls in user_classes.items():
        if cls_nm in outside_ctors:
            continue
        sites = ctor_sites[cls_nm]
        if len(sites) != 1:
            continue
        call_nd, owner_cls, owner_fn, ow_self = sites[0]
        if owner_cls is target_cls:
            continue
        init_fn = next(
            (m for m in target_cls.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
            None,
        )
        if init_fn is None or len(init_fn.args.args) < 2:
            continue
        t_self = init_fn.args.args[0].arg
        init_params = init_fn.args.args[1:]
        owner_locals = _collect_local_names(owner_fn) - {ow_self}

        for p_idx, p_arg in enumerate(init_params):
            arg_ty = _is_callable_1_none(p_arg.annotation)
            if arg_ty is None:
                continue
            p_name = p_arg.arg
            kw_hit = next((kw for kw in call_nd.keywords if kw.arg == p_name), None)
            cb_expr: ast.expr | None = None
            if kw_hit is not None:
                cb_expr = kw_hit.value
            elif p_idx < len(call_nd.args):
                cb_expr = call_nd.args[p_idx]
            if not isinstance(cb_expr, ast.Lambda):
                continue
            la = cb_expr.args
            if (
                la.posonlyargs
                or la.vararg
                or la.kwonlyargs
                or la.kwarg
                or la.defaults
                or len(la.args) != 1
            ):
                continue
            lam_p = la.args[0].arg
            if any(
                isinstance(sub, (ast.Lambda, ast.NamedExpr, ast.Yield, ast.YieldFrom, ast.Await))
                for sub in ast.walk(cb_expr.body)
            ):
                continue
            # Do not lift if lambda captures any enclosing local variable.
            loaded = _collect_loaded_names(cb_expr.body)
            if (loaded - {lam_p, ow_self}) & owner_locals:
                continue
            # Ensure `self.<cb_attr> = <p_name>` is the sole assignment in `__init__`.
            assigned_attrs: list[str] = [
                nd.targets[0].attr
                for nd in ast.walk(init_fn)
                if isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Attribute)
                and isinstance(nd.targets[0].value, ast.Name)
                and nd.targets[0].value.id == t_self
                and isinstance(nd.value, ast.Name)
                and nd.value.id == p_name
            ]
            if len(assigned_attrs) != 1:
                continue
            cb_attr = assigned_attrs[0]
            call_nodes: list[ast.Call] = []
            allowed_ids: set[int] = set()
            ok_attr = True
            for mem in target_cls.body:
                if not isinstance(mem, ast.FunctionDef) or not mem.args.args:
                    continue
                m_self = mem.args.args[0].arg
                for nd in ast.walk(mem):
                    if (
                        mem is init_fn
                        and isinstance(nd, ast.Assign)
                        and len(nd.targets) == 1
                        and isinstance(nd.targets[0], ast.Attribute)
                        and isinstance(nd.targets[0].value, ast.Name)
                        and nd.targets[0].value.id == m_self
                        and nd.targets[0].attr == cb_attr
                        and isinstance(nd.value, ast.Name)
                        and nd.value.id == p_name
                    ):
                        allowed_ids.add(id(nd.targets[0]))
                    elif (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Attribute)
                        and isinstance(nd.func.value, ast.Name)
                        and nd.func.value.id == m_self
                        and nd.func.attr == cb_attr
                        and len(nd.args) == 1
                        and not nd.keywords
                    ):
                        call_nodes.append(nd)
                        allowed_ids.add(id(nd.func))
                    elif (
                        isinstance(nd, (ast.If, ast.IfExp))
                        and isinstance(nd.test, ast.Attribute)
                        and isinstance(nd.test.value, ast.Name)
                        and nd.test.value.id == m_self
                        and nd.test.attr == cb_attr
                    ):
                        allowed_ids.add(id(nd.test))
                    elif (
                        isinstance(nd, (ast.If, ast.IfExp))
                        and isinstance(nd.test, ast.UnaryOp)
                        and isinstance(nd.test.op, ast.Not)
                        and isinstance(nd.test.operand, ast.Attribute)
                        and isinstance(nd.test.operand.value, ast.Name)
                        and nd.test.operand.value.id == m_self
                        and nd.test.operand.attr == cb_attr
                    ):
                        allowed_ids.add(id(nd.test.operand))
                    elif (
                        isinstance(nd, (ast.If, ast.IfExp))
                        and isinstance(nd.test, ast.BoolOp)
                        and isinstance(nd.test.op, ast.And)
                    ):
                        for val_t in nd.test.values:
                            if (
                                isinstance(val_t, ast.Attribute)
                                and isinstance(val_t.value, ast.Name)
                                and val_t.value.id == m_self
                                and val_t.attr == cb_attr
                            ):
                                allowed_ids.add(id(val_t))
                for nd in ast.walk(mem):
                    if (
                        isinstance(nd, ast.Attribute)
                        and nd.attr == cb_attr
                        and id(nd) not in allowed_ids
                    ):
                        ok_attr = False
                        break
                if not ok_attr:
                    break
            if not ok_attr or not call_nodes:
                continue

            counter += 1
            lifted_name = f"_ctor_cb_{counter}"
            lifted_fn = ast.FunctionDef(
                name=lifted_name,
                args=ast.arguments(
                    posonlyargs=[],
                    args=[
                        ast.arg(arg=ow_self),
                        ast.arg(arg=lam_p, annotation=copy.deepcopy(arg_ty)),
                    ],
                    vararg=None,
                    kwonlyargs=[],
                    kw_defaults=[],
                    kwarg=None,
                    defaults=[],
                ),
                body=[ast.Expr(value=copy.deepcopy(cb_expr.body))],
                decorator_list=[],
                returns=ast.Constant(value=None),
            )
            ast.copy_location(lifted_fn, call_nd)
            ast.fix_missing_locations(lifted_fn)
            owner_cls.body.append(lifted_fn)

            p_arg.annotation = ast.Name(id=owner_cls.name, ctx=ast.Load())
            if kw_hit is not None:
                kw_hit.value = ast.copy_location(ast.Name(id=ow_self, ctx=ast.Load()), cb_expr)
            else:
                call_nd.args[p_idx] = ast.copy_location(
                    ast.Name(id=ow_self, ctx=ast.Load()), cb_expr
                )
            for cn in call_nodes:
                cn.func = ast.copy_location(
                    ast.Attribute(value=cn.func, attr=lifted_name, ctx=ast.Load()),
                    cn.func,
                )
                ast.fix_missing_locations(cn)


def _annotate_sort_key_nested_defs(tree: ast.Module) -> None:
    """In `--compat`, annotate unannotated nested `key_fn(row)` used solely in `.sort(key=...)`."""
    all_fns: list[ast.FunctionDef] = []
    for st in tree.body:
        if isinstance(st, ast.FunctionDef):
            all_fns.append(st)
        elif isinstance(st, ast.ClassDef):
            all_fns.extend(m for m in st.body if isinstance(m, ast.FunctionDef))

    for parent in all_fns:
        nested = {
            s.name: s
            for s in parent.body
            if isinstance(s, ast.FunctionDef)
            and not s.decorator_list
            and not s.args.posonlyargs
            and s.args.vararg is None
            and not s.args.kwonlyargs
            and s.args.kwarg is None
            and not s.args.defaults
            and len(s.args.args) == 1
        }
        if not nested:
            continue
        sort_key_refs: dict[str, int] = {}
        total_loads: dict[str, int] = {}
        for nd in ast.walk(parent):
            if (
                isinstance(nd, ast.Call)
                and isinstance(nd.func, ast.Attribute)
                and nd.func.attr == "sort"
            ):
                for kw in nd.keywords:
                    if kw.arg == "key" and isinstance(kw.value, ast.Name) and kw.value.id in nested:
                        sort_key_refs[kw.value.id] = sort_key_refs.get(kw.value.id, 0) + 1
            elif isinstance(nd, ast.Name) and isinstance(nd.ctx, ast.Load) and nd.id in nested:
                total_loads[nd.id] = total_loads.get(nd.id, 0) + 1

        for fn_nm, nfn in nested.items():
            refs = sort_key_refs.get(fn_nm, 0)
            if refs == 0 or total_loads.get(fn_nm, 0) != refs:
                continue
            p_arg = nfn.args.args[0]
            if p_arg.annotation is None:
                uses_seq = any(
                    (
                        isinstance(x, ast.Subscript)
                        and isinstance(x.value, ast.Name)
                        and x.value.id == p_arg.arg
                    )
                    for x in ast.walk(nfn)
                )
                if uses_seq:
                    p_arg.annotation = ast.Subscript(
                        value=ast.Name(id="list", ctx=ast.Load()),
                        slice=ast.Name(id="Any", ctx=ast.Load()),
                        ctx=ast.Load(),
                    )
                else:
                    p_arg.annotation = ast.Name(id="Any", ctx=ast.Load())
            if nfn.returns is None:
                nfn.returns = ast.Name(id="Any", ctx=ast.Load())
            ast.fix_missing_locations(nfn)


def _defunctionalize_top_fn_dispatch_dicts(tree: ast.Module) -> None:
    """Lower top-level `D = {'k': fn, ...}` + `f = D.get(k, dflt); H(f, ...)` to int dispatch."""
    import copy

    top_fns: dict[str, ast.FunctionDef] = {
        st.name: st for st in tree.body if isinstance(st, ast.FunctionDef)
    }
    if not top_fns:
        return

    dropped_stmts: set[ast.stmt] = set()
    generated: list[ast.FunctionDef] = []
    dict_idx = 0

    for st in list(tree.body):
        dname = ""
        val_node: ast.expr | None = None
        if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(
            st.targets[0], ast.Name
        ):
            dname = st.targets[0].id
            val_node = st.value
        elif isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name):
            dname = st.target.id
            val_node = st.value
        if not dname or not isinstance(val_node, ast.Dict) or not val_node.keys:
            continue

        entries: list[tuple[str, str]] = []
        ok_dict = True
        arity = -1
        for k, v in zip(val_node.keys, val_node.values, strict=True):
            if (
                not isinstance(k, ast.Constant)
                or not isinstance(k.value, str)
                or not isinstance(v, ast.Name)
                or v.id not in top_fns
            ):
                ok_dict = False
                break
            tfn = top_fns[v.id]
            if (
                tfn.decorator_list
                or tfn.args.posonlyargs
                or tfn.args.vararg is not None
                or tfn.args.kwonlyargs
                or tfn.args.kwarg is not None
                or tfn.args.defaults
                or _fn_has_value_return(tfn)
            ):
                ok_dict = False
                break
            if arity == -1:
                arity = len(tfn.args.args)
            elif len(tfn.args.args) != arity:
                ok_dict = False
                break
            entries.append((k.value, v.id))
        if not ok_dict or arity < 1 or not entries:
            continue

        # Collect all loads of `dname` — `v = D.get(key[, default_fn])` inside top fns.
        get_sites: list[
            tuple[ast.FunctionDef, ast.Assign, str, ast.expr, str, ast.If | None]
        ] = []
        allowed_load_ids: set[int] = set()
        for fn in top_fns.values():
            for nd in ast.walk(fn):
                if (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Name)
                    and isinstance(nd.value, ast.Call)
                    and isinstance(nd.value.func, ast.Attribute)
                    and nd.value.func.attr == "get"
                    and isinstance(nd.value.func.value, ast.Name)
                    and nd.value.func.value.id == dname
                    and len(nd.value.args) in (1, 2)
                    and not nd.value.keywords
                ):
                    vnm = nd.targets[0].id
                    if len(nd.value.args) == 2:
                        if (
                            isinstance(nd.value.args[1], ast.Name)
                            and nd.value.args[1].id in top_fns
                        ):
                            dft_fn = top_fns[nd.value.args[1].id]
                            if (
                                len(dft_fn.args.args) == arity
                                and not dft_fn.args.defaults
                                and not _fn_has_value_return(dft_fn)
                            ):
                                get_sites.append(
                                    (fn, nd, vnm, nd.value.args[0], dft_fn.name, None)
                                )
                                allowed_load_ids.add(id(nd.value.func.value))
                    else:
                        # Optional `if v is None: def fb(...): ...; v = fb` fallback block.
                        fb_if: ast.If | None = None
                        for st_b in fn.body:
                            if (
                                isinstance(st_b, ast.If)
                                and not st_b.orelse
                                and isinstance(st_b.test, ast.Compare)
                                and len(st_b.test.ops) == 1
                                and isinstance(st_b.test.ops[0], ast.Is)
                                and isinstance(st_b.test.left, ast.Name)
                                and st_b.test.left.id == vnm
                                and len(st_b.test.comparators) == 1
                                and isinstance(st_b.test.comparators[0], ast.Constant)
                                and st_b.test.comparators[0].value is None
                                and len(st_b.body) == 2
                                and isinstance(st_b.body[0], ast.FunctionDef)
                                and len(st_b.body[0].args.args) == arity
                                and not st_b.body[0].args.defaults
                                and not _fn_has_value_return(st_b.body[0])
                                and isinstance(st_b.body[1], ast.Assign)
                                and len(st_b.body[1].targets) == 1
                                and isinstance(st_b.body[1].targets[0], ast.Name)
                                and st_b.body[1].targets[0].id == vnm
                                and isinstance(st_b.body[1].value, ast.Name)
                                and st_b.body[1].value.id == st_b.body[0].name
                            ):
                                fb_if = st_b
                                break
                        get_sites.append((fn, nd, vnm, nd.value.args[0], "", fb_if))
                        allowed_load_ids.add(id(nd.value.func.value))
        if not get_sites:
            continue
        other_ref = False
        for top in tree.body:
            if top is st:
                continue
            for nd in ast.walk(top):
                if isinstance(nd, ast.Name) and nd.id == dname and id(nd) not in allowed_load_ids:
                    other_ref = True
                    break
            if other_ref:
                break
        if other_ref:
            continue

        # Verify every `v = D.get(...)` var is solely passed to one helper `H(v, ...)`.
        helper_target: tuple[ast.FunctionDef, int] | None = None
        helper_calls: list[tuple[ast.Call, ast.Assign, str]] = []
        ok_helpers = True
        for fn, assign_nd, vname, _kexpr, _dflt, fb_if in get_sites:
            uses: list[ast.Call] = []
            use_ids: set[int] = set()
            if fb_if is not None and isinstance(fb_if.test, ast.Compare) and isinstance(
                fb_if.test.left, ast.Name
            ):
                use_ids.add(id(fb_if.test.left))
            for nd in ast.walk(fn):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Name)
                    and nd.func.id in top_fns
                ):
                    for idx, a_expr in enumerate(nd.args):
                        if isinstance(a_expr, ast.Name) and a_expr.id == vname:
                            hfn = top_fns[nd.func.id]
                            if helper_target is None:
                                helper_target = (hfn, idx)
                            elif helper_target != (hfn, idx):
                                ok_helpers = False
                            uses.append(nd)
                            use_ids.add(id(a_expr))
            extra_load = any(
                isinstance(x, ast.Name)
                and x.id == vname
                and isinstance(x.ctx, ast.Load)
                and id(x) not in use_ids
                for x in ast.walk(fn)
            )
            if len(uses) != 1 or extra_load:
                ok_helpers = False
                break
            helper_calls.append((uses[0], assign_nd, vname))
        if not ok_helpers or helper_target is None:
            continue

        hfn, h_idx = helper_target
        if h_idx >= len(hfn.args.args):
            continue
        # Ensure all calls to `hfn` across the module are in `helper_calls`.
        h_call_ids = {id(c) for c, _, _ in helper_calls}
        all_h_calls_ok = True
        for top in tree.body:
            for nd in ast.walk(top):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Name)
                    and nd.func.id == hfn.name
                    and id(nd) not in h_call_ids
                ):
                    all_h_calls_ok = False
                    break
            if not all_h_calls_ok:
                break
        if not all_h_calls_ok:
            continue

        dict_idx += 1
        fn_to_id: dict[str, int] = {}
        ordered_fns: list[str] = []
        for _k, fnm in entries:
            if fnm not in fn_to_id:
                fn_to_id[fnm] = len(ordered_fns) + 1
                ordered_fns.append(fnm)
        for _fn, _as, _vn, _ke, dflt_nm, fb_if in get_sites:
            if dflt_nm and dflt_nm not in fn_to_id:
                fn_to_id[dflt_nm] = len(ordered_fns) + 1
                ordered_fns.append(dflt_nm)
            if fb_if is not None:
                fb_def = fb_if.body[0]
                assert isinstance(fb_def, ast.FunctionDef)
                lifted_fb_nm = f"_fallback_top_{dict_idx}_{len(ordered_fns) + 1}"
                lifted_fb = copy.deepcopy(fb_def)
                lifted_fb.name = lifted_fb_nm
                ast.fix_missing_locations(lifted_fb)
                generated.append(lifted_fb)
                top_fns[lifted_fb_nm] = lifted_fb
                fb_id = len(ordered_fns) + 1
                fn_to_id[lifted_fb_nm] = fb_id
                ordered_fns.append(lifted_fb_nm)
                fb_if.test = ast.Compare(
                    left=ast.Name(id=_vn, ctx=ast.Load()),
                    ops=[ast.Eq()],
                    comparators=[ast.Constant(value=0)],
                )
                fb_if.body = [
                    ast.Assign(
                        targets=[ast.Name(id=_vn, ctx=ast.Store())],
                        value=ast.Constant(value=fb_id),
                    )
                ]
                ast.fix_missing_locations(fb_if)

        lookup_name = f"_lookup_top_{dict_idx}"
        disp_name = f"_dispatch_top_{dict_idx}"
        default_id = fn_to_id[get_sites[0][4]] if get_sites[0][4] else 0

        lookup_body: list[ast.stmt] = []
        for key_str, fnm in entries:
            lookup_body.append(
                ast.If(
                    test=ast.Compare(
                        left=ast.Name(id="_k", ctx=ast.Load()),
                        ops=[ast.Eq()],
                        comparators=[ast.Constant(value=key_str)],
                    ),
                    body=[ast.Return(value=ast.Constant(value=fn_to_id[fnm]))],
                    orelse=[],
                )
            )
        lookup_body.append(ast.Return(value=ast.Constant(value=default_id)))
        lookup_fn = ast.FunctionDef(
            name=lookup_name,
            args=ast.arguments(
                posonlyargs=[],
                args=[ast.arg(arg="_k", annotation=ast.Name(id="str", ctx=ast.Load()))],
                vararg=None,
                kwonlyargs=[],
                kw_defaults=[],
                kwarg=None,
                defaults=[],
            ),
            body=lookup_body,
            decorator_list=[],
            returns=ast.Name(id="int", ctx=ast.Load()),
        )

        sample_fn = top_fns[ordered_fns[0]]
        disp_args = [ast.arg(arg="_cb_id", annotation=ast.Name(id="int", ctx=ast.Load()))]
        call_arg_names: list[str] = []
        for i, sa in enumerate(sample_fn.args.args):
            aname = f"_a{i}"
            call_arg_names.append(aname)
            ann_copy = copy.deepcopy(sa.annotation) if sa.annotation is not None else ast.Name(
                id="Any", ctx=ast.Load()
            )
            disp_args.append(ast.arg(arg=aname, annotation=ann_copy))
        disp_body: list[ast.stmt] = []
        for fnm in ordered_fns:
            disp_body.append(
                ast.If(
                    test=ast.Compare(
                        left=ast.Name(id="_cb_id", ctx=ast.Load()),
                        ops=[ast.Eq()],
                        comparators=[ast.Constant(value=fn_to_id[fnm])],
                    ),
                    body=[
                        ast.Expr(
                            value=ast.Call(
                                func=ast.Name(id=fnm, ctx=ast.Load()),
                                args=[ast.Name(id=an, ctx=ast.Load()) for an in call_arg_names],
                                keywords=[],
                            )
                        ),
                        ast.Return(),
                    ],
                    orelse=[],
                )
            )
        disp_fn = ast.FunctionDef(
            name=disp_name,
            args=ast.arguments(
                posonlyargs=[],
                args=disp_args,
                vararg=None,
                kwonlyargs=[],
                kw_defaults=[],
                kwarg=None,
                defaults=[],
            ),
            body=disp_body,
            decorator_list=[],
            returns=ast.Constant(value=None),
        )
        ast.fix_missing_locations(lookup_fn)
        ast.fix_missing_locations(disp_fn)
        generated.extend([lookup_fn, disp_fn])
        dropped_stmts.add(st)

        for _fn, assign_nd, _vn, kexpr, _dflt, _fb in get_sites:
            assign_nd.value = ast.copy_location(
                ast.Call(
                    func=ast.Name(id=lookup_name, ctx=ast.Load()),
                    args=[kexpr],
                    keywords=[],
                ),
                assign_nd.value,
            )
            ast.fix_missing_locations(assign_nd)

        h_param = hfn.args.args[h_idx]
        h_pname = h_param.arg
        h_param.annotation = ast.Name(id="int", ctx=ast.Load())
        for nd in ast.walk(hfn):
            if (
                isinstance(nd, ast.Call)
                and isinstance(nd.func, ast.Name)
                and nd.func.id == h_pname
                and len(nd.args) == arity
                and not nd.keywords
            ):
                nd.func = ast.copy_location(ast.Name(id=disp_name, ctx=ast.Load()), nd.func)
                nd.args = [ast.Name(id=h_pname, ctx=ast.Load()), *nd.args]
                ast.fix_missing_locations(nd)

    if dropped_stmts:
        tree.body = [s for s in tree.body if s not in dropped_stmts] + generated


def _lower_single_site_captured_nested_cbs(tree: ast.Module) -> None:
    """Lift single-site `Dlg(..., on_save=nested_def)` with captured locals to owner fields."""
    import copy

    from pyfasmc.frontend.compat import _is_stdlib_mod_sym

    def _is_callable_void(ann: ast.expr | None) -> tuple[bool, bool, list[ast.expr]]:
        """Return `(matched, is_optional, param_types)` for `Callable[[...], None] | None`."""
        is_opt = False
        inner = ann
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
        if not isinstance(inner, ast.Subscript):
            return False, False, []
        head_ok = isinstance(inner.value, ast.Name) and (
            inner.value.id == "Callable" or inner.value.id.endswith("__Callable")
        )
        if not head_ok or not isinstance(inner.slice, ast.Tuple) or len(inner.slice.elts) != 2:
            return False, False, []
        arg_list, ret_ann = inner.slice.elts
        if not (isinstance(arg_list, ast.List) and isinstance(ret_ann, ast.Constant)):
            return False, False, []
        if ret_ann.value is not None:
            return False, False, []
        return True, is_opt, list(arg_list.elts)

    user_classes: dict[str, ast.ClassDef] = {
        st.name: st
        for st in tree.body
        if isinstance(st, ast.ClassDef) and not _is_stdlib_mod_sym(st.name)
    }
    if not user_classes:
        return

    ctor_sites: dict[str, list[tuple[ast.Call, ast.ClassDef, ast.FunctionDef, str]]] = {
        cn: [] for cn in user_classes
    }
    outside_ctors: set[str] = set()
    for st in tree.body:
        if isinstance(st, ast.ClassDef) and st.name in user_classes:
            for mem in st.body:
                if isinstance(mem, ast.FunctionDef) and mem.args.args:
                    ow_self = mem.args.args[0].arg
                    for nd in ast.walk(mem):
                        if (
                            isinstance(nd, ast.Call)
                            and isinstance(nd.func, ast.Name)
                            and nd.func.id in user_classes
                        ):
                            ctor_sites[nd.func.id].append((nd, st, mem, ow_self))
                else:
                    for nd in ast.walk(mem):
                        if (
                            isinstance(nd, ast.Call)
                            and isinstance(nd.func, ast.Name)
                            and nd.func.id in user_classes
                        ):
                            outside_ctors.add(nd.func.id)
        else:
            for nd in ast.walk(st):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Name)
                    and nd.func.id in user_classes
                ):
                    outside_ctors.add(nd.func.id)

    counter = 0
    for cls_nm, target_cls in user_classes.items():
        if cls_nm in outside_ctors:
            continue
        sites = ctor_sites[cls_nm]
        if len(sites) != 1:
            continue
        call_nd, owner_cls, owner_fn, ow_self = sites[0]
        if owner_cls is target_cls:
            continue
        init_fn = next(
            (m for m in target_cls.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
            None,
        )
        if init_fn is None or len(init_fn.args.args) < 2:
            continue
        t_self = init_fn.args.args[0].arg
        nested_map = {
            s.name: s for s in owner_fn.body if isinstance(s, ast.FunctionDef)
        }
        owner_locals = _collect_local_names(owner_fn) - {ow_self} - set(nested_map)
        dropped_nested: set[str] = set()
        cap_field_inits: list[tuple[str, ast.expr]] = []
        pre_cap_assigns: list[ast.stmt] = []

        for p_idx, p_arg in enumerate(init_fn.args.args[1:]):
            ok_cb, is_opt, p_types = _is_callable_void(p_arg.annotation)
            if not ok_cb:
                continue
            p_name = p_arg.arg
            kw_hit = next((kw for kw in call_nd.keywords if kw.arg == p_name), None)
            cb_expr: ast.expr | None = None
            if kw_hit is not None:
                cb_expr = kw_hit.value
            elif p_idx < len(call_nd.args):
                cb_expr = call_nd.args[p_idx]
            is_attr_cb = False
            if isinstance(cb_expr, ast.Name) and cb_expr.id in nested_map:
                nfn = nested_map[cb_expr.id]
                if (
                    nfn.decorator_list
                    or nfn.args.posonlyargs
                    or nfn.args.vararg is not None
                    or nfn.args.kwonlyargs
                    or nfn.args.kwarg is not None
                    or nfn.args.defaults
                    or len(nfn.args.args) != len(p_types)
                    or _fn_has_value_return(nfn)
                ):
                    continue
                # Ensure nested fn is referenced only at this single constructor argument.
                n_loads = sum(
                    1
                    for x in ast.walk(owner_fn)
                    if isinstance(x, ast.Name)
                    and x.id == nfn.name
                    and isinstance(x.ctx, ast.Load)
                )
                if n_loads != 1:
                    continue
            elif isinstance(cb_expr, ast.Attribute):
                cur_root: ast.expr = cb_expr.value
                while isinstance(cur_root, ast.Attribute):
                    cur_root = cur_root.value
                if not (isinstance(cur_root, ast.Name) and cur_root.id == ow_self):
                    continue
                is_attr_cb = True
                synth_args = [
                    ast.arg(arg=f"_cb_a{ai}", annotation=copy.deepcopy(pty))
                    for ai, pty in enumerate(p_types)
                ]
                synth_call = ast.Call(
                    func=copy.deepcopy(cb_expr),
                    args=[
                        ast.Name(id=f"_cb_a{ai}", ctx=ast.Load())
                        for ai in range(len(p_types))
                    ],
                    keywords=[],
                )
                nfn = ast.FunctionDef(
                    name=f"_attr_cb_{counter + 1}",
                    args=ast.arguments(
                        posonlyargs=[],
                        args=synth_args,
                        vararg=None,
                        kwonlyargs=[],
                        kw_defaults=[],
                        kwarg=None,
                        defaults=[],
                    ),
                    body=[ast.Expr(value=synth_call)],
                    decorator_list=[],
                    returns=ast.Constant(value=None),
                )
                ast.copy_location(nfn, cb_expr)
            else:
                continue

            assigned_attrs = [
                nd.targets[0].attr
                for nd in ast.walk(init_fn)
                if isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Attribute)
                and isinstance(nd.targets[0].value, ast.Name)
                and nd.targets[0].value.id == t_self
                and isinstance(nd.value, ast.Name)
                and nd.value.id == p_name
            ]
            if len(assigned_attrs) != 1:
                continue
            cb_attr = assigned_attrs[0]

            call_nodes: list[ast.Call] = []
            allowed_ids: set[int] = set()
            ok_attr = True
            for mem in target_cls.body:
                if not isinstance(mem, ast.FunctionDef) or not mem.args.args:
                    continue
                m_self = mem.args.args[0].arg
                for nd in ast.walk(mem):
                    if (
                        mem is init_fn
                        and isinstance(nd, ast.Assign)
                        and len(nd.targets) == 1
                        and isinstance(nd.targets[0], ast.Attribute)
                        and isinstance(nd.targets[0].value, ast.Name)
                        and nd.targets[0].value.id == m_self
                        and nd.targets[0].attr == cb_attr
                        and isinstance(nd.value, ast.Name)
                        and nd.value.id == p_name
                    ):
                        allowed_ids.add(id(nd.targets[0]))
                    elif (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Attribute)
                        and isinstance(nd.func.value, ast.Name)
                        and nd.func.value.id == m_self
                        and nd.func.attr == cb_attr
                        and len(nd.args) == len(p_types)
                        and not nd.keywords
                    ):
                        call_nodes.append(nd)
                        allowed_ids.add(id(nd.func))
                    elif (
                        isinstance(nd, (ast.If, ast.IfExp))
                        and isinstance(nd.test, ast.Attribute)
                        and isinstance(nd.test.value, ast.Name)
                        and nd.test.value.id == m_self
                        and nd.test.attr == cb_attr
                    ):
                        allowed_ids.add(id(nd.test))
                    elif (
                        isinstance(nd, (ast.If, ast.IfExp))
                        and isinstance(nd.test, ast.UnaryOp)
                        and isinstance(nd.test.op, ast.Not)
                        and isinstance(nd.test.operand, ast.Attribute)
                        and isinstance(nd.test.operand.value, ast.Name)
                        and nd.test.operand.value.id == m_self
                        and nd.test.operand.attr == cb_attr
                    ):
                        allowed_ids.add(id(nd.test.operand))
                    elif (
                        isinstance(nd, (ast.If, ast.IfExp))
                        and isinstance(nd.test, ast.BoolOp)
                        and isinstance(nd.test.op, ast.And)
                    ):
                        for val_t in nd.test.values:
                            if (
                                isinstance(val_t, ast.Attribute)
                                and isinstance(val_t.value, ast.Name)
                                and val_t.value.id == m_self
                                and val_t.attr == cb_attr
                            ):
                                allowed_ids.add(id(val_t))
                for nd in ast.walk(mem):
                    if (
                        isinstance(nd, ast.Attribute)
                        and nd.attr == cb_attr
                        and id(nd) not in allowed_ids
                    ):
                        ok_attr = False
                        break
                if not ok_attr:
                    break
            if not ok_attr or not call_nodes:
                continue

            counter += 1
            cid = counter
            nfn_params = {a.arg for a in nfn.args.args}
            nfn_locals = _collect_local_names(nfn) - nfn_params
            cap_vars = sorted(
                (_collect_loaded_names(nfn) - nfn_params - nfn_locals - {ow_self}) & owner_locals
            )
            def _infer_cap_type(
                cv_name: str,
                _ofn: ast.FunctionDef = owner_fn,
                _ocls: ast.ClassDef = owner_cls,
                _oself: str = ow_self,
            ) -> ast.expr:
                for p in (*_ofn.args.posonlyargs, *_ofn.args.args, *_ofn.args.kwonlyargs):
                    if p.arg == cv_name and p.annotation is not None:
                        return copy.deepcopy(p.annotation)
                ow_init_m = next(
                    (
                        m
                        for m in _ocls.body
                        if isinstance(m, ast.FunctionDef) and m.name == "__init__"
                    ),
                    None,
                )
                for st_m in ast.walk(_ofn):
                    if (
                        isinstance(st_m, ast.AnnAssign)
                        and isinstance(st_m.target, ast.Name)
                        and st_m.target.id == cv_name
                    ):
                        return copy.deepcopy(st_m.annotation)
                    if (
                        isinstance(st_m, ast.Assign)
                        and len(st_m.targets) == 1
                        and isinstance(st_m.targets[0], ast.Name)
                        and st_m.targets[0].id == cv_name
                    ):
                        rhs = st_m.value
                        if (
                            isinstance(rhs, ast.Call)
                            and isinstance(rhs.func, ast.Attribute)
                            and isinstance(rhs.func.value, ast.Name)
                            and rhs.func.value.id == _oself
                        ):
                            target_m = next(
                                (
                                    m
                                    for m in _ocls.body
                                    if isinstance(m, ast.FunctionDef) and m.name == rhs.func.attr
                                ),
                                None,
                            )
                            if target_m is not None and target_m.returns is not None:
                                return copy.deepcopy(target_m.returns)
                        elif (
                            isinstance(rhs, ast.Attribute)
                            and isinstance(rhs.value, ast.Name)
                            and rhs.value.id == _oself
                            and ow_init_m is not None
                        ):
                            for ist in ast.walk(ow_init_m):
                                if (
                                    isinstance(ist, ast.AnnAssign)
                                    and isinstance(ist.target, ast.Attribute)
                                    and ist.target.attr == rhs.attr
                                ):
                                    return copy.deepcopy(ist.annotation)
                                if (
                                    isinstance(ist, ast.Assign)
                                    and len(ist.targets) == 1
                                    and isinstance(ist.targets[0], ast.Attribute)
                                    and ist.targets[0].attr == rhs.attr
                                    and isinstance(ist.value, ast.Call)
                                    and isinstance(ist.value.func, ast.Name)
                                    and ist.value.func.id in user_classes
                                ):
                                    return ast.Name(id=ist.value.func.id, ctx=ast.Load())
                        elif isinstance(rhs, ast.Tuple) and len(rhs.elts) == 2 and all(
                            (isinstance(e, ast.Constant) and type(e.value) is int)
                            or (isinstance(e, ast.Attribute) and e.attr in ("row", "col"))
                            for e in rhs.elts
                        ):
                            return ast.Subscript(
                                value=ast.Name(id="tuple", ctx=ast.Load()),
                                slice=ast.Tuple(
                                    elts=[
                                        ast.Name(id="int", ctx=ast.Load()),
                                        ast.Name(id="int", ctx=ast.Load()),
                                    ],
                                    ctx=ast.Load(),
                                ),
                                ctx=ast.Load(),
                            )
                return ast.Name(id="Any", ctx=ast.Load())

            cap_map: dict[str, str] = {}
            any_caps: set[str] = set()
            guard_stmts: list[ast.stmt] = []
            for cv in cap_vars:
                fname = f"_cap_cb_{cid}_{cv}"
                cap_map[cv] = fname
                base_ty = _infer_cap_type(cv)
                is_any = isinstance(base_ty, ast.Name) and base_ty.id == "Any"
                if is_any:
                    any_caps.add(cv)
                field_ty: ast.expr = (
                    base_ty
                    if is_any
                    else ast.BinOp(
                        left=base_ty, op=ast.BitOr(), right=ast.Constant(value=None)
                    )
                )
                cap_field_inits.append((fname, field_ty))
                pre_cap_assigns.append(
                    ast.Assign(
                        targets=[
                            ast.Attribute(
                                value=ast.Name(id=ow_self, ctx=ast.Load()),
                                attr=fname,
                                ctx=ast.Store(),
                            )
                        ],
                        value=ast.Name(id=cv, ctx=ast.Load()),
                    )
                )
                if not is_any:
                    guard_stmts.append(
                        ast.AnnAssign(
                            target=ast.Name(id=cv, ctx=ast.Store()),
                            annotation=copy.deepcopy(field_ty),
                            value=ast.Attribute(
                                value=ast.Name(id=ow_self, ctx=ast.Load()),
                                attr=fname,
                                ctx=ast.Load(),
                            ),
                            simple=1,
                        )
                    )
                    guard_stmts.append(
                        ast.If(
                            test=ast.Compare(
                                left=ast.Name(id=cv, ctx=ast.Load()),
                                ops=[ast.Is()],
                                comparators=[ast.Constant(value=None)],
                            ),
                            body=[ast.Return()],
                            orelse=[],
                        )
                    )

            lifted_name = f"_cap_cb_fn_{cid}"
            lifted_args = [ast.arg(arg=ow_self)]
            for na, pty in zip(nfn.args.args, p_types, strict=True):
                ann_node = copy.deepcopy(na.annotation) if na.annotation is not None else (
                    copy.deepcopy(pty)
                )
                lifted_args.append(ast.arg(arg=na.arg, annotation=ann_node))
            any_cap_map = {cv: cap_map[cv] for cv in any_caps}

            class _CapRw(ast.NodeTransformer):
                def __init__(self, cmap: dict[str, str], s_nm: str) -> None:
                    self._cmap = cmap
                    self._s = s_nm

                def visit_Name(self, n: ast.Name) -> ast.AST:
                    if n.id in self._cmap and isinstance(n.ctx, ast.Load):
                        return ast.copy_location(
                            ast.Attribute(
                                value=ast.Name(id=self._s, ctx=ast.Load()),
                                attr=self._cmap[n.id],
                                ctx=ast.Load(),
                            ),
                            n,
                        )
                    return n

            if any_cap_map:
                cap_rw = _CapRw(any_cap_map, ow_self)
                lifted_body = [*guard_stmts, *(cap_rw.visit(copy.deepcopy(s)) for s in nfn.body)]
            else:
                lifted_body = [*guard_stmts, *(copy.deepcopy(s) for s in nfn.body)]
            lifted_fn = ast.FunctionDef(
                name=lifted_name,
                args=ast.arguments(
                    posonlyargs=[],
                    args=lifted_args,
                    vararg=None,
                    kwonlyargs=[],
                    kw_defaults=[],
                    kwarg=None,
                    defaults=[],
                ),
                body=lifted_body,
                decorator_list=[],
                returns=ast.Constant(value=None),
            )
            ast.copy_location(lifted_fn, nfn)
            ast.fix_missing_locations(lifted_fn)
            owner_cls.body.append(lifted_fn)
            if not is_attr_cb:
                dropped_nested.add(nfn.name)

            new_ann: ast.expr = ast.Name(id=owner_cls.name, ctx=ast.Load())
            if is_opt:
                new_ann = ast.BinOp(
                    left=new_ann, op=ast.BitOr(), right=ast.Constant(value=None)
                )
            p_arg.annotation = new_ann
            if kw_hit is not None:
                kw_hit.value = ast.copy_location(ast.Name(id=ow_self, ctx=ast.Load()), cb_expr)
            else:
                call_nd.args[p_idx] = ast.copy_location(
                    ast.Name(id=ow_self, ctx=ast.Load()), cb_expr
                )
            for cn in call_nodes:
                cn.func = ast.copy_location(
                    ast.Attribute(value=cn.func, attr=lifted_name, ctx=ast.Load()),
                    cn.func,
                )
                ast.fix_missing_locations(cn)

        if dropped_nested:
            owner_fn.body = [
                s
                for s in owner_fn.body
                if not (isinstance(s, ast.FunctionDef) and s.name in dropped_nested)
            ]
            if pre_cap_assigns:
                def _insert_pre(
                    stmts: list[ast.stmt],
                    _cn: ast.Call = call_nd,
                    _pre: list[ast.stmt] = pre_cap_assigns,
                ) -> list[ast.stmt]:
                    out: list[ast.stmt] = []
                    for s in stmts:
                        if any(nd is _cn for nd in ast.walk(s)):
                            out.extend(_pre)
                        out.append(s)
                    return out

                owner_fn.body = _insert_pre(owner_fn.body)
            if cap_field_inits:
                ow_init = next(
                    (
                        m
                        for m in owner_cls.body
                        if isinstance(m, ast.FunctionDef) and m.name == "__init__"
                    ),
                    None,
                )
                if ow_init is not None:
                    decls: list[ast.stmt] = [
                        ast.AnnAssign(
                            target=ast.Attribute(
                                value=ast.Name(id=ow_init.args.args[0].arg, ctx=ast.Load()),
                                attr=fnm,
                                ctx=ast.Store(),
                            ),
                            annotation=ann_t,
                            value=ast.Constant(value=None),
                            simple=0,
                        )
                        for fnm, ann_t in cap_field_inits
                    ]
                    ins_i = (
                        1
                        if ow_init.body
                        and isinstance(ow_init.body[0], ast.Expr)
                        and isinstance(ow_init.body[0].value, ast.Call)
                        and isinstance(ow_init.body[0].value.func, ast.Attribute)
                        and ow_init.body[0].value.func.attr == "__init__"
                        else 0
                    )
                    ow_init.body[ins_i:ins_i] = decls
                    ast.fix_missing_locations(ow_init)
            ast.fix_missing_locations(owner_fn)


def _lower_multi_site_same_owner_nested_cbs(tree: ast.Module) -> None:
    """Lift multi-site same-owner `Dlg(..., on_cb=nested_def)` to an int-dispatched method."""
    import copy

    from pyfasmc.frontend.compat import _is_stdlib_mod_sym

    def _is_callable_void(ann: ast.expr | None) -> tuple[bool, bool, list[ast.expr]]:
        is_opt = False
        inner = ann
        if isinstance(ann, ast.BinOp) and isinstance(ann.op, ast.BitOr):
            if isinstance(ann.right, ast.Constant) and ann.right.value is None:
                inner = ann.left
                is_opt = True
            elif isinstance(ann.left, ast.Constant) and ann.left.value is None:
                inner = ann.right
                is_opt = True
        if not (
            isinstance(inner, ast.Subscript)
            and isinstance(inner.value, ast.Name)
            and (inner.value.id == "Callable" or inner.value.id.endswith("__Callable"))
            and isinstance(inner.slice, ast.Tuple)
            and len(inner.slice.elts) == 2
            and isinstance(inner.slice.elts[0], ast.List)
            and isinstance(inner.slice.elts[1], ast.Constant)
            and inner.slice.elts[1].value is None
        ):
            return False, False, []
        return True, is_opt, list(inner.slice.elts[0].elts)

    user_classes: dict[str, ast.ClassDef] = {
        st.name: st
        for st in tree.body
        if isinstance(st, ast.ClassDef) and not _is_stdlib_mod_sym(st.name)
    }
    if not user_classes:
        return

    ctor_sites: dict[str, list[tuple[ast.Call, ast.ClassDef, ast.FunctionDef, str]]] = {
        nm: [] for nm in user_classes
    }
    outside_ctors: set[str] = set()
    for st in tree.body:
        if isinstance(st, ast.ClassDef) and not _is_stdlib_mod_sym(st.name):
            for mem in st.body:
                if not isinstance(mem, ast.FunctionDef) or not mem.args.args:
                    continue
                m_self = mem.args.args[0].arg
                for nd in ast.walk(mem):
                    if (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Name)
                        and nd.func.id in user_classes
                    ):
                        ctor_sites[nd.func.id].append((nd, st, mem, m_self))
        else:
            for nd in ast.walk(st):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Name)
                    and nd.func.id in user_classes
                ):
                    outside_ctors.add(nd.func.id)

    counter = 0
    for cls_nm, target_cls in user_classes.items():
        if cls_nm in outside_ctors:
            continue
        sites = ctor_sites[cls_nm]
        if len(sites) < 2:
            continue
        owner_cls = sites[0][1]
        if owner_cls is target_cls or any(s[1] is not owner_cls for s in sites):
            continue
        init_fn = next(
            (m for m in target_cls.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
            None,
        )
        if init_fn is None or len(init_fn.args.args) < 2:
            continue
        t_self = init_fn.args.args[0].arg

        def _collect_nested_defs(
            stmts: list[ast.stmt], out: dict[str, tuple[ast.FunctionDef, list[ast.stmt]]]
        ) -> None:
            for s in stmts:
                if isinstance(s, ast.FunctionDef):
                    out.setdefault(s.name, (s, stmts))
                elif isinstance(s, (ast.If, ast.For, ast.While)):
                    _collect_nested_defs(s.body, out)
                    _collect_nested_defs(s.orelse, out)
                elif isinstance(s, ast.With):
                    _collect_nested_defs(s.body, out)
                elif isinstance(s, ast.Try):
                    _collect_nested_defs(s.body, out)
                    for h in s.handlers:
                        _collect_nested_defs(h.body, out)
                    _collect_nested_defs(s.orelse, out)
                    _collect_nested_defs(s.finalbody, out)

        def _insert_pre_stmts(
            stmts: list[ast.stmt], target_call: ast.Call, pre: list[ast.stmt]
        ) -> bool:
            for idx_s, s in enumerate(stmts):
                if not any(nd is target_call for nd in ast.walk(s)):
                    continue
                if isinstance(s, (ast.If, ast.For, ast.While)):
                    if _insert_pre_stmts(s.body, target_call, pre) or _insert_pre_stmts(
                        s.orelse, target_call, pre
                    ):
                        return True
                elif isinstance(s, ast.With):
                    if _insert_pre_stmts(s.body, target_call, pre):
                        return True
                elif isinstance(s, ast.Try) and (
                    _insert_pre_stmts(s.body, target_call, pre)
                    or any(_insert_pre_stmts(h.body, target_call, pre) for h in s.handlers)
                    or _insert_pre_stmts(s.orelse, target_call, pre)
                    or _insert_pre_stmts(s.finalbody, target_call, pre)
                ):
                    return True
                stmts[idx_s:idx_s] = pre
                return True
            return False

        for p_idx, p_arg in enumerate(init_fn.args.args[1:]):
            ok_cb, is_opt, p_types = _is_callable_void(p_arg.annotation)
            if not ok_cb:
                continue
            p_name = p_arg.arg
            site_info: list[
                tuple[
                    ast.Call,
                    ast.FunctionDef,
                    str,
                    ast.FunctionDef,
                    list[ast.stmt],
                    ast.keyword | None,
                ]
            ] = []
            valid_param = True
            for call_nd, _oc, owner_fn, ow_self in sites:
                nested_map: dict[str, tuple[ast.FunctionDef, list[ast.stmt]]] = {}
                _collect_nested_defs(owner_fn.body, nested_map)
                kw_hit = next((kw for kw in call_nd.keywords if kw.arg == p_name), None)
                cb_expr: ast.expr | None = None
                if kw_hit is not None:
                    cb_expr = kw_hit.value
                elif p_idx < len(call_nd.args):
                    cb_expr = call_nd.args[p_idx]
                if not isinstance(cb_expr, ast.Name) or cb_expr.id not in nested_map:
                    valid_param = False
                    break
                nfn, nfn_parent = nested_map[cb_expr.id]
                if (
                    nfn.decorator_list
                    or nfn.args.posonlyargs
                    or nfn.args.vararg is not None
                    or nfn.args.kwonlyargs
                    or nfn.args.kwarg is not None
                    or nfn.args.defaults
                    or len(nfn.args.args) != len(p_types)
                    or _fn_has_value_return(nfn)
                ):
                    valid_param = False
                    break
                n_loads = sum(
                    1
                    for x in ast.walk(owner_fn)
                    if isinstance(x, ast.Name)
                    and x.id == nfn.name
                    and isinstance(x.ctx, ast.Load)
                )
                if n_loads != 1:
                    valid_param = False
                    break
                site_info.append((call_nd, owner_fn, ow_self, nfn, nfn_parent, kw_hit))
            if not valid_param or not site_info:
                continue
            # Require unique nested def per site and single field assignment in target __init__.
            assigned_attrs = [
                nd.targets[0].attr
                for nd in ast.walk(init_fn)
                if isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Attribute)
                and isinstance(nd.targets[0].value, ast.Name)
                and nd.targets[0].value.id == t_self
                and isinstance(nd.value, ast.Name)
                and nd.value.id == p_name
            ]
            if len(assigned_attrs) != 1:
                continue
            cb_attr = assigned_attrs[0]
            call_nodes: list[ast.Call] = []
            allowed_ids: set[int] = set()
            ok_attr = True
            for mem in target_cls.body:
                if not isinstance(mem, ast.FunctionDef) or not mem.args.args:
                    continue
                m_self = mem.args.args[0].arg
                for nd in ast.walk(mem):
                    if (
                        mem is init_fn
                        and isinstance(nd, ast.Assign)
                        and len(nd.targets) == 1
                        and isinstance(nd.targets[0], ast.Attribute)
                        and isinstance(nd.targets[0].value, ast.Name)
                        and nd.targets[0].value.id == m_self
                        and nd.targets[0].attr == cb_attr
                        and isinstance(nd.value, ast.Name)
                        and nd.value.id == p_name
                    ):
                        allowed_ids.add(id(nd.targets[0]))
                    elif (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Attribute)
                        and isinstance(nd.func.value, ast.Name)
                        and nd.func.value.id == m_self
                        and nd.func.attr == cb_attr
                        and len(nd.args) == len(p_types)
                        and not nd.keywords
                    ):
                        call_nodes.append(nd)
                        allowed_ids.add(id(nd.func))
                    elif (
                        isinstance(nd, (ast.If, ast.IfExp))
                        and isinstance(nd.test, ast.Attribute)
                        and isinstance(nd.test.value, ast.Name)
                        and nd.test.value.id == m_self
                        and nd.test.attr == cb_attr
                    ):
                        allowed_ids.add(id(nd.test))
                    elif (
                        isinstance(nd, (ast.If, ast.IfExp))
                        and isinstance(nd.test, ast.UnaryOp)
                        and isinstance(nd.test.op, ast.Not)
                        and isinstance(nd.test.operand, ast.Attribute)
                        and isinstance(nd.test.operand.value, ast.Name)
                        and nd.test.operand.value.id == m_self
                        and nd.test.operand.attr == cb_attr
                    ):
                        allowed_ids.add(id(nd.test.operand))
                    elif (
                        isinstance(nd, (ast.If, ast.IfExp))
                        and isinstance(nd.test, ast.BoolOp)
                        and isinstance(nd.test.op, ast.And)
                    ):
                        for val_t in nd.test.values:
                            if (
                                isinstance(val_t, ast.Attribute)
                                and isinstance(val_t.value, ast.Name)
                                and val_t.value.id == m_self
                                and val_t.attr == cb_attr
                            ):
                                allowed_ids.add(id(val_t))
                for nd in ast.walk(mem):
                    if (
                        isinstance(nd, ast.Attribute)
                        and nd.attr == cb_attr
                        and id(nd) not in allowed_ids
                    ):
                        ok_attr = False
                        break
                if not ok_attr:
                    break
            if not ok_attr or not call_nodes:
                continue

            counter += 1
            group_id = counter
            disp_name = f"_cap_mcb_disp_{group_id}"
            id_param = f"{p_name}_id"
            id_attr = f"{cb_attr}_id"
            site_entries: list[tuple[int, str]] = []
            cap_field_inits: list[tuple[str, ast.expr]] = []

            for s_idx, (call_nd, owner_fn, ow_self, nfn, nfn_parent, kw_hit) in enumerate(
                site_info, start=1
            ):
                owner_locals = _collect_local_names(owner_fn) - {ow_self} - {nfn.name}
                nfn_params = {a.arg for a in nfn.args.args}
                nfn_locals = _collect_local_names(nfn) - nfn_params
                cap_vars = sorted(
                    (_collect_loaded_names(nfn) - nfn_params - nfn_locals - {ow_self})
                    & owner_locals
                )
                guard_stmts: list[ast.stmt] = []
                pre_assigns: list[ast.stmt] = []
                for cv in cap_vars:
                    base_ty: ast.expr = ast.Name(id="Any", ctx=ast.Load())
                    for p_o in (
                        *owner_fn.args.posonlyargs,
                        *owner_fn.args.args,
                        *owner_fn.args.kwonlyargs,
                    ):
                        if p_o.arg == cv and p_o.annotation is not None:
                            base_ty = copy.deepcopy(p_o.annotation)
                            break
                    fname = f"_cap_mcb_{group_id}_{s_idx}_{cv}"
                    field_ty: ast.expr = ast.BinOp(
                        left=base_ty, op=ast.BitOr(), right=ast.Constant(value=None)
                    )
                    cap_field_inits.append((fname, field_ty))
                    pre_assigns.append(
                        ast.Assign(
                            targets=[
                                ast.Attribute(
                                    value=ast.Name(id=ow_self, ctx=ast.Load()),
                                    attr=fname,
                                    ctx=ast.Store(),
                                )
                            ],
                            value=ast.Name(id=cv, ctx=ast.Load()),
                        )
                    )
                    guard_stmts.append(
                        ast.AnnAssign(
                            target=ast.Name(id=cv, ctx=ast.Store()),
                            annotation=copy.deepcopy(field_ty),
                            value=ast.Attribute(
                                value=ast.Name(id=ow_self, ctx=ast.Load()),
                                attr=fname,
                                ctx=ast.Load(),
                            ),
                            simple=1,
                        )
                    )
                    guard_stmts.append(
                        ast.If(
                            test=ast.Compare(
                                left=ast.Name(id=cv, ctx=ast.Load()),
                                ops=[ast.Is()],
                                comparators=[ast.Constant(value=None)],
                            ),
                            body=[ast.Return()],
                            orelse=[],
                        )
                    )
                lifted_name = f"_cap_mcb_fn_{group_id}_{s_idx}"
                lifted_args = [ast.arg(arg=ow_self)] + [
                    ast.arg(
                        arg=na.arg,
                        annotation=copy.deepcopy(na.annotation)
                        if na.annotation is not None
                        else copy.deepcopy(pty),
                    )
                    for na, pty in zip(nfn.args.args, p_types, strict=True)
                ]
                lifted_body = [*guard_stmts, *(copy.deepcopy(s) for s in nfn.body)]
                lifted_fn = ast.FunctionDef(
                    name=lifted_name,
                    args=ast.arguments(
                        posonlyargs=[],
                        args=lifted_args,
                        vararg=None,
                        kwonlyargs=[],
                        kw_defaults=[],
                        kwarg=None,
                        defaults=[],
                    ),
                    body=lifted_body,
                    decorator_list=[],
                    returns=ast.Constant(value=None),
                )
                ast.copy_location(lifted_fn, nfn)
                ast.fix_missing_locations(lifted_fn)
                owner_cls.body.append(lifted_fn)
                site_entries.append((s_idx, lifted_name))

                nfn_parent[:] = [s for s in nfn_parent if s is not nfn]
                if pre_assigns:
                    _insert_pre_stmts(owner_fn.body, call_nd, pre_assigns)
                if kw_hit is not None:
                    kw_hit.value = ast.Name(id=ow_self, ctx=ast.Load())
                else:
                    call_nd.args[p_idx] = ast.Name(id=ow_self, ctx=ast.Load())
                call_nd.keywords.append(
                    ast.keyword(arg=id_param, value=ast.Constant(value=s_idx))
                )
                ast.fix_missing_locations(call_nd)

            if cap_field_inits:
                ow_init = next(
                    (
                        m
                        for m in owner_cls.body
                        if isinstance(m, ast.FunctionDef) and m.name == "__init__"
                    ),
                    None,
                )
                if ow_init is not None:
                    decls: list[ast.stmt] = [
                        ast.AnnAssign(
                            target=ast.Attribute(
                                value=ast.Name(id=ow_init.args.args[0].arg, ctx=ast.Load()),
                                attr=fnm,
                                ctx=ast.Store(),
                            ),
                            annotation=ann_t,
                            value=ast.Constant(value=None),
                            simple=0,
                        )
                        for fnm, ann_t in cap_field_inits
                    ]
                    ins_at = 1 if (
                        ow_init.body
                        and isinstance(ow_init.body[0], ast.Expr)
                        and isinstance(ow_init.body[0].value, ast.Call)
                        and isinstance(ow_init.body[0].value.func, ast.Attribute)
                        and ow_init.body[0].value.func.attr == "__init__"
                    ) else 0
                    ow_init.body[ins_at:ins_at] = decls
                    ast.fix_missing_locations(ow_init)

            d_arg_names = [f"_a{ai}" for ai in range(len(p_types))]
            d_args = [
                ast.arg(arg=owner_cls.body[0].args.args[0].arg)
                if isinstance(owner_cls.body[0], ast.FunctionDef) and owner_cls.body[0].args.args
                else ast.arg(arg="self"),
                ast.arg(arg="_cb_id", annotation=ast.Name(id="int", ctx=ast.Load())),
                *[
                    ast.arg(arg=an, annotation=copy.deepcopy(pty))
                    for an, pty in zip(d_arg_names, p_types, strict=True)
                ],
            ]
            d_self = d_args[0].arg
            d_body: list[ast.stmt] = []
            for s_id, lfn in site_entries:
                d_body.append(
                    ast.If(
                        test=ast.Compare(
                            left=ast.Name(id="_cb_id", ctx=ast.Load()),
                            ops=[ast.Eq()],
                            comparators=[ast.Constant(value=s_id)],
                        ),
                        body=[
                            ast.Expr(
                                value=ast.Call(
                                    func=ast.Attribute(
                                        value=ast.Name(id=d_self, ctx=ast.Load()),
                                        attr=lfn,
                                        ctx=ast.Load(),
                                    ),
                                    args=[ast.Name(id=an, ctx=ast.Load()) for an in d_arg_names],
                                    keywords=[],
                                )
                            ),
                            ast.Return(),
                        ],
                        orelse=[],
                    )
                )
            disp_fn = ast.FunctionDef(
                name=disp_name,
                args=ast.arguments(
                    posonlyargs=[],
                    args=d_args,
                    vararg=None,
                    kwonlyargs=[],
                    kw_defaults=[],
                    kwarg=None,
                    defaults=[],
                ),
                body=d_body,
                decorator_list=[],
                returns=ast.Constant(value=None),
            )
            ast.fix_missing_locations(disp_fn)
            owner_cls.body.append(disp_fn)

            new_ann: ast.expr = ast.Name(id=owner_cls.name, ctx=ast.Load())
            if is_opt:
                new_ann = ast.BinOp(
                    left=new_ann, op=ast.BitOr(), right=ast.Constant(value=None)
                )
            p_arg.annotation = new_ann
            init_fn.args.args.append(
                ast.arg(arg=id_param, annotation=ast.Name(id="int", ctx=ast.Load()))
            )
            init_fn.args.defaults.append(ast.Constant(value=0))
            init_fn.body.append(
                ast.AnnAssign(
                    target=ast.Attribute(
                        value=ast.Name(id=t_self, ctx=ast.Load()),
                        attr=id_attr,
                        ctx=ast.Store(),
                    ),
                    annotation=ast.Name(id="int", ctx=ast.Load()),
                    value=ast.Name(id=id_param, ctx=ast.Load()),
                    simple=0,
                )
            )
            ast.fix_missing_locations(init_fn)
            for cn in call_nodes:
                cn.func = ast.Attribute(value=cn.func, attr=disp_name, ctx=ast.Load())
                cn.args = [
                    ast.Attribute(
                        value=ast.Name(id=t_self, ctx=ast.Load()),
                        attr=id_attr,
                        ctx=ast.Load(),
                    ),
                    *cn.args,
                ]
                ast.fix_missing_locations(cn)


def _annotate_callable_nested_def_args(tree: ast.Module) -> None:
    """In `--compat`, fill missing annotations on nested defs passed to `Cls(cb)` params."""
    import copy

    from pyfasmc.frontend.compat import _is_stdlib_mod_sym

    def _unwrap_callable(ann: ast.expr | None) -> tuple[list[ast.expr], ast.expr] | None:
        inner = ann
        if isinstance(ann, ast.BinOp) and isinstance(ann.op, ast.BitOr):
            if isinstance(ann.right, ast.Constant) and ann.right.value is None:
                inner = ann.left
            elif isinstance(ann.left, ast.Constant) and ann.left.value is None:
                inner = ann.right
        elif (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and (ann.value.id == "Optional" or ann.value.id.endswith("__Optional"))
        ):
            inner = ann.slice
        if not isinstance(inner, ast.Subscript):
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

    def _collect_nested_in_branches(stmts: list[ast.stmt]) -> dict[str, list[ast.FunctionDef]]:
        found: dict[str, list[ast.FunctionDef]] = {}
        for s in stmts:
            if isinstance(s, ast.FunctionDef):
                found.setdefault(s.name, []).append(s)
            elif isinstance(s, ast.If):
                for sub_map in (
                    _collect_nested_in_branches(s.body),
                    _collect_nested_in_branches(s.orelse),
                ):
                    for k, vs in sub_map.items():
                        found.setdefault(k, []).extend(vs)
        return found

    user_inits: dict[str, ast.FunctionDef] = {}
    for st in tree.body:
        if isinstance(st, ast.ClassDef) and not _is_stdlib_mod_sym(st.name):
            init_m = next(
                (m for m in st.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
                None,
            )
            if init_m is not None:
                user_inits[st.name] = init_m
    if not user_inits:
        return

    all_fns: list[ast.FunctionDef] = []
    for st in tree.body:
        if isinstance(st, ast.FunctionDef):
            all_fns.append(st)
        elif isinstance(st, ast.ClassDef) and not _is_stdlib_mod_sym(st.name):
            all_fns.extend(m for m in st.body if isinstance(m, ast.FunctionDef))

    for parent in all_fns:
        nested_map = _collect_nested_in_branches(parent.body)
        if not nested_map:
            continue
        for nd in ast.walk(parent):
            if not (
                isinstance(nd, ast.Call)
                and isinstance(nd.func, ast.Name)
                and nd.func.id in user_inits
            ):
                continue
            init_fn = user_inits[nd.func.id]
            for p_idx, p_arg in enumerate(init_fn.args.args[1:]):
                sig = _unwrap_callable(p_arg.annotation)
                if sig is None:
                    continue
                param_tys, ret_ty = sig
                kw_hit = next((kw for kw in nd.keywords if kw.arg == p_arg.arg), None)
                arg_expr: ast.expr | None = None
                if kw_hit is not None:
                    arg_expr = kw_hit.value
                elif p_idx < len(nd.args):
                    arg_expr = nd.args[p_idx]
                if not isinstance(arg_expr, ast.Name) or arg_expr.id not in nested_map:
                    continue
                for nfn in nested_map[arg_expr.id]:
                    if (
                        nfn.args.posonlyargs
                        or nfn.args.vararg is not None
                        or nfn.args.kwonlyargs
                        or nfn.args.kwarg is not None
                        or len(nfn.args.args) != len(param_tys)
                    ):
                        continue
                    changed = False
                    for na, pty in zip(nfn.args.args, param_tys, strict=True):
                        if na.annotation is None:
                            na.annotation = copy.deepcopy(pty)
                            changed = True
                    if nfn.returns is None:
                        nfn.returns = copy.deepcopy(ret_ty)
                        changed = True
                    if changed:
                        ast.fix_missing_locations(nfn)


def _lift_callable_arg_lambdas(tree: ast.Module) -> None:
    """In `--compat`, lift `Cls(..., lambda a, b=d: expr)` to a typed nested def."""
    import copy

    from pyfasmc.frontend.compat import _is_stdlib_mod_sym

    def _unwrap_callable(ann: ast.expr | None) -> tuple[list[ast.expr], ast.expr] | None:
        inner = ann
        if isinstance(ann, ast.BinOp) and isinstance(ann.op, ast.BitOr):
            if isinstance(ann.right, ast.Constant) and ann.right.value is None:
                inner = ann.left
            elif isinstance(ann.left, ast.Constant) and ann.left.value is None:
                inner = ann.right
        elif (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and (ann.value.id == "Optional" or ann.value.id.endswith("__Optional"))
        ):
            inner = ann.slice
        if not isinstance(inner, ast.Subscript):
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

    user_inits: dict[str, ast.FunctionDef] = {}
    for st in tree.body:
        if isinstance(st, ast.ClassDef) and not _is_stdlib_mod_sym(st.name):
            init_m = next(
                (m for m in st.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
                None,
            )
            if init_m is not None:
                user_inits[st.name] = init_m
    if not user_inits:
        return

    counter = 0

    def _rw_block(stmts: list[ast.stmt]) -> list[ast.stmt]:
        nonlocal counter
        out: list[ast.stmt] = []
        for s in stmts:
            if isinstance(s, ast.FunctionDef):
                s.body = _rw_block(s.body)
                out.append(s)
                continue
            if isinstance(s, (ast.If, ast.For, ast.While)):
                s.body = _rw_block(s.body)
                s.orelse = _rw_block(s.orelse)
            elif isinstance(s, ast.With):
                s.body = _rw_block(s.body)
            elif isinstance(s, ast.Try):
                s.body = _rw_block(s.body)
                for h in s.handlers:
                    h.body = _rw_block(h.body)
                s.orelse = _rw_block(s.orelse)
                s.finalbody = _rw_block(s.finalbody)

            hoisted: list[ast.stmt] = []
            # Only inspect direct expressions of `s`, not nested statements/defs.
            direct_roots: list[ast.AST] = []
            if (
                isinstance(s, (ast.Assign, ast.AnnAssign, ast.Expr, ast.Return))
                and s.value is not None
            ):
                direct_roots.append(s.value)
            for root_e in direct_roots:
                for nd in ast.walk(root_e):
                    if not (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Name)
                        and nd.func.id in user_inits
                    ):
                        continue
                    init_fn = user_inits[nd.func.id]
                    for p_idx, p_arg in enumerate(init_fn.args.args[1:]):
                        sig = _unwrap_callable(p_arg.annotation)
                        if sig is None:
                            continue
                        param_tys, ret_ty = sig
                        kw_hit = next((kw for kw in nd.keywords if kw.arg == p_arg.arg), None)
                        cb_expr: ast.expr | None = None
                        if kw_hit is not None:
                            cb_expr = kw_hit.value
                        elif p_idx < len(nd.args):
                            cb_expr = nd.args[p_idx]
                        if not isinstance(cb_expr, ast.Lambda):
                            continue
                        la = cb_expr.args
                        if (
                            la.posonlyargs
                            or la.vararg is not None
                            or la.kwonlyargs
                            or la.kwarg is not None
                            or len(la.args) != len(param_tys)
                        ):
                            continue
                        if any(
                            isinstance(
                                sub,
                                (ast.Lambda, ast.NamedExpr, ast.Yield, ast.YieldFrom, ast.Await),
                            )
                            for sub in ast.walk(cb_expr.body)
                        ):
                            continue
                        counter += 1
                        fname = f"_lam_cb_{counter}"
                        largs = [
                            ast.arg(arg=a.arg, annotation=copy.deepcopy(pty))
                            for a, pty in zip(la.args, param_tys, strict=True)
                        ]
                        is_void_ret = (
                            isinstance(ret_ty, ast.Constant) and ret_ty.value is None
                        )
                        lbody: list[ast.stmt] = (
                            [ast.Expr(value=copy.deepcopy(cb_expr.body))]
                            if is_void_ret
                            else [ast.Return(value=copy.deepcopy(cb_expr.body))]
                        )
                        lfn = ast.FunctionDef(
                            name=fname,
                            args=ast.arguments(
                                posonlyargs=[],
                                args=largs,
                                vararg=None,
                                kwonlyargs=[],
                                kw_defaults=[],
                                kwarg=None,
                                defaults=copy.deepcopy(la.defaults),
                            ),
                            body=lbody,
                            decorator_list=[],
                            returns=copy.deepcopy(ret_ty),
                        )
                        ast.copy_location(lfn, cb_expr)
                        ast.fix_missing_locations(lfn)
                        hoisted.append(lfn)
                        ref = ast.copy_location(ast.Name(id=fname, ctx=ast.Load()), cb_expr)
                        if kw_hit is not None:
                            kw_hit.value = ref
                        else:
                            nd.args[p_idx] = ref
            out.extend(hoisted)
            out.append(s)
        return out

    for st in tree.body:
        if isinstance(st, ast.FunctionDef):
            st.body = _rw_block(st.body)
        elif isinstance(st, ast.ClassDef) and not _is_stdlib_mod_sym(st.name):
            for mem in st.body:
                if isinstance(mem, ast.FunctionDef):
                    mem.body = _rw_block(mem.body)


def _resolve_chain_param_type(
    cls_defs: dict[str, ast.ClassDef],
    owner_cls_name: str,
    chain_path: tuple[str, ...],
) -> str | None:
    """Resolve the type annotation of parameter 1 of `self.<chain>(x)`."""

    def _ann_to_name(ann: ast.expr | None) -> str | None:
        if isinstance(ann, ast.Constant) and isinstance(ann.value, str):
            return ann.value
        if isinstance(ann, ast.Name):
            return ann.id
        return None

    def _base_chain(cname: str) -> list[str]:
        out: list[str] = []
        seen: set[str] = set()
        cur: str | None = cname
        while cur is not None and cur not in seen and cur in cls_defs:
            seen.add(cur)
            out.append(cur)
            cdef = cls_defs[cur]
            nxt: str | None = None
            for b in cdef.bases:
                if isinstance(b, ast.Name) and b.id in cls_defs:
                    nxt = b.id
                    break
            cur = nxt
        return out

    def _field_cls(cname: str, fname: str) -> str | None:
        for anc in _base_chain(cname):
            cdef = cls_defs[anc]
            for nd in ast.walk(cdef):
                if (
                    isinstance(nd, ast.AnnAssign)
                    and isinstance(nd.target, ast.Name)
                    and nd.target.id == fname
                ):
                    nm = _ann_to_name(nd.annotation)
                    if nm in cls_defs:
                        return nm
                if (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Attribute)
                    and isinstance(nd.targets[0].value, ast.Name)
                    and nd.targets[0].value.id == "self"
                    and nd.targets[0].attr == fname
                ):
                    if (
                        isinstance(nd.value, ast.Call)
                        and isinstance(nd.value.func, ast.Name)
                        and nd.value.func.id in cls_defs
                    ):
                        return nd.value.func.id
                    if isinstance(nd.value, ast.Name):
                        init_fn = next(
                            (
                                m
                                for m in cdef.body
                                if isinstance(m, ast.FunctionDef) and m.name == "__init__"
                            ),
                            None,
                        )
                        if init_fn is not None:
                            for a in init_fn.args.args:
                                if a.arg == nd.value.id:
                                    anm = _ann_to_name(a.annotation)
                                    if anm in cls_defs:
                                        return anm
        return None

    tgt_cls = owner_cls_name
    for step in chain_path[:-1]:
        resolved = _field_cls(tgt_cls, step)
        if resolved is None:
            return None
        tgt_cls = resolved
    meth_name = chain_path[-1]
    for anc in _base_chain(tgt_cls):
        mdef = next(
            (
                m
                for m in cls_defs[anc].body
                if isinstance(m, ast.FunctionDef) and m.name == meth_name
            ),
            None,
        )
        if mdef is not None and len(mdef.args.args) >= 2:
            p_ty = _ann_to_name(mdef.args.args[1].annotation)
            if p_ty in ("int", "float", "bool", "str") or (
                p_ty is not None and p_ty in cls_defs
            ):
                return p_ty
    return None


def _extract_self_attr_chain(expr: ast.expr) -> tuple[str, ...] | None:
    """Return `('a', 'b')` for `self.a.b`, else `None`."""
    parts: list[str] = []
    cur: ast.expr = expr
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name) and cur.id == "self" and parts:
        parts.reverse()
        return tuple(parts)
    return None


def _is_zero_arg_callable_ann(ann: ast.expr | None) -> bool:
    inner = ann
    if (
        isinstance(ann, ast.Subscript)
        and isinstance(ann.value, ast.Name)
        and ann.value.id == "Optional"
    ):
        inner = ann.slice
    elif isinstance(ann, ast.BinOp) and isinstance(ann.op, ast.BitOr):
        if isinstance(ann.right, ast.Constant) and ann.right.value is None:
            inner = ann.left
        elif isinstance(ann.left, ast.Constant) and ann.left.value is None:
            inner = ann.right
    return (
        isinstance(inner, ast.Subscript)
        and isinstance(inner.value, ast.Name)
        and inner.value.id == "Callable"
        and isinstance(inner.slice, ast.Tuple)
        and len(inner.slice.elts) == 2
        and isinstance(inner.slice.elts[0], ast.List)
        and len(inner.slice.elts[0].elts) == 0
    )


def _infer_local_type_hint(
    fn: ast.FunctionDef,
    var_name: str,
    known_classes: set[str],
) -> ast.expr | None:
    """Best-effort static annotation for a captured local variable inside `fn`."""
    for nd in ast.walk(fn):
        if (
            isinstance(nd, ast.AnnAssign)
            and isinstance(nd.target, ast.Name)
            and nd.target.id == var_name
        ):
            return copy.deepcopy(nd.annotation)
    for nd in ast.walk(fn):
        if (
            isinstance(nd, ast.Assign)
            and len(nd.targets) == 1
            and isinstance(nd.targets[0], ast.Name)
            and nd.targets[0].id == var_name
        ):
            v = nd.value
            if (
                isinstance(v, ast.Call)
                and isinstance(v.func, ast.Name)
                and v.func.id in known_classes
            ):
                return ast.Name(id=v.func.id, ctx=ast.Load())
            if isinstance(v, ast.Dict) and v.keys and v.values:
                k0, v0 = v.keys[0], v.values[0]
                if (
                    isinstance(k0, ast.Constant)
                    and isinstance(v0, ast.Constant)
                    and isinstance(k0.value, str)
                    and isinstance(v0.value, bool)
                ):
                    return ast.Subscript(
                        value=ast.Name(id="dict", ctx=ast.Load()),
                        slice=ast.Tuple(
                            elts=[
                                ast.Name(id="str", ctx=ast.Load()),
                                ast.Name(id="bool", ctx=ast.Load()),
                            ],
                            ctx=ast.Load(),
                        ),
                        ctx=ast.Load(),
                    )
    return None


def _lower_multi_owner_command_widgets(tree: ast.Module) -> None:
    """Lower widget classes storing 0-arg `command=` across multiple owner classes."""
    cls_defs: dict[str, ast.ClassDef] = {
        st.name: st for st in tree.body if isinstance(st, ast.ClassDef)
    }
    known_classes = set(cls_defs)
    top_names: set[str] = set(cls_defs)
    for st in tree.body:
        if isinstance(st, ast.FunctionDef):
            top_names.add(st.name)
        elif isinstance(st, ast.Import):
            for a in st.names:
                top_names.add(a.asname or a.name.split(".")[0])
        elif isinstance(st, ast.ImportFrom):
            for a in st.names:
                top_names.add(a.asname or a.name)
    cb_box_seq = [0]
    for cls in list(cls_defs.values()):
        init_fn = next(
            (m for m in cls.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
            None,
        )
        if init_fn is None:
            continue
        args = init_fn.args.args
        defaults = init_fn.args.defaults
        if len(args) < 2:
            continue
        def_offset = len(args) - len(defaults)
        cb_candidates: list[tuple[int, str, str, bool]] = []
        for idx in range(1, len(args)):
            is_default_none = False
            if idx >= def_offset:
                d_val = defaults[idx - def_offset]
                if isinstance(d_val, ast.Constant) and d_val.value is None:
                    is_default_none = True
            is_req_callable = (idx < def_offset) and _is_zero_arg_callable_ann(
                args[idx].annotation
            )
            if not is_default_none and not is_req_callable:
                continue
            p_name = args[idx].arg
            assigned_attrs = [
                nd.targets[0].attr
                for nd in ast.walk(init_fn)
                if isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Attribute)
                and isinstance(nd.targets[0].value, ast.Name)
                and nd.targets[0].value.id == "self"
                and isinstance(nd.value, ast.Name)
                and nd.value.id == p_name
            ]
            if len(assigned_attrs) != 1:
                continue
            cb_attr = assigned_attrs[0]
            valid = True
            has_call = False
            call_nodes: set[int] = set()
            truth_nodes: set[int] = set()
            for nd in ast.walk(cls):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Attribute)
                    and isinstance(nd.func.value, ast.Name)
                    and nd.func.value.id == "self"
                    and nd.func.attr == cb_attr
                ):
                    if nd.args or nd.keywords:
                        valid = False
                        break
                    has_call = True
                    call_nodes.add(id(nd.func))
                elif isinstance(nd, ast.If):
                    for sub in ast.walk(nd.test):
                        if (
                            isinstance(sub, ast.Attribute)
                            and isinstance(sub.value, ast.Name)
                            and sub.value.id == "self"
                            and sub.attr == cb_attr
                        ):
                            truth_nodes.add(id(sub))
            if not valid or not has_call:
                continue
            other_loads = any(
                isinstance(nd, ast.Attribute)
                and isinstance(nd.ctx, ast.Load)
                and isinstance(nd.value, ast.Name)
                and nd.value.id == "self"
                and nd.attr == cb_attr
                and id(nd) not in call_nodes
                and id(nd) not in truth_nodes
                for nd in ast.walk(cls)
            )
            if other_loads:
                continue
            cb_candidates.append((idx, p_name, cb_attr, is_default_none))
        if len(cb_candidates) != 1:
            continue
        cb_idx, cb_param, cb_attr, cb_has_default = cb_candidates[0]
        known_params = {a.arg for a in args[1:]}

        # (call, owner_cls, owner_expr, chain, arg_expr, arg_ty,
        #  const_args_src, extra_kws_src, kw_match, box_info)
        sites: list[
            tuple[
                ast.Call,
                str,
                ast.expr,
                tuple[str, ...],
                ast.expr | None,
                str,
                tuple[str, ...],
                tuple[str, ...],
                ast.keyword | None,
                tuple[ast.FunctionDef, ast.FunctionDef, str, list[str], dict[str, ast.expr]]
                | None,
            ]
        ] = []
        all_ok = True
        extra_kw_used = False
        for owner_cls in cls_defs.values():
            for method_fn in owner_cls.body:
                if not isinstance(method_fn, ast.FunctionDef):
                    continue
                local_cls_vars: dict[str, str] = {}
                nested_defs: dict[str, ast.FunctionDef] = {
                    s.name: s for s in method_fn.body if isinstance(s, ast.FunctionDef)
                }
                for l_nd in ast.walk(method_fn):
                    if (
                        isinstance(l_nd, ast.Assign)
                        and len(l_nd.targets) == 1
                        and isinstance(l_nd.targets[0], ast.Name)
                        and isinstance(l_nd.value, ast.Call)
                        and isinstance(l_nd.value.func, ast.Name)
                        and l_nd.value.func.id in known_classes
                    ):
                        local_cls_vars[l_nd.targets[0].id] = l_nd.value.func.id
                for nd in ast.walk(method_fn):
                    if not (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Name)
                        and nd.func.id == cls.name
                    ):
                        continue
                    kw_match: ast.keyword | None = None
                    for kw in nd.keywords:
                        if kw.arg is None:
                            all_ok = False
                            break
                        if kw.arg == cb_param:
                            kw_match = kw
                        elif kw.arg not in known_params:
                            extra_kw_used = True
                    if not all_ok:
                        break
                    val_expr: ast.expr | None = None
                    if kw_match is not None:
                        val_expr = kw_match.value
                    elif len(nd.args) >= cb_idx:
                        val_expr = nd.args[cb_idx - 1]
                    if val_expr is None:
                        continue
                    if isinstance(val_expr, ast.Constant) and val_expr.value is None:
                        sites.append(
                            (
                                nd,
                                owner_cls.name,
                                ast.Name(id="self", ctx=ast.Load()),
                                (),
                                None,
                                "",
                                (),
                                (),
                                kw_match,
                                None,
                            )
                        )
                        continue
                    direct_chain = _extract_self_attr_chain(val_expr)
                    if direct_chain is not None:
                        sites.append(
                            (
                                nd,
                                owner_cls.name,
                                ast.Name(id="self", ctx=ast.Load()),
                                direct_chain,
                                None,
                                "",
                                (),
                                (),
                                kw_match,
                                None,
                            )
                        )
                        continue
                    # Local var bound method: `dlg.destroy` where `dlg = DarkDialog(...)`.
                    if (
                        isinstance(val_expr, ast.Attribute)
                        and isinstance(val_expr.value, ast.Name)
                        and val_expr.value.id in local_cls_vars
                    ):
                        v_cls = local_cls_vars[val_expr.value.id]
                        sites.append(
                            (
                                nd,
                                v_cls,
                                copy.deepcopy(val_expr.value),
                                (val_expr.attr,),
                                None,
                                "",
                                (),
                                (),
                                kw_match,
                                None,
                            )
                        )
                        continue
                    # Local nested 0-arg (or all-defaulted) `def`: wrap captured locals in box cls.
                    if isinstance(val_expr, ast.Name) and val_expr.id in nested_defs:
                        nfn = nested_defs[val_expr.id]
                        if (
                            not nfn.args.vararg
                            and not nfn.args.kwarg
                            and not nfn.args.kwonlyargs
                            and len(nfn.args.defaults) == len(nfn.args.args)
                        ):
                            n_bound = {a.arg for a in nfn.args.args}
                            for sub in ast.walk(nfn):
                                if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                                    n_bound.add(sub.id)
                            free_nms: list[str] = []
                            free_set: set[str] = set()
                            uses_self = False
                            for sub in ast.walk(nfn):
                                if (
                                    isinstance(sub, ast.Name)
                                    and isinstance(sub.ctx, ast.Load)
                                    and sub.id not in n_bound
                                    and sub.id not in top_names
                                ):
                                    if sub.id == "self":
                                        uses_self = True
                                        continue
                                    if sub.id not in free_set:
                                        free_set.add(sub.id)
                                        free_nms.append(sub.id)
                            if not uses_self:
                                f_anns: dict[str, ast.expr] = {}
                                all_typed = True
                                for fnm in free_nms:
                                    ft = _infer_local_type_hint(method_fn, fnm, known_classes)
                                    if ft is None:
                                        all_typed = False
                                        break
                                    f_anns[fnm] = ft
                                if all_typed:
                                    box_cls_nm = f"_PyfasmCbBox_{cb_box_seq[0]}"
                                    cb_box_seq[0] += 1
                                    sites.append(
                                        (
                                            nd,
                                            box_cls_nm,
                                            ast.Name(id=f"_cb_{box_cls_nm}", ctx=ast.Load()),
                                            ("run",),
                                            None,
                                            "",
                                            (),
                                            (),
                                            kw_match,
                                            (method_fn, nfn, box_cls_nm, free_nms, f_anns),
                                        )
                                    )
                                    continue
                    if (
                        isinstance(val_expr, ast.Lambda)
                        and not val_expr.args.posonlyargs
                        and not val_expr.args.kwonlyargs
                        and val_expr.args.vararg is None
                        and val_expr.args.kwarg is None
                        and isinstance(val_expr.body, ast.Call)
                    ):
                        lam_chain = _extract_self_attr_chain(val_expr.body.func)
                        if lam_chain is not None:
                            kws_ok = all(
                                k.arg is not None and isinstance(k.value, ast.Constant)
                                for k in val_expr.body.keywords
                            )
                            extra_kws = tuple(
                                f"{k.arg}={ast.unparse(k.value)}"
                                for k in val_expr.body.keywords
                                if k.arg is not None
                            )

                            def _is_scalar_lit(e: ast.expr) -> bool:
                                if isinstance(e, ast.Constant):
                                    return isinstance(e.value, (bool, int, float, str))
                                return (
                                    isinstance(e, ast.UnaryOp)
                                    and isinstance(e.op, (ast.UAdd, ast.USub))
                                    and isinstance(e.operand, ast.Constant)
                                    and isinstance(e.operand.value, (int, float))
                                    and not isinstance(e.operand.value, bool)
                                )

                            if kws_ok and not val_expr.args.args and all(
                                _is_scalar_lit(a) for a in val_expr.body.args
                            ):
                                c_args = tuple(ast.unparse(a) for a in val_expr.body.args)
                                sites.append(
                                    (
                                        nd,
                                        owner_cls.name,
                                        ast.Name(id="self", ctx=ast.Load()),
                                        lam_chain,
                                        None,
                                        "",
                                        c_args,
                                        extra_kws,
                                        kw_match,
                                        None,
                                    )
                                )
                                continue
                            if (
                                kws_ok
                                and len(val_expr.args.args) == 1
                                and len(val_expr.args.defaults) == 1
                                and len(val_expr.body.args) == 1
                                and isinstance(val_expr.body.args[0], ast.Name)
                                and val_expr.body.args[0].id == val_expr.args.args[0].arg
                            ):
                                p_ty = _resolve_chain_param_type(
                                    cls_defs, owner_cls.name, lam_chain
                                )
                                if p_ty is not None:
                                    cap_expr = val_expr.args.defaults[0]
                                    sites.append(
                                        (
                                            nd,
                                            owner_cls.name,
                                            ast.Name(id="self", ctx=ast.Load()),
                                            lam_chain,
                                            cap_expr,
                                            p_ty,
                                            (),
                                            extra_kws,
                                            kw_match,
                                            None,
                                        )
                                    )
                                    continue
                    all_ok = False
                    break
                if not all_ok:
                    break
            if not all_ok:
                break
        if not all_ok or not sites:
            continue

        top_stray = False
        for st in tree.body:
            if isinstance(st, ast.ClassDef):
                continue
            for nd in ast.walk(st):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Name)
                    and nd.func.id == cls.name
                ):
                    top_stray = True
                    break
            if top_stray:
                break
        if top_stray:
            continue

        owners_ordered: list[str] = []
        owner_idx: dict[str, int] = {}
        arg_tys_ordered: list[str] = []
        arg_ty_set: set[str] = set()
        dispatch_entries: list[
            tuple[int, int, tuple[str, ...], str, tuple[str, ...], tuple[str, ...]]
        ] = []
        key_to_id: dict[
            tuple[str, tuple[str, ...], str, tuple[str, ...], tuple[str, ...]], int
        ] = {}
        for _call, o_cls, _oexpr, chain, _cap, a_ty, c_args, e_kws, _kw, _binfo in sites:
            if not chain:
                continue
            if o_cls not in owner_idx:
                owner_idx[o_cls] = len(owners_ordered)
                owners_ordered.append(o_cls)
            if a_ty and a_ty not in arg_ty_set:
                arg_ty_set.add(a_ty)
                arg_tys_ordered.append(a_ty)
            dkey = (o_cls, chain, a_ty, c_args, e_kws)
            if dkey not in key_to_id:
                cid = len(key_to_id) + 1
                key_to_id[dkey] = cid
                dispatch_entries.append((cid, owner_idx[o_cls], chain, a_ty, c_args, e_kws))
        if not dispatch_entries:
            continue

        # Synthesize closure box classes for any nested-def sites before rewriting call sites.
        cls_insert_pos = tree.body.index(cls)
        boxed_nested: list[tuple[ast.FunctionDef, ast.FunctionDef]] = []
        for call_b, _o_cls, _oexpr, _chain, _cap, _aty, _ca, _ek, _kw, binfo in sites:
            if binfo is None:
                continue
            method_fn, nfn, box_cls_nm, free_nms, f_anns = binfo
            boxed_nested.append((method_fn, nfn))
            box_body: list[ast.stmt] = []
            init_body: list[ast.stmt] = []
            for fnm in free_nms:
                opt_ann = ast.BinOp(
                    left=copy.deepcopy(f_anns[fnm]),
                    op=ast.BitOr(),
                    right=ast.Constant(value=None),
                )
                box_body.append(
                    ast.AnnAssign(
                        target=ast.Name(id=fnm, ctx=ast.Store()),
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
                                attr=fnm,
                                ctx=ast.Store(),
                            )
                        ],
                        value=ast.Constant(value=None),
                    )
                )
            box_body.append(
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
                    body=init_body or [ast.Pass()],
                    decorator_list=[],
                    returns=ast.Constant(value=None),
                )
            )
            run_body_raw = copy.deepcopy(nfn.body)
            free_s = set(free_nms)

            class _BoxLoadRw(ast.NodeTransformer):
                def __init__(self, fset: set[str]) -> None:
                    self._fset = fset

                def visit_Name(self, node: ast.Name) -> ast.AST:
                    if isinstance(node.ctx, ast.Load) and node.id in self._fset:
                        return ast.copy_location(
                            ast.Attribute(
                                value=ast.Name(id="self", ctx=ast.Load()),
                                attr=node.id,
                                ctx=ast.Load(),
                            ),
                            node,
                        )
                    return node

            blr = _BoxLoadRw(free_s)
            run_stmts = [blr.visit(s) for s in run_body_raw]
            guard_test: ast.expr | None = None
            for fnm in free_nms:
                cmp_nn = ast.Compare(
                    left=ast.Attribute(
                        value=ast.Name(id="self", ctx=ast.Load()),
                        attr=fnm,
                        ctx=ast.Load(),
                    ),
                    ops=[ast.IsNot()],
                    comparators=[ast.Constant(value=None)],
                )
                guard_test = (
                    cmp_nn
                    if guard_test is None
                    else ast.BoolOp(op=ast.And(), values=[guard_test, cmp_nn])
                )
            final_run_body: list[ast.stmt] = (
                [ast.If(test=guard_test, body=run_stmts, orelse=[])]
                if guard_test is not None
                else run_stmts
            )
            box_body.append(
                ast.FunctionDef(
                    name="run",
                    args=ast.arguments(
                        posonlyargs=[],
                        args=[ast.arg(arg="self")],
                        vararg=None,
                        kwonlyargs=[],
                        kw_defaults=[],
                        kwarg=None,
                        defaults=[],
                    ),
                    body=final_run_body,
                    decorator_list=[],
                    returns=ast.Constant(value=None),
                )
            )
            box_cls_def = ast.ClassDef(
                name=box_cls_nm,
                bases=[],
                keywords=[],
                body=box_body,
                decorator_list=[],
            )
            ast.fix_missing_locations(box_cls_def)
            tree.body.insert(cls_insert_pos, box_cls_def)
            cls_insert_pos += 1
            box_var_nm = f"_cb_{box_cls_nm}"
            # Insert box creation before the statement holding `call_b` and wire late fields after.
            new_m_body: list[ast.stmt] = []
            for m_st in method_fn.body:
                contains_call = any(sub is call_b for sub in ast.walk(m_st))
                if not contains_call:
                    new_m_body.append(m_st)
                    continue
                lhs_nm = (
                    m_st.targets[0].id
                    if isinstance(m_st, ast.Assign)
                    and len(m_st.targets) == 1
                    and isinstance(m_st.targets[0], ast.Name)
                    else None
                )
                new_m_body.append(
                    ast.Assign(
                        targets=[ast.Name(id=box_var_nm, ctx=ast.Store())],
                        value=ast.Call(
                            func=ast.Name(id=box_cls_nm, ctx=ast.Load()),
                            args=[],
                            keywords=[],
                        ),
                    )
                )
                for fnm in free_nms:
                    if fnm == lhs_nm:
                        continue
                    new_m_body.append(
                        ast.Assign(
                            targets=[
                                ast.Attribute(
                                    value=ast.Name(id=box_var_nm, ctx=ast.Load()),
                                    attr=fnm,
                                    ctx=ast.Store(),
                                )
                            ],
                            value=ast.Name(id=fnm, ctx=ast.Load()),
                        )
                    )
                new_m_body.append(m_st)
                if lhs_nm is not None and lhs_nm in free_nms:
                    new_m_body.append(
                        ast.Assign(
                            targets=[
                                ast.Attribute(
                                    value=ast.Name(id=box_var_nm, ctx=ast.Load()),
                                    attr=lhs_nm,
                                    ctx=ast.Store(),
                                )
                            ],
                            value=ast.Name(id=lhs_nm, ctx=ast.Load()),
                        )
                    )
            method_fn.body = new_m_body
            ast.fix_missing_locations(method_fn)

        args[cb_idx].annotation = ast.Name(id="int", ctx=ast.Load())
        if cb_has_default:
            defaults[cb_idx - def_offset] = ast.Constant(value=0)
        if init_fn.args.kwarg is not None and not extra_kw_used:
            kw_nm = init_fn.args.kwarg.arg
            init_fn.args.kwarg = None
            for nd in ast.walk(init_fn):
                if isinstance(nd, ast.Call):
                    nd.keywords = [
                        kw
                        for kw in nd.keywords
                        if not (
                            kw.arg is None
                            and isinstance(kw.value, ast.Name)
                            and kw.value.id == kw_nm
                        )
                    ]

        field_anns: list[ast.stmt] = [
            ast.AnnAssign(
                target=ast.Name(id=cb_attr, ctx=ast.Store()),
                annotation=ast.Name(id="int", ctx=ast.Load()),
                value=None,
                simple=1,
            )
        ]
        for o_i, o_cls_nm in enumerate(owners_ordered):
            p_nm = f"_pyfasm_owner_{o_i}"
            ann_node: ast.expr = ast.BinOp(
                left=ast.Name(id=o_cls_nm, ctx=ast.Load()),
                op=ast.BitOr(),
                right=ast.Constant(value=None),
            )
            init_fn.args.args.append(ast.arg(arg=p_nm, annotation=copy.deepcopy(ann_node)))
            init_fn.args.defaults.append(ast.Constant(value=None))
            field_anns.append(
                ast.AnnAssign(
                    target=ast.Name(id=p_nm, ctx=ast.Store()),
                    annotation=ann_node,
                    value=None,
                    simple=1,
                )
            )
            init_fn.body.insert(
                0,
                ast.Assign(
                    targets=[
                        ast.Attribute(
                            value=ast.Name(id="self", ctx=ast.Load()),
                            attr=p_nm,
                            ctx=ast.Store(),
                        )
                    ],
                    value=ast.Name(id=p_nm, ctx=ast.Load()),
                ),
            )

        def _arg_default(ty_nm: str) -> ast.expr:
            if ty_nm == "int":
                return ast.Constant(value=0)
            if ty_nm == "float":
                return ast.Constant(value=0.0)
            if ty_nm == "bool":
                return ast.Constant(value=False)
            if ty_nm == "str":
                return ast.Constant(value="")
            return ast.Constant(value=None)

        def _arg_ann(ty_nm: str) -> ast.expr:
            if ty_nm in ("int", "float", "bool", "str"):
                return ast.Name(id=ty_nm, ctx=ast.Load())
            return ast.BinOp(
                left=ast.Name(id=ty_nm, ctx=ast.Load()),
                op=ast.BitOr(),
                right=ast.Constant(value=None),
            )

        for a_ty in arg_tys_ordered:
            p_nm = f"_pyfasm_arg_{a_ty}"
            ann_a = _arg_ann(a_ty)
            init_fn.args.args.append(ast.arg(arg=p_nm, annotation=copy.deepcopy(ann_a)))
            init_fn.args.defaults.append(_arg_default(a_ty))
            field_anns.append(
                ast.AnnAssign(
                    target=ast.Name(id=p_nm, ctx=ast.Store()),
                    annotation=ann_a,
                    value=None,
                    simple=1,
                )
            )
            init_fn.body.insert(
                0,
                ast.Assign(
                    targets=[
                        ast.Attribute(
                            value=ast.Name(id="self", ctx=ast.Load()),
                            attr=p_nm,
                            ctx=ast.Store(),
                        )
                    ],
                    value=ast.Name(id=p_nm, ctx=ast.Load()),
                ),
            )

        fire_name = f"_pyfasm_fire_{cb_attr}"
        branch_lines: list[str] = []
        for idx_e, (cid, o_i, chain, a_ty, c_args, e_kws) in enumerate(dispatch_entries):
            kw_if = "if" if idx_e == 0 else "elif"
            target_expr = f"self._pyfasm_owner_{o_i}." + ".".join(chain)
            call_parts: list[str] = list(c_args)
            guard = f"self._pyfasm_owner_{o_i} is not None"
            if a_ty:
                call_parts.append(f"self._pyfasm_arg_{a_ty}")
                if a_ty not in ("int", "float", "bool", "str"):
                    guard += f" and self._pyfasm_arg_{a_ty} is not None"
            call_parts.extend(e_kws)
            branch_lines.append(
                f"    {kw_if} self.{cb_attr} == {cid}:\n"
                f"        if {guard}:\n"
                f"            {target_expr}({', '.join(call_parts)})"
            )
        fire_src = f"def {fire_name}(self) -> None:\n" + "\n".join(branch_lines) + "\n"
        fire_fn = ast.parse(fire_src).body[0]

        class _CbUserRw(ast.NodeTransformer):
            def __init__(self, attr_nm: str, fn_nm: str, tnodes: set[int]) -> None:
                self._attr_nm = attr_nm
                self._fn_nm = fn_nm
                self._tnodes = tnodes

            def visit_Call(self, node: ast.Call) -> ast.AST:
                self.generic_visit(node)
                if (
                    isinstance(node.func, ast.Attribute)
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "self"
                    and node.func.attr == self._attr_nm
                ):
                    return ast.copy_location(
                        ast.Call(
                            func=ast.Attribute(
                                value=node.func.value,
                                attr=self._fn_nm,
                                ctx=ast.Load(),
                            ),
                            args=[],
                            keywords=[],
                        ),
                        node,
                    )
                return node

            def visit_Attribute(self, node: ast.Attribute) -> ast.AST:
                if (
                    isinstance(node.ctx, ast.Load)
                    and isinstance(node.value, ast.Name)
                    and node.value.id == "self"
                    and node.attr == self._attr_nm
                    and id(node) in self._tnodes
                ):
                    return ast.copy_location(
                        ast.Compare(
                            left=node,
                            ops=[ast.NotEq()],
                            comparators=[ast.Constant(value=0)],
                        ),
                        node,
                    )
                return node

        _CbUserRw(cb_attr, fire_name, truth_nodes).visit(cls)
        cls.body[0:0] = field_anns
        cls.body.append(fire_fn)

        for call, o_cls, o_expr, chain, cap_expr_s, a_ty, c_args, e_kws, kw_match, _bi in sites:
            cid = key_to_id[(o_cls, chain, a_ty, c_args, e_kws)] if chain else 0
            if kw_match is not None:
                kw_match.value = ast.copy_location(ast.Constant(value=cid), kw_match.value)
            else:
                call.args[cb_idx - 1] = ast.copy_location(
                    ast.Constant(value=cid), call.args[cb_idx - 1]
                )
            if chain:
                o_i = owner_idx[o_cls]
                call.keywords.append(
                    ast.keyword(
                        arg=f"_pyfasm_owner_{o_i}",
                        value=copy.deepcopy(o_expr),
                    )
                )
                if a_ty and cap_expr_s is not None:
                    call.keywords.append(
                        ast.keyword(
                            arg=f"_pyfasm_arg_{a_ty}",
                            value=cap_expr_s,
                        )
                    )
        for m_fn, n_fn in boxed_nested:
            still_ref = any(
                isinstance(sub, ast.Name)
                and isinstance(sub.ctx, ast.Load)
                and sub.id == n_fn.name
                for s in m_fn.body
                if s is not n_fn
                for sub in ast.walk(s)
            )
            if not still_ref:
                m_fn.body = [s for s in m_fn.body if s is not n_fn]
        ast.fix_missing_locations(cls)


def _hoist_walrus_into_stmts(expr: ast.expr) -> tuple[list[ast.stmt], ast.expr]:
    """Extract `name := val` inside `expr` into preceding assignments."""
    hoisted: list[ast.stmt] = []

    class _Rw(ast.NodeTransformer):
        def visit_Lambda(self, node: ast.Lambda) -> ast.AST:
            return node

        def visit_NamedExpr(self, node: ast.NamedExpr) -> ast.AST:
            val = self.visit(node.value)
            assert isinstance(val, ast.expr)
            asg = ast.Assign(
                targets=[ast.Name(id=node.target.id, ctx=ast.Store())],
                value=val,
            )
            ast.copy_location(asg, node)
            ast.fix_missing_locations(asg)
            hoisted.append(asg)
            ref = ast.Name(id=node.target.id, ctx=ast.Load())
            return ast.copy_location(ref, node)

    rewritten = _Rw().visit(copy.deepcopy(expr))
    assert isinstance(rewritten, ast.expr)
    return hoisted, rewritten


def _lower_optional_bound_method_cb_params(tree: ast.Module) -> None:
    """Lower `p: Optional[Callable[...]] = None` passed a single `(Class, method)` bound method."""

    def _is_opt_callable_ann(ann: ast.expr | None) -> str | None:
        inner: ast.expr | None = None
        if (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and ann.value.id == "Optional"
        ):
            inner = ann.slice
        elif isinstance(ann, ast.BinOp) and isinstance(ann.op, ast.BitOr):
            if isinstance(ann.right, ast.Constant) and ann.right.value is None:
                inner = ann.left
            elif isinstance(ann.left, ast.Constant) and ann.left.value is None:
                inner = ann.right
        if (
            isinstance(inner, ast.Subscript)
            and isinstance(inner.value, ast.Name)
            and inner.value.id == "Callable"
        ):
            return ast.dump(inner)
        if isinstance(inner, ast.Name) and inner.id == "Callable":
            return "Callable"
        return None

    # Map every FunctionDef node id to its enclosing user class name (when `self` is in scope).
    fn_owner_cls: dict[int, str] = {}
    all_fns: list[ast.FunctionDef] = []

    def _walk_scope(stmts: list[ast.stmt], cur_cls: str | None) -> None:
        for st in stmts:
            if isinstance(st, ast.ClassDef):
                c_name = st.name if not st.name.startswith("mod_") else None
                _walk_scope(st.body, c_name)
            elif isinstance(st, ast.FunctionDef):
                all_fns.append(st)
                if cur_cls is not None:
                    fn_owner_cls[id(st)] = cur_cls
                _walk_scope(st.body, cur_cls)
            elif isinstance(st, (ast.If, ast.For, ast.While)):
                _walk_scope(st.body, cur_cls)
                _walk_scope(st.orelse, cur_cls)
            elif isinstance(st, ast.With):
                _walk_scope(st.body, cur_cls)
            elif isinstance(st, ast.Try):
                _walk_scope(st.body, cur_cls)
                for h in st.handlers:
                    _walk_scope(h.body, cur_cls)
                _walk_scope(st.orelse, cur_cls)
                _walk_scope(st.finalbody, cur_cls)

    _walk_scope(tree.body, None)

    # Group candidate parameters by (param_name, callable_sig_dump).
    groups: dict[tuple[str, str], list[tuple[ast.FunctionDef, ast.arg]]] = {}
    for fn in all_fns:
        pos_args = fn.args.args
        n_def = len(fn.args.defaults)
        def_start = len(pos_args) - n_def
        for idx, arg in enumerate(pos_args):
            sig_key = _is_opt_callable_ann(arg.annotation)
            if sig_key is None:
                continue
            d_node = fn.args.defaults[idx - def_start] if idx >= def_start else None
            has_none_def = isinstance(d_node, ast.Constant) and d_node.value is None
            if has_none_def:
                groups.setdefault((arg.arg, sig_key), []).append((fn, arg))

    # Build parent map for safe usage validation inside declaring functions.
    for (p_name, _sig_key), decls in groups.items():
        decl_fn_ids = {id(f) for f, _ in decls}
        kw_sites: list[tuple[ast.keyword, ast.expr | None]] = []
        target_pair: tuple[str, str] | None = None
        bad = False
        for fn in all_fns:
            cls_nm = fn_owner_cls.get(id(fn))
            local_cls_vars: dict[str, str] = {}
            for l_nd in ast.walk(fn):
                if (
                    isinstance(l_nd, ast.Assign)
                    and len(l_nd.targets) == 1
                    and isinstance(l_nd.targets[0], ast.Name)
                    and isinstance(l_nd.value, ast.Call)
                    and isinstance(l_nd.value.func, ast.Name)
                    and not l_nd.value.func.id.startswith("mod_")
                ):
                    local_cls_vars[l_nd.targets[0].id] = l_nd.value.func.id
            for nd in ast.walk(fn):
                if not isinstance(nd, ast.Call):
                    continue
                for kw in nd.keywords:
                    if kw.arg != p_name:
                        continue
                    v = kw.value
                    if isinstance(v, ast.Constant) and v.value is None:
                        continue
                    if isinstance(v, ast.Name) and v.id == p_name and id(fn) in decl_fn_ids:
                        continue
                    recv_cls: str | None = None
                    if isinstance(v, ast.Attribute) and isinstance(v.value, ast.Name):
                        if v.value.id == "self" and cls_nm is not None:
                            recv_cls = cls_nm
                        elif v.value.id in local_cls_vars:
                            recv_cls = local_cls_vars[v.value.id]
                    if isinstance(v, ast.Attribute) and recv_cls is not None:
                        pair = (recv_cls, v.attr)
                        if target_pair is None:
                            target_pair = pair
                        elif target_pair != pair:
                            bad = True
                            break
                        kw_sites.append((kw, v.value))
                    else:
                        bad = True
                        break
                if bad:
                    break
            if bad:
                break
        if bad or target_pair is None:
            continue
        owner_cls, method_nm = target_pair
        # Verify all uses of `p_name` in each declaring function are safe.
        call_nodes: list[ast.Call] = []
        if_tests: list[ast.If] = []
        for fn, _arg in decls:
            parents: dict[ast.AST, ast.AST] = {}
            for par in ast.walk(fn):
                for ch in ast.iter_child_nodes(par):
                    parents[ch] = par
            for nd in ast.walk(fn):
                if not (
                    isinstance(nd, ast.Name)
                    and nd.id == p_name
                    and isinstance(nd.ctx, ast.Load)
                ):
                    continue
                par_n = parents.get(nd)
                if isinstance(par_n, ast.Call) and par_n.func is nd:
                    call_nodes.append(par_n)
                elif isinstance(par_n, ast.If) and par_n.test is nd:
                    if_tests.append(par_n)
                elif (
                    isinstance(par_n, ast.keyword) and par_n.value is nd and par_n.arg == p_name
                ) or (
                    isinstance(par_n, ast.Compare)
                    and par_n.left is nd
                    and len(par_n.ops) == 1
                    and isinstance(par_n.ops[0], (ast.Is, ast.IsNot))
                    and len(par_n.comparators) == 1
                    and isinstance(par_n.comparators[0], ast.Constant)
                    and par_n.comparators[0].value is None
                ):
                    continue
                else:
                    bad = True
                    break
            if bad:
                break
        if bad:
            continue
        # Ensure owner_cls defines method_nm as a method taking non-self params.
        cls_def = next(
            (st for st in tree.body if isinstance(st, ast.ClassDef) and st.name == owner_cls),
            None,
        )
        if cls_def is None or not any(
            isinstance(m, ast.FunctionDef) and m.name == method_nm for m in cls_def.body
        ):
            continue
        for _fn, arg in decls:
            arg.annotation = ast.Subscript(
                value=ast.Name(id="Optional", ctx=ast.Load()),
                slice=ast.Name(id=owner_cls, ctx=ast.Load()),
                ctx=ast.Load(),
            )
            ast.fix_missing_locations(arg.annotation)
        for kw, recv_e in kw_sites:
            assert recv_e is not None
            kw.value = ast.copy_location(recv_e, kw.value)
        for c_nd in call_nodes:
            c_nd.func = ast.copy_location(
                ast.Attribute(
                    value=ast.Name(id=p_name, ctx=ast.Load()),
                    attr=method_nm,
                    ctx=ast.Load(),
                ),
                c_nd.func,
            )
            ast.fix_missing_locations(c_nd)
        for if_nd in if_tests:
            cmp_n = ast.Compare(
                left=ast.Name(id=p_name, ctx=ast.Load()),
                ops=[ast.IsNot()],
                comparators=[ast.Constant(value=None)],
            )
            if_nd.test = ast.copy_location(cmp_n, if_nd.test)
            ast.fix_missing_locations(if_nd)


def _lower_tuple_list_lambdas(
    tree: ast.Module,
    generated: list[ast.FunctionDef],
    counter: list[int],
) -> None:
    """Defunctionalize `xs = [(..., lambda a: expr), ...]` iterated via `for ..., fn in xs:`."""
    top_names: set[str] = set()
    for st_t in tree.body:
        if isinstance(st_t, (ast.FunctionDef, ast.ClassDef)):
            top_names.add(st_t.name)
        elif isinstance(st_t, ast.Assign):
            for t in st_t.targets:
                if isinstance(t, ast.Name):
                    top_names.add(t.id)
        elif isinstance(st_t, ast.AnnAssign) and isinstance(st_t.target, ast.Name):
            top_names.add(st_t.target.id)
        elif isinstance(st_t, ast.Import):
            for a in st_t.names:
                top_names.add(a.asname or a.name.split(".")[0])
        elif isinstance(st_t, ast.ImportFrom):
            for a in st_t.names:
                top_names.add(a.asname or a.name)

    def _unwrap_list_tuple_callable_ann(
        ann: ast.expr | None, slot: int
    ) -> tuple[list[ast.expr], ast.expr] | None:
        if not isinstance(ann, ast.Subscript) or not isinstance(ann.value, ast.Name):
            return None
        if ann.value.id not in ("list", "List"):
            return None
        tup_a = ann.slice
        if not isinstance(tup_a, ast.Subscript) or not isinstance(tup_a.value, ast.Name):
            return None
        if tup_a.value.id not in ("tuple", "Tuple") or not isinstance(tup_a.slice, ast.Tuple):
            return None
        if slot >= len(tup_a.slice.elts):
            return None
        c_ann = tup_a.slice.elts[slot]
        if (
            not isinstance(c_ann, ast.Subscript)
            or not isinstance(c_ann.value, ast.Name)
            or c_ann.value.id != "Callable"
            or not isinstance(c_ann.slice, ast.Tuple)
            or len(c_ann.slice.elts) != 2
            or not isinstance(c_ann.slice.elts[0], ast.List)
        ):
            return None
        return list(c_ann.slice.elts[0].elts), c_ann.slice.elts[1]

    def _is_pure_lam(lam: ast.Lambda, enclosing_locals: set[str]) -> bool:
        if (
            lam.args.vararg is not None
            or lam.args.kwarg is not None
            or lam.args.kwonlyargs
            or lam.args.defaults
            or lam.args.posonlyargs
        ):
            return False
        if len(lam.args.args) != 1:
            return False
        param_nm = lam.args.args[0].arg
        bound: set[str] = {param_nm}
        for nd in ast.walk(lam.body):
            if isinstance(nd, ast.NamedExpr):
                bound.add(nd.target.id)
        for nd in ast.walk(lam.body):
            if isinstance(nd, ast.Name) and isinstance(nd.ctx, ast.Load):
                if nd.id in bound:
                    continue
                if nd.id in enclosing_locals and nd.id not in top_names:
                    return False
        return True

    def _process_stmt_list(stmts: list[ast.stmt], enclosing_locals: set[str]) -> None:
        for i, st in enumerate(stmts):
            if isinstance(st, ast.FunctionDef):
                sub_locals = enclosing_locals | _collect_local_names(st)
                _process_stmt_list(st.body, sub_locals)
                continue
            if isinstance(st, ast.ClassDef):
                for m in st.body:
                    if isinstance(m, ast.FunctionDef):
                        sub_locals = _collect_local_names(m)
                        _process_stmt_list(m.body, sub_locals)
                continue
            if isinstance(st, (ast.If, ast.For, ast.While)):
                _process_stmt_list(st.body, enclosing_locals)
                _process_stmt_list(st.orelse, enclosing_locals)
                continue
            if isinstance(st, ast.With):
                _process_stmt_list(st.body, enclosing_locals)
                continue
            if isinstance(st, ast.Try):
                _process_stmt_list(st.body, enclosing_locals)
                for h in st.handlers:
                    _process_stmt_list(h.body, enclosing_locals)
                _process_stmt_list(st.orelse, enclosing_locals)
                _process_stmt_list(st.finalbody, enclosing_locals)
                continue
            if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(
                st.targets[0], ast.Name
            ):
                list_var = st.targets[0].id
                rhs = st.value
                ann_node: ast.expr | None = None
            elif isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name) and (
                st.value is not None
            ):
                list_var = st.target.id
                rhs = st.value
                ann_node = st.annotation
            else:
                continue
            if not isinstance(rhs, ast.List) or not rhs.elts:
                continue
            if not all(isinstance(e, ast.Tuple) and e.elts for e in rhs.elts):
                continue
            first_tup = rhs.elts[0]
            assert isinstance(first_tup, ast.Tuple)
            tup_len = len(first_tup.elts)
            if not all(
                isinstance(e, ast.Tuple) and len(e.elts) == tup_len for e in rhs.elts
            ):
                continue
            cb_slots = [
                k
                for k in range(tup_len)
                if all(
                    isinstance(e, ast.Tuple) and isinstance(e.elts[k], ast.Lambda)
                    for e in rhs.elts
                )
            ]
            if len(cb_slots) != 1:
                continue
            slot = cb_slots[0]
            lams: list[ast.Lambda] = []
            for e in rhs.elts:
                assert isinstance(e, ast.Tuple)
                lam_e = e.elts[slot]
                assert isinstance(lam_e, ast.Lambda)
                lams.append(lam_e)
            if not all(_is_pure_lam(lm, enclosing_locals) for lm in lams):
                continue
            # Ensure list_var is only consumed by tuple-unpacking `for` loops in remaining stmts.
            tail = stmts[i + 1 :]
            loop_uses: list[tuple[ast.For, str]] = []
            other_use = False
            for later in tail:
                if isinstance(later, ast.For):
                    iter_is_list = (
                        isinstance(later.iter, ast.Name) and later.iter.id == list_var
                    )
                    iter_is_enum = (
                        isinstance(later.iter, ast.Call)
                        and isinstance(later.iter.func, ast.Name)
                        and later.iter.func.id == "enumerate"
                        and len(later.iter.args) == 1
                        and not later.iter.keywords
                        and isinstance(later.iter.args[0], ast.Name)
                        and later.iter.args[0].id == list_var
                    )
                    if iter_is_list or iter_is_enum:
                        tgt = later.target
                        if (
                            iter_is_enum
                            and isinstance(tgt, ast.Tuple)
                            and len(tgt.elts) == 2
                        ):
                            tgt = tgt.elts[1]
                        tgt_slot = (
                            tgt.elts[slot]
                            if isinstance(tgt, ast.Tuple) and len(tgt.elts) == tup_len
                            else None
                        )
                        if isinstance(tgt_slot, ast.Name):
                            loop_uses.append((later, tgt_slot.id))
                            continue
                for nd in ast.walk(later):
                    if isinstance(nd, ast.Name) and nd.id == list_var:
                        other_use = True
                        break
                if other_use:
                    break
            if other_use or not loop_uses:
                continue
            # Verify fn variable is only called as `fn(arg)` with 1 positional arg in each loop.
            calls_to_rw: list[ast.Call] = []
            fn_bad = False
            for lp, fn_nm in loop_uses:
                call_func_ids: set[int] = set()
                for lp_st in lp.body:
                    for nd in ast.walk(lp_st):
                        if (
                            isinstance(nd, ast.Call)
                            and isinstance(nd.func, ast.Name)
                            and nd.func.id == fn_nm
                        ):
                            if len(nd.args) != 1 or nd.keywords:
                                fn_bad = True
                                break
                            call_func_ids.add(id(nd.func))
                            calls_to_rw.append(nd)
                    if fn_bad:
                        break
                if fn_bad:
                    break
                for lp_st in lp.body:
                    for nd in ast.walk(lp_st):
                        if (
                            isinstance(nd, ast.Name)
                            and nd.id == fn_nm
                            and id(nd) not in call_func_ids
                        ):
                            fn_bad = True
                            break
                    if fn_bad:
                        break
                if fn_bad:
                    break
            if fn_bad:
                continue
            seq = counter[0]
            counter[0] += 1
            call_sig = _unwrap_list_tuple_callable_ann(ann_node, slot)
            arg_ann = copy.deepcopy(call_sig[0][0]) if call_sig and len(call_sig[0]) == 1 else None
            ret_ann = copy.deepcopy(call_sig[1]) if call_sig else None
            target_names: list[str] = []
            for idx, lam in enumerate(lams):
                lifted_nm = f"_pl_cb_{seq}_{idx}"
                p_arg = copy.deepcopy(lam.args.args[0])
                if arg_ann is not None:
                    p_arg.annotation = copy.deepcopy(arg_ann)
                hoisted, body_expr = _hoist_walrus_into_stmts(lam.body)
                ret_st = ast.Return(value=body_expr)
                fn_def = ast.FunctionDef(
                    name=lifted_nm,
                    args=ast.arguments(
                        posonlyargs=[],
                        args=[p_arg],
                        vararg=None,
                        kwonlyargs=[],
                        kw_defaults=[],
                        kwarg=None,
                        defaults=[],
                    ),
                    body=[*hoisted, ret_st],
                    decorator_list=[],
                    returns=copy.deepcopy(ret_ann) if ret_ann is not None else None,
                )
                ast.copy_location(fn_def, lam)
                ast.fix_missing_locations(fn_def)
                generated.append(fn_def)
                target_names.append(lifted_nm)
                e_tup = rhs.elts[idx]
                assert isinstance(e_tup, ast.Tuple)
                e_tup.elts[slot] = ast.copy_location(ast.Constant(value=idx), lam)
            disp_nm = f"_pl_dispatch_{seq}"
            disp_fn = _make_dispatch_fn(disp_nm, 1, target_names, True, st)
            if arg_ann is not None:
                disp_fn.args.args[1].annotation = copy.deepcopy(arg_ann)
            if ret_ann is not None:
                disp_fn.returns = copy.deepcopy(ret_ann)
            generated.append(disp_fn)
            if call_sig is not None and isinstance(ann_node, ast.Subscript):
                tup_a = ann_node.slice
                assert isinstance(tup_a, ast.Subscript) and isinstance(tup_a.slice, ast.Tuple)
                tup_a.slice.elts[slot] = ast.copy_location(
                    ast.Name(id="int", ctx=ast.Load()), tup_a.slice.elts[slot]
                )
            for c_nd in calls_to_rw:
                assert isinstance(c_nd.func, ast.Name)
                c_nd.args = [
                    ast.Name(id=c_nd.func.id, ctx=ast.Load()),
                    c_nd.args[0],
                ]
                c_nd.func = ast.Name(id=disp_nm, ctx=ast.Load())
                ast.fix_missing_locations(c_nd)

    _process_stmt_list(tree.body, set())


def defunctionalize_callbacks(tree: ast.Module) -> None:
    """Replace statically known callback params and pure lambdas with integer dispatch."""
    from pyfasmc.frontend.compat_closures import lower_callback_slot_classes

    _defunctionalize_top_fn_dispatch_dicts(tree)
    lower_callback_slot_classes(tree)
    _inline_single_call_higher_order_methods(tree)
    _lower_single_owner_attr_cb_lambdas(tree)
    _lower_single_owner_bound_method_attr_cbs(tree)
    _lift_single_site_ctor_cb_lambdas(tree)
    _lower_single_site_captured_nested_cbs(tree)
    _lower_multi_site_same_owner_nested_cbs(tree)
    _lift_callable_arg_lambdas(tree)
    _annotate_sort_key_nested_defs(tree)
    _annotate_callable_nested_def_args(tree)
    _defunctionalize_method_dispatch_dicts(tree)
    top_defs: dict[str, ast.FunctionDef] = {
        st.name: st for st in tree.body if isinstance(st, ast.FunctionDef)
    }
    generated: list[ast.FunctionDef] = []
    counter = [0]

    # 1. Class methods calling `self.<method>(..., cb, ...)`.
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        methods = [st for st in cls.body if isinstance(st, ast.FunctionDef)]
        for helper in methods:
            scopes: list[tuple[ast.AST, dict[str, ast.FunctionDef], set[str], bool]] = []
            for m in methods:
                if m is helper:
                    continue
                nested = {s.name: s for s in m.body if isinstance(s, ast.FunctionDef)}
                lvars = _collect_local_names(m)
                scopes.append((m, nested, lvars, True))
            _process_callback_helper(
                helper, scopes, True, cls, tree, generated, counter, top_defs
            )

    # 2. Nested helper functions inside methods or top-level functions (e.g. `make_icon(draw_fn)`).
    all_parents: list[ast.FunctionDef] = []
    for st in tree.body:
        if isinstance(st, ast.FunctionDef):
            all_parents.append(st)
        elif isinstance(st, ast.ClassDef):
            all_parents.extend(m for m in st.body if isinstance(m, ast.FunctionDef))
    for parent in all_parents:
        nested_fns = [s for s in parent.body if isinstance(s, ast.FunctionDef)]
        if len(nested_fns) < 2:
            continue
        nested_map = {s.name: s for s in nested_fns}
        lvars = _collect_local_names(parent)
        for helper in nested_fns:
            scopes_n: list[tuple[ast.AST, dict[str, ast.FunctionDef], set[str], bool]] = [
                (parent, nested_map, lvars, False)
            ]
            _process_callback_helper(
                helper, scopes_n, False, None, tree, generated, counter, top_defs
            )

    # 3. Single-target bound-method callback passed across classes (`ai.f(self.pred)`).
    cls_defs_map = {
        st.name: st
        for st in tree.body
        if isinstance(st, ast.ClassDef) and not st.name.startswith("mod_")
    }
    for cls in cls_defs_map.values():
        for helper_st in cls.body:
            if not isinstance(helper_st, ast.FunctionDef):
                continue
            helper = helper_st
            is_st = any(
                isinstance(d, ast.Name) and d.id == "staticmethod" for d in helper.decorator_list
            )
            base_off = 0 if is_st else 1
            for pi in range(base_off, len(helper.args.args)):
                arg = helper.args.args[pi]
                if arg.annotation is not None:
                    continue
                p_name = arg.arg
                # Ensure `p_name` is called directly as `p_name(...)` and not reassigned/returned.
                called_directly = any(
                    isinstance(n, ast.Call)
                    and isinstance(n.func, ast.Name)
                    and n.func.id == p_name
                    for n in ast.walk(helper)
                )
                if not called_directly:
                    continue
                call_pos = pi - base_off
                matched_targets: set[tuple[str, str]] = set()
                matched_sites: list[tuple[ast.Call, ast.Attribute]] = []
                valid_all = True
                for caller_cls in cls_defs_map.values():
                    for cm in caller_cls.body:
                        if not isinstance(cm, ast.FunctionDef):
                            continue
                        cm_methods = {
                            s.name for s in caller_cls.body if isinstance(s, ast.FunctionDef)
                        }
                        for nd in ast.walk(cm):
                            if (
                                isinstance(nd, ast.Call)
                                and isinstance(nd.func, ast.Attribute)
                                and nd.func.attr == helper.name
                                and call_pos < len(nd.args)
                            ):
                                passed = nd.args[call_pos]
                                if (
                                    isinstance(passed, ast.Attribute)
                                    and isinstance(passed.value, ast.Name)
                                    and passed.value.id == "self"
                                    and passed.attr in cm_methods
                                ):
                                    matched_targets.add((caller_cls.name, passed.attr))
                                    matched_sites.append((nd, passed))
                                else:
                                    valid_all = False
                                    break
                        if not valid_all:
                            break
                    if not valid_all:
                        break
                if not valid_all or len(matched_targets) != 1:
                    continue
                owner_cls_name, pred_name = next(iter(matched_targets))
                arg.annotation = ast.copy_location(
                    ast.Name(id=owner_cls_name, ctx=ast.Load()), arg
                )

                class _BoundCbRw(ast.NodeTransformer):
                    def __init__(self, pn: str, mn: str) -> None:
                        self._pn = pn
                        self._mn = mn

                    def visit_Call(self, node: ast.Call) -> ast.AST:
                        node = self.generic_visit(node)  # type: ignore[assignment]
                        if isinstance(node.func, ast.Name) and node.func.id == self._pn:
                            node.func = ast.copy_location(
                                ast.Attribute(
                                    value=ast.Name(id=self._pn, ctx=ast.Load()),
                                    attr=self._mn,
                                    ctx=ast.Load(),
                                ),
                                node.func,
                            )
                        return node

                _BoundCbRw(p_name, pred_name).visit(helper)
                for c_nd, attr_nd in matched_sites:
                    c_nd.args[call_pos] = ast.copy_location(
                        ast.Name(id="self", ctx=ast.Load()), attr_nd
                    )

    # 4. Defunctionalize `@dataclass` `Optional[Callable[[], None]] = None` fields
    #    assigned `cb = None` or `cb = lambda k1=v1, ...: self.<method>(k1, ...)`.
    def _is_opt_nullary_callable(ann: ast.expr) -> bool:
        inner = ann
        if (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and ann.value.id == "Optional"
        ):
            inner = ann.slice
        return (
            isinstance(inner, ast.Subscript)
            and isinstance(inner.value, ast.Name)
            and inner.value.id == "Callable"
            and isinstance(inner.slice, ast.Tuple)
            and len(inner.slice.elts) == 2
            and isinstance(inner.slice.elts[0], ast.List)
            and not inner.slice.elts[0].elts
            and isinstance(inner.slice.elts[1], ast.Constant)
            and inner.slice.elts[1].value is None
        )

    def _match_self_method_lambda(
        expr: ast.expr,
    ) -> tuple[str, list[ast.expr]] | None:
        if not isinstance(expr, ast.Lambda):
            return None
        if len(expr.args.args) != len(expr.args.defaults):
            return None
        param_to_val = {
            a.arg: d for a, d in zip(expr.args.args, expr.args.defaults, strict=True)
        }
        body = expr.body
        if not (
            isinstance(body, ast.Call)
            and isinstance(body.func, ast.Attribute)
            and isinstance(body.func.value, ast.Name)
            and body.func.value.id == "self"
            and not body.keywords
        ):
            return None
        resolved_args: list[ast.expr] = []
        for a in body.args:
            if isinstance(a, ast.Name) and a.id in param_to_val:
                resolved_args.append(copy.deepcopy(param_to_val[a.id]))
            else:
                return None
        return body.func.attr, resolved_args

    for cls in cls_defs_map.values():
        is_dc = any(
            (isinstance(d, ast.Name) and d.id == "dataclass")
            or (
                isinstance(d, ast.Call)
                and isinstance(d.func, ast.Name)
                and d.func.id == "dataclass"
            )
            for d in cls.decorator_list
        )
        if not is_dc:
            continue
        for _b_idx, b_st in enumerate(list(cls.body)):
            if not (
                isinstance(b_st, ast.AnnAssign)
                and isinstance(b_st.target, ast.Name)
                and _is_opt_nullary_callable(b_st.annotation)
            ):
                continue
            fname = b_st.target.id
            # Find constructor calls `Cls(..., fname=expr)`.
            ctor_calls: list[tuple[ast.FunctionDef, ast.Call, ast.keyword]] = []
            for owner_cls in cls_defs_map.values():
                for m_st in owner_cls.body:
                    if not isinstance(m_st, ast.FunctionDef):
                        continue
                    for nd in ast.walk(m_st):
                        if (
                            isinstance(nd, ast.Call)
                            and isinstance(nd.func, ast.Name)
                            and nd.func.id == cls.name
                        ):
                            for kw in nd.keywords:
                                if kw.arg == fname:
                                    ctor_calls.append((m_st, nd, kw))
            if not ctor_calls:
                continue
            # Match lambda targets from direct `kw.value` or local `cb = None / cb = lambda ...`.
            matched_method: str | None = None
            arity_cb: int | None = None
            rewrites_plan: list[
                tuple[ast.FunctionDef, ast.Call, ast.keyword, str, list[ast.Assign]]
            ] = []
            ok_cb = True
            for m_st, c_nd, kw in ctor_calls:
                if isinstance(kw.value, ast.Constant) and kw.value.value is None:
                    continue
                if isinstance(kw.value, ast.Name):
                    vnm = kw.value.id
                    defs = [
                        nd
                        for nd in ast.walk(m_st)
                        if isinstance(nd, ast.Assign)
                        and len(nd.targets) == 1
                        and isinstance(nd.targets[0], ast.Name)
                        and nd.targets[0].id == vnm
                    ]
                    lam_defs: list[ast.Assign] = []
                    for df in defs:
                        if isinstance(df.value, ast.Constant) and df.value.value is None:
                            lam_defs.append(df)
                        else:
                            mt = _match_self_method_lambda(df.value)
                            if mt is None:
                                ok_cb = False
                                break
                            mn, rargs = mt
                            if matched_method is None:
                                matched_method = mn
                                arity_cb = len(rargs)
                            elif matched_method != mn or arity_cb != len(rargs):
                                ok_cb = False
                                break
                            lam_defs.append(df)
                    if not ok_cb:
                        break
                    rewrites_plan.append((m_st, c_nd, kw, vnm, lam_defs))
                else:
                    ok_cb = False
                    break
            if not ok_cb or matched_method is None or arity_cb is None:
                continue
            # Rewrite dataclass field to `fname: int = 0` + `fname_a0: int = 0, ...`.
            b_st.annotation = ast.Name("int", ast.Load())
            b_st.value = ast.Constant(0)
            extra_fields: list[ast.stmt] = [
                ast.AnnAssign(
                    target=ast.Name(f"{fname}_a{ai}", ast.Store()),
                    annotation=ast.Name("int", ast.Load()),
                    value=ast.Constant(0),
                    simple=1,
                )
                for ai in range(arity_cb)
            ]
            ins_pos = cls.body.index(b_st) + 1
            for ef in extra_fields:
                ast.fix_missing_locations(ef)
            cls.body[ins_pos:ins_pos] = extra_fields
            # Rewrite local `cb = None` / `cb = lambda ...` and constructor kwargs.
            for m_st, c_nd, _kw, vnm, lam_defs in rewrites_plan:
                extra_stmts_map: dict[int, list[ast.stmt]] = {}
                for df in lam_defs:
                    if isinstance(df.value, ast.Constant) and df.value.value is None:
                        df.value = ast.Constant(0)
                        extra_stmts_map[id(df)] = [
                            ast.Assign(
                                targets=[ast.Name(f"{vnm}_a{ai}", ast.Store())],
                                value=ast.Constant(0),
                            )
                            for ai in range(arity_cb)
                        ]
                    else:
                        mt = _match_self_method_lambda(df.value)
                        assert mt is not None
                        _, rargs = mt
                        df.value = ast.Constant(1)
                        extra_stmts_map[id(df)] = [
                            ast.Assign(
                                targets=[ast.Name(f"{vnm}_a{ai}", ast.Store())],
                                value=ra,
                            )
                            for ai, ra in enumerate(rargs)
                        ]

                def _ins_extras(
                    stmts: list[ast.stmt], mp: dict[int, list[ast.stmt]]
                ) -> list[ast.stmt]:
                    out_l: list[ast.stmt] = []
                    for st_x in stmts:
                        if isinstance(st_x, (ast.If, ast.For, ast.While)):
                            st_x.body = _ins_extras(st_x.body, mp)
                            st_x.orelse = _ins_extras(st_x.orelse, mp)
                        elif isinstance(st_x, ast.With):
                            st_x.body = _ins_extras(st_x.body, mp)
                        elif isinstance(st_x, ast.Try):
                            st_x.body = _ins_extras(st_x.body, mp)
                            for h_x in st_x.handlers:
                                h_x.body = _ins_extras(h_x.body, mp)
                        out_l.append(st_x)
                        if id(st_x) in mp:
                            for ex in mp[id(st_x)]:
                                ast.copy_location(ex, st_x)
                                ast.fix_missing_locations(ex)
                                out_l.append(ex)
                    return out_l

                m_st.body = _ins_extras(m_st.body, extra_stmts_map)
                for ai in range(arity_cb):
                    c_nd.keywords.append(
                        ast.keyword(
                            arg=f"{fname}_a{ai}",
                            value=ast.Name(f"{vnm}_a{ai}", ast.Load()),
                        )
                    )
            # Rewrite `anim.on_arrive()` calls and `if anim.on_arrive` checks.
            for owner_cls in cls_defs_map.values():
                for m_st in owner_cls.body:
                    if not isinstance(m_st, ast.FunctionDef):
                        continue

                    class _CallCbRw(ast.NodeTransformer):
                        def __init__(self, f_nm: str, m_nm: str, ar: int) -> None:
                            self._f = f_nm
                            self._m = m_nm
                            self._ar = ar

                        def visit_Expr(self, node: ast.Expr) -> ast.AST:
                            if (
                                isinstance(node.value, ast.Call)
                                and not node.value.args
                                and not node.value.keywords
                                and isinstance(node.value.func, ast.Attribute)
                                and node.value.func.attr == self._f
                            ):
                                recv = node.value.func.value
                                call_args: list[ast.expr] = [
                                    ast.Attribute(
                                        copy.deepcopy(recv),
                                        f"{self._f}_a{ai}",
                                        ast.Load(),
                                    )
                                    for ai in range(self._ar)
                                ]
                                rep = ast.If(
                                    test=ast.Compare(
                                        left=ast.Attribute(
                                            copy.deepcopy(recv), self._f, ast.Load()
                                        ),
                                        ops=[ast.Eq()],
                                        comparators=[ast.Constant(1)],
                                    ),
                                    body=[
                                        ast.Expr(
                                            ast.Call(
                                                func=ast.Attribute(
                                                    ast.Name("self", ast.Load()),
                                                    self._m,
                                                    ast.Load(),
                                                ),
                                                args=call_args,
                                                keywords=[],
                                            )
                                        )
                                    ],
                                    orelse=[],
                                )
                                ast.copy_location(rep, node)
                                ast.fix_missing_locations(rep)
                                return rep
                            return self.generic_visit(node)

                    _CallCbRw(fname, matched_method, arity_cb).visit(m_st)

    # Case 5: unannotated `__init__` callback param stored on `self.<attr>` and called
    # directly (`cb.on_finish(a0, ...)`) where every constructor caller lives inside a single
    # host class and passes a nested `def` capturing `self` and typed enclosing params.
    cls_by_name = {
        st.name: st
        for st in tree.body
        if isinstance(st, ast.ClassDef) and not st.name.startswith("mod_")
    }
    mod_names = {
        st.name
        for st in tree.body
        if isinstance(st, (ast.FunctionDef, ast.ClassDef))
    }
    for st_imp in tree.body:
        if isinstance(st_imp, ast.Import):
            for al in st_imp.names:
                mod_names.add(al.asname or al.name.split(".")[0])
        elif isinstance(st_imp, ast.ImportFrom):
            for al in st_imp.names:
                mod_names.add(al.asname or al.name)
    for st_asg in tree.body:
        if isinstance(st_asg, ast.Assign):
            for t in st_asg.targets:
                if isinstance(t, ast.Name):
                    mod_names.add(t.id)
        elif isinstance(st_asg, ast.AnnAssign) and isinstance(st_asg.target, ast.Name):
            mod_names.add(st_asg.target.id)
    builtin_names = {
        "int", "float", "str", "bool", "list", "dict", "set", "tuple",
        "len", "range", "abs", "min", "max", "sum", "round", "sorted", "reversed",
        "enumerate", "zip", "any", "all", "print", "chr", "ord", "isinstance", "None",
        "True", "False", "bytes", "ValueError", "TypeError", "Exception",
    }
    mod_names.update(builtin_names)

    for target_cls in list(cls_by_name.values()):
        init_fn = next(
            (m for m in target_cls.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
            None,
        )
        if init_fn is None or init_fn.args.defaults or init_fn.args.kwonlyargs:
            continue
        init_params = init_fn.args.args
        for p_idx in range(1, len(init_params)):
            p_arg = init_params[p_idx]
            if p_arg.annotation is not None:
                continue
            p_name = p_arg.arg
            # Must be assigned once as `self.<cb_attr> = <p_name>` and unused otherwise in __init__.
            cb_attr: str | None = None
            init_ok = True
            assign_st: ast.Assign | None = None
            for b in init_fn.body:
                if (
                    isinstance(b, ast.Assign)
                    and len(b.targets) == 1
                    and isinstance(b.targets[0], ast.Attribute)
                    and isinstance(b.targets[0].value, ast.Name)
                    and b.targets[0].value.id == "self"
                    and isinstance(b.value, ast.Name)
                    and b.value.id == p_name
                ):
                    if cb_attr is not None:
                        init_ok = False
                        break
                    cb_attr = b.targets[0].attr
                    assign_st = b
                elif any(
                    isinstance(n, ast.Name) and n.id == p_name for n in ast.walk(b)
                ):
                    init_ok = False
                    break
            if not init_ok or cb_attr is None or assign_st is None:
                continue

            # Ensure all reads of `*.<cb_attr>` are direct calls with a single fixed arity,
            # and never reassigned outside `assign_st`.
            parents_m: dict[ast.AST, ast.AST] = {}
            for par in ast.walk(tree):
                for ch in ast.iter_child_nodes(par):
                    parents_m[ch] = par
            cb_calls: list[ast.Call] = []
            cb_arity: int | None = None
            attr_ok = True
            for nd in ast.walk(tree):
                if isinstance(nd, ast.Attribute) and nd.attr == cb_attr:
                    if nd is assign_st.targets[0]:
                        continue
                    par_cb = parents_m.get(nd)
                    if (
                        isinstance(nd.ctx, ast.Load)
                        and isinstance(par_cb, ast.Call)
                        and par_cb.func is nd
                        and not par_cb.keywords
                        and not any(isinstance(a, ast.Starred) for a in par_cb.args)
                        and isinstance(parents_m.get(par_cb), ast.Expr)
                    ):
                        if cb_arity is None:
                            cb_arity = len(par_cb.args)
                        elif cb_arity != len(par_cb.args):
                            attr_ok = False
                            break
                        cb_calls.append(par_cb)
                    else:
                        attr_ok = False
                        break
            if not attr_ok or not cb_calls or cb_arity is None:
                continue

            # Gather all constructor calls `TargetCls(...)`.
            ctor_sites: list[
                tuple[
                    ast.ClassDef,
                    ast.FunctionDef,
                    ast.Call,
                    ast.FunctionDef,
                    list[tuple[str, ast.expr]],
                ]
            ] = []
            host_cls_name: str | None = None
            cb_param_specs: list[tuple[str, ast.expr]] | None = None
            sites_ok = True
            for nd in ast.walk(tree):
                if not (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Name)
                    and nd.func.id == target_cls.name
                ):
                    continue
                if nd.keywords or len(nd.args) < p_idx:
                    sites_ok = False
                    break
                cb_arg_expr = nd.args[p_idx - 1]
                if not isinstance(cb_arg_expr, ast.Name):
                    sites_ok = False
                    break
                # Walk up to enclosing method and host class.
                enc_fn: ast.FunctionDef | None = None
                enc_cls: ast.ClassDef | None = None
                cur_p: ast.AST | None = parents_m.get(nd)
                while cur_p is not None:
                    if enc_fn is None and isinstance(cur_p, ast.FunctionDef):
                        enc_fn = cur_p
                    elif isinstance(cur_p, ast.ClassDef):
                        enc_cls = cur_p
                        break
                    cur_p = parents_m.get(cur_p)
                if enc_fn is None or enc_cls is None or enc_cls.name.startswith("mod_"):
                    sites_ok = False
                    break
                if host_cls_name is None:
                    host_cls_name = enc_cls.name
                elif host_cls_name != enc_cls.name:
                    sites_ok = False
                    break
                nested_def = next(
                    (
                        s
                        for s in enc_fn.body
                        if isinstance(s, ast.FunctionDef) and s.name == cb_arg_expr.id
                    ),
                    None,
                )
                if (
                    nested_def is None
                    or _fn_has_value_return(nested_def)
                    or len(nested_def.args.args) != cb_arity
                    or nested_def.args.defaults
                    or nested_def.args.kwonlyargs
                ):
                    sites_ok = False
                    break
                specs_cur: list[tuple[str, ast.expr]] = []
                for na in nested_def.args.args:
                    if na.annotation is None:
                        sites_ok = False
                        break
                    specs_cur.append((na.arg, copy.deepcopy(na.annotation)))
                if not sites_ok:
                    break
                if cb_param_specs is None:
                    cb_param_specs = specs_cur
                elif [ast.dump(t) for _, t in cb_param_specs] != [
                    ast.dump(t) for _, t in specs_cur
                ]:
                    sites_ok = False
                    break
                # Collect free variables captured from `enc_fn` (other than `self` & globals).
                free_names = _collect_loaded_names(nested_def) - mod_names - {"self"}
                enc_param_anns = {
                    a.arg: a.annotation
                    for a in enc_fn.args.args
                    if a.annotation is not None
                }
                caps: list[tuple[str, ast.expr]] = []
                for fnm in sorted(free_names):
                    if fnm in enc_param_anns:
                        caps.append((fnm, copy.deepcopy(enc_param_anns[fnm])))
                    else:
                        sites_ok = False
                        break
                if not sites_ok:
                    break
                ctor_sites.append((enc_cls, enc_fn, nd, nested_def, caps))

            if (
                not sites_ok
                or not ctor_sites
                or host_cls_name is None
                or cb_param_specs is None
            ):
                continue

            # All captured vars union with consistent types.
            cap_types: dict[str, ast.expr] = {}
            cap_ok = True
            for _, _, _, _, caps in ctor_sites:
                for cnm, cann in caps:
                    if cnm not in cap_types:
                        cap_types[cnm] = cann
                    elif ast.dump(cap_types[cnm]) != ast.dump(cann):
                        cap_ok = False
                        break
                if not cap_ok:
                    break
            if not cap_ok:
                continue

            # Only rewrite when `cb_param` is the last param so appending defaults stays valid.
            if p_idx != len(init_params) - 1:
                continue

            cap_order = sorted(cap_types.keys())
            tag_field = f"{cb_attr}_tag"
            host_field = f"{cb_attr}_host"
            invoke_name = f"_cb_invoke_{target_cls.name}_{cb_attr}"

            # 1. Add fields to `target_cls` and update `__init__`.
            new_cls_fields: list[ast.stmt] = [
                ast.AnnAssign(
                    target=ast.Name(tag_field, ast.Store()),
                    annotation=ast.Name("int", ast.Load()),
                    value=None,
                    simple=1,
                ),
                ast.AnnAssign(
                    target=ast.Name(host_field, ast.Store()),
                    annotation=ast.BinOp(
                        left=ast.Name(host_cls_name, ast.Load()),
                        op=ast.BitOr(),
                        right=ast.Constant(None),
                    ),
                    value=None,
                    simple=1,
                ),
            ]
            for cnm in cap_order:
                new_cls_fields.append(
                    ast.AnnAssign(
                        target=ast.Name(f"{cb_attr}_{cnm}", ast.Store()),
                        annotation=ast.BinOp(
                            left=copy.deepcopy(cap_types[cnm]),
                            op=ast.BitOr(),
                            right=ast.Constant(None),
                        ),
                        value=None,
                        simple=1,
                    )
                )
            for nf in new_cls_fields:
                ast.fix_missing_locations(nf)
            target_cls.body = [*new_cls_fields, *target_cls.body]

            new_init_args: list[ast.arg] = [
                ast.arg(arg=tag_field, annotation=ast.Name("int", ast.Load())),
                ast.arg(arg=host_field, annotation=ast.Name(host_cls_name, ast.Load())),
            ]
            new_init_defaults: list[ast.expr] = []
            for cnm in cap_order:
                new_init_args.append(
                    ast.arg(
                        arg=f"{cb_attr}_{cnm}",
                        annotation=ast.BinOp(
                            left=copy.deepcopy(cap_types[cnm]),
                            op=ast.BitOr(),
                            right=ast.Constant(None),
                        ),
                    )
                )
                new_init_defaults.append(ast.Constant(None))
            init_fn.args.args = [*init_params[:-1], *new_init_args]
            init_fn.args.defaults = new_init_defaults
            init_asgs: list[ast.stmt] = [
                ast.Assign(
                    targets=[ast.Attribute(ast.Name("self", ast.Load()), tag_field, ast.Store())],
                    value=ast.Name(tag_field, ast.Load()),
                ),
                ast.Assign(
                    targets=[ast.Attribute(ast.Name("self", ast.Load()), host_field, ast.Store())],
                    value=ast.Name(host_field, ast.Load()),
                ),
            ]
            for cnm in cap_order:
                init_asgs.append(
                    ast.Assign(
                        targets=[
                            ast.Attribute(
                                ast.Name("self", ast.Load()), f"{cb_attr}_{cnm}", ast.Store()
                            )
                        ],
                        value=ast.Name(f"{cb_attr}_{cnm}", ast.Load()),
                    )
                )
            for ia in init_asgs:
                ast.copy_location(ia, assign_st)
                ast.fix_missing_locations(ia)
            a_idx = init_fn.body.index(assign_st)
            init_fn.body[a_idx : a_idx + 1] = init_asgs

            # 2. Build dispatcher method on host class.
            disp_args: list[ast.arg] = [
                ast.arg(arg="self"),
                ast.arg(arg="_cb_tag", annotation=ast.Name("int", ast.Load())),
            ]
            disp_param_names: list[str] = []
            for pi, (orig_pn, p_ann) in enumerate(cb_param_specs):
                dpn = f"_cb_p{pi}"
                disp_param_names.append(dpn)
                disp_args.append(ast.arg(arg=dpn, annotation=copy.deepcopy(p_ann)))
                _ = orig_pn
            for cnm in cap_order:
                disp_args.append(
                    ast.arg(
                        arg=f"_cb_{cnm}",
                        annotation=ast.BinOp(
                            left=copy.deepcopy(cap_types[cnm]),
                            op=ast.BitOr(),
                            right=ast.Constant(None),
                        ),
                    )
                )
            disp_body: list[ast.stmt] = []
            cur_branch: ast.If | None = None
            for tag_i, (_ecls, enc_fn, c_call, nested_def, caps) in enumerate(ctor_sites):
                ren_map: dict[str, str] = {}
                for na, dpn in zip(nested_def.args.args, disp_param_names, strict=True):
                    ren_map[na.arg] = dpn
                for cnm, _ in caps:
                    ren_map[cnm] = f"_cb_{cnm}"
                b_stmts = copy.deepcopy(nested_def.body)

                class _RenVars(ast.NodeTransformer):
                    def __init__(self, mp: dict[str, str]) -> None:
                        self._mp = mp

                    def visit_Name(self, node: ast.Name) -> ast.AST:
                        if node.id in self._mp:
                            node.id = self._mp[node.id]
                        return node

                rv = _RenVars(ren_map)
                b_stmts = [rv.visit(s) for s in b_stmts]
                # Narrow each captured Optional parameter in this branch.
                for cnm, _ in reversed(caps):
                    b_stmts = [
                        ast.If(
                            test=ast.Compare(
                                left=ast.Name(f"_cb_{cnm}", ast.Load()),
                                ops=[ast.IsNot()],
                                comparators=[ast.Constant(None)],
                            ),
                            body=b_stmts,
                            orelse=[],
                        )
                    ]
                br = ast.If(
                    test=ast.Compare(
                        left=ast.Name("_cb_tag", ast.Load()),
                        ops=[ast.Eq()],
                        comparators=[ast.Constant(tag_i)],
                    ),
                    body=b_stmts,
                    orelse=[],
                )
                if cur_branch is None:
                    disp_body.append(br)
                else:
                    cur_branch.orelse = [br]
                cur_branch = br

                # Update constructor call and drop nested `def`.
                c_call.args = [
                    *c_call.args[: p_idx - 1],
                    ast.Constant(tag_i),
                    ast.Name("self", ast.Load()),
                ]
                for cnm, _ in caps:
                    c_call.keywords.append(
                        ast.keyword(
                            arg=f"{cb_attr}_{cnm}",
                            value=ast.Name(cnm, ast.Load()),
                        )
                    )
                enc_fn.body = [s for s in enc_fn.body if s is not nested_def]

            disp_fn = ast.FunctionDef(
                name=invoke_name,
                args=ast.arguments(
                    posonlyargs=[],
                    args=disp_args,
                    vararg=None,
                    kwonlyargs=[],
                    kw_defaults=[],
                    kwarg=None,
                    defaults=[],
                ),
                body=disp_body,
                decorator_list=[],
                returns=ast.Constant(None),
            )
            ast.fix_missing_locations(disp_fn)
            cls_by_name[host_cls_name].body.append(disp_fn)

            # 3. Rewrite `<recv>.<cb_attr>(...)` expressions.
            for c_node in cb_calls:
                expr_par = parents_m.get(c_node)
                assert isinstance(expr_par, ast.Expr)
                assert isinstance(c_node.func, ast.Attribute)
                recv_e = c_node.func.value
                inv_args: list[ast.expr] = [
                    ast.Attribute(copy.deepcopy(recv_e), tag_field, ast.Load()),
                    *[copy.deepcopy(a) for a in c_node.args],
                    *[
                        ast.Attribute(copy.deepcopy(recv_e), f"{cb_attr}_{cnm}", ast.Load())
                        for cnm in cap_order
                    ],
                ]
                guarded = ast.If(
                    test=ast.Compare(
                        left=ast.Attribute(copy.deepcopy(recv_e), host_field, ast.Load()),
                        ops=[ast.IsNot()],
                        comparators=[ast.Constant(None)],
                    ),
                    body=[
                        ast.Expr(
                            ast.Call(
                                func=ast.Attribute(
                                    ast.Attribute(copy.deepcopy(recv_e), host_field, ast.Load()),
                                    invoke_name,
                                    ast.Load(),
                                ),
                                args=inv_args,
                                keywords=[],
                            )
                        )
                    ],
                    orelse=[],
                )
                ast.copy_location(guarded, expr_par)
                ast.fix_missing_locations(guarded)
                # Replace `expr_par` in its parent's statement list.
                st_par = parents_m.get(expr_par)
                if st_par is not None:
                    for field_nm in ("body", "orelse", "finalbody"):
                        lst_f = getattr(st_par, field_nm, None)
                        if isinstance(lst_f, list) and expr_par in lst_f:
                            lst_f[lst_f.index(expr_par)] = guarded
                            break

    # Case 6: `@dataclass` field `f: Callable[[ArgT], None]` (no Optional) populated by pure
    # 1-arg lambdas (`Call` / `Tuple` / `IfExp`), directly or via a local forwarding helper.
    def _is_void_callable_1(ann: ast.expr | None) -> ast.expr | None:
        if (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and ann.value.id == "Callable"
            and isinstance(ann.slice, ast.Tuple)
            and len(ann.slice.elts) == 2
            and isinstance(ann.slice.elts[0], ast.List)
            and len(ann.slice.elts[0].elts) == 1
            and isinstance(ann.slice.elts[1], ast.Constant)
            and ann.slice.elts[1].value is None
        ):
            return ann.slice.elts[0].elts[0]
        return None

    def _lam_body_to_stmts(body: ast.expr) -> list[ast.stmt]:
        if isinstance(body, ast.Tuple):
            out_t: list[ast.stmt] = []
            for elt in body.elts:
                out_t.extend(_lam_body_to_stmts(elt))
            return out_t
        if isinstance(body, ast.IfExp):
            return [
                ast.If(
                    test=body.test,
                    body=_lam_body_to_stmts(body.body),
                    orelse=_lam_body_to_stmts(body.orelse),
                )
            ]
        if (
            isinstance(body, ast.Call)
            and isinstance(body.func, ast.Name)
            and body.func.id == "setattr"
            and len(body.args) == 3
            and not body.keywords
            and isinstance(body.args[1], ast.Constant)
            and isinstance(body.args[1].value, str)
            and body.args[1].value.isidentifier()
        ):
            return [
                ast.Assign(
                    targets=[
                        ast.Attribute(value=body.args[0], attr=body.args[1].value, ctx=ast.Store())
                    ],
                    value=body.args[2],
                )
            ]
        return [ast.Expr(value=body)]

    for dc_cls in list(cls_by_name.values()):
        if not any(
            (isinstance(d, ast.Name) and d.id == "dataclass")
            or (
                isinstance(d, ast.Call)
                and isinstance(d.func, ast.Name)
                and d.func.id == "dataclass"
            )
            for d in dc_cls.decorator_list
        ):
            continue
        dc_fields: list[ast.AnnAssign] = [
            b
            for b in dc_cls.body
            if isinstance(b, ast.AnnAssign) and isinstance(b.target, ast.Name)
        ]
        for f_idx, f_decl in enumerate(dc_fields):
            arg_ty_ann = _is_void_callable_1(f_decl.annotation)
            if arg_ty_ann is None:
                continue
            assert isinstance(f_decl.target, ast.Name)
            f_name = f_decl.target.id

            # Verify every attribute access `*.<f_name>` is a 1-arg call statement.
            parents_6: dict[ast.AST, ast.AST] = {}
            for par_6 in ast.walk(tree):
                for ch_6 in ast.iter_child_nodes(par_6):
                    parents_6[ch_6] = par_6
            f_calls: list[ast.Call] = []
            f_ok = True
            for nd_6 in ast.walk(tree):
                if isinstance(nd_6, ast.Attribute) and nd_6.attr == f_name:
                    par_6_opt = parents_6.get(nd_6)
                    if (
                        isinstance(nd_6.ctx, ast.Load)
                        and isinstance(par_6_opt, ast.Call)
                        and par_6_opt.func is nd_6
                        and len(par_6_opt.args) == 1
                        and not par_6_opt.keywords
                        and isinstance(parents_6.get(par_6_opt), ast.Expr)
                    ):
                        f_calls.append(par_6_opt)
                    else:
                        f_ok = False
                        break
            if not f_ok or not f_calls:
                continue

            # Collect constructor calls `dc_cls(...)`.
            dc_ctors = [
                nd_6
                for nd_6 in ast.walk(tree)
                if isinstance(nd_6, ast.Call)
                and isinstance(nd_6.func, ast.Name)
                and nd_6.func.id == dc_cls.name
            ]
            if not dc_ctors:
                continue

            # Map each constructor call arg (or forwarding wrapper call args) to lambdas.
            lam_sites: list[tuple[ast.Call, int | str, ast.Lambda]] = []
            fwd_params_to_int: list[ast.arg] = []
            ok_6 = True
            for c_nd in dc_ctors:
                raw_expr: ast.expr | None = None
                slot_key: int | str = f_idx
                if f_idx < len(c_nd.args):
                    raw_expr = c_nd.args[f_idx]
                    slot_key = f_idx
                else:
                    for kw in c_nd.keywords:
                        if kw.arg == f_name:
                            raw_expr = kw.value
                            slot_key = f_name
                            break
                if raw_expr is None:
                    ok_6 = False
                    break
                if isinstance(raw_expr, ast.Lambda):
                    lam_sites.append((c_nd, slot_key, raw_expr))
                elif isinstance(raw_expr, ast.Name):
                    # Follow a single enclosing local forwarding helper (e.g. `add(..., eff, ...)`).
                    enc_fn6: ast.FunctionDef | None = None
                    outer_fn6: ast.FunctionDef | None = None
                    cur_6: ast.AST | None = parents_6.get(c_nd)
                    while cur_6 is not None:
                        if isinstance(cur_6, ast.FunctionDef):
                            if enc_fn6 is None:
                                enc_fn6 = cur_6
                            else:
                                outer_fn6 = cur_6
                                break
                        cur_6 = parents_6.get(cur_6)
                    if enc_fn6 is None or outer_fn6 is None:
                        ok_6 = False
                        break
                    w_pos = next(
                        (
                            wi
                            for wi, wa in enumerate(enc_fn6.args.args)
                            if wa.arg == raw_expr.id
                        ),
                        None,
                    )
                    if w_pos is None:
                        ok_6 = False
                        break
                    w_arg = enc_fn6.args.args[w_pos]
                    if _is_void_callable_1(w_arg.annotation) is None:
                        ok_6 = False
                        break
                    w_calls = [
                        nw
                        for nw in ast.walk(outer_fn6)
                        if isinstance(nw, ast.Call)
                        and isinstance(nw.func, ast.Name)
                        and nw.func.id == enc_fn6.name
                    ]
                    if not w_calls:
                        ok_6 = False
                        break
                    for wc in w_calls:
                        we: ast.expr | None = None
                        wkey: int | str = w_pos
                        if w_pos < len(wc.args):
                            we = wc.args[w_pos]
                            wkey = w_pos
                        else:
                            for kw in wc.keywords:
                                if kw.arg == w_arg.arg:
                                    we = kw.value
                                    wkey = w_arg.arg
                                    break
                        if not isinstance(we, ast.Lambda):
                            ok_6 = False
                            break
                        lam_sites.append((wc, wkey, we))
                    if not ok_6:
                        break
                    fwd_params_to_int.append(w_arg)
                else:
                    ok_6 = False
                    break
            if not ok_6 or not lam_sites:
                continue

            # Validate all lambdas are pure 1-arg lambdas.
            for _, _, lam_6 in lam_sites:
                if (
                    lam_6.args.vararg is not None
                    or lam_6.args.kwarg is not None
                    or lam_6.args.kwonlyargs
                    or lam_6.args.defaults
                    or len(lam_6.args.args) != 1
                ):
                    ok_6 = False
                    break
                p_nm6 = lam_6.args.args[0].arg
                free_6 = _collect_loaded_names(lam_6) - mod_names - {p_nm6} - {"setattr"}
                if free_6:
                    ok_6 = False
                    break
                if any(
                    isinstance(n_s, ast.Call)
                    and isinstance(n_s.func, ast.Name)
                    and n_s.func.id == "setattr"
                    and not (
                        len(n_s.args) == 3
                        and not n_s.keywords
                        and isinstance(n_s.args[1], ast.Constant)
                        and isinstance(n_s.args[1].value, str)
                        and n_s.args[1].value.isidentifier()
                    )
                    for n_s in ast.walk(lam_6)
                ):
                    ok_6 = False
                    break
            if not ok_6:
                continue

            # Emit dispatcher function `_cb_dispatch_<Cls>_<field>`.
            disp_nm6 = f"_cb_dispatch_{dc_cls.name}_{f_name}"
            disp_body6: list[ast.stmt] = []
            cur_if6: ast.If | None = None
            for tag_6, (site_c, skey, lam_6) in enumerate(lam_sites):
                p_nm6 = lam_6.args.args[0].arg
                cloned_body = copy.deepcopy(lam_6.body)

                class _RenParam6(ast.NodeTransformer):
                    def __init__(self, old_p: str) -> None:
                        self._old = old_p

                    def visit_Name(self, node: ast.Name) -> ast.AST:
                        if node.id == self._old and isinstance(node.ctx, ast.Load):
                            node.id = "_cb_ctx"
                        return node

                cloned_body = _RenParam6(p_nm6).visit(cloned_body)
                br_stmts = _lam_body_to_stmts(cloned_body)
                if tag_6 == len(lam_sites) - 1 and cur_if6 is not None:
                    cur_if6.orelse = br_stmts
                else:
                    br6 = ast.If(
                        test=ast.Compare(
                            left=ast.Name("_cb_id", ast.Load()),
                            ops=[ast.Eq()],
                            comparators=[ast.Constant(tag_6)],
                        ),
                        body=br_stmts,
                        orelse=[],
                    )
                    if cur_if6 is None:
                        disp_body6.append(br6)
                    else:
                        cur_if6.orelse = [br6]
                    cur_if6 = br6

                tag_const = ast.Constant(tag_6)
                if isinstance(skey, int):
                    site_c.args[skey] = tag_const
                else:
                    for kw in site_c.keywords:
                        if kw.arg == skey:
                            kw.value = tag_const
                            break

            disp_fn6 = ast.FunctionDef(
                name=disp_nm6,
                args=ast.arguments(
                    posonlyargs=[],
                    args=[
                        ast.arg(arg="_cb_id", annotation=ast.Name("int", ast.Load())),
                        ast.arg(arg="_cb_ctx", annotation=copy.deepcopy(arg_ty_ann)),
                    ],
                    vararg=None,
                    kwonlyargs=[],
                    kw_defaults=[],
                    kwarg=None,
                    defaults=[],
                ),
                body=disp_body6,
                decorator_list=[],
                returns=ast.Constant(None),
            )
            ast.fix_missing_locations(disp_fn6)
            generated.append(disp_fn6)

            f_decl.annotation = ast.Name("int", ast.Load())
            for wa in fwd_params_to_int:
                wa.annotation = ast.Name("int", ast.Load())
            for fc in f_calls:
                assert isinstance(fc.func, ast.Attribute)
                fc.args = [
                    ast.Attribute(copy.deepcopy(fc.func.value), f_name, ast.Load()),
                    fc.args[0],
                ]
                fc.func = ast.Name(disp_nm6, ast.Load())
                ast.fix_missing_locations(fc)

    _lower_nullary_listener_lists(tree)
    if not any(
        isinstance(n, ast.Name) and n.id == "Callable" for n in ast.walk(tree)
    ):
        new_body_c: list[ast.stmt] = []
        for st_imp in tree.body:
            if isinstance(st_imp, ast.ImportFrom) and st_imp.module == "typing":
                kept_c = [a for a in st_imp.names if a.name != "Callable"]
                if kept_c:
                    st_imp.names = kept_c
                    new_body_c.append(st_imp)
            else:
                new_body_c.append(st_imp)
        tree.body = new_body_c

    _lift_nested_self_callbacks(tree)
    _lower_single_owner_cb_lambdas(tree)
    _lower_multi_owner_command_widgets(tree)
    _lower_single_target_top_fn_attrs(tree)
    _lower_re_sub_callbacks(tree)
    _lower_optional_bound_method_cb_params(tree)
    _lower_tuple_list_lambdas(tree, generated, counter)
    if not generated:
        return
    insert_at = 0
    while insert_at < len(tree.body):
        cur_st = tree.body[insert_at]
        if isinstance(cur_st, (ast.Import, ast.ImportFrom)) or (
            isinstance(cur_st, ast.Expr) and isinstance(cur_st.value, ast.Constant)
        ):
            insert_at += 1
        else:
            break
    tree.body[insert_at:insert_at] = generated
