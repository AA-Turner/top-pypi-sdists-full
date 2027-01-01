"""Opt-in `--compat` pre-import rewrite for `PyQt6` and `PySide6` signal/slot apps."""

from __future__ import annotations

import ast
import copy

_QT_SIGNALS = frozenset(
    {
        "clicked",
        "textChanged",
        "textEdited",
        "returnPressed",
        "toggled",
        "stateChanged",
        "valueChanged",
        "sliderPressed",
        "sliderReleased",
        "editingFinished",
        "currentIndexChanged",
        "currentTextChanged",
        "currentChanged",
        "currentRowChanged",
        "itemClicked",
        "cellClicked",
        "cellDoubleClicked",
        "triggered",
        "activated",
        "timeout",
        "customContextMenuRequested",
        "finished",
        "accepted",
        "rejected",
        "error",
        "started",
        "progress",
        "stopped",
        "playbackStateChanged",
        "mediaStatusChanged",
        "metaDataChanged",
        "errorOccurred",
        "positionChanged",
        "durationChanged",
        "hasVideoChanged",
        "frameChanged",
        "itemDoubleClicked",
    }
)
_QT_BASES = frozenset(
    {
        "QWidget",
        "QMainWindow",
        "QDialog",
        "QGraphicsView",
        "QFrame",
        "QLabel",
        "QObject",
        "QThread",
        "QRunnable",
        "QVideoWidget",
        "QSlider",
    }
)
_QT_EVENT_METHODS: dict[str, str] = {
    "paintEvent": "QEvent",
    "wheelEvent": "QEvent",
    "resizeEvent": "QEvent",
    "closeEvent": "QEvent",
    "showEvent": "QEvent",
    "hideEvent": "QEvent",
    "focusInEvent": "QEvent",
    "focusOutEvent": "QEvent",
    "enterEvent": "QEvent",
    "leaveEvent": "QEvent",
    "mousePressEvent": "QEvent",
    "mouseReleaseEvent": "QEvent",
    "mouseMoveEvent": "QEvent",
    "mouseDoubleClickEvent": "QEvent",
    "keyPressEvent": "QEvent",
    "keyReleaseEvent": "QEvent",
    "contextMenuEvent": "QEvent",
    "dragEnterEvent": "QDragEnterEvent",
    "dragMoveEvent": "QEvent",
    "dragLeaveEvent": "QEvent",
    "dropEvent": "QDropEvent",
}


def _unwrap_qt_import_guards(tree: ast.Module) -> None:
    """Unwrap `try: from PyQt6/PySide6... except ImportError: ...` guards."""
    new_body: list[ast.stmt] = []
    for st in tree.body:
        if (
            isinstance(st, ast.Try)
            and st.body
            and all(
                isinstance(b, ast.ImportFrom)
                and b.module is not None
                and (b.module.startswith("PyQt6") or b.module.startswith("PySide6"))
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


def _lower_dynamic_endian_struct_unpack(tree: ast.Module) -> None:
    """Lower `struct.unpack(endian + '<FMT>', buf)` and annotate untyped IFD dict readers."""

    def _u16(end_e: ast.expr, buf_e: ast.expr, off_n: int) -> ast.expr:
        return ast.IfExp(
            test=ast.Compare(copy.deepcopy(end_e), [ast.Eq()], [ast.Constant("<")]),
            body=ast.Call(
                ast.Attribute(ast.Name("struct", ast.Load()), "unpack_u16_le", ast.Load()),
                [copy.deepcopy(buf_e), ast.Constant(off_n)],
                [],
            ),
            orelse=ast.Call(
                ast.Attribute(ast.Name("struct", ast.Load()), "unpack_u16_be", ast.Load()),
                [copy.deepcopy(buf_e), ast.Constant(off_n)],
                [],
            ),
        )

    def _u32(end_e: ast.expr, buf_e: ast.expr, off_n: int) -> ast.expr:
        return ast.IfExp(
            test=ast.Compare(copy.deepcopy(end_e), [ast.Eq()], [ast.Constant("<")]),
            body=ast.Call(
                ast.Attribute(ast.Name("struct", ast.Load()), "unpack_u32_le", ast.Load()),
                [copy.deepcopy(buf_e), ast.Constant(off_n)],
                [],
            ),
            orelse=ast.Call(
                ast.Attribute(ast.Name("struct", ast.Load()), "unpack_u32_be", ast.Load()),
                [copy.deepcopy(buf_e), ast.Constant(off_n)],
                [],
            ),
        )

    class _StructEndRw(ast.NodeTransformer):
        def __init__(self) -> None:
            self.saw_hhi4s = False

        def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
            return node

        def visit_Call(self, node: ast.Call) -> ast.AST:
            self.generic_visit(node)
            if (
                isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "struct"
                and node.func.attr == "unpack"
                and len(node.args) == 2
                and isinstance(node.args[0], ast.BinOp)
                and isinstance(node.args[0].op, ast.Add)
                and isinstance(node.args[0].right, ast.Constant)
                and isinstance(node.args[0].right.value, str)
            ):
                end_e = node.args[0].left
                fmt = node.args[0].right.value
                buf_e = node.args[1]
                if fmt == "HHI4s":
                    self.saw_hhi4s = True
                    tup = ast.Tuple(
                        elts=[
                            _u16(end_e, buf_e, 0),
                            _u16(end_e, buf_e, 2),
                            _u32(end_e, buf_e, 4),
                            ast.Subscript(
                                value=copy.deepcopy(buf_e),
                                slice=ast.Slice(lower=ast.Constant(8), upper=ast.Constant(12)),
                                ctx=ast.Load(),
                            ),
                        ],
                        ctx=ast.Load(),
                    )
                    return ast.copy_location(tup, node)
                if fmt in ("H", "I", "II"):
                    rep = ast.IfExp(
                        test=ast.Compare(copy.deepcopy(end_e), [ast.Eq()], [ast.Constant("<")]),
                        body=ast.Call(
                            ast.Attribute(ast.Name("struct", ast.Load()), "unpack", ast.Load()),
                            [ast.Constant("<" + fmt), copy.deepcopy(buf_e)],
                            [],
                        ),
                        orelse=ast.Call(
                            ast.Attribute(ast.Name("struct", ast.Load()), "unpack", ast.Load()),
                            [ast.Constant(">" + fmt), copy.deepcopy(buf_e)],
                            [],
                        ),
                    )
                    return ast.copy_location(rep, node)
            return node

    def _walk_fn(fn: ast.FunctionDef) -> None:
        rw = _StructEndRw()
        fn.body = [rw.visit(b) for b in fn.body]
        if rw.saw_hhi4s and fn.returns is None:
            any_dict = ast.Subscript(
                ast.Name("dict", ast.Load()),
                ast.Tuple([ast.Name("int", ast.Load()), ast.Name("Any", ast.Load())]),
                ast.Load(),
            )
            fn.returns = any_dict
            for idx, b in enumerate(fn.body):
                if (
                    isinstance(b, ast.Assign)
                    and len(b.targets) == 1
                    and isinstance(b.targets[0], ast.Name)
                    and isinstance(b.value, ast.Dict)
                    and not b.value.keys
                ):
                    fn.body[idx] = ast.copy_location(
                        ast.AnnAssign(
                            target=ast.Name(b.targets[0].id, ast.Store()),
                            annotation=copy.deepcopy(any_dict),
                            value=b.value,
                            simple=1,
                        ),
                        b,
                    )
                    break
            # Ensure `from typing import Any` exists when annotating dict[int, Any].
            has_any = any(
                isinstance(st, ast.ImportFrom)
                and st.module == "typing"
                and any((a.asname or a.name) == "Any" for a in st.names)
                for st in tree.body
            )
            if not has_any:
                tree.body.insert(
                    0,
                    ast.ImportFrom(
                        module="typing",
                        names=[ast.alias(name="Any", asname=None)],
                        level=0,
                    ),
                )
        for nd in ast.walk(fn):
            if isinstance(nd, ast.FunctionDef) and nd is not fn:
                _walk_fn(nd)

    for st in tree.body:
        if isinstance(st, ast.FunctionDef):
            _walk_fn(st)
    ast.fix_missing_locations(tree)


def _uses_qt6(tree: ast.Module) -> bool:
    for st in ast.walk(tree):
        if isinstance(st, ast.ImportFrom) and st.module is not None and (
            st.module.startswith("PyQt6") or st.module.startswith("PySide6")
        ):
            return True
    return False


def _qt_binding_pkg(tree: ast.Module) -> str:
    for st in ast.walk(tree):
        if isinstance(st, ast.ImportFrom) and st.module is not None:
            if st.module.startswith("PySide6"):
                return "PySide6"
            if st.module.startswith("PyQt6"):
                return "PyQt6"
    return "PyQt6"


def _ensure_qt_import(tree: ast.Module, submod: str, name: str) -> None:
    for st in tree.body:
        if isinstance(st, ast.ImportFrom) and st.module is not None:
            for a in st.names:
                if (a.asname or a.name) == name:
                    return
    pkg = _qt_binding_pkg(tree)
    target_mod = f"{pkg}.{submod}"
    for st in tree.body:
        if isinstance(st, ast.ImportFrom) and st.module == target_mod:
            st.names.append(ast.alias(name=name))
            return
    imp = ast.ImportFrom(module=target_mod, names=[ast.alias(name=name)], level=0)
    ins = 0
    while ins < len(tree.body) and isinstance(tree.body[ins], (ast.Import, ast.ImportFrom)):
        ins += 1
    tree.body.insert(ins, imp)


def _lower_custom_qt_signals(tree: ast.Module) -> set[str]:
    """Lower class-level `sig = Signal(...)` / `pyqtSignal(...)` into `__init__` fields."""
    custom_sigs: set[str] = set()
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        new_body: list[ast.stmt] = []
        sig_inits: list[tuple[str, str]] = []
        for mem in cls.body:
            if (
                isinstance(mem, ast.Assign)
                and len(mem.targets) == 1
                and isinstance(mem.targets[0], ast.Name)
                and isinstance(mem.value, ast.Call)
                and isinstance(mem.value.func, ast.Name)
                and mem.value.func.id in ("Signal", "pyqtSignal")
            ):
                sname = mem.targets[0].id
                ctor = mem.value.func.id
                custom_sigs.add(sname)
                sig_inits.append((sname, ctor))
                ann = ast.AnnAssign(
                    target=ast.Name(id=sname, ctx=ast.Store()),
                    annotation=ast.Name(id=ctor, ctx=ast.Load()),
                    value=None,
                    simple=1,
                )
                ast.copy_location(ann, mem)
                new_body.append(ann)
                continue
            new_body.append(mem)
        if not sig_inits:
            continue
        cls.body = new_body
        init_fn = next(
            (m for m in cls.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
            None,
        )
        init_stmts: list[ast.stmt] = [
            ast.Assign(
                targets=[
                    ast.Attribute(
                        value=ast.Name(id="self", ctx=ast.Load()),
                        attr=sn,
                        ctx=ast.Store(),
                    )
                ],
                value=ast.Call(
                    func=ast.Name(id=ct, ctx=ast.Load()),
                    args=[],
                    keywords=[],
                ),
            )
            for sn, ct in sig_inits
        ]
        if init_fn is not None:
            ins_at = 0
            if (
                init_fn.body
                and isinstance(init_fn.body[0], ast.Expr)
                and isinstance(init_fn.body[0].value, ast.Call)
                and isinstance(init_fn.body[0].value.func, ast.Attribute)
                and init_fn.body[0].value.func.attr == "__init__"
            ):
                ins_at = 1
            init_fn.body[ins_at:ins_at] = init_stmts
        else:
            synth_body: list[ast.stmt] = list(init_stmts)
            if cls.bases:
                synth_body.insert(
                    0,
                    ast.Expr(
                        ast.Call(
                            ast.Attribute(
                                ast.Call(ast.Name(id="super", ctx=ast.Load()), [], []),
                                "__init__",
                                ast.Load(),
                            ),
                            [],
                            [],
                        )
                    ),
                )
            cls.body.append(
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
                    body=synth_body,
                    decorator_list=[],
                    returns=ast.Constant(value=None),
                )
            )
    return custom_sigs


def _annotate_qt_event_methods(tree: ast.Module) -> None:
    """Annotate untyped `event` parameter on standard Qt event handler overrides."""
    imported_names: set[str] = set()
    for st in tree.body:
        if isinstance(st, ast.ImportFrom):
            for a in st.names:
                imported_names.add(a.asname or a.name)
    need_qevent = False
    need_qdrag = False
    need_qdrop = False
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        if not any(isinstance(b, ast.Name) and b.id in _QT_BASES for b in cls.bases):
            continue
        is_gview = any(isinstance(b, ast.Name) and b.id == "QGraphicsView" for b in cls.bases)
        for mem in cls.body:
            if (
                isinstance(mem, ast.FunctionDef)
                and mem.name == "__init__"
                and mem.args.defaults
            ):
                na = len(mem.args.args)
                nd = len(mem.args.defaults)
                parent_param: str | None = None
                for di in range(nd):
                    a_arg = mem.args.args[na - nd + di]
                    d_val = mem.args.defaults[di]
                    if a_arg.annotation is not None:
                        continue
                    if (
                        isinstance(d_val, ast.Attribute)
                        and isinstance(d_val.value, ast.Name)
                        and d_val.value.id == "Qt"
                    ):
                        a_arg.annotation = ast.Name(id="int", ctx=ast.Load())
                        qt_dflt_map = {
                            "Horizontal": 1,
                            "Vertical": 2,
                            "AlignCenter": 132,
                            "AlignLeft": 1,
                            "AlignRight": 2,
                            "AlignTop": 32,
                            "AlignBottom": 64,
                            "NoFocus": 0,
                        }
                        if d_val.attr in qt_dflt_map:
                            mem.args.defaults[di] = ast.copy_location(
                                ast.Constant(qt_dflt_map[d_val.attr]), d_val
                            )
                    elif (
                        a_arg.arg == "parent"
                        and isinstance(d_val, ast.Constant)
                        and d_val.value is None
                    ):
                        parent_param = a_arg.arg
                        a_arg.annotation = ast.BinOp(
                            left=ast.Name(id="QWidget", ctx=ast.Load()),
                            op=ast.BitOr(),
                            right=ast.Constant(None),
                        )
                if is_gview and parent_param is not None:
                    for nd_s in ast.walk(mem):
                        if (
                            isinstance(nd_s, ast.Call)
                            and isinstance(nd_s.func, ast.Attribute)
                            and nd_s.func.attr == "__init__"
                            and isinstance(nd_s.func.value, ast.Call)
                            and isinstance(nd_s.func.value.func, ast.Name)
                            and nd_s.func.value.func.id == "super"
                            and len(nd_s.args) == 1
                            and not nd_s.keywords
                            and isinstance(nd_s.args[0], ast.Name)
                            and nd_s.args[0].id == parent_param
                        ):
                            nd_s.args = [ast.Constant(None), nd_s.args[0]]
            if (
                isinstance(mem, ast.FunctionDef)
                and mem.name == "eventFilter"
                and len(mem.args.args) == 3
            ):
                if mem.args.args[1].annotation is None:
                    mem.args.args[1].annotation = ast.Name(id="QObject", ctx=ast.Load())
                    _ensure_qt_import(tree, "QtCore", "QObject")
                if mem.args.args[2].annotation is None:
                    mem.args.args[2].annotation = ast.Name(id="QEvent", ctx=ast.Load())
                    need_qevent = True
                if mem.returns is None:
                    mem.returns = ast.Name(id="bool", ctx=ast.Load())
                continue
            if (
                isinstance(mem, ast.FunctionDef)
                and mem.name in _QT_EVENT_METHODS
                and len(mem.args.args) == 2
                and mem.args.args[1].annotation is None
            ):
                want = _QT_EVENT_METHODS[mem.name]
                if want == "QDragEnterEvent" and want in imported_names:
                    ann_nm = want
                    need_qdrag = True
                elif want == "QDropEvent" and want in imported_names:
                    ann_nm = want
                    need_qdrop = True
                else:
                    ann_nm = "QEvent"
                    need_qevent = True
                mem.args.args[1].annotation = ast.Name(id=ann_nm, ctx=ast.Load())
    if need_qevent:
        _ensure_qt_import(tree, "QtCore", "QEvent")
    if need_qdrag:
        _ensure_qt_import(tree, "QtGui", "QDragEnterEvent")
    if need_qdrop:
        _ensure_qt_import(tree, "QtGui", "QDropEvent")


def _inline_qt_connect_helpers(tree: ast.Module) -> None:
    """Inline small helper methods that connect a `callback` parameter to a Qt signal."""
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        if not any(isinstance(b, ast.Name) and b.id in _QT_BASES for b in cls.bases):
            continue
        helpers: dict[str, tuple[ast.FunctionDef, int, str]] = {}
        for mem in cls.body:
            if not isinstance(mem, ast.FunctionDef) or len(mem.args.args) < 2:
                continue
            if len(mem.body) > 6 or mem.args.defaults or mem.args.kwonlyargs:
                continue
            # Identify a trailing param passed only to `.<sig>.connect(param)`.
            cb_p = mem.args.args[-1].arg
            if mem.args.args[-1].annotation is not None:
                continue
            has_conn = False
            only_conn = True
            for nd in ast.walk(mem):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Attribute)
                    and nd.func.attr == "connect"
                    and len(nd.args) == 1
                    and isinstance(nd.args[0], ast.Name)
                    and nd.args[0].id == cb_p
                ):
                    has_conn = True
                elif (
                    isinstance(nd, ast.Name)
                    and isinstance(nd.ctx, ast.Load)
                    and nd.id == cb_p
                    and not (
                        any(
                            isinstance(p_nd, ast.Call)
                            and p_nd.args
                            and p_nd.args[0] is nd
                            for p_nd in ast.walk(mem)
                        )
                    )
                ):
                    only_conn = False
                    break
            if not (has_conn and only_conn):
                continue
            if (
                len(mem.body) == 3
                and isinstance(mem.body[2], ast.Return)
                and mem.body[2].value is not None
            ):
                helpers[mem.name] = (mem, len(mem.args.args) - 1, "expr")
            elif not any(isinstance(s, ast.Return) for s in mem.body):
                helpers[mem.name] = (mem, len(mem.args.args) - 1, "stmt")
        if not helpers:
            continue

        used_helpers: set[str] = set()
        seq = [0]

        def _subst_params(node: ast.AST, pmap: dict[str, ast.expr]) -> ast.AST:
            class _PRw(ast.NodeTransformer):
                def visit_Name(self, n: ast.Name) -> ast.AST:
                    if isinstance(n.ctx, ast.Load) and n.id in pmap:
                        return ast.copy_location(copy.deepcopy(pmap[n.id]), n)
                    return n

            res: ast.AST = _PRw().visit(node)
            return res

        def _rename_locals(stmts: list[ast.stmt], locals_set: set[str], pfx: str) -> list[ast.stmt]:
            class _LRw(ast.NodeTransformer):
                def visit_Name(self, n: ast.Name) -> ast.AST:
                    if n.id in locals_set:
                        return ast.copy_location(ast.Name(id=f"{pfx}_{n.id}", ctx=n.ctx), n)
                    return n

            rw = _LRw()
            return [rw.visit(copy.deepcopy(s)) for s in stmts]

        def _rw_block(
            stmts: list[ast.stmt],
            hmap: dict[str, tuple[ast.FunctionDef, int, str]] = helpers,
            used: set[str] = used_helpers,
            ctr: list[int] = seq,
        ) -> list[ast.stmt]:
            out: list[ast.stmt] = []
            for s in stmts:
                if (
                    isinstance(s, ast.Expr)
                    and isinstance(s.value, ast.Call)
                    and isinstance(s.value.func, ast.Attribute)
                    and isinstance(s.value.func.value, ast.Name)
                    and s.value.func.value.id == "self"
                    and s.value.func.attr in hmap
                    and not s.value.keywords
                ):
                    hfn, arity, kind = hmap[s.value.func.attr]
                    if kind == "stmt" and len(s.value.args) == arity:
                        used.add(hfn.name)
                        ctr[0] += 1
                        pfx = f"_qth{ctr[0]}"
                        pmap = {
                            hfn.args.args[i + 1].arg: s.value.args[i]
                            for i in range(arity)
                        }
                        loc_names = {
                            nd.targets[0].id
                            for nd in hfn.body
                            if isinstance(nd, ast.Assign)
                            and len(nd.targets) == 1
                            and isinstance(nd.targets[0], ast.Name)
                        }
                        cloned = _rename_locals(hfn.body, loc_names, pfx)
                        for cs in cloned:
                            _subst_params(cs, pmap)
                            ast.copy_location(cs, s)
                            out.append(cs)
                        continue
                # Rewrite nested expression calls to `expr` helpers (e.g. `self._make_button(...)`).
                pre_stmts: list[ast.stmt] = []

                class _ExprHelpRw(ast.NodeTransformer):
                    def __init__(self, out_pre: list[ast.stmt]) -> None:
                        self._out_pre = out_pre

                    def visit_Call(self, node: ast.Call) -> ast.AST:
                        self.generic_visit(node)
                        if (
                            isinstance(node.func, ast.Attribute)
                            and isinstance(node.func.value, ast.Name)
                            and node.func.value.id == "self"
                            and node.func.attr in hmap
                            and not node.keywords
                        ):
                            hfn, arity, kind = hmap[node.func.attr]
                            if kind == "expr" and len(node.args) == arity:
                                used.add(hfn.name)
                                ctr[0] += 1
                                pfx = f"_qth{ctr[0]}"
                                pmap = {
                                    hfn.args.args[i + 1].arg: node.args[i]
                                    for i in range(arity)
                                }
                                loc_names = {
                                    nd.targets[0].id
                                    for nd in hfn.body
                                    if isinstance(nd, ast.Assign)
                                    and len(nd.targets) == 1
                                    and isinstance(nd.targets[0], ast.Name)
                                }
                                cloned = _rename_locals(hfn.body[:-1], loc_names, pfx)
                                for cs in cloned:
                                    _subst_params(cs, pmap)
                                    self._out_pre.append(cs)
                                ret_st = hfn.body[-1]
                                assert isinstance(ret_st, ast.Return) and ret_st.value is not None
                                expr_stmt = ast.Expr(value=ret_st.value)
                                ret_e = _rename_locals([expr_stmt], loc_names, pfx)[0]
                                assert isinstance(ret_e, ast.Expr)
                                _subst_params(ret_e, pmap)
                                return ast.copy_location(ret_e.value, node)
                        return node

                s_rw = _ExprHelpRw(pre_stmts).visit(s)
                if isinstance(s_rw, (ast.If, ast.For, ast.While)):
                    s_rw.body = _rw_block(s_rw.body)
                    s_rw.orelse = _rw_block(s_rw.orelse)
                elif isinstance(s_rw, ast.With):
                    s_rw.body = _rw_block(s_rw.body)
                elif isinstance(s_rw, ast.Try):
                    s_rw.body = _rw_block(s_rw.body)
                    for h in s_rw.handlers:
                        h.body = _rw_block(h.body)
                    s_rw.orelse = _rw_block(s_rw.orelse)
                    s_rw.finalbody = _rw_block(s_rw.finalbody)
                out.extend(pre_stmts)
                out.append(s_rw)
            return out

        for m in cls.body:
            if isinstance(m, ast.FunctionDef) and m.name not in helpers:
                m.body = _rw_block(m.body)
        if used_helpers:
            cls.body = [
                m
                for m in cls.body
                if not (isinstance(m, ast.FunctionDef) and m.name in used_helpers)
            ]


def _inline_apply_transform_methods(tree: ast.Module) -> None:
    """Inline `def m(self, fn): if self.x is None: return; self.h(); self.x = fn(self.x)`."""
    targets: dict[str, tuple[ast.ClassDef, ast.FunctionDef, str, str]] = {}
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        for mem in cls.body:
            if (
                not isinstance(mem, ast.FunctionDef)
                or len(mem.args.args) != 2
                or mem.args.args[1].annotation is not None
                or len(mem.body) != 3
            ):
                continue
            fn_p = mem.args.args[1].arg
            s0, s1, s2 = mem.body
            if not (
                isinstance(s0, ast.If)
                and not s0.orelse
                and len(s0.body) == 1
                and isinstance(s0.body[0], ast.Return)
                and s0.body[0].value is None
                and isinstance(s0.test, ast.Compare)
                and len(s0.test.ops) == 1
                and isinstance(s0.test.ops[0], ast.Is)
                and isinstance(s0.test.comparators[0], ast.Constant)
                and s0.test.comparators[0].value is None
                and isinstance(s0.test.left, ast.Attribute)
                and isinstance(s0.test.left.value, ast.Name)
                and s0.test.left.value.id == "self"
            ):
                continue
            fld = s0.test.left.attr
            if not (
                isinstance(s1, ast.Expr)
                and isinstance(s1.value, ast.Call)
                and not s1.value.args
                and not s1.value.keywords
                and isinstance(s1.value.func, ast.Attribute)
                and isinstance(s1.value.func.value, ast.Name)
                and s1.value.func.value.id == "self"
            ):
                continue
            hook = s1.value.func.attr
            if not (
                isinstance(s2, ast.Assign)
                and len(s2.targets) == 1
                and isinstance(s2.targets[0], ast.Attribute)
                and isinstance(s2.targets[0].value, ast.Name)
                and s2.targets[0].value.id == "self"
                and s2.targets[0].attr == fld
                and isinstance(s2.value, ast.Call)
                and len(s2.value.args) == 1
                and not s2.value.keywords
                and isinstance(s2.value.func, ast.Name)
                and s2.value.func.id == fn_p
                and isinstance(s2.value.args[0], ast.Attribute)
                and isinstance(s2.value.args[0].value, ast.Name)
                and s2.value.args[0].value.id == "self"
                and s2.value.args[0].attr == fld
            ):
                continue
            targets[mem.name] = (cls, mem, fld, hook)
    if not targets:
        return

    rewritten: set[str] = set()

    def _rw_body(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        for s in stmts:
            if (
                isinstance(s, ast.Expr)
                and isinstance(s.value, ast.Call)
                and len(s.value.args) == 1
                and not s.value.keywords
                and isinstance(s.value.func, ast.Attribute)
                and s.value.func.attr in targets
            ):
                m_nm = s.value.func.attr
                _cdef, _mdef, fld, hook = targets[m_nm]
                rewritten.add(m_nm)
                recv = s.value.func.value
                arg0 = s.value.args[0]
                fld_expr = ast.Attribute(value=copy.deepcopy(recv), attr=fld, ctx=ast.Load())
                if isinstance(arg0, ast.Lambda) and len(arg0.args.args) == 1:
                    p_nm = arg0.args.args[0].arg

                    class _SubImg(ast.NodeTransformer):
                        def __init__(self, old_n: str, repl: ast.expr) -> None:
                            self._old = old_n
                            self._repl = repl

                        def visit_Name(self, n: ast.Name) -> ast.AST:
                            if isinstance(n.ctx, ast.Load) and n.id == self._old:
                                return ast.copy_location(copy.deepcopy(self._repl), n)
                            return n

                    call_res = _SubImg(p_nm, fld_expr).visit(copy.deepcopy(arg0.body))
                    assert isinstance(call_res, ast.expr)
                else:
                    call_res = ast.Call(
                        func=copy.deepcopy(arg0),
                        args=[copy.deepcopy(fld_expr)],
                        keywords=[],
                    )
                guard = ast.If(
                    test=ast.Compare(
                        left=copy.deepcopy(fld_expr),
                        ops=[ast.IsNot()],
                        comparators=[ast.Constant(value=None)],
                    ),
                    body=[
                        ast.Expr(
                            value=ast.Call(
                                func=ast.Attribute(
                                    value=copy.deepcopy(recv), attr=hook, ctx=ast.Load()
                                ),
                                args=[],
                                keywords=[],
                            )
                        ),
                        ast.Assign(
                            targets=[
                                ast.Attribute(
                                    value=copy.deepcopy(recv), attr=fld, ctx=ast.Store()
                                )
                            ],
                            value=call_res,
                        ),
                    ],
                    orelse=[],
                )
                ast.copy_location(guard, s)
                out.append(guard)
                continue
            if isinstance(s, (ast.If, ast.For, ast.While)):
                s.body = _rw_body(s.body)
                s.orelse = _rw_body(s.orelse)
            elif isinstance(s, ast.With):
                s.body = _rw_body(s.body)
            elif isinstance(s, ast.Try):
                s.body = _rw_body(s.body)
                for h in s.handlers:
                    h.body = _rw_body(h.body)
                s.orelse = _rw_body(s.orelse)
                s.finalbody = _rw_body(s.finalbody)
            elif isinstance(s, (ast.FunctionDef, ast.ClassDef)):
                s.body = _rw_body(s.body)
            out.append(s)
        return out

    tree.body = _rw_body(tree.body)
    for m_nm in rewritten:
        cdef, mdef, _fld, _hook = targets[m_nm]
        still = any(isinstance(nd, ast.Attribute) and nd.attr == m_nm for nd in ast.walk(tree))
        if not still:
            cdef.body = [m for m in cdef.body if m is not mdef]


_QT_SCOPED_ENUMS: frozenset[tuple[str, str]] = frozenset(
    {
        ("Qt", "AlignmentFlag"),
        ("Qt", "Orientation"),
        ("Qt", "GlobalColor"),
        ("Qt", "AspectRatioMode"),
        ("Qt", "Key"),
        ("Qt", "CursorShape"),
        ("Qt", "MouseButton"),
        ("Qt", "PenStyle"),
        ("Qt", "WindowModality"),
        ("Qt", "FocusPolicy"),
        ("Qt", "TransformationMode"),
        ("QPainter", "RenderHint"),
        ("QGraphicsView", "DragMode"),
        ("QGraphicsView", "ViewportAnchor"),
        ("QFrame", "Shape"),
        ("QFrame", "Shadow"),
        ("QDialog", "DialogCode"),
        ("QDialogButtonBox", "StandardButton"),
        ("QKeySequence", "StandardKey"),
        ("QImage", "Format"),
        ("QSizePolicy", "Policy"),
        ("QMediaPlayer", "PlaybackState"),
        ("QMediaPlayer", "MediaStatus"),
        ("QMediaMetaData", "Key"),
        ("QFont", "Weight"),
        ("QSystemTrayIcon", "ActivationReason"),
        ("QSystemTrayIcon", "MessageIcon"),
        ("Qt", "KeyboardModifier"),
        ("Qt", "WindowType"),
        ("Qt", "ScrollBarPolicy"),
        ("Qt", "ContextMenuPolicy"),
        ("Qt", "PenCapStyle"),
        ("Qt", "PenJoinStyle"),
        ("Qt", "BrushStyle"),
        ("Qt", "ItemDataRole"),
        ("Qt", "SortOrder"),
        ("Qt", "TextElideMode"),
        ("Qt", "TextFlag"),
        ("QTextCursor", "MoveOperation"),
        ("QEvent", "Type"),
        ("QAbstractItemView", "ScrollMode"),
        ("QAbstractItemView", "SelectionMode"),
        ("QAbstractItemView", "SelectionBehavior"),
        ("QAbstractItemView", "EditTrigger"),
        ("QHeaderView", "ResizeMode"),
        ("QLineEdit", "EchoMode"),
        ("QFormLayout", "FieldGrowthPolicy"),
        ("QListWidget", "Flow"),
        ("QListWidget", "Movement"),
        ("QListWidget", "ResizeMode"),
        ("QListWidget", "ViewMode"),
        ("QMediaPlayer", "Error"),
        ("QMessageBox", "StandardButton"),
    }
)


_QSIZEPOLICY_CONSTS: dict[str, int] = {
    "Fixed": 0,
    "Minimum": 1,
    "MinimumExpanding": 3,
    "Maximum": 4,
    "Preferred": 5,
    "Expanding": 7,
    "Ignored": 13,
}


def _flatten_qt_scoped_enums(tree: ast.Module) -> None:
    """Flatten PyQt6/PySide6 scoped enum accesses `Cls.EnumGrp.Member` to `Cls.Member`."""

    class _EnumRw(ast.NodeTransformer):
        def visit_Attribute(self, node: ast.Attribute) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if (
                isinstance(node.value, ast.Attribute)
                and isinstance(node.value.value, ast.Name)
                and (node.value.value.id, node.value.attr) in _QT_SCOPED_ENUMS
            ):
                return ast.copy_location(
                    ast.Attribute(
                        value=ast.Name(id=node.value.value.id, ctx=ast.Load()),
                        attr=node.attr,
                        ctx=node.ctx,
                    ),
                    node,
                )
            if (
                isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Attribute)
                and node.value.func.attr in ("horizontalPolicy", "verticalPolicy")
                and node.attr in _QSIZEPOLICY_CONSTS
            ):
                return ast.copy_location(ast.Constant(value=_QSIZEPOLICY_CONSTS[node.attr]), node)
            return node

    _EnumRw().visit(tree)

    def _is_scoped_enum_ann(ann: ast.expr | None) -> bool:
        return (
            isinstance(ann, ast.Attribute)
            and isinstance(ann.value, ast.Name)
            and (ann.value.id, ann.attr) in _QT_SCOPED_ENUMS
        )

    for nd in ast.walk(tree):
        if isinstance(nd, ast.FunctionDef):
            for a in nd.args.args:
                if _is_scoped_enum_ann(a.annotation):
                    a.annotation = ast.Name("int", ast.Load())
            if _is_scoped_enum_ann(nd.returns):
                nd.returns = ast.Name("int", ast.Load())
        elif isinstance(nd, ast.AnnAssign) and _is_scoped_enum_ann(nd.annotation):
            nd.annotation = ast.Name("int", ast.Load())


def _lower_qt_overloads_and_pil(tree: ast.Module) -> None:
    """Normalize overloaded Qt6/PIL call shapes to the single-signature stdlib facades."""
    lut_seq = [0]

    def _rw_stmt_list(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        for s in stmts:
            # r, g, b = rgb.split() -> r, g, b, _ = rgb.split()
            if (
                isinstance(s, ast.Assign)
                and len(s.targets) == 1
                and isinstance(s.targets[0], ast.Tuple)
                and len(s.targets[0].elts) == 3
                and isinstance(s.value, ast.Call)
                and isinstance(s.value.func, ast.Attribute)
                and s.value.func.attr == "split"
                and not s.value.args
            ):
                s.targets[0].elts.append(ast.Name(id="_", ctx=ast.Store()))
            # band = band.point(lambda i: expr) -> LUT loop + band.point(lut)
            if (
                isinstance(s, ast.Assign)
                and len(s.targets) == 1
                and isinstance(s.value, ast.Call)
                and isinstance(s.value.func, ast.Attribute)
                and s.value.func.attr == "point"
                and len(s.value.args) == 1
                and isinstance(s.value.args[0], ast.Lambda)
                and len(s.value.args[0].args.args) == 1
            ):
                lam = s.value.args[0]
                pname = lam.args.args[0].arg
                lut_seq[0] += 1
                lut_nm = f"_pyfasm_lut_{lut_seq[0]}"
                iv_nm = f"_pyfasm_li_{lut_seq[0]}"

                class _RenP(ast.NodeTransformer):
                    def __init__(self, old_n: str, new_n: str) -> None:
                        self._old = old_n
                        self._new = new_n

                    def visit_Name(self, n: ast.Name) -> ast.AST:
                        if n.id == self._old and isinstance(n.ctx, ast.Load):
                            return ast.copy_location(ast.Name(self._new, ast.Load()), n)
                        return n

                lbody = _RenP(pname, iv_nm).visit(copy.deepcopy(lam.body))
                lut_init = ast.AnnAssign(
                    target=ast.Name(lut_nm, ast.Store()),
                    annotation=ast.Subscript(
                        value=ast.Name("list", ast.Load()),
                        slice=ast.Name("int", ast.Load()),
                        ctx=ast.Load(),
                    ),
                    value=ast.List(elts=[], ctx=ast.Load()),
                    simple=1,
                )
                lut_loop = ast.For(
                    target=ast.Name(iv_nm, ast.Store()),
                    iter=ast.Call(
                        func=ast.Name("range", ast.Load()),
                        args=[ast.Constant(256)],
                        keywords=[],
                    ),
                    body=[
                        ast.Expr(
                            value=ast.Call(
                                func=ast.Attribute(
                                    value=ast.Name(lut_nm, ast.Load()),
                                    attr="append",
                                    ctx=ast.Load(),
                                ),
                                args=[lbody],
                                keywords=[],
                            )
                        )
                    ],
                    orelse=[],
                )
                ast.copy_location(lut_init, s)
                ast.copy_location(lut_loop, s)
                s.value.args = [ast.Name(lut_nm, ast.Load())]
                out.append(lut_init)
                out.append(lut_loop)
            if isinstance(s, (ast.If, ast.For, ast.While)):
                s.body = _rw_stmt_list(s.body)
                s.orelse = _rw_stmt_list(s.orelse)
            elif isinstance(s, ast.With):
                s.body = _rw_stmt_list(s.body)
            elif isinstance(s, ast.Try):
                s.body = _rw_stmt_list(s.body)
                for h in s.handlers:
                    h.body = _rw_stmt_list(h.body)
                s.orelse = _rw_stmt_list(s.orelse)
                s.finalbody = _rw_stmt_list(s.finalbody)
            elif isinstance(s, (ast.FunctionDef, ast.ClassDef)):
                s.body = _rw_stmt_list(s.body)
            out.append(s)
        return out

    tree.body = _rw_stmt_list(tree.body)

    class _CallRw(ast.NodeTransformer):
        def __init__(self) -> None:
            self._painters: set[str] = set()
            self._gradients: set[str] = set()
            self._rgradients: set[str] = set()
            self._pixmaps: set[str] = set()
            self._pens: set[str] = set()
            self._rectfs: set[str] = set()
            self._settings: set[str] = set()
            self._qpoint_lists: set[str] = set()
            self._in_slider = False

        def visit_ClassDef(self, node: ast.ClassDef) -> ast.AST:
            prev_sl = self._in_slider
            self._in_slider = any(
                isinstance(b, ast.Name) and b.id == "QSlider" for b in node.bases
            )
            node = self.generic_visit(node)  # type: ignore[assignment]
            self._in_slider = prev_sl
            return node

        def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
            prev = (
                self._painters,
                self._gradients,
                self._rgradients,
                self._pixmaps,
                self._pens,
                self._rectfs,
                self._settings,
                self._qpoint_lists,
            )
            found_p: set[str] = set()
            found_g: set[str] = set()
            found_rg: set[str] = set()
            found_pm: set[str] = set()
            found_pen: set[str] = set()
            found_rf: set[str] = set()
            found_set: set[str] = set()
            found_qpl: set[str] = set()
            for a in node.args.args:
                if isinstance(a.annotation, ast.Name):
                    if a.annotation.id == "QPainter":
                        found_p.add(a.arg)
                    elif a.annotation.id == "QPixmap":
                        found_pm.add(a.arg)
                    elif a.annotation.id == "QLinearGradient":
                        found_g.add(a.arg)
                    elif a.annotation.id == "QRadialGradient":
                        found_rg.add(a.arg)
                    elif a.annotation.id == "QPen":
                        found_pen.add(a.arg)
                    elif a.annotation.id == "QRectF":
                        found_rf.add(a.arg)
                    elif a.annotation.id == "QSettings":
                        found_set.add(a.arg)
            for st in ast.walk(node):
                if (
                    isinstance(st, ast.Assign)
                    and len(st.targets) == 1
                    and isinstance(st.targets[0], ast.Name)
                    and isinstance(st.value, ast.Call)
                    and isinstance(st.value.func, ast.Name)
                ):
                    cid = st.value.func.id
                    if cid == "QPainter":
                        found_p.add(st.targets[0].id)
                    elif cid == "QLinearGradient":
                        found_g.add(st.targets[0].id)
                    elif cid == "QRadialGradient":
                        found_rg.add(st.targets[0].id)
                    elif cid == "QPixmap":
                        found_pm.add(st.targets[0].id)
                    elif cid == "QPen":
                        found_pen.add(st.targets[0].id)
                    elif cid == "QRectF":
                        found_rf.add(st.targets[0].id)
                    elif cid == "QSettings":
                        found_set.add(st.targets[0].id)
                elif (
                    isinstance(st, ast.Assign)
                    and len(st.targets) == 1
                    and isinstance(st.targets[0], ast.Name)
                    and isinstance(st.value, ast.List)
                    and st.value.elts
                    and all(
                        isinstance(el, ast.Call)
                        and isinstance(el.func, ast.Name)
                        and el.func.id == "QPoint"
                        for el in st.value.elts
                    )
                ):
                    found_qpl.add(st.targets[0].id)
            self._painters = found_p
            self._gradients = found_g
            self._rgradients = found_rg
            self._pixmaps = found_pm
            self._pens = found_pen
            self._rectfs = found_rf
            self._settings = found_set
            self._qpoint_lists = found_qpl
            node = self.generic_visit(node)  # type: ignore[assignment]
            (
                self._painters,
                self._gradients,
                self._rgradients,
                self._pixmaps,
                self._pens,
                self._rectfs,
                self._settings,
                self._qpoint_lists,
            ) = prev
            return node

        def visit_BoolOp(self, node: ast.BoolOp) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if (
                isinstance(node.op, ast.Or)
                and len(node.values) == 2
                and isinstance(node.values[0], ast.Call)
                and isinstance(node.values[0].func, ast.Attribute)
                and node.values[0].func.attr == "currentData"
                and isinstance(node.values[1], ast.Constant)
                and isinstance(node.values[1].value, int)
            ):
                node.values[1] = ast.Constant(str(node.values[1].value))
            return node

        def visit_Call(self, node: ast.Call) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if isinstance(node.func, ast.Name):
                if node.func.id == "QRadialGradient" and len(node.args) == 2:
                    node.func = ast.copy_location(
                        ast.Attribute(
                            ast.Name("QRadialGradient", ast.Load()),
                            "from_point",
                            ast.Load(),
                        ),
                        node.func,
                    )
                    return node
                if node.func.id == "QLinearGradient" and len(node.args) == 2:
                    node.func = ast.copy_location(
                        ast.Attribute(
                            ast.Name("QLinearGradient", ast.Load()),
                            "from_points",
                            ast.Load(),
                        ),
                        node.func,
                    )
                    return node
                if node.func.id == "QShortcut" and len(node.args) == 2:
                    seq_e = node.args[0]
                    if (
                        isinstance(seq_e, ast.Call)
                        and isinstance(seq_e.func, ast.Name)
                        and seq_e.func.id == "QKeySequence"
                        and len(seq_e.args) == 1
                    ):
                        raw_k = seq_e.args[0]
                        node.args = (
                            [raw_k]
                            if isinstance(raw_k, ast.Constant) and isinstance(raw_k.value, str)
                            else [ast.Call(ast.Name("str", ast.Load()), [raw_k], [])]
                        )
                    else:
                        node.args = [
                            ast.Call(ast.Attribute(seq_e, "toString", ast.Load()), [], [])
                        ]
                    return node
                if node.func.id == "QKeySequence" and len(node.args) == 1:
                    raw_ks = node.args[0]
                    if not (isinstance(raw_ks, ast.Constant) and isinstance(raw_ks.value, str)):
                        node.args = [ast.Call(ast.Name("str", ast.Load()), [raw_ks], [])]
                    return node
                if node.func.id == "QPolygon" and len(node.args) == 1 and (
                    (
                        isinstance(node.args[0], ast.Name)
                        and node.args[0].id in self._qpoint_lists
                    )
                    or (
                        isinstance(node.args[0], ast.List)
                        and bool(node.args[0].elts)
                        and all(
                            isinstance(el, ast.Call)
                            and isinstance(el.func, ast.Name)
                            and el.func.id == "QPoint"
                            for el in node.args[0].elts
                        )
                    )
                ):
                    node.func = ast.copy_location(
                        ast.Attribute(
                            ast.Name("QPolygon", ast.Load()),
                            "from_points",
                            ast.Load(),
                        ),
                        node.func,
                    )
                    return node
                if node.func.id == "QAction" and len(node.args) == 3:
                    node.func = ast.copy_location(
                        ast.Attribute(
                            ast.Name("QAction", ast.Load()),
                            "from_icon_text",
                            ast.Load(),
                        ),
                        node.func,
                    )
                    return node
                if node.func.id == "QListWidgetItem" and len(node.args) == 2:
                    node.func = ast.copy_location(
                        ast.Attribute(
                            ast.Name("QListWidgetItem", ast.Load()),
                            "from_icon_text",
                            ast.Load(),
                        ),
                        node.func,
                    )
                    return node
                if node.func.id == "QImage" and len(node.args) == 5:
                    node.func = ast.copy_location(
                        ast.Attribute(ast.Name("QImage", ast.Load()), "from_bytes", ast.Load()),
                        node.func,
                    )
                    return node
                if node.func.id == "QPixmap" and len(node.args) == 1:
                    node.func = ast.copy_location(
                        ast.Attribute(ast.Name("QPixmap", ast.Load()), "from_file", ast.Load()),
                        node.func,
                    )
                    return node
                if node.func.id == "QRectF" and len(node.args) == 2:
                    node.func = ast.copy_location(
                        ast.Attribute(ast.Name("QRectF", ast.Load()), "from_points", ast.Load()),
                        node.func,
                    )
                    return node
                if node.func.id == "QGraphicsRectItem" and len(node.args) == 1:
                    node.func = ast.copy_location(
                        ast.Attribute(
                            ast.Name("QGraphicsRectItem", ast.Load()),
                            "from_rect",
                            ast.Load(),
                        ),
                        node.func,
                    )
                    return node
                if node.func.id == "QColor" and len(node.args) == 1:
                    node.func = ast.copy_location(
                        ast.Attribute(ast.Name("QColor", ast.Load()), "from_hex", ast.Load()),
                        node.func,
                    )
                    return node
                if (
                    node.func.id == "QBrush"
                    and len(node.args) == 1
                    and isinstance(node.args[0], ast.Name)
                    and node.args[0].id in self._rgradients
                ):
                    node.func = ast.copy_location(
                        ast.Attribute(
                            ast.Name("QBrush", ast.Load()),
                            "from_radial_gradient",
                            ast.Load(),
                        ),
                        node.func,
                    )
                    return node
                if (
                    node.func.id == "QBrush"
                    and len(node.args) == 1
                    and isinstance(node.args[0], ast.Name)
                    and node.args[0].id in self._gradients
                ):
                    node.func = ast.copy_location(
                        ast.Attribute(ast.Name("QBrush", ast.Load()), "from_gradient", ast.Load()),
                        node.func,
                    )
                    return node
                if (
                    node.func.id == "QIcon"
                    and len(node.args) == 1
                    and (
                        (
                            isinstance(node.args[0], ast.Name)
                            and node.args[0].id in self._pixmaps
                        )
                        or (
                            isinstance(node.args[0], ast.Call)
                            and (
                                (
                                    isinstance(node.args[0].func, ast.Name)
                                    and node.args[0].func.id == "QPixmap"
                                )
                                or (
                                    isinstance(node.args[0].func, ast.Attribute)
                                    and isinstance(node.args[0].func.value, ast.Name)
                                    and node.args[0].func.value.id == "QPixmap"
                                )
                            )
                        )
                    )
                ):
                    node.func = ast.copy_location(
                        ast.Attribute(ast.Name("QIcon", ast.Load()), "from_pixmap", ast.Load()),
                        node.func,
                    )
                    return node
                if node.func.id == "QSystemTrayIcon" and len(node.args) == 2:
                    node.func = ast.copy_location(
                        ast.Attribute(
                            ast.Name("QSystemTrayIcon", ast.Load()),
                            "from_icon",
                            ast.Load(),
                        ),
                        node.func,
                    )
                    return node
                if (
                    node.func.id == "QMenu"
                    and len(node.args) == 1
                    and isinstance(node.args[0], ast.Name)
                    and node.args[0].id == "self"
                ):
                    node.args = [ast.Constant(""), node.args[0]]
                    return node
                if (
                    node.func.id == "QPainter"
                    and len(node.args) == 1
                    and isinstance(node.args[0], ast.Name)
                    and node.args[0].id == "self"
                ):
                    node.args = []
                    return node
            if isinstance(node.func, ast.Attribute):
                if (
                    self._in_slider
                    and node.func.attr == "orientation"
                    and not node.args
                    and not node.keywords
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "self"
                ):
                    return ast.copy_location(
                        ast.Attribute(node.func.value, "orientation", ast.Load()),
                        node,
                    )
                if node.func.attr == "setSceneRect" and len(node.args) == 1:
                    node.func.attr = "setSceneRectF"
                elif node.func.attr == "addTab" and len(node.args) == 3:
                    node.func.attr = "addTabIcon"
                elif node.func.attr == "setRect" and len(node.args) == 1:
                    node.func.attr = "setRectF"
                elif node.func.attr == "fillRect" and len(node.args) == 2:
                    arg1 = node.args[1]
                    is_brush = isinstance(arg1, ast.Call) and (
                        (isinstance(arg1.func, ast.Name) and arg1.func.id == "QBrush")
                        or (
                            isinstance(arg1.func, ast.Attribute)
                            and isinstance(arg1.func.value, ast.Name)
                            and arg1.func.value.id == "QBrush"
                        )
                    )
                    arg0 = node.args[0]
                    is_rect_fn = (
                        isinstance(arg0, ast.Call)
                        and isinstance(arg0.func, ast.Attribute)
                        and arg0.func.attr == "rect"
                    )
                    if is_brush:
                        node.func.attr = "fillRectRB" if is_rect_fn else "fillRectFB"
                    else:
                        node.func.attr = "fillRectRect"
                elif (
                    node.func.attr == "drawPixmap"
                    and len(node.args) == 2
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id in self._painters
                ):
                    node.func.attr = "drawPixmapRect"
                elif node.func.attr == "addRoundedRect" and len(node.args) == 3:
                    node.func.attr = "addRoundedRectF"
                elif (
                    node.func.attr == "drawPixmap"
                    and len(node.args) == 3
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id in self._painters
                    and isinstance(node.args[0], ast.Name)
                    and node.args[0].id in self._rectfs
                ):
                    node.func.attr = "drawPixmapFRect"
                elif (
                    node.func.attr == "setClipRect"
                    and len(node.args) == 1
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id in self._painters
                ):
                    node.func.attr = "setClipRectF"
                elif (
                    node.func.attr == "drawText"
                    and len(node.args) == 3
                    and (
                        (
                            isinstance(node.args[0], ast.Call)
                            and isinstance(node.args[0].func, ast.Attribute)
                            and node.args[0].func.attr == "rect"
                            and isinstance(node.args[0].func.value, ast.Name)
                            and node.args[0].func.value.id in self._pixmaps
                        )
                        or (
                            isinstance(node.args[0], ast.Call)
                            and isinstance(node.args[0].func, ast.Name)
                            and node.args[0].func.id == "QRectF"
                        )
                        or (
                            isinstance(node.args[0], ast.Name)
                            and node.args[0].id in self._rectfs
                        )
                    )
                ):
                    node.func.attr = "drawTextF"
                elif (
                    node.func.attr == "drawRoundedRect"
                    and len(node.args) == 3
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id in self._painters
                ):
                    node.func.attr = "drawRoundedRectF"
                elif (
                    node.func.attr == "drawRect"
                    and len(node.args) == 1
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id in self._painters
                ):
                    node.func.attr = "drawRectF"
                elif (
                    node.func.attr == "drawLine"
                    and len(node.args) == 2
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id in self._painters
                ):
                    node.func.attr = "drawLineP"
                elif (
                    node.func.attr == "drawArc"
                    and len(node.args) == 3
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id in self._painters
                ):
                    node.func.attr = "drawArcF"
                elif (
                    node.func.attr == "drawEllipse"
                    and len(node.args) == 3
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id in self._painters
                ):
                    node.func.attr = "drawEllipseP"
                elif (
                    node.func.attr == "drawEllipse"
                    and len(node.args) == 1
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id in self._painters
                ):
                    node.func.attr = "drawEllipseF"
                elif node.func.attr == "addEllipse" and len(node.args) == 3:
                    node.func.attr = "addEllipseP"
                elif (
                    node.func.attr == "fill"
                    and len(node.args) == 1
                    and isinstance(node.args[0], ast.Attribute)
                    and isinstance(node.args[0].value, ast.Name)
                    and node.args[0].value.id == "Qt"
                ):
                    node.func.attr = "fillStyle"
                elif (
                    node.func.attr == "addRow"
                    and len(node.args) == 2
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)
                ):
                    node.func.attr = "addRowText"
                elif (
                    node.func.attr == "setBrush"
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id in self._painters
                    and len(node.args) == 1
                    and isinstance(node.args[0], ast.Call)
                    and (
                        (
                            isinstance(node.args[0].func, ast.Name)
                            and node.args[0].func.id == "QBrush"
                        )
                        or (
                            isinstance(node.args[0].func, ast.Attribute)
                            and isinstance(node.args[0].func.value, ast.Name)
                            and node.args[0].func.value.id == "QBrush"
                        )
                    )
                ):
                    node.func.attr = "setBrushObj"
                elif (
                    node.func.attr == "setBrush"
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id in self._painters
                    and len(node.args) == 1
                    and isinstance(node.args[0], ast.Attribute)
                    and isinstance(node.args[0].value, ast.Name)
                    and node.args[0].value.id == "Qt"
                ):
                    node.func.attr = "setBrushStyle"
                elif (
                    node.func.attr == "setPen"
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id in self._painters
                    and len(node.args) == 1
                    and isinstance(node.args[0], ast.Attribute)
                    and isinstance(node.args[0].value, ast.Name)
                    and node.args[0].value.id == "Qt"
                ):
                    node.func.attr = "setPenStyle"
                elif (
                    node.func.attr == "setPen"
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id in self._painters
                    and len(node.args) == 1
                    and (
                        (
                            isinstance(node.args[0], ast.Call)
                            and isinstance(node.args[0].func, ast.Name)
                            and node.args[0].func.id == "QPen"
                        )
                        or (
                            isinstance(node.args[0], ast.Name)
                            and node.args[0].id in self._pens
                        )
                    )
                ):
                    node.func.attr = "setPenObj"
                elif (
                    node.func.attr == "value"
                    and (
                        (
                            isinstance(node.func.value, ast.Attribute)
                            and node.func.value.attr == "settings"
                        )
                        or (
                            isinstance(node.func.value, ast.Name)
                            and node.func.value.id in self._settings
                        )
                    )
                    and len(node.args) >= 1
                ):
                    t_kw = next((kw.value for kw in node.keywords if kw.arg == "type"), None)
                    node.keywords = [kw for kw in node.keywords if kw.arg != "type"]
                    if isinstance(t_kw, ast.Name) and t_kw.id == "bool":
                        node.func.attr = "value_bool"
                    elif isinstance(t_kw, ast.Name) and t_kw.id == "int":
                        node.func.attr = "value_int"
                    elif len(node.args) == 1 and t_kw is None:
                        node.func.attr = "value_bytes"
                elif (
                    node.func.attr == "setValue"
                    and (
                        (
                            isinstance(node.func.value, ast.Attribute)
                            and node.func.value.attr == "settings"
                        )
                        or (
                            isinstance(node.func.value, ast.Name)
                            and node.func.value.id in self._settings
                        )
                    )
                    and len(node.args) == 2
                ):
                    val_e = node.args[1]
                    if (
                        (isinstance(val_e, ast.Constant) and isinstance(val_e.value, bytes))
                        or (
                            isinstance(val_e, ast.Call)
                            and isinstance(val_e.func, ast.Attribute)
                            and val_e.func.attr == "saveGeometry"
                        )
                    ):
                        node.func.attr = "setValueBytes"
                    elif not (isinstance(val_e, ast.Constant) and isinstance(val_e.value, str)):
                        node.args[1] = ast.Call(ast.Name("str", ast.Load()), [val_e], [])
                elif (
                    node.func.attr == "singleShot"
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "QTimer"
                    and len(node.args) == 2
                ):
                    node.func.attr = "_noop_single_shot"
                    node.args = [node.args[0]]
                elif (
                    node.func.attr in ("quit", "clipboard")
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "QApplication"
                    and not node.args
                ):
                    node.func.value = ast.Call(
                        func=ast.Attribute(
                            ast.Name("QApplication", ast.Load()), "instance", ast.Load()
                        ),
                        args=[],
                        keywords=[],
                    )
                elif node.func.attr == "addItem" and len(node.args) == 2:
                    node.args = [
                        node.args[0],
                        ast.Call(ast.Name("str", ast.Load()), [node.args[1]], []),
                    ]
                elif (
                    node.func.attr == "setShortcut"
                    and len(node.args) == 1
                    and isinstance(node.args[0], ast.Attribute)
                    and isinstance(node.args[0].value, ast.Name)
                    and node.args[0].value.id == "Qt"
                    and node.args[0].attr.startswith("Key_")
                ):
                    node.args = [
                        ast.Call(
                            func=ast.Name("str", ast.Load()),
                            args=[node.args[0]],
                            keywords=[],
                        )
                    ]
            return node

    _CallRw().visit(tree)


def _inline_captured_lambda_helpers(tree: ast.Module) -> None:
    """Inline Qt helper methods whose `signal.connect(lambda v, k=param: ...)` captures a param."""
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        if not any(isinstance(b, ast.Name) and b.id in _QT_BASES for b in cls.bases):
            continue
        helpers: dict[str, tuple[ast.FunctionDef, set[int]]] = {}
        for mem in cls.body:
            if not isinstance(mem, ast.FunctionDef) or len(mem.args.args) < 2:
                continue
            if mem.args.defaults or mem.args.kwonlyargs:
                continue
            if any(isinstance(nd, ast.Return) for nd in ast.walk(mem)):
                continue
            p_index = {a.arg: i for i, a in enumerate(mem.args.args[1:])}
            cap_idxs: set[int] = set()
            for nd in ast.walk(mem):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Attribute)
                    and nd.func.attr == "connect"
                    and len(nd.args) == 1
                    and isinstance(nd.args[0], ast.Lambda)
                    and nd.args[0].args.defaults
                ):
                    for dflt in nd.args[0].args.defaults:
                        if isinstance(dflt, ast.Name) and dflt.id in p_index:
                            cap_idxs.add(p_index[dflt.id])
            if cap_idxs:
                helpers[mem.name] = (mem, cap_idxs)
        if not helpers:
            continue

        used: set[str] = set()
        seq = [0]

        def _rw_block(
            stmts: list[ast.stmt],
            hmap: dict[str, tuple[ast.FunctionDef, set[int]]] = helpers,
            used_set: set[str] = used,
            ctr: list[int] = seq,
        ) -> list[ast.stmt]:
            out: list[ast.stmt] = []
            for s in stmts:
                if (
                    isinstance(s, ast.Expr)
                    and isinstance(s.value, ast.Call)
                    and isinstance(s.value.func, ast.Attribute)
                    and isinstance(s.value.func.value, ast.Name)
                    and s.value.func.value.id == "self"
                    and s.value.func.attr in hmap
                    and not s.value.keywords
                ):
                    hfn, cap_idxs = hmap[s.value.func.attr]
                    arity = len(hfn.args.args) - 1
                    if len(s.value.args) == arity and all(
                        isinstance(s.value.args[ci], ast.Constant) for ci in cap_idxs
                    ):
                        used_set.add(hfn.name)
                        ctr[0] += 1
                        pfx = f"_qtl{ctr[0]}"
                        pmap = {
                            hfn.args.args[i + 1].arg: s.value.args[i] for i in range(arity)
                        }
                        loc_names: set[str] = set()
                        for nd in ast.walk(hfn):
                            if (
                                isinstance(nd, ast.Assign)
                                and len(nd.targets) == 1
                                and isinstance(nd.targets[0], ast.Name)
                            ):
                                loc_names.add(nd.targets[0].id)

                        class _RenLoc(ast.NodeTransformer):
                            def __init__(self, locs: set[str], prefix: str) -> None:
                                self._locs = locs
                                self._pfx = prefix

                            def visit_Name(self, n: ast.Name) -> ast.AST:
                                if n.id in self._locs:
                                    return ast.copy_location(
                                        ast.Name(id=f"{self._pfx}_{n.id}", ctx=n.ctx), n
                                    )
                                return n

                        class _SubParam(ast.NodeTransformer):
                            def __init__(self, mapping: dict[str, ast.expr]) -> None:
                                self._map = mapping

                            def visit_Name(self, n: ast.Name) -> ast.AST:
                                if isinstance(n.ctx, ast.Load) and n.id in self._map:
                                    return ast.copy_location(
                                        copy.deepcopy(self._map[n.id]), n
                                    )
                                return n

                        rl = _RenLoc(loc_names, pfx)
                        sp = _SubParam(pmap)
                        for hs in hfn.body:
                            cs = sp.visit(rl.visit(copy.deepcopy(hs)))
                            assert isinstance(cs, ast.stmt)
                            ast.copy_location(cs, s)
                            out.append(cs)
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
                out.append(s)
            return out

        for m in cls.body:
            if isinstance(m, ast.FunctionDef) and m.name not in helpers:
                m.body = _rw_block(m.body)
        for h_nm in used:
            hfn, _ = helpers[h_nm]
            still = any(
                isinstance(nd, ast.Attribute) and nd.attr == h_nm for nd in ast.walk(cls)
            )
            if not still:
                cls.body = [m for m in cls.body if m is not hfn]


def _is_const_tuple_list(expr: ast.expr) -> list[ast.Tuple] | None:
    if not isinstance(expr, ast.List) or not expr.elts:
        return None
    out: list[ast.Tuple] = []
    for el in expr.elts:
        if not isinstance(el, ast.Tuple) or not el.elts:
            return None
        if not all(isinstance(c, ast.Constant) for c in el.elts):
            return None
        out.append(el)
    return out


def _unroll_qt_shortcut_tables(tree: ast.Module) -> None:
    """Unroll `shortcuts = [(key, guarded(fn), ...)]; for ...: QShortcut(...).connect(...)`."""
    ctr = 0
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        for mem in cls.body:
            if not isinstance(mem, ast.FunctionDef):
                continue
            # Detect local `guarded(fn, allow_in_edit=False)` returning a wrapper closure.
            guard_fns: set[str] = set()
            list_idx = -1
            list_nm = ""
            list_elts: list[ast.Tuple] = []
            for idx, s in enumerate(mem.body):
                if (
                    isinstance(s, ast.FunctionDef)
                    and len(s.args.args) >= 1
                    and len(s.body) == 2
                    and isinstance(s.body[0], ast.FunctionDef)
                    and isinstance(s.body[1], ast.Return)
                ):
                    guard_fns.add(s.body[0].name)
                    guard_fns.add(s.name)
                elif (
                    isinstance(s, ast.Assign)
                    and len(s.targets) == 1
                    and isinstance(s.targets[0], ast.Name)
                    and isinstance(s.value, ast.List)
                    and s.value.elts
                    and all(isinstance(e, ast.Tuple) and len(e.elts) >= 2 for e in s.value.elts)
                ):
                    list_idx = idx
                    list_nm = s.targets[0].id
                    list_elts = [e for e in s.value.elts if isinstance(e, ast.Tuple)]
            if not guard_fns or list_idx < 0:
                continue
            loop_idx = -1
            for idx in range(list_idx + 1, len(mem.body)):
                s = mem.body[idx]
                if (
                    isinstance(s, ast.For)
                    and isinstance(s.iter, ast.Name)
                    and s.iter.id == list_nm
                    and any(
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Name)
                        and nd.func.id == "QShortcut"
                        for nd in ast.walk(s)
                    )
                ):
                    loop_idx = idx
                    break
            if loop_idx < 0:
                continue
            unrolled: list[ast.stmt] = []
            for tup in list_elts:
                key_e = tup.elts[0]
                h_e = tup.elts[1]
                # Unwrap `guarded(fn)` when present; keep `fn` directly as shortcut target.
                if (
                    isinstance(h_e, ast.Call)
                    and isinstance(h_e.func, ast.Name)
                    and h_e.func.id in guard_fns
                    and len(h_e.args) == 1
                ):
                    h_e = h_e.args[0]
                if isinstance(h_e, ast.Lambda) and isinstance(h_e.body, ast.BoolOp) and (
                    isinstance(h_e.body.op, ast.And) and len(h_e.body.values) == 2
                ):
                    cond_e, act_e = h_e.body.values
                    ctr += 1
                    hlp_nm = f"_qtsc_hlp_{ctr}"
                    cls.body.append(
                        ast.FunctionDef(
                            name=hlp_nm,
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
                                ast.If(
                                    test=copy.deepcopy(cond_e),
                                    body=[ast.Expr(value=copy.deepcopy(act_e))],
                                    orelse=[],
                                )
                            ],
                            decorator_list=[],
                            returns=ast.Constant(None),
                        )
                    )
                    h_e = ast.Attribute(ast.Name("self", ast.Load()), hlp_nm, ast.Load())
                ctr += 1
                sc_var = f"_qtsc_{ctr}"
                unrolled.append(
                    ast.Assign(
                        targets=[ast.Name(sc_var, ast.Store())],
                        value=ast.Call(
                            ast.Name("QShortcut", ast.Load()),
                            [
                                ast.Call(
                                    ast.Name("QKeySequence", ast.Load()),
                                    [copy.deepcopy(key_e)],
                                    [],
                                ),
                                ast.Name("self", ast.Load()),
                            ],
                            [],
                        ),
                    )
                )
                unrolled.append(
                    ast.Expr(
                        ast.Call(
                            ast.Attribute(
                                ast.Attribute(
                                    ast.Name(sc_var, ast.Load()), "activated", ast.Load()
                                ),
                                "connect",
                                ast.Load(),
                            ),
                            [copy.deepcopy(h_e)],
                            [],
                        )
                    )
                )
            new_body: list[ast.stmt] = []
            for idx, s in enumerate(mem.body):
                if isinstance(s, ast.FunctionDef) and s.name in guard_fns:
                    continue
                if idx == list_idx:
                    continue
                if idx == loop_idx:
                    new_body.extend(unrolled)
                    continue
                new_body.append(s)
            mem.body = new_body or [ast.Pass()]
    ast.fix_missing_locations(tree)


def _unroll_qt_connect_loops(tree: ast.Module) -> None:
    """Unroll constant-tuple loops that bind `.connect(lambda ..., k=loop_var: ...)`."""
    mod_consts: dict[str, list[ast.Tuple]] = {}
    for st in tree.body:
        if (
            isinstance(st, ast.Assign)
            and len(st.targets) == 1
            and isinstance(st.targets[0], ast.Name)
            and (tups := _is_const_tuple_list(st.value)) is not None
        ):
            mod_consts[st.targets[0].id] = tups

    def _has_connect_lambda_default(stmts: list[ast.stmt]) -> bool:
        for st in stmts:
            for nd in ast.walk(st):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Attribute)
                    and nd.func.attr == "connect"
                    and len(nd.args) == 1
                    and isinstance(nd.args[0], ast.Lambda)
                    and nd.args[0].args.defaults
                ):
                    return True
        return False

    def _subst_names(stmts: list[ast.stmt], mapping: dict[str, ast.expr]) -> list[ast.stmt]:
        class _SRw(ast.NodeTransformer):
            def visit_Name(self, n: ast.Name) -> ast.AST:
                if isinstance(n.ctx, ast.Load) and n.id in mapping:
                    return ast.copy_location(copy.deepcopy(mapping[n.id]), n)
                return n

        rw = _SRw()
        out: list[ast.stmt] = []
        for s in stmts:
            ns = rw.visit(copy.deepcopy(s))
            assert isinstance(ns, ast.stmt)
            out.append(ns)
        return out

    def _unroll_stmts(
        stmts: list[ast.stmt], consts: dict[str, list[ast.Tuple]]
    ) -> list[ast.stmt]:
        local_consts = dict(consts)
        out: list[ast.stmt] = []
        for s in stmts:
            if (
                isinstance(s, ast.Assign)
                and len(s.targets) == 1
                and isinstance(s.targets[0], ast.Name)
                and (tups := _is_const_tuple_list(s.value)) is not None
            ):
                local_consts[s.targets[0].id] = tups
                out.append(s)
                continue
            if isinstance(s, ast.For) and _has_connect_lambda_default(s.body):
                # Pattern A: `for a, b in <const_tuple_list>:`
                src_tups: list[ast.Tuple] | None = _is_const_tuple_list(s.iter)
                if src_tups is None and isinstance(s.iter, ast.Name):
                    src_tups = local_consts.get(s.iter.id)
                if (
                    src_tups is not None
                    and isinstance(s.target, ast.Tuple)
                    and all(isinstance(te, ast.Name) for te in s.target.elts)
                    and all(len(tp.elts) == len(s.target.elts) for tp in src_tups)
                ):
                    tnames = [te.id for te in s.target.elts if isinstance(te, ast.Name)]
                    for tp in src_tups:
                        mapping = {
                            tn: copy.deepcopy(cv)
                            for tn, cv in zip(tnames, tp.elts, strict=True)
                        }
                        out.extend(_subst_names(s.body, mapping))
                    continue
                # Pattern B: `for i in range(0, len(CONST), step): ... for a, b in CONST[i:i+step]:`
                if (
                    isinstance(s.target, ast.Name)
                    and isinstance(s.iter, ast.Call)
                    and isinstance(s.iter.func, ast.Name)
                    and s.iter.func.id == "range"
                    and len(s.iter.args) == 3
                    and isinstance(s.iter.args[0], ast.Constant)
                    and isinstance(s.iter.args[0].value, int)
                    and isinstance(s.iter.args[1], ast.Call)
                    and isinstance(s.iter.args[1].func, ast.Name)
                    and s.iter.args[1].func.id == "len"
                    and len(s.iter.args[1].args) == 1
                    and isinstance(s.iter.args[1].args[0], ast.Name)
                    and s.iter.args[1].args[0].id in local_consts
                    and isinstance(s.iter.args[2], ast.Constant)
                    and isinstance(s.iter.args[2].value, int)
                    and s.iter.args[2].value > 0
                ):
                    cname = s.iter.args[1].args[0].id
                    full_tups = local_consts[cname]
                    start_i = s.iter.args[0].value
                    step_i = s.iter.args[2].value
                    idx_nm = s.target.id
                    for chunk_start in range(start_i, len(full_tups), step_i):
                        chunk = full_tups[chunk_start : chunk_start + step_i]
                        chunk_lit = ast.List(
                            elts=[copy.deepcopy(c) for c in chunk], ctx=ast.Load()
                        )
                        cloned = [copy.deepcopy(bs) for bs in s.body]
                        for bs in cloned:
                            if (
                                isinstance(bs, ast.For)
                                and isinstance(bs.iter, ast.Subscript)
                                and isinstance(bs.iter.value, ast.Name)
                                and bs.iter.value.id == cname
                                and isinstance(bs.iter.slice, ast.Slice)
                            ):
                                bs.iter = copy.deepcopy(chunk_lit)
                        _ = idx_nm
                        out.extend(_unroll_stmts(cloned, local_consts))
                    continue
            out.append(s)
        return out

    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        if not any(isinstance(b, ast.Name) and b.id in _QT_BASES for b in cls.bases):
            continue
        for m in cls.body:
            if isinstance(m, ast.FunctionDef):
                m.body = _unroll_stmts(m.body, mod_consts)


def _bind_qt_main_widget(tree: ast.Module) -> None:
    """Bind `app.main_widget = win` after `win.show()` when `app.exec()` runs a Qt6 app."""

    def _walk_stmts(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        app_var: str | None = None
        for s in stmts:
            if (
                isinstance(s, ast.Assign)
                and len(s.targets) == 1
                and isinstance(s.targets[0], ast.Name)
                and isinstance(s.value, ast.Call)
                and isinstance(s.value.func, ast.Name)
                and s.value.func.id == "QApplication"
            ):
                app_var = s.targets[0].id
                out.append(s)
                continue
            if isinstance(s, (ast.If, ast.For, ast.While)):
                s.body = _walk_stmts(s.body)
                s.orelse = _walk_stmts(s.orelse)
                out.append(s)
                continue
            if isinstance(s, ast.FunctionDef):
                s.body = _walk_stmts(s.body)
                out.append(s)
                continue
            out.append(s)
            if (
                app_var is not None
                and isinstance(s, ast.Expr)
                and isinstance(s.value, ast.Call)
                and isinstance(s.value.func, ast.Attribute)
                and s.value.func.attr == "show"
                and isinstance(s.value.func.value, ast.Name)
                and not s.value.args
                and s.value.func.value.id != app_var
            ):
                bind = ast.Assign(
                    targets=[
                        ast.Attribute(
                            value=ast.Name(id=app_var, ctx=ast.Load()),
                            attr="main_widget",
                            ctx=ast.Store(),
                        )
                    ],
                    value=ast.Name(id=s.value.func.value.id, ctx=ast.Load()),
                )
                ast.copy_location(bind, s)
                out.append(bind)
        return out

    tree.body = _walk_stmts(tree.body)


def _lower_run_async_qt(tree: ast.Module) -> None:
    """Lower `AsyncTaskThread(fn, *args, **kwargs)` + `_run_async(fn, ok, err)` to `try/except`."""
    async_cls_names: set[str] = set()
    for st in tree.body:
        if not isinstance(st, ast.ClassDef):
            continue
        init_m = next(
            (m for m in st.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
            None,
        )
        run_m = next(
            (m for m in st.body if isinstance(m, ast.FunctionDef) and m.name == "run"),
            None,
        )
        if (
            init_m is not None
            and run_m is not None
            and init_m.args.vararg is not None
            and init_m.args.kwarg is not None
            and any(isinstance(nd, ast.Starred) for nd in ast.walk(run_m))
        ):
            async_cls_names.add(st.name)
    if not async_cls_names:
        return

    ra_method_names: set[str] = set()
    for st in tree.body:
        if not isinstance(st, ast.ClassDef):
            continue
        for m in st.body:
            if (
                isinstance(m, ast.FunctionDef)
                and m.args.vararg is not None
                and m.args.kwarg is not None
                and any(
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Name)
                    and nd.func.id in async_cls_names
                    for nd in ast.walk(m)
                )
            ):
                ra_method_names.add(m.name)
    if not ra_method_names:
        return

    counter = 0

    class _SubName(ast.NodeTransformer):
        def __init__(self, old: str, repl: ast.expr) -> None:
            self._old = old
            self._repl = repl

        def visit_Name(self, node: ast.Name) -> ast.AST:
            if node.id == self._old and isinstance(node.ctx, ast.Load):
                return copy.deepcopy(self._repl)
            return node

    def _expand_cb(cb: ast.expr, arg_expr: ast.expr) -> tuple[list[ast.stmt], bool]:
        if isinstance(cb, ast.Lambda):
            uses_param = False
            body = copy.deepcopy(cb.body)
            if len(cb.args.args) == 1:
                pnm = cb.args.args[0].arg
                uses_param = any(
                    isinstance(nd, ast.Name)
                    and isinstance(nd.ctx, ast.Load)
                    and nd.id == pnm
                    for nd in ast.walk(body)
                )
                if uses_param:
                    body = _SubName(pnm, arg_expr).visit(body)
            if isinstance(body, ast.Tuple):
                return [ast.Expr(value=e) for e in body.elts], uses_param
            return [ast.Expr(value=body)], uses_param
        return [
            ast.Expr(value=ast.Call(func=copy.deepcopy(cb), args=[arg_expr], keywords=[]))
        ], True

    def _rw_stmts(stmts: list[ast.stmt]) -> list[ast.stmt]:
        nonlocal counter
        out: list[ast.stmt] = []
        for s in stmts:
            if (
                isinstance(s, ast.Expr)
                and isinstance(s.value, ast.Call)
                and isinstance(s.value.func, ast.Attribute)
                and isinstance(s.value.func.value, ast.Name)
                and s.value.func.value.id == "self"
                and s.value.func.attr in ra_method_names
                and len(s.value.args) == 3
                and not s.value.keywords
            ):
                counter += 1
                fn_e, ok_e, err_e = s.value.args
                res_nm = f"_ra_res_{counter}"
                exc_nm = f"_ra_exc_{counter}"
                if isinstance(fn_e, ast.Lambda) and not fn_e.args.args:
                    call_expr: ast.expr = copy.deepcopy(fn_e.body)
                else:
                    call_expr = ast.Call(func=copy.deepcopy(fn_e), args=[], keywords=[])
                ok_stmts, uses_res = _expand_cb(ok_e, ast.Name(id=res_nm, ctx=ast.Load()))
                err_stmts, _ = _expand_cb(
                    err_e,
                    ast.Call(
                        func=ast.Name(id="str", ctx=ast.Load()),
                        args=[ast.Name(id=exc_nm, ctx=ast.Load())],
                        keywords=[],
                    ),
                )
                try_body: list[ast.stmt] = (
                    [ast.Assign(targets=[ast.Name(id=res_nm, ctx=ast.Store())], value=call_expr)]
                    if uses_res
                    else [ast.Expr(value=call_expr)]
                )
                try_body.extend(ok_stmts)
                try_node = ast.Try(
                    body=try_body,
                    handlers=[
                        ast.ExceptHandler(
                            type=ast.Name(id="Exception", ctx=ast.Load()),
                            name=exc_nm,
                            body=err_stmts,
                        )
                    ],
                    orelse=[],
                    finalbody=[],
                )
                out.append(ast.copy_location(try_node, s))
                continue
            for fld in ("body", "orelse", "finalbody"):
                sub = getattr(s, fld, None)
                if isinstance(sub, list) and sub:
                    setattr(s, fld, _rw_stmts(sub))
            if isinstance(s, ast.Try):
                for h in s.handlers:
                    h.body = _rw_stmts(h.body)
            if isinstance(s, ast.With) and s.body:
                s.body = _rw_stmts(s.body)
            out.append(s)
        return out

    tree.body = _rw_stmts(tree.body)
    # Remove dead AsyncTaskThread class and _run_async wrapper method.
    for st in tree.body:
        if isinstance(st, ast.ClassDef):
            st.body = [
                m
                for m in st.body
                if not (isinstance(m, ast.FunctionDef) and m.name in ra_method_names)
            ]
    tree.body = [
        st
        for st in tree.body
        if not (isinstance(st, ast.ClassDef) and st.name in async_cls_names)
    ]


def _lower_table_item_obj_data(tree: ast.Module) -> None:
    """Route `QTableWidgetItem.setData(UserRole, obj)` to `list[Cls]` + `setDataInt`."""
    seq = 0
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        obj_type_name: str | None = None
        for m in cls.body:
            if not isinstance(m, ast.FunctionDef):
                continue
            param_elem_types: dict[str, str] = {}
            for a in m.args.args:
                if (
                    isinstance(a.annotation, ast.Subscript)
                    and isinstance(a.annotation.value, ast.Name)
                    and a.annotation.value.id in ("list", "List")
                    and isinstance(a.annotation.slice, ast.Name)
                ):
                    param_elem_types[a.arg] = a.annotation.slice.id
            for nd_a in ast.walk(m):
                if (
                    isinstance(nd_a, ast.AnnAssign)
                    and isinstance(nd_a.target, ast.Name)
                    and isinstance(nd_a.annotation, ast.Subscript)
                    and isinstance(nd_a.annotation.value, ast.Name)
                    and nd_a.annotation.value.id in ("list", "List")
                    and isinstance(nd_a.annotation.slice, ast.Name)
                ):
                    param_elem_types[nd_a.target.id] = nd_a.annotation.slice.id
            loop_types: dict[str, str] = {}
            for nd in ast.walk(m):
                if (
                    isinstance(nd, ast.For)
                    and isinstance(nd.target, ast.Name)
                    and isinstance(nd.iter, ast.Name)
                    and nd.iter.id in param_elem_types
                ):
                    loop_types[nd.target.id] = param_elem_types[nd.iter.id]
            for nd in ast.walk(m):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Attribute)
                    and nd.func.attr == "setData"
                    and len(nd.args) == 2
                    and isinstance(nd.args[0], ast.Attribute)
                    and nd.args[0].attr == "UserRole"
                    and isinstance(nd.args[1], ast.Name)
                    and nd.args[1].id in loop_types
                ):
                    obj_type_name = loop_types[nd.args[1].id]
                    break
            if obj_type_name is not None:
                break
        if obj_type_name is None:
            continue

        # Identify methods where `table.item(...)` produces a QTableWidgetItem.
        def _rw_obj_stmts(stmts: list[ast.stmt], tw_vars: set[str]) -> list[ast.stmt]:
            nonlocal seq
            out: list[ast.stmt] = []
            for st in stmts:
                if (
                    isinstance(st, ast.Assign)
                    and len(st.targets) == 1
                    and isinstance(st.targets[0], ast.Name)
                    and isinstance(st.value, ast.Call)
                ):
                    if isinstance(st.value.func, ast.Name) and (
                        st.value.func.id == "QTableWidgetItem"
                    ):
                        tw_vars.add(st.targets[0].id)
                    elif (
                        isinstance(st.value.func, ast.Attribute)
                        and st.value.func.attr == "item"
                    ):
                        recv = st.value.func.value
                        is_tw = (
                            (isinstance(recv, ast.Name) and recv.id == "table")
                            or (
                                isinstance(recv, ast.Attribute)
                                and (
                                    recv.attr.endswith("_table")
                                    or recv.attr == "tbl"
                                )
                            )
                        )
                        if is_tw:
                            tw_vars.add(st.targets[0].id)
                if (
                    isinstance(st, ast.Expr)
                    and isinstance(st.value, ast.Call)
                    and isinstance(st.value.func, ast.Attribute)
                    and st.value.func.attr == "setData"
                    and len(st.value.args) == 2
                    and isinstance(st.value.args[0], ast.Attribute)
                    and st.value.args[0].attr == "UserRole"
                    and isinstance(st.value.args[1], ast.Name)
                ):
                    item_n = st.value.func.value
                    is_obj_set = isinstance(item_n, ast.Name) and (
                        item_n.id in tw_vars or item_n.id == "name_item"
                    )
                    if is_obj_set:
                        out.append(
                            ast.copy_location(
                                ast.Expr(
                                    ast.Call(
                                        func=ast.Attribute(
                                            value=ast.Attribute(
                                                value=ast.Name("self", ast.Load()),
                                                attr="_qti_objs",
                                                ctx=ast.Load(),
                                            ),
                                            attr="append",
                                            ctx=ast.Load(),
                                        ),
                                        args=[copy.deepcopy(st.value.args[1])],
                                        keywords=[],
                                    )
                                ),
                                st,
                            )
                        )
                        st.value.func.attr = "setDataInt"
                        st.value.args[1] = ast.BinOp(
                            left=ast.Call(
                                func=ast.Name("len", ast.Load()),
                                args=[
                                    ast.Attribute(
                                        value=ast.Name("self", ast.Load()),
                                        attr="_qti_objs",
                                        ctx=ast.Load(),
                                    )
                                ],
                                keywords=[],
                            ),
                            op=ast.Sub(),
                            right=ast.Constant(1),
                        )
                        out.append(st)
                        continue
                data_call: ast.Call | None = None
                if (
                    isinstance(st, ast.AnnAssign)
                    or (isinstance(st, ast.Assign) and len(st.targets) == 1)
                ) and (
                    isinstance(st.value, ast.Call)
                    and isinstance(st.value.func, ast.Attribute)
                    and st.value.func.attr == "data"
                    and len(st.value.args) == 1
                    and isinstance(st.value.args[0], ast.Attribute)
                    and st.value.args[0].attr == "UserRole"
                    and isinstance(st.value.func.value, ast.Name)
                    and st.value.func.value.id in tw_vars
                ):
                    data_call = st.value
                if data_call is not None:
                    assert isinstance(st, (ast.Assign, ast.AnnAssign))
                    assert isinstance(data_call.func, ast.Attribute)
                    seq += 1
                    idx_nm = f"_qti_idx_{seq}"
                    data_call.func.attr = "dataInt"
                    out.append(
                        ast.copy_location(
                            ast.Assign(
                                targets=[ast.Name(idx_nm, ast.Store())],
                                value=data_call,
                            ),
                            st,
                        )
                    )
                    st.value = ast.IfExp(
                        test=ast.Compare(
                            left=ast.Name(idx_nm, ast.Load()),
                            ops=[ast.IsNot()],
                            comparators=[ast.Constant(None)],
                        ),
                        body=ast.Subscript(
                            value=ast.Attribute(
                                value=ast.Name("self", ast.Load()),
                                attr="_qti_objs",
                                ctx=ast.Load(),
                            ),
                            slice=ast.Name(idx_nm, ast.Load()),
                            ctx=ast.Load(),
                        ),
                        orelse=ast.Constant(None),
                    )
                    out.append(st)
                    continue
                for fld in ("body", "orelse", "finalbody"):
                    sub = getattr(st, fld, None)
                    if isinstance(sub, list) and sub:
                        setattr(st, fld, _rw_obj_stmts(sub, tw_vars))
                if isinstance(st, ast.Try):
                    for h in st.handlers:
                        h.body = _rw_obj_stmts(h.body, tw_vars)
                out.append(st)
            return out

        for m in cls.body:
            if isinstance(m, ast.FunctionDef):
                m.body = _rw_obj_stmts(m.body, set())
        list_ann = ast.Subscript(
            value=ast.Name("list", ast.Load()),
            slice=ast.Name(obj_type_name, ast.Load()),
            ctx=ast.Load(),
        )
        cls.body.insert(
            0,
            ast.AnnAssign(
                target=ast.Name("_qti_objs", ast.Store()),
                annotation=list_ann,
                value=None,
                simple=1,
            ),
        )
        init_m = next(
            (m for m in cls.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
            None,
        )
        if init_m is not None:
            ins_at = 1 if (
                init_m.body
                and isinstance(init_m.body[0], ast.Expr)
                and isinstance(init_m.body[0].value, ast.Call)
                and isinstance(init_m.body[0].value.func, ast.Attribute)
                and init_m.body[0].value.func.attr == "__init__"
            ) else 0
            init_m.body.insert(
                ins_at,
                ast.Assign(
                    targets=[
                        ast.Attribute(
                            value=ast.Name("self", ast.Load()),
                            attr="_qti_objs",
                            ctx=ast.Store(),
                        )
                    ],
                    value=ast.List(elts=[], ctx=ast.Load()),
                ),
            )


def prepare_qt_compat(tree: ast.Module) -> None:
    """Rewrite Qt6 `signal.connect(fn)` to `connect_cb(cb_id)` and normalize `QApplication`."""
    if not _uses_qt6(tree):
        return

    _unwrap_qt_import_guards(tree)
    _lower_run_async_qt(tree)
    _lower_dynamic_endian_struct_unpack(tree)
    # Lower `sip.voidptr` QImage raw-buffer helpers (`bits()` + `setsize()`) cleanly to `copy()`.
    for st in tree.body:
        if (
            isinstance(st, ast.FunctionDef)
            and isinstance(st.returns, ast.Name)
            and st.returns.id == "QImage"
            and st.args.args
            and isinstance(st.args.args[0].annotation, ast.Name)
            and st.args.args[0].annotation.id == "QImage"
        ):
            attrs = {
                nd.func.attr
                for nd in ast.walk(st)
                if isinstance(nd, ast.Call) and isinstance(nd.func, ast.Attribute)
            }
            if "bits" in attrs and "setsize" in attrs:
                st.body = [
                    ast.Return(
                        value=ast.Call(
                            ast.Attribute(
                                ast.Name(st.args.args[0].arg, ast.Load()),
                                "copy",
                                ast.Load(),
                            ),
                            [],
                            [],
                        )
                    )
                ]
                ast.fix_missing_locations(st)

    # 1. Strip argv argument from `QApplication(sys.argv)` -> `QApplication()`.
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "QApplication"
            and node.args
        ):
            node.args = []

    _flatten_qt_scoped_enums(tree)
    # Strip `@pyqtSlot(...)` / `@Slot(...)` decorators and remove their bare imports.
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.decorator_list:
            node.decorator_list = [
                d
                for d in node.decorator_list
                if not (
                    (isinstance(d, ast.Name) and d.id in ("pyqtSlot", "Slot"))
                    or (
                        isinstance(d, ast.Call)
                        and isinstance(d.func, ast.Name)
                        and d.func.id in ("pyqtSlot", "Slot")
                    )
                )
            ]
    for st in tree.body:
        if isinstance(st, ast.ImportFrom) and st.module is not None and (
            st.module.endswith(".QtCore")
        ):
            st.names = [a for a in st.names if a.name not in ("pyqtSlot", "Slot")]
    custom_sigs = _lower_custom_qt_signals(tree)
    all_sigs = _QT_SIGNALS | custom_sigs
    _annotate_qt_event_methods(tree)
    _inline_apply_transform_methods(tree)
    _inline_qt_connect_helpers(tree)
    _unroll_qt_shortcut_tables(tree)
    _inline_captured_lambda_helpers(tree)
    _unroll_qt_connect_loops(tree)
    _lower_qt_overloads_and_pil(tree)
    _lower_table_item_obj_data(tree)
    # If QListWidgetItem.setData is used with int roles (e.g. int literals / enumerate idx),
    # route `.setData` / `.data` calls on UserRole to `setDataInt` / `dataInt`.
    int_vars: set[str] = set()
    for nd_e in ast.walk(tree):
        if (
            isinstance(nd_e, ast.For)
            and isinstance(nd_e.target, ast.Tuple)
            and nd_e.target.elts
            and isinstance(nd_e.target.elts[0], ast.Name)
            and isinstance(nd_e.iter, ast.Call)
            and isinstance(nd_e.iter.func, ast.Name)
            and nd_e.iter.func.id == "enumerate"
        ):
            int_vars.add(nd_e.target.elts[0].id)
        elif (
            isinstance(nd_e, ast.For)
            and isinstance(nd_e.target, ast.Name)
            and isinstance(nd_e.iter, ast.Call)
            and isinstance(nd_e.iter.func, ast.Name)
            and nd_e.iter.func.id == "range"
        ):
            int_vars.add(nd_e.target.id)
    has_int_item_data = any(
        isinstance(nd, ast.Call)
        and isinstance(nd.func, ast.Attribute)
        and nd.func.attr == "setData"
        and len(nd.args) == 2
        and isinstance(nd.args[0], ast.Attribute)
        and nd.args[0].attr == "UserRole"
        and (
            (
                isinstance(nd.args[1], ast.Constant)
                and isinstance(nd.args[1].value, int)
                and not isinstance(nd.args[1].value, bool)
            )
            or (
                isinstance(nd.args[1], ast.Call)
                and isinstance(nd.args[1].func, ast.Name)
                and nd.args[1].func.id == "int"
            )
            or (isinstance(nd.args[1], ast.Name) and nd.args[1].id in int_vars)
        )
        for nd in ast.walk(tree)
    )
    if has_int_item_data:
        for nd in ast.walk(tree):
            if (
                isinstance(nd, ast.Call)
                and isinstance(nd.func, ast.Attribute)
                and nd.func.attr in ("setData", "data")
                and nd.args
                and isinstance(nd.args[0], ast.Attribute)
                and nd.args[0].attr == "UserRole"
            ):
                nd.func.attr = "setDataInt" if nd.func.attr == "setData" else "dataInt"
    _bind_qt_main_widget(tree)

    # 2. Rewrite `signal.connect(cb)` inside QWidget/QMainWindow subclasses -> `_dispatch_cb`.
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        if not any(isinstance(b, ast.Name) and b.id in _QT_BASES for b in cls.bases):
            continue
        next_id = [1]
        cases: list[tuple[int, ast.stmt]] = []
        method_params: dict[str, list[ast.arg]] = {
            m.name: m.args.args[1:]
            for m in cls.body
            if isinstance(m, ast.FunctionDef) and m.args.args
        }
        method_min_args: dict[str, int] = {
            m.name: len(m.args.args) - 1 - len(m.args.defaults)
            for m in cls.body
            if isinstance(m, ast.FunctionDef) and m.args.args
        }

        def _conv_arg(ann: ast.expr | None) -> ast.expr:
            if isinstance(ann, ast.Name) and ann.id in ("int", "float"):
                return ast.Call(
                    func=ast.Name(ann.id, ast.Load()),
                    args=[ast.Name("arg", ast.Load())],
                    keywords=[],
                )
            if isinstance(ann, ast.Name) and ann.id == "bool":
                return ast.BoolOp(
                    op=ast.Or(),
                    values=[
                        ast.Compare(
                            left=ast.Name("arg", ast.Load()),
                            ops=[ast.Eq()],
                            comparators=[ast.Constant("1")],
                        ),
                        ast.Compare(
                            left=ast.Name("arg", ast.Load()),
                            ops=[ast.Eq()],
                            comparators=[ast.Constant("true")],
                        ),
                        ast.Compare(
                            left=ast.Name("arg", ast.Load()),
                            ops=[ast.Eq()],
                            comparators=[ast.Constant("True")],
                        ),
                    ],
                )
            return ast.Name("arg", ast.Load())

        def _is_non_scalar_ann(ann: ast.expr | None) -> bool:
            if isinstance(ann, ast.Name):
                return ann.id not in ("str", "int", "float", "bool")
            if isinstance(ann, ast.Subscript) and isinstance(ann.value, ast.Name):
                return ann.value.id in (
                    "dict",
                    "Dict",
                    "list",
                    "List",
                    "tuple",
                    "Tuple",
                    "set",
                    "Set",
                )
            return False

        def _expand_ifexp_connects(stmts: list[ast.stmt]) -> list[ast.stmt]:
            out: list[ast.stmt] = []
            for st in stmts:
                if (
                    isinstance(st, ast.Expr)
                    and isinstance(st.value, ast.Call)
                    and isinstance(st.value.func, ast.Attribute)
                    and st.value.func.attr == "connect"
                    and isinstance(st.value.func.value, ast.Attribute)
                    and st.value.func.value.attr in all_sigs
                    and len(st.value.args) == 1
                    and isinstance((ife := st.value.args[0]), ast.IfExp)
                ):
                    then_c = copy.deepcopy(st.value)
                    then_c.args = [copy.deepcopy(ife.body)]
                    else_c = copy.deepcopy(st.value)
                    else_c.args = [copy.deepcopy(ife.orelse)]
                    out.append(
                        ast.copy_location(
                            ast.If(
                                test=copy.deepcopy(ife.test),
                                body=[ast.Expr(value=then_c)],
                                orelse=[ast.Expr(value=else_c)],
                            ),
                            st,
                        )
                    )
                    continue
                for fld in ("body", "orelse", "finalbody"):
                    sub = getattr(st, fld, None)
                    if isinstance(sub, list) and sub:
                        setattr(st, fld, _expand_ifexp_connects(sub))
                if isinstance(st, ast.Try):
                    for h in st.handlers:
                        h.body = _expand_ifexp_connects(h.body)
                out.append(st)
            return out

        def _collect_method_locals(fn: ast.FunctionDef) -> set[str]:
            locs: set[str] = {a.arg for a in fn.args.args[1:]}
            for nd in ast.walk(fn):
                if isinstance(nd, ast.Assign):
                    for t in nd.targets:
                        if isinstance(t, ast.Name):
                            locs.add(t.id)
                elif (
                    isinstance(nd, (ast.AnnAssign, ast.For))
                    and isinstance(nd.target, ast.Name)
                ):
                    locs.add(nd.target.id)
                elif isinstance(nd, ast.ExceptHandler) and nd.name:
                    locs.add(nd.name)
            return locs

        def _block_self_aliases(stmts: list[ast.stmt]) -> dict[str, ast.Attribute]:
            aliases: dict[str, ast.Attribute] = {}
            for st in stmts:
                if (
                    isinstance(st, ast.Assign)
                    and len(st.targets) == 1
                    and isinstance(st.targets[0], ast.Attribute)
                    and isinstance(st.targets[0].value, ast.Name)
                    and st.targets[0].value.id == "self"
                    and isinstance(st.value, ast.Name)
                ):
                    aliases[st.value.id] = copy.deepcopy(st.targets[0])
            return aliases

        class _SigRw(ast.NodeTransformer):
            def __init__(
                self,
                counter: list[int],
                out_cases: list[tuple[int, ast.stmt]],
                sig_set: frozenset[str],
                m_params: dict[str, list[ast.arg]],
                m_min: dict[str, int],
            ) -> None:
                self._counter = counter
                self._out_cases = out_cases
                self._sig_set = sig_set
                self._m_params = m_params
                self._m_min = m_min
                self._m_locals: set[str] = set()
                self._self_aliases: dict[str, ast.Attribute] = {}

            def _reg_cb(self, expr: ast.expr, sig_attr: str = "") -> int:
                cid = self._counter[0]
                self._counter[0] += 1
                if sig_attr == "customContextMenuRequested":
                    self._out_cases.append((cid, ast.Pass()))
                    return cid
                if isinstance(expr, ast.Lambda):
                    body_e = copy.deepcopy(expr.body)
                    largs = expr.args.args
                    ldflts = expr.args.defaults
                    n_pos = len(largs) - len(ldflts)
                    if n_pos >= 2:
                        self._out_cases.append((cid, ast.Pass()))
                        return cid
                    sub_map: dict[str, ast.expr] = {}
                    for i, dflt in enumerate(ldflts):
                        sub_map[largs[n_pos + i].arg] = copy.deepcopy(dflt)
                    skip_lam = False
                    if n_pos == 1:
                        pname = largs[0].arg
                        arg_expr: ast.expr = ast.Name("arg", ast.Load())
                        if (
                            isinstance(body_e, ast.Call)
                            and isinstance(body_e.func, ast.Attribute)
                            and isinstance(body_e.func.value, ast.Name)
                            and body_e.func.value.id == "self"
                            and body_e.func.attr in self._m_params
                        ):
                            pdefs = self._m_params[body_e.func.attr]
                            for idx_a, a_nd in enumerate(body_e.args):
                                if (
                                    isinstance(a_nd, ast.Name)
                                    and a_nd.id == pname
                                    and idx_a < len(pdefs)
                                ):
                                    if _is_non_scalar_ann(pdefs[idx_a].annotation):
                                        skip_lam = True
                                    else:
                                        arg_expr = _conv_arg(pdefs[idx_a].annotation)
                                    break
                        sub_map[pname] = arg_expr
                    if skip_lam:
                        self._out_cases.append((cid, ast.Pass()))
                        return cid
                    if sub_map or self._self_aliases:

                        class _ArgRen(ast.NodeTransformer):
                            def __init__(
                                self,
                                mapping: dict[str, ast.expr],
                                aliases: dict[str, ast.Attribute],
                            ) -> None:
                                self._map = mapping
                                self._aliases = aliases

                            def visit_Name(self, n: ast.Name) -> ast.AST:
                                if isinstance(n.ctx, ast.Load):
                                    if n.id in self._map:
                                        return ast.copy_location(
                                            copy.deepcopy(self._map[n.id]), n
                                        )
                                    if n.id in self._aliases:
                                        return ast.copy_location(
                                            copy.deepcopy(self._aliases[n.id]), n
                                        )
                                return n

                        body_e = _ArgRen(sub_map, self._self_aliases).visit(body_e)
                    if any(
                        isinstance(nd, ast.Name)
                        and isinstance(nd.ctx, ast.Load)
                        and nd.id in self._m_locals
                        for nd in ast.walk(body_e)
                    ):
                        self._out_cases.append((cid, ast.Pass()))
                        return cid
                    self._out_cases.append((cid, ast.Expr(value=body_e)))
                else:
                    call_args: list[ast.expr] = []
                    skip_call = False
                    if (
                        isinstance(expr, ast.Attribute)
                        and isinstance(expr.value, ast.Name)
                        and expr.value.id == "self"
                        and expr.attr in self._m_min
                    ):
                        n_req = self._m_min[expr.attr]
                        pdefs_m = self._m_params[expr.attr]
                        if n_req == 1:
                            p0_ann = pdefs_m[0].annotation
                            if _is_non_scalar_ann(p0_ann):
                                skip_call = True
                            else:
                                call_args = [_conv_arg(p0_ann)]
                        elif n_req >= 2:
                            call_args = []
                            for pi in range(n_req):
                                pann = pdefs_m[pi].annotation
                                if isinstance(pann, ast.Name) and pann.id == "str":
                                    call_args.append(ast.Name("arg", ast.Load()))
                                elif isinstance(pann, ast.Name) and pann.id == "int":
                                    call_args.append(ast.Constant(0))
                                elif isinstance(pann, ast.Name) and pann.id == "float":
                                    call_args.append(ast.Constant(0.0))
                                elif isinstance(pann, ast.Name) and pann.id == "bool":
                                    call_args.append(ast.Constant(False))
                                elif pann is None:
                                    pdefs_m[pi].annotation = ast.Name("int", ast.Load())
                                    call_args.append(ast.Constant(0))
                                else:
                                    skip_call = True
                                    break
                    elif isinstance(expr, ast.Attribute) and expr.attr == "setValue":
                        call_args = [
                            ast.Call(ast.Name("int", ast.Load()), [ast.Name("arg", ast.Load())], [])
                        ]
                    elif isinstance(expr, ast.Attribute) and expr.attr == "showMessage":
                        call_args = [ast.Name("arg", ast.Load())]
                    if skip_call:
                        self._out_cases.append((cid, ast.Pass()))
                    else:
                        call = ast.Call(func=copy.deepcopy(expr), args=call_args, keywords=[])
                        self._out_cases.append((cid, ast.Expr(value=call)))
                return cid

            def visit_Call(self, node: ast.Call) -> ast.AST:
                node = self.generic_visit(node)  # type: ignore[assignment]
                if (
                    isinstance(node.func, ast.Attribute)
                    and node.func.attr == "connect"
                    and isinstance(node.func.value, ast.Attribute)
                    and node.func.value.attr in self._sig_set
                    and len(node.args) == 1
                ):
                    cid = self._reg_cb(node.args[0], node.func.value.attr)
                    node.func.attr = "connect_cb"
                    node.args = [ast.Constant(cid)]
                return node

        # Annotate untyped parameters on standard Qt signal slots before _SigRw inspects them.
        for m in cls.body:
            if isinstance(m, ast.FunctionDef):
                for nd in ast.walk(m):
                    if (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Attribute)
                        and nd.func.attr == "connect"
                        and isinstance(nd.func.value, ast.Attribute)
                        and len(nd.args) == 1
                        and isinstance(nd.args[0], ast.Attribute)
                        and isinstance(nd.args[0].value, ast.Name)
                        and nd.args[0].value.id == "self"
                    ):
                        s_attr = nd.func.value.attr
                        slot_nm = nd.args[0].attr
                        pdefs_s = method_params.get(slot_nm)
                        if not pdefs_s:
                            continue
                        if s_attr == "customContextMenuRequested" and pdefs_s[0].annotation is None:
                            pdefs_s[0].annotation = ast.Name("QPoint", ast.Load())
                            _ensure_qt_import(tree, "QtCore", "QPoint")
                        elif (
                            s_attr in ("playbackStateChanged", "mediaStatusChanged")
                            and pdefs_s[0].annotation is None
                        ):
                            pdefs_s[0].annotation = ast.Name("int", ast.Load())

        def _rw_block_with_aliases(
            stmts: list[ast.stmt], sig_rw: _SigRw
        ) -> list[ast.stmt]:
            prev_al = sig_rw._self_aliases
            local_al = _block_self_aliases(stmts)
            if local_al:
                merged = dict(prev_al)
                merged.update(local_al)
                sig_rw._self_aliases = merged
            out_b: list[ast.stmt] = []
            for st_b in stmts:
                if isinstance(st_b, ast.If):
                    st_b.body = _rw_block_with_aliases(st_b.body, sig_rw)
                    st_b.orelse = _rw_block_with_aliases(st_b.orelse, sig_rw)
                    out_b.append(st_b)
                elif isinstance(st_b, (ast.For, ast.While, ast.With)):
                    st_b.body = _rw_block_with_aliases(st_b.body, sig_rw)
                    if hasattr(st_b, "orelse") and isinstance(st_b.orelse, list):
                        st_b.orelse = _rw_block_with_aliases(st_b.orelse, sig_rw)
                    out_b.append(st_b)
                elif isinstance(st_b, ast.Try):
                    st_b.body = _rw_block_with_aliases(st_b.body, sig_rw)
                    for h_b in st_b.handlers:
                        h_b.body = _rw_block_with_aliases(h_b.body, sig_rw)
                    st_b.orelse = _rw_block_with_aliases(st_b.orelse, sig_rw)
                    st_b.finalbody = _rw_block_with_aliases(st_b.finalbody, sig_rw)
                    out_b.append(st_b)
                else:
                    out_b.append(sig_rw.visit(st_b))
            sig_rw._self_aliases = prev_al
            return out_b

        rw = _SigRw(next_id, cases, all_sigs, method_params, method_min_args)
        for m in cls.body:
            if isinstance(m, ast.FunctionDef):
                m.body = _expand_ifexp_connects(m.body)
                rw._m_locals = _collect_method_locals(m)
                rw._self_aliases = {}
                m.body = _rw_block_with_aliases(m.body, rw)

        # Drop unreachable bare-`tuple` / bare-`object` slots skipped by `_dispatch_cb`.
        kept_body: list[ast.stmt] = []
        for m in cls.body:
            if (
                isinstance(m, ast.FunctionDef)
                and len(m.args.args) == 2
                and isinstance(m.args.args[1].annotation, ast.Name)
                and m.args.args[1].annotation.id in ("tuple", "object")
                and not any(
                    isinstance(nd, ast.Attribute) and nd.attr == m.name for nd in ast.walk(tree)
                )
            ):
                continue
            kept_body.append(m)
        cls.body = kept_body

        if cases:
            disp_body: list[ast.stmt] = [
                ast.If(
                    test=ast.Compare(
                        ast.Name("cb_id", ast.Load()), [ast.Eq()], [ast.Constant(cid)]
                    ),
                    body=[stmt_e, ast.Return()],
                    orelse=[],
                )
                for cid, stmt_e in cases
            ]
            cls.body.append(
                ast.FunctionDef(
                    name="_dispatch_cb",
                    args=ast.arguments(
                        posonlyargs=[],
                        args=[
                            ast.arg(arg="self"),
                            ast.arg(arg="cb_id", annotation=ast.Name("int", ast.Load())),
                            ast.arg(arg="arg", annotation=ast.Name("str", ast.Load())),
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
            )
    ast.fix_missing_locations(tree)
