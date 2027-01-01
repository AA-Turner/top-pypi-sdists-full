"""Sound `--compat` lowering for optional `ctypes.CDLL` bridges with pure-Python fallbacks."""

from __future__ import annotations

import ast
import copy


def _is_ctypes_attr(expr: ast.expr, aliases: set[str], attr: str) -> bool:
    return (
        isinstance(expr, ast.Attribute)
        and isinstance(expr.value, ast.Name)
        and expr.value.id in aliases
        and expr.attr == attr
    )


def _ann_mentions_ctypes_cdll(ann: ast.expr, aliases: set[str]) -> bool:
    return any(
        _is_ctypes_attr(n, aliases, "CDLL")
        for n in ast.walk(ann)
        if isinstance(n, ast.expr)
    )


def _is_none_const(expr: ast.expr) -> bool:
    return isinstance(expr, ast.Constant) and expr.value is None


def _fold_bool_expr(expr: ast.expr) -> bool | None:
    if isinstance(expr, ast.Constant) and isinstance(expr.value, bool):
        return expr.value
    if isinstance(expr, ast.UnaryOp) and isinstance(expr.op, ast.Not):
        sub = _fold_bool_expr(expr.operand)
        return (not sub) if sub is not None else None
    if isinstance(expr, ast.BoolOp):
        vals = [_fold_bool_expr(v) for v in expr.values]
        if isinstance(expr.op, ast.And):
            if any(v is False for v in vals):
                return False
            return True if all(v is True for v in vals) else None
        if isinstance(expr.op, ast.Or):
            if any(v is True for v in vals):
                return True
            return False if all(v is False for v in vals) else None
    return None


def _is_safe_cdll_loader_if(
    stmt: ast.If,
    handle_vars: set[str],
    ctypes_aliases: set[str],
) -> bool:
    """True when top-level `if` only wraps a `try: <handle = ctypes.CDLL(...)> except ...:`."""
    if stmt.orelse:
        return False
    tries = [s for s in stmt.body if isinstance(s, ast.Try)]
    if len(tries) != 1 or len(stmt.body) != 1:
        return False
    tr = tries[0]
    if not tr.handlers or tr.orelse or tr.finalbody:
        return False
    for h in tr.handlers:
        if h.type is None:
            continue
        if isinstance(h.type, ast.Name) and h.type.id in ("OSError", "Exception"):
            continue
        if isinstance(h.type, ast.Tuple) and all(
            isinstance(e, ast.Name) and e.id in ("OSError", "Exception") for e in h.type.elts
        ):
            continue
        return False
    loads_cdll = False
    for nd in ast.walk(tr):
        if (
            isinstance(nd, ast.Assign)
            and len(nd.targets) == 1
            and isinstance(nd.targets[0], ast.Name)
            and nd.targets[0].id in handle_vars
            and isinstance(nd.value, ast.Call)
            and _is_ctypes_attr(nd.value.func, ctypes_aliases, "CDLL")
        ):
            loads_cdll = True
    return loads_cdll


def _has_terminator(stmts: list[ast.stmt]) -> bool:
    return any(isinstance(s, (ast.Return, ast.Raise)) for s in stmts)


def _prune_dead_after_return(stmts: list[ast.stmt]) -> list[ast.stmt]:
    out: list[ast.stmt] = []
    for st in stmts:
        out.append(st)
        if isinstance(st, (ast.Return, ast.Raise)):
            break
    return out


def lower_optional_ctypes_cdll_fallback(tree: ast.Module) -> bool:
    """Fold optional `ctypes.CDLL` fallback bridges to their pure-Python fallback path.

    Returns `True` and updates `tree.body` only when every single reference to `ctypes`
    and the optional handle variable(s) is proven unreachable on the fallback path.
    Otherwise leaves `tree` untouched and returns `False` so `loader.py` rejects `ctypes`.
    """
    ctypes_aliases: set[str] = set()
    for st in tree.body:
        if isinstance(st, ast.Import):
            for a in st.names:
                if a.name == "ctypes":
                    ctypes_aliases.add(a.asname or a.name)
    if not ctypes_aliases:
        return False
    # Bail if any `from ctypes import ...` exists.
    if any(isinstance(n, ast.ImportFrom) and n.module == "ctypes" for n in ast.walk(tree)):
        return False

    # Identify top-level optional handle vars (`_lib: ctypes.CDLL | None = None`).
    handle_vars: set[str] = set()
    for st in tree.body:
        if (
            isinstance(st, ast.AnnAssign)
            and isinstance(st.target, ast.Name)
            and st.value is not None
            and _is_none_const(st.value)
            and _ann_mentions_ctypes_cdll(st.annotation, ctypes_aliases)
        ):
            handle_vars.add(st.target.id)
    if not handle_vars:
        return False

    cand = copy.deepcopy(tree)

    # Remove `import ctypes`, handle declarations, and safe top-level `if ...: try: CDLL(...)`.
    new_top: list[ast.stmt] = []
    removed_loader = False
    for st in cand.body:
        if isinstance(st, ast.Import) and any(a.name == "ctypes" for a in st.names):
            kept = [a for a in st.names if a.name != "ctypes"]
            if kept:
                st.names = kept
                new_top.append(st)
            continue
        if (
            isinstance(st, ast.AnnAssign)
            and isinstance(st.target, ast.Name)
            and st.target.id in handle_vars
        ):
            continue
        if isinstance(st, ast.If) and _is_safe_cdll_loader_if(st, handle_vars, ctypes_aliases):
            removed_loader = True
            continue
        new_top.append(st)
    if not removed_loader:
        return False
    cand.body = new_top

    # Fold `<handle> is None` -> True and `<handle> is not None` -> False in expressions.
    class _FoldNoneCmp(ast.NodeTransformer):
        def visit_Compare(self, node: ast.Compare) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if len(node.ops) == 1 and len(node.comparators) == 1:
                left = node.left
                right = node.comparators[0]
                is_h_left = isinstance(left, ast.Name) and left.id in handle_vars
                is_h_right = isinstance(right, ast.Name) and right.id in handle_vars
                if (is_h_left and _is_none_const(right)) or (is_h_right and _is_none_const(left)):
                    if isinstance(node.ops[0], ast.Is):
                        return ast.copy_location(ast.Constant(True), node)
                    if isinstance(node.ops[0], ast.IsNot):
                        return ast.copy_location(ast.Constant(False), node)
            return node

        def visit_BoolOp(self, node: ast.BoolOp) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            folded = _fold_bool_expr(node)
            if folded is not None:
                return ast.copy_location(ast.Constant(folded), node)
            return node

        def visit_UnaryOp(self, node: ast.UnaryOp) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            folded = _fold_bool_expr(node)
            if folded is not None:
                return ast.copy_location(ast.Constant(folded), node)
            return node

        def visit_IfExp(self, node: ast.IfExp) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            folded = _fold_bool_expr(node.test)
            if folded is True:
                return node.body
            if folded is False:
                return node.orelse
            return node

    folder = _FoldNoneCmp()

    def _rw_block(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        for st in stmts:
            if isinstance(st, ast.If):
                st.test = folder.visit(st.test)
                cond = _fold_bool_expr(st.test)
                if cond is True:
                    out.extend(_rw_block(st.body))
                    if _has_terminator(out):
                        break
                    continue
                if cond is False:
                    out.extend(_rw_block(st.orelse))
                    if _has_terminator(out):
                        break
                    continue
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
                out.append(folder.visit(st))
                continue
            if isinstance(st, ast.With):
                st.body = _rw_block(st.body) or [ast.copy_location(ast.Pass(), st)]
                out.append(folder.visit(st))
                continue
            if isinstance(st, ast.FunctionDef):
                st.body = _rw_block(st.body) or [ast.copy_location(ast.Pass(), st)]
                out.append(st)
                continue
            if isinstance(st, ast.ClassDef):
                st.body = _rw_block(st.body) or [ast.copy_location(ast.Pass(), st)]
                out.append(st)
                continue
            out.append(folder.visit(st))
            if isinstance(st, (ast.Return, ast.Raise)):
                break
        return _prune_dead_after_return(out)

    cand.body = _rw_block(cand.body)

    # Drop unreferenced private helper functions that still mention `ctypes` or handle vars.
    forbidden = ctypes_aliases | handle_vars
    changed = True
    while changed:
        changed = False
        dead_helpers: set[str] = set()
        for st in cand.body:
            if not (isinstance(st, ast.FunctionDef) and st.name.startswith("_")):
                continue
            uses_forbidden = any(
                isinstance(n, ast.Name) and n.id in forbidden for n in ast.walk(st)
            )
            if not uses_forbidden:
                continue
            referenced = False
            for other in cand.body:
                if other is st:
                    continue
                if any(
                    isinstance(n, ast.Name) and n.id == st.name for n in ast.walk(other)
                ):
                    referenced = True
                    break
            if not referenced:
                dead_helpers.add(st.name)
        if dead_helpers:
            cand.body = [
                st
                for st in cand.body
                if not (isinstance(st, ast.FunctionDef) and st.name in dead_helpers)
            ]
            changed = True

    # Final soundness check: zero references to `ctypes` or handle var(s) may survive.
    for nd in ast.walk(cand):
        if isinstance(nd, ast.Name) and nd.id in forbidden:
            return False
    tree.body = cand.body
    ast.fix_missing_locations(tree)
    return True


def _is_dpi_ctypes_call(expr: ast.expr, aliases: set[str]) -> bool:
    """True for `ctypes.windll.shcore.SetProcessDpiAwareness` or `user32.SetProcessDPIAware`."""
    if not isinstance(expr, ast.Call):
        return False
    fn = expr.func
    if not isinstance(fn, ast.Attribute) or fn.attr not in (
        "SetProcessDpiAwareness",
        "SetProcessDPIAware",
    ):
        return False
    mod = fn.value
    if not isinstance(mod, ast.Attribute) or mod.attr not in ("shcore", "user32"):
        return False
    wd = mod.value
    return (
        isinstance(wd, ast.Attribute)
        and wd.attr == "windll"
        and isinstance(wd.value, ast.Name)
        and wd.value.id in aliases
    )


def lower_optional_ctypes_dpi_calls(tree: ast.Module) -> bool:
    """Drop `import ctypes` when every reference is a Win32 DPI-awareness hint call."""
    aliases: set[str] = set()
    for nd in ast.walk(tree):
        if isinstance(nd, ast.Import):
            for a in nd.names:
                if a.name == "ctypes":
                    aliases.add(a.asname or a.name)
    if not aliases:
        return False
    if any(isinstance(n, ast.ImportFrom) and n.module == "ctypes" for n in ast.walk(tree)):
        return False
    dpi_calls: set[int] = set()
    dpi_name_nodes: set[int] = set()
    for nd in ast.walk(tree):
        if isinstance(nd, ast.Call) and _is_dpi_ctypes_call(nd, aliases):
            dpi_calls.add(id(nd))
            fn = nd.func
            if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Attribute):
                wd = fn.value.value
                if isinstance(wd, ast.Attribute) and isinstance(wd.value, ast.Name):
                    dpi_name_nodes.add(id(wd.value))
    if not dpi_calls:
        return False
    for nd in ast.walk(tree):
        if isinstance(nd, ast.Name) and nd.id in aliases and id(nd) not in dpi_name_nodes:
            return False

    class _DpiStripper(ast.NodeTransformer):
        def visit_Import(self, node: ast.Import) -> ast.AST:
            kept = [a for a in node.names if a.name != "ctypes"]
            if not kept:
                return ast.copy_location(ast.Pass(), node)
            node.names = kept
            return node

        def visit_Expr(self, node: ast.Expr) -> ast.AST:
            if id(node.value) in dpi_calls:
                return ast.copy_location(ast.Pass(), node)
            return node

    _DpiStripper().visit(tree)
    ast.fix_missing_locations(tree)
    return True
