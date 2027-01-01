"""Sound `--compat` defunctionalization for Ribbon `callbacks: dict[str, Callable]` registries."""

from __future__ import annotations

import ast
import copy

_WIDGET_CB_CTORS: frozenset[str] = frozenset(
    {
        "mod_tkinter__Button",
        "mod_tkinter__Spinbox",
        "mod_tkinter__ttk__Button",
        "mod_tkinter__ttk__Checkbutton",
        "mod_tkinter__ttk__Radiobutton",
        "mod_tkinter__ttk__Spinbox",
        "mod_customtkinter__CTkButton",
        "mod_customtkinter__CTkCheckBox",
        "mod_customtkinter__CTkSwitch",
    }
)


def _is_widget_cb_ctor(func: ast.expr) -> bool:
    if isinstance(func, ast.Name) and func.id in _WIDGET_CB_CTORS:
        return True
    return isinstance(func, ast.Attribute) and func.attr in (
        "Button",
        "Checkbutton",
        "Radiobutton",
        "Spinbox",
        "CTkButton",
        "CTkCheckBox",
        "CTkSwitch",
    )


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


def _is_noop_lambda(expr: ast.expr) -> bool:
    return (
        isinstance(expr, ast.Lambda)
        and isinstance(expr.body, ast.Constant)
        and expr.body.value is None
    )


def _match_cb_dict_get(
    expr: ast.expr, cb_attr: str, self_nm: str
) -> tuple[str, ast.expr | None] | None:
    """Match `self.<cb_attr>.get(key[, default])`."""
    if not (
        isinstance(expr, ast.Call)
        and isinstance(expr.func, ast.Attribute)
        and expr.func.attr == "get"
        and isinstance(expr.func.value, ast.Attribute)
        and isinstance(expr.func.value.value, ast.Name)
        and expr.func.value.value.id == self_nm
        and expr.func.value.attr == cb_attr
        and 1 <= len(expr.args) <= 2
        and not expr.keywords
        and isinstance(expr.args[0], ast.Constant)
        and isinstance(expr.args[0].value, str)
    ):
        return None
    fallback = expr.args[1] if len(expr.args) == 2 else None
    return expr.args[0].value, fallback


def _match_cb_dict_subscript(
    expr: ast.expr, cb_attr: str, self_nm: str
) -> str | None:
    """Match `self.<cb_attr>['key']`."""
    if not (
        isinstance(expr, ast.Subscript)
        and isinstance(expr.value, ast.Attribute)
        and isinstance(expr.value.value, ast.Name)
        and expr.value.value.id == self_nm
        and expr.value.attr == cb_attr
        and isinstance(expr.slice, ast.Constant)
        and isinstance(expr.slice.value, str)
    ):
        return None
    return expr.slice.value


def _is_partial_call(node: ast.Call) -> bool:
    if node.keywords or not (1 <= len(node.args) <= 2):
        return False
    return (
        isinstance(node.func, ast.Name)
        and (node.func.id == "partial" or node.func.id.endswith("__partial"))
    ) or (isinstance(node.func, ast.Attribute) and node.func.attr == "partial")


def _param_kind(fn: ast.FunctionDef, idx: int) -> str:
    """Classify the `idx`-th non-self parameter annotation as str/int/bool/float/any."""
    pos = idx + 1
    if pos >= len(fn.args.args):
        return "any"
    ann = fn.args.args[pos].annotation
    if isinstance(ann, ast.Name) and ann.id in ("str", "int", "bool", "float"):
        return ann.id
    return "any"


def _int_dict_ann() -> ast.Subscript:
    return ast.Subscript(
        value=ast.Name("dict", ast.Load()),
        slice=ast.Tuple([ast.Name("str", ast.Load()), ast.Name("int", ast.Load())], ast.Load()),
        ctx=ast.Load(),
    )


def _make_dispatcher(
    name: str,
    owner_self: str,
    entries: list[tuple[int, ast.stmt]],
    arg_ann: str | None,
) -> ast.FunctionDef:
    body: list[ast.stmt] = [ast.Return(None)]
    for fid, call_stmt in reversed(entries):
        body = [
            ast.If(
                test=ast.Compare(
                    left=ast.Name("_fid", ast.Load()),
                    ops=[ast.Eq()],
                    comparators=[ast.Constant(fid)],
                ),
                body=[call_stmt, ast.Return(None)],
                orelse=body,
            )
        ]
    fn_args = [
        ast.arg(arg=owner_self),
        ast.arg(arg="_fid", annotation=ast.Name("int", ast.Load())),
    ]
    if arg_ann is not None:
        fn_args.append(ast.arg(arg="_arg", annotation=ast.Name(arg_ann, ast.Load())))
    fn = ast.FunctionDef(
        name=name,
        args=ast.arguments(
            posonlyargs=[],
            args=fn_args,
            kwonlyargs=[],
            kw_defaults=[],
            defaults=[],
        ),
        body=body,
        decorator_list=[],
        returns=ast.Constant(None),
    )
    ast.fix_missing_locations(fn)
    return fn


def defunctionalize_ribbon_callbacks(tree: ast.Module) -> None:
    """Defunctionalize `callbacks = {'k': self.m | lambda: self.m(const)}` passed to a widget."""
    from pyfasmc.frontend.compat import _is_stdlib_mod_sym

    user_classes: dict[str, ast.ClassDef] = {
        st.name: st
        for st in tree.body
        if isinstance(st, ast.ClassDef) and not _is_stdlib_mod_sym(st.name)
    }
    if not user_classes:
        return

    # Find `d = { "k": self.m | lambda: self.m(const), ... }` passed to `RibbonCls(self, d, ...)`.
    for owner_cls in user_classes.values():
        owner_methods: dict[str, ast.FunctionDef] = {
            st.name: st for st in owner_cls.body if isinstance(st, ast.FunctionDef)
        }
        owner_disp_seq = 0
        for mem in list(owner_methods.values()):
            if not mem.args.args:
                continue
            ow_self = mem.args.args[0].arg
            cand_dicts: dict[str, tuple[ast.Assign, ast.Dict]] = {}
            for st in ast.walk(mem):
                if (
                    isinstance(st, ast.Assign)
                    and len(st.targets) == 1
                    and isinstance(st.targets[0], ast.Name)
                    and isinstance(st.value, ast.Dict)
                    and st.value.keys
                    and all(
                        isinstance(k, ast.Constant) and isinstance(k.value, str)
                        for k in st.value.keys
                    )
                ):
                    cand_dicts[st.targets[0].id] = (st, st.value)
            if not cand_dicts:
                continue

            for call in ast.walk(mem):
                if not (
                    isinstance(call, ast.Call)
                    and isinstance(call.func, ast.Name)
                    and call.func.id in user_classes
                    and call.func.id != owner_cls.name
                ):
                    continue
                ribbon_cls = user_classes[call.func.id]
                matched_pos: int | None = None
                dict_var: str | None = None
                for idx, arg in enumerate(call.args):
                    if isinstance(arg, ast.Name) and arg.id in cand_dicts:
                        matched_pos = idx
                        dict_var = arg.id
                        break
                if matched_pos is None or dict_var is None:
                    continue
                init_fn = next(
                    (
                        m
                        for m in ribbon_cls.body
                        if isinstance(m, ast.FunctionDef) and m.name == "__init__"
                    ),
                    None,
                )
                if init_fn is None or matched_pos + 1 >= len(init_fn.args.args):
                    continue
                rib_self = init_fn.args.args[0].arg
                param_arg = init_fn.args.args[matched_pos + 1]
                if not _is_callable_dict_ann(param_arg.annotation):
                    continue

                # Ensure ribbon class is constructed only here so `_cb_owner` stays sound.
                all_ctors = [
                    nd
                    for nd in ast.walk(tree)
                    if isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Name)
                    and nd.func.id == ribbon_cls.name
                ]
                if len(all_ctors) != 1:
                    continue

                # Locate `self.<cb_attr> = <param_arg>` in `RibbonCls.__init__`.
                cb_attrs = [
                    nd.targets[0].attr
                    for nd in ast.walk(init_fn)
                    if isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Attribute)
                    and isinstance(nd.targets[0].value, ast.Name)
                    and nd.targets[0].value.id == rib_self
                    and isinstance(nd.value, ast.Name)
                    and nd.value.id == param_arg.arg
                ]
                if len(cb_attrs) != 1:
                    continue
                cb_attr = cb_attrs[0]

                # Validate every entry in `callbacks = {...}` and assign integer IDs.
                asg_stmt, dict_node = cand_dicts[dict_var]
                entries_0: list[tuple[int, ast.stmt]] = []
                entries_by_kind: dict[str, list[tuple[int, ast.stmt]]] = {
                    "str": [],
                    "int": [],
                    "bool": [],
                    "float": [],
                    "any": [],
                }
                key_to_id: dict[str, int] = {}
                key_to_kind: dict[str, str] = {}
                new_vals: list[ast.expr] = []
                ok_dict = True
                next_fid = 1
                for k_node, v_node in zip(dict_node.keys, dict_node.values, strict=True):
                    assert isinstance(k_node, ast.Constant) and isinstance(k_node.value, str)
                    key_s = k_node.value
                    fid = next_fid
                    next_fid += 1
                    if (
                        isinstance(v_node, ast.Attribute)
                        and isinstance(v_node.value, ast.Name)
                        and v_node.value.id == ow_self
                        and v_node.attr in owner_methods
                    ):
                        t_meth = owner_methods[v_node.attr]
                        n_req = len(t_meth.args.args) - 1 - len(t_meth.args.defaults)
                        n_max = len(t_meth.args.args) - 1
                        if n_req == 0:
                            entries_0.append(
                                (
                                    fid,
                                    ast.Expr(
                                        ast.Call(
                                            func=ast.Attribute(
                                                ast.Name(ow_self, ast.Load()),
                                                v_node.attr,
                                                ast.Load(),
                                            ),
                                            args=[],
                                            keywords=[],
                                        )
                                    ),
                                )
                            )
                        if n_max >= 1:
                            pkind = _param_kind(t_meth, 0)
                            key_to_kind[key_s] = pkind
                            entries_by_kind[pkind].append(
                                (
                                    fid,
                                    ast.Expr(
                                        ast.Call(
                                            func=ast.Attribute(
                                                ast.Name(ow_self, ast.Load()),
                                                v_node.attr,
                                                ast.Load(),
                                            ),
                                            args=[ast.Name("_arg", ast.Load())],
                                            keywords=[],
                                        )
                                    ),
                                )
                            )
                        if n_req > 1:
                            ok_dict = False
                            break
                    elif (
                        isinstance(v_node, ast.Lambda)
                        and not v_node.args.args
                        and not v_node.args.posonlyargs
                        and not v_node.args.kwonlyargs
                        and v_node.args.vararg is None
                        and v_node.args.kwarg is None
                        and isinstance(v_node.body, ast.Call)
                        and not v_node.body.keywords
                        and isinstance(v_node.body.func, ast.Attribute)
                        and isinstance(v_node.body.func.value, ast.Name)
                        and v_node.body.func.value.id == ow_self
                        and v_node.body.func.attr in owner_methods
                        and all(isinstance(a, ast.Constant) for a in v_node.body.args)
                    ):
                        entries_0.append((fid, ast.Expr(copy.deepcopy(v_node.body))))
                    else:
                        ok_dict = False
                        break
                    key_to_id[key_s] = fid
                    new_vals.append(ast.Constant(fid))
                if not ok_dict:
                    continue

                owner_disp_seq += 1
                suf = "" if owner_disp_seq == 1 else f"_{owner_disp_seq}"
                d0_name = f"_dispatch_ribbon_0{suf}"
                d_kind_names: dict[str, str] = {}
                for pk, ent in entries_by_kind.items():
                    if ent:
                        d_kind_names[pk] = f"_dispatch_ribbon_{pk}{suf}"

                # Rewrite `callbacks = {...}` -> `dict[str, int]` and add owner dispatcher(s).
                dict_node.values = new_vals
                ann_stmt = ast.AnnAssign(
                    target=ast.Name(dict_var, ast.Store()),
                    annotation=_int_dict_ann(),
                    value=dict_node,
                    simple=1,
                )
                ast.copy_location(ann_stmt, asg_stmt)
                ast.fix_missing_locations(ann_stmt)

                class _ReplAsg(ast.NodeTransformer):
                    def __init__(self, target: ast.Assign, repl: ast.stmt) -> None:
                        self._target = target
                        self._repl = repl

                    def visit_Assign(self, node: ast.Assign) -> ast.AST:
                        if node is self._target:
                            return self._repl
                        return node

                mem.body = [_ReplAsg(asg_stmt, ann_stmt).visit(s) for s in mem.body]
                owner_field = "_cb_owner"
                if entries_0:
                    owner_cls.body.append(_make_dispatcher(d0_name, ow_self, entries_0, None))
                    rib_fwd = ast.FunctionDef(
                        name="_dispatch_ribbon_cb",
                        args=ast.arguments(
                            posonlyargs=[],
                            args=[
                                ast.arg(arg=rib_self),
                                ast.arg(arg="cb_id", annotation=ast.Name("int", ast.Load())),
                            ],
                            vararg=None,
                            kwonlyargs=[],
                            kw_defaults=[],
                            kwarg=None,
                            defaults=[],
                        ),
                        body=[
                            ast.Expr(
                                ast.Call(
                                    func=ast.Attribute(
                                        ast.Attribute(
                                            ast.Name(rib_self, ast.Load()),
                                            owner_field,
                                            ast.Load(),
                                        ),
                                        d0_name,
                                        ast.Load(),
                                    ),
                                    args=[ast.Name("cb_id", ast.Load())],
                                    keywords=[],
                                )
                            )
                        ],
                        decorator_list=[],
                        returns=ast.Constant(None),
                    )
                    if not any(
                        isinstance(m, ast.FunctionDef) and m.name == "_dispatch_ribbon_cb"
                        for m in ribbon_cls.body
                    ):
                        ribbon_cls.body.append(rib_fwd)
                for pk, dnm in d_kind_names.items():
                    ann_nm = None if pk == "any" else pk
                    owner_cls.body.append(
                        _make_dispatcher(dnm, ow_self, entries_by_kind[pk], ann_nm or "Any")
                    )

                # Pass `_cb_owner=self` to `RibbonCls(...)`.
                param_arg.annotation = _int_dict_ann()
                init_fn.args.args.append(
                    ast.arg(arg=owner_field, annotation=ast.Name(owner_cls.name, ast.Load()))
                )
                call.keywords.append(
                    ast.keyword(arg=owner_field, value=ast.Name(ow_self, ast.Load()))
                )
                init_fn.body.insert(
                    0,
                    ast.Assign(
                        targets=[
                            ast.Attribute(
                                ast.Name(rib_self, ast.Load()), owner_field, ast.Store()
                            )
                        ],
                        value=ast.Name(owner_field, ast.Load()),
                    ),
                )
                # Ensure `self._cb_owner = _cb_owner` sits after `super().__init__` if present.
                if (
                    len(init_fn.body) > 1
                    and isinstance(init_fn.body[1], ast.Expr)
                    and isinstance(init_fn.body[1].value, ast.Call)
                    and isinstance(init_fn.body[1].value.func, ast.Attribute)
                    and init_fn.body[1].value.func.attr == "__init__"
                ):
                    init_fn.body[0], init_fn.body[1] = init_fn.body[1], init_fn.body[0]

                # Rewrite `self._btn(..., command=...)` parameter to `cb_id: int = 0`.
                ribbon_btn = next(
                    (
                        m
                        for m in ribbon_cls.body
                        if isinstance(m, ast.FunctionDef) and m.name == "_btn"
                    ),
                    None,
                )
                if ribbon_btn is not None:
                    b_args = ribbon_btn.args.args
                    b_def_off = len(b_args) - len(ribbon_btn.args.defaults)
                    for bi, ba in enumerate(b_args):
                        if ba.arg == "command":
                            ba.arg = "cb_id"
                            ba.annotation = ast.Name("int", ast.Load())
                            if bi >= b_def_off:
                                ribbon_btn.args.defaults[bi - b_def_off] = ast.Constant(0)
                            break
                    if not any(a.arg == "cb_arg" for a in b_args):
                        b_args.append(
                            ast.arg(arg="cb_arg", annotation=ast.Name("str", ast.Load()))
                        )
                        ribbon_btn.args.defaults.append(ast.Constant(""))
                    # Drop `if command is not None: kwargs["command"] = command` in `_btn`.
                    ribbon_btn.body = [
                        s
                        for s in ribbon_btn.body
                        if not (
                            isinstance(s, ast.If)
                            and isinstance(s.test, ast.Compare)
                            and isinstance(s.test.left, ast.Name)
                            and s.test.left.id == "command"
                        )
                    ]
                    if b_args and b_args[0].arg == rib_self:

                        class _FwdRibBtn(ast.NodeTransformer):
                            def __init__(self, self_name: str) -> None:
                                self._self_name = self_name

                            def visit_Call(self, cnode: ast.Call) -> ast.AST:
                                cnode = self.generic_visit(cnode)  # type: ignore[assignment]
                                if _is_widget_cb_ctor(cnode.func) and not any(
                                    k.arg == "cb_id" for k in cnode.keywords
                                ):
                                    cnode.keywords.append(
                                        ast.keyword(
                                            arg="cb_id", value=ast.Name("cb_id", ast.Load())
                                        )
                                    )
                                    cnode.keywords.append(
                                        ast.keyword(
                                            arg="cb_arg", value=ast.Name("cb_arg", ast.Load())
                                        )
                                    )
                                    if not any(k.arg == "cb_owner" for k in cnode.keywords):
                                        cnode.keywords.append(
                                            ast.keyword(
                                                arg="cb_owner",
                                                value=ast.Name(self._self_name, ast.Load()),
                                            )
                                        )
                                return cnode

                        _fwd_rib_btn = _FwdRibBtn(rib_self)
                        ribbon_btn.body = [_fwd_rib_btn.visit(s) for s in ribbon_btn.body]

                # Rewrite all `self.<cb_attr>.get("k"[, default])` calls inside `RibbonCls`.
                class _RibRw(ast.NodeTransformer):
                    def __init__(
                        self,
                        cattr: str,
                        self_id: str,
                        ofld: str,
                        d0: str,
                        dk_map: dict[str, str],
                        k_kind: dict[str, str],
                        k_ids: dict[str, int],
                        has_d0: bool,
                    ) -> None:
                        self._cattr = cattr
                        self._self_id = self_id
                        self._ofld = ofld
                        self._d0 = d0
                        self._dk_map = dk_map
                        self._k_kind = k_kind
                        self._k_ids = k_ids
                        self._has_d0 = has_d0

                    def visit_Call(self, node: ast.Call) -> ast.AST:
                        # 0. `partial(self.<cb_attr>.get("k"[, fb]) | ["k"][, arg])`
                        if _is_partial_call(node):
                            phit = _match_cb_dict_get(node.args[0], self._cattr, self._self_id)
                            if phit is None:
                                psub_k = _match_cb_dict_subscript(
                                    node.args[0], self._cattr, self._self_id
                                )
                                if psub_k is not None:
                                    phit = (psub_k, None)
                            if phit is not None:
                                pk_str, pfb = phit
                                if pfb is None or _is_noop_lambda(pfb):
                                    pfid_expr: ast.expr = ast.Call(
                                        func=ast.Attribute(
                                            ast.Attribute(
                                                ast.Name(self._self_id, ast.Load()),
                                                self._cattr,
                                                ast.Load(),
                                            ),
                                            "get",
                                            ast.Load(),
                                        ),
                                        args=[ast.Constant(pk_str), ast.Constant(0)],
                                        keywords=[],
                                    )
                                    if len(node.args) == 1:
                                        return ast.copy_location(
                                            ast.Lambda(
                                                args=ast.arguments(
                                                    posonlyargs=[],
                                                    args=[],
                                                    vararg=None,
                                                    kwonlyargs=[],
                                                    kw_defaults=[],
                                                    kwarg=None,
                                                    defaults=[],
                                                ),
                                                body=ast.Call(
                                                    func=ast.Attribute(
                                                        ast.Attribute(
                                                            ast.Name(self._self_id, ast.Load()),
                                                            self._ofld,
                                                            ast.Load(),
                                                        ),
                                                        self._d0,
                                                        ast.Load(),
                                                    ),
                                                    args=[pfid_expr],
                                                    keywords=[],
                                                ),
                                            ),
                                            node,
                                        )
                                    visited_parg = self.visit(node.args[1])
                                    assert isinstance(visited_parg, ast.expr)
                                    ppk = self._k_kind.get(pk_str, "any")
                                    pdnm = self._dk_map.get(ppk) or self._dk_map.get("any")
                                    if pdnm is not None:
                                        return ast.copy_location(
                                            ast.Lambda(
                                                args=ast.arguments(
                                                    posonlyargs=[],
                                                    args=[ast.arg(arg="_p_arg")],
                                                    vararg=None,
                                                    kwonlyargs=[],
                                                    kw_defaults=[],
                                                    kwarg=None,
                                                    defaults=[visited_parg],
                                                ),
                                                body=ast.Call(
                                                    func=ast.Attribute(
                                                        ast.Attribute(
                                                            ast.Name(self._self_id, ast.Load()),
                                                            self._ofld,
                                                            ast.Load(),
                                                        ),
                                                        pdnm,
                                                        ast.Load(),
                                                    ),
                                                    args=[
                                                        pfid_expr,
                                                        ast.Name("_p_arg", ast.Load()),
                                                    ],
                                                    keywords=[],
                                                ),
                                            ),
                                            node,
                                        )
                        # 1. `self.<cb_attr>.get("k"[, fb])(arg?)` or `self.<cb_attr>["k"](arg?)`
                        hit = _match_cb_dict_get(node.func, self._cattr, self._self_id)
                        if hit is None:
                            sub_k = _match_cb_dict_subscript(
                                node.func, self._cattr, self._self_id
                            )
                            if sub_k is not None:
                                hit = (sub_k, None)
                        if hit is not None and not node.keywords:
                            k_str, _fb = hit
                            if _fb is not None and not _is_noop_lambda(_fb):
                                return self.generic_visit(node)
                            fid_expr: ast.expr = ast.Call(
                                func=ast.Attribute(
                                    ast.Attribute(
                                        ast.Name(self._self_id, ast.Load()),
                                        self._cattr,
                                        ast.Load(),
                                    ),
                                    "get",
                                    ast.Load(),
                                ),
                                args=[ast.Constant(k_str), ast.Constant(0)],
                                keywords=[],
                            )
                            if not node.args:
                                return ast.copy_location(
                                    ast.Call(
                                        func=ast.Attribute(
                                            ast.Attribute(
                                                ast.Name(self._self_id, ast.Load()),
                                                self._ofld,
                                                ast.Load(),
                                            ),
                                            self._d0,
                                            ast.Load(),
                                        ),
                                        args=[fid_expr],
                                        keywords=[],
                                    ),
                                    node,
                                )
                            if len(node.args) == 1:
                                visited_arg = self.visit(node.args[0])
                                assert isinstance(visited_arg, ast.expr)
                                pk = self._k_kind.get(k_str, "any")
                                dnm = self._dk_map.get(pk) or self._dk_map.get("any")
                                if dnm is not None:
                                    return ast.copy_location(
                                        ast.Call(
                                            func=ast.Attribute(
                                                ast.Attribute(
                                                    ast.Name(self._self_id, ast.Load()),
                                                    self._ofld,
                                                    ast.Load(),
                                                ),
                                                dnm,
                                                ast.Load(),
                                            ),
                                            args=[fid_expr, visited_arg],
                                            keywords=[],
                                        ),
                                        node,
                                    )
                        node = self.generic_visit(node)  # type: ignore[assignment]
                        # 2. Bare `command=self.<cb_attr>.get("k"[, ...])` or `["k"]`.
                        if any(kw.arg == "command" for kw in node.keywords):
                            is_btn_call = isinstance(
                                node.func, ast.Attribute
                            ) and node.func.attr in ("_btn", "add_command")
                            is_widget_ctor = _is_widget_cb_ctor(node.func)
                            new_kws: list[ast.keyword] = []
                            for kw in node.keywords:
                                if kw.arg == "command" and (is_btn_call or is_widget_ctor):
                                    gh = _match_cb_dict_get(
                                        kw.value, self._cattr, self._self_id
                                    )
                                    if gh is None:
                                        sub_k2 = _match_cb_dict_subscript(
                                            kw.value, self._cattr, self._self_id
                                        )
                                        if sub_k2 is not None:
                                            gh = (sub_k2, None)
                                    if gh is not None:
                                        gk, gfb = gh
                                        eff_k = gk
                                        fid_v = self._k_ids.get(gk, 0)
                                        if fid_v == 0 and gfb is not None:
                                            gh2 = _match_cb_dict_get(
                                                gfb, self._cattr, self._self_id
                                            )
                                            if gh2 is not None:
                                                eff_k = gh2[0]
                                                fid_v = self._k_ids.get(eff_k, 0)
                                        if is_btn_call:
                                            is_rib_btn = (
                                                isinstance(node.func, ast.Attribute)
                                                and node.func.attr == "_btn"
                                                and self._has_d0
                                            )
                                            cid_v = -fid_v if is_rib_btn and fid_v > 0 else fid_v
                                            new_kws.append(
                                                ast.keyword(
                                                    arg="cb_id", value=ast.Constant(cid_v)
                                                )
                                            )
                                        elif self._has_d0:
                                            lam = ast.copy_location(
                                                ast.Lambda(
                                                    args=ast.arguments(
                                                        posonlyargs=[],
                                                        args=[],
                                                        vararg=None,
                                                        kwonlyargs=[],
                                                        kw_defaults=[],
                                                        kwarg=None,
                                                        defaults=[],
                                                    ),
                                                    body=ast.Call(
                                                        func=ast.Attribute(
                                                            ast.Attribute(
                                                                ast.Name(
                                                                    self._self_id, ast.Load()
                                                                ),
                                                                self._ofld,
                                                                ast.Load(),
                                                            ),
                                                            self._d0,
                                                            ast.Load(),
                                                        ),
                                                        args=[
                                                            ast.Call(
                                                                func=ast.Attribute(
                                                                    ast.Attribute(
                                                                        ast.Name(
                                                                            self._self_id,
                                                                            ast.Load(),
                                                                        ),
                                                                        self._cattr,
                                                                        ast.Load(),
                                                                    ),
                                                                    "get",
                                                                    ast.Load(),
                                                                ),
                                                                args=[
                                                                    ast.Constant(eff_k),
                                                                    ast.Constant(0),
                                                                ],
                                                                keywords=[],
                                                            )
                                                        ],
                                                        keywords=[],
                                                    ),
                                                ),
                                                kw.value,
                                            )
                                            new_kws.append(ast.keyword(arg="command", value=lam))
                                        else:
                                            new_kws.append(
                                                ast.keyword(arg="cb_id", value=ast.Constant(0))
                                            )
                                        continue
                                new_kws.append(kw)
                            node.keywords = new_kws
                        return node

                rib_rw = _RibRw(
                    cb_attr,
                    rib_self,
                    owner_field,
                    d0_name,
                    d_kind_names,
                    key_to_kind,
                    key_to_id,
                    bool(entries_0),
                )
                for rm in ribbon_cls.body:
                    if isinstance(rm, ast.FunctionDef) and rm is not init_fn:
                        rm.body = [rib_rw.visit(s) for s in rm.body]
                ast.fix_missing_locations(owner_cls)
                ast.fix_missing_locations(ribbon_cls)
                break
