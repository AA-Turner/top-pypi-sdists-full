"""Opt-in `--compat` defunctionalization for dataclass `Any` callbacks and command-card dicts."""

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


def _ensure_dataclass_import(tree: ast.Module) -> None:
    for st in tree.body:
        if isinstance(st, ast.ImportFrom) and st.module == "dataclasses":
            if any(a.name == "dataclass" for a in st.names):
                return
            st.names.append(ast.alias(name="dataclass"))
            return
    imp = ast.ImportFrom(module="dataclasses", names=[ast.alias(name="dataclass")], level=0)
    ast.fix_missing_locations(imp)
    tree.body.insert(0, imp)


def _mod_global_names(tree: ast.Module) -> set[str]:
    names: set[str] = {
        "int", "float", "str", "bool", "list", "dict", "set", "tuple",
        "len", "range", "abs", "min", "max", "sum", "round", "sorted", "reversed",
        "enumerate", "zip", "any", "all", "print", "chr", "ord", "isinstance", "None",
        "True", "False", "bytes", "self",
    }
    for st in tree.body:
        if isinstance(st, (ast.FunctionDef, ast.ClassDef)):
            names.add(st.name)
        elif isinstance(st, ast.Import):
            for al in st.names:
                names.add(al.asname or al.name.split(".")[0])
        elif isinstance(st, ast.ImportFrom):
            for al in st.names:
                names.add(al.asname or al.name)
        elif isinstance(st, ast.Assign):
            for t in st.targets:
                if isinstance(t, ast.Name):
                    names.add(t.id)
        elif isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name):
            names.add(st.target.id)
    return names


def _body_to_stmts(body: ast.expr) -> list[ast.stmt]:
    if isinstance(body, ast.Tuple):
        out: list[ast.stmt] = []
        for e in body.elts:
            out.append(ast.Expr(value=e))
        return out
    if isinstance(body, ast.ListComp) and len(body.generators) == 1:
        gen = body.generators[0]
        return [
            ast.For(
                target=copy.deepcopy(gen.target),
                iter=copy.deepcopy(gen.iter),
                body=[ast.Expr(value=copy.deepcopy(body.elt))],
                orelse=[],
            )
        ]
    return [ast.Expr(value=body)]


def _inline_one_line_cb_forwarders(tree: ast.Module) -> None:
    """Inline 1-stmt `self.<lst>.append(<DC>(..., on_x=on_x))` forwarding methods."""
    dc_names = {
        st.name
        for st in tree.body
        if isinstance(st, ast.ClassDef) and _is_dataclass(st)
    }
    if not dc_names:
        return
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef) or cls.name.startswith("mod_"):
            continue
        forwarders: dict[str, tuple[list[str], ast.Call, str]] = {}
        for m in cls.body:
            if (
                not isinstance(m, ast.FunctionDef)
                or len(m.args.args) < 2
                or m.args.defaults
                or m.args.kwonlyargs
                or len(m.body) != 1
            ):
                continue
            last_p = m.args.args[-1]
            if not (isinstance(last_p.annotation, ast.Name) and last_p.annotation.id == "Any"):
                continue
            st0 = m.body[0]
            if (
                isinstance(st0, ast.Expr)
                and isinstance(st0.value, ast.Call)
                and isinstance(st0.value.func, ast.Attribute)
                and st0.value.func.attr == "append"
                and isinstance(st0.value.func.value, ast.Attribute)
                and isinstance(st0.value.func.value.value, ast.Name)
                and st0.value.func.value.value.id == "self"
                and len(st0.value.args) == 1
                and isinstance(st0.value.args[0], ast.Call)
                and isinstance(st0.value.args[0].func, ast.Name)
                and st0.value.args[0].func.id in dc_names
            ):
                dc_call = st0.value.args[0]
                if any(
                    isinstance(kw.value, ast.Name) and kw.value.id == last_p.arg
                    for kw in dc_call.keywords
                ):
                    forwarders[m.name] = (
                        [a.arg for a in m.args.args[1:]],
                        dc_call,
                        st0.value.func.value.attr,
                    )
        if not forwarders:
            continue

        for m in cls.body:
            if not isinstance(m, ast.FunctionDef) or m.name in forwarders:
                continue

            class _FwdInliner(ast.NodeTransformer):
                def __init__(
                    self, fwds: dict[str, tuple[list[str], ast.Call, str]]
                ) -> None:
                    self._fwds = fwds

                def visit_Expr(self, node: ast.Expr) -> ast.AST:
                    if (
                        isinstance(node.value, ast.Call)
                        and isinstance(node.value.func, ast.Attribute)
                        and isinstance(node.value.func.value, ast.Name)
                        and node.value.func.value.id == "self"
                        and node.value.func.attr in self._fwds
                        and not node.value.keywords
                    ):
                        p_names, dc_tpl, lst_attr = self._fwds[node.value.func.attr]
                        if len(node.value.args) == len(p_names):
                            arg_map = dict(zip(p_names, node.value.args, strict=True))
                            new_dc = copy.deepcopy(dc_tpl)

                            class _SubArg(ast.NodeTransformer):
                                def visit_Name(self, n: ast.Name) -> ast.AST:
                                    if n.id in arg_map and isinstance(n.ctx, ast.Load):
                                        return copy.deepcopy(arg_map[n.id])
                                    return n

                            new_dc = _SubArg().visit(new_dc)
                            rep = ast.Expr(
                                value=ast.Call(
                                    func=ast.Attribute(
                                        value=ast.Attribute(
                                            value=ast.Name("self", ast.Load()),
                                            attr=lst_attr,
                                            ctx=ast.Load(),
                                        ),
                                        attr="append",
                                        ctx=ast.Load(),
                                    ),
                                    args=[new_dc],
                                    keywords=[],
                                )
                            )
                            ast.copy_location(rep, node)
                            ast.fix_missing_locations(rep)
                            return rep
                    return self.generic_visit(node)

            _FwdInliner(forwarders).visit(m)
        cls.body = [
            st for st in cls.body if not (isinstance(st, ast.FunctionDef) and st.name in forwarders)
        ]


def _default_expr_for_type(ann: ast.expr) -> ast.expr:
    if isinstance(ann, ast.Name):
        if ann.id == "int":
            return ast.Constant(0)
        if ann.id == "float":
            return ast.Constant(0.0)
        if ann.id == "bool":
            return ast.Constant(False)
        if ann.id == "str":
            return ast.Constant("")
    if isinstance(ann, ast.Subscript) and isinstance(ann.value, ast.Name):
        if ann.value.id == "Optional":
            return ast.Constant(None)
        if ann.value.id in ("list", "List"):
            return ast.List(elts=[], ctx=ast.Load())
    return ast.Constant(None)


def _infer_local_ann_map(
    fn: ast.FunctionDef, cls_name: str, cls_map: dict[str, ast.ClassDef]
) -> dict[str, ast.expr]:
    env: dict[str, ast.expr] = {"self": ast.Name(cls_name, ast.Load())}
    for a in fn.args.args:
        if a.annotation is not None:
            env[a.arg] = copy.deepcopy(a.annotation)
    cls_field_anns: dict[tuple[str, str], ast.expr] = {}
    for cname, cnode in cls_map.items():
        for b in cnode.body:
            if isinstance(b, ast.AnnAssign) and isinstance(b.target, ast.Name):
                cls_field_anns[(cname, b.target.id)] = b.annotation
            elif isinstance(b, ast.FunctionDef) and b.name == "__init__":
                for ib in b.body:
                    if (
                        isinstance(ib, ast.AnnAssign)
                        and isinstance(ib.target, ast.Attribute)
                        and isinstance(ib.target.value, ast.Name)
                        and ib.target.value.id == "self"
                    ):
                        cls_field_anns[(cname, ib.target.attr)] = ib.annotation
    for nd in ast.walk(fn):
        if (
            isinstance(nd, ast.Assign)
            and len(nd.targets) == 1
            and isinstance(nd.targets[0], ast.Name)
        ):
            v = nd.value
            if isinstance(v, ast.Constant):
                if type(v.value) is bool:
                    env.setdefault(nd.targets[0].id, ast.Name("bool", ast.Load()))
                elif type(v.value) is int:
                    env.setdefault(nd.targets[0].id, ast.Name("int", ast.Load()))
                elif type(v.value) is float:
                    env.setdefault(nd.targets[0].id, ast.Name("float", ast.Load()))
                elif type(v.value) is str:
                    env.setdefault(nd.targets[0].id, ast.Name("str", ast.Load()))
            elif isinstance(v, ast.Attribute):
                if isinstance(v.value, ast.Name) and v.value.id in env:
                    base_a = env[v.value.id]
                    if isinstance(base_a, ast.Name) and (base_a.id, v.attr) in cls_field_anns:
                        env.setdefault(
                            nd.targets[0].id,
                            copy.deepcopy(cls_field_anns[(base_a.id, v.attr)]),
                        )
                elif (
                    isinstance(v.value, ast.Attribute)
                    and isinstance(v.value.value, ast.Name)
                    and v.value.value.id == "self"
                ):
                    sa = cls_field_anns.get((cls_name, v.value.attr))
                    if isinstance(sa, ast.Name) and (sa.id, v.attr) in cls_field_anns:
                        env.setdefault(
                            nd.targets[0].id,
                            copy.deepcopy(cls_field_anns[(sa.id, v.attr)]),
                        )
            elif (
                isinstance(v, ast.Call)
                and isinstance(v.func, ast.Attribute)
                and isinstance(v.func.value, ast.Name)
                and v.func.value.id == "self"
            ):
                    owner_c = cls_map.get(cls_name)
                    if owner_c is not None:
                        callee = next(
                            (
                                cm
                                for cm in owner_c.body
                                if isinstance(cm, ast.FunctionDef) and cm.name == v.func.attr
                            ),
                            None,
                        )
                        if callee is not None and callee.returns is not None:
                            env.setdefault(nd.targets[0].id, copy.deepcopy(callee.returns))
    return env


def _common_cap_ann(
    a: ast.expr, b: ast.expr, cls_map: dict[str, ast.ClassDef]
) -> ast.expr:
    ua = ast.unparse(a)
    ub = ast.unparse(b)
    if ua == ub:
        return a
    if isinstance(a, ast.Name) and isinstance(b, ast.Name) and a.id in cls_map and b.id in cls_map:
        ca = cls_map[a.id]
        cb = cls_map[b.id]
        if ca.bases and isinstance(ca.bases[0], ast.Name):
            base_a = ca.bases[0].id
            if base_a == b.id:
                return ast.Name(base_a, ast.Load())
            if cb.bases and isinstance(cb.bases[0], ast.Name) and cb.bases[0].id == base_a:
                return ast.Name(base_a, ast.Load())
        if cb.bases and isinstance(cb.bases[0], ast.Name) and cb.bases[0].id == a.id:
            return ast.Name(a.id, ast.Load())
    return a


def defunctionalize_any_dataclass_callbacks(tree: ast.Module) -> None:
    """Defunctionalize `@dataclass` `on_*: Any = None` callback fields within one host class."""
    _inline_one_line_cb_forwarders(tree)
    mod_names = _mod_global_names(tree)
    cls_map: dict[str, ast.ClassDef] = {
        st.name: st
        for st in tree.body
        if isinstance(st, ast.ClassDef) and not st.name.startswith("mod_")
    }
    parents: dict[ast.AST, ast.AST] = {}
    for par in ast.walk(tree):
        for ch in ast.iter_child_nodes(par):
            parents[ch] = par

    for dc in list(cls_map.values()):
        if not _is_dataclass(dc):
            continue
        dc_fields = {
            st.target.id: st
            for st in dc.body
            if isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name)
        }
        for fname, fdecl in list(dc_fields.items()):
            if not (
                fname.startswith("on_")
                and isinstance(fdecl.annotation, ast.Name)
                and fdecl.annotation.id == "Any"
                and isinstance(fdecl.value, ast.Constant)
                and fdecl.value.value is None
            ):
                continue

            # Gather all constructor calls passing `fname=...`.
            sites: list[tuple[ast.ClassDef, ast.FunctionDef, ast.Call, ast.keyword]] = []
            host_cls: ast.ClassDef | None = None
            ok = True
            for nd in ast.walk(tree):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Name)
                    and nd.func.id == dc.name
                ):
                    kw_hit = next((kw for kw in nd.keywords if kw.arg == fname), None)
                    if kw_hit is None:
                        continue
                    cur: ast.AST | None = parents.get(nd)
                    enc_fn: ast.FunctionDef | None = None
                    enc_cls: ast.ClassDef | None = None
                    while cur is not None:
                        if enc_fn is None and isinstance(cur, ast.FunctionDef):
                            enc_fn = cur
                        elif isinstance(cur, ast.ClassDef):
                            enc_cls = cur
                            break
                        cur = parents.get(cur)
                    if enc_fn is None or enc_cls is None:
                        ok = False
                        break
                    if host_cls is None:
                        host_cls = enc_cls
                    elif host_cls is not enc_cls:
                        ok = False
                        break
                    sites.append((enc_cls, enc_fn, nd, kw_hit))
            if not ok or not sites or host_cls is None:
                continue

            # Collect capture specs per site.
            site_infos: list[
                tuple[
                    ast.FunctionDef,
                    ast.Call,
                    ast.keyword,
                    list[ast.stmt],
                    dict[str, tuple[ast.expr, ast.expr]],
                ]
            ] = []
            nested_to_remove: list[tuple[ast.FunctionDef, ast.FunctionDef]] = []
            for _ec, enc_fn, ctor_call, kw_hit in sites:
                val = kw_hit.value
                cb_stmts: list[ast.stmt] | None = None
                if isinstance(val, ast.Lambda) and not val.args.args and not val.args.defaults:
                    cb_stmts = _body_to_stmts(copy.deepcopy(val.body))
                elif isinstance(val, ast.Name):
                    nd_def = next(
                        (
                            s
                            for s in enc_fn.body
                            if isinstance(s, ast.FunctionDef) and s.name == val.id
                        ),
                        None,
                    )
                    if nd_def is not None and not nd_def.args.args:
                        cb_stmts = copy.deepcopy(nd_def.body)
                        nested_to_remove.append((enc_fn, nd_def))
                if cb_stmts is None:
                    ok = False
                    break

                # Existing fields passed on this constructor call can be reused directly.
                passed_by_expr: dict[str, str] = {}
                for kw_c in ctor_call.keywords:
                    if kw_c.arg is not None and kw_c.arg != fname:
                        passed_by_expr[ast.unparse(kw_c.value)] = kw_c.arg

                env = _infer_local_ann_map(enc_fn, host_cls.name, cls_map)
                caps: dict[str, tuple[ast.expr, ast.expr]] = {}
                for st_c in cb_stmts:
                    for nd_c in ast.walk(st_c):
                        if (
                            isinstance(nd_c, ast.Attribute)
                            and isinstance(nd_c.value, ast.Name)
                            and nd_c.value.id in env
                            and nd_c.value.id not in mod_names
                            and nd_c.value.id != "self"
                        ):
                            base_a = env[nd_c.value.id]
                            if (
                                isinstance(base_a, ast.Name)
                                and base_a.id in cls_map
                                and isinstance(nd_c.ctx, ast.Load)
                            ):
                                # Capture attribute read like `hero.owner` if parent isn't a call.
                                c_node = cls_map[base_a.id]
                                f_ann: ast.expr | None = None
                                for b in c_node.body:
                                    if (
                                        isinstance(b, ast.AnnAssign)
                                        and isinstance(b.target, ast.Name)
                                        and b.target.id == nd_c.attr
                                    ):
                                        f_ann = b.annotation
                                    elif (
                                        isinstance(b, ast.FunctionDef)
                                        and b.name == "__init__"
                                    ):
                                        for ib in b.body:
                                            if (
                                                isinstance(ib, ast.Assign)
                                                and len(ib.targets) == 1
                                                and isinstance(ib.targets[0], ast.Attribute)
                                                and isinstance(ib.targets[0].value, ast.Name)
                                                and ib.targets[0].value.id == "self"
                                                and ib.targets[0].attr == nd_c.attr
                                                and isinstance(ib.value, ast.Name)
                                            ):
                                                pa = next(
                                                    (
                                                        a.annotation
                                                        for a in b.args.args
                                                        if a.arg == ib.value.id
                                                    ),
                                                    None,
                                                )
                                                if pa is not None:
                                                    f_ann = pa
                                if (f_ann is not None and not isinstance(f_ann, ast.Name)) or (
                                    isinstance(f_ann, ast.Name)
                                    and f_ann.id in ("str", "int", "float", "bool")
                                ):
                                    caps[ast.unparse(nd_c)] = (
                                        copy.deepcopy(nd_c),
                                        copy.deepcopy(f_ann),
                                    )
                # Collect free local Name loads (skipping those covered by `foo.bar` caps).
                cap_prefixes = {k.split(".")[0] for k in caps if "." in k}
                cb_parents: dict[ast.AST, ast.AST] = {}
                for st_c in cb_stmts:
                    for p_c in ast.walk(st_c):
                        for ch_c in ast.iter_child_nodes(p_c):
                            cb_parents[ch_c] = p_c
                for st_c in cb_stmts:
                    for nd_c in ast.walk(st_c):
                        if (
                            isinstance(nd_c, ast.Name)
                            and isinstance(nd_c.ctx, ast.Load)
                            and nd_c.id not in mod_names
                            and nd_c.id != "self"
                        ):
                            par_c = cb_parents.get(nd_c)
                            if (
                                isinstance(par_c, ast.Attribute)
                                and par_c.value is nd_c
                                and ast.unparse(par_c) in caps
                            ):
                                continue
                            if (
                                nd_c.id in cap_prefixes
                                and isinstance(par_c, ast.Attribute)
                                and par_c.value is nd_c
                            ):
                                continue
                            if nd_c.id in passed_by_expr:
                                continue
                            ty_a = env.get(nd_c.id)
                            if ty_a is None:
                                ok = False
                                break
                            caps[nd_c.id] = (copy.deepcopy(nd_c), copy.deepcopy(ty_a))
                    if not ok:
                        break
                if not ok:
                    break
                site_infos.append((enc_fn, ctor_call, kw_hit, cb_stmts, caps))
            if not ok:
                continue

            # Allocate shared typed capture fields on `dc`.
            slot_specs: list[tuple[str, ast.expr]] = []  # (field_name, field_ann)
            site_bindings: list[dict[str, str]] = []  # expr_str -> dc field name
            for _enc_fn, ctor_call, _kw_hit, _cb_stmts, caps in site_infos:
                passed_by_expr = {
                    ast.unparse(kw_c.value): kw_c.arg
                    for kw_c in ctor_call.keywords
                    if kw_c.arg is not None and kw_c.arg != fname
                }
                bind: dict[str, str] = dict(passed_by_expr)
                used_slots: set[str] = set()
                for expr_key, (_expr_nd, expr_ann) in caps.items():
                    if expr_key in bind:
                        continue
                    chosen_slot: str | None = None
                    for s_idx, (s_nm, s_ann) in enumerate(slot_specs):
                        if s_nm in used_slots:
                            continue
                        is_cls_pair = (
                            isinstance(s_ann, ast.Name)
                            and isinstance(expr_ann, ast.Name)
                            and s_ann.id in cls_map
                            and expr_ann.id in cls_map
                        )
                        if ast.unparse(s_ann) == ast.unparse(expr_ann) or is_cls_pair:
                            merged_ann = _common_cap_ann(s_ann, expr_ann, cls_map)
                            if ast.unparse(merged_ann) == ast.unparse(s_ann) or is_cls_pair:
                                slot_specs[s_idx] = (s_nm, merged_ann)
                                chosen_slot = s_nm
                                break
                    if chosen_slot is None:
                        chosen_slot = f"_{fname}_c{len(slot_specs)}"
                        slot_specs.append((chosen_slot, expr_ann))
                    used_slots.add(chosen_slot)
                    bind[expr_key] = chosen_slot
                site_bindings.append(bind)

            # Mutate `dc`: change `fname: Any = None` to `fname: int = 0` and append capture slots.
            fdecl.annotation = ast.Name("int", ast.Load())
            fdecl.value = ast.Constant(0)
            for s_nm, s_ann in slot_specs:
                is_prim = isinstance(s_ann, ast.Name) and s_ann.id in (
                    "int",
                    "float",
                    "bool",
                    "str",
                )
                decl_ann: ast.expr = (
                    s_ann
                    if is_prim
                    else ast.Subscript(
                        value=ast.Name("Optional", ast.Load()),
                        slice=copy.deepcopy(s_ann),
                        ctx=ast.Load(),
                    )
                )
                dc.body.append(
                    ast.AnnAssign(
                        target=ast.Name(s_nm, ast.Store()),
                        annotation=decl_ann,
                        value=_default_expr_for_type(decl_ann),
                        simple=1,
                    )
                )
            ast.fix_missing_locations(dc)

            # Build dispatcher method on `host_cls`.
            disp_name = f"_cb_{dc.name}_{fname}"
            disp_body: list[ast.stmt] = []
            cur_if: ast.If | None = None
            for idx, (_enc_fn, ctor_call, kw_hit, cb_stmts, caps) in enumerate(site_infos):
                tag = idx + 1
                kw_hit.value = ast.Constant(tag)
                bind = site_bindings[idx]
                for expr_key, (expr_nd, _expr_ann) in caps.items():
                    slot_nm = bind[expr_key]
                    if slot_nm.startswith(f"_{fname}_c"):
                        ctor_call.keywords.append(
                            ast.keyword(arg=slot_nm, value=copy.deepcopy(expr_nd))
                        )

                class _SubCap(ast.NodeTransformer):
                    def __init__(self, bmap: dict[str, str]) -> None:
                        self._b = bmap

                    def visit_Attribute(self, node: ast.Attribute) -> ast.AST:
                        key = ast.unparse(node)
                        if key in self._b:
                            rep = ast.Attribute(
                                ast.Name("_cb_obj", ast.Load()), self._b[key], node.ctx
                            )
                            return ast.copy_location(rep, node)
                        return self.generic_visit(node)

                    def visit_Name(self, node: ast.Name) -> ast.AST:
                        if node.id in self._b and isinstance(node.ctx, ast.Load):
                            rep = ast.Attribute(
                                ast.Name("_cb_obj", ast.Load()), self._b[node.id], node.ctx
                            )
                            return ast.copy_location(rep, node)
                        return node

                sub_cap = _SubCap(bind)
                br_stmts: list[ast.stmt] = []
                for s_cb in cb_stmts:
                    res_s = sub_cap.visit(s_cb)
                    if isinstance(res_s, ast.stmt):
                        br_stmts.append(res_s)
                if len(site_infos) == 1:
                    disp_body = br_stmts
                elif idx == len(site_infos) - 1 and cur_if is not None:
                    cur_if.orelse = br_stmts
                else:
                    br = ast.If(
                        test=ast.Compare(
                            left=ast.Attribute(
                                ast.Name("_cb_obj", ast.Load()), fname, ast.Load()
                            ),
                            ops=[ast.Eq()],
                            comparators=[ast.Constant(tag)],
                        ),
                        body=br_stmts,
                        orelse=[],
                    )
                    if cur_if is None:
                        disp_body.append(br)
                    else:
                        cur_if.orelse = [br]
                    cur_if = br

            disp_fn = ast.FunctionDef(
                name=disp_name,
                args=ast.arguments(
                    posonlyargs=[],
                    args=[
                        ast.arg(arg="self"),
                        ast.arg(arg="_cb_obj", annotation=ast.Name(dc.name, ast.Load())),
                    ],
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
            host_cls.body.append(disp_fn)

            for enc_fn, nd_def in nested_to_remove:
                enc_fn.body = [s for s in enc_fn.body if s is not nd_def]

            # Collect loop-var / local-var -> class mappings in `host_cls` so `anim.on_impact()`
            # dispatches to `_cb_AttackAnim_on_impact` while `proj.on_impact()` dispatches to
            # `_cb_Projectile_on_impact` when two dataclasses share the same callback field name.
            host_list_elems: dict[str, str] = {}
            for hb in host_cls.body:
                if (
                    isinstance(hb, ast.AnnAssign)
                    and isinstance(hb.target, ast.Name)
                    and isinstance(hb.annotation, ast.Subscript)
                    and isinstance(hb.annotation.value, ast.Name)
                    and hb.annotation.value.id in ("list", "List")
                    and isinstance(hb.annotation.slice, ast.Name)
                ):
                    host_list_elems[hb.target.id] = hb.annotation.slice.id
                elif isinstance(hb, ast.FunctionDef) and hb.name == "__init__":
                    for ib in hb.body:
                        if (
                            isinstance(ib, ast.AnnAssign)
                            and isinstance(ib.target, ast.Attribute)
                            and isinstance(ib.target.value, ast.Name)
                            and ib.target.value.id == "self"
                            and isinstance(ib.annotation, ast.Subscript)
                            and isinstance(ib.annotation.value, ast.Name)
                            and ib.annotation.value.id in ("list", "List")
                            and isinstance(ib.annotation.slice, ast.Name)
                        ):
                            host_list_elems[ib.target.attr] = ib.annotation.slice.id

            # Rewrite `if obj.<fname>: obj.<fname>()` calls inside `host_cls`.
            for m_h in host_cls.body:
                if not isinstance(m_h, ast.FunctionDef) or m_h is disp_fn:
                    continue
                var_cls: dict[str, str] = {
                    a.arg: a.annotation.id
                    for a in m_h.args.args
                    if isinstance(a.annotation, ast.Name)
                }
                for nd_v in ast.walk(m_h):
                    if isinstance(nd_v, ast.For) and isinstance(nd_v.target, ast.Name):
                        it_e = nd_v.iter
                        if (
                            isinstance(it_e, ast.Call)
                            and isinstance(it_e.func, ast.Name)
                            and it_e.func.id == "list"
                            and len(it_e.args) == 1
                        ):
                            it_e = it_e.args[0]
                        if (
                            isinstance(it_e, ast.Attribute)
                            and isinstance(it_e.value, ast.Name)
                            and it_e.value.id == "self"
                            and it_e.attr in host_list_elems
                        ):
                            var_cls[nd_v.target.id] = host_list_elems[it_e.attr]

                class _CallRw(ast.NodeTransformer):
                    def __init__(
                        self, f_nm: str, d_nm: str, target_dc: str, vcls: dict[str, str]
                    ) -> None:
                        self._f = f_nm
                        self._d = d_nm
                        self._tdc = target_dc
                        self._vcls = vcls

                    def visit_If(self, node: ast.If) -> ast.AST:
                        node = self.generic_visit(node)  # type: ignore[assignment]
                        test_attr: ast.Attribute | None = None
                        if isinstance(node.test, ast.Attribute):
                            test_attr = node.test
                        elif (
                            isinstance(node.test, ast.Compare)
                            and isinstance(node.test.left, ast.Attribute)
                            and len(node.test.ops) == 1
                            and isinstance(node.test.ops[0], ast.IsNot)
                            and len(node.test.comparators) == 1
                            and isinstance(node.test.comparators[0], ast.Constant)
                            and node.test.comparators[0].value is None
                        ):
                            test_attr = node.test.left
                        if (
                            test_attr is not None
                            and test_attr.attr == self._f
                            and isinstance(test_attr.value, ast.Name)
                            and (
                                test_attr.value.id not in self._vcls
                                or self._vcls[test_attr.value.id] == self._tdc
                            )
                            and len(node.body) == 1
                            and not node.orelse
                            and isinstance(node.body[0], ast.Expr)
                            and isinstance(node.body[0].value, ast.Call)
                            and isinstance(node.body[0].value.func, ast.Attribute)
                            and node.body[0].value.func.attr == self._f
                            and not node.body[0].value.args
                        ):
                            recv = copy.deepcopy(test_attr.value)
                            node.test = ast.Compare(
                                left=ast.Attribute(recv, self._f, ast.Load()),
                                ops=[ast.NotEq()],
                                comparators=[ast.Constant(0)],
                            )
                            node.body[0] = ast.Expr(
                                value=ast.Call(
                                    func=ast.Attribute(
                                        ast.Name("self", ast.Load()), self._d, ast.Load()
                                    ),
                                    args=[copy.deepcopy(node.body[0].value.func.value)],
                                    keywords=[],
                                )
                            )
                            ast.fix_missing_locations(node)
                        return node

                _CallRw(fname, disp_name, dc.name, var_cls).visit(m_h)

    if not any(isinstance(n, ast.Name) and n.id == "Any" for n in ast.walk(tree)):
        new_body: list[ast.stmt] = []
        for st in tree.body:
            if isinstance(st, ast.ImportFrom) and st.module == "typing":
                kept = [a for a in st.names if a.name != "Any"]
                if kept:
                    st.names = kept
                    new_body.append(st)
            else:
                new_body.append(st)
        tree.body = new_body


def lower_command_card_dicts(tree: ast.Module) -> None:
    """Lower `build_command_card() -> List[dict]` with `"action"` lambdas to a `@dataclass`."""
    cls_map: dict[str, ast.ClassDef] = {
        st.name: st
        for st in tree.body
        if isinstance(st, ast.ClassDef) and not st.name.startswith("mod_")
    }
    created: list[ast.stmt] = []
    for cls in list(cls_map.values()):
        for fn in list(cls.body):
            if (
                not isinstance(fn, ast.FunctionDef)
                or fn.returns is None
                or ast.unparse(fn.returns) not in ("List[dict]", "list[dict]")
            ):
                continue
            appends: list[ast.Call] = []
            for nd in ast.walk(fn):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Attribute)
                    and nd.func.attr == "append"
                    and len(nd.args) == 1
                    and isinstance(nd.args[0], ast.Dict)
                ):
                    appends.append(nd)
            if not appends:
                continue
            # Check all appended dicts share the same const-str keys including `"action"`.
            parsed_keys: list[str] | None = None
            ok = True
            for ap in appends:
                d = ap.args[0]
                assert isinstance(d, ast.Dict)
                if not all(
                    isinstance(k, ast.Constant) and isinstance(k.value, str) for k in d.keys
                ):
                    ok = False
                    break
                ks = [
                    k.value
                    for k in d.keys
                    if isinstance(k, ast.Constant) and isinstance(k.value, str)
                ]
                if "action" not in ks:
                    ok = False
                    break
                if parsed_keys is None:
                    parsed_keys = ks
                elif parsed_keys != ks:
                    ok = False
                    break
                act_idx = ks.index("action")
                act_v = d.values[act_idx]
                if not (
                    (
                        isinstance(act_v, ast.Lambda)
                        and len(act_v.args.args) == len(act_v.args.defaults)
                    )
                    or (
                        isinstance(act_v, ast.Attribute)
                        and isinstance(act_v.value, ast.Name)
                        and act_v.value.id == "self"
                    )
                ):
                    ok = False
                    break
            if not ok or parsed_keys is None:
                continue

            env = _infer_local_ann_map(fn, cls.name, cls_map)
            # Detect `isinstance(first, Building)` style narrowing for `first` / `units`.
            for nd in ast.walk(fn):
                if (
                    isinstance(nd, ast.If)
                    and isinstance(nd.test, ast.Call)
                    and isinstance(nd.test.func, ast.Name)
                    and nd.test.func.id == "isinstance"
                    and len(nd.test.args) == 2
                    and isinstance(nd.test.args[0], ast.Name)
                    and isinstance(nd.test.args[1], ast.Name)
                    and nd.test.args[1].id in cls_map
                ):
                    env[nd.test.args[0].id] = ast.Name(nd.test.args[1].id, ast.Load())
                elif (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Name)
                    and isinstance(nd.value, ast.ListComp)
                    and len(nd.value.generators) == 1
                ):
                    g0 = nd.value.generators[0]
                    for if_e in g0.ifs:
                        for sub_e in ast.walk(if_e):
                            if (
                                isinstance(sub_e, ast.Call)
                                and isinstance(sub_e.func, ast.Name)
                                and sub_e.func.id == "isinstance"
                                and len(sub_e.args) == 2
                                and isinstance(sub_e.args[1], ast.Name)
                                and sub_e.args[1].id in cls_map
                            ):
                                env[nd.targets[0].id] = ast.Subscript(
                                    value=ast.Name("list", ast.Load()),
                                    slice=ast.Name(sub_e.args[1].id, ast.Load()),
                                    ctx=ast.Load(),
                                )
            mod_names = _mod_global_names(tree)
            # Also collect comprehension loop target names to avoid treating them as free.
            str_keys = [k for k in parsed_keys if k != "action"]
            slot_specs: list[tuple[str, ast.expr]] = []
            tag_data: list[
                tuple[ast.Call, list[ast.stmt], dict[str, str], list[tuple[str, ast.expr]]]
            ] = []

            for ap in appends:
                d = ap.args[0]
                assert isinstance(d, ast.Dict)
                act_v = d.values[parsed_keys.index("action")]
                if isinstance(act_v, ast.Attribute) and isinstance(act_v.value, ast.Name):
                    cb_stmts: list[ast.stmt] = [
                        ast.Expr(
                            value=ast.Call(func=copy.deepcopy(act_v), args=[], keywords=[])
                        )
                    ]
                    caps: list[tuple[str, ast.expr, ast.expr]] = []
                else:
                    assert isinstance(act_v, ast.Lambda)
                    cb_stmts = _body_to_stmts(copy.deepcopy(act_v.body))
                    caps = []
                    for a_arg, d_val in zip(act_v.args.args, act_v.args.defaults, strict=True):
                        val_ann: ast.expr | None = None
                        if isinstance(d_val, ast.Name):
                            val_ann = env.get(d_val.id)
                        if val_ann is None:
                            val_ann = ast.Name("str", ast.Load())
                        caps.append((a_arg.arg, copy.deepcopy(d_val), copy.deepcopy(val_ann)))
                    def_nms = {a.arg for a in act_v.args.args}
                    comp_tgts = {
                        t.id
                        for s_c in cb_stmts
                        for n_c in ast.walk(s_c)
                        if isinstance(n_c, ast.For)
                        for t in ast.walk(n_c.target)
                        if isinstance(t, ast.Name)
                    }
                    seen_free: set[str] = set()
                    for s_c in cb_stmts:
                        for n_c in ast.walk(s_c):
                            if (
                                isinstance(n_c, ast.Name)
                                and isinstance(n_c.ctx, ast.Load)
                                and n_c.id not in mod_names
                                and n_c.id != "self"
                                and n_c.id not in def_nms
                                and n_c.id not in comp_tgts
                                and n_c.id not in seen_free
                            ):
                                f_ann = env.get(n_c.id)
                                if f_ann is not None:
                                    caps.append(
                                        (n_c.id, ast.Name(n_c.id, ast.Load()), copy.deepcopy(f_ann))
                                    )
                                    seen_free.add(n_c.id)

                bind: dict[str, str] = {}
                ctor_caps: list[tuple[str, ast.expr]] = []
                used_slots: set[str] = set()
                for cap_nm, cap_val, cap_ann in caps:
                    is_prim = isinstance(cap_ann, ast.Name) and cap_ann.id in (
                        "int",
                        "float",
                        "bool",
                        "str",
                    )
                    is_list = (
                        isinstance(cap_ann, ast.Subscript)
                        and isinstance(cap_ann.value, ast.Name)
                        and cap_ann.value.id in ("list", "List")
                    )
                    slot_ann: ast.expr = (
                        cap_ann
                        if (is_prim or is_list)
                        else ast.Subscript(
                            value=ast.Name("Optional", ast.Load()),
                            slice=copy.deepcopy(cap_ann),
                            ctx=ast.Load(),
                        )
                    )
                    chosen: str | None = None
                    for s_nm, s_ann in slot_specs:
                        if s_nm not in used_slots and ast.unparse(s_ann) == ast.unparse(slot_ann):
                            chosen = s_nm
                            break
                    if chosen is None:
                        chosen = f"_a{len(slot_specs)}"
                        slot_specs.append((chosen, slot_ann))
                    used_slots.add(chosen)
                    bind[cap_nm] = chosen
                    ctor_caps.append((chosen, cap_val))
                tag_data.append((ap, cb_stmts, bind, ctor_caps))

            rec_name = f"_CompatCmd_{cls.name}_{fn.name}"
            dc_body: list[ast.stmt] = [
                ast.AnnAssign(
                    target=ast.Name(k, ast.Store()),
                    annotation=ast.Name("str", ast.Load()),
                    value=None,
                    simple=1,
                )
                for k in str_keys
            ]
            dc_body.append(
                ast.AnnAssign(
                    target=ast.Name("action_tag", ast.Store()),
                    annotation=ast.Name("int", ast.Load()),
                    value=None,
                    simple=1,
                )
            )
            for s_nm, s_ann in slot_specs:
                dc_body.append(
                    ast.AnnAssign(
                        target=ast.Name(s_nm, ast.Store()),
                        annotation=s_ann,
                        value=None,
                        simple=1,
                    )
                )
            dc_cls = ast.ClassDef(
                name=rec_name,
                bases=[],
                keywords=[],
                body=dc_body,
                decorator_list=[ast.Name("dataclass", ast.Load())],
            )
            ast.fix_missing_locations(dc_cls)
            created.append(dc_cls)

            # Build dispatcher method on `cls`.
            disp_nm = f"_cb_cmd_{fn.name}"
            disp_body: list[ast.stmt] = []
            cur_if: ast.If | None = None
            for idx, (ap, cb_stmts, bind, ctor_caps) in enumerate(tag_data):
                d = ap.args[0]
                assert isinstance(d, ast.Dict)
                val_by_k = {
                    k.value: v
                    for k, v in zip(d.keys, d.values, strict=True)
                    if isinstance(k, ast.Constant) and isinstance(k.value, str)
                }
                ctor_kws = [
                    ast.keyword(arg=k, value=val_by_k[k]) for k in str_keys
                ]
                ctor_kws.append(ast.keyword(arg="action_tag", value=ast.Constant(idx)))
                cap_map = dict(ctor_caps)
                for s_nm, s_ann in slot_specs:
                    ctor_kws.append(
                        ast.keyword(
                            arg=s_nm,
                            value=cap_map.get(s_nm, _default_expr_for_type(s_ann)),
                        )
                    )
                ap.args[0] = ast.copy_location(
                    ast.Call(
                        func=ast.Name(rec_name, ast.Load()),
                        args=[],
                        keywords=ctor_kws,
                    ),
                    d,
                )

                class _SubCmdCap(ast.NodeTransformer):
                    def __init__(self, bmap: dict[str, str]) -> None:
                        self._b = bmap

                    def visit_Name(self, node: ast.Name) -> ast.AST:
                        if node.id in self._b and isinstance(node.ctx, ast.Load):
                            rep = ast.Attribute(
                                ast.Name("_cmd", ast.Load()), self._b[node.id], node.ctx
                            )
                            return ast.copy_location(rep, node)
                        return node

                sub_c = _SubCmdCap(bind)
                br_stmts = [
                    sub_c.visit(s) for s in cb_stmts if isinstance(s, ast.stmt)
                ]
                if len(tag_data) == 1:
                    disp_body = br_stmts
                elif idx == len(tag_data) - 1 and cur_if is not None:
                    cur_if.orelse = br_stmts
                else:
                    br = ast.If(
                        test=ast.Compare(
                            left=ast.Attribute(
                                ast.Name("_cmd", ast.Load()), "action_tag", ast.Load()
                            ),
                            ops=[ast.Eq()],
                            comparators=[ast.Constant(idx)],
                        ),
                        body=br_stmts,
                        orelse=[],
                    )
                    if cur_if is None:
                        disp_body.append(br)
                    else:
                        cur_if.orelse = [br]
                    cur_if = br

            disp_fn = ast.FunctionDef(
                name=disp_nm,
                args=ast.arguments(
                    posonlyargs=[],
                    args=[
                        ast.arg(arg="self"),
                        ast.arg(arg="_cmd", annotation=ast.Name(rec_name, ast.Load())),
                    ],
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
            cls.body.append(disp_fn)

            # Rewrite `fn` signature and local `cmds: List[dict]`.
            fn.returns = ast.Subscript(
                ast.Name("list", ast.Load()), ast.Name(rec_name, ast.Load()), ast.Load()
            )
            for nd in ast.walk(fn):
                if (
                    isinstance(nd, ast.AnnAssign)
                    and isinstance(nd.target, ast.Name)
                    and nd.target.id == "cmds"
                ):
                    nd.annotation = ast.Subscript(
                        ast.Name("list", ast.Load()), ast.Name(rec_name, ast.Load()), ast.Load()
                    )

            # Rewrite `cmd_buttons`, `_draw_command_card`, `_draw_tooltip`, and `cmd["k"]`.
            cmd_var_names = {"cmd", "hovered", "hovered_cmd"}
            str_key_set = set(str_keys)
            for m_c in cls.body:
                if not isinstance(m_c, ast.FunctionDef) or m_c is fn or m_c is disp_fn:
                    continue
                for a_arg in m_c.args.args:
                    if (
                        a_arg.arg == "cmd"
                        and a_arg.annotation is not None
                        and ast.unparse(a_arg.annotation) == "dict"
                    ):
                        a_arg.annotation = ast.Name(rec_name, ast.Load())
                if m_c.returns is not None and ast.unparse(m_c.returns) in (
                    "Optional[dict]",
                    "dict | None",
                ):
                    m_c.returns = ast.Subscript(
                        ast.Name("Optional", ast.Load()), ast.Name(rec_name, ast.Load()), ast.Load()
                    )

                class _CmdRw(ast.NodeTransformer):
                    def __init__(self, rnm: str, dnm: str, sks: set[str], cvars: set[str]) -> None:
                        self._r = rnm
                        self._d = dnm
                        self._sks = sks
                        self._cvars = cvars

                    def visit_AnnAssign(self, node: ast.AnnAssign) -> ast.AST:
                        node = self.generic_visit(node)  # type: ignore[assignment]
                        ann_s = ast.unparse(node.annotation)
                        if (
                            isinstance(node.target, ast.Attribute)
                            and node.target.attr == "cmd_buttons"
                            and "dict" in ann_s
                        ):
                            node.annotation = ast.parse(
                                f"list[tuple[mod_pygame___core__Rect, {self._r}]]",
                                mode="eval",
                            ).body
                        elif (
                            isinstance(node.target, ast.Name)
                            and node.target.id in self._cvars
                            and ann_s in ("Optional[dict]", "dict | None")
                        ):
                            node.annotation = ast.Subscript(
                                ast.Name("Optional", ast.Load()),
                                ast.Name(self._r, ast.Load()),
                                ast.Load(),
                            )
                        return node

                    def visit_Call(self, node: ast.Call) -> ast.AST:
                        node = self.generic_visit(node)  # type: ignore[assignment]
                        if (
                            not node.args
                            and not node.keywords
                            and isinstance(node.func, ast.Subscript)
                            and isinstance(node.func.value, ast.Name)
                            and node.func.value.id in self._cvars
                            and isinstance(node.func.slice, ast.Constant)
                            and node.func.slice.value == "action"
                        ):
                            rep = ast.Call(
                                func=ast.Attribute(
                                    ast.Name("self", ast.Load()), self._d, ast.Load()
                                ),
                                args=[ast.Name(node.func.value.id, ast.Load())],
                                keywords=[],
                            )
                            return ast.copy_location(rep, node)
                        return node

                    def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
                        node = self.generic_visit(node)  # type: ignore[assignment]
                        if (
                            isinstance(node.value, ast.Name)
                            and node.value.id in self._cvars
                            and isinstance(node.slice, ast.Constant)
                            and isinstance(node.slice.value, str)
                            and node.slice.value in self._sks
                        ):
                            rep = ast.Attribute(node.value, node.slice.value, node.ctx)
                            return ast.copy_location(rep, node)
                        return node

                _CmdRw(rec_name, disp_nm, str_key_set, cmd_var_names).visit(m_c)

    if created:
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
