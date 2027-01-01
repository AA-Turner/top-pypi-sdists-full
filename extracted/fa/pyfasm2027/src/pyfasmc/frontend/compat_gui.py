"""Opt-in `--compat` AST normalizer for GUI/scientific libraries (CTk, Matplotlib, NumPy)."""

from __future__ import annotations

import ast
import copy
import re
from collections.abc import Sequence
from typing import cast

_COLOR_KWARGS: frozenset[str] = frozenset(
    {
        "fg_color",
        "border_color",
        "text_color",
        "hover_color",
        "selected_color",
        "selected_hover_color",
        "unselected_color",
        "unselected_hover_color",
        "button_color",
        "button_hover_color",
        "dropdown_fg_color",
        "dropdown_text_color",
        "segmented_button_fg_color",
        "segmented_button_selected_color",
        "segmented_button_selected_hover_color",
        "segmented_button_unselected_color",
        "segmented_button_unselected_hover_color",
    }
)
_PAD_KWARGS: frozenset[str] = frozenset({"padx", "pady"})
_FMT_G_RE = re.compile(r"^(?:\.(\d+))?g$")
_CTK_PREFIX = "mod_customtkinter__"
_NP_PREFIX = "mod_numpy__"
_MPL_FIG_MOD = "mod_matplotlib__figure__"


def _is_type_checking_test(test: ast.expr) -> bool:
    if isinstance(test, ast.Name) and test.id == "TYPE_CHECKING":
        return True
    return (
        isinstance(test, ast.Attribute)
        and isinstance(test.value, ast.Name)
        and test.value.id == "typing"
        and test.attr == "TYPE_CHECKING"
    )


def _rewrite_compat_enums(tree: ast.Module) -> None:
    """Lower simple `Enum`/`IntEnum` classes (int/str/`auto()` members) to static literals."""
    enum_names: set[str] = set()
    auto_names: set[str] = set()
    for stmt in tree.body:
        if isinstance(stmt, ast.ImportFrom) and stmt.module == "enum":
            for alias in stmt.names:
                if alias.name in ("Enum", "IntEnum"):
                    enum_names.add(alias.asname or alias.name)
                elif alias.name == "auto":
                    auto_names.add(alias.asname or alias.name)
    if not enum_names:
        return

    members: dict[str, dict[str, int | str]] = {}
    val_types: dict[str, str] = {}
    enum_props: dict[str, dict[str, ast.FunctionDef]] = {}
    enum_cls_nodes: set[ast.ClassDef] = set()
    for stmt in tree.body:
        if not isinstance(stmt, ast.ClassDef) or not stmt.bases:
            continue
        is_enum = False
        for base in stmt.bases:
            if isinstance(base, ast.Name) and base.id in enum_names:
                is_enum = True
        if not is_enum:
            continue
        cls_map: dict[str, int | str] = {}
        cls_props: dict[str, ast.FunctionDef] = {}
        next_val = 1
        all_int = True
        all_str = True
        ok = True
        for b in stmt.body:
            if isinstance(b, ast.Pass):
                continue
            if (
                isinstance(b, ast.Expr)
                and isinstance(b.value, ast.Constant)
                and isinstance(b.value.value, str)
            ):
                continue
            if (
                isinstance(b, ast.Assign)
                and len(b.targets) == 1
                and isinstance(b.targets[0], ast.Name)
            ):
                m_name = b.targets[0].id
                if (
                    isinstance(b.value, ast.Call)
                    and isinstance(b.value.func, ast.Name)
                    and b.value.func.id in auto_names
                    and not b.value.args
                    and not b.value.keywords
                ):
                    cls_map[m_name] = next_val
                    next_val += 1
                    all_str = False
                elif (
                    isinstance(b.value, ast.Constant)
                    and isinstance(b.value.value, int)
                    and not isinstance(b.value.value, bool)
                ):
                    cls_map[m_name] = b.value.value
                    next_val = b.value.value + 1
                    all_str = False
                elif isinstance(b.value, ast.Constant) and isinstance(b.value.value, str):
                    cls_map[m_name] = b.value.value
                    all_int = False
                else:
                    ok = False
                    break
            elif (
                isinstance(b, ast.FunctionDef)
                and len(b.decorator_list) == 1
                and isinstance(b.decorator_list[0], ast.Name)
                and b.decorator_list[0].id == "property"
                and len(b.args.args) == 1
            ):
                cls_props[b.name] = b
            else:
                ok = False
                break
        if ok and cls_map and (all_int or all_str):
            members[stmt.name] = cls_map
            val_types[stmt.name] = "int" if all_int else "str"
            if cls_props:
                enum_props[stmt.name] = cls_props
            enum_cls_nodes.add(stmt)

    if not members:
        return

    # Collect field names annotated with an Enum type (e.g. `suit: Suit`) before erasing types.
    enum_field_types: dict[str, str] = {}
    for nd in ast.walk(tree):
        if isinstance(nd, ast.ClassDef) and nd not in enum_cls_nodes:
            for cb in nd.body:
                if (
                    isinstance(cb, ast.AnnAssign)
                    and isinstance(cb.target, ast.Name)
                    and isinstance(cb.annotation, ast.Name)
                    and cb.annotation.id in members
                ):
                    enum_field_types[cb.target.id] = cb.annotation.id
                elif isinstance(cb, ast.FunctionDef) and cb.name == "__init__":
                    for ib in ast.walk(cb):
                        if (
                            isinstance(ib, ast.AnnAssign)
                            and isinstance(ib.target, ast.Attribute)
                            and isinstance(ib.target.value, ast.Name)
                            and ib.target.value.id == "self"
                            and isinstance(ib.annotation, ast.Name)
                            and ib.annotation.id in members
                        ):
                            enum_field_types[ib.target.attr] = ib.annotation.id

    prop_helper_names: dict[str, dict[str, str]] = {}
    hoisted_props: list[ast.FunctionDef] = []
    for ename, pmap in enum_props.items():
        hmap: dict[str, str] = {}
        for pname in pmap:
            hmap[pname] = f"_enum_{ename}_{pname}"
        prop_helper_names[ename] = hmap
        vty_name = val_types[ename]
        for pname, pfn in pmap.items():
            self_arg = pfn.args.args[0].arg

            class _SelfPropRw(ast.NodeTransformer):
                def __init__(self, s_arg: str, helpers: dict[str, str]) -> None:
                    self._s = s_arg
                    self._h = helpers

                def visit_Attribute(self, node: ast.Attribute) -> ast.AST:
                    if (
                        isinstance(node.value, ast.Name)
                        and node.value.id == self._s
                        and node.attr in self._h
                    ):
                        call = ast.Call(
                            func=ast.Name(id=self._h[node.attr], ctx=ast.Load()),
                            args=[ast.Name(id=self._s, ctx=ast.Load())],
                            keywords=[],
                        )
                        return ast.copy_location(call, node)
                    return self.generic_visit(node)

            new_fn = ast.FunctionDef(
                name=hmap[pname],
                args=ast.arguments(
                    posonlyargs=[],
                    args=[ast.arg(arg=self_arg, annotation=ast.Name(id=vty_name, ctx=ast.Load()))],
                    kwonlyargs=[],
                    kw_defaults=[],
                    defaults=[],
                ),
                body=[_SelfPropRw(self_arg, hmap).visit(s) for s in pfn.body],
                decorator_list=[],
                returns=pfn.returns,
                lineno=pfn.lineno,
                col_offset=pfn.col_offset,
            )
            hoisted_props.append(new_fn)

    new_body: list[ast.stmt] = []
    for stmt in tree.body:
        if stmt in enum_cls_nodes:
            if stmt.name in enum_props:
                for hfn in hoisted_props:
                    if hfn.name.startswith(f"_enum_{stmt.name}_"):
                        new_body.append(hfn)
            continue
        if isinstance(stmt, ast.ImportFrom) and stmt.module == "enum":
            kept = [a for a in stmt.names if a.name not in ("Enum", "IntEnum", "auto")]
            if kept:
                stmt.names = kept
                new_body.append(stmt)
            continue
        new_body.append(stmt)
    tree.body = new_body

    enum_seq_consts: dict[str, str] = {}
    for st_c in tree.body:
        if (
            isinstance(st_c, ast.Assign)
            and len(st_c.targets) == 1
            and isinstance(st_c.targets[0], ast.Name)
            and isinstance(st_c.value, (ast.List, ast.Tuple))
            and st_c.value.elts
        ):
            first_e = st_c.value.elts[0]
            if (
                isinstance(first_e, ast.Attribute)
                and isinstance(first_e.value, ast.Name)
                and first_e.value.id in members
                and all(
                    isinstance(el, ast.Attribute)
                    and isinstance(el.value, ast.Name)
                    and el.value.id == first_e.value.id
                    and el.attr in members[first_e.value.id]
                    for el in st_c.value.elts
                )
            ):
                enum_seq_consts[st_c.targets[0].id] = first_e.value.id

    def _iter_enum_name(it_node: ast.expr) -> str | None:
        if isinstance(it_node, ast.Name):
            if it_node.id in members:
                return it_node.id
            if it_node.id in enum_seq_consts:
                return enum_seq_consts[it_node.id]
        if isinstance(it_node, (ast.List, ast.Tuple)) and it_node.elts:
            first_el = it_node.elts[0]
            if (
                isinstance(first_el, ast.Attribute)
                and isinstance(first_el.value, ast.Name)
                and first_el.value.id in members
                and all(
                    isinstance(el, ast.Attribute)
                    and isinstance(el.value, ast.Name)
                    and el.value.id == first_el.value.id
                    and el.attr in members[first_el.value.id]
                    for el in it_node.elts
                )
            ):
                return first_el.value.id
        return None

    used_enum_names: set[str] = set()

    class _EnumPropRewrite(ast.NodeTransformer):
        def __init__(self, local_enums: dict[str, str]) -> None:
            self._locals = local_enums

        def _enum_of(self, expr: ast.expr) -> str | None:
            if isinstance(expr, ast.Name) and expr.id in self._locals:
                return self._locals[expr.id]
            if (
                isinstance(expr, ast.Attribute)
                and isinstance(expr.value, ast.Name)
                and expr.value.id in members
                and expr.attr in members[expr.value.id]
            ):
                return expr.value.id
            if (
                isinstance(expr, ast.Subscript)
                and isinstance(expr.value, ast.Name)
                and expr.value.id in members
            ):
                return expr.value.id
            if isinstance(expr, ast.Attribute) and expr.attr in enum_field_types:
                return enum_field_types[expr.attr]
            return None

        def visit_Attribute(self, node: ast.Attribute) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            ename = self._enum_of(node.value)
            if ename is not None:
                if ename in prop_helper_names:
                    hname = prop_helper_names[ename].get(node.attr)
                    if hname is not None:
                        call = ast.Call(
                            func=ast.Name(id=hname, ctx=ast.Load()),
                            args=[node.value],
                            keywords=[],
                        )
                        return ast.copy_location(call, node)
                if node.attr == "value":
                    return node.value
                if node.attr == "name":
                    used_enum_names.add(ename)
                    call = ast.Call(
                        func=ast.Name(id=f"_enum_{ename}_name", ctx=ast.Load()),
                        args=[node.value],
                        keywords=[],
                    )
                    return ast.copy_location(call, node)
            return node

    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        local_e: dict[str, str] = {}
        for a in fn.args.args:
            if isinstance(a.annotation, ast.Name) and a.annotation.id in members:
                local_e[a.arg] = a.annotation.id
        for st in ast.walk(fn):
            if (
                isinstance(st, ast.AnnAssign)
                and isinstance(st.target, ast.Name)
                and isinstance(st.annotation, ast.Name)
                and st.annotation.id in members
            ):
                local_e[st.target.id] = st.annotation.id
            elif isinstance(st, ast.For):
                it_n = st.iter
                if (
                    isinstance(it_n, ast.Call)
                    and isinstance(it_n.func, ast.Name)
                    and it_n.func.id == "enumerate"
                    and it_n.args
                    and isinstance(st.target, ast.Tuple)
                    and len(st.target.elts) == 2
                    and isinstance(st.target.elts[1], ast.Name)
                ):
                    en = _iter_enum_name(it_n.args[0])
                    if en is not None:
                        local_e[st.target.elts[1].id] = en
                elif isinstance(st.target, ast.Name):
                    en = _iter_enum_name(it_n)
                    if en is not None:
                        local_e[st.target.id] = en
            elif isinstance(st, ast.comprehension) and isinstance(st.target, ast.Name):
                en = _iter_enum_name(st.iter)
                if en is not None:
                    local_e[st.target.id] = en
        prw = _EnumPropRewrite(local_e)
        fn.body = [prw.visit(s) for s in fn.body]

    def _insert_after_header(fn_node: ast.FunctionDef) -> None:
        ast.fix_missing_locations(fn_node)
        ins_idx = 0
        while ins_idx < len(tree.body):
            top_st = tree.body[ins_idx]
            is_doc = (
                ins_idx == 0
                and isinstance(top_st, ast.Expr)
                and isinstance(top_st.value, ast.Constant)
                and isinstance(top_st.value.value, str)
            )
            is_future = isinstance(top_st, ast.ImportFrom) and top_st.module == "__future__"
            if is_doc or is_future:
                ins_idx += 1
            else:
                break
        tree.body.insert(ins_idx, fn_node)

    for ename in sorted(used_enum_names):
        name_body: list[ast.stmt] = []
        for mname, mval in members[ename].items():
            name_body.append(
                ast.If(
                    test=ast.Compare(
                        left=ast.Name(id="_ev", ctx=ast.Load()),
                        ops=[ast.Eq()],
                        comparators=[ast.Constant(value=mval)],
                    ),
                    body=[ast.Return(value=ast.Constant(value=mname))],
                    orelse=[],
                )
            )
        name_body.append(ast.Return(value=ast.Constant(value="")))
        nfn = ast.FunctionDef(
            name=f"_enum_{ename}_name",
            args=ast.arguments(
                posonlyargs=[],
                args=[ast.arg(arg="_ev", annotation=ast.Name(id=val_types[ename], ctx=ast.Load()))],
                kwonlyargs=[],
                kw_defaults=[],
                defaults=[],
            ),
            body=name_body,
            decorator_list=[],
            returns=ast.Name(id="str", ctx=ast.Load()),
        )
        _insert_after_header(nfn)

    used_enum_by_name: set[str] = set()

    class _EnumSubscriptRewrite(ast.NodeTransformer):
        def visit_arg(self, node: ast.arg) -> ast.AST:
            return node

        def visit_AnnAssign(self, node: ast.AnnAssign) -> ast.AST:
            if node.value is not None:
                node.value = self.visit(node.value)
            return node

        def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
            node.decorator_list = [self.visit(d) for d in node.decorator_list]
            node.args.defaults = [self.visit(d) for d in node.args.defaults]
            node.args.kw_defaults = [
                self.visit(d) if d is not None else None for d in node.args.kw_defaults
            ]
            node.body = [self.visit(s) for s in node.body]
            return node

        def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if (
                isinstance(node.value, ast.Name)
                and node.value.id in members
                and isinstance(node.ctx, ast.Load)
            ):
                ename = node.value.id
                used_enum_by_name.add(ename)
                call = ast.Call(
                    func=ast.Name(id=f"_enum_{ename}_by_name", ctx=ast.Load()),
                    args=[node.slice],
                    keywords=[],
                )
                return ast.copy_location(call, node)
            return node

    class _EnumValRewrite(ast.NodeTransformer):
        def visit_Attribute(self, node: ast.Attribute) -> ast.AST:
            if (
                isinstance(node.value, ast.Name)
                and node.value.id in members
                and node.attr in members[node.value.id]
            ):
                return ast.copy_location(
                    ast.Constant(value=members[node.value.id][node.attr]), node
                )
            return self.generic_visit(node)

    class _EnumTypeRewrite(ast.NodeTransformer):
        def visit_Name(self, node: ast.Name) -> ast.AST:
            if node.id in val_types:
                return ast.copy_location(ast.Name(id=val_types[node.id], ctx=node.ctx), node)
            return node

    class _EnumIterRewrite(ast.NodeTransformer):
        def _members_list(self, ename: str, loc: ast.AST) -> ast.List:
            return ast.copy_location(
                ast.List(
                    elts=[ast.Constant(value=v) for v in members[ename].values()],
                    ctx=ast.Load(),
                ),
                loc,
            )

        def visit_For(self, node: ast.For) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if isinstance(node.iter, ast.Name) and node.iter.id in members:
                node.iter = self._members_list(node.iter.id, node.iter)
            return node

        def visit_comprehension(self, node: ast.comprehension) -> ast.comprehension:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if isinstance(node.iter, ast.Name) and node.iter.id in members:
                node.iter = self._members_list(node.iter.id, node.iter)
            return node

        def visit_Call(self, node: ast.Call) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if (
                isinstance(node.func, ast.Name)
                and node.func.id in ("list", "tuple", "set", "len")
                and len(node.args) == 1
                and isinstance(node.args[0], ast.Name)
                and node.args[0].id in members
            ):
                node.args[0] = self._members_list(node.args[0].id, node.args[0])
            return node

    val_rw = _EnumValRewrite()
    sub_rw = _EnumSubscriptRewrite()
    iter_rw = _EnumIterRewrite()
    ty_rw = _EnumTypeRewrite()
    val_rw.visit(tree)
    sub_rw.visit(tree)
    iter_rw.visit(tree)
    for ename in sorted(used_enum_by_name):
        by_name_body: list[ast.stmt] = []
        for mname, mval in members[ename].items():
            by_name_body.append(
                ast.If(
                    test=ast.Compare(
                        left=ast.Name(id="_ek", ctx=ast.Load()),
                        ops=[ast.Eq()],
                        comparators=[ast.Constant(value=mname)],
                    ),
                    body=[ast.Return(value=ast.Constant(value=mval))],
                    orelse=[],
                )
            )
        by_name_body.append(
            ast.Raise(
                exc=ast.Call(
                    func=ast.Name(id="KeyError", ctx=ast.Load()),
                    args=[ast.Name(id="_ek", ctx=ast.Load())],
                    keywords=[],
                ),
                cause=None,
            )
        )
        bfn = ast.FunctionDef(
            name=f"_enum_{ename}_by_name",
            args=ast.arguments(
                posonlyargs=[],
                args=[ast.arg(arg="_ek", annotation=ast.Name(id="str", ctx=ast.Load()))],
                kwonlyargs=[],
                kw_defaults=[],
                defaults=[],
            ),
            body=by_name_body,
            decorator_list=[],
            returns=ast.Name(id=val_types[ename], ctx=ast.Load()),
        )
        _insert_after_header(bfn)
    for node in ast.walk(tree):
        if isinstance(node, (ast.arg, ast.AnnAssign)) and node.annotation is not None:
            node.annotation = ty_rw.visit(node.annotation)
        elif isinstance(node, ast.FunctionDef) and node.returns is not None:
            node.returns = ty_rw.visit(node.returns)


def _rewrite_pygame_type_aliases(tree: ast.Module) -> None:
    """Replace pygame type-only aliases (e.g. `pygame.key.ScancodeWrapper`) in annotations."""

    class _AliasRewrite(ast.NodeTransformer):
        def visit_Attribute(self, node: ast.Attribute) -> ast.AST:
            if (
                node.attr == "ScancodeWrapper"
                and isinstance(node.value, ast.Attribute)
                and node.value.attr == "key"
                and isinstance(node.value.value, ast.Name)
                and node.value.value.id == "pygame"
            ):
                sub = ast.Subscript(
                    value=ast.Name(id="list", ctx=ast.Load()),
                    slice=ast.Name(id="bool", ctx=ast.Load()),
                    ctx=ast.Load(),
                )
                return ast.copy_location(sub, node)
            return self.generic_visit(node)

    rw = _AliasRewrite()
    for node in ast.walk(tree):
        if isinstance(node, (ast.arg, ast.AnnAssign)) and node.annotation is not None:
            node.annotation = rw.visit(node.annotation)
        elif isinstance(node, ast.FunctionDef) and node.returns is not None:
            node.returns = rw.visit(node.returns)


def _rewrite_compat_except_types(tree: ast.Module) -> None:
    """Normalize compat stdlib/GUI exception types without downgrading native exceptions."""
    from pyfasmc.frontend.parser import _SUPPORTED_EXC_NAMES

    known_exc = _SUPPORTED_EXC_NAMES

    compat_mangled_exc = {
        "mod_requests__exceptions__RequestException",
        "mod_requests__exceptions__ConnectionError",
        "mod_requests__exceptions__Timeout",
        "mod_requests__exceptions__HTTPError",
        "mod_urllib__error__URLError",
        "mod_urllib__error__HTTPError",
        "mod_tkinter__TclError",
    }

    def _is_pg_error(node: ast.expr) -> bool:
        return (
            isinstance(node, ast.Attribute)
            and node.attr == "error"
            and isinstance(node.value, ast.Name)
            and node.value.id == "pygame"
        )

    def _is_compat_exc(node: ast.expr) -> bool:
        if isinstance(node, ast.Name) and node.id in compat_mangled_exc:
            return True
        return _is_pg_error(node)

    for node in ast.walk(tree):
        if not isinstance(node, ast.ExceptHandler) or node.type is None:
            continue
        if isinstance(node.type, ast.Tuple):
            kept: list[ast.expr] = []
            seen_names: set[str] = set()
            changed = False
            for elt in node.type.elts:
                if _is_compat_exc(elt):
                    changed = True
                elif isinstance(elt, ast.Name):
                    if elt.id not in seen_names:
                        seen_names.add(elt.id)
                        kept.append(elt)
                    else:
                        changed = True
                else:
                    kept.append(elt)
            if not changed:
                continue
            if not kept:
                node.type = ast.copy_location(
                    ast.Name(id="Exception", ctx=ast.Load()), node.type
                )
            elif len(kept) == 1:
                node.type = kept[0]
            else:
                node.type = ast.copy_location(ast.Tuple(elts=kept, ctx=ast.Load()), node.type)
        elif _is_compat_exc(node.type) and (
            _is_pg_error(node.type)
            or (isinstance(node.type, ast.Name) and node.type.id not in known_exc)
        ):
            node.type = ast.copy_location(
                ast.Name(id="Exception", ctx=ast.Load()), node.type
            )


def _hoist_class_list_constants(tree: ast.Module) -> None:
    """Hoist read-only class-level list constants (`Cls.ITEMS = [...]`) to module globals."""
    new_body: list[ast.stmt] = []
    cls_repls: list[tuple[str, dict[str, str]]] = []
    for stmt in tree.body:
        if not isinstance(stmt, ast.ClassDef):
            new_body.append(stmt)
            continue
        hoisted: dict[str, str] = {}
        kept_body: list[ast.stmt] = []
        for b in stmt.body:
            if (
                isinstance(b, ast.Assign)
                and len(b.targets) == 1
                and isinstance(b.targets[0], ast.Name)
                and isinstance(b.value, ast.List)
                and all(
                    isinstance(e, (ast.Constant, ast.Tuple))
                    for e in b.value.elts
                )
            ):
                attr_name = b.targets[0].id
                g_name = f"_{stmt.name}_{attr_name}"
                hoisted[attr_name] = g_name
                g_assign = ast.Assign(
                    targets=[ast.Name(id=g_name, ctx=ast.Store())],
                    value=b.value,
                )
                ast.copy_location(g_assign, b)
                new_body.append(g_assign)
            else:
                kept_body.append(b)
        if hoisted:
            stmt.body = kept_body if kept_body else [ast.Pass()]
            shadowed: set[str] = set()
            for mem in stmt.body:
                if isinstance(mem, ast.FunctionDef) and mem.args.args:
                    s_nm = mem.args.args[0].arg
                    for sub in ast.walk(mem):
                        if (
                            isinstance(sub, ast.Attribute)
                            and isinstance(sub.ctx, ast.Store)
                            and isinstance(sub.value, ast.Name)
                            and sub.value.id == s_nm
                        ):
                            shadowed.add(sub.attr)

            class _AttrToGlobal(ast.NodeTransformer):
                def __init__(
                    self, mapping: dict[str, str], cls_name: str, shad: set[str]
                ) -> None:
                    self._mapping = mapping
                    self._cls_name = cls_name
                    self._shad = shad

                def visit_Attribute(self, node: ast.Attribute) -> ast.AST:
                    if (
                        isinstance(node.ctx, ast.Load)
                        and node.attr in self._mapping
                        and isinstance(node.value, ast.Name)
                        and (
                            node.value.id in ("cls", self._cls_name)
                            or (node.value.id == "self" and node.attr not in self._shad)
                        )
                    ):
                        return ast.copy_location(
                            ast.Name(id=self._mapping[node.attr], ctx=ast.Load()), node
                        )
                    return self.generic_visit(node)

            rw = _AttrToGlobal(hoisted, stmt.name, shadowed)
            stmt.body = [rw.visit(b) for b in stmt.body]
            cls_repls.append((stmt.name, hoisted))
        new_body.append(stmt)
    tree.body = new_body
    if cls_repls:
        ext_map: dict[tuple[str, str], str] = {
            (cname, aname): gname
            for cname, hmap in cls_repls
            for aname, gname in hmap.items()
        }
        all_cls_names: set[str] = {
            st.name for st in tree.body if isinstance(st, ast.ClassDef)
        }
        hoisted_cls_names: set[str] = {cname for cname, _ in cls_repls}
        # Map `(owner_cls, field_name) -> target_cls` from `self.<field> = <TargetCls>(...)`.
        inst_field_cls: dict[tuple[str, str], str] = {}
        for st in tree.body:
            if not isinstance(st, ast.ClassDef):
                continue
            for nd in ast.walk(st):
                if (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Attribute)
                    and isinstance(nd.targets[0].value, ast.Name)
                    and nd.targets[0].value.id == "self"
                    and isinstance(nd.value, ast.Call)
                    and isinstance(nd.value.func, ast.Name)
                    and nd.value.func.id in hoisted_cls_names
                ):
                    inst_field_cls[(st.name, nd.targets[0].attr)] = nd.value.func.id

        class _ExtClsAttrRw(ast.NodeTransformer):
            def __init__(self) -> None:
                self._cur_cls: str | None = None
                self._local_cls: dict[str, str] = {}

            def visit_ClassDef(self, node: ast.ClassDef) -> ast.AST:
                prev = self._cur_cls
                self._cur_cls = node.name
                self.generic_visit(node)
                self._cur_cls = prev
                return node

            def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
                prev_loc = self._local_cls
                lmap: dict[str, str] = {}
                for sub in ast.walk(node):
                    if (
                        isinstance(sub, ast.Assign)
                        and len(sub.targets) == 1
                        and isinstance(sub.targets[0], ast.Name)
                        and isinstance(sub.value, ast.Call)
                        and isinstance(sub.value.func, ast.Name)
                        and sub.value.func.id in all_cls_names
                    ):
                        lmap[sub.targets[0].id] = sub.value.func.id
                self._local_cls = lmap
                self.generic_visit(node)
                self._local_cls = prev_loc
                return node

            def visit_Attribute(self, node: ast.Attribute) -> ast.AST:
                if isinstance(node.ctx, ast.Load):
                    if isinstance(node.value, ast.Name):
                        if (node.value.id, node.attr) in ext_map:
                            return ast.copy_location(
                                ast.Name(id=ext_map[(node.value.id, node.attr)], ctx=ast.Load()),
                                node,
                            )
                        l_cls = self._local_cls.get(node.value.id)
                        if l_cls is not None and (l_cls, node.attr) in ext_map:
                            return ast.copy_location(
                                ast.Name(id=ext_map[(l_cls, node.attr)], ctx=ast.Load()),
                                node,
                            )
                    if (
                        isinstance(node.value, ast.Attribute)
                        and isinstance(node.value.value, ast.Name)
                    ):
                        owner_cls = (
                            self._cur_cls
                            if node.value.value.id == "self"
                            else self._local_cls.get(node.value.value.id)
                        )
                        if owner_cls is not None:
                            tgt_cls = inst_field_cls.get((owner_cls, node.value.attr))
                            if tgt_cls is not None and (tgt_cls, node.attr) in ext_map:
                                return ast.copy_location(
                                    ast.Name(id=ext_map[(tgt_cls, node.attr)], ctx=ast.Load()),
                                    node,
                                )
                return self.generic_visit(node)

        ext_rw = _ExtClsAttrRw()
        tree.body = [ext_rw.visit(st) for st in tree.body]


def _inline_const_dict_param_defaults(tree: ast.Module) -> None:
    """Inline `PARAM = CONST_DICT["key"]` default expressions when value is a literal."""

    def _is_lit(e: ast.expr) -> bool:
        if isinstance(e, ast.Constant):
            return True
        if isinstance(e, ast.UnaryOp) and isinstance(e.op, (ast.USub, ast.UAdd)):
            return _is_lit(e.operand)
        if isinstance(e, ast.Tuple):
            return all(_is_lit(x) for x in e.elts)
        return False

    dict_consts: dict[str, dict[str, ast.expr]] = {}
    for st in tree.body:
        val_node: ast.expr | None = None
        name = ""
        if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(
            st.targets[0], ast.Name
        ):
            name = st.targets[0].id
            val_node = st.value
        elif isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name):
            name = st.target.id
            val_node = st.value
        if isinstance(val_node, ast.Dict) and name:
            entries: dict[str, ast.expr] = {}
            for k, v in zip(val_node.keys, val_node.values, strict=True):
                if (
                    isinstance(k, ast.Constant)
                    and isinstance(k.value, str)
                    and v is not None
                    and _is_lit(v)
                ):
                    entries[k.value] = v
            if entries:
                dict_consts[name] = entries
    if not dict_consts:
        return
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            for i, dnode in enumerate(node.args.defaults):
                if (
                    isinstance(dnode, ast.Subscript)
                    and isinstance(dnode.value, ast.Name)
                    and dnode.value.id in dict_consts
                    and isinstance(dnode.slice, ast.Constant)
                    and isinstance(dnode.slice.value, str)
                    and dnode.slice.value in dict_consts[dnode.value.id]
                ):
                    rep = copy.deepcopy(dict_consts[dnode.value.id][dnode.slice.value])
                    ast.copy_location(rep, dnode)
                    node.args.defaults[i] = rep


def _widen_rgb_rgba_color_locals(tree: ast.Module) -> None:
    """Widen local color vars passed to `pygame.draw.*` or color kwargs from RGB to RGBA."""
    rgb_consts: set[str] = set()
    for st in tree.body:
        if (
            isinstance(st, ast.Assign)
            and len(st.targets) == 1
            and isinstance(st.targets[0], ast.Name)
            and isinstance(st.value, ast.Tuple)
            and len(st.value.elts) == 3
            and all(
                isinstance(e, ast.Constant) and type(e.value) is int for e in st.value.elts
            )
        ):
            rgb_consts.add(st.targets[0].id)

    def _has_rgba_tup(expr: ast.expr) -> bool:
        if isinstance(expr, ast.Tuple) and len(expr.elts) == 4:
            return True
        if isinstance(expr, ast.IfExp):
            return _has_rgba_tup(expr.body) or _has_rgba_tup(expr.orelse)
        return False

    def _all_rgb_or_rgba(expr: ast.expr) -> bool:
        if isinstance(expr, ast.Tuple) and len(expr.elts) in (3, 4):
            return True
        if isinstance(expr, ast.Name) and expr.id in rgb_consts:
            return True
        if isinstance(expr, ast.IfExp):
            return _all_rgb_or_rgba(expr.body) and _all_rgb_or_rgba(expr.orelse)
        return False

    def _widen_expr(expr: ast.expr) -> ast.expr:
        if isinstance(expr, ast.IfExp):
            expr.body = _widen_expr(expr.body)
            expr.orelse = _widen_expr(expr.orelse)
            return expr
        if isinstance(expr, ast.Tuple) and len(expr.elts) == 3:
            expr.elts = [*expr.elts, ast.copy_location(ast.Constant(value=255), expr)]
            return expr
        if isinstance(expr, ast.Name) and expr.id in rgb_consts:
            return ast.copy_location(
                ast.Tuple(
                    elts=[
                        ast.Starred(value=expr, ctx=ast.Load()),
                        ast.Constant(value=255),
                    ],
                    ctx=ast.Load(),
                ),
                expr,
            )
        return expr

    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        params = {a.arg for a in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs)}
        draw_colors: set[str] = set()
        unsafe: set[str] = set(params)
        assigns_by_name: dict[str, list[ast.Assign]] = {}
        for nd in ast.walk(fn):
            if isinstance(nd, ast.AnnAssign) and isinstance(nd.target, ast.Name):
                unsafe.add(nd.target.id)
            elif isinstance(nd, ast.Call):
                if (
                    isinstance(nd.func, ast.Attribute)
                    and isinstance(nd.func.value, ast.Attribute)
                    and nd.func.value.attr == "draw"
                    and isinstance(nd.func.value.value, ast.Name)
                    and nd.func.value.value.id == "pygame"
                ):
                    c_arg: ast.expr | None = nd.args[1] if len(nd.args) >= 2 else None
                    if c_arg is None:
                        for kw in nd.keywords:
                            if kw.arg == "color":
                                c_arg = kw.value
                                break
                    if isinstance(c_arg, ast.Name):
                        draw_colors.add(c_arg.id)
                for kw in nd.keywords:
                    if (
                        kw.arg in ("color", "border_color", "fill_color", "bg_color")
                        and isinstance(kw.value, ast.Name)
                    ):
                        draw_colors.add(kw.value.id)
                if (
                    isinstance(nd.func, ast.Name)
                    and nd.func.id == "len"
                    and len(nd.args) == 1
                    and isinstance(nd.args[0], ast.Name)
                ):
                    unsafe.add(nd.args[0].id)
            elif isinstance(nd, ast.Subscript) and isinstance(nd.value, ast.Name):
                unsafe.add(nd.value.id)
            elif (
                isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Name)
            ):
                assigns_by_name.setdefault(nd.targets[0].id, []).append(nd)
        for nm in draw_colors - unsafe:
            stmts = assigns_by_name.get(nm)
            if not stmts:
                continue
            if any(_has_rgba_tup(s.value) for s in stmts) and all(
                _all_rgb_or_rgba(s.value) for s in stmts
            ):
                for s in stmts:
                    s.value = _widen_expr(s.value)


def _is_rgb_tuple_ann(ann: ast.expr | None) -> bool:
    return (
        isinstance(ann, ast.Subscript)
        and isinstance(ann.value, ast.Name)
        and ann.value.id in ("Tuple", "tuple")
        and isinstance(ann.slice, ast.Tuple)
        and len(ann.slice.elts) == 3
        and all(isinstance(e, ast.Name) and e.id == "int" for e in ann.slice.elts)
    )


def _is_rgba_call_arg(expr: ast.expr) -> bool:
    if isinstance(expr, ast.Tuple):
        if len(expr.elts) == 4 and not any(isinstance(e, ast.Starred) for e in expr.elts):
            return True
        if len(expr.elts) == 2 and isinstance(expr.elts[0], ast.Starred):
            return True
    return False


def _widen_rgb_rgba_color_params(tree: ast.Module) -> None:
    """Widen `color: Tuple[int, int, int]` params to RGBA when called with 4-tuples."""
    class_of_fn: dict[int, ast.ClassDef] = {}
    is_static_fn: dict[int, bool] = {}
    for cls in ast.walk(tree):
        if isinstance(cls, ast.ClassDef):
            for st in cls.body:
                if isinstance(st, ast.FunctionDef):
                    class_of_fn[id(st)] = cls
                    is_static_fn[id(st)] = any(
                        isinstance(d, ast.Name) and d.id == "staticmethod"
                        for d in st.decorator_list
                    )

    calls_by_name: dict[str, list[tuple[ast.Call, bool]]] = {}
    for nd in ast.walk(tree):
        if not isinstance(nd, ast.Call):
            continue
        if isinstance(nd.func, ast.Name):
            calls_by_name.setdefault(nd.func.id, []).append((nd, False))
        elif isinstance(nd.func, ast.Attribute):
            calls_by_name.setdefault(nd.func.attr, []).append((nd, True))

    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        # Only inspect functions that actually draw with pygame.draw.*
        uses_draw = any(
            isinstance(nd, ast.Attribute)
            and nd.attr == "draw"
            and isinstance(nd.value, ast.Name)
            and nd.value.id == "pygame"
            for nd in ast.walk(fn)
        )
        if not uses_draw:
            continue
        in_cls = id(fn) in class_of_fn
        is_static = is_static_fn.get(id(fn), False)
        sites = calls_by_name.get(fn.name, [])
        if not sites:
            continue
        all_args = (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs)
        pos_count = len(fn.args.posonlyargs) + len(fn.args.args)
        for idx, arg in enumerate(all_args):
            if not _is_rgb_tuple_ann(arg.annotation):
                continue
            # Ensure param is only passed directly to pygame.draw.* (no len/subscript/starred/ret).
            safe = True
            used_in_draw = False
            draw_arg_ids: set[int] = set()
            for nd in ast.walk(fn):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Attribute)
                    and isinstance(nd.func.value, ast.Attribute)
                    and nd.func.value.attr == "draw"
                    and isinstance(nd.func.value.value, ast.Name)
                    and nd.func.value.value.id == "pygame"
                ):
                    c_arg: ast.expr | None = nd.args[1] if len(nd.args) >= 2 else None
                    if c_arg is None:
                        for kw in nd.keywords:
                            if kw.arg == "color":
                                c_arg = kw.value
                                break
                    if isinstance(c_arg, ast.Name) and c_arg.id == arg.arg:
                        draw_arg_ids.add(id(c_arg))
                        used_in_draw = True
            if not used_in_draw:
                continue
            for nd in ast.walk(fn):
                if (
                    isinstance(nd, ast.Name)
                    and nd.id == arg.arg
                    and isinstance(nd.ctx, ast.Load)
                    and id(nd) not in draw_arg_ids
                ):
                    safe = False
                    break
            if not safe:
                continue
            call_pos = idx - 1 if (in_cls and not is_static) else idx
            if call_pos < 0:
                continue
            has_rgba = False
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
                if arg_expr is not None and _is_rgba_call_arg(arg_expr):
                    has_rgba = True
                    break
            if has_rgba and arg.annotation is not None:
                rgba_ann = ast.Subscript(
                    value=ast.Name(id="tuple", ctx=ast.Load()),
                    slice=ast.Tuple(
                        elts=[ast.Name(id="int", ctx=ast.Load()) for _ in range(4)],
                        ctx=ast.Load(),
                    ),
                    ctx=ast.Load(),
                )
                arg.annotation = ast.copy_location(rgba_ann, arg.annotation)


def _rewrite_pygame_font_none(tree: ast.Module) -> None:
    """Rewrite `pygame.font.{Font,SysFont}(None, size)` to use `"Arial"`."""
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and node.args
            and isinstance(node.args[0], ast.Constant)
            and node.args[0].value is None
            and isinstance(node.func, ast.Attribute)
            and node.func.attr in ("Font", "SysFont")
            and isinstance(node.func.value, ast.Attribute)
            and node.func.value.attr == "font"
            and isinstance(node.func.value.value, ast.Name)
            and node.func.value.value.id == "pygame"
        ):
            node.args[0] = ast.copy_location(ast.Constant(value="Arial"), node.args[0])


def _rewrite_comp_tuple_iters(tree: ast.Module) -> None:
    """Rewrite tuple literal iterables in comprehensions and `random.choice(...)` to lists."""
    for node in ast.walk(tree):
        if isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            for gen in node.generators:
                if isinstance(gen.iter, ast.Tuple):
                    gen.iter = ast.copy_location(
                        ast.List(elts=gen.iter.elts, ctx=ast.Load()), gen.iter
                    )
        elif (
            isinstance(node, ast.Call)
            and len(node.args) == 1
            and isinstance(node.args[0], ast.Tuple)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "choice"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "random"
        ):
            node.args[0] = ast.copy_location(
                ast.List(elts=node.args[0].elts, ctx=ast.Load()), node.args[0]
            )


def _rewrite_list_range(tree: ast.Module) -> None:
    """Rewrite `list(range(...))` calls to `[__i for __i in range(...)]`."""

    class _ListRange(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if (
                isinstance(node.func, ast.Name)
                and node.func.id == "list"
                and len(node.args) == 1
                and not node.keywords
                and isinstance(node.args[0], ast.Call)
                and isinstance(node.args[0].func, ast.Name)
                and node.args[0].func.id == "range"
            ):
                comp = ast.ListComp(
                    elt=ast.Name(id="_rng_i", ctx=ast.Load()),
                    generators=[
                        ast.comprehension(
                            target=ast.Name(id="_rng_i", ctx=ast.Store()),
                            iter=node.args[0],
                            ifs=[],
                            is_async=0,
                        )
                    ],
                )
                return ast.copy_location(comp, node)
            return node

    _ListRange().visit(tree)


def _unroll_lambda_tuple_loops(tree: ast.Module) -> None:
    """Unroll `items = [(k, lambda: ...), ...]; for a, b in items: ...` and `for x in [c, ...]`."""

    class _PairSub(ast.NodeTransformer):
        def __init__(self, a_id: str, b_id: str, a_e: ast.expr, b_e: ast.expr) -> None:
            self._a_id = a_id
            self._b_id = b_id
            self._a_e = a_e
            self._b_e = b_e

        def visit_Name(self, n: ast.Name) -> ast.AST:
            if isinstance(n.ctx, ast.Load):
                if n.id == self._a_id:
                    return ast.copy_location(copy.deepcopy(self._a_e), n)
                if n.id == self._b_id:
                    return ast.copy_location(copy.deepcopy(self._b_e), n)
            return n

    class _ConstCapSub(ast.NodeTransformer):
        def __init__(self, v_id: str, v_e: ast.expr) -> None:
            self._v_id = v_id
            self._v_e = v_e

        def visit_Lambda(self, node: ast.Lambda) -> ast.AST:
            if (
                len(node.args.args) == 1
                and len(node.args.defaults) == 1
                and isinstance(node.args.defaults[0], ast.Name)
                and node.args.defaults[0].id == self._v_id
            ):
                p_nm = node.args.args[0].arg
                body_rw = _ConstCapSub(p_nm, self._v_e).visit(node.body)
                assert isinstance(body_rw, ast.expr)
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
                        body=body_rw,
                    ),
                    node,
                )
            return self.generic_visit(node)

        def visit_Name(self, n: ast.Name) -> ast.AST:
            if isinstance(n.ctx, ast.Load) and n.id == self._v_id:
                return ast.copy_location(copy.deepcopy(self._v_e), n)
            return n

    def _rewrite_body(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        idx = 0
        while idx < len(stmts):
            st = stmts[idx]
            if isinstance(st, (ast.FunctionDef, ast.ClassDef)):
                st.body = _rewrite_body(st.body)
                out.append(st)
                idx += 1
                continue
            if (
                isinstance(st, ast.For)
                and isinstance(st.target, ast.Name)
                and isinstance(st.iter, ast.List)
                and 0 < len(st.iter.elts) <= 16
                and not st.orelse
                and all(
                    isinstance(el, ast.Constant) and isinstance(el.value, (int, str, float))
                    for el in st.iter.elts
                )
                and any(
                    isinstance(nd, ast.Lambda)
                    and len(nd.args.defaults) == 1
                    and isinstance(nd.args.defaults[0], ast.Name)
                    and nd.args.defaults[0].id == st.target.id
                    for nd in ast.walk(st)
                )
            ):
                var_id = st.target.id
                for el in st.iter.elts:
                    sub_c = _ConstCapSub(var_id, el)
                    for b_st in st.body:
                        rew = sub_c.visit(copy.deepcopy(b_st))
                        assert isinstance(rew, ast.stmt)
                        out.append(rew)
                idx += 1
                continue
            if (
                idx + 1 < len(stmts)
                and isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Name)
                and isinstance(st.value, ast.List)
                and 0 < len(st.value.elts) <= 16
                and all(isinstance(el, ast.Tuple) and len(el.elts) == 2 for el in st.value.elts)
            ):
                all_lam = all(
                    isinstance(el, ast.Tuple) and isinstance(el.elts[1], ast.Lambda)
                    for el in st.value.elts
                )
                all_const_list = all(
                    isinstance(el, ast.Tuple)
                    and isinstance(el.elts[0], ast.Constant)
                    and isinstance(el.elts[1], ast.List)
                    and all(isinstance(x, ast.Constant) for x in el.elts[1].elts)
                    for el in st.value.elts
                )
                lst_name = st.targets[0].id
                nxt = stmts[idx + 1]
                is_rev = (
                    isinstance(nxt, ast.For)
                    and isinstance(nxt.iter, ast.Call)
                    and isinstance(nxt.iter.func, ast.Name)
                    and nxt.iter.func.id == "reversed"
                    and len(nxt.iter.args) == 1
                    and not nxt.iter.keywords
                    and isinstance(nxt.iter.args[0], ast.Name)
                    and nxt.iter.args[0].id == lst_name
                )
                is_direct = (
                    isinstance(nxt, ast.For)
                    and isinstance(nxt.iter, ast.Name)
                    and nxt.iter.id == lst_name
                )
                if (
                    (all_lam or all_const_list)
                    and isinstance(nxt, ast.For)
                    and (is_direct or is_rev)
                    and isinstance(nxt.target, ast.Tuple)
                    and len(nxt.target.elts) == 2
                    and isinstance(nxt.target.elts[0], ast.Name)
                    and isinstance(nxt.target.elts[1], ast.Name)
                    and not nxt.orelse
                ):
                    v0 = nxt.target.elts[0].id
                    v1 = nxt.target.elts[1].id
                    if all_const_list and not any(
                        isinstance(nd, ast.Lambda)
                        and len(nd.args.args) == 2
                        and len(nd.args.defaults) == 1
                        and isinstance(nd.args.defaults[0], ast.Name)
                        and nd.args.defaults[0].id == v1
                        for nd in ast.walk(nxt)
                    ):
                        out.append(st)
                        idx += 1
                        continue
                    elems = list(reversed(st.value.elts)) if is_rev else st.value.elts

                    class _BindPairRw(ast.NodeTransformer):
                        def __init__(
                            self, a_id: str, b_id: str, a_e: ast.expr, b_e: ast.expr
                        ) -> None:
                            self._a_id = a_id
                            self._b_id = b_id
                            self._a_e = a_e
                            self._b_e = b_e

                        def visit_Lambda(self, node: ast.Lambda) -> ast.AST:
                            if (
                                len(node.args.args) == 2
                                and len(node.args.defaults) == 1
                                and isinstance(node.args.defaults[0], ast.Name)
                                and node.args.defaults[0].id == self._b_id
                            ):
                                cap_p = node.args.args[1].arg
                                ev_p = node.args.args[0]
                                b_rw = _ConstCapSub(cap_p, self._b_e).visit(
                                    copy.deepcopy(node.body)
                                )
                                assert isinstance(b_rw, ast.expr)
                                return ast.copy_location(
                                    ast.Lambda(
                                        args=ast.arguments(
                                            posonlyargs=[],
                                            args=[ev_p],
                                            vararg=None,
                                            kwonlyargs=[],
                                            kw_defaults=[],
                                            kwarg=None,
                                            defaults=[],
                                        ),
                                        body=b_rw,
                                    ),
                                    node,
                                )
                            return self.generic_visit(node)

                        def visit_Name(self, n: ast.Name) -> ast.AST:
                            if isinstance(n.ctx, ast.Load):
                                if n.id == self._a_id:
                                    return ast.copy_location(copy.deepcopy(self._a_e), n)
                                if n.id == self._b_id:
                                    return ast.copy_location(copy.deepcopy(self._b_e), n)
                            return n

                    for el in elems:
                        assert isinstance(el, ast.Tuple)
                        sub_rw: ast.NodeTransformer = (
                            _PairSub(v0, v1, el.elts[0], el.elts[1])
                            if all_lam
                            else _BindPairRw(v0, v1, el.elts[0], el.elts[1])
                        )
                        for b_st in nxt.body:
                            rew = sub_rw.visit(copy.deepcopy(b_st))
                            assert isinstance(rew, ast.stmt)
                            out.append(rew)
                    idx += 2
                    continue
            out.append(st)
            idx += 1
        return out

    tree.body = _rewrite_body(tree.body)
    ast.fix_missing_locations(tree)


def _lower_canvas_kwargs_helpers(tree: ast.Module) -> None:
    """Specialize `def f(..., **kwargs): return canvas.create_polygon(pts, ..., **kwargs)`."""
    kw_defaults: dict[str, tuple[str, ast.expr]] = {
        "fill": ("str", ast.Constant(value="")),
        "outline": ("str", ast.Constant(value="")),
        "width": ("float", ast.Constant(value=1.0)),
        "smooth": ("bool", ast.Constant(value=False)),
        "tags": ("str", ast.Constant(value="")),
    }
    rewritten: set[str] = set()
    for st in tree.body:
        if (
            not isinstance(st, ast.FunctionDef)
            or st.args.kwarg is None
            or st.args.vararg is not None
        ):
            continue
        kw_name = st.args.kwarg.arg
        if not st.body or not isinstance(st.body[-1], ast.Return):
            continue
        ret_val = st.body[-1].value
        if (
            not isinstance(ret_val, ast.Call)
            or not isinstance(ret_val.func, ast.Attribute)
            or ret_val.func.attr != "create_polygon"
            or len(ret_val.args) != 1
        ):
            continue
        has_fwd = any(
            k.arg is None and isinstance(k.value, ast.Name) and k.value.id == kw_name
            for k in ret_val.keywords
        )
        if not has_fwd:
            continue
        used_kws: list[str] = []
        for nd in ast.walk(tree):
            if (
                isinstance(nd, ast.Call)
                and isinstance(nd.func, ast.Name)
                and nd.func.id == st.name
            ):
                for kw in nd.keywords:
                    if kw.arg is not None and kw.arg in kw_defaults and kw.arg not in used_kws:
                        used_kws.append(kw.arg)
        st.args.kwarg = None
        for k_nm in used_kws:
            ty_nm, def_expr = kw_defaults[k_nm]
            st.args.args.append(
                ast.arg(arg=k_nm, annotation=ast.Name(id=ty_nm, ctx=ast.Load()))
            )
            st.args.defaults.append(copy.deepcopy(def_expr))
        new_kws = [
            k
            for k in ret_val.keywords
            if not (k.arg is None and isinstance(k.value, ast.Name) and k.value.id == kw_name)
        ]
        for k_nm in used_kws:
            new_kws.append(
                ast.keyword(arg=k_nm, value=ast.Name(id=k_nm, ctx=ast.Load()))
            )
        ret_val.func.attr = "create_polygon_pts"
        ret_val.keywords = new_kws
        rewritten.add(st.name)
    for nd in ast.walk(tree):
        if (
            isinstance(nd, ast.Call)
            and isinstance(nd.func, ast.Attribute)
            and nd.func.attr == "create_polygon"
            and (
                len(nd.args) == 1
                or (
                    len(nd.args) > 6
                    and len(nd.args) % 2 == 0
                    and not any(isinstance(a, ast.Starred) for a in nd.args)
                )
            )
        ):
            if len(nd.args) > 6:
                nd.args = [
                    ast.List(
                        elts=[
                            ast.Call(
                                func=ast.Name(id="float", ctx=ast.Load()),
                                args=[a],
                                keywords=[],
                            )
                            for a in nd.args
                        ],
                        ctx=ast.Load(),
                    )
                ]
            nd.func.attr = "create_polygon_pts"
            rewritten.add("<direct>")
        elif (
            isinstance(nd, ast.Call)
            and isinstance(nd.func, ast.Attribute)
            and nd.func.attr == "create_line"
            and (
                len(nd.args) == 1
                or (
                    len(nd.args) > 4
                    and len(nd.args) % 2 == 0
                    and not any(isinstance(a, ast.Starred) for a in nd.args)
                )
            )
        ):
            if len(nd.args) > 4:
                nd.args = [
                    ast.List(
                        elts=[
                            ast.Call(
                                func=ast.Name(id="float", ctx=ast.Load()),
                                args=[a],
                                keywords=[],
                            )
                            for a in nd.args
                        ],
                        ctx=ast.Load(),
                    )
                ]
            nd.func.attr = "create_line_pts"
            rewritten.add("<direct>")
    if rewritten:
        ast.fix_missing_locations(tree)


def _lower_optionmenu_starred_values(tree: ast.Module) -> None:
    """Rewrite `OptionMenu(master, var, *values, ...)` to `extra_values=list(values)`."""
    for nd in ast.walk(tree):
        if not (
            isinstance(nd, ast.Call)
            and len(nd.args) == 3
            and isinstance(nd.args[2], ast.Starred)
        ):
            continue
        is_om = (isinstance(nd.func, ast.Name) and nd.func.id == "OptionMenu") or (
            isinstance(nd.func, ast.Attribute) and nd.func.attr == "OptionMenu"
        )
        if not is_om:
            continue
        val_expr = nd.args[2].value
        nd.args = [nd.args[0], nd.args[1]]
        nd.keywords.append(
            ast.keyword(
                arg="extra_values",
                value=ast.Call(
                    func=ast.Name(id="list", ctx=ast.Load()),
                    args=[val_expr],
                    keywords=[],
                ),
            )
        )


def _lower_wave_file_open(tree: ast.Module) -> None:
    """Rewrite `wave.open(path_str, 'rb'|'wb')` to `open_read_file`/`open_write_file`."""
    wave_aliases: set[str] = set()
    for st in tree.body:
        if isinstance(st, ast.Import):
            for a in st.names:
                if a.name == "wave":
                    wave_aliases.add(a.asname or a.name)
    if not wave_aliases:
        return
    bytesio_vars: set[str] = set()
    for nd in ast.walk(tree):
        if (
            isinstance(nd, ast.Assign)
            and len(nd.targets) == 1
            and isinstance(nd.targets[0], ast.Name)
            and isinstance(nd.value, ast.Call)
            and (
                (isinstance(nd.value.func, ast.Name) and nd.value.func.id == "BytesIO")
                or (
                    isinstance(nd.value.func, ast.Attribute)
                    and nd.value.func.attr == "BytesIO"
                )
            )
        ):
            bytesio_vars.add(nd.targets[0].id)
        elif (
            isinstance(nd, ast.AnnAssign)
            and isinstance(nd.target, ast.Name)
            and (
                (isinstance(nd.annotation, ast.Name) and nd.annotation.id == "BytesIO")
                or (isinstance(nd.annotation, ast.Attribute) and nd.annotation.attr == "BytesIO")
            )
        ):
            bytesio_vars.add(nd.target.id)
    for nd in ast.walk(tree):
        if not (
            isinstance(nd, ast.Call)
            and isinstance(nd.func, ast.Attribute)
            and isinstance(nd.func.value, ast.Name)
            and nd.func.value.id in wave_aliases
            and nd.func.attr == "open"
            and len(nd.args) == 2
            and not nd.keywords
            and isinstance(nd.args[1], ast.Constant)
            and isinstance(nd.args[1].value, str)
        ):
            continue
        target_arg = nd.args[0]
        if isinstance(target_arg, ast.Name) and target_arg.id in bytesio_vars:
            continue
        if isinstance(target_arg, ast.Call) and (
            (isinstance(target_arg.func, ast.Name) and target_arg.func.id == "BytesIO")
            or (isinstance(target_arg.func, ast.Attribute) and target_arg.func.attr == "BytesIO")
        ):
            continue
        mode = nd.args[1].value
        if mode in ("r", "rb"):
            nd.func.attr = "open_read_file"
            nd.args = [target_arg]
        elif mode in ("w", "wb"):
            nd.func.attr = "open_write_file"
            nd.args = [target_arg]


def _hoist_imported_fn_loaders(tree: ast.Module) -> None:
    """In `--compat`, hoist `x = _load()` where `_load()` only imports and returns a symbol,
    and drop unreferenced zero-arg loaders that return a locally imported symbol."""
    loaders: dict[str, tuple[str, str]] = {}
    dead_candidates: set[str] = set()
    for st in tree.body:
        if not isinstance(st, ast.FunctionDef) or st.args.args or st.args.kwonlyargs:
            continue
        if st.decorator_list:
            continue
        ret_name = ""
        imported: dict[str, tuple[str, str]] = {}
        ok = True
        has_side_call = False
        for b in st.body:
            if isinstance(b, ast.Expr) and isinstance(b.value, ast.Constant) and isinstance(
                b.value.value, str
            ):
                continue
            if isinstance(b, ast.Import):
                continue
            if isinstance(b, ast.ImportFrom) and b.module is not None:
                for al in b.names:
                    imported[al.asname or al.name] = (b.module, al.name)
                continue
            if (
                isinstance(b, ast.Try)
                and all(
                    isinstance(ib, ast.ImportFrom) and ib.module is not None for ib in b.body
                )
            ):
                for ib in b.body:
                    if isinstance(ib, ast.ImportFrom) and ib.module is not None:
                        for al in ib.names:
                            imported[al.asname or al.name] = (ib.module, al.name)
                continue
            if (
                isinstance(b, ast.Expr)
                and isinstance(b.value, ast.Call)
                and isinstance(b.value.func, ast.Name)
                and b.value.func.id in imported
            ):
                has_side_call = True
                continue
            if isinstance(b, ast.Return) and isinstance(b.value, ast.Name):
                ret_name = b.value.id
                continue
            ok = False
            break
        if ok and ret_name in imported:
            if not has_side_call:
                loaders[st.name] = imported[ret_name]
            dead_candidates.add(st.name)
    if not loaders and not dead_candidates:
        return
    used_loaders: set[str] = set()
    new_body: list[ast.stmt] = []
    for st in tree.body:
        if (
            isinstance(st, ast.Assign)
            and len(st.targets) == 1
            and isinstance(st.targets[0], ast.Name)
            and isinstance(st.value, ast.Call)
            and isinstance(st.value.func, ast.Name)
            and not st.value.args
            and not st.value.keywords
            and st.value.func.id in loaders
        ):
            mod, sym = loaders[st.value.func.id]
            target_id = st.targets[0].id
            used_loaders.add(st.value.func.id)
            imp = ast.ImportFrom(
                module=mod,
                names=[ast.alias(name=sym, asname=None if sym == target_id else target_id)],
                level=0,
            )
            new_body.append(ast.copy_location(imp, st))
            continue
        new_body.append(st)
    prunable = used_loaders | dead_candidates
    if not prunable:
        return
    call_counts: dict[str, int] = {}
    for nd in ast.walk(ast.Module(body=new_body, type_ignores=[])):
        if isinstance(nd, ast.Name) and nd.id in prunable:
            call_counts[nd.id] = call_counts.get(nd.id, 0) + 1
    tree.body = [
        st
        for st in new_body
        if not (
            isinstance(st, ast.FunctionDef)
            and st.name in prunable
            and call_counts.get(st.name, 0) == 0
        )
    ]


def prepare_compat_imports(tree: ast.Module) -> None:
    """Pre-import cleanup for `--compat`: drop `if TYPE_CHECKING:` and missing TkAgg import."""
    from pyfasmc.frontend.compat_ctypes import lower_optional_ctypes_dpi_calls
    from pyfasmc.frontend.compat_fastapi import (
        lower_contextmanager_decorators,
        lower_sqlite3_compat_calls,
        prepare_fastapi_compat,
    )
    from pyfasmc.frontend.compat_qt import prepare_qt_compat

    lower_optional_ctypes_dpi_calls(tree)
    _unroll_lambda_tuple_loops(tree)
    _lower_canvas_kwargs_helpers(tree)
    _lower_wave_file_open(tree)
    _lower_optionmenu_starred_values(tree)
    lower_contextmanager_decorators(tree)
    lower_sqlite3_compat_calls(tree)
    _hoist_imported_fn_loaders(tree)
    prepare_fastapi_compat(tree)
    prepare_qt_compat(tree)
    _rewrite_compat_enums(tree)
    _rewrite_pygame_type_aliases(tree)
    _rewrite_compat_except_types(tree)
    _hoist_class_list_constants(tree)
    _inline_const_dict_param_defaults(tree)
    _rewrite_pygame_font_none(tree)
    _widen_rgb_rgba_color_locals(tree)
    _widen_rgb_rgba_color_params(tree)
    _rewrite_comp_tuple_iters(tree)
    _rewrite_list_range(tree)
    has_mpl_fig = False
    has_canvas_import = False
    for stmt in tree.body:
        if isinstance(stmt, ast.ImportFrom) and stmt.module == "matplotlib.figure":
            has_mpl_fig = True
        elif (
            isinstance(stmt, ast.ImportFrom)
            and stmt.module == "matplotlib.backends.backend_tkagg"
            and any(a.name == "FigureCanvasTkAgg" for a in stmt.names)
        ):
            has_canvas_import = True
    uses_canvas = any(
        isinstance(n, ast.Name) and n.id == "FigureCanvasTkAgg" and isinstance(n.ctx, ast.Load)
        for n in ast.walk(tree)
    )

    new_body: list[ast.stmt] = []
    injected = False
    for stmt in tree.body:
        if isinstance(stmt, ast.If) and _is_type_checking_test(stmt.test):
            if stmt.orelse:
                new_body.extend(stmt.orelse)
            continue
        new_body.append(stmt)
        if (
            not injected
            and has_mpl_fig
            and uses_canvas
            and not has_canvas_import
            and isinstance(stmt, ast.ImportFrom)
            and stmt.module == "matplotlib.figure"
        ):
            imp = ast.ImportFrom(
                module="matplotlib.backends.backend_tkagg",
                names=[ast.alias(name="FigureCanvasTkAgg", asname=None)],
                level=0,
            )
            ast.copy_location(imp, stmt)
            new_body.append(imp)
            injected = True
    tree.body = new_body


def _uses_gui_or_sci_features(tree: ast.Module) -> bool:
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            if node.id.startswith((_CTK_PREFIX, _NP_PREFIX, _MPL_FIG_MOD, "mod_ttkbootstrap__")):
                return True
            if node.id in ("complex", "Final", "Literal", "NDArray"):
                return True
        elif (
            isinstance(node, ast.FormattedValue)
            and isinstance(node.format_spec, ast.JoinedStr)
            and len(node.format_spec.values) == 1
            and isinstance(node.format_spec.values[0], ast.Constant)
            and isinstance(node.format_spec.values[0].value, str)
            and _FMT_G_RE.match(node.format_spec.values[0].value) is not None
        ):
            return True
    return False


def _is_literal_sub(node: ast.expr) -> bool:
    return (
        isinstance(node, ast.Subscript)
        and isinstance(node.value, ast.Name)
        and node.value.id == "Literal"
    )


def _strip_literal_final_aliases(tree: ast.Module) -> None:
    """Erase `Alias = Literal[...]`, unwrap `Final[T]` -> `T`, and `NDArray[...]` -> `NdArray`."""
    aliases: dict[str, str] = {}
    new_body: list[ast.stmt] = []
    for stmt in tree.body:
        if (
            isinstance(stmt, ast.ImportFrom)
            and stmt.module == "typing"
        ):
            kept = [a for a in stmt.names if a.name not in ("Final", "Literal", "TYPE_CHECKING")]
            if kept:
                stmt.names = kept
                new_body.append(stmt)
            continue
        if (
            isinstance(stmt, ast.Assign)
            and len(stmt.targets) == 1
            and isinstance(stmt.targets[0], ast.Name)
            and _is_literal_sub(stmt.value)
        ):
            aliases[stmt.targets[0].id] = "str"
            continue
        new_body.append(stmt)
    tree.body = new_body

    has_mpl_fig = any(
        isinstance(n, ast.Name) and n.id.startswith(_MPL_FIG_MOD) for n in ast.walk(tree)
    )

    class _AnnClean(ast.NodeTransformer):
        def _clean(self, node: ast.expr) -> ast.expr:
            if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
                if node.value.id == "Final":
                    return self._clean(node.slice)
                if node.value.id == "Literal":
                    return ast.copy_location(ast.Name(id="str", ctx=ast.Load()), node)
                if node.value.id == "NDArray":
                    return ast.copy_location(
                        ast.Name(id=f"{_NP_PREFIX}NdArray", ctx=ast.Load()), node
                    )
                node.slice = self._clean(node.slice)
                return node
            if isinstance(node, ast.Tuple):
                node.elts = [self._clean(e) for e in node.elts]
                return node
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
                node.left = self._clean(node.left)
                node.right = self._clean(node.right)
                return node
            if isinstance(node, ast.Name) and node.id in aliases:
                return ast.copy_location(ast.Name(id=aliases[node.id], ctx=ast.Load()), node)
            if has_mpl_fig and isinstance(node, ast.Name) and node.id == "Annotation":
                return ast.copy_location(
                    ast.Name(id=f"{_MPL_FIG_MOD}Annotation", ctx=ast.Load()), node
                )
            return node

        def visit_AnnAssign(self, node: ast.AnnAssign) -> ast.AST:
            node.annotation = self._clean(node.annotation)
            if node.value is not None:
                node.value = self.visit(node.value)
            return node

        def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
            for arg in node.args.args:
                if arg.annotation is not None:
                    arg.annotation = self._clean(arg.annotation)
            if node.returns is not None:
                node.returns = self._clean(node.returns)
            node.body = [self.visit(s) for s in node.body]
            return node

    _AnnClean().visit(tree)


def _insert_after_imports(tree: ast.Module, stmts: list[ast.stmt]) -> None:
    idx = 0
    while idx < len(tree.body):
        st = tree.body[idx]
        if isinstance(st, (ast.ImportFrom, ast.Import)) or (
            isinstance(st, ast.Expr)
            and isinstance(st.value, ast.Constant)
            and isinstance(st.value.value, str)
            and idx == 0
        ):
            idx += 1
        else:
            break
    tree.body[idx:idx] = stmts


def _rewrite_complex_and_vartuples(tree: ast.Module) -> None:
    """Replace `complex` with frozen dataclass `_CompatComplex` and `tuple[T, ...]` with `list`."""
    uses_complex = any(
        isinstance(n, ast.Name) and n.id == "complex" for n in ast.walk(tree)
    )
    list_tuple_classes: dict[str, int] = {}
    list_tuple_vars: set[str] = set()

    def is_non_int_var_tuple(node: ast.expr) -> bool:
        return (
            isinstance(node, ast.Subscript)
            and isinstance(node.value, ast.Name)
            and node.value.id in ("tuple", "Tuple")
            and isinstance(node.slice, ast.Tuple)
            and len(node.slice.elts) == 2
            and isinstance(node.slice.elts[1], ast.Constant)
            and node.slice.elts[1].value is Ellipsis
            and not (isinstance(node.slice.elts[0], ast.Name) and node.slice.elts[0].id == "int")
        )

    # Identify dataclass fields and module vars annotated as `tuple[T, ...]` (non-int).
    for stmt in tree.body:
        if isinstance(stmt, ast.ClassDef):
            f_idx = 0
            for item in stmt.body:
                if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                    if is_non_int_var_tuple(item.annotation):
                        list_tuple_classes[stmt.name] = f_idx
                    f_idx += 1
        elif (
            isinstance(stmt, ast.AnnAssign)
            and isinstance(stmt.target, ast.Name)
            and is_non_int_var_tuple(stmt.annotation)
        ):
            list_tuple_vars.add(stmt.target.id)
            if isinstance(stmt.value, ast.Tuple):
                stmt.value = ast.copy_location(
                    ast.List(elts=stmt.value.elts, ctx=ast.Load()), stmt.value
                )

    class _Rewriter(ast.NodeTransformer):
        def _conv_ann(self, node: ast.expr) -> ast.expr:
            if is_non_int_var_tuple(node):
                assert isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Tuple)
                inner = self._conv_ann(node.slice.elts[0])
                return ast.copy_location(
                    ast.Subscript(
                        value=ast.Name(id="list", ctx=ast.Load()),
                        slice=inner,
                        ctx=ast.Load(),
                    ),
                    node,
                )
            if isinstance(node, ast.Name) and uses_complex and node.id == "complex":
                return ast.copy_location(ast.Name(id="_CompatComplex", ctx=ast.Load()), node)
            if isinstance(node, ast.Subscript):
                node.slice = self._conv_ann(node.slice)
            elif isinstance(node, ast.Tuple):
                node.elts = [self._conv_ann(e) for e in node.elts]
            elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
                node.left = self._conv_ann(node.left)
                node.right = self._conv_ann(node.right)
            return node

        def visit_AnnAssign(self, node: ast.AnnAssign) -> ast.AST:
            node.annotation = self._conv_ann(node.annotation)
            if node.value is not None:
                node.value = self.visit(node.value)
            return node

        def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
            for arg in node.args.args:
                if arg.annotation is not None:
                    arg.annotation = self._conv_ann(arg.annotation)
            if node.returns is not None:
                node.returns = self._conv_ann(node.returns)
            node.body = [self.visit(s) for s in node.body]
            return node

        def visit_Call(self, node: ast.Call) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            # Convert `tuple(map(fn, seq))` -> `[fn(_mx) for _mx in seq]`.
            if (
                isinstance(node.func, ast.Name)
                and node.func.id == "tuple"
                and len(node.args) == 1
                and not node.keywords
                and isinstance(node.args[0], ast.Call)
                and isinstance(node.args[0].func, ast.Name)
                and node.args[0].func.id == "map"
                and len(node.args[0].args) == 2
            ):
                fn_e, seq_e = node.args[0].args
                lc = ast.ListComp(
                    elt=ast.Call(func=fn_e, args=[ast.Name(id="_mx", ctx=ast.Load())], keywords=[]),
                    generators=[
                        ast.comprehension(
                            target=ast.Name(id="_mx", ctx=ast.Store()),
                            iter=seq_e,
                            ifs=[],
                            is_async=0,
                        )
                    ],
                )
                return ast.copy_location(lc, node)
            if uses_complex and isinstance(node.func, ast.Name) and node.func.id == "complex":
                node.func = ast.copy_location(
                    ast.Name(id="_CompatComplex", ctx=ast.Load()), node.func
                )
                return node
            if isinstance(node.func, ast.Name) and node.func.id in list_tuple_classes:
                f_idx = list_tuple_classes[node.func.id]
                if f_idx < len(node.args) and isinstance(node.args[f_idx], ast.Tuple):
                    tup = node.args[f_idx]
                    assert isinstance(tup, ast.Tuple)
                    node.args[f_idx] = ast.copy_location(
                        ast.List(elts=tup.elts, ctx=ast.Load()), tup
                    )
            return node

    _Rewriter().visit(tree)

    if uses_complex:
        has_dc = any(
            isinstance(s, ast.ImportFrom)
            and s.module == "dataclasses"
            and any(a.name == "dataclass" for a in s.names)
            for s in tree.body
        )
        prefix: list[ast.stmt] = []
        if not has_dc:
            prefix.append(
                ast.ImportFrom(
                    module="dataclasses",
                    names=[ast.alias(name="dataclass", asname=None)],
                    level=0,
                )
            )
        cls_src = (
            "@dataclass(frozen=True)\n"
            "class _CompatComplex:\n"
            "    real: float\n"
            "    imag: float\n"
        )
        prefix.extend(ast.parse(cls_src).body)
        _insert_after_imports(tree, prefix)


def _rewrite_fmt_g(tree: ast.Module) -> None:
    """Replace `f'{x:.Ng}'` with `_compat_fmt_g(x, N)` and inject pure-Python helper."""
    needed = False

    class _FmtG(ast.NodeTransformer):
        def visit_FormattedValue(self, node: ast.FormattedValue) -> ast.AST:
            nonlocal needed
            node = self.generic_visit(node)  # type: ignore[assignment]
            if (
                isinstance(node.format_spec, ast.JoinedStr)
                and len(node.format_spec.values) == 1
                and isinstance(node.format_spec.values[0], ast.Constant)
                and isinstance(node.format_spec.values[0].value, str)
            ):
                m = _FMT_G_RE.match(node.format_spec.values[0].value)
                if m is not None:
                    needed = True
                    sig = int(m.group(1)) if m.group(1) is not None else 6
                    call = ast.Call(
                        func=ast.Name(id="_compat_fmt_g", ctx=ast.Load()),
                        args=[node.value, ast.Constant(value=sig)],
                        keywords=[],
                    )
                    node.value = ast.copy_location(call, node.value)
                    node.format_spec = None
            return node

    _FmtG().visit(tree)
    if needed:
        helper_src = """
def _compat_trim_zeros(s: str) -> str:
    if "." not in s:
        return s
    end: int = len(s)
    while end > 0 and s[end - 1] == "0":
        end -= 1
    if end > 0 and s[end - 1] == ".":
        end -= 1
    return s[:end]

def _compat_fmt_g(v: float, sig: int = 6) -> str:
    if v == 0.0:
        return "0"
    neg: bool = v < 0.0
    av: float = -v if neg else v
    sign_s: str = "-" if neg else ""
    exp: int = 0
    scaled: float = av
    while scaled >= 10.0 and exp < 308:
        scaled = scaled / 10.0
        exp += 1
    while scaled < 1.0 and exp > -308:
        scaled = scaled * 10.0
        exp -= 1
    if av >= 1e6 or av < 1e-4:
        m_str: str = _compat_trim_zeros(f"{scaled:.5f}")
        e_sign: str = "+" if exp >= 0 else "-"
        ae: int = exp if exp >= 0 else -exp
        e_pad: str = f"0{ae}" if ae < 10 else str(ae)
        return f"{sign_s}{m_str}e{e_sign}{e_pad}"
    dec: int = sig - 1 - exp
    if dec < 0:
        dec = 0
    if dec == 0:
        ri: int = int(av + 0.5)
        return f"{sign_s}{ri}"
    if dec == 1:
        return f"{sign_s}{_compat_trim_zeros(f'{av:.1f}')}"
    if dec == 2:
        return f"{sign_s}{_compat_trim_zeros(f'{av:.2f}')}"
    if dec == 3:
        return f"{sign_s}{_compat_trim_zeros(f'{av:.3f}')}"
    if dec == 4:
        return f"{sign_s}{_compat_trim_zeros(f'{av:.4f}')}"
    if dec == 5:
        return f"{sign_s}{_compat_trim_zeros(f'{av:.5f}')}"
    return f"{sign_s}{_compat_trim_zeros(f'{av:.6f}')}"
"""
        _insert_after_imports(tree, ast.parse(helper_src).body)


def _rewrite_misc_sci_idioms(tree: ast.Module) -> None:
    """Normalize `sorted((a, b))`, `raise ... from`, `d[k][cmp]`, `('a','b')[i]`, `float(str)`."""
    need_sorted_pair = False
    need_pick2 = False
    need_parse_float = False
    dict_names: set[str] = set()
    str_names: set[str] = set()
    const_tuple_elts: dict[str, list[ast.expr]] = {}
    for stmt in tree.body:
        if (
            isinstance(stmt, ast.AnnAssign)
            and isinstance(stmt.target, ast.Name)
            and isinstance(stmt.annotation, ast.Subscript)
            and isinstance(stmt.annotation.value, ast.Name)
            and stmt.annotation.value.id in ("dict", "Dict")
        ):
            dict_names.add(stmt.target.id)
        if (
            isinstance(stmt, ast.AnnAssign)
            and isinstance(stmt.target, ast.Name)
            and isinstance(stmt.value, ast.Tuple)
        ):
            const_tuple_elts[stmt.target.id] = list(stmt.value.elts)
        elif (
            isinstance(stmt, ast.Assign)
            and len(stmt.targets) == 1
            and isinstance(stmt.targets[0], ast.Name)
            and isinstance(stmt.value, ast.Tuple)
        ):
            const_tuple_elts[stmt.targets[0].id] = list(stmt.value.elts)

    def _expr_is_str(e: ast.expr) -> bool:
        if isinstance(e, ast.Constant) and isinstance(e.value, str):
            return True
        if isinstance(e, ast.Name) and e.id in str_names:
            return True
        if isinstance(e, ast.Call) and isinstance(e.func, ast.Attribute):
            return e.func.attr in ("strip", "lstrip", "rstrip", "replace", "lower", "upper")
        return False

    global_str_names: set[str] = set()
    for st_g in tree.body:
        if (
            isinstance(st_g, ast.AnnAssign)
            and isinstance(st_g.target, ast.Name)
            and isinstance(st_g.annotation, ast.Name)
            and st_g.annotation.id == "str"
        ):
            global_str_names.add(st_g.target.id)
        elif (
            isinstance(st_g, ast.Assign)
            and len(st_g.targets) == 1
            and isinstance(st_g.targets[0], ast.Name)
            and _expr_is_str(st_g.value)
        ):
            global_str_names.add(st_g.targets[0].id)

    def _collect_fn_str_names(fn: ast.FunctionDef) -> tuple[set[str], set[str]]:
        fn_str: set[str] = set()
        fn_ns: set[str] = set()
        for a in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs):
            if isinstance(a.annotation, ast.Name) and a.annotation.id == "str":
                fn_str.add(a.arg)
            elif a.annotation is not None:
                fn_ns.add(a.arg)
        for sub in ast.walk(fn):
            if isinstance(sub, ast.AnnAssign) and isinstance(sub.target, ast.Name):
                if isinstance(sub.annotation, ast.Name) and sub.annotation.id == "str":
                    fn_str.add(sub.target.id)
                else:
                    fn_ns.add(sub.target.id)
        # Propagate strictly within `fn` only.
        chg = True
        while chg:
            chg = False
            for sub in ast.walk(fn):
                if (
                    isinstance(sub, ast.Assign)
                    and len(sub.targets) == 1
                    and isinstance(sub.targets[0], ast.Name)
                ):
                    nm = sub.targets[0].id
                    if nm in fn_ns or nm in fn_str:
                        continue
                    v = sub.value
                    if (
                        (isinstance(v, ast.Constant) and isinstance(v.value, str))
                        or isinstance(v, ast.JoinedStr)
                        or (isinstance(v, ast.Name) and v.id in fn_str)
                    ):
                        fn_str.add(nm)
                        chg = True
        return fn_str, fn_ns

    from pyfasmc.frontend.compat import _is_stdlib_mod_sym

    class _Misc(ast.NodeTransformer):
        def __init__(self) -> None:
            self._in_stdlib: bool = False
            self._fn_non_str: set[str] = set()
            self._fn_str: set[str] | None = None

        def visit_ClassDef(self, node: ast.ClassDef) -> ast.AST:
            prev_std = self._in_stdlib
            if _is_stdlib_mod_sym(node.name):
                self._in_stdlib = True
            res = self.generic_visit(node)
            self._in_stdlib = prev_std
            return res

        def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
            prev_std = self._in_stdlib
            prev_ns = self._fn_non_str
            prev_fs = self._fn_str
            if _is_stdlib_mod_sym(node.name):
                self._in_stdlib = True
            fn_str, fn_ns = _collect_fn_str_names(node)
            self._fn_str = fn_str | (global_str_names - fn_ns)
            self._fn_non_str = fn_ns
            res = self.generic_visit(node)
            self._in_stdlib = prev_std
            self._fn_non_str = prev_ns
            self._fn_str = prev_fs
            return res

        def visit_Raise(self, node: ast.Raise) -> ast.AST:
            node.cause = None
            return self.generic_visit(node)

        def visit_Call(self, node: ast.Call) -> ast.AST:
            nonlocal need_sorted_pair, need_parse_float
            node = self.generic_visit(node)  # type: ignore[assignment]
            arg0 = node.args[0] if node.args else None
            if (
                not self._in_stdlib
                and isinstance(node.func, ast.Name)
                and node.func.id == "float"
                and len(node.args) == 1
                and not node.keywords
                and arg0 is not None
                and not (isinstance(arg0, ast.Name) and arg0.id in self._fn_non_str)
                and (
                    (
                        isinstance(arg0, ast.Name)
                        and arg0.id
                        in (
                            self._fn_str
                            if self._fn_str is not None
                            else global_str_names
                        )
                    )
                    or (not isinstance(arg0, ast.Name) and _expr_is_str(arg0))
                )
            ):
                need_parse_float = True
                return ast.copy_location(
                    ast.Call(
                        func=ast.Name(id="_compat_parse_float", ctx=ast.Load()),
                        args=node.args,
                        keywords=[],
                    ),
                    node,
                )
            if (
                isinstance(node.func, ast.Name)
                and node.func.id == "sorted"
                and len(node.args) == 1
                and not node.keywords
                and isinstance(node.args[0], (ast.Tuple, ast.List))
                and len(node.args[0].elts) == 2
            ):
                need_sorted_pair = True
                a, b = node.args[0].elts
                rep = ast.Call(
                    func=ast.Name(id="_compat_sorted_pair", ctx=ast.Load()),
                    args=[a, b],
                    keywords=[],
                )
                return ast.copy_location(rep, node)
            if (
                isinstance(node.func, ast.Name)
                and node.func.id in ("all", "any")
                and len(node.args) == 1
                and isinstance(node.args[0], ast.GeneratorExp)
            ):
                g = node.args[0]
                node.args = [ast.copy_location(ast.ListComp(elt=g.elt, generators=g.generators), g)]
                return node
            if (
                isinstance(node.func, ast.Name)
                and node.func.id == "enumerate"
                and len(node.args) >= 1
                and isinstance(node.args[0], ast.Name)
                and node.args[0].id in dict_names
            ):
                d_node = node.args[0]
                node.args[0] = ast.copy_location(
                    ast.Call(
                        func=ast.Attribute(value=d_node, attr="keys", ctx=ast.Load()),
                        args=[],
                        keywords=[],
                    ),
                    d_node,
                )
                return node
            if (
                isinstance(node.func, ast.Name)
                and node.func.id == "enumerate"
                and len(node.args) >= 1
                and isinstance(node.args[0], ast.Name)
                and node.args[0].id in const_tuple_elts
            ):
                t_node = node.args[0]
                elts = [copy.deepcopy(e) for e in const_tuple_elts[t_node.id]]
                node.args[0] = ast.copy_location(ast.List(elts=elts, ctx=ast.Load()), t_node)
                return node
            return node

        def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
            nonlocal need_pick2
            node = self.generic_visit(node)  # type: ignore[assignment]
            if isinstance(node.ctx, ast.Load):
                if isinstance(node.slice, ast.Compare):
                    need_pick2 = True
                    rep = ast.Call(
                        func=ast.Name(id="_compat_pick2", ctx=ast.Load()),
                        args=[node.value, node.slice],
                        keywords=[],
                    )
                    return ast.copy_location(rep, node)
                if (
                    isinstance(node.value, ast.Tuple)
                    and len(node.value.elts) == 2
                    and not isinstance(node.slice, ast.Constant)
                    and not isinstance(node.slice, ast.Slice)
                ):
                    e0, e1 = node.value.elts
                    cond = ast.Compare(
                        left=node.slice,
                        ops=[ast.Eq()],
                        comparators=[ast.Constant(value=0)],
                    )
                    rep_if = ast.IfExp(test=cond, body=e0, orelse=e1)
                    return ast.copy_location(rep_if, node)
            return node

        def visit_comprehension(self, node: ast.comprehension) -> ast.comprehension:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if isinstance(node.iter, ast.Tuple):
                node.iter = ast.copy_location(
                    ast.List(elts=node.iter.elts, ctx=ast.Load()), node.iter
                )
            return node

    _Misc().visit(tree)

    helpers: list[ast.stmt] = []
    if need_sorted_pair:
        helpers.extend(
            ast.parse(
                "def _compat_sorted_pair(x: float, y: float) -> tuple[float, float]:\n"
                "    return (x, y) if x <= y else (y, x)\n"
            ).body
        )
    if need_pick2:
        helpers.extend(
            ast.parse(
                "def _compat_pick2(pair: tuple[str, str], flag: bool) -> str:\n"
                "    return pair[1] if flag else pair[0]\n"
            ).body
        )
    if need_parse_float:
        helpers.extend(
            ast.parse(
                "def _compat_digit(ch: str) -> int:\n"
                "    if ch == '0':\n        return 0\n"
                "    if ch == '1':\n        return 1\n"
                "    if ch == '2':\n        return 2\n"
                "    if ch == '3':\n        return 3\n"
                "    if ch == '4':\n        return 4\n"
                "    if ch == '5':\n        return 5\n"
                "    if ch == '6':\n        return 6\n"
                "    if ch == '7':\n        return 7\n"
                "    if ch == '8':\n        return 8\n"
                "    if ch == '9':\n        return 9\n"
                "    return -1\n"
                "def _compat_parse_float(raw: str) -> float:\n"
                "    s: str = raw.strip()\n"
                "    n: int = len(s)\n"
                "    if n == 0:\n"
                "        raise ValueError('could not convert string to float')\n"
                "    i: int = 0\n"
                "    neg: bool = False\n"
                "    if s[0] == '-':\n"
                "        neg = True\n"
                "        i = 1\n"
                "    elif s[0] == '+':\n"
                "        i = 1\n"
                "    val: float = 0.0\n"
                "    digits: int = 0\n"
                "    while i < n:\n"
                "        d: int = _compat_digit(s[i])\n"
                "        if d < 0:\n"
                "            break\n"
                "        val = val * 10.0 + float(d)\n"
                "        digits += 1\n"
                "        i += 1\n"
                "    if i < n and s[i] == '.':\n"
                "        i += 1\n"
                "        scale: float = 0.1\n"
                "        while i < n:\n"
                "            d2: int = _compat_digit(s[i])\n"
                "            if d2 < 0:\n"
                "                break\n"
                "            val = val + float(d2) * scale\n"
                "            scale = scale * 0.1\n"
                "            digits += 1\n"
                "            i += 1\n"
                "    if digits == 0:\n"
                "        raise ValueError('could not convert string to float')\n"
                "    if i < n and (s[i] == 'e' or s[i] == 'E'):\n"
                "        i += 1\n"
                "        eneg: bool = False\n"
                "        if i < n and s[i] == '-':\n"
                "            eneg = True\n"
                "            i += 1\n"
                "        elif i < n and s[i] == '+':\n"
                "            i += 1\n"
                "        exp: int = 0\n"
                "        edig: int = 0\n"
                "        while i < n:\n"
                "            de: int = _compat_digit(s[i])\n"
                "            if de < 0:\n"
                "                break\n"
                "            exp = exp * 10 + de\n"
                "            edig += 1\n"
                "            i += 1\n"
                "        if edig == 0:\n"
                "            raise ValueError('could not convert string to float')\n"
                "        if eneg:\n"
                "            while exp > 0:\n"
                "                val = val * 0.1\n"
                "                exp -= 1\n"
                "        else:\n"
                "            while exp > 0:\n"
                "                val = val * 10.0\n"
                "                exp -= 1\n"
                "    if i != n:\n"
                "        raise ValueError('could not convert string to float')\n"
                "    return -val if neg else val\n"
            ).body
        )
    if helpers:
        _insert_after_imports(tree, helpers)


def _unroll_const_tuple_genexps(tree: ast.Module) -> None:
    """Unroll `a, b, c = (f(n) for n in _CONST_TUPLE)` and `tuple(f() for _ in range(N))`."""
    const_tuples: dict[str, list[ast.expr]] = {}
    for stmt in tree.body:
        if (
            isinstance(stmt, ast.AnnAssign)
            and isinstance(stmt.target, ast.Name)
            and isinstance(stmt.value, ast.Tuple)
        ):
            const_tuples[stmt.target.id] = list(stmt.value.elts)
        elif (
            isinstance(stmt, ast.Assign)
            and len(stmt.targets) == 1
            and isinstance(stmt.targets[0], ast.Name)
            and isinstance(stmt.value, ast.Tuple)
        ):
            const_tuples[stmt.targets[0].id] = list(stmt.value.elts)

    def subst_var(expr: ast.expr, var_name: str, val_node: ast.expr) -> ast.expr:
        class _S(ast.NodeTransformer):
            def visit_Name(self, n: ast.Name) -> ast.AST:
                if n.id == var_name and isinstance(n.ctx, ast.Load):
                    return copy.deepcopy(val_node)
                return n

        res = _S().visit(copy.deepcopy(expr))
        assert isinstance(res, ast.expr)
        return res

    class _Unr(ast.NodeTransformer):
        def visit_Assign(self, node: ast.Assign) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if (
                len(node.targets) == 1
                and isinstance(node.targets[0], ast.Tuple)
                and isinstance(node.value, ast.GeneratorExp)
                and len(node.value.generators) == 1
                and not node.value.generators[0].ifs
            ):
                gen = node.value.generators[0]
                if (
                    isinstance(gen.target, ast.Name)
                    and isinstance(gen.iter, ast.Name)
                    and gen.iter.id in const_tuples
                ):
                    elts = const_tuples[gen.iter.id]
                    if len(elts) == len(node.targets[0].elts):
                        unrolled = [subst_var(node.value.elt, gen.target.id, e) for e in elts]
                        node.value = ast.copy_location(
                            ast.Tuple(elts=unrolled, ctx=ast.Load()), node.value
                        )
            return node

        def visit_AnnAssign(self, node: ast.AnnAssign) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if (
                isinstance(node.annotation, ast.Subscript)
                and isinstance(node.annotation.value, ast.Name)
                and node.annotation.value.id in ("tuple", "Tuple")
                and isinstance(node.annotation.slice, ast.Tuple)
                and len(node.annotation.slice.elts) >= 2
                and isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Name)
                and node.value.func.id == "tuple"
                and len(node.value.args) == 1
                and isinstance(node.value.args[0], ast.GeneratorExp)
            ):
                elem_ann = node.annotation.slice.elts[0]
                if all(ast.dump(e) == ast.dump(elem_ann) for e in node.annotation.slice.elts):
                    g = node.value.args[0]
                    node.annotation = ast.copy_location(
                        ast.Subscript(
                            value=ast.Name(id="list", ctx=ast.Load()),
                            slice=elem_ann,
                            ctx=ast.Load(),
                        ),
                        node.annotation,
                    )
                    node.value = ast.copy_location(
                        ast.ListComp(elt=g.elt, generators=g.generators), node.value
                    )
            return node

    _Unr().visit(tree)


def _rewrite_expr_listcomps(tree: ast.Module) -> None:
    """Turn expression-statement `[expr for ...]` into explicit `for ...: expr` loops."""

    def conv_stmts(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        for st in stmts:
            if isinstance(st, (ast.FunctionDef, ast.ClassDef)):
                st.body = conv_stmts(st.body)
                out.append(st)
            elif isinstance(st, (ast.If, ast.For, ast.While)):
                st.body = conv_stmts(st.body)
                st.orelse = conv_stmts(st.orelse)
                out.append(st)
            elif (
                isinstance(st, ast.Expr)
                and isinstance(st.value, ast.ListComp)
                and len(st.value.generators) >= 1
            ):
                body: list[ast.stmt] = [ast.Expr(value=st.value.elt)]
                for gen in reversed(st.value.generators):
                    if gen.ifs:
                        cond: ast.expr = gen.ifs[0]
                        for extra in gen.ifs[1:]:
                            cond = ast.BoolOp(op=ast.And(), values=[cond, extra])
                        body = [ast.If(test=cond, body=body, orelse=[])]
                    lp = ast.For(
                        target=gen.target, iter=gen.iter, body=body, orelse=[]
                    )
                    ast.copy_location(lp, st)
                    body = [lp]
                for b in body:
                    ast.copy_location(b, st)
                out.extend(body)
            else:
                out.append(st)
        return out

    tree.body = conv_stmts(tree.body)


def _rewrite_numpy_and_matplotlib(tree: ast.Module) -> None:
    """Lower NumPy `out=` ufuncs, `float(np.min/max)`, and Matplotlib `ax.plot`/`set_data`."""
    nd_attrs: set[str] = set()
    nd_locals: set[str] = set()

    def _is_nd_factory(expr: ast.expr) -> bool:
        return (
            isinstance(expr, ast.Call)
            and isinstance(expr.func, ast.Name)
            and expr.func.id
            in (
                f"{_NP_PREFIX}linspace",
                f"{_NP_PREFIX}zeros_like",
                f"{_NP_PREFIX}zeros",
                f"{_NP_PREFIX}ones",
                f"{_NP_PREFIX}full",
                f"{_NP_PREFIX}array",
                f"{_NP_PREFIX}arange",
            )
        )

    for node in ast.walk(tree):
        if (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.annotation, ast.Name)
            and node.annotation.id in (f"{_NP_PREFIX}NdArray", f"{_NP_PREFIX}_core__NdArray")
        ):
            if isinstance(node.target, ast.Attribute):
                nd_attrs.add(node.target.attr)
            elif isinstance(node.target, ast.Name):
                nd_locals.add(node.target.id)
        if (
            isinstance(node, (ast.Assign, ast.AnnAssign))
            and node.value is not None
            and _is_nd_factory(node.value)
        ):
            tgts = [node.target] if isinstance(node, ast.AnnAssign) else node.targets
            for t in tgts:
                    if isinstance(t, ast.Attribute):
                        nd_attrs.add(t.attr)
                    elif isinstance(t, ast.Name):
                        nd_locals.add(t.id)

    def looks_ndarray(expr: ast.expr) -> bool:
        if isinstance(expr, ast.Attribute) and expr.attr in nd_attrs:
            return True
        if isinstance(expr, ast.Name) and expr.id in nd_locals:
            return True
        return _is_nd_factory(expr)

    class _Sci(ast.NodeTransformer):
        def visit_Assign(self, node: ast.Assign) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            # `(self._curve_line,) = ax.plot(xs, ys, ...)` -> `self._curve_line = ax.plot_*(...)`
            if (
                len(node.targets) == 1
                and isinstance(node.targets[0], ast.Tuple)
                and len(node.targets[0].elts) == 1
                and isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Attribute)
                and node.value.func.attr == "plot"
                and len(node.value.args) >= 2
            ):
                use_arr = looks_ndarray(node.value.args[0]) or looks_ndarray(node.value.args[1])
                node.value.func.attr = "plot_arr" if use_arr else "plot_list"
                node.targets = [node.targets[0].elts[0]]
            return node

        def visit_Call(self, node: ast.Call) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if (
                isinstance(node.func, ast.Name)
                and node.func.id == "float"
                and len(node.args) == 1
                and isinstance(node.args[0], ast.Call)
                and isinstance(node.args[0].func, ast.Name)
                and node.args[0].func.id in (f"{_NP_PREFIX}min", f"{_NP_PREFIX}max")
            ):
                return node.args[0]
            if (
                isinstance(node.func, ast.Name)
                and node.func.id in (f"{_NP_PREFIX}multiply", f"{_NP_PREFIX}add")
                and len(node.args) == 2
                and len(node.keywords) == 1
                and node.keywords[0].arg == "out"
            ):
                a, b = node.args
                out_e = node.keywords[0].value
                a_nd = looks_ndarray(a)
                b_nd = looks_ndarray(b)
                if node.func.id == f"{_NP_PREFIX}multiply":
                    if a_nd and b_nd:
                        fn_n, args = f"{_NP_PREFIX}mul_out", [a, b, out_e]
                    elif a_nd and not b_nd:
                        fn_n, args = f"{_NP_PREFIX}mul_scalar_out", [b, a, out_e]
                    else:
                        fn_n, args = f"{_NP_PREFIX}mul_scalar_out", [a, b, out_e]
                else:
                    if a_nd and b_nd:
                        fn_n, args = f"{_NP_PREFIX}add_out", [a, b, out_e]
                    elif a_nd and not b_nd:
                        fn_n, args = f"{_NP_PREFIX}add_scalar_out", [a, b, out_e]
                    else:
                        fn_n, args = f"{_NP_PREFIX}add_scalar_out", [b, a, out_e]
                return ast.copy_location(
                    ast.Call(func=ast.Name(id=fn_n, ctx=ast.Load()), args=args, keywords=[]), node
                )
            if (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "set_data"
                and len(node.args) == 2
            ):
                use_arr = looks_ndarray(node.args[0]) or looks_ndarray(node.args[1])
                node.func.attr = "set_data_arr" if use_arr else "set_data_list"
            return node

    _Sci().visit(tree)


def _normalize_ctk_widgets_and_callbacks(tree: ast.Module) -> None:
    """Normalize CTk color/pad/values kwargs and lower callbacks to virtual `_dispatch_cb` IDs."""

    str_consts: set[str] = set()
    for st in tree.body:
        if (
            isinstance(st, ast.Assign)
            and len(st.targets) == 1
            and isinstance(st.targets[0], ast.Name)
            and isinstance(st.value, ast.Constant)
            and isinstance(st.value.value, str)
        ):
            str_consts.add(st.targets[0].id)
        elif (
            isinstance(st, ast.AnnAssign)
            and isinstance(st.target, ast.Name)
            and isinstance(st.value, ast.Constant)
            and isinstance(st.value.value, str)
        ):
            str_consts.add(st.target.id)

    def _norm_color_expr(expr: ast.expr) -> ast.expr:
        if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
            return ast.copy_location(
                ast.Tuple(
                    elts=[ast.Constant(expr.value), ast.Constant(expr.value)], ctx=ast.Load()
                ),
                expr,
            )
        if isinstance(expr, ast.Name) and expr.id in str_consts:
            return ast.copy_location(
                ast.Tuple(
                    elts=[
                        ast.Name(id=expr.id, ctx=ast.Load()),
                        ast.Name(id=expr.id, ctx=ast.Load()),
                    ],
                    ctx=ast.Load(),
                ),
                expr,
            )
        if isinstance(expr, ast.IfExp):
            expr.body = _norm_color_expr(expr.body)
            expr.orelse = _norm_color_expr(expr.orelse)
            return expr
        return expr

    def _collect_pair_consts(mod: ast.Module) -> set[str]:
        pairs: set[str] = set()
        for st in mod.body:
            if (
                isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Name)
                and isinstance(st.value, ast.Tuple)
                and len(st.value.elts) == 2
                and all(
                    isinstance(e, ast.Constant) and isinstance(e.value, str)
                    for e in st.value.elts
                )
            ):
                pairs.add(st.targets[0].id)
            elif (
                isinstance(st, ast.AnnAssign)
                and isinstance(st.target, ast.Name)
                and isinstance(st.value, ast.Tuple)
                and len(st.value.elts) == 2
                and all(
                    isinstance(e, ast.Constant) and isinstance(e.value, str)
                    for e in st.value.elts
                )
            ):
                pairs.add(st.target.id)
        return pairs

    pair_consts = _collect_pair_consts(tree)

    def _has_pair_branch(expr: ast.expr) -> bool:
        if isinstance(expr, ast.IfExp):
            return _has_pair_branch(expr.body) or _has_pair_branch(expr.orelse)
        if isinstance(expr, ast.Name) and expr.id in pair_consts:
            return True
        return (
            isinstance(expr, ast.Tuple)
            and len(expr.elts) == 2
            and all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in expr.elts)
        )

    int_consts: dict[str, int] = {}
    for st in tree.body:
        if (
            isinstance(st, ast.AnnAssign)
            and isinstance(st.target, ast.Name)
            and isinstance(st.value, ast.Constant)
            and isinstance(st.value.value, int)
            and not isinstance(st.value.value, bool)
        ):
            int_consts[st.target.id] = st.value.value
        elif (
            isinstance(st, ast.Assign)
            and len(st.targets) == 1
            and isinstance(st.targets[0], ast.Name)
            and isinstance(st.value, ast.Constant)
            and isinstance(st.value.value, int)
            and not isinstance(st.value.value, bool)
        ):
            int_consts[st.targets[0].id] = st.value.value

    def _norm_pad_expr(expr: ast.expr) -> ast.expr:
        if isinstance(expr, ast.Constant) and isinstance(expr.value, int):
            return ast.copy_location(
                ast.Tuple(
                    elts=[ast.Constant(expr.value), ast.Constant(expr.value)],
                    ctx=ast.Load(),
                ),
                expr,
            )
        if isinstance(expr, ast.Name) and expr.id in int_consts:
            val = int_consts[expr.id]
            return ast.copy_location(
                ast.Tuple(elts=[ast.Constant(val), ast.Constant(val)], ctx=ast.Load()), expr
            )
        return expr

    # Normalize CTk color/pad/values kwargs globally across all classes and functions.
    class _KwNorm(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            is_ctk_ctor = (
                isinstance(node.func, ast.Name) and node.func.id.startswith(_CTK_PREFIX)
            )
            is_configure = isinstance(node.func, ast.Attribute) and node.func.attr == "configure"
            is_super_init = (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "__init__"
                and isinstance(node.func.value, ast.Call)
                and isinstance(node.func.value.func, ast.Name)
                and node.func.value.func.id == "super"
            )
            is_geom = isinstance(node.func, ast.Attribute) and node.func.attr in ("grid", "pack")
            if (
                isinstance(node.func, ast.Name)
                and node.func.id == "mod_PIL__ImageTk__PhotoImage"
                and any(kw.arg == "master" for kw in node.keywords)
            ):
                node.keywords = [kw for kw in node.keywords if kw.arg != "master"]
            if (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "create_image"
                and any(kw.arg == "image" for kw in node.keywords)
            ):
                node.keywords = [kw for kw in node.keywords if kw.arg != "image"]
            for kw in node.keywords:
                if (
                    kw.arg == "font"
                    and isinstance(kw.value, ast.Tuple)
                    and len(kw.value.elts) == 2
                ):
                    kw.value = ast.copy_location(
                        ast.Tuple(
                            elts=[*kw.value.elts, ast.Constant("normal")],
                            ctx=ast.Load(),
                        ),
                        kw.value,
                    )
            if (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "delete"
                and len(node.args) == 2
                and not node.keywords
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, int)
                and isinstance(node.args[1], ast.Constant)
                and node.args[1].value == "end"
            ):
                node.args[1] = ast.copy_location(ast.Constant(-1), node.args[1])
            if (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "insert"
                and len(node.args) == 3
                and isinstance(node.args[2], ast.Tuple)
                and node.args[2].elts
            ):
                elts_t = node.args[2].elts
                joined_t: ast.expr = elts_t[0]
                for extra_t in elts_t[1:]:
                    joined_t = ast.BinOp(
                        left=ast.BinOp(left=joined_t, op=ast.Add(), right=ast.Constant(" ")),
                        op=ast.Add(),
                        right=extra_t,
                    )
                node.args[2] = ast.copy_location(joined_t, node.args[2])
            if is_ctk_ctor or is_configure or is_super_init:
                for kw in node.keywords:
                    if kw.arg in _COLOR_KWARGS:
                        kw.value = _norm_color_expr(kw.value)
                    elif (
                        is_ctk_ctor
                        and kw.arg == "values"
                        and isinstance(kw.value, ast.Tuple)
                    ):
                        kw.value = ast.copy_location(
                            ast.List(elts=kw.value.elts, ctx=ast.Load()), kw.value
                        )
            elif (
                isinstance(node.func, ast.Name)
                and node.func.id.startswith(("mod_tkinter__", "mod_ttkbootstrap__"))
            ):
                for kw in node.keywords:
                    if kw.arg in ("values", "columns") and isinstance(kw.value, ast.Tuple):
                        kw.value = ast.copy_location(
                            ast.List(elts=kw.value.elts, ctx=ast.Load()), kw.value
                        )
            is_optmenu = (
                isinstance(node.func, ast.Name)
                and node.func.id
                in (
                    "mod_tkinter__OptionMenu",
                    "mod_tkinter__ttk__OptionMenu",
                    "mod_ttkbootstrap__OptionMenu",
                )
            ) or (isinstance(node.func, ast.Attribute) and node.func.attr == "OptionMenu")
            if is_optmenu and len(node.args) > 3:
                if len(node.args) == 4 and isinstance(node.args[3], ast.Starred):
                    node.args[3] = ast.copy_location(
                        ast.Call(
                            func=ast.Name("list", ast.Load()),
                            args=[node.args[3].value],
                            keywords=[],
                        ),
                        node.args[3],
                    )
                elif not (
                    len(node.args) == 4
                    and (
                        isinstance(node.args[3], ast.List)
                        or (isinstance(node.args[3], ast.Constant) and node.args[3].value is None)
                    )
                ):
                    node.args = [
                        *node.args[:3],
                        ast.copy_location(
                            ast.List(elts=list(node.args[3:]), ctx=ast.Load()),
                            node.args[3],
                        ),
                    ]
            if is_geom:
                for kw in node.keywords:
                    if kw.arg in _PAD_KWARGS:
                        kw.value = _norm_pad_expr(kw.value)
            return node

    _KwNorm().visit(tree)
    for fn_nd in ast.walk(tree):
        if not isinstance(fn_nd, ast.FunctionDef):
            continue
        color_vars: set[str] = set()
        for sub in ast.walk(fn_nd):
            if isinstance(sub, ast.Call):
                for kw in sub.keywords:
                    if kw.arg in _COLOR_KWARGS and isinstance(kw.value, ast.Name):
                        color_vars.add(kw.value.id)
        if not color_vars:
            continue
        paired_color_vars: set[str] = set()
        for sub in ast.walk(fn_nd):
            if (
                isinstance(sub, ast.Assign)
                and len(sub.targets) == 1
                and isinstance(sub.targets[0], ast.Name)
                and sub.targets[0].id in color_vars
                and _has_pair_branch(sub.value)
            ):
                paired_color_vars.add(sub.targets[0].id)
        if not paired_color_vars:
            continue
        for sub in ast.walk(fn_nd):
            if (
                isinstance(sub, ast.Assign)
                and len(sub.targets) == 1
                and isinstance(sub.targets[0], ast.Name)
                and sub.targets[0].id in paired_color_vars
            ):
                sub.value = _norm_color_expr(sub.value)
    _widen_mixed_font_tuples(tree)
    _unroll_starred_delete_calls(tree)
    _widen_tk_widget_annotations(tree)
    _lower_widget_menu_subscript(tree)

    # Lower callbacks on CTk/tkinter widget subclasses to integer IDs + `_dispatch_cb`.
    _widget_roots: set[str] = {
        f"{_CTK_PREFIX}CTk",
        f"{_CTK_PREFIX}CTkBaseClass",
        f"{_CTK_PREFIX}CTkFrame",
        f"{_CTK_PREFIX}CTkTextbox",
        "mod_tkinter__Tk",
        "mod_tkinter__Toplevel",
        "mod_tkinter__Frame",
        "mod_tkinter__ttk__Frame",
        "mod_ttkbootstrap__Window",
        "mod_tkinter__Text",
        "mod_tkinter__Button",
        "mod_tkinter__ttk__Button",
        f"{_CTK_PREFIX}CTkButton",
        "mod_tkinter__Canvas",
        "mod_tkinter__Misc",
        "mod_tkinter__Widget",
    }
    widget_classes: set[str] = set(_widget_roots)
    changed_wc = True
    while changed_wc:
        changed_wc = False
        for stmt in tree.body:
            if (
                isinstance(stmt, ast.ClassDef)
                and stmt.name not in widget_classes
                and any(isinstance(b, ast.Name) and b.id in widget_classes for b in stmt.bases)
            ):
                widget_classes.add(stmt.name)
                changed_wc = True
    for stmt in tree.body:
        if not isinstance(stmt, ast.ClassDef) or stmt.name not in widget_classes:
            continue
        for mem in stmt.body:
            if isinstance(mem, ast.FunctionDef) and mem.name == "__init__":
                na = len(mem.args.args)
                nd = len(mem.args.defaults)
                for idx_a, a_arg in enumerate(mem.args.args):
                    if a_arg.annotation is not None or a_arg.arg not in ("parent", "master"):
                        continue
                    has_none_dflt = idx_a >= na - nd and (
                        isinstance(
                            (d_item := mem.args.defaults[idx_a - (na - nd)]), ast.Constant
                        )
                        and d_item.value is None
                    )
                    base_ref = ast.Name(id=f"{_CTK_PREFIX}CTkBaseClass", ctx=ast.Load())
                    a_arg.annotation = (
                        ast.BinOp(left=base_ref, op=ast.BitOr(), right=ast.Constant(None))
                        if has_none_dflt
                        else base_ref
                    )
    user_button_classes: set[str] = set()
    _btn_bases = (
        "mod_tkinter__Button",
        "mod_tkinter__ttk__Button",
        f"{_CTK_PREFIX}CTkButton",
    )
    for stmt in tree.body:
        if not isinstance(stmt, ast.ClassDef):
            continue
        if not any(isinstance(b, ast.Name) and b.id in _btn_bases for b in stmt.bases):
            continue
        init_m = next(
            (m for m in stmt.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
            None,
        )
        if init_m is None:
            continue
        h_args = init_m.args.args
        cmd_i = next((i for i, a in enumerate(h_args) if a.arg == "command"), -1)
        if cmd_i < 0:
            continue
        fwd_super = any(
            isinstance(nd, ast.Call)
            and isinstance(nd.func, ast.Attribute)
            and nd.func.attr == "__init__"
            and isinstance(nd.func.value, ast.Call)
            and isinstance(nd.func.value.func, ast.Name)
            and nd.func.value.func.id == "super"
            and any(
                kw.arg == "command"
                and isinstance(kw.value, ast.Name)
                and kw.value.id == "command"
                for kw in nd.keywords
            )
            for nd in ast.walk(init_m)
        )
        if not fwd_super:
            continue
        user_button_classes.add(stmt.name)
        def_off = len(h_args) - len(init_m.args.defaults)
        h_args[cmd_i].arg = "cb_id"
        h_args[cmd_i].annotation = ast.Name(id="int", ctx=ast.Load())
        if cmd_i >= def_off:
            init_m.args.defaults[cmd_i - def_off] = ast.Constant(0)
        if not any(a.arg == "cb_arg" for a in h_args):
            h_args.append(ast.arg(arg="cb_arg", annotation=ast.Name(id="str", ctx=ast.Load())))
            init_m.args.defaults.append(ast.Constant(""))
        if not any(a.arg == "cb_owner" for a in h_args):
            cb_own_ann = ast.BinOp(
                left=ast.Name(id=f"{_CTK_PREFIX}CTkCallbackOwner", ctx=ast.Load()),
                op=ast.BitOr(),
                right=ast.Constant(None),
            )
            h_args.append(ast.arg(arg="cb_owner", annotation=cb_own_ann))
            init_m.args.defaults.append(ast.Constant(None))
        for nd_sp in ast.walk(init_m):
            if (
                isinstance(nd_sp, ast.Call)
                and isinstance(nd_sp.func, ast.Attribute)
                and nd_sp.func.attr == "__init__"
                and isinstance(nd_sp.func.value, ast.Call)
                and isinstance(nd_sp.func.value.func, ast.Name)
                and nd_sp.func.value.func.id == "super"
            ):
                new_skws: list[ast.keyword] = []
                for kw in nd_sp.keywords:
                    if (
                        kw.arg == "command"
                        and isinstance(kw.value, ast.Name)
                        and kw.value.id == "command"
                    ):
                        new_skws.extend(
                            [
                                ast.keyword(
                                    arg="cb_id", value=ast.Name(id="cb_id", ctx=ast.Load())
                                ),
                                ast.keyword(
                                    arg="cb_arg", value=ast.Name(id="cb_arg", ctx=ast.Load())
                                ),
                                ast.keyword(
                                    arg="cb_owner", value=ast.Name(id="cb_owner", ctx=ast.Load())
                                ),
                            ]
                        )
                    else:
                        new_skws.append(kw)
                nd_sp.keywords = new_skws
    _unroll_tk_bind_shortcut_dicts(tree)

    from pyfasmc.frontend.compat import _is_stdlib_mod_sym

    ev_cls_name = next(
        (
            s.name
            for s in tree.body
            if isinstance(s, ast.ClassDef)
            and s.name in ("mod__tk_event__Event", "mod_tkinter__Event")
        ),
        None,
    )
    top_class_inits: dict[str, ast.FunctionDef] = {}
    for top_st in tree.body:
        if isinstance(top_st, ast.ClassDef):
            for top_mem in top_st.body:
                if isinstance(top_mem, ast.FunctionDef) and top_mem.name == "__init__":
                    top_class_inits[top_st.name] = top_mem
                    break
    for stmt in tree.body:
        if (
            not isinstance(stmt, ast.ClassDef)
            or stmt.name in _widget_roots
            or _is_stdlib_mod_sym(stmt.name)
        ):
            continue
        is_ctk_root = any(
            isinstance(b, ast.Name)
            and b.id in (f"{_CTK_PREFIX}CTk", "mod_tkinter__Tk", "mod_ttkbootstrap__Window")
            for b in stmt.bases
        )
        has_widget_lambda = any(
            isinstance(nd, ast.Call)
            and isinstance(nd.func, ast.Attribute)
            and (
                (
                    nd.func.attr in ("bind", "bind_all", "after", "protocol", "trace_add")
                    and len(nd.args) == 2
                    and _is_trace_callback_lambda(nd.args[1])
                )
                or (
                    nd.func.attr == "tag_bind"
                    and len(nd.args) == 3
                    and _is_simple_event_lambda(nd.args[2])
                )
                or (
                    nd.func.attr == "after_idle"
                    and len(nd.args) == 1
                )
                or (
                    nd.func.attr in ("configure", "config", "add_command", "heading")
                    and any(kw.arg == "command" for kw in nd.keywords)
                )
            )
            for nd in ast.walk(stmt)
        )
        has_widget_cmd_ctor = any(
            isinstance(nd, ast.Call)
            and isinstance(nd.func, ast.Name)
            and (
                nd.func.id.startswith(("mod_tkinter__", _CTK_PREFIX))
                or nd.func.id in user_button_classes
            )
            and any(kw.arg == "command" for kw in nd.keywords)
            for nd in ast.walk(stmt)
        )
        is_cb_owner_cand = (
            is_ctk_root
            or stmt.name in widget_classes
            or (not stmt.bases and (has_widget_lambda or has_widget_cmd_ctor))
        )
        if is_ctk_root or stmt.name in widget_classes or has_widget_lambda or has_widget_cmd_ctor:
            _lower_ctk_app_callbacks(
                stmt,
                is_ctk_root=is_ctk_root,
                is_widget_owner=is_cb_owner_cand,
                ev_cls_name=ev_cls_name,
                user_button_classes=user_button_classes,
                top_class_inits=top_class_inits,
            )


def _lower_widget_menu_subscript(tree: ast.Module) -> None:
    """Rewrite `mbtn['menu'] = menu` assignments to `mbtn.menu = menu` on Menubutton locals."""
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        mbtns: set[str] = {
            nd.targets[0].id
            for nd in ast.walk(fn)
            if isinstance(nd, ast.Assign)
            and len(nd.targets) == 1
            and isinstance(nd.targets[0], ast.Name)
            and isinstance(nd.value, ast.Call)
            and isinstance(nd.value.func, ast.Name)
            and nd.value.func.id in ("mod_tkinter__ttk__Menubutton", "mod_tkinter__Menubutton")
        }
        if not mbtns:
            continue
        for nd in ast.walk(fn):
            if (
                isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Subscript)
                and isinstance(nd.targets[0].value, ast.Name)
                and nd.targets[0].value.id in mbtns
                and isinstance(nd.targets[0].slice, ast.Constant)
                and nd.targets[0].slice.value == "menu"
            ):
                tgt = nd.targets[0]
                nd.targets[0] = ast.copy_location(
                    ast.Attribute(value=tgt.value, attr="menu", ctx=ast.Store()), tgt
                )


def _widen_tk_widget_annotations(tree: ast.Module) -> None:
    """Rewrite `tk.Widget`/`tk.Misc` annotations to `CTkBaseClass` so CTk subclasses typecheck."""
    target_names = ("mod_tkinter__Widget", "mod_tkinter__Misc")
    base_name = f"{_CTK_PREFIX}CTkBaseClass"

    def _rw_ann(node: ast.expr) -> None:
        for sub in ast.walk(node):
            if isinstance(sub, ast.Name) and sub.id in target_names:
                sub.id = base_name

    for nd in ast.walk(tree):
        if isinstance(nd, ast.FunctionDef):
            for a in (*nd.args.posonlyargs, *nd.args.args, *nd.args.kwonlyargs):
                if a.annotation is not None:
                    _rw_ann(a.annotation)
            if nd.args.vararg is not None and nd.args.vararg.annotation is not None:
                _rw_ann(nd.args.vararg.annotation)
            if nd.args.kwarg is not None and nd.args.kwarg.annotation is not None:
                _rw_ann(nd.args.kwarg.annotation)
            if nd.returns is not None:
                _rw_ann(nd.returns)
        elif isinstance(nd, ast.AnnAssign):
            _rw_ann(nd.annotation)


def _unroll_starred_delete_calls(tree: ast.Module) -> None:
    """Rewrite `w.delete(*items)` statements into `for _tv_del_i in items: w.delete(_tv_del_i)`."""

    def _rw_list(stmts: list[ast.stmt]) -> None:
        for idx, st in enumerate(stmts):
            if (
                isinstance(st, ast.Expr)
                and isinstance(st.value, ast.Call)
                and isinstance(st.value.func, ast.Attribute)
                and st.value.func.attr == "delete"
                and len(st.value.args) == 1
                and isinstance(st.value.args[0], ast.Starred)
                and not st.value.keywords
                and isinstance(st.value.func.value, (ast.Name, ast.Attribute))
            ):
                loop_var = "_tv_del_i"
                call_node = ast.Call(
                    func=copy.deepcopy(st.value.func),
                    args=[ast.Name(id=loop_var, ctx=ast.Load())],
                    keywords=[],
                )
                for_node = ast.For(
                    target=ast.Name(id=loop_var, ctx=ast.Store()),
                    iter=st.value.args[0].value,
                    body=[ast.Expr(value=call_node)],
                    orelse=[],
                )
                ast.copy_location(for_node, st)
                ast.fix_missing_locations(for_node)
                stmts[idx] = for_node
                continue
            if isinstance(st, (ast.FunctionDef, ast.ClassDef, ast.With)):
                _rw_list(st.body)
            elif isinstance(st, (ast.If, ast.For, ast.While)):
                _rw_list(st.body)
                _rw_list(st.orelse)
            elif isinstance(st, ast.Try):
                _rw_list(st.body)
                for h in st.handlers:
                    _rw_list(h.body)
                _rw_list(st.orelse)
                _rw_list(st.finalbody)

    _rw_list(tree.body)


def _widen_mixed_font_tuples(tree: ast.Module) -> None:
    """Widen 2-tuple font literals `(fam, size)` to `(fam, size, 'normal')` when mixed."""
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        pos_args = [*fn.args.posonlyargs, *fn.args.args]
        off = len(pos_args) - len(fn.args.defaults)
        for idx, dflt in enumerate(fn.args.defaults):
            arg_nm = pos_args[off + idx].arg
            if arg_nm == "font" and isinstance(dflt, ast.Tuple) and len(dflt.elts) == 2:
                fn.args.defaults[idx] = ast.copy_location(
                    ast.Tuple(elts=[*dflt.elts, ast.Constant("normal")], ctx=ast.Load()),
                    dflt,
                )
        two_assigns: dict[str, list[ast.Assign]] = {}
        three_names: set[str] = set()
        font_names: set[str] = {"font", "font_spec"}
        font_attrs: set[str] = set()
        for nd in ast.walk(fn):
            if isinstance(nd, ast.Call):
                for kw in nd.keywords:
                    if kw.arg == "font":
                        if isinstance(kw.value, ast.Name):
                            font_names.add(kw.value.id)
                        elif (
                            isinstance(kw.value, ast.Attribute)
                            and isinstance(kw.value.value, ast.Name)
                            and kw.value.value.id == "self"
                        ):
                            font_attrs.add(kw.value.attr)
        for nd in ast.walk(fn):
            if not isinstance(nd, ast.Assign) or len(nd.targets) != 1:
                continue
            tgt = nd.targets[0]
            if (
                isinstance(tgt, ast.Attribute)
                and isinstance(tgt.value, ast.Name)
                and tgt.value.id == "self"
                and tgt.attr in font_attrs
                and isinstance(nd.value, ast.Name)
            ):
                font_names.add(nd.value.id)
            if isinstance(tgt, ast.Name) and isinstance(nd.value, ast.Tuple):
                if len(nd.value.elts) == 2:
                    two_assigns.setdefault(tgt.id, []).append(nd)
                elif len(nd.value.elts) == 3:
                    three_names.add(tgt.id)
        for nm in three_names & font_names:
            for st in two_assigns.get(nm, ()):
                assert isinstance(st.value, ast.Tuple)
                st.value = ast.copy_location(
                    ast.Tuple(elts=[*st.value.elts, ast.Constant("normal")], ctx=ast.Load()),
                    st.value,
                )


def _is_simple_event_lambda(expr: ast.expr) -> bool:
    """True for event/command lambdas with <= 1 free event param and default-captured args."""
    if not isinstance(expr, ast.Lambda):
        return False
    a = expr.args
    if a.posonlyargs or a.vararg or a.kwonlyargs or a.kwarg:
        return False
    return (len(a.args) - len(a.defaults)) <= 1


def _is_trace_callback_lambda(expr: ast.expr) -> bool:
    """True for `trace_add` lambdas including `lambda *a: ...` when `*a` is unused."""
    if _is_simple_event_lambda(expr):
        return True
    if not isinstance(expr, ast.Lambda):
        return False
    a = expr.args
    if a.posonlyargs or a.kwonlyargs or a.kwarg or a.vararg is None or a.args:
        return False
    va = a.vararg.arg
    return not any(
        isinstance(n, ast.Name) and n.id == va and isinstance(n.ctx, ast.Load)
        for n in ast.walk(expr.body)
    )


def _lower_ctk_app_callbacks(
    stmt: ast.ClassDef,
    *,
    is_ctk_root: bool = True,
    is_widget_owner: bool = True,
    ev_cls_name: str | None = None,
    user_button_classes: set[str] | None = None,
    top_class_inits: dict[str, ast.FunctionDef] | None = None,
) -> None:
    _top_inits: dict[str, ast.FunctionDef] = top_class_inits or {}
    _ubtn_cls = tuple(sorted(user_button_classes)) if user_button_classes else ()
    cb_cases: list[tuple[int, list[ast.stmt]]] = []
    cap_fields: list[str] = []
    cap_field_types: dict[str, str] = {}
    extra_methods: list[ast.FunctionDef] = []
    cls_methods: dict[str, ast.FunctionDef] = {
        m.name: m for m in stmt.body if isinstance(m, ast.FunctionDef)
    }
    next_id = [1]

    def _used_loads(expr: ast.expr) -> set[str]:
        return {
            n.id for n in ast.walk(expr) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)
        }

    def _const_prim_type(node: ast.expr) -> str | None:
        if not isinstance(node, ast.Constant):
            return None
        val = node.value
        if isinstance(val, bool):
            return "bool"
        if isinstance(val, int):
            return "int"
        if isinstance(val, float):
            return "float"
        return None

    def _const_list_prim_type(elts: Sequence[ast.expr]) -> str | None:
        if not elts:
            return None
        has_bool = False
        has_int = False
        has_float = False
        for el in elts:
            pt = _const_prim_type(el)
            if pt is None:
                return None
            if pt == "bool":
                has_bool = True
            elif pt == "int":
                has_int = True
            elif pt == "float":
                has_float = True
        if has_bool and not has_int and not has_float:
            return "bool"
        if not has_bool and has_float:
            return "float"
        if not has_bool and has_int:
            return "int"
        return None

    def _desugar_self_partial(expr: ast.expr, *, for_bind: bool = False) -> ast.expr:
        if not (
            isinstance(expr, ast.Call)
            and not expr.keywords
            and len(expr.args) >= 1
            and (
                (
                    isinstance(expr.func, ast.Name)
                    and (expr.func.id == "partial" or expr.func.id.endswith("__partial"))
                )
                or (isinstance(expr.func, ast.Attribute) and expr.func.attr == "partial")
            )
            and isinstance(expr.args[0], ast.Attribute)
            and isinstance(expr.args[0].value, ast.Name)
            and expr.args[0].value.id == "self"
        ):
            return expr
        bound_args = expr.args[1:]
        p_names = [f"_p{i}" for i in range(len(bound_args))]
        call_args: list[ast.expr] = [ast.Name(id=pn, ctx=ast.Load()) for pn in p_names]
        if for_bind and ev_cls_name is not None:
            meth = cls_methods.get(expr.args[0].attr)
            if meth is not None:
                non_self = meth.args.args[1:]
                if len(bound_args) < len(non_self):
                    nxt_a = non_self[len(bound_args)]
                    ann = nxt_a.annotation
                    is_ev = (
                        nxt_a.arg in ("event", "e", "_event")
                        or (
                            isinstance(ann, ast.Name)
                            and ann.id
                            in ("Event", "mod__tk_event__Event", "mod_tkinter__Event")
                        )
                        or (isinstance(ann, ast.Attribute) and ann.attr == "Event")
                    )
                    if is_ev:
                        call_args.append(
                            ast.Call(
                                func=ast.Name(id=ev_cls_name, ctx=ast.Load()),
                                args=[],
                                keywords=[],
                            )
                        )
        return ast.copy_location(
            ast.Lambda(
                args=ast.arguments(
                    posonlyargs=[],
                    args=[ast.arg(arg=pn) for pn in p_names],
                    vararg=None,
                    kwonlyargs=[],
                    kw_defaults=[],
                    kwarg=None,
                    defaults=list(bound_args),
                ),
                body=ast.Call(
                    func=copy.deepcopy(expr.args[0]),
                    args=call_args,
                    keywords=[],
                ),
            ),
            expr,
        )

    class _EvRepl(ast.NodeTransformer):
        def __init__(self, old_nm: str, new_nm: str) -> None:
            self._old = old_nm
            self._new = new_nm

        def visit_Name(self, n: ast.Name) -> ast.AST:
            if n.id == self._old and isinstance(n.ctx, ast.Load):
                return ast.copy_location(ast.Name(id=self._new, ctx=ast.Load()), n)
            return n

    def reg_cb(
        expr: ast.expr,
        *,
        pass_arg: bool = False,
        for_bind: bool = False,
        pre_stmts: list[ast.stmt] | None = None,
        non_str_vars: set[str] | None = None,
        local_vars: set[str] | None = None,
        var_types: dict[str, str] | None = None,
        nested_defs: dict[str, ast.FunctionDef] | None = None,
        nested_loads: dict[str, int] | None = None,
        lifted_nested: set[str] | None = None,
        lifted_info: dict[str, tuple[int, str]] | None = None,
    ) -> tuple[int, ast.expr | None]:
        if (
            not pass_arg
            and isinstance(expr, ast.Name)
            and lifted_info is not None
            and expr.id in lifted_info
        ):
            prev_cid, prev_first_fn = lifted_info[expr.id]
            reuse_extra: ast.expr | None = None
            if prev_first_fn:
                reuse_extra = ast.Call(
                    func=ast.Name("str", ast.Load()),
                    args=[
                        ast.BinOp(
                            left=ast.Call(
                                func=ast.Name("len", ast.Load()),
                                args=[
                                    ast.Attribute(
                                        value=ast.Name("self", ast.Load()),
                                        attr=prev_first_fn,
                                        ctx=ast.Load(),
                                    )
                                ],
                                keywords=[],
                            ),
                            op=ast.Sub(),
                            right=ast.Constant(1),
                        )
                    ],
                    keywords=[],
                )
            return prev_cid, reuse_extra
        cid = next_id[0]
        next_id[0] += 1
        extra_arg: ast.expr | None = None
        if isinstance(expr, ast.Lambda):
            body_expr = copy.deepcopy(expr.body)
            n_def = len(expr.args.defaults)
            used = _used_loads(body_expr)
            lam_params = {a.arg for a in expr.args.args}
            def_off = len(expr.args.args) - n_def
            def_caps: list[tuple[str, ast.expr]] = [
                (expr.args.args[def_off + i].arg, copy.deepcopy(expr.args.defaults[i]))
                for i in range(n_def)
                if expr.args.args[def_off + i].arg in used
            ]
            free_caps: list[str] = (
                sorted((used - lam_params - {"self"}) & local_vars)
                if local_vars is not None
                else []
            )
            live_caps: list[tuple[str, ast.expr]] = [
                *def_caps,
                *((nm, ast.Name(id=nm, ctx=ast.Load())) for nm in free_caps),
            ]
            if live_caps:
                def _infer_param_non_str_type(p_nm: str) -> str | None:
                    for nd_c in ast.walk(body_expr):
                        if not isinstance(nd_c, ast.Call):
                            continue
                        cm_fn: ast.FunctionDef | None = None
                        if (
                            isinstance(nd_c.func, ast.Attribute)
                            and isinstance(nd_c.func.value, ast.Name)
                            and nd_c.func.value.id == "self"
                            and nd_c.func.attr in cls_methods
                        ):
                            cm_fn = cls_methods[nd_c.func.attr]
                        elif (
                            isinstance(nd_c.func, ast.Name)
                            and nd_c.func.id in _top_inits
                        ):
                            cm_fn = _top_inits[nd_c.func.id]
                        if cm_fn is None:
                            continue
                        cm_params = cm_fn.args.args[1:]
                        for a_i, a_nd in enumerate(nd_c.args):
                            if (
                                isinstance(a_nd, ast.Name)
                                and a_nd.id == p_nm
                                and a_i < len(cm_params)
                            ):
                                p_ann = cm_params[a_i].annotation
                                if isinstance(p_ann, ast.Name) and p_ann.id != "str":
                                    if p_ann.id in ("dict", "list", "set", "tuple"):
                                        return "__NON_STR__"
                                    return p_ann.id
                                if isinstance(p_ann, ast.Subscript):
                                    return "__NON_STR__"
                    return None

                inferred_cap0_ty = (
                    _infer_param_non_str_type(live_caps[0][0]) if len(live_caps) == 1 else None
                )
                is_non_str_cap = len(live_caps) == 1 and (
                    inferred_cap0_ty is not None
                    or (
                        isinstance(live_caps[0][1], ast.Constant)
                        and not isinstance(live_caps[0][1].value, str)
                    )
                    or isinstance(live_caps[0][1], (ast.Dict, ast.List, ast.Set, ast.Tuple))
                    or (
                        isinstance(live_caps[0][1], ast.Name)
                        and non_str_vars is not None
                        and live_caps[0][1].id in non_str_vars
                    )
                )
                if len(live_caps) == 1 and not pass_arg and not is_non_str_cap:
                    p_name, extra_arg = live_caps[0]

                    class _PRepl(ast.NodeTransformer):
                        def visit_Name(self, n: ast.Name) -> ast.AST:
                            if n.id == p_name and isinstance(n.ctx, ast.Load):
                                return ast.copy_location(ast.Name(id="arg", ctx=ast.Load()), n)
                            return n

                    body_expr = _PRepl().visit(body_expr)
                elif len(live_caps) >= 1 and not pass_arg and pre_stmts is not None:
                    cap_map: dict[str, str] = {}
                    first_field = ""
                    for p_name, def_e in live_caps:
                        fname = f"_cb_{cid}_{p_name}"
                        cap_fields.append(fname)
                        src_ty_nm: str | None = None
                        if var_types is not None and p_name in var_types:
                            src_ty_nm = var_types[p_name]
                        elif (
                            var_types is not None
                            and isinstance(def_e, ast.Name)
                            and def_e.id in var_types
                        ):
                            src_ty_nm = var_types[def_e.id]
                        else:
                            cand_ty = _const_prim_type(def_e) or _infer_param_non_str_type(p_name)
                            if cand_ty != "__NON_STR__":
                                src_ty_nm = cand_ty
                        if src_ty_nm is not None:
                            cap_field_types[fname] = src_ty_nm
                        cap_map[p_name] = fname
                        if not first_field:
                            first_field = fname
                        pre_stmts.append(
                            ast.Expr(
                                value=ast.Call(
                                    func=ast.Attribute(
                                        value=ast.Attribute(
                                            value=ast.Name("self", ast.Load()),
                                            attr=fname,
                                            ctx=ast.Load(),
                                        ),
                                        attr="append",
                                        ctx=ast.Load(),
                                    ),
                                    args=[def_e],
                                    keywords=[],
                                )
                            )
                        )
                    idx_expr = ast.Call(
                        func=ast.Name("int", ast.Load()),
                        args=[ast.Name("arg", ast.Load())],
                        keywords=[],
                    )

                    class _CRepl(ast.NodeTransformer):
                        def visit_Name(self, n: ast.Name) -> ast.AST:
                            if n.id in cap_map and isinstance(n.ctx, ast.Load):
                                return ast.copy_location(
                                    ast.Subscript(
                                        value=ast.Attribute(
                                            value=ast.Name("self", ast.Load()),
                                            attr=cap_map[n.id],
                                            ctx=ast.Load(),
                                        ),
                                        slice=copy.deepcopy(idx_expr),
                                        ctx=ast.Load(),
                                    ),
                                    n,
                                )
                            return n

                    body_expr = _CRepl().visit(body_expr)
                    extra_arg = ast.Call(
                        func=ast.Name("str", ast.Load()),
                        args=[
                            ast.BinOp(
                                left=ast.Call(
                                    func=ast.Name("len", ast.Load()),
                                    args=[
                                        ast.Attribute(
                                            value=ast.Name("self", ast.Load()),
                                            attr=first_field,
                                            ctx=ast.Load(),
                                        )
                                    ],
                                    keywords=[],
                                ),
                                op=ast.Sub(),
                                right=ast.Constant(1),
                            )
                        ],
                        keywords=[],
                    )
            ev_bind_stmts: list[ast.stmt] = []
            if for_bind and def_off == 1 and ev_cls_name is not None:
                ev_p = expr.args.args[0].arg
                if ev_p in used:
                    ev_tmp = f"_ev_{cid}"
                    body_expr = _EvRepl(ev_p, ev_tmp).visit(body_expr)
                    ev_bind_stmts.extend(
                        ast.parse(
                            f"_ep_{cid} = arg.split(',') if len(arg) > 0 else []\n"
                            f"{ev_tmp} = {ev_cls_name}("
                            f"x=int(_ep_{cid}[0]) if len(_ep_{cid}) > 0 "
                            f"and len(_ep_{cid}[0]) > 0 else 0, "
                            f"y=int(_ep_{cid}[1]) if len(_ep_{cid}) > 1 "
                            f"and len(_ep_{cid}[1]) > 0 else 0, "
                            f"width=int(_ep_{cid}[2]) if len(_ep_{cid}) > 2 "
                            f"and len(_ep_{cid}[2]) > 0 else 0, "
                            f"height=int(_ep_{cid}[3]) if len(_ep_{cid}) > 3 "
                            f"and len(_ep_{cid}[3]) > 0 else 0, "
                            f"delta=int(_ep_{cid}[4]) if len(_ep_{cid}) > 4 "
                            f"and len(_ep_{cid}[4]) > 0 else 0, "
                            f"num=int(_ep_{cid}[5]) if len(_ep_{cid}) > 5 "
                            f"and len(_ep_{cid}[5]) > 0 else 0, "
                            f"keysym=_ep_{cid}[6] if len(_ep_{cid}) > 6 else '', "
                            f"char=_ep_{cid}[7] if len(_ep_{cid}) > 7 else '')\n"
                        ).body
                    )
            if isinstance(body_expr, ast.List):
                body_stmts: list[ast.stmt] = [ast.Expr(value=e) for e in body_expr.elts] or [
                    ast.Pass()
                ]
                cb_cases.append((cid, [*ev_bind_stmts, *body_stmts]))
            else:
                cb_cases.append((cid, [*ev_bind_stmts, ast.Expr(value=body_expr)]))
        elif (
            not pass_arg
            and pre_stmts is not None
            and isinstance(expr, ast.Name)
            and nested_defs is not None
            and expr.id in nested_defs
            and nested_loads is not None
            and nested_loads.get(expr.id, 0) >= 1
            and lifted_nested is not None
            and expr.id not in lifted_nested
        ):
            nfn = nested_defs[expr.id]
            has_val_ret = any(
                isinstance(nd, ast.Return) and nd.value is not None for nd in ast.walk(nfn)
            )
            nfn_arg_names = [a.arg for a in nfn.args.args]
            nfn_loads_chk = {
                nd.id
                for nd in ast.walk(nfn)
                if isinstance(nd, ast.Name) and isinstance(nd.ctx, ast.Load)
            }
            args_ok = not nfn_arg_names or (
                len(nfn_arg_names) == 1
                and nfn_arg_names[0] not in nfn_loads_chk
                and (for_bind or len(nfn.args.defaults) >= 1)
            )
            if (
                not nfn.decorator_list
                and not nfn.args.posonlyargs
                and args_ok
                and not nfn.args.kwonlyargs
                and nfn.args.vararg is None
                and nfn.args.kwarg is None
                and not has_val_ret
            ):
                nfn_stores = {
                    nd.id
                    for nd in ast.walk(nfn)
                    if isinstance(nd, ast.Name) and isinstance(nd.ctx, ast.Store)
                }
                nfn_loads = {
                    nd.id
                    for nd in ast.walk(nfn)
                    if isinstance(nd, ast.Name) and isinstance(nd.ctx, ast.Load)
                }
                free_caps = sorted(
                    (nfn_loads - nfn_stores - {"self"})
                    & ((local_vars or set()) - set(nested_defs))
                )
                lifted_body: list[ast.stmt] = [copy.deepcopy(s) for s in nfn.body] or [ast.Pass()]
                lfn_args: list[ast.arg] = [ast.arg(arg="self")]
                call_args: list[ast.expr] = []
                first_fn_n = ""
                if free_caps:
                    cap_map_n: dict[str, str] = {}
                    for p_name in free_caps:
                        fname = f"_cb_{cid}_{p_name}"
                        cap_fields.append(fname)
                        if var_types is not None and p_name in var_types:
                            cap_field_types[fname] = var_types[p_name]
                        cap_map_n[p_name] = fname
                        if not first_fn_n:
                            first_fn_n = fname
                        pre_stmts.append(
                            ast.Expr(
                                value=ast.Call(
                                    func=ast.Attribute(
                                        value=ast.Attribute(
                                            value=ast.Name("self", ast.Load()),
                                            attr=fname,
                                            ctx=ast.Load(),
                                        ),
                                        attr="append",
                                        ctx=ast.Load(),
                                    ),
                                    args=[ast.Name(id=p_name, ctx=ast.Load())],
                                    keywords=[],
                                )
                            )
                        )
                    idx_expr_n = ast.Call(
                        func=ast.Name("int", ast.Load()),
                        args=[ast.Name("arg", ast.Load())],
                        keywords=[],
                    )

                    class _NRepl(ast.NodeTransformer):
                        def visit_Name(self, n: ast.Name) -> ast.AST:
                            if n.id in cap_map_n and isinstance(n.ctx, ast.Load):
                                return ast.copy_location(
                                    ast.Subscript(
                                        value=ast.Attribute(
                                            value=ast.Name("self", ast.Load()),
                                            attr=cap_map_n[n.id],
                                            ctx=ast.Load(),
                                        ),
                                        slice=copy.deepcopy(idx_expr_n),
                                        ctx=ast.Load(),
                                    ),
                                    n,
                                )
                            return n

                    repl_n = _NRepl()
                    lifted_body = [repl_n.visit(s) for s in lifted_body]
                    lfn_args.append(
                        ast.arg(arg="arg", annotation=ast.Name(id="str", ctx=ast.Load()))
                    )
                    call_args.append(ast.Name(id="arg", ctx=ast.Load()))
                    extra_arg = ast.Call(
                        func=ast.Name("str", ast.Load()),
                        args=[
                            ast.BinOp(
                                left=ast.Call(
                                    func=ast.Name("len", ast.Load()),
                                    args=[
                                        ast.Attribute(
                                            value=ast.Name("self", ast.Load()),
                                            attr=first_fn_n,
                                            ctx=ast.Load(),
                                        )
                                    ],
                                    keywords=[],
                                ),
                                op=ast.Sub(),
                                right=ast.Constant(1),
                            )
                        ],
                        keywords=[],
                    )
                lfn_name = f"_cb_fn_{cid}"
                lifted_fn = ast.FunctionDef(
                    name=lfn_name,
                    args=ast.arguments(
                        posonlyargs=[],
                        args=lfn_args,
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
                extra_methods.append(lifted_fn)
                lifted_nested.add(nfn.name)
                if lifted_info is not None:
                    lifted_info[nfn.name] = (cid, first_fn_n)
                cb_cases.append(
                    (
                        cid,
                        [
                            ast.Expr(
                                value=ast.Call(
                                    func=ast.Attribute(
                                        value=ast.Name("self", ast.Load()),
                                        attr=lfn_name,
                                        ctx=ast.Load(),
                                    ),
                                    args=call_args,
                                    keywords=[],
                                )
                            )
                        ],
                    )
                )
            else:
                cb_cases.append(
                    (
                        cid,
                        [ast.Expr(value=ast.Call(func=copy.deepcopy(expr), args=[], keywords=[]))],
                    )
                )
        else:
            args_list: list[ast.expr] = [ast.Name(id="arg", ctx=ast.Load())] if pass_arg else []
            call_target: ast.expr = copy.deepcopy(expr)
            if (
                not pass_arg
                and pre_stmts is not None
                and isinstance(expr, ast.Attribute)
                and isinstance(expr.value, ast.Name)
                and local_vars is not None
                and expr.value.id in local_vars
                and expr.value.id != "self"
                and var_types is not None
                and expr.value.id in var_types
            ):
                p_name = expr.value.id
                fname = f"_cb_{cid}_{p_name}"
                cap_fields.append(fname)
                cap_field_types[fname] = var_types[p_name]
                pre_stmts.append(
                    ast.Expr(
                        value=ast.Call(
                            func=ast.Attribute(
                                value=ast.Attribute(
                                    value=ast.Name("self", ast.Load()),
                                    attr=fname,
                                    ctx=ast.Load(),
                                ),
                                attr="append",
                                ctx=ast.Load(),
                            ),
                            args=[ast.Name(id=p_name, ctx=ast.Load())],
                            keywords=[],
                        )
                    )
                )
                call_target = ast.Attribute(
                    value=ast.Subscript(
                        value=ast.Attribute(
                            value=ast.Name("self", ast.Load()),
                            attr=fname,
                            ctx=ast.Load(),
                        ),
                        slice=ast.Call(
                            func=ast.Name("int", ast.Load()),
                            args=[ast.Name("arg", ast.Load())],
                            keywords=[],
                        ),
                        ctx=ast.Load(),
                    ),
                    attr=expr.attr,
                    ctx=ast.Load(),
                )
                extra_arg = ast.Call(
                    func=ast.Name("str", ast.Load()),
                    args=[
                        ast.BinOp(
                            left=ast.Call(
                                func=ast.Name("len", ast.Load()),
                                args=[
                                    ast.Attribute(
                                        value=ast.Name("self", ast.Load()),
                                        attr=fname,
                                        ctx=ast.Load(),
                                    )
                                ],
                                keywords=[],
                            ),
                            op=ast.Sub(),
                            right=ast.Constant(1),
                        )
                    ],
                    keywords=[],
                )
            ev_attr_stmts: list[ast.stmt] = []
            if (
                for_bind
                and not pass_arg
                and isinstance(expr, ast.Attribute)
                and isinstance(expr.value, ast.Name)
                and expr.value.id == "self"
            ):
                meth_b = cls_methods.get(expr.attr)
                if meth_b is not None and len(meth_b.args.args) == 2:
                    ev_arg_b = meth_b.args.args[1]
                    ann_b = ev_arg_b.annotation
                    not_prim_b = not (
                        isinstance(ann_b, ast.Name) and ann_b.id in ("int", "float", "bool")
                    )
                    if ev_cls_name is not None and not_prim_b:
                        if ann_b is None:
                            ev_arg_b.annotation = ast.Name(id=ev_cls_name, ctx=ast.Load())
                        ev_attr_stmts = ast.parse(
                            f"_ep_{cid} = arg.split(',') if len(arg) > 0 else []\n"
                            f"_evb_{cid} = {ev_cls_name}("
                            f"x=int(_ep_{cid}[0]) if len(_ep_{cid}) > 0 "
                            f"and len(_ep_{cid}[0]) > 0 else 0, "
                            f"y=int(_ep_{cid}[1]) if len(_ep_{cid}) > 1 "
                            f"and len(_ep_{cid}[1]) > 0 else 0, "
                            f"width=int(_ep_{cid}[2]) if len(_ep_{cid}) > 2 "
                            f"and len(_ep_{cid}[2]) > 0 else 0, "
                            f"height=int(_ep_{cid}[3]) if len(_ep_{cid}) > 3 "
                            f"and len(_ep_{cid}[3]) > 0 else 0, "
                            f"delta=int(_ep_{cid}[4]) if len(_ep_{cid}) > 4 "
                            f"and len(_ep_{cid}[4]) > 0 else 0, "
                            f"num=int(_ep_{cid}[5]) if len(_ep_{cid}) > 5 "
                            f"and len(_ep_{cid}[5]) > 0 else 0, "
                            f"keysym=_ep_{cid}[6] if len(_ep_{cid}) > 6 else '', "
                            f"char=_ep_{cid}[7] if len(_ep_{cid}) > 7 else '')\n"
                        ).body
                        args_list = [ast.Name(id=f"_evb_{cid}", ctx=ast.Load())]
                    elif ev_cls_name is None and not_prim_b:
                        ev_used_b = any(
                            isinstance(n, ast.Name)
                            and n.id == ev_arg_b.arg
                            and isinstance(n.ctx, ast.Load)
                            for st_b in meth_b.body
                            for n in ast.walk(st_b)
                        )
                        if not ev_used_b:
                            if ann_b is None:
                                ev_arg_b.annotation = ast.Name(id="str", ctx=ast.Load())
                            if not meth_b.args.defaults:
                                meth_b.args.defaults.append(ast.Constant(""))
            call = ast.Call(func=call_target, args=args_list, keywords=[])
            cb_cases.append((cid, [*ev_attr_stmts, ast.Expr(value=call)]))
        return cid, extra_arg

    local_cmd_helpers: set[str] = set()
    for m_h in stmt.body:
        if not isinstance(m_h, ast.FunctionDef) or m_h.name == "__init__":
            continue
        h_args = m_h.args.args
        cmd_idx = next((i for i, a in enumerate(h_args) if a.arg == "command"), -1)
        if cmd_idx < 0:
            continue
        cmd_arg = h_args[cmd_idx]
        ann_c = cmd_arg.annotation
        is_cb_ann = (
            (isinstance(ann_c, ast.Name) and ann_c.id == "Callable")
            or (
                isinstance(ann_c, ast.Subscript)
                and isinstance(ann_c.value, ast.Name)
                and ann_c.value.id in ("Callable", "Optional")
            )
            or isinstance(ann_c, ast.BinOp)
        )
        forwards_cmd = any(
            isinstance(nd, ast.Call)
            and any(
                kw.arg == "command"
                and isinstance(kw.value, ast.Name)
                and kw.value.id == "command"
                for kw in nd.keywords
            )
            for nd in ast.walk(m_h)
        )
        if not (is_cb_ann or forwards_cmd):
            continue
        local_cmd_helpers.add(m_h.name)
        def_off = len(h_args) - len(m_h.args.defaults)
        cmd_arg.arg = "cb_id"
        cmd_arg.annotation = ast.Name(id="int", ctx=ast.Load())
        if cmd_idx >= def_off:
            m_h.args.defaults[cmd_idx - def_off] = ast.Constant(0)
        elif cmd_idx == len(h_args) - 1:
            m_h.args.defaults.append(ast.Constant(0))
        if not any(a.arg == "cb_arg" for a in h_args):
            h_args.append(ast.arg(arg="cb_arg", annotation=ast.Name(id="str", ctx=ast.Load())))
            m_h.args.defaults.append(ast.Constant(""))

        _has_self_h = bool(h_args and h_args[0].arg == "self")
        _cb_owner_ctors_h = (
            f"{_CTK_PREFIX}CTkButton",
            f"{_CTK_PREFIX}CTkSegmentedButton",
            f"{_CTK_PREFIX}CTkCheckBox",
            f"{_CTK_PREFIX}CTkSwitch",
            f"{_CTK_PREFIX}CTkSlider",
            f"{_CTK_PREFIX}CTkOptionMenu",
            "mod_tkinter__Button",
            "mod_tkinter__ttk__Button",
            "mod_tkinter__ttk__Checkbutton",
        )

        class _FwdCmdRw(ast.NodeTransformer):
            def __init__(self, has_self: bool, owner_ctors: tuple[str, ...]) -> None:
                self._has_self = has_self
                self._owner_ctors = owner_ctors

            def visit_Call(self, cnode: ast.Call) -> ast.AST:
                cnode = self.generic_visit(cnode)  # type: ignore[assignment]
                if any(
                    kw.arg == "command"
                    and isinstance(kw.value, ast.Name)
                    and kw.value.id == "command"
                    for kw in cnode.keywords
                ):
                    nkws: list[ast.keyword] = []
                    for kw in cnode.keywords:
                        if (
                            kw.arg == "command"
                            and isinstance(kw.value, ast.Name)
                            and kw.value.id == "command"
                        ):
                            nkws.append(
                                ast.keyword(
                                    arg="cb_id",
                                    value=ast.Name(id="cb_id", ctx=ast.Load()),
                                )
                            )
                            nkws.append(
                                ast.keyword(
                                    arg="cb_arg",
                                    value=ast.Name(id="cb_arg", ctx=ast.Load()),
                                )
                            )
                            if (
                                self._has_self
                                and isinstance(cnode.func, ast.Name)
                                and cnode.func.id in self._owner_ctors
                                and not any(k.arg == "cb_owner" for k in cnode.keywords)
                            ):
                                nkws.append(
                                    ast.keyword(
                                        arg="cb_owner",
                                        value=ast.Name(id="self", ctx=ast.Load()),
                                    )
                                )
                        else:
                            nkws.append(kw)
                    cnode.keywords = nkws
                return cnode

        _FwdCmdRw(_has_self_h, _cb_owner_ctors_h).visit(m_h)
        ast.fix_missing_locations(m_h)

    class _CbRewrite(ast.NodeTransformer):
        def __init__(self) -> None:
            self._pre: list[ast.stmt] = []
            self._non_str_vars: set[str] = set()
            self._local_vars: set[str] = set()
            self._var_types: dict[str, str] = {}
            self._nested_defs: dict[str, ast.FunctionDef] = {}
            self._nested_loads: dict[str, int] = {}
            self._lifted_nested: set[str] = set()
            self._lifted_info: dict[str, tuple[int, str]] = {}
            self._has_self: bool = False

        def _rewrite_body(self, stmts: list[ast.stmt]) -> list[ast.stmt]:
            out: list[ast.stmt] = []
            for s in stmts:
                self._pre = []
                ns = self.visit(s)
                if self._pre:
                    out.extend(self._pre)
                    self._pre = []
                if isinstance(ns, list):
                    out.extend(ns)
                elif ns is not None:
                    out.append(ns)
            return out

        def visit_If(self, node: ast.If) -> ast.AST:
            node.test = self.visit(node.test)
            node.body = self._rewrite_body(node.body)
            node.orelse = self._rewrite_body(node.orelse)
            return node

        def visit_For(self, node: ast.For) -> ast.AST:
            node.iter = self.visit(node.iter)
            node.body = self._rewrite_body(node.body)
            node.orelse = self._rewrite_body(node.orelse)
            return node

        def visit_While(self, node: ast.While) -> ast.AST:
            node.test = self.visit(node.test)
            node.body = self._rewrite_body(node.body)
            node.orelse = self._rewrite_body(node.orelse)
            return node

        def visit_Try(self, node: ast.Try) -> ast.AST:
            node.body = self._rewrite_body(node.body)
            for h in node.handlers:
                h.body = self._rewrite_body(h.body)
            node.orelse = self._rewrite_body(node.orelse)
            node.finalbody = self._rewrite_body(node.finalbody)
            return node

        def visit_With(self, node: ast.With) -> ast.AST:
            node.body = self._rewrite_body(node.body)
            return node

        def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
            saved_pre = self._pre
            self._pre = []
            node.body = self._rewrite_body(node.body)
            self._pre = saved_pre
            return node

        def visit_Call(self, node: ast.Call) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            is_ctk_ctor = isinstance(node.func, ast.Name) and node.func.id in (
                f"{_CTK_PREFIX}CTkButton",
                f"{_CTK_PREFIX}CTkSegmentedButton",
                f"{_CTK_PREFIX}CTkCheckBox",
                f"{_CTK_PREFIX}CTkSwitch",
                f"{_CTK_PREFIX}CTkSlider",
                f"{_CTK_PREFIX}CTkOptionMenu",
                f"{_CTK_PREFIX}CTkScrollbar",
                "mod_tkinter__Button",
                "mod_tkinter__ttk__Button",
                "mod_tkinter__Checkbutton",
                "mod_tkinter__Radiobutton",
                "mod_tkinter__ttk__Checkbutton",
                "mod_tkinter__ttk__Radiobutton",
                "mod_tkinter__Scrollbar",
                "mod_tkinter__ttk__Scrollbar",
                "mod_tkinter__OptionMenu",
                "mod_tkinter__Spinbox",
                "mod_tkinter__ttk__Spinbox",
                "mod_tkinter__Scale",
                "mod_tkinter__ttk__Scale",
                "mod_tkinter__Text",
                "mod_tkinter__Button",
        "mod_tkinter__ttk__Button",
        f"{_CTK_PREFIX}CTkButton",
        "mod_tkinter__Canvas",
                "mod_tkinter__Listbox",
                "mod_tkinter__ttk__Treeview",
                *_ubtn_cls,
            )
            is_cfg = isinstance(node.func, ast.Attribute) and node.func.attr in (
                "configure",
                "config",
            )
            is_add_cmd = isinstance(node.func, ast.Attribute) and (
                node.func.attr in ("add_command", "heading", "_btn", "_create_icon_btn")
                or node.func.attr in local_cmd_helpers
            )
            if is_ctk_ctor or (
                (is_cfg or is_add_cmd)
                and any(
                    kw.arg in ("command", "xscrollcommand", "yscrollcommand", "image", "font")
                    for kw in node.keywords
                )
            ):
                pass_arg = (
                    is_ctk_ctor
                    and isinstance(node.func, ast.Name)
                    and node.func.id.endswith(
                        (
                            "CTkSegmentedButton",
                            "CTkOptionMenu",
                            "mod_tkinter__OptionMenu",
                            "CTkSlider",
                            "mod_tkinter__Scale",
                            "mod_tkinter__ttk__Scale",
                        )
                    )
                )
                new_kws: list[ast.keyword] = []
                for kw in node.keywords:
                    if is_cfg and kw.arg in ("xscrollcommand", "yscrollcommand", "font"):
                        continue
                    if is_cfg and kw.arg == "image":
                        if isinstance(kw.value, ast.Constant) and kw.value.value == "":
                            new_kws.append(
                                ast.keyword(arg="clear_image", value=ast.Constant(True))
                            )
                            continue
                        new_kws.append(kw)
                        continue
                    if is_ctk_ctor and kw.arg in ("xscrollcommand", "yscrollcommand"):
                        continue
                    if kw.arg == "command":
                        cb_val = _desugar_self_partial(kw.value)
                        if (
                            is_ctk_ctor
                            or is_add_cmd
                            or isinstance(cb_val, ast.Attribute)
                            or _is_simple_event_lambda(cb_val)
                        ):
                            cid, extra = reg_cb(
                                cb_val,
                                pass_arg=pass_arg,
                                pre_stmts=self._pre,
                                non_str_vars=self._non_str_vars,
                                local_vars=self._local_vars,
                                var_types=self._var_types,
                                nested_defs=self._nested_defs,
                                nested_loads=self._nested_loads,
                                lifted_nested=self._lifted_nested,
                                lifted_info=self._lifted_info,
                            )
                            new_kws.append(ast.keyword(arg="cb_id", value=ast.Constant(cid)))
                            if extra is not None and not pass_arg:
                                new_kws.append(ast.keyword(arg="cb_arg", value=extra))
                            if (
                                (
                                    (
                                        is_ctk_ctor
                                        and isinstance(node.func, ast.Name)
                                        and node.func.id
                                        in (
                                            f"{_CTK_PREFIX}CTkButton",
                                            f"{_CTK_PREFIX}CTkSegmentedButton",
                                            f"{_CTK_PREFIX}CTkCheckBox",
                                            f"{_CTK_PREFIX}CTkSwitch",
                                            f"{_CTK_PREFIX}CTkSlider",
                                            f"{_CTK_PREFIX}CTkOptionMenu",
                                            "mod_tkinter__Button",
                                            "mod_tkinter__Checkbutton",
                                            "mod_tkinter__Radiobutton",
                                            "mod_tkinter__Scale",
                                            "mod_tkinter__OptionMenu",
                                            "mod_tkinter__ttk__Button",
                                            "mod_tkinter__ttk__Checkbutton",
                                            "mod_tkinter__ttk__Radiobutton",
                                            "mod_tkinter__ttk__Scale",
                                            *_ubtn_cls,
                                        )
                                    )
                                    or (
                                        isinstance(node.func, ast.Attribute)
                                        and node.func.attr
                                        in ("configure", "config", "add_command", "heading")
                                    )
                                )
                                and self._has_self
                                and is_widget_owner
                                and not any(k.arg == "cb_owner" for k in new_kws)
                            ):
                                new_kws.append(
                                    ast.keyword(
                                        arg="cb_owner",
                                        value=ast.Name(id="self", ctx=ast.Load()),
                                    )
                                )
                        else:
                            new_kws.append(kw)
                    else:
                        new_kws.append(kw)
                node.keywords = new_kws
            elif (
                isinstance(node.func, ast.Attribute)
                and node.func.attr in ("bind", "bind_all")
                and len(node.args) == 2
            ):
                bind_val = _desugar_self_partial(node.args[1], for_bind=True)
                is_supported_bind_ev = (
                    isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)
                    and node.args[0].value.startswith("<")
                    and node.args[0].value.endswith(">")
                )
                is_owner_bind_method = (
                    is_widget_owner
                    and self._has_self
                    and is_supported_bind_ev
                    and isinstance(bind_val, ast.Attribute)
                    and isinstance(bind_val.value, ast.Name)
                    and bind_val.value.id == "self"
                    and bind_val.attr in cls_methods
                    and len(cls_methods[bind_val.attr].args.args) in (1, 2)
                )
                if (
                    is_ctk_root
                    or is_owner_bind_method
                    or _is_simple_event_lambda(bind_val)
                    or (isinstance(bind_val, ast.Name) and bind_val.id in self._nested_defs)
                ):
                    cid, extra = reg_cb(
                        bind_val,
                        for_bind=True,
                        pre_stmts=self._pre,
                        non_str_vars=self._non_str_vars,
                        local_vars=self._local_vars,
                        var_types=self._var_types,
                        nested_defs=self._nested_defs,
                        nested_loads=self._nested_loads,
                        lifted_nested=self._lifted_nested,
                        lifted_info=self._lifted_info,
                    )
                    node.func.attr = "bind_cb" if node.func.attr == "bind" else "bind_all_cb"
                    node.args = [node.args[0], ast.Constant(cid)]
                    if extra is not None:
                        node.args.append(extra)
                    node.keywords = [kw for kw in node.keywords if kw.arg != "add"]
                    if (
                        node.func.attr in ("bind_cb", "bind_all_cb")
                        and is_widget_owner
                        and self._has_self
                        and not is_ctk_root
                        and not any(kw.arg == "bind_owner" for kw in node.keywords)
                    ):
                        node.keywords.append(
                            ast.keyword(
                                arg="bind_owner",
                                value=ast.Name(id="self", ctx=ast.Load()),
                            )
                        )
            elif (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "tag_bind"
                and len(node.args) == 3
            ):
                tbind_val = _desugar_self_partial(node.args[2], for_bind=True)
                if is_ctk_root or _is_simple_event_lambda(tbind_val):
                    cid, extra = reg_cb(
                        tbind_val,
                        for_bind=True,
                        pre_stmts=self._pre,
                        non_str_vars=self._non_str_vars,
                        local_vars=self._local_vars,
                        var_types=self._var_types,
                    )
                    node.func.attr = "tag_bind_cb"
                    node.args = [node.args[0], node.args[1], ast.Constant(cid)]
                    if extra is not None:
                        node.args.append(extra)
                    if (
                        is_widget_owner
                        and self._has_self
                        and not is_ctk_root
                        and not any(kw.arg == "bind_owner" for kw in node.keywords)
                    ):
                        node.keywords.append(
                            ast.keyword(
                                arg="bind_owner",
                                value=ast.Name(id="self", ctx=ast.Load()),
                            )
                        )
            elif (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "protocol"
                and len(node.args) == 2
                and (
                    is_ctk_root
                    or isinstance(node.args[1], ast.Attribute)
                    or _is_simple_event_lambda(node.args[1])
                )
            ):
                cid, _ = reg_cb(
                    node.args[1],
                    pre_stmts=self._pre,
                    non_str_vars=self._non_str_vars,
                    local_vars=self._local_vars,
                    var_types=self._var_types,
                )
                node.func.attr = "protocol_cb"
                node.args = [node.args[0], ast.Constant(cid)]
                if (
                    is_widget_owner
                    and self._has_self
                    and not is_ctk_root
                    and not any(kw.arg == "cb_owner" for kw in node.keywords)
                ):
                    node.keywords.append(
                        ast.keyword(
                            arg="cb_owner",
                            value=ast.Name(id="self", ctx=ast.Load()),
                        )
                    )
            elif (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "after"
                and len(node.args) == 2
                and (
                    is_ctk_root
                    or isinstance(node.args[1], ast.Attribute)
                    or _is_simple_event_lambda(node.args[1])
                    or (
                        isinstance(node.args[1], ast.Name)
                        and node.args[1].id in self._nested_defs
                    )
                )
            ):
                cid, extra_a = reg_cb(
                    node.args[1],
                    pre_stmts=self._pre,
                    non_str_vars=self._non_str_vars,
                    local_vars=self._local_vars,
                    var_types=self._var_types,
                    nested_defs=self._nested_defs,
                    nested_loads=self._nested_loads,
                    lifted_nested=self._lifted_nested,
                    lifted_info=self._lifted_info,
                )
                node.func.attr = "after_cb"
                node.args = [node.args[0], ast.Constant(cid)]
                if extra_a is not None:
                    node.args.append(extra_a)
                if self._has_self and is_widget_owner and not any(
                    kw.arg == "cb_owner" for kw in node.keywords
                ):
                    node.keywords.append(
                        ast.keyword(
                            arg="cb_owner",
                            value=ast.Name(id="self", ctx=ast.Load()),
                        )
                    )
            elif (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "after_idle"
                and len(node.args) == 1
                and not node.keywords
                and (
                    is_ctk_root
                    or isinstance(node.args[0], ast.Attribute)
                    or _is_simple_event_lambda(node.args[0])
                    or (
                        isinstance(node.args[0], ast.Name)
                        and node.args[0].id in self._nested_defs
                    )
                )
            ):
                cid, extra_ai = reg_cb(
                    node.args[0],
                    pre_stmts=self._pre,
                    non_str_vars=self._non_str_vars,
                    local_vars=self._local_vars,
                    var_types=self._var_types,
                    nested_defs=self._nested_defs,
                    nested_loads=self._nested_loads,
                    lifted_nested=self._lifted_nested,
                    lifted_info=self._lifted_info,
                )
                node.func.attr = "after_cb"
                node.args = [ast.Constant(0), ast.Constant(cid)]
                if extra_ai is not None:
                    node.args.append(extra_ai)
                if self._has_self and is_widget_owner and not any(
                    kw.arg == "cb_owner" for kw in node.keywords
                ):
                    node.keywords.append(
                        ast.keyword(
                            arg="cb_owner",
                            value=ast.Name(id="self", ctx=ast.Load()),
                        )
                    )
            elif (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "trace_add"
                and len(node.args) == 2
                and not node.keywords
                and (
                    (
                        isinstance(node.args[1], ast.Attribute)
                        and (is_ctk_root or is_widget_owner)
                    )
                    or _is_trace_callback_lambda(node.args[1])
                )
            ):
                cid, _ = reg_cb(
                    node.args[1],
                    pre_stmts=self._pre,
                    non_str_vars=self._non_str_vars,
                    local_vars=self._local_vars,
                    var_types=self._var_types,
                )
                node.func.attr = "trace_add_cb"
                node.args = [node.args[0], ast.Constant(cid)]
                if self._has_self and (is_ctk_root or is_widget_owner):
                    node.keywords.append(
                        ast.keyword(
                            arg="trace_owner",
                            value=ast.Name(id="self", ctx=ast.Load()),
                        )
                    )
            return node

    def _is_str_ann(ann: ast.expr | None) -> bool:
        return isinstance(ann, ast.Name) and ann.id == "str"

    def _record_vtype(
        vtypes_map: dict[str, str], str_set: set[str], nm: str, ty: str
    ) -> None:
        if nm in str_set:
            return
        if nm in vtypes_map and vtypes_map[nm] != ty:
            vtypes_map[nm] = ""
        else:
            vtypes_map[nm] = ty

    cb_rw = _CbRewrite()
    for m in stmt.body:
        if isinstance(m, ast.FunctionDef):
            lvars: set[str] = {
                a.arg for a in (*m.args.posonlyargs, *m.args.args, *m.args.kwonlyargs)
            } - {"self"}
            nsvars: set[str] = {
                a.arg
                for a in (*m.args.posonlyargs, *m.args.args, *m.args.kwonlyargs)
                if a.annotation is not None and not _is_str_ann(a.annotation)
            }
            vtypes: dict[str, str] = {}
            str_vars: set[str] = {
                a.arg
                for a in (*m.args.posonlyargs, *m.args.args, *m.args.kwonlyargs)
                if _is_str_ann(a.annotation)
            }
            list_of_tuples: dict[str, ast.List | ast.Tuple] = {}
            for sub in ast.walk(m):
                if (
                    isinstance(sub, ast.AnnAssign)
                    and isinstance(sub.target, ast.Name)
                    and _is_str_ann(sub.annotation)
                ):
                    str_vars.add(sub.target.id)
                elif (
                    isinstance(sub, ast.Assign)
                    and len(sub.targets) == 1
                    and isinstance(sub.targets[0], ast.Name)
                ):
                    if (
                        isinstance(sub.value, ast.Constant)
                        and isinstance(sub.value.value, str)
                    ) or isinstance(sub.value, ast.JoinedStr):
                        str_vars.add(sub.targets[0].id)
                    elif (
                        isinstance(sub.value, (ast.List, ast.Tuple))
                        and sub.value.elts
                        and all(isinstance(el, ast.Tuple) for el in sub.value.elts)
                    ):
                        tup_lens = {len(cast(ast.Tuple, el).elts) for el in sub.value.elts}
                        if len(tup_lens) == 1 and next(iter(tup_lens)) > 0:
                            list_of_tuples[sub.targets[0].id] = sub.value
            for sub in ast.walk(m):
                if isinstance(sub, ast.For):
                    if isinstance(sub.target, ast.Name) and isinstance(
                        sub.iter, (ast.List, ast.Tuple)
                    ):
                        if any(
                            isinstance(el, ast.Constant) and isinstance(el.value, str)
                            for el in sub.iter.elts
                        ):
                            str_vars.add(sub.target.id)
                    elif isinstance(sub.target, ast.Tuple):
                        seq0: ast.List | ast.Tuple | None = (
                            sub.iter
                            if isinstance(sub.iter, (ast.List, ast.Tuple))
                            else (
                                list_of_tuples.get(sub.iter.id)
                                if isinstance(sub.iter, ast.Name)
                                else None
                            )
                        )
                        if (
                            seq0 is not None
                            and seq0.elts
                            and all(
                                isinstance(el, ast.Tuple)
                                and len(el.elts) == len(sub.target.elts)
                                for el in seq0.elts
                            )
                        ):
                            for idx_t0, t_el0 in enumerate(sub.target.elts):
                                if isinstance(t_el0, ast.Name) and any(
                                    isinstance(cast(ast.Tuple, el).elts[idx_t0], ast.Constant)
                                    and isinstance(
                                        cast(ast.Constant, cast(ast.Tuple, el).elts[idx_t0]).value,
                                        str,
                                    )
                                    for el in seq0.elts
                                ):
                                    str_vars.add(t_el0.id)

            for sub in ast.walk(m):
                if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                    lvars.add(sub.id)
                if (
                    isinstance(sub, ast.AnnAssign)
                    and isinstance(sub.target, ast.Name)
                    and not _is_str_ann(sub.annotation)
                ):
                    nsvars.add(sub.target.id)
                elif (
                    isinstance(sub, ast.Assign)
                    and len(sub.targets) == 1
                    and isinstance(sub.targets[0], ast.Name)
                    and (
                        isinstance(sub.value, (ast.Dict, ast.List, ast.Set, ast.Tuple))
                        or (
                            isinstance(sub.value, ast.Constant)
                            and not isinstance(sub.value.value, str)
                        )
                        or (
                            isinstance(sub.value, ast.Call)
                            and isinstance(sub.value.func, ast.Name)
                            and (
                                sub.value.func.id.startswith(
                                    ("mod_tkinter__", _CTK_PREFIX, "mod_ttkbootstrap__")
                                )
                                or sub.value.func.id in _top_inits
                            )
                        )
                    )
                ):
                    nsvars.add(sub.targets[0].id)
                    pt_asg = _const_prim_type(sub.value)
                    if pt_asg is not None:
                        _record_vtype(vtypes, str_vars, sub.targets[0].id, pt_asg)
                    elif (
                        isinstance(sub.value, ast.Call)
                        and isinstance(sub.value.func, ast.Name)
                        and (
                            sub.value.func.id.startswith(
                                ("mod_tkinter__", _CTK_PREFIX, "mod_ttkbootstrap__")
                            )
                            or sub.value.func.id in _top_inits
                        )
                    ):
                        _record_vtype(vtypes, str_vars, sub.targets[0].id, sub.value.func.id)
                elif isinstance(sub, ast.For):
                    if (
                        isinstance(sub.target, ast.Name)
                        and isinstance(sub.iter, ast.Call)
                        and isinstance(sub.iter.func, ast.Name)
                        and sub.iter.func.id == "range"
                    ):
                        if sub.target.id not in str_vars:
                            nsvars.add(sub.target.id)
                            _record_vtype(vtypes, str_vars, sub.target.id, "int")
                    elif (
                        isinstance(sub.target, ast.Tuple)
                        and len(sub.target.elts) == 2
                        and isinstance(sub.target.elts[0], ast.Name)
                        and isinstance(sub.iter, ast.Call)
                        and isinstance(sub.iter.func, ast.Name)
                        and sub.iter.func.id == "enumerate"
                    ):
                        if sub.target.elts[0].id not in str_vars:
                            nsvars.add(sub.target.elts[0].id)
                            _record_vtype(vtypes, str_vars, sub.target.elts[0].id, "int")
                    elif isinstance(sub.target, ast.Name) and isinstance(
                        sub.iter, (ast.List, ast.Tuple)
                    ):
                        pt_f = _const_list_prim_type(sub.iter.elts)
                        if pt_f is not None and sub.target.id not in str_vars:
                            nsvars.add(sub.target.id)
                            _record_vtype(vtypes, str_vars, sub.target.id, pt_f)
                    elif isinstance(sub.target, ast.Tuple):
                        seq: ast.List | ast.Tuple | None = (
                            sub.iter
                            if isinstance(sub.iter, (ast.List, ast.Tuple))
                            else (
                                list_of_tuples.get(sub.iter.id)
                                if isinstance(sub.iter, ast.Name)
                                else None
                            )
                        )
                        if (
                            seq is not None
                            and seq.elts
                            and all(
                                isinstance(el, ast.Tuple)
                                and len(el.elts) == len(sub.target.elts)
                                for el in seq.elts
                            )
                        ):
                            for idx_t, t_el in enumerate(sub.target.elts):
                                if isinstance(t_el, ast.Name):
                                    pt_t = _const_list_prim_type(
                                        [cast(ast.Tuple, el).elts[idx_t] for el in seq.elts]
                                    )
                                    if pt_t is not None and t_el.id not in str_vars:
                                        nsvars.add(t_el.id)
                                        _record_vtype(vtypes, str_vars, t_el.id, pt_t)
            vtypes = {k: v for k, v in vtypes.items() if v}
            direct_called_m: set[str] = {
                nd.func.id
                for nd in ast.walk(m)
                if isinstance(nd, ast.Call) and isinstance(nd.func, ast.Name)
            }
            nested_defs_m: dict[str, ast.FunctionDef] = {
                s.name: s
                for s in m.body
                if isinstance(s, ast.FunctionDef) and s.name not in direct_called_m
            }
            nested_loads_m: dict[str, int] = {
                nm: sum(
                    1
                    for nd in ast.walk(m)
                    if isinstance(nd, ast.Name)
                    and nd.id == nm
                    and isinstance(nd.ctx, ast.Load)
                )
                for nm in nested_defs_m
            }
            lifted_nested_m: set[str] = set()
            lifted_info_m: dict[str, tuple[int, str]] = {}
            cb_rw._non_str_vars = nsvars
            cb_rw._local_vars = lvars
            cb_rw._var_types = vtypes
            cb_rw._nested_defs = nested_defs_m
            cb_rw._nested_loads = nested_loads_m
            cb_rw._lifted_nested = lifted_nested_m
            cb_rw._lifted_info = lifted_info_m
            cb_rw._has_self = bool(m.args.args and m.args.args[0].arg == "self")
            m.body = cb_rw._rewrite_body(m.body)
            if lifted_nested_m:
                still_used: set[str] = set()
                for s in m.body:
                    if isinstance(s, ast.FunctionDef) and s.name in lifted_nested_m:
                        continue
                    for nd in ast.walk(s):
                        if isinstance(nd, ast.Name) and nd.id in lifted_nested_m:
                            still_used.add(nd.id)
                m.body = [
                    s
                    for s in m.body
                    if not (
                        isinstance(s, ast.FunctionDef)
                        and s.name in lifted_nested_m
                        and s.name not in still_used
                    )
                ]

    if extra_methods:
        stmt.body.extend(extra_methods)

    if cap_fields:
        init_fn = next(
            (m for m in stmt.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"),
            None,
        )
        if init_fn is not None:
            init_stmts: list[ast.stmt] = []
            for fn in cap_fields:
                tgt_attr = ast.Attribute(
                    value=ast.Name("self", ast.Load()), attr=fn, ctx=ast.Store()
                )
                if fn in cap_field_types:
                    init_stmts.append(
                        ast.AnnAssign(
                            target=tgt_attr,
                            annotation=ast.Subscript(
                                value=ast.Name("list", ctx=ast.Load()),
                                slice=ast.Name(cap_field_types[fn], ctx=ast.Load()),
                                ctx=ast.Load(),
                            ),
                            value=ast.List(elts=[], ctx=ast.Load()),
                            simple=0,
                        )
                    )
                else:
                    init_stmts.append(
                        ast.Assign(
                            targets=[tgt_attr],
                            value=ast.List(elts=[], ctx=ast.Load()),
                        )
                    )
            ins_idx = 1 if (
                init_fn.body
                and isinstance(init_fn.body[0], ast.Expr)
                and isinstance(init_fn.body[0].value, ast.Call)
                and isinstance(init_fn.body[0].value.func, ast.Attribute)
                and init_fn.body[0].value.func.attr == "__init__"
            ) else 0
            init_fn.body[ins_idx:ins_idx] = init_stmts
            ast.fix_missing_locations(init_fn)

    has_rib_cb = any(
        isinstance(m, ast.FunctionDef) and m.name == "_dispatch_ribbon_cb" for m in stmt.body
    )
    if (cb_cases or has_rib_cb) and not any(
        isinstance(m, ast.FunctionDef) and m.name == "_dispatch_cb" for m in stmt.body
    ):
        dispatch_body: list[ast.stmt] = []
        if has_rib_cb:
            dispatch_body.append(
                ast.If(
                    test=ast.Compare(
                        left=ast.Name(id="cb_id", ctx=ast.Load()),
                        ops=[ast.Lt()],
                        comparators=[ast.Constant(0)],
                    ),
                    body=[
                        ast.Expr(
                            ast.Call(
                                func=ast.Attribute(
                                    ast.Name(id="self", ctx=ast.Load()),
                                    "_dispatch_ribbon_cb",
                                    ast.Load(),
                                ),
                                args=[
                                    ast.UnaryOp(
                                        op=ast.USub(),
                                        operand=ast.Name("cb_id", ast.Load()),
                                    )
                                ],
                                keywords=[],
                            )
                        ),
                        ast.Return(),
                    ],
                    orelse=[],
                )
            )
        for cid, c_stmts in cb_cases:
            cond = ast.Compare(
                left=ast.Name(id="cb_id", ctx=ast.Load()),
                ops=[ast.Eq()],
                comparators=[ast.Constant(cid)],
            )
            dispatch_body.append(ast.If(test=cond, body=[*c_stmts, ast.Return()], orelse=[]))
        disp_fn = ast.FunctionDef(
            name="_dispatch_cb",
            args=ast.arguments(
                posonlyargs=[],
                args=[
                    ast.arg(arg="self"),
                    ast.arg(arg="cb_id", annotation=ast.Name(id="int", ctx=ast.Load())),
                    ast.arg(arg="arg", annotation=ast.Name(id="str", ctx=ast.Load())),
                ],
                vararg=None,
                kwonlyargs=[],
                kw_defaults=[],
                kwarg=None,
                defaults=[],
            ),
            body=dispatch_body,
            decorator_list=[],
            returns=ast.Constant(value=None),
        )
        stmt.body.append(disp_fn)
        if not stmt.bases and is_widget_owner:
            stmt.bases = [ast.Name(id=f"{_CTK_PREFIX}CTkCallbackOwner", ctx=ast.Load())]


def lower_remaining_tk_binds(tree: ast.Module) -> None:
    """After `compat_infer`, lower remaining widget `.bind`/`.after` bound-method calls."""
    has_tk_or_ctk = any(
        isinstance(st, ast.ClassDef)
        and st.name.startswith((_CTK_PREFIX, "mod_tkinter__"))
        for st in tree.body
    )
    if not has_tk_or_ctk:
        return

    def _annotate_unused_bind_params(cls_node: ast.ClassDef, method_name: str) -> None:
        for m in cls_node.body:
            if (
                isinstance(m, ast.FunctionDef)
                and m.name == method_name
                and len(m.args.args) == 2
                and m.args.args[1].annotation is None
            ):
                p_nm = m.args.args[1].arg
                used = any(
                    isinstance(nd, ast.Name) and nd.id == p_nm and isinstance(nd.ctx, ast.Load)
                    for st in m.body
                    for nd in ast.walk(st)
                )
                if not used:
                    m.args.args[1].annotation = ast.Name("str", ast.Load())

    class _BindRw(ast.NodeTransformer):
        def __init__(self) -> None:
            self._cur_cls: ast.ClassDef | None = None

        def visit_ClassDef(self, node: ast.ClassDef) -> ast.AST:
            prev = self._cur_cls
            self._cur_cls = node
            self.generic_visit(node)
            self._cur_cls = prev
            return node

        def visit_Call(self, node: ast.Call) -> ast.AST:
            node = self.generic_visit(node)  # type: ignore[assignment]
            if (
                isinstance(node.func, ast.Attribute)
                and node.func.attr in ("bind", "bind_all")
                and len(node.args) == 2
                and isinstance(node.args[1], ast.Attribute)
                and all(kw.arg == "add" for kw in node.keywords)
            ):
                if (
                    self._cur_cls is not None
                    and isinstance(node.args[1].value, ast.Name)
                    and node.args[1].value.id == "self"
                ):
                    _annotate_unused_bind_params(self._cur_cls, node.args[1].attr)
                node.func.attr = "bind_cb" if node.func.attr == "bind" else "bind_all_cb"
                node.args = [node.args[0], ast.copy_location(ast.Constant(0), node.args[1])]
                node.keywords = []
            elif (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "after"
                and len(node.args) == 2
                and not node.keywords
                and isinstance(node.args[1], ast.Attribute)
            ):
                node.func.attr = "after_cb"
                node.args = [node.args[0], ast.copy_location(ast.Constant(0), node.args[1])]
            elif (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "after_idle"
                and len(node.args) == 1
                and not node.keywords
                and isinstance(node.args[0], ast.Attribute)
            ):
                node.func.attr = "after_cb"
                node.args = [
                    ast.copy_location(ast.Constant(0), node.args[0]),
                    ast.copy_location(ast.Constant(0), node.args[0]),
                ]
            elif (
                isinstance(node.func, ast.Attribute)
                and node.func.attr in ("yview", "xview")
                and len(node.args) == 3
                and not node.keywords
            ):
                node.func.attr = f"{node.func.attr}_scroll"
                node.args = [node.args[1], node.args[2]]
            elif (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "cget"
                and len(node.args) == 1
                and not node.keywords
                and isinstance(node.args[0], ast.Constant)
                and node.args[0].value in ("height", "width", "size")
            ):
                node.func.attr = "cget_int"
            return node

    _BindRw().visit(tree)
    ast.fix_missing_locations(tree)


def _widen_pil_grayscale_color_args(tree: ast.Module) -> None:
    """Widen `fill=v`/`outline=v` grayscale int literals (0..255) on PIL wrapper helpers."""
    pil_draw_methods = frozenset(
        {"rectangle", "rounded_rectangle", "line", "ellipse", "arc", "pieslice", "polygon"}
    )
    calls_by_name: dict[str, list[ast.Call]] = {}
    for nd in ast.walk(tree):
        if isinstance(nd, ast.Call) and isinstance(nd.func, ast.Name):
            calls_by_name.setdefault(nd.func.id, []).append(nd)

    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        pil_params: set[str] = set()
        for nd in ast.walk(fn):
            if (
                isinstance(nd, ast.Call)
                and isinstance(nd.func, ast.Attribute)
                and nd.func.attr in pil_draw_methods
            ):
                for kw in nd.keywords:
                    if kw.arg in ("fill", "outline") and isinstance(kw.value, ast.Name):
                        pil_params.add(kw.value.id)
        if not pil_params:
            continue
        sites = calls_by_name.get(fn.name, [])
        if not sites:
            continue
        arg_names = [a.arg for a in (*fn.args.posonlyargs, *fn.args.args)]
        for pname in pil_params:
            pidx = arg_names.index(pname) if pname in arg_names else -1
            has_tuple = False
            int_nodes: list[tuple[ast.Call, int | None, ast.keyword | None]] = []
            for call in sites:
                val_node: ast.expr | None = None
                kw_ref: ast.keyword | None = None
                pos_ref: int | None = None
                if 0 <= pidx < len(call.args):
                    val_node = call.args[pidx]
                    pos_ref = pidx
                else:
                    for kw in call.keywords:
                        if kw.arg == pname:
                            val_node = kw.value
                            kw_ref = kw
                            break
                if val_node is None:
                    continue
                if isinstance(val_node, ast.Tuple) and len(val_node.elts) in (3, 4):
                    has_tuple = True
                elif (
                    isinstance(val_node, ast.Constant)
                    and type(val_node.value) is int
                    and 0 <= val_node.value <= 255
                ):
                    int_nodes.append((call, pos_ref, kw_ref))
            if not has_tuple or not int_nodes:
                continue
            for call, pos_ref, kw_ref in int_nodes:
                src_c = call.args[pos_ref] if pos_ref is not None else kw_ref.value  # type: ignore[union-attr]
                assert isinstance(src_c, ast.Constant) and type(src_c.value) is int
                v = src_c.value
                tup = ast.copy_location(
                    ast.Tuple(
                        elts=[ast.Constant(value=v) for _ in range(4)],
                        ctx=ast.Load(),
                    ),
                    src_c,
                )
                for e in tup.elts:
                    ast.copy_location(e, src_c)
                if pos_ref is not None:
                    call.args[pos_ref] = tup
                elif kw_ref is not None:
                    kw_ref.value = tup


def _unroll_tk_bind_shortcut_dicts(tree: ast.Module) -> None:
    """Unroll `d = {"<Key>": lambda e: ...}; for k, h in d.items(): w.bind(k, h)`."""

    def _dict_entries(st: ast.stmt) -> tuple[str, list[tuple[str, ast.expr]]] | None:
        if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(
            st.targets[0], ast.Name
        ):
            dname = st.targets[0].id
            val = st.value
        elif isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name):
            if st.value is None:
                return None
            dname = st.target.id
            val = st.value
        else:
            return None
        if not isinstance(val, ast.Dict) or not val.keys:
            return None
        entries: list[tuple[str, ast.expr]] = []
        for k, v in zip(val.keys, val.values, strict=True):
            if (
                k is None
                or not isinstance(k, ast.Constant)
                or not isinstance(k.value, str)
                or not (_is_simple_event_lambda(v) or isinstance(v, ast.Attribute))
            ):
                return None
            entries.append((k.value, v))
        return dname, entries

    def _match_bind_loop(st: ast.stmt, dname: str) -> ast.Call | None:
        if not isinstance(st, ast.For) or st.orelse or len(st.body) != 1:
            return None
        if not (
            isinstance(st.target, ast.Tuple)
            and len(st.target.elts) == 2
            and isinstance(st.target.elts[0], ast.Name)
            and isinstance(st.target.elts[1], ast.Name)
        ):
            return None
        k_nm = st.target.elts[0].id
        h_nm = st.target.elts[1].id
        if not (
            isinstance(st.iter, ast.Call)
            and isinstance(st.iter.func, ast.Attribute)
            and st.iter.func.attr == "items"
            and isinstance(st.iter.func.value, ast.Name)
            and st.iter.func.value.id == dname
            and not st.iter.args
            and not st.iter.keywords
        ):
            return None
        body_st = st.body[0]
        if not isinstance(body_st, ast.Expr) or not isinstance(body_st.value, ast.Call):
            return None
        call = body_st.value
        if (
            isinstance(call.func, ast.Attribute)
            and call.func.attr in ("bind", "bind_all")
            and isinstance(call.func.value, (ast.Name, ast.Attribute))
            and len(call.args) == 2
            and isinstance(call.args[0], ast.Name)
            and call.args[0].id == k_nm
            and isinstance(call.args[1], ast.Name)
            and call.args[1].id == h_nm
            and all(kw.arg == "add" for kw in call.keywords)
        ):
            return call
        return None

    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        loads: dict[str, int] = {}
        stores: dict[str, int] = {}
        dels: set[str] = set()
        for nd in ast.walk(fn):
            if isinstance(nd, ast.Name):
                if isinstance(nd.ctx, ast.Load):
                    loads[nd.id] = loads.get(nd.id, 0) + 1
                elif isinstance(nd.ctx, ast.Store):
                    stores[nd.id] = stores.get(nd.id, 0) + 1
                elif isinstance(nd.ctx, ast.Del):
                    dels.add(nd.id)

        def _rw_block(
            stmts: list[ast.stmt],
            _loads: dict[str, int] = loads,
            _stores: dict[str, int] = stores,
            _dels: set[str] = dels,
        ) -> list[ast.stmt]:
            pending: dict[str, tuple[int, list[tuple[str, ast.expr]]]] = {}
            drop_indices: set[int] = set()
            out: list[ast.stmt] = []
            for st in stmts:
                if isinstance(st, ast.If):
                    st.body = _rw_block(st.body)
                    st.orelse = _rw_block(st.orelse)
                elif isinstance(st, ast.For):
                    matched_dict = ""
                    matched_call: ast.Call | None = None
                    for dname in list(pending):
                        c = _match_bind_loop(st, dname)
                        if c is not None:
                            matched_dict = dname
                            matched_call = c
                            break
                    if matched_dict and matched_call is not None:
                        drop_idx, entries = pending.pop(matched_dict)
                        drop_indices.add(drop_idx)
                        for key_str, val_expr in entries:
                            new_call = ast.Call(
                                func=copy.deepcopy(matched_call.func),
                                args=[
                                    ast.copy_location(ast.Constant(value=key_str), val_expr),
                                    copy.deepcopy(val_expr),
                                ],
                                keywords=copy.deepcopy(matched_call.keywords),
                            )
                            new_expr = ast.Expr(value=new_call)
                            ast.copy_location(new_call, val_expr)
                            ast.copy_location(new_expr, val_expr)
                            out.append(new_expr)
                        continue
                    st.body = _rw_block(st.body)
                    st.orelse = _rw_block(st.orelse)
                elif isinstance(st, ast.While):
                    st.body = _rw_block(st.body)
                    st.orelse = _rw_block(st.orelse)
                elif isinstance(st, ast.Try):
                    st.body = _rw_block(st.body)
                    for h in st.handlers:
                        h.body = _rw_block(h.body)
                    st.orelse = _rw_block(st.orelse)
                    st.finalbody = _rw_block(st.finalbody)
                elif isinstance(st, ast.With):
                    st.body = _rw_block(st.body)
                else:
                    info = _dict_entries(st)
                    if info is not None:
                        dname, entries = info
                        if (
                            _loads.get(dname, 0) == 1
                            and _stores.get(dname, 0) == 1
                            and dname not in _dels
                        ):
                            pending[dname] = (len(out), entries)
                out.append(st)
            if not drop_indices:
                return out
            return [s for i, s in enumerate(out) if i not in drop_indices]

        fn.body = _rw_block(fn.body)
        ast.fix_missing_locations(fn)


def _lower_pil_point_lambdas(tree: ast.Module) -> None:
    """Lower `PIL.Image.point(lambda p: expr)` to a 256-entry LUT listcomp in `--compat`."""
    has_pil = any(
        isinstance(nd, ast.Name) and nd.id.startswith("mod_PIL__") for nd in ast.walk(tree)
    )
    if not has_pil:
        return
    for nd in ast.walk(tree):
        if not (
            isinstance(nd, ast.Call)
            and isinstance(nd.func, ast.Attribute)
            and nd.func.attr == "point"
            and len(nd.args) == 1
            and not nd.keywords
            and isinstance(nd.args[0], ast.Lambda)
        ):
            continue
        lam = nd.args[0]
        a = lam.args
        if (
            a.posonlyargs
            or a.vararg
            or a.kwonlyargs
            or a.kwarg
            or a.defaults
            or len(a.args) != 1
        ):
            continue
        if any(
            isinstance(sub, (ast.Lambda, ast.NamedExpr, ast.Yield, ast.YieldFrom, ast.Await))
            for sub in ast.walk(lam.body)
        ):
            continue
        pname = a.args[0].arg
        lc = ast.ListComp(
            elt=lam.body,
            generators=[
                ast.comprehension(
                    target=ast.Name(id=pname, ctx=ast.Store()),
                    iter=ast.Call(
                        func=ast.Name(id="range", ctx=ast.Load()),
                        args=[ast.Constant(value=256)],
                        keywords=[],
                    ),
                    ifs=[],
                    is_async=0,
                )
            ],
        )
        nd.args[0] = ast.copy_location(lc, lam)
        ast.fix_missing_locations(nd)


def _flatten_pil_line_tuple_coords(tree: ast.Module) -> None:
    """Flatten `draw.line([(x0, y0), (x1, y1)], ...)` to `[x0, y0, x1, y1]` in `--compat`."""
    for nd in ast.walk(tree):
        if (
            isinstance(nd, ast.Call)
            and isinstance(nd.func, ast.Attribute)
            and nd.func.attr == "line"
            and nd.args
            and isinstance(nd.args[0], ast.List)
            and len(nd.args[0].elts) == 2
            and all(
                isinstance(e, ast.Tuple) and len(e.elts) == 2 for e in nd.args[0].elts
            )
        ):
            t0, t1 = nd.args[0].elts
            assert isinstance(t0, ast.Tuple) and isinstance(t1, ast.Tuple)
            nd.args[0] = ast.copy_location(
                ast.List(elts=[t0.elts[0], t0.elts[1], t1.elts[0], t1.elts[1]], ctx=ast.Load()),
                nd.args[0],
            )


def _lower_ttk_kwargs_dict_calls(tree: ast.Module) -> None:
    """Materialize `ttk.Button`/`Menubutton(parent, **d)` and `.pack(**pd)` in `--compat`."""
    _btn_ctors = frozenset(
        {
            f"{_CTK_PREFIX}CTkButton",
            "mod_tkinter__Button",
            "mod_tkinter__ttk__Button",
        }
    )
    _mbtn_ctors = frozenset({"mod_tkinter__ttk__Menubutton"})

    def _extract_dict_map(expr: ast.expr) -> dict[str, ast.expr] | None:
        if isinstance(expr, ast.Dict):
            res: dict[str, ast.expr] = {}
            for k, v in zip(expr.keys, expr.values, strict=True):
                if k is None:
                    return None
                if isinstance(k, ast.Constant) and isinstance(k.value, str):
                    res[k.value] = v
            return res
        if isinstance(expr, ast.IfExp):
            bm = _extract_dict_map(expr.body)
            em = _extract_dict_map(expr.orelse)
            if bm is None or em is None:
                return None
            merged: dict[str, ast.expr] = {}
            for key_s in (*bm, *em):
                if key_s not in merged:
                    merged[key_s] = ast.IfExp(
                        test=copy.deepcopy(expr.test),
                        body=copy.deepcopy(bm[key_s]) if key_s in bm else ast.Constant(None),
                        orelse=copy.deepcopy(em[key_s]) if key_s in em else ast.Constant(None),
                    )
            return merged
        return None

    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        pnames = {a.arg for a in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs)}
        dict_entries: dict[str, dict[str, ast.expr]] = {}
        dict_vars: set[str] = set()
        for nd in ast.walk(fn):
            if isinstance(nd, ast.AnnAssign) and isinstance(nd.target, ast.Name) and (
                nd.value is not None
            ):
                dmap = _extract_dict_map(nd.value)
                nm = nd.target.id
                if dmap is not None and nm not in pnames:
                    dict_vars.add(nm)
                    dict_entries.setdefault(nm, {}).update(dmap)
            elif (
                isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Name)
            ):
                dmap = _extract_dict_map(nd.value)
                nm = nd.targets[0].id
                if dmap is not None and nm not in pnames:
                    dict_vars.add(nm)
                    dict_entries.setdefault(nm, {}).update(dmap)
            elif (
                isinstance(nd, ast.Assign)
                and len(nd.targets) == 1
                and isinstance(nd.targets[0], ast.Subscript)
                and isinstance(nd.targets[0].value, ast.Name)
                and isinstance(nd.targets[0].slice, ast.Constant)
                and isinstance(nd.targets[0].slice.value, str)
            ):
                nm = nd.targets[0].value.id
                dict_entries.setdefault(nm, {})[nd.targets[0].slice.value] = nd.value
        if not dict_vars:
            continue

        def _val_or_default(expr: ast.expr, default_expr: ast.expr) -> ast.expr:
            return ast.IfExp(
                test=ast.Compare(
                    left=copy.deepcopy(expr),
                    ops=[ast.IsNot()],
                    comparators=[ast.Constant(None)],
                ),
                body=copy.deepcopy(expr),
                orelse=default_expr,
            )

        for nd in ast.walk(fn):
            if not (
                isinstance(nd, ast.Call)
                and any(
                    kw.arg is None
                    and isinstance(kw.value, ast.Name)
                    and kw.value.id in dict_vars
                    for kw in nd.keywords
                )
            ):
                continue
            star_kw = next(
                kw
                for kw in nd.keywords
                if kw.arg is None
                and isinstance(kw.value, ast.Name)
                and kw.value.id in dict_vars
            )
            assert isinstance(star_kw.value, ast.Name)
            dname = star_kw.value.id
            emap = dict_entries.get(dname, {})
            new_kws = [kw for kw in nd.keywords if kw is not star_kw]
            existing_kw_names = {kw.arg for kw in new_kws if kw.arg is not None}
            if (
                isinstance(nd.func, ast.Name)
                and nd.func.id in (_btn_ctors | _mbtn_ctors)
                and len(nd.args) == 1
            ):
                if "text" in emap and "text" not in existing_kw_names:
                    new_kws.append(ast.keyword(arg="text", value=copy.deepcopy(emap["text"])))
                if "width" in emap and "width" not in existing_kw_names:
                    new_kws.append(
                        ast.keyword(
                            arg="width",
                            value=_val_or_default(emap["width"], ast.Constant(0)),
                        )
                    )
                if (
                    nd.func.id in _btn_ctors
                    and "command" in emap
                    and "command" not in existing_kw_names
                ):
                    cmd_expr = copy.deepcopy(emap["command"])
                    new_kws.append(ast.keyword(arg="command", value=cmd_expr))
                    if isinstance(cmd_expr, ast.Name) and cmd_expr.id == "command":
                        cleaned_body: list[ast.stmt] = []
                        for bst in fn.body:
                            if (
                                isinstance(bst, ast.If)
                                and not bst.orelse
                                and len(bst.body) == 1
                                and isinstance(bst.body[0], ast.Assign)
                                and len(bst.body[0].targets) == 1
                                and isinstance(bst.body[0].targets[0], ast.Subscript)
                                and isinstance(bst.body[0].targets[0].value, ast.Name)
                                and bst.body[0].targets[0].value.id == dname
                                and isinstance(bst.body[0].targets[0].slice, ast.Constant)
                                and bst.body[0].targets[0].slice.value == "command"
                            ):
                                continue
                            cleaned_body.append(bst)
                        fn.body = cleaned_body
                nd.keywords = new_kws
                ast.fix_missing_locations(nd)
            elif (
                isinstance(nd.func, ast.Attribute)
                and nd.func.attr == "pack"
                and not nd.args
            ):
                for pk in ("side", "fill", "anchor"):
                    if pk in emap and pk not in existing_kw_names:
                        new_kws.append(
                            ast.keyword(
                                arg=pk,
                                value=_val_or_default(emap[pk], ast.Constant("")),
                            )
                        )
                for pk in ("padx", "pady"):
                    if pk in emap and pk not in existing_kw_names:
                        pv = copy.deepcopy(emap[pk])
                        if not isinstance(pv, ast.Tuple):
                            pv = ast.Tuple(elts=[pv, copy.deepcopy(pv)], ctx=ast.Load())
                        new_kws.append(ast.keyword(arg=pk, value=pv))
                if "expand" in emap and "expand" not in existing_kw_names:
                    new_kws.append(ast.keyword(arg="expand", value=copy.deepcopy(emap["expand"])))
                nd.keywords = new_kws
                ast.fix_missing_locations(nd)


def _inline_local_bound_method_aliases(tree: ast.Module) -> None:
    """Inline `fn = self.obj.meth; fn(...)` local bound-method aliases in `--compat`."""

    def _is_attr_chain(expr: ast.expr) -> bool:
        cur: ast.expr = expr
        if not isinstance(cur, ast.Attribute):
            return False
        while isinstance(cur, ast.Attribute):
            cur = cur.value
        return isinstance(cur, ast.Name)

    def _proc_fn(fn: ast.FunctionDef) -> None:
        param_names = {
            a.arg for a in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs)
        }
        assigns: dict[str, list[ast.Assign]] = {}
        for nd in ast.walk(fn):
            if isinstance(nd, ast.Assign) and len(nd.targets) == 1 and isinstance(
                nd.targets[0], ast.Name
            ):
                assigns.setdefault(nd.targets[0].id, []).append(nd)
        call_func_ids: set[int] = {
            id(nd.func)
            for nd in ast.walk(fn)
            if isinstance(nd, ast.Call) and isinstance(nd.func, ast.Name)
        }
        alias_map: dict[str, ast.Attribute] = {}
        for nm, st_list in assigns.items():
            if len(st_list) != 1 or nm in param_names:
                continue
            st = st_list[0]
            if not _is_attr_chain(st.value):
                continue
            assert isinstance(st.value, ast.Attribute)
            # Ensure target is only stored in this one Assign and only loaded as Call.func.
            store_cnt = sum(
                1
                for nd in ast.walk(fn)
                if isinstance(nd, ast.Name) and nd.id == nm and isinstance(nd.ctx, ast.Store)
            )
            if store_cnt != 1:
                continue
            loads = [
                nd
                for nd in ast.walk(fn)
                if isinstance(nd, ast.Name) and nd.id == nm and isinstance(nd.ctx, ast.Load)
            ]
            if not loads or not all(id(ld) in call_func_ids for ld in loads):
                continue
            # Ensure base root variable is not rebound in the function.
            root_e: ast.expr = st.value
            while isinstance(root_e, ast.Attribute):
                root_e = root_e.value
            assert isinstance(root_e, ast.Name)
            if root_e.id != "self" and len(assigns.get(root_e.id, ())) > 1:
                continue
            alias_map[nm] = st.value
        if not alias_map:
            return
        drop_assign_ids = {id(assigns[nm][0]) for nm in alias_map}

        class _ReplAlias(ast.NodeTransformer):
            def visit_Call(self, node: ast.Call) -> ast.AST:
                node = self.generic_visit(node)  # type: ignore[assignment]
                if isinstance(node.func, ast.Name) and node.func.id in alias_map:
                    node.func = ast.copy_location(
                        copy.deepcopy(alias_map[node.func.id]), node.func
                    )
                return node

        def _drop_in(stmts: list[ast.stmt]) -> list[ast.stmt]:
            out: list[ast.stmt] = []
            for s in stmts:
                if id(s) in drop_assign_ids:
                    continue
                if isinstance(s, (ast.If, ast.While, ast.For)):
                    s.body = _drop_in(s.body)
                    s.orelse = _drop_in(s.orelse)
                elif isinstance(s, ast.With):
                    s.body = _drop_in(s.body)
                elif isinstance(s, ast.Try):
                    s.body = _drop_in(s.body)
                    for h in s.handlers:
                        h.body = _drop_in(h.body)
                    s.orelse = _drop_in(s.orelse)
                    s.finalbody = _drop_in(s.finalbody)
                out.append(s)
            return out

        _ReplAlias().visit(fn)
        fn.body = _drop_in(fn.body)
        if not fn.body:
            fn.body = [ast.Pass()]

    for nd in ast.walk(tree):
        if isinstance(nd, ast.FunctionDef):
            _proc_fn(nd)


def _lower_tag_configure_kwargs_dicts(tree: ast.Module) -> None:
    """Rewrite conditional `d = {}; d[k] = v; w.tag_configure(t, **d)` for bg/fg/font."""
    _allowed_keys = ("background", "foreground", "font")
    counter = 0
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        pnames = {a.arg for a in (*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs)}
        inits: dict[str, ast.stmt] = {}
        key_assigns: dict[str, set[str]] = {}
        star_calls: dict[str, list[ast.Call]] = {}
        bad_vars: set[str] = set(pnames)
        for nd in ast.walk(fn):
            if isinstance(nd, ast.Assign) and len(nd.targets) == 1:
                t = nd.targets[0]
                if isinstance(t, ast.Name):
                    if isinstance(nd.value, ast.Dict) and not nd.value.keys:
                        if t.id in inits:
                            bad_vars.add(t.id)
                        else:
                            inits[t.id] = nd
                    else:
                        bad_vars.add(t.id)
                elif (
                    isinstance(t, ast.Subscript)
                    and isinstance(t.value, ast.Name)
                    and isinstance(t.slice, ast.Constant)
                    and isinstance(t.slice.value, str)
                    and t.slice.value in _allowed_keys
                ):
                    key_assigns.setdefault(t.value.id, set()).add(t.slice.value)
                elif isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name):
                    bad_vars.add(t.value.id)
            elif isinstance(nd, ast.AnnAssign) and isinstance(nd.target, ast.Name):
                if isinstance(nd.value, ast.Dict) and not nd.value.keys:
                    if nd.target.id in inits:
                        bad_vars.add(nd.target.id)
                    else:
                        inits[nd.target.id] = nd
                else:
                    bad_vars.add(nd.target.id)
            elif isinstance(nd, ast.Call):
                for kw in nd.keywords:
                    if (
                        kw.arg is None
                        and isinstance(kw.value, ast.Name)
                        and isinstance(nd.func, ast.Attribute)
                        and nd.func.attr == "tag_configure"
                        and len(nd.args) == 1
                    ):
                        star_calls.setdefault(kw.value.id, []).append(nd)
        candidates: dict[str, dict[str, str]] = {}
        for dname in inits:
            if dname in bad_vars or dname not in star_calls or len(star_calls[dname]) != 1:
                continue
            call = star_calls[dname][0]
            used_keys = key_assigns.get(dname, set())
            if not used_keys:
                continue
            explicit_kws = {kw.arg for kw in call.keywords if kw.arg is not None}
            if used_keys & explicit_kws:
                continue
            # Ensure every Load of `dname` is either a subscript-store target or the `**dname` arg.
            allowed_load_ids: set[int] = set()
            for nd in ast.walk(fn):
                if (
                    isinstance(nd, ast.Assign)
                    and len(nd.targets) == 1
                    and isinstance(nd.targets[0], ast.Subscript)
                    and isinstance(nd.targets[0].value, ast.Name)
                    and nd.targets[0].value.id == dname
                ):
                    allowed_load_ids.add(id(nd.targets[0].value))
                elif nd is call:
                    for kw in nd.keywords:
                        if (
                            kw.arg is None
                            and isinstance(kw.value, ast.Name)
                            and kw.value.id == dname
                        ):
                            allowed_load_ids.add(id(kw.value))
            if any(
                isinstance(x, ast.Name)
                and x.id == dname
                and isinstance(x.ctx, ast.Load)
                and id(x) not in allowed_load_ids
                for x in ast.walk(fn)
            ):
                continue
            if any(
                isinstance(x, ast.Name) and x.id == dname and isinstance(x.ctx, ast.Del)
                for x in ast.walk(fn)
            ):
                continue
            counter += 1
            cid = counter
            candidates[dname] = {k: f"_tc_{cid}_{k}" for k in _allowed_keys if k in used_keys}
        if not candidates:
            continue

        def _rw_tc_block(
            stmts: list[ast.stmt],
            _cands: dict[str, dict[str, str]] = candidates,
            _inits: dict[str, ast.stmt] = inits,
        ) -> list[ast.stmt]:
            out: list[ast.stmt] = []
            for st in stmts:
                matched_init = next(
                    (dn for dn in _cands if _inits.get(dn) is st), ""
                )
                if matched_init:
                    for k, vname in _cands[matched_init].items():
                        ann: ast.expr
                        init_val: ast.expr
                        if k == "font":
                            ann = ast.Subscript(
                                value=ast.Name(id="tuple", ctx=ast.Load()),
                                slice=ast.Tuple(
                                    elts=[
                                        ast.Name(id="str", ctx=ast.Load()),
                                        ast.Name(id="int", ctx=ast.Load()),
                                        ast.Name(id="str", ctx=ast.Load()),
                                        ast.Name(id="str", ctx=ast.Load()),
                                    ],
                                    ctx=ast.Load(),
                                ),
                                ctx=ast.Load(),
                            )
                            init_val = ast.Tuple(
                                elts=[
                                    ast.Constant(""),
                                    ast.Constant(0),
                                    ast.Constant(""),
                                    ast.Constant(""),
                                ],
                                ctx=ast.Load(),
                            )
                        else:
                            ann = ast.Name(id="str", ctx=ast.Load())
                            init_val = ast.Constant("")
                        decl = ast.AnnAssign(
                            target=ast.Name(id=vname, ctx=ast.Store()),
                            annotation=ann,
                            value=init_val,
                            simple=1,
                        )
                        ast.copy_location(decl, st)
                        out.append(decl)
                    continue
                if (
                    isinstance(st, ast.Assign)
                    and len(st.targets) == 1
                    and isinstance(st.targets[0], ast.Subscript)
                    and isinstance(st.targets[0].value, ast.Name)
                    and st.targets[0].value.id in _cands
                    and isinstance(st.targets[0].slice, ast.Constant)
                    and isinstance(st.targets[0].slice.value, str)
                    and st.targets[0].slice.value in _cands[st.targets[0].value.id]
                ):
                    vname = _cands[st.targets[0].value.id][st.targets[0].slice.value]
                    repl = ast.Assign(
                        targets=[ast.Name(id=vname, ctx=ast.Store())],
                        value=st.value,
                    )
                    ast.copy_location(repl, st)
                    out.append(repl)
                    continue
                if isinstance(st, (ast.If, ast.For, ast.While)):
                    st.body = _rw_tc_block(st.body)
                    st.orelse = _rw_tc_block(st.orelse)
                elif isinstance(st, ast.With):
                    st.body = _rw_tc_block(st.body)
                elif isinstance(st, ast.Try):
                    st.body = _rw_tc_block(st.body)
                    for h in st.handlers:
                        h.body = _rw_tc_block(h.body)
                    st.orelse = _rw_tc_block(st.orelse)
                    st.finalbody = _rw_tc_block(st.finalbody)
                out.append(st)
            return out

        fn.body = _rw_tc_block(fn.body)
        for dname, vmap in candidates.items():
            call = star_calls[dname][0]
            new_kws = [
                kw
                for kw in call.keywords
                if not (kw.arg is None and isinstance(kw.value, ast.Name) and kw.value.id == dname)
            ]
            for k, vname in vmap.items():
                new_kws.append(ast.keyword(arg=k, value=ast.Name(id=vname, ctx=ast.Load())))
            call.keywords = new_kws
        ast.fix_missing_locations(fn)


def _dedupe_class_methods(tree: ast.Module) -> None:
    """In `--compat`, keep only the last definition when a user class repeats a method name."""
    from pyfasmc.frontend.compat import _is_stdlib_mod_sym

    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef) or _is_stdlib_mod_sym(cls.name):
            continue
        last_idx: dict[str, int] = {}
        for i, st in enumerate(cls.body):
            if isinstance(st, ast.FunctionDef):
                last_idx[st.name] = i
        if len(last_idx) < sum(1 for st in cls.body if isinstance(st, ast.FunctionDef)):
            cls.body = [
                st
                for i, st in enumerate(cls.body)
                if not isinstance(st, ast.FunctionDef) or last_idx[st.name] == i
            ]


def _lower_tk_scroll_varargs_methods(tree: ast.Module) -> None:
    """Rewrite `def _on_*_scroll(self, *args): w.(set|yview|xview)(*args)` to `(first, last)`."""
    from pyfasmc.frontend.compat import _is_stdlib_mod_sym

    _scroll_methods = frozenset({"set", "yview", "xview"})
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef) or _is_stdlib_mod_sym(cls.name):
            continue
        for m in cls.body:
            if not isinstance(m, ast.FunctionDef):
                continue
            a = m.args
            if (
                a.posonlyargs
                or a.kwonlyargs
                or a.kwarg
                or a.defaults
                or len(a.args) != 1
                or a.args[0].arg != "self"
                or a.vararg is None
            ):
                continue
            if m.returns is not None and not (
                isinstance(m.returns, ast.Constant) and m.returns.value is None
            ):
                continue
            vname = a.vararg.arg
            starred_calls: list[ast.Call] = []
            allowed_ids: set[int] = set()
            for nd in ast.walk(m):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Attribute)
                    and nd.func.attr in _scroll_methods
                    and len(nd.args) == 1
                    and not nd.keywords
                    and isinstance(nd.args[0], ast.Starred)
                    and isinstance(nd.args[0].value, ast.Name)
                    and nd.args[0].value.id == vname
                ):
                    starred_calls.append(nd)
                    allowed_ids.add(id(nd.args[0].value))
            if not starred_calls:
                continue
            if any(
                isinstance(nd, ast.Name) and nd.id == vname and id(nd) not in allowed_ids
                for nd in ast.walk(m)
            ):
                continue
            a.vararg = None
            a.args = [
                a.args[0],
                ast.arg(arg="first", annotation=ast.Name(id="float", ctx=ast.Load())),
                ast.arg(arg="last", annotation=ast.Name(id="float", ctx=ast.Load())),
            ]
            a.defaults = [ast.Constant(value=0.0), ast.Constant(value=1.0)]
            for call in starred_calls:
                call.args = [
                    ast.Name(id="first", ctx=ast.Load()),
                    ast.Name(id="last", ctx=ast.Load()),
                ]
            ast.fix_missing_locations(m)


def _inline_nested_callable_widget_helpers(tree: ast.Module) -> None:
    """In `--compat`, inline statement-only nested `def h(..., cmd: Callable, ...)` helpers."""
    from pyfasmc.frontend.compat import _is_stdlib_mod_sym

    def _is_callable_ann(ann: ast.expr | None) -> bool:
        if isinstance(ann, ast.Name) and ann.id == "Callable":
            return True
        return (
            isinstance(ann, ast.Subscript)
            and isinstance(ann.value, ast.Name)
            and ann.value.id == "Callable"
        )

    def _collect_assigned_names(stmts: list[ast.stmt]) -> set[str]:
        out: set[str] = set()
        for st in stmts:
            for nd in ast.walk(st):
                if isinstance(nd, ast.Name) and isinstance(nd.ctx, ast.Store):
                    out.add(nd.id)
        return out

    def _bind_call_args(
        h: ast.FunctionDef, call: ast.Call
    ) -> dict[str, ast.expr] | None:
        if any(isinstance(a, ast.Starred) for a in call.args) or any(
            kw.arg is None for kw in call.keywords
        ):
            return None
        pnames = [a.arg for a in h.args.args]
        bound: dict[str, ast.expr] = {}
        if len(call.args) > len(pnames):
            return None
        for pname, aval in zip(pnames, call.args, strict=False):
            bound[pname] = aval
        for kw in call.keywords:
            assert kw.arg is not None
            if kw.arg not in pnames or kw.arg in bound:
                return None
            bound[kw.arg] = kw.value
        def_off = len(pnames) - len(h.args.defaults)
        for idx, pname in enumerate(pnames):
            if pname not in bound:
                if idx < def_off:
                    return None
                bound[pname] = copy.deepcopy(h.args.defaults[idx - def_off])
        return bound

    seq = [0]

    def _process_fn(fn: ast.FunctionDef) -> None:
        # Collect direct nested statement-only callable helpers in `fn.body`.
        candidates: dict[str, tuple[ast.FunctionDef, set[str]]] = {}
        for st in fn.body:
            if not isinstance(st, ast.FunctionDef):
                continue
            a = st.args
            if (
                st.decorator_list
                or a.posonlyargs
                or a.kwonlyargs
                or a.vararg is not None
                or a.kwarg is not None
                or not a.args
            ):
                continue
            has_bad = any(
                isinstance(
                    nd,
                    (
                        ast.FunctionDef,
                        ast.AsyncFunctionDef,
                        ast.ClassDef,
                        ast.Nonlocal,
                        ast.Global,
                        ast.Return,
                    ),
                )
                or (isinstance(nd, ast.Name) and nd.id == st.name)
                for b in st.body
                for nd in ast.walk(b)
            )
            if has_bad:
                continue
            pnames = {arg.arg for arg in a.args}
            cb_params: set[str] = {
                arg.arg for arg in a.args if _is_callable_ann(arg.annotation)
            }
            for b in st.body:
                for nd in ast.walk(b):
                    if isinstance(nd, ast.Call):
                        for kw in nd.keywords:
                            if (
                                kw.arg == "command"
                                and isinstance(kw.value, ast.Name)
                                and kw.value.id in pnames
                            ):
                                cb_params.add(kw.value.id)
            if cb_params:
                candidates[st.name] = (st, cb_params)
        if not candidates:
            return

        # Verify every reference to a candidate inside `fn` (outside its own def) is a
        # standalone statement `Expr(Call(Name(hname), ...))` with valid arg binding.
        stmt_calls: dict[int, str] = {}

        def _scan_stmts(stmts: list[ast.stmt]) -> None:
            for st in stmts:
                if isinstance(st, ast.FunctionDef) and st.name in candidates:
                    continue
                if (
                    isinstance(st, ast.Expr)
                    and isinstance(st.value, ast.Call)
                    and isinstance(st.value.func, ast.Name)
                    and st.value.func.id in candidates
                ):
                    hdef, _ = candidates[st.value.func.id]
                    if _bind_call_args(hdef, st.value) is not None:
                        stmt_calls[id(st.value.func)] = st.value.func.id
                if isinstance(st, (ast.If, ast.For, ast.While)):
                    _scan_stmts(st.body)
                    _scan_stmts(st.orelse)
                elif isinstance(st, ast.With):
                    _scan_stmts(st.body)
                elif isinstance(st, ast.Try):
                    _scan_stmts(st.body)
                    for h in st.handlers:
                        _scan_stmts(h.body)
                    _scan_stmts(st.orelse)
                    _scan_stmts(st.finalbody)

        _scan_stmts(fn.body)
        invalid: set[str] = set()
        used_names: set[str] = set()
        for st in fn.body:
            if isinstance(st, ast.FunctionDef) and st.name in candidates:
                continue
            for nd in ast.walk(st):
                if isinstance(nd, ast.Name) and nd.id in candidates:
                    if id(nd) in stmt_calls:
                        used_names.add(nd.id)
                    else:
                        invalid.add(nd.id)
        active = {k: v for k, v in candidates.items() if k in used_names and k not in invalid}
        if not active:
            return

        class _InlRw(ast.NodeTransformer):
            def __init__(self, smap: dict[str, ast.expr], rmap: dict[str, str]) -> None:
                self._smap = smap
                self._rmap = rmap

            def visit_Name(self, n: ast.Name) -> ast.AST:
                if isinstance(n.ctx, ast.Load) and n.id in self._smap:
                    return ast.copy_location(copy.deepcopy(self._smap[n.id]), n)
                if n.id in self._rmap:
                    return ast.copy_location(ast.Name(id=self._rmap[n.id], ctx=n.ctx), n)
                return n

        def _inline_stmts(stmts: list[ast.stmt]) -> list[ast.stmt]:
            out: list[ast.stmt] = []
            for st in stmts:
                if isinstance(st, ast.FunctionDef) and st.name in active:
                    continue
                if (
                    isinstance(st, ast.Expr)
                    and isinstance(st.value, ast.Call)
                    and isinstance(st.value.func, ast.Name)
                    and st.value.func.id in active
                ):
                    hdef, cb_params = active[st.value.func.id]
                    bound = _bind_call_args(hdef, st.value)
                    assert bound is not None
                    cur_id = seq[0]
                    seq[0] += 1
                    pref = f"_inl_{cur_id}_"
                    locals_to_rename = _collect_assigned_names(hdef.body)
                    subst_map: dict[str, ast.expr] = {}
                    for arg in hdef.args.args:
                        pn = arg.arg
                        if pn in cb_params:
                            subst_map[pn] = copy.deepcopy(bound[pn])
                        else:
                            tmp_nm = f"{pref}{pn}"
                            asg = ast.Assign(
                                targets=[ast.Name(id=tmp_nm, ctx=ast.Store())],
                                value=copy.deepcopy(bound[pn]),
                            )
                            ast.copy_location(asg, st)
                            out.append(asg)
                            subst_map[pn] = ast.Name(id=tmp_nm, ctx=ast.Load())
                    rename_map = {
                        nm: f"{pref}{nm}"
                        for nm in locals_to_rename
                        if nm not in subst_map
                    }

                    rw = _InlRw(subst_map, rename_map)
                    for b in hdef.body:
                        cloned = rw.visit(copy.deepcopy(b))
                        assert isinstance(cloned, ast.stmt)
                        ast.copy_location(cloned, st)
                        out.append(cloned)
                    continue
                if isinstance(st, (ast.If, ast.For, ast.While)):
                    st.body = _inline_stmts(st.body)
                    st.orelse = _inline_stmts(st.orelse)
                elif isinstance(st, ast.With):
                    st.body = _inline_stmts(st.body)
                elif isinstance(st, ast.Try):
                    st.body = _inline_stmts(st.body)
                    for h in st.handlers:
                        h.body = _inline_stmts(h.body)
                    st.orelse = _inline_stmts(st.orelse)
                    st.finalbody = _inline_stmts(st.finalbody)
                out.append(st)
            return out

        fn.body = _inline_stmts(fn.body)
        ast.fix_missing_locations(fn)

    for top in tree.body:
        if isinstance(top, ast.ClassDef) and not _is_stdlib_mod_sym(top.name):
            for mem in top.body:
                if isinstance(mem, ast.FunctionDef):
                    _process_fn(mem)
        elif isinstance(top, ast.FunctionDef) and not _is_stdlib_mod_sym(top.name):
            _process_fn(top)


def _inline_after_wrapper_methods(tree: ast.Module) -> None:
    """Inline `def w(self, ms, fn): j = self.after(ms, fn); self.<lst>.append(j); return j`."""
    from pyfasmc.frontend.compat import _is_stdlib_mod_sym

    wrappers: dict[str, tuple[str, str, ast.ClassDef, ast.FunctionDef]] = {}
    for st in tree.body:
        if not isinstance(st, ast.ClassDef) or _is_stdlib_mod_sym(st.name):
            continue
        for mem in st.body:
            if not isinstance(mem, ast.FunctionDef) or len(mem.args.args) != 3:
                continue
            stmts = list(mem.body)
            if (
                stmts
                and isinstance(stmts[0], ast.Expr)
                and isinstance(stmts[0].value, ast.Constant)
                and isinstance(stmts[0].value.value, str)
            ):
                stmts = stmts[1:]
            if len(stmts) != 3:
                continue
            s0, s1, s2 = stmts
            p_ms = mem.args.args[1].arg
            p_fn = mem.args.args[2].arg
            if not (
                isinstance(s0, ast.Assign)
                and len(s0.targets) == 1
                and isinstance(s0.targets[0], ast.Name)
                and isinstance(s0.value, ast.Call)
                and len(s0.value.args) == 2
                and not s0.value.keywords
                and isinstance(s0.value.func, ast.Attribute)
                and s0.value.func.attr == "after"
                and isinstance(s0.value.func.value, ast.Name)
                and s0.value.func.value.id == "self"
                and isinstance(s0.value.args[0], ast.Name)
                and s0.value.args[0].id == p_ms
                and isinstance(s0.value.args[1], ast.Name)
                and s0.value.args[1].id == p_fn
            ):
                continue
            j_var = s0.targets[0].id
            if not (
                isinstance(s1, ast.Expr)
                and isinstance(s1.value, ast.Call)
                and len(s1.value.args) == 1
                and not s1.value.keywords
                and isinstance(s1.value.args[0], ast.Name)
                and s1.value.args[0].id == j_var
                and isinstance(s1.value.func, ast.Attribute)
                and s1.value.func.attr == "append"
                and isinstance(s1.value.func.value, ast.Attribute)
                and isinstance(s1.value.func.value.value, ast.Name)
                and s1.value.func.value.value.id == "self"
                and isinstance(s2, ast.Return)
                and isinstance(s2.value, ast.Name)
                and s2.value.id == j_var
            ):
                continue
            lst_attr = s1.value.func.value.attr
            wrappers[mem.name] = (st.name, lst_attr, st, mem)
    if not wrappers:
        return

    # Inline statement-level `self.<w>(ms, fn)` calls across the AST.
    rewritten_names: set[str] = set()

    def _rw_body(body: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        for s in body:
            if (
                isinstance(s, ast.Expr)
                and isinstance(s.value, ast.Call)
                and len(s.value.args) == 2
                and not s.value.keywords
                and isinstance(s.value.func, ast.Attribute)
                and isinstance(s.value.func.value, ast.Name)
                and s.value.func.value.id == "self"
                and s.value.func.attr in wrappers
            ):
                w_name = s.value.func.attr
                _cn, lst_attr, _cdef, _mdef = wrappers[w_name]
                rewritten_names.add(w_name)
                after_call = ast.Call(
                    func=ast.Attribute(
                        value=ast.Name(id="self", ctx=ast.Load()),
                        attr="after",
                        ctx=ast.Load(),
                    ),
                    args=s.value.args,
                    keywords=[],
                )
                append_stmt = ast.Expr(
                    value=ast.Call(
                        func=ast.Attribute(
                            value=ast.Attribute(
                                value=ast.Name(id="self", ctx=ast.Load()),
                                attr=lst_attr,
                                ctx=ast.Load(),
                            ),
                            attr="append",
                            ctx=ast.Load(),
                        ),
                        args=[after_call],
                        keywords=[],
                    )
                )
                ast.copy_location(after_call, s.value)
                ast.copy_location(append_stmt, s)
                out.append(append_stmt)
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

    for w_name in rewritten_names:
        _cn, _lst, cdef, mdef = wrappers[w_name]
        still_used = any(
            isinstance(nd, ast.Attribute) and nd.attr == w_name for nd in ast.walk(tree)
        )
        if not still_used:
            cdef.body = [m for m in cdef.body if m is not mdef]
    ast.fix_missing_locations(tree)


def rewrite_gui_compat(tree: ast.Module) -> None:
    """Apply GUI/scientific AST normalizations when `--compat` detects CTk/MPL/NumPy/complex."""
    if not _uses_gui_or_sci_features(tree):
        return
    _inline_after_wrapper_methods(tree)
    _strip_literal_final_aliases(tree)
    _rewrite_complex_and_vartuples(tree)
    _rewrite_fmt_g(tree)
    _rewrite_misc_sci_idioms(tree)
    _unroll_const_tuple_genexps(tree)
    _rewrite_expr_listcomps(tree)
    _rewrite_numpy_and_matplotlib(tree)
    _inline_nested_callable_widget_helpers(tree)
    _lower_ttk_kwargs_dict_calls(tree)
    for nd_st in ast.walk(tree):
        if (
            isinstance(nd_st, ast.Call)
            and isinstance(nd_st.func, ast.Name)
            and (
                nd_st.func.id.startswith("mod_tkinter__filedialog__ask")
                or nd_st.func.id.startswith("mod_tkinter__messagebox__")
            )
            and any(kw.arg == "parent" for kw in nd_st.keywords)
        ):
            nd_st.keywords = [kw for kw in nd_st.keywords if kw.arg != "parent"]
        if (
            isinstance(nd_st, ast.Call)
            and isinstance(nd_st.func, ast.Attribute)
            and nd_st.func.attr == "item"
            and nd_st.keywords
        ):
            for kw_tg in nd_st.keywords:
                if (
                    kw_tg.arg == "tags"
                    and isinstance(kw_tg.value, ast.Call)
                    and isinstance(kw_tg.value.func, ast.Name)
                    and kw_tg.value.func.id == "tuple"
                    and len(kw_tg.value.args) == 1
                ):
                    kw_tg.value = kw_tg.value.args[0]
        if (
            isinstance(nd_st, ast.Call)
            and isinstance(nd_st.func, ast.Attribute)
            and nd_st.func.attr == "configure"
            and nd_st.keywords
        ):
            for kw_p in nd_st.keywords:
                if (
                    kw_p.arg == "padding"
                    and isinstance(kw_p.value, ast.Constant)
                    and type(kw_p.value.value) is int
                ):
                    kw_p.value = ast.copy_location(
                        ast.Tuple(
                            elts=[kw_p.value, copy.deepcopy(kw_p.value)],
                            ctx=ast.Load(),
                        ),
                        kw_p.value,
                    )
        if (
            isinstance(nd_st, ast.Call)
            and isinstance(nd_st.func, ast.Name)
            and nd_st.func.id == "mod_tkinter__ttk__Style"
            and len(nd_st.args) == 1
            and not nd_st.keywords
            and not (
                isinstance(nd_st.args[0], ast.Constant)
                and isinstance(nd_st.args[0].value, str)
            )
        ):
            nd_st.args = []
    _normalize_ctk_widgets_and_callbacks(tree)
    _font_obj_attrs: set[str] = set()
    _font_obj_vars: set[str] = set()
    for _nd_f in ast.walk(tree):
        if isinstance(_nd_f, ast.Assign) and len(_nd_f.targets) == 1:
            _fv = _nd_f.value
            if (
                isinstance(_fv, ast.Call)
                and isinstance(_fv.func, ast.Name)
                and _fv.func.id
                in ("mod_tkinter__font__Font", f"{_CTK_PREFIX}CTkFont")
            ):
                _ft = _nd_f.targets[0]
                if (
                    isinstance(_ft, ast.Attribute)
                    and isinstance(_ft.value, ast.Name)
                    and _ft.value.id == "self"
                ):
                    _font_obj_attrs.add(_ft.attr)
                elif isinstance(_ft, ast.Name):
                    _font_obj_vars.add(_ft.id)
    _tuple_font_ctors = {
        "mod_tkinter__Text",
        "mod_tkinter__Checkbutton",
        "mod_tkinter__Radiobutton",
    }
    for _nd_ft in ast.walk(tree):
        if not (isinstance(_nd_ft, ast.Call) and _nd_ft.keywords):
            continue
        _is_tuple_font_call = (
            isinstance(_nd_ft.func, ast.Name)
            and _nd_ft.func.id in _tuple_font_ctors
        ) or (
            isinstance(_nd_ft.func, ast.Attribute)
            and _nd_ft.func.attr in ("configure", "create_text")
        )
        if not _is_tuple_font_call:
            continue
        for _kw_ft in _nd_ft.keywords:
            if _kw_ft.arg != "font":
                continue
            _kv = _kw_ft.value
            _is_font_obj = (
                isinstance(_kv, ast.Attribute)
                and isinstance(_kv.value, ast.Name)
                and _kv.value.id == "self"
                and _kv.attr in _font_obj_attrs
            ) or (isinstance(_kv, ast.Name) and _kv.id in _font_obj_vars)
            if _is_font_obj:
                _kw_ft.value = ast.copy_location(
                    ast.Tuple(
                        elts=[
                            ast.Attribute(
                                value=copy.deepcopy(_kv),
                                attr="family",
                                ctx=ast.Load(),
                            ),
                            ast.Attribute(
                                value=copy.deepcopy(_kv),
                                attr="size",
                                ctx=ast.Load(),
                            ),
                            ast.Attribute(
                                value=copy.deepcopy(_kv),
                                attr="weight",
                                ctx=ast.Load(),
                            ),
                        ],
                        ctx=ast.Load(),
                    ),
                    _kv,
                )

    class _FocusClassIsRw(ast.NodeTransformer):
        def visit_Compare(self, node: ast.Compare) -> ast.AST:
            self.generic_visit(node)
            if (
                len(node.ops) == 1
                and isinstance(node.ops[0], ast.Is)
                and len(node.comparators) == 1
                and isinstance(node.left, ast.Attribute)
                and node.left.attr == "__class__"
                and isinstance(node.left.value, ast.Call)
                and isinstance(node.left.value.func, ast.Attribute)
                and node.left.value.func.attr == "focus_get"
                and not node.left.value.args
                and isinstance(node.comparators[0], ast.Name)
                and node.comparators[0].id in ("mod_tkinter__Entry", "mod_customtkinter__CTkEntry")
            ):
                return ast.copy_location(
                    ast.Call(
                        func=ast.Attribute(
                            value=node.left.value.func.value,
                            attr="_is_entry_focused",
                            ctx=ast.Load(),
                        ),
                        args=[],
                        keywords=[],
                    ),
                    node,
                )
            return node

    _FocusClassIsRw().visit(tree)
    _dedupe_class_methods(tree)
    _lower_tk_scroll_varargs_methods(tree)
