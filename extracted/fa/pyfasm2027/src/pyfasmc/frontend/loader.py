"""Recursive package, stdlib, and pure-Python library loader merging imports into one AST."""

from __future__ import annotations

import ast
import copy
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import cast

from pyfasmc.errors import FrontendError, SourceSpan, UnsupportedFeatureError
from pyfasmc.native_stdlib import NATIVE_STDLIB_FUNCTIONS
from pyfasmc.types import span_of

_SYSTEM_MODULES: frozenset[str] = frozenset({"__future__", "typing", "dataclasses", "pyfasmc_sdk"})
_NATIVE_BRIDGE_MODULE = "_pyfasmc_native"
STDLIB_PY_DIR: Path = (Path(__file__).resolve().parents[1] / "stdlib_py").resolve()
_BINARY_EXT_SUFFIXES: tuple[str, ...] = (".pyd", ".so", ".dll")


class _ModuleNotFoundError(UnsupportedFeatureError):
    """Internal marker: requested module file was not found (not a binary ext or inner error)."""


class _BinaryExtensionError(UnsupportedFeatureError):
    """Internal marker: binary C-extension module cannot be compiled to pure FASM."""


class _MissingExportError(FrontendError):
    """Internal marker: target module loaded cleanly but does not export the requested name."""


@dataclass(slots=True)
class _ModuleNS:
    """Namespace entry for imported modules/packages supporting nested dotted access."""

    symbols: dict[str, str] = field(default_factory=dict)
    constants: dict[str, ast.expr] = field(default_factory=dict)
    children: dict[str, _ModuleNS] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class MergedImportsResult:
    """Result of resolving and merging all local, stdlib, and library imports."""

    tree: ast.Module
    dependencies: tuple[Path, ...]
    native_imports: dict[str, str]  # internal mangled name -> canonical NATIVE_STDLIB key


def _is_main_guard(stmt: ast.stmt) -> bool:
    if not isinstance(stmt, ast.If) or stmt.orelse:
        return False
    test = stmt.test
    return (
        isinstance(test, ast.Compare)
        and len(test.ops) == 1
        and len(test.comparators) == 1
        and isinstance(test.ops[0], ast.Eq)
        and isinstance(test.left, ast.Name)
        and test.left.id == "__name__"
        and isinstance(test.comparators[0], ast.Constant)
        and test.comparators[0].value == "__main__"
    )


def _is_compat_deferred_import(stmt: ast.stmt) -> bool:
    """Defer `import inspect` / `from inspect import signature` to `compat.normalize_compat_ast`."""
    if isinstance(stmt, ast.Import):
        return bool(stmt.names) and all(a.name == "inspect" for a in stmt.names)
    if isinstance(stmt, ast.ImportFrom):
        return (
            stmt.level == 0
            and stmt.module == "inspect"
            and bool(stmt.names)
            and all(a.name == "signature" for a in stmt.names)
        )
    return False


def _is_zero_arg_none_fn(fn: ast.FunctionDef) -> bool:
    if (
        fn.args.posonlyargs
        or fn.args.args
        or fn.args.kwonlyargs
        or fn.args.vararg is not None
        or fn.args.kwarg is not None
        or fn.decorator_list
    ):
        return False
    return fn.returns is None or (isinstance(fn.returns, ast.Constant) and fn.returns.value is None)


def _is_broad_pass_try(stmt: ast.stmt) -> bool:
    if not isinstance(stmt, ast.Try) or not stmt.handlers or stmt.orelse or stmt.finalbody:
        return False
    has_broad_pass = False
    for h in stmt.handlers:
        if not (
            len(h.body) == 1
            and isinstance(h.body[0], ast.Pass)
        ):
            return False
        if h.type is None or (isinstance(h.type, ast.Name) and h.type.id == "Exception"):
            has_broad_pass = True
    return has_broad_pass


def _has_direct_value_return(root: ast.AST) -> bool:
    stack: list[ast.AST] = [root]
    while stack:
        cur = stack.pop()
        if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        if isinstance(cur, ast.Return) and cur.value is not None:
            return True
        stack.extend(ast.iter_child_nodes(cur))
    return False


def _is_compat_ttk_style_patch_fn(fn: ast.FunctionDef) -> bool:
    """True for zero-arg `try: <patch ttk/tb.Style> except Exception: pass` guards."""
    if not _is_zero_arg_none_fn(fn):
        return False
    body = [s for s in fn.body if not _is_docstring(s)]
    if len(body) != 1 or not _is_broad_pass_try(body[0]):
        return False
    try_stmt = body[0]
    assert isinstance(try_stmt, ast.Try)
    if _has_direct_value_return(try_stmt):
        return False
    touches_style = any(
        isinstance(n, ast.Attribute) and n.attr == "Style" for n in ast.walk(try_stmt)
    )
    patches_attr = any(
        isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Attribute) for t in n.targets)
        for n in ast.walk(try_stmt)
    )
    return touches_style and patches_attr


def _is_compat_ttk_theme_guard_fn(fn: ast.FunctionDef, patch_names: set[str]) -> bool:
    """True for zero-arg `if FLAG: try: <tb.Style theme init> except Exception: pass` guards."""
    if not _is_zero_arg_none_fn(fn):
        return False
    body = [s for s in fn.body if not _is_docstring(s)]
    rem = [
        s
        for s in body
        if not (
            isinstance(s, ast.Expr)
            and isinstance(s.value, ast.Call)
            and isinstance(s.value.func, ast.Name)
            and not s.value.args
            and not s.value.keywords
            and s.value.func.id in patch_names
        )
    ]
    if len(rem) != 1 or not isinstance(rem[0], ast.If) or rem[0].orelse:
        return False
    if len(rem[0].body) != 1 or not _is_broad_pass_try(rem[0].body[0]):
        return False
    try_stmt = rem[0].body[0]
    if _has_direct_value_return(try_stmt):
        return False
    return any(
        isinstance(n, ast.Attribute) and n.attr in ("Style", "_theme_objects")
        for n in ast.walk(try_stmt)
    )


def _is_docstring(stmt: ast.stmt) -> bool:
    return (
        isinstance(stmt, ast.Expr)
        and isinstance(stmt.value, ast.Constant)
        and isinstance(stmt.value.value, str)
    )


def _exc_matches_import_error(
    exc_type: ast.expr | None, *, allow_exception: bool = False
) -> bool:
    if exc_type is None:
        return False
    if isinstance(exc_type, ast.Name):
        if exc_type.id in ("ImportError", "ModuleNotFoundError"):
            return True
        return allow_exception and exc_type.id == "Exception"
    if isinstance(exc_type, ast.Tuple):
        return any(
            _exc_matches_import_error(e, allow_exception=allow_exception) for e in exc_type.elts
        )
    return False


def _find_import_error_handler(
    handlers: list[ast.ExceptHandler], *, allow_exception: bool = False
) -> ast.ExceptHandler | None:
    for h in handlers:
        if _exc_matches_import_error(h.type, allow_exception=allow_exception):
            return h
    return None


def _stmts_have_direct_import(stmts: Sequence[ast.stmt], *, allow_exception: bool = False) -> bool:
    for s in stmts:
        if isinstance(s, (ast.Import, ast.ImportFrom)):
            return True
        if (
            isinstance(s, ast.Try)
            and _find_import_error_handler(s.handlers, allow_exception=allow_exception) is not None
            and _stmts_have_direct_import(s.body, allow_exception=allow_exception)
        ):
            return True
    return False


def _encode_module_prefix(dotted: str) -> str:
    # Keep simple single-segment names backward compatible (`models` -> `mod_models`).
    parts = [seg.replace("__", "_d") for seg in dotted.split(".")]
    return "mod_" + "__".join(parts)


def _eval_module_const(
    node: ast.expr, env: dict[str, ast.expr] | None = None
) -> ast.expr | None:
    """Fold a module-level constant expression (scalars, arith, and immutable tuples)."""
    if isinstance(node, ast.Constant) and (
        node.value is None or isinstance(node.value, (bool, int, float, str, bytes))
    ):
        return ast.Constant(value=node.value)
    if isinstance(node, ast.Name) and env is not None and node.id in env:
        return copy.deepcopy(env[node.id])
    if isinstance(node, ast.Tuple):
        elts: list[ast.expr] = []
        for raw_elt in node.elts:
            if isinstance(raw_elt, ast.Starred):
                inner = _eval_module_const(raw_elt.value, env)
                if not isinstance(inner, ast.Tuple):
                    return None
                elts.extend(copy.deepcopy(inner.elts))
            else:
                ev = _eval_module_const(raw_elt, env)
                if ev is None:
                    return None
                elts.append(ev)
        return ast.Tuple(elts=elts, ctx=ast.Load())
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        inner = _eval_module_const(node.operand, env)
        if (
            isinstance(inner, ast.Constant)
            and isinstance(inner.value, (int, float))
            and not isinstance(inner.value, bool)
        ):
            val = -inner.value if isinstance(node.op, ast.USub) else +inner.value
            return ast.Constant(value=val)
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult)):
        left = _eval_module_const(node.left, env)
        right = _eval_module_const(node.right, env)
        if (
            isinstance(left, ast.Constant)
            and isinstance(right, ast.Constant)
            and isinstance(left.value, (int, float))
            and isinstance(right.value, (int, float))
            and not isinstance(left.value, bool)
            and not isinstance(right.value, bool)
        ):
            if isinstance(node.op, ast.Add):
                return ast.Constant(value=left.value + right.value)
            if isinstance(node.op, ast.Sub):
                return ast.Constant(value=left.value - right.value)
            return ast.Constant(value=left.value * right.value)
    return None


def _target_names(target: ast.expr) -> set[str]:
    if isinstance(target, ast.Name):
        return {target.id}
    if isinstance(target, ast.Tuple):
        out: set[str] = set()
        for elt in target.elts:
            out |= _target_names(elt)
        return out
    return set()


def _collect_local_bindings(stmts: list[ast.stmt]) -> set[str]:
    names: set[str] = set()
    for stmt in stmts:
        if isinstance(stmt, ast.FunctionDef):
            names.add(stmt.name)
        elif isinstance(stmt, ast.Assign):
            for t in stmt.targets:
                names |= _target_names(t)
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
            names.add(stmt.target.id)
        elif isinstance(stmt, ast.For):
            names |= _target_names(stmt.target)
            names |= _collect_local_bindings(stmt.body)
            names |= _collect_local_bindings(stmt.orelse)
        elif isinstance(stmt, (ast.If, ast.While)):
            names |= _collect_local_bindings(stmt.body)
            names |= _collect_local_bindings(stmt.orelse)
        elif isinstance(stmt, ast.Try):
            names |= _collect_local_bindings(stmt.body)
            for h in stmt.handlers:
                if h.name is not None:
                    names.add(h.name)
                names |= _collect_local_bindings(h.body)
            names |= _collect_local_bindings(stmt.orelse)
            names |= _collect_local_bindings(stmt.finalbody)
        elif isinstance(stmt, ast.With):
            for item in stmt.items:
                if item.optional_vars is not None:
                    names |= _target_names(item.optional_vars)
            names |= _collect_local_bindings(stmt.body)
    return names


def _resolve_dotted_in_root(dotted: str, root: Path) -> tuple[Path, bool] | None:
    parts = dotted.split(".")
    if any(not p or p == ".." or p == "." for p in parts):
        return None
    pkg_init = root.joinpath(*parts, "__init__.py")
    if pkg_init.is_file():
        return pkg_init.resolve(), True
    mod_file = root.joinpath(*parts[:-1], f"{parts[-1]}.py")
    if mod_file.is_file():
        return mod_file.resolve(), False
    return None


def _find_binary_extension(dotted: str, roots: Sequence[Path]) -> Path | None:
    parts = dotted.split(".")
    last = parts[-1]
    for root in roots:
        parent = root.joinpath(*parts[:-1])
        if not parent.is_dir():
            continue
        for suffix in _BINARY_EXT_SUFFIXES:
            exact = parent / f"{last}{suffix}"
            if exact.is_file():
                return exact.resolve()
            for cand in parent.glob(f"{last}.*{suffix}"):
                if cand.is_file():
                    return cand.resolve()
    return None


def _is_under_dir(path: Path, directory: Path) -> bool:
    try:
        path.resolve().relative_to(directory.resolve())
        return True
    except ValueError:
        return False


def _attach_dotted_namespace(
    root_map: dict[str, _ModuleNS],
    dotted: str,
    target_ns: _ModuleNS,
    alias: str | None,
) -> None:
    if alias is not None:
        root_map[alias] = target_ns
        return
    parts = dotted.split(".")
    cur_map = root_map
    for seg in parts[:-1]:
        node = cur_map.get(seg)
        if node is None:
            node = _ModuleNS()
            cur_map[seg] = node
        cur_map = node.children
    existing = cur_map.get(parts[-1])
    if existing is not None:
        # Preserve child submodules loaded earlier when binding the parent package.
        merged_children = dict(existing.children)
        merged_children.update(target_ns.children)
        cur_map[parts[-1]] = _ModuleNS(
            symbols=dict(target_ns.symbols),
            constants=dict(target_ns.constants),
            children=merged_children,
        )
    else:
        cur_map[parts[-1]] = target_ns


def _extract_attr_chain(node: ast.expr) -> list[str] | None:
    parts: list[str] = []
    cur: ast.expr = node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if not isinstance(cur, ast.Name):
        return None
    parts.append(cur.id)
    parts.reverse()
    return parts


def _collect_direct_globals(stmts: list[ast.stmt]) -> set[str]:
    names: set[str] = set()
    for stmt in stmts:
        if isinstance(stmt, ast.Global):
            names.update(stmt.names)
        elif isinstance(stmt, ast.FunctionDef):
            continue
        elif isinstance(stmt, (ast.If, ast.While, ast.For)):
            names |= _collect_direct_globals(stmt.body)
            names |= _collect_direct_globals(stmt.orelse)
        elif isinstance(stmt, ast.With):
            names |= _collect_direct_globals(stmt.body)
        elif isinstance(stmt, ast.Try):
            names |= _collect_direct_globals(stmt.body)
            for h in stmt.handlers:
                names |= _collect_direct_globals(h.body)
            names |= _collect_direct_globals(stmt.orelse)
            names |= _collect_direct_globals(stmt.finalbody)
    return names


class _ScopeRenamer(ast.NodeTransformer):
    """Rewrites module symbols, constants, and dotted module accesses respecting local scopes."""

    def __init__(
        self,
        name_map: dict[str, str],
        const_map: dict[str, ast.expr],
        module_aliases: dict[str, _ModuleNS],
        filename: str,
        file_path: str | None = None,
        *,
        compat: bool = False,
    ) -> None:
        self.name_map = name_map
        self.const_map = const_map
        self.module_aliases = module_aliases
        self.filename = filename
        self.file_path = file_path
        self.compat = compat
        self._scopes: list[set[str]] = []
        self._global_decls: list[set[str]] = []

    def _is_shadowed(self, ident: str) -> bool:
        return any(ident in scope for scope in self._scopes)

    def _clone_const(self, expr: ast.expr, ref: ast.AST) -> ast.expr:
        cloned = copy.deepcopy(expr)
        return ast.copy_location(cloned, ref)

    def _resolve_ns_chain(
        self, chain: list[str], node: ast.Attribute
    ) -> tuple[str, str | ast.expr] | None:
        head = chain[0]
        if self._is_shadowed(head) or head not in self.module_aliases:
            return None
        cur = self.module_aliases[head]
        for seg in chain[1:-1]:
            nxt = cur.children.get(seg)
            if nxt is None:
                # Could be accessing a method/attr on a module-level constant or class.
                if seg in cur.symbols or seg in cur.constants:
                    return None
                raise FrontendError(
                    f"Module '{'.'.join(chain[:-1])}' has no submodule '{seg}'",
                    span=span_of(node),
                    filename=self.filename,
                )
            cur = nxt
        leaf = chain[-1]
        if leaf in cur.symbols:
            return ("sym", cur.symbols[leaf])
        if leaf in cur.constants:
            return ("const", cur.constants[leaf])
        if cur.symbols.get("loads") == "mod_json__loads" and leaf == "JSONDecodeError":
            return ("const", ast.Name(id="ValueError", ctx=ast.Load()))
        if leaf in cur.children:
            raise FrontendError(
                f"Submodule '{'.'.join(chain)}' cannot be used as a value",
                span=span_of(node),
                filename=self.filename,
            )
        raise FrontendError(
            f"Module '{'.'.join(chain[:-1])}' does not export '{leaf}'",
            span=span_of(node),
            filename=self.filename,
        )

    def _rewrite_type_expr(self, node: ast.expr) -> ast.expr:
        if isinstance(node, ast.Name) and node.id in self.name_map:
            return ast.copy_location(ast.Name(id=self.name_map[node.id], ctx=node.ctx), node)
        if isinstance(node, ast.Attribute):
            chain = _extract_attr_chain(node)
            if chain is not None and len(chain) >= 2:
                resolved = self._resolve_ns_chain(chain, node)
                if resolved is not None and resolved[0] == "sym":
                    return ast.copy_location(
                        ast.Name(id=cast(str, resolved[1]), ctx=node.ctx), node
                    )
        if isinstance(node, ast.Subscript):
            node.value = self._rewrite_type_expr(node.value)
            node.slice = self._rewrite_type_expr(node.slice)
            if (
                self.compat
                and isinstance(node.value, ast.Name)
                and node.value.id == "mod_subprocess__Popen"
            ):
                return node.value
        elif isinstance(node, (ast.Tuple, ast.List)):
            node.elts = [self._rewrite_type_expr(e) for e in node.elts]
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
            node.left = self._rewrite_type_expr(node.left)
            node.right = self._rewrite_type_expr(node.right)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            if node.value in self.name_map:
                return ast.copy_location(ast.Constant(value=self.name_map[node.value]), node)
            if any(ch in node.value for ch in ("|", "[", ",", ".")):
                try:
                    parsed_ann = ast.parse(node.value, mode="eval").body
                except SyntaxError:
                    return node
                before = ast.dump(parsed_ann)
                rewritten_ann = self._rewrite_type_expr(parsed_ann)
                if ast.dump(rewritten_ann) != before:
                    return ast.copy_location(
                        ast.Constant(value=ast.unparse(rewritten_ann)), node
                    )
        return node

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
        for arg in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs):
            if arg.annotation is not None:
                arg.annotation = self._rewrite_type_expr(arg.annotation)
        if node.returns is not None:
            node.returns = self._rewrite_type_expr(node.returns)
        node.args.defaults = [cast(ast.expr, self.visit(d)) for d in node.args.defaults]
        gdecls = _collect_direct_globals(node.body)
        local = ({a.arg for a in node.args.args} | _collect_local_bindings(node.body)) - gdecls
        self._scopes.append(local)
        self._global_decls.append(gdecls)
        node.body = [cast(ast.stmt, self.visit(s)) for s in node.body]
        self._global_decls.pop()
        self._scopes.pop()
        return node

    def visit_ClassDef(self, node: ast.ClassDef) -> ast.AST:
        node.decorator_list = [cast(ast.expr, self.visit(d)) for d in node.decorator_list]
        new_bases: list[ast.expr] = []
        for b in node.bases:
            if self.compat and isinstance(b, ast.IfExp):
                rb = self._rewrite_type_expr(b.body)
                ro = self._rewrite_type_expr(b.orelse)
                if (
                    isinstance(rb, ast.Name)
                    and isinstance(ro, ast.Name)
                    and {rb.id, ro.id} == {"mod_ttkbootstrap__Window", "mod_tkinter__Tk"}
                ):
                    new_bases.append(
                        ast.copy_location(
                            ast.Name(id="mod_ttkbootstrap__Window", ctx=ast.Load()), b
                        )
                    )
                    continue
            new_bases.append(self._rewrite_type_expr(b))
        node.bases = new_bases
        new_body: list[ast.stmt] = []
        for stmt in node.body:
            if isinstance(stmt, ast.AnnAssign):
                stmt.annotation = self._rewrite_type_expr(stmt.annotation)
                if stmt.value is not None:
                    stmt.value = cast(ast.expr, self.visit(stmt.value))
                new_body.append(stmt)
            else:
                new_body.append(cast(ast.stmt, self.visit(stmt)))
        node.body = new_body
        return node

    def visit_AnnAssign(self, node: ast.AnnAssign) -> ast.AST:
        node.annotation = self._rewrite_type_expr(node.annotation)
        if node.value is not None:
            node.value = cast(ast.expr, self.visit(node.value))
        return node

    def visit_Call(self, node: ast.Call) -> ast.AST:
        if (
            isinstance(node.func, ast.Name)
            and node.func.id == "hasattr"
            and not self._is_shadowed("hasattr")
            and len(node.args) == 2
            and not node.keywords
            and isinstance(node.args[1], ast.Constant)
            and isinstance(node.args[1].value, str)
        ):
            chain_h = _extract_attr_chain(node.args[0])
            if (
                chain_h is not None
                and chain_h[0] in self.module_aliases
                and not self._is_shadowed(chain_h[0])
            ):
                cur_h = self.module_aliases[chain_h[0]]
                ok_h = True
                for seg in chain_h[1:]:
                    nxt_h = cur_h.children.get(seg)
                    if nxt_h is None:
                        ok_h = False
                        break
                    cur_h = nxt_h
                if ok_h:
                    leaf_h = node.args[1].value
                    present = (
                        leaf_h in cur_h.symbols
                        or leaf_h in cur_h.constants
                        or leaf_h in cur_h.children
                    )
                    return ast.copy_location(ast.Constant(value=present), node)
        if (
            isinstance(node.func, ast.Name)
            and node.func.id == "getattr"
            and not self._is_shadowed("getattr")
            and len(node.args) in (2, 3)
            and not node.keywords
            and isinstance(node.args[1], ast.Constant)
            and isinstance(node.args[1].value, str)
        ):
            chain = _extract_attr_chain(node.args[0])
            if (
                chain is not None
                and chain[0] in self.module_aliases
                and not self._is_shadowed(chain[0])
            ):
                cur = self.module_aliases[chain[0]]
                ok = True
                for seg in chain[1:]:
                    nxt = cur.children.get(seg)
                    if nxt is None:
                        ok = False
                        break
                    cur = nxt
                if ok:
                    leaf = node.args[1].value
                    if leaf in cur.symbols:
                        return ast.copy_location(
                            ast.Name(id=cur.symbols[leaf], ctx=ast.Load()), node
                        )
                    if leaf in cur.constants:
                        return self._clone_const(cur.constants[leaf], node)
                    if len(node.args) == 3:
                        return cast(ast.AST, self.visit(node.args[2]))
                    raise FrontendError(
                        f"Module '{'.'.join(chain)}' does not export '{leaf}'",
                        span=span_of(node),
                        filename=self.filename,
                    )
        return self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> ast.AST:
        chain = _extract_attr_chain(node)
        if chain is not None and len(chain) >= 2:
            head = chain[0]
            if not self._is_shadowed(head) and head in self.module_aliases:
                # Handle attribute access on a module-level symbol/constant (e.g. mod.TAG.upper()).
                cur = self.module_aliases[head]
                prefix_len = 1
                while prefix_len < len(chain) - 1 and chain[prefix_len] in cur.children:
                    cur = cur.children[chain[prefix_len]]
                    prefix_len += 1
                leaf = chain[prefix_len]
                if prefix_len == len(chain) - 1:
                    resolved = self._resolve_ns_chain(chain, node)
                    if resolved is not None:
                        if resolved[0] == "sym":
                            return ast.copy_location(
                                ast.Name(id=cast(str, resolved[1]), ctx=node.ctx), node
                            )
                        return self._clone_const(cast(ast.expr, resolved[1]), node)
                elif leaf in cur.constants and isinstance(node.ctx, ast.Load):
                    # Rebuild Attribute chain rooted at cloned constant expression.
                    base_expr = self._clone_const(cur.constants[leaf], node)
                    for attr in chain[prefix_len + 1 :]:
                        base_expr = ast.copy_location(
                            ast.Attribute(value=base_expr, attr=attr, ctx=ast.Load()), node
                        )
                    return base_expr
        return self.generic_visit(node)

    def visit_Compare(self, node: ast.Compare) -> ast.AST:
        if (
            self.compat
            and len(node.ops) == 1
            and isinstance(node.ops[0], (ast.Is, ast.IsNot))
            and len(node.comparators) == 1
        ):
            lhs = node.left
            rhs = node.comparators[0]
            alias_nm: str | None = None
            if (
                isinstance(lhs, ast.Name)
                and isinstance(rhs, ast.Constant)
                and rhs.value is None
            ):
                alias_nm = lhs.id
            elif (
                isinstance(rhs, ast.Name)
                and isinstance(lhs, ast.Constant)
                and lhs.value is None
            ):
                alias_nm = rhs.id
            if (
                alias_nm is not None
                and not self._is_shadowed(alias_nm)
                and alias_nm in self.module_aliases
            ):
                return ast.copy_location(
                    ast.Constant(value=isinstance(node.ops[0], ast.IsNot)), node
                )
        return self.generic_visit(node)

    def visit_Global(self, node: ast.Global) -> ast.AST:
        node.names = [self.name_map.get(n, n) for n in node.names]
        return node

    def visit_Name(self, node: ast.Name) -> ast.AST:
        if (
            isinstance(node.ctx, ast.Store)
            and self._global_decls
            and node.id in self._global_decls[-1]
            and node.id in self.name_map
        ):
            return ast.copy_location(ast.Name(id=self.name_map[node.id], ctx=node.ctx), node)
        if isinstance(node.ctx, ast.Load) and not self._is_shadowed(node.id):
            if node.id == "__file__" and self.file_path is not None:
                return ast.copy_location(ast.Constant(value=self.file_path), node)
            if node.id in self.name_map:
                return ast.copy_location(ast.Name(id=self.name_map[node.id], ctx=node.ctx), node)
            if node.id in self.const_map:
                return self._clone_const(self.const_map[node.id], node)
        return node


def _collect_referenced_defs(stmts: Sequence[ast.stmt], known: set[str]) -> set[str]:
    refs: set[str] = set()
    for stmt in stmts:
        for node in ast.walk(stmt):
            if isinstance(node, ast.Name) and node.id in known:
                refs.add(node.id)
            elif (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and node.value in known
            ):
                refs.add(node.value)
    return refs


_JSON_DISPATCH_SYMS: frozenset[str] = frozenset({"__pyfasmc_json_dumps", "__pyfasmc_json_dump"})
_JSON_DUMP_HELPERS: tuple[str, ...] = (
    "mod_json__dumps_bool",
    "mod_json__dumps_int",
    "mod_json__dumps_float",
    "mod_json__dumps_str",
    "mod_json__dumps_list_str",
    "mod_json__dumps_list_int",
    "mod_json__dumps_dict_str_int",
    "mod_json__dumps_dict_str_float",
    "mod_json__dumps_dict_str_opt_float",
    "mod_json__dumps_dict_str_opt_int",
    "mod_json__dumps_dict_str_opt_str",
    "mod_json__dumps_dict_str_opt_bool",
    "mod_json__dumps_dict_str_str",
    "mod_json__dumps_dict_str_bool",
    "mod_json__dumps_value",
)
_PYGAME_EXTRA_HELPERS: dict[str, tuple[str, ...]] = {
    "mod_pygame___core__Surface": ("mod_pygame___core__create_surface_size",),
    "mod_pygame___core__Rect": (
        "mod_pygame___core__rect_from_rect",
        "mod_pygame___core__rect_from_tuple",
    ),
    "mod_pygame__display__set_mode": ("mod_pygame__display__set_mode_flags",),
    "mod_pygame__draw__rect": (
        "mod_pygame__draw__rect_rgba",
        "mod_pygame__draw__rect_tuple",
        "mod_pygame__draw__rect_rgba_tuple",
    ),
    "mod_pygame__draw__circle": ("mod_pygame__draw__circle_rgba",),
    "mod_pygame__gfxdraw__aacircle": ("mod_pygame__gfxdraw__aacircle_rgba",),
    "mod_pygame__gfxdraw__filled_circle": ("mod_pygame__gfxdraw__filled_circle_rgba",),
    "mod_pygame__gfxdraw__aapolygon": ("mod_pygame__gfxdraw__aapolygon_rgba",),
    "mod_pygame__gfxdraw__filled_polygon": ("mod_pygame__gfxdraw__filled_polygon_rgba",),
    "mod_pygame__draw__line": ("mod_pygame__draw__line_rgba",),
    "mod_pygame__draw__polygon": ("mod_pygame__draw__polygon_rgba",),
    "mod_pygame__draw__ellipse": (
        "mod_pygame__draw__ellipse_rgba",
        "mod_pygame__draw__ellipse_tuple",
        "mod_pygame__draw__ellipse_rgba_tuple",
    ),
    "mod_pygame__draw__arc": ("mod_pygame__draw__arc_tuple",),
    "mod_pathlib__Path": ("mod_pathlib__home",),
    "mod_random__choices": ("mod_random__choices_int",),
    "mod_random__shuffle": ("mod_random__randint",),
    "mod_random__choice": ("mod_random__randint",),
    "mod_random__sample": ("mod_random__randint",),
    "mod_struct__pack": ("mod_struct___pack_fmt_ints", "mod_struct___f64_bits"),
    "mod_array__array": ("mod_array__array_from_list", "mod_array__array_from_floats"),
    "mod_numpy__multiply": ("mod_numpy__mul_out", "mod_numpy__mul_scalar_out"),
    "mod_numpy__add": ("mod_numpy__add_out", "mod_numpy__add_scalar_out"),
    "mod_re__sub": ("mod_re__finditer",),
    "mod_datetime__timezone": ("mod_datetime__UTC",),
}


def _needs_tk_event_class(stmts: Sequence[ast.stmt]) -> bool:
    """Return True when compat_infer may synthesize `tkinter.Event` on a handler."""
    bound_methods: set[str] = set()
    for st in stmts:
        for node in ast.walk(st):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in ("bind", "bind_all", "tag_bind")
            ):
                cb_idx = 2 if node.func.attr == "tag_bind" else 1
                if len(node.args) > cb_idx:
                    cb_arg = node.args[cb_idx]
                    if (
                        isinstance(cb_arg, ast.Attribute)
                        and isinstance(cb_arg.value, ast.Name)
                        and cb_arg.value.id == "self"
                    ):
                        bound_methods.add(cb_arg.attr)
                    elif (
                        isinstance(cb_arg, ast.Lambda)
                        and (len(cb_arg.args.args) - len(cb_arg.args.defaults)) == 1
                    ):
                        ev_p = cb_arg.args.args[0].arg
                        if any(
                            isinstance(n, ast.Name)
                            and isinstance(n.ctx, ast.Load)
                            and n.id == ev_p
                            for n in ast.walk(cb_arg.body)
                        ):
                            return True
    for st in stmts:
        for node in ast.walk(st):
            if isinstance(node, ast.FunctionDef) and (
                node.name.startswith("_on_") or node.name in bound_methods
            ):
                for arg in node.args.args:
                    if arg.arg == "event" and arg.annotation is None:
                        return True
    return False


def _tree_shake_defs(
    merged_defs: list[ast.stmt],
    merged_inits: list[tuple[str, ast.stmt]],
    root_stmts: list[ast.stmt],
    *,
    compat: bool = False,
) -> tuple[list[ast.stmt], list[ast.stmt]]:
    """Keep only merged definitions and module initializers transitively referenced by root."""
    def_map: dict[str, ast.stmt] = {}
    for d in merged_defs:
        assert isinstance(d, (ast.FunctionDef, ast.ClassDef))
        def_map[d.name] = d
    init_map: dict[str, list[ast.stmt]] = {}
    for nm, st in merged_inits:
        init_map.setdefault(nm, []).append(st)
    known = set(def_map) | set(init_map)
    if not known:
        return merged_defs, []

    tk_event_sym: str | None = None
    if compat:
        if "mod_tkinter__Event" in known:
            tk_event_sym = "mod_tkinter__Event"
        elif "mod__tk_event__Event" in known:
            tk_event_sym = "mod__tk_event__Event"

    scan_known = known | _JSON_DISPATCH_SYMS
    needed: set[str] = set()
    stack: list[str] = []
    for ref in _collect_referenced_defs(root_stmts, scan_known):
        if ref in _JSON_DISPATCH_SYMS:
            stack.extend(h for h in _JSON_DUMP_HELPERS if h in known)
        else:
            stack.append(ref)
    if tk_event_sym is not None and _needs_tk_event_class(root_stmts):
        stack.append(tk_event_sym)
    while stack:
        name = stack.pop()
        if name in needed:
            continue
        needed.add(name)
        for extra in _PYGAME_EXTRA_HELPERS.get(name, ()):
            if extra in known and extra not in needed:
                stack.append(extra)
        if (
            compat
            and name == "mod_PIL__Image__open"
            and "mod_PIL__Image__open_bytes" in known
            and "mod_PIL__Image__open_bytes" not in needed
        ):
            stack.append("mod_PIL__Image__open_bytes")
        nodes_to_scan: list[ast.stmt] = []
        if name in def_map:
            nodes_to_scan.append(def_map[name])
        if name in init_map:
            nodes_to_scan.extend(init_map[name])
        if (
            tk_event_sym is not None
            and tk_event_sym not in needed
            and _needs_tk_event_class(nodes_to_scan)
        ):
            stack.append(tk_event_sym)
        for dep in _collect_referenced_defs(nodes_to_scan, scan_known):
            if dep in _JSON_DISPATCH_SYMS:
                stack.extend(h for h in _JSON_DUMP_HELPERS if h in known and h not in needed)
            elif dep not in needed:
                stack.append(dep)
    shaken_defs: list[ast.stmt] = [
        d
        for d in merged_defs
        if isinstance(d, (ast.FunctionDef, ast.ClassDef)) and d.name in needed
    ]
    shaken_inits = [st for nm, st in merged_inits if nm in needed]
    return shaken_defs, shaken_inits


def _rewrite_literal_dunder_imports(tree: ast.Module) -> None:
    """Rewrite `__import__("mod")` with a literal module name into `import mod as _dimport_...`."""
    added: dict[str, str] = {}

    class _Rw(ast.NodeTransformer):
        def visit_Call(self, node: ast.Call) -> ast.AST:
            self.generic_visit(node)
            if (
                isinstance(node.func, ast.Name)
                and node.func.id == "__import__"
                and len(node.args) == 1
                and not node.keywords
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
            ):
                mod_name = node.args[0].value
                parts = mod_name.split(".")
                if parts and all(p.isidentifier() for p in parts):
                    alias = added.get(mod_name)
                    if alias is None:
                        alias = "_dimport_" + mod_name.replace(".", "__")
                        added[mod_name] = alias
                    return ast.copy_location(ast.Name(id=alias, ctx=ast.Load()), node)
            return node

    _Rw().visit(tree)
    if not added:
        return
    insert_at = 0
    while insert_at < len(tree.body):
        cur = tree.body[insert_at]
        if _is_docstring(cur) or (isinstance(cur, ast.ImportFrom) and cur.module == "__future__"):
            insert_at += 1
        else:
            break
    imp_nodes: list[ast.stmt] = []
    for mod_name, alias in sorted(added.items()):
        imp = ast.Import(names=[ast.alias(name=mod_name, asname=alias)])
        ast.fix_missing_locations(imp)
        imp_nodes.append(imp)
    tree.body[insert_at:insert_at] = imp_nodes


def merge_local_imports(
    root_tree: ast.Module,
    *,
    filename: str,
    base_dir: Path | None,
    lib_paths: Sequence[Path] = (),
    override_paths: Sequence[Path] = (),
    target: str = "win64",
    compat: bool = False,
) -> MergedImportsResult:
    """Resolve override, local, package, stdlib_py, and --lib-path imports into one merged AST."""
    if compat:
        _rewrite_literal_dunder_imports(root_tree)
    override_roots: list[Path] = []
    for op in override_paths:
        resolved_op = op.resolve()
        if resolved_op not in override_roots:
            override_roots.append(resolved_op)
    search_roots: list[Path] = []
    if base_dir is not None:
        search_roots.append(base_dir.resolve())
    search_roots.append(STDLIB_PY_DIR)
    for lp in lib_paths:
        resolved_lp = lp.resolve()
        if resolved_lp not in search_roots:
            search_roots.append(resolved_lp)

    merged_imports: list[ast.stmt] = []
    merged_defs: list[ast.stmt] = []
    merged_inits: list[tuple[str, ast.stmt]] = []
    native_imports: dict[str, str] = {}
    loaded: dict[Path, _ModuleNS] = {}
    dep_order: list[Path] = []
    visiting: set[Path] = set()
    root_path = (
        Path(filename).resolve() if filename != "<input>" and Path(filename).is_file() else None
    )
    if root_path is not None:
        visiting.add(root_path)

    def resolve_module(
        dotted: str,
        caller_dir: Path | None,
        import_node: ast.stmt,
        caller_file: str,
        *,
        strict: bool,
    ) -> tuple[Path, bool] | None:
        roots: list[Path] = list(override_roots)
        if caller_dir is not None:
            resolved_caller = caller_dir.resolve()
            if resolved_caller not in roots:
                roots.append(resolved_caller)
        for r in search_roots:
            if r not in roots:
                roots.append(r)
        for r in roots:
            found = _resolve_dotted_in_root(dotted, r)
            if found is not None:
                return found
        ext = _find_binary_extension(dotted, roots)
        if ext is not None:
            raise _BinaryExtensionError(
                f"Binary C-extension module '{dotted}' ({ext}) cannot be compiled to pure "
                "standalone FASM; only pure-Python (.py) libraries in the pyfasmc subset "
                "are supported",
                span=span_of(import_node),
                filename=caller_file,
            )
        if strict:
            raise _ModuleNotFoundError(
                f"Import from module '{dotted}' is not allowed "
                "(whitelist: __future__, typing, dataclasses, pyfasmc_sdk, native stdlib, "
                "local packages, or --lib-path .py libraries)",
                span=span_of(import_node),
                filename=caller_file,
            )
        return None

    pkg_const_cache: dict[Path, dict[str, ast.expr]] = {}

    def _lookup_pkg_attr(
        pkg_dotted: str, attr_name: str, ref: ast.stmt, caller_file: str
    ) -> tuple[str, str | ast.expr | _ModuleNS] | None:
        pkg_found = resolve_module(pkg_dotted, None, ref, caller_file, strict=False)
        if pkg_found is None:
            return None
        pkg_path = pkg_found[0].resolve()
        if pkg_path in loaded:
            bns = loaded[pkg_path]
            if attr_name in bns.symbols:
                return ("sym", bns.symbols[attr_name])
            if attr_name in bns.constants:
                return ("const", bns.constants[attr_name])
            if attr_name in bns.children:
                return ("mod", bns.children[attr_name])
        if not pkg_found[1]:
            return None
        if pkg_path not in pkg_const_cache:
            consts: dict[str, ast.expr] = {}
            try:
                pkg_src = pkg_path.read_text(encoding="utf-8-sig")
                pkg_tree = ast.parse(pkg_src, filename=str(pkg_path))
            except (OSError, SyntaxError):
                pkg_tree = ast.Module(body=[], type_ignores=[])
            for pst in pkg_tree.body:
                if (
                    isinstance(pst, ast.Assign)
                    and len(pst.targets) == 1
                    and isinstance(pst.targets[0], ast.Name)
                    and isinstance(pst.value, ast.Constant)
                ):
                    consts[pst.targets[0].id] = pst.value
                elif (
                    isinstance(pst, ast.AnnAssign)
                    and isinstance(pst.target, ast.Name)
                    and isinstance(pst.value, ast.Constant)
                ):
                    consts[pst.target.id] = pst.value
            pkg_const_cache[pkg_path] = consts
        hit = pkg_const_cache[pkg_path].get(attr_name)
        if hit is not None:
            return ("const", hit)
        return None

    def load_module(
        dotted: str,
        mod_path: Path,
        is_pkg: bool,
        import_node: ast.stmt,
    ) -> _ModuleNS:
        resolved = mod_path.resolve()
        if resolved in loaded:
            return loaded[resolved]
        if resolved in visiting:
            raise FrontendError(
                f"Circular import involving module '{dotted}'",
                span=span_of(import_node),
                filename=filename,
            )
        visiting.add(resolved)
        try:
            return _load_module_body(dotted, resolved, is_pkg, import_node)
        finally:
            visiting.discard(resolved)

    def _load_module_body(
        dotted: str,
        resolved: Path,
        is_pkg: bool,
        import_node: ast.stmt,
    ) -> _ModuleNS:
        try:
            src = resolved.read_text(encoding="utf-8-sig")
            tree = ast.parse(src, filename=str(resolved))
        except SyntaxError as exc:
            err_span = (
                SourceSpan(line=exc.lineno, col=exc.offset or 1)
                if exc.lineno is not None
                else None
            )
            raise FrontendError(
                f"Syntax error in '{dotted}': {exc.msg}",
                span=err_span,
                filename=str(resolved),
            ) from exc

        in_stdlib = _is_under_dir(resolved, STDLIB_PY_DIR)
        if compat and not in_stdlib:
            from pyfasmc.frontend.compat_ctypes import lower_optional_ctypes_cdll_fallback

            lower_optional_ctypes_cdll_fallback(tree)
            _rewrite_literal_dunder_imports(tree)
        prefix = _encode_module_prefix(dotted)
        ns = _ModuleNS()
        name_map: dict[str, str] = {}
        const_map: dict[str, ast.expr] = {}
        mod_aliases: dict[str, _ModuleNS] = {}
        own_defs: list[ast.stmt] = []
        own_inits: list[tuple[str, ast.stmt]] = []
        mutated_globals: set[str] = {
            gn
            for node in ast.walk(tree)
            if isinstance(node, ast.Global)
            for gn in node.names
        }
        pkg_parts = dotted.split(".") if is_pkg else dotted.split(".")[:-1]

        # First pass: collect module's own defs, constants, and runtime-initialized globals.
        if in_stdlib and dotted == "json":
            ns.symbols["dumps"] = "__pyfasmc_json_dumps"
            ns.symbols["dump"] = "__pyfasmc_json_dump"
        for stmt in tree.body:
            if isinstance(stmt, (ast.FunctionDef, ast.ClassDef)):
                mangled = f"{prefix}__{stmt.name}"
                ns.symbols[stmt.name] = mangled
                name_map[stmt.name] = mangled
                own_defs.append(stmt)
            elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
                tname = stmt.target.id
                if stmt.value is None:
                    raise UnsupportedFeatureError(
                        f"Module variable '{dotted}.{tname}' requires a value",
                        span=span_of(stmt),
                        filename=str(resolved),
                    )
                if in_stdlib and dotted == "sys" and tname == "platform":
                    cval: ast.expr | None = ast.Constant(
                        value="win32" if target == "win64" else "linux"
                    )
                elif tname in mutated_globals or tname in name_map:
                    cval = None
                else:
                    cval = _eval_module_const(stmt.value, const_map)
                if cval is not None:
                    ns.constants[tname] = cval
                    const_map[tname] = cval
                else:
                    mangled = f"{prefix}__{tname}"
                    ns.symbols[tname] = mangled
                    name_map[tname] = mangled
                    const_map.pop(tname, None)
                    ns.constants.pop(tname, None)
                    init_ann = ast.copy_location(
                        ast.AnnAssign(
                            target=ast.copy_location(
                                ast.Name(id=mangled, ctx=ast.Store()), stmt.target
                            ),
                            annotation=stmt.annotation,
                            value=stmt.value,
                            simple=1,
                        ),
                        stmt,
                    )
                    own_inits.append((mangled, init_ann))
            elif isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(
                stmt.targets[0], ast.Name
            ):
                tname = stmt.targets[0].id
                cval = (
                    None
                    if tname in mutated_globals or tname in name_map
                    else _eval_module_const(stmt.value, const_map)
                )
                if cval is not None:
                    ns.constants[tname] = cval
                    const_map[tname] = cval
                else:
                    mangled = f"{prefix}__{tname}"
                    ns.symbols[tname] = mangled
                    name_map[tname] = mangled
                    const_map.pop(tname, None)
                    ns.constants.pop(tname, None)
                    init_asg = ast.copy_location(
                        ast.Assign(
                            targets=[
                                ast.copy_location(
                                    ast.Name(id=mangled, ctx=ast.Store()), stmt.targets[0]
                                )
                            ],
                            value=stmt.value,
                        ),
                        stmt,
                    )
                    own_inits.append((mangled, init_asg))

        def _is_import_err_handler(handler: ast.ExceptHandler) -> bool:
            if handler.type is None:
                return True
            if isinstance(handler.type, ast.Name):
                return handler.type.id in ("ImportError", "ModuleNotFoundError", "Exception")
            if isinstance(handler.type, ast.Tuple):
                return any(
                    isinstance(el, ast.Name)
                    and el.id in ("ImportError", "ModuleNotFoundError", "Exception")
                    for el in handler.type.elts
                )
            return False

        def _is_pass_only(stmts: Sequence[ast.stmt]) -> bool:
            return all(isinstance(s, ast.Pass) for s in stmts)

        def _contains_def_or_import(stmts: Sequence[ast.stmt]) -> bool:
            return any(
                isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom))
                for s in stmts
                for n in ast.walk(s)
            )

        def _collect_compat_assign(s: ast.stmt) -> None:
            if (
                isinstance(s, ast.Assign)
                and len(s.targets) == 1
                and isinstance(s.targets[0], ast.Name)
            ):
                tn = s.targets[0].id
                cv = (
                    None
                    if tn in mutated_globals or tn in name_map
                    else _eval_module_const(s.value, const_map)
                )
                if cv is not None:
                    ns.constants[tn] = cv
                    const_map[tn] = cv
                else:
                    mg = f"{prefix}__{tn}"
                    ns.symbols[tn] = mg
                    name_map[tn] = mg
                    const_map.pop(tn, None)
                    ns.constants.pop(tn, None)
                    init_asg = ast.copy_location(
                        ast.Assign(
                            targets=[
                                ast.copy_location(
                                    ast.Name(id=mg, ctx=ast.Store()), s.targets[0]
                                )
                            ],
                            value=s.value,
                        ),
                        s,
                    )
                    own_inits.append((mg, init_asg))

        def _has_only_relative_imports(stmts: Sequence[ast.stmt]) -> bool:
            imps = [
                n
                for s in stmts
                for n in ast.walk(s)
                if isinstance(n, (ast.Import, ast.ImportFrom))
            ]
            return bool(imps) and all(isinstance(n, ast.ImportFrom) and n.level > 0 for n in imps)

        def _process_stmt(stmt: ast.stmt) -> None:
            if isinstance(stmt, (ast.FunctionDef, ast.ClassDef, ast.AnnAssign, ast.Assign)):
                return
            if _is_main_guard(stmt) or _is_docstring(stmt):
                return
            if (
                compat
                and isinstance(stmt, ast.Expr)
                and isinstance(stmt.value, ast.Call)
                and isinstance(stmt.value.func, ast.Name)
                and not stmt.value.args
                and not stmt.value.keywords
                and stmt.value.func.id in ttk_patch_fns
            ):
                return
            if isinstance(stmt, ast.Try) and compat:
                has_import = any(
                    isinstance(n, (ast.Import, ast.ImportFrom))
                    for s in stmt.body
                    for n in ast.walk(s)
                )
                handler = next(
                    (h for h in stmt.handlers if _is_import_err_handler(h)),
                    None,
                )
                if has_import and handler is not None:
                    only_rel = _has_only_relative_imports(stmt.body)
                    saved_imports = len(merged_imports)
                    saved_defs = len(merged_defs)
                    saved_inits = len(merged_inits)
                    saved_own = len(own_inits)
                    saved_dep = len(dep_order)
                    saved_loaded = set(loaded)
                    saved_native = dict(native_imports)
                    saved_name = dict(name_map)
                    saved_const = dict(const_map)
                    saved_mod = dict(mod_aliases)
                    saved_sym = dict(ns.symbols)
                    saved_nsc = dict(ns.constants)
                    saved_ch = dict(ns.children)
                    saved_visiting = set(visiting)
                    try:
                        for sub in stmt.body:
                            _collect_compat_assign(sub)
                            _process_stmt(sub)
                    except _BinaryExtensionError:
                        raise
                    except (UnsupportedFeatureError, _MissingExportError) as exc:
                        if only_rel and (
                            not isinstance(exc, (_ModuleNotFoundError, _MissingExportError))
                            or exc.filename != str(resolved)
                        ):
                            raise
                        visiting.clear()
                        visiting.update(saved_visiting)
                        del merged_imports[saved_imports:]
                        del merged_defs[saved_defs:]
                        del merged_inits[saved_inits:]
                        del own_inits[saved_own:]
                        del dep_order[saved_dep:]
                        for lk in list(loaded):
                            if lk not in saved_loaded:
                                del loaded[lk]
                        native_imports.clear()
                        native_imports.update(saved_native)
                        name_map.clear()
                        name_map.update(saved_name)
                        const_map.clear()
                        const_map.update(saved_const)
                        mod_aliases.clear()
                        mod_aliases.update(saved_mod)
                        ns.symbols.clear()
                        ns.symbols.update(saved_sym)
                        ns.constants.clear()
                        ns.constants.update(saved_nsc)
                        ns.children.clear()
                        ns.children.update(saved_ch)
                        for sub in handler.body:
                            if isinstance(sub, ast.Pass):
                                continue
                            _collect_compat_assign(sub)
                            _process_stmt(sub)
                    return
                if (
                    handler is not None
                    and _is_pass_only(handler.body)
                    and not _contains_def_or_import(stmt.body)
                ):
                    return
            if isinstance(stmt, ast.ImportFrom):
                if any(a.name == "*" for a in stmt.names):
                    if (
                        not compat
                        or stmt.level != 0
                        or stmt.module is None
                        or stmt.module == _NATIVE_BRIDGE_MODULE
                        or stmt.module in _SYSTEM_MODULES
                    ):
                        raise UnsupportedFeatureError(
                            "Wildcard imports ('from ... import *') are not supported",
                            span=span_of(stmt),
                            filename=str(resolved),
                        )
                    star_found = resolve_module(
                        stmt.module,
                        resolved.parent if not pkg_parts else None,
                        stmt,
                        str(resolved),
                        strict=True,
                    )
                    assert star_found is not None
                    star_ns = load_module(stmt.module, star_found[0], star_found[1], stmt)
                    for exp_name, exp_sym in star_ns.symbols.items():
                        if not exp_name.startswith("_"):
                            name_map[exp_name] = exp_sym
                    for exp_name, exp_val in star_ns.constants.items():
                        if not exp_name.startswith("_"):
                            const_map[exp_name] = exp_val
                    return
                if stmt.level == 0 and stmt.module == _NATIVE_BRIDGE_MODULE:
                    if not in_stdlib:
                        raise UnsupportedFeatureError(
                            f"Private compiler bridge '{_NATIVE_BRIDGE_MODULE}' is only allowed "
                            "inside built-in stdlib_py modules",
                            span=span_of(stmt),
                            filename=str(resolved),
                        )
                    for alias in stmt.names:
                        if alias.name not in NATIVE_STDLIB_FUNCTIONS:
                            raise FrontendError(
                                f"Unknown native stdlib intrinsic '{alias.name}'",
                                span=span_of(stmt),
                                filename=str(resolved),
                            )
                        internal = f"__pyfasmc_native_{alias.name}"
                        native_imports[internal] = alias.name
                        name_map[alias.asname or alias.name] = internal
                    return
                if stmt.level == 0 and stmt.module in _SYSTEM_MODULES:
                    merged_imports.append(stmt)
                    return

                target_dotted: str
                if stmt.level > 0:
                    up = stmt.level - 1
                    if up >= len(pkg_parts):
                        raise FrontendError(
                            f"Relative import beyond top-level package in '{dotted}'",
                            span=span_of(stmt),
                            filename=str(resolved),
                        )
                    base_parts = pkg_parts[: len(pkg_parts) - up]
                    if stmt.module:
                        target_dotted = ".".join([*base_parts, stmt.module])
                    else:
                        # `from . import sub` resolves sibling submodules or package attributes.
                        base_dotted = ".".join(base_parts)
                        for alias in stmt.names:
                            local_name = alias.asname or alias.name
                            sub_dotted = ".".join([*base_parts, alias.name])
                            sub_found = resolve_module(
                                sub_dotted,
                                resolved.parent if is_pkg else None,
                                stmt,
                                str(resolved),
                                strict=False,
                            )
                            if sub_found is not None:
                                sub_ns = load_module(sub_dotted, sub_found[0], sub_found[1], stmt)
                                mod_aliases[local_name] = sub_ns
                                ns.children[alias.name] = sub_ns
                                continue
                            pkg_hit = _lookup_pkg_attr(base_dotted, alias.name, stmt, str(resolved))
                            if pkg_hit is not None:
                                kind, val = pkg_hit
                                if kind == "const":
                                    assert isinstance(val, ast.expr)
                                    const_map[local_name] = val
                                    if not local_name.startswith("_"):
                                        ns.constants[local_name] = val
                                    continue
                                if kind == "sym":
                                    assert isinstance(val, str)
                                    name_map[local_name] = val
                                    continue
                                if kind == "mod":
                                    assert isinstance(val, _ModuleNS)
                                    mod_aliases[local_name] = val
                                    continue
                            resolve_module(
                                sub_dotted,
                                resolved.parent if is_pkg else None,
                                stmt,
                                str(resolved),
                                strict=True,
                            )
                        return
                else:
                    assert stmt.module is not None
                    target_dotted = stmt.module

                sub_found = resolve_module(
                    target_dotted,
                    resolved.parent if not pkg_parts else None,
                    stmt,
                    str(resolved),
                    strict=True,
                )
                assert sub_found is not None
                sub_ns = load_module(target_dotted, sub_found[0], sub_found[1], stmt)
                for alias in stmt.names:
                    local_name = alias.asname or alias.name
                    if alias.name in sub_ns.symbols:
                        name_map[local_name] = sub_ns.symbols[alias.name]
                        if (
                            stmt.level > 0
                            or (in_stdlib and stmt.module in ("_qt6_core", "_tk_event"))
                            or (
                                in_stdlib
                                and dotted in ("tkinter", "tkinter.ttk")
                                and stmt.module == "customtkinter"
                            )
                            or (
                                in_stdlib
                                and dotted == "ttkbootstrap"
                                and stmt.module in ("tkinter", "tkinter.ttk")
                            )
                        ) and not local_name.startswith("_"):
                            ns.symbols[local_name] = sub_ns.symbols[alias.name]
                    elif alias.name in sub_ns.constants:
                        const_map[local_name] = sub_ns.constants[alias.name]
                        if (
                            stmt.level > 0
                            or (in_stdlib and stmt.module in ("_qt6_core", "_tk_event"))
                        ) and not local_name.startswith("_"):
                            ns.constants[local_name] = sub_ns.constants[alias.name]
                    elif alias.name in sub_ns.children:
                        mod_aliases[local_name] = sub_ns.children[alias.name]
                    else:
                        child_dotted = f"{target_dotted}.{alias.name}"
                        child_found = resolve_module(
                            child_dotted, None, stmt, str(resolved), strict=False
                        )
                        if child_found is not None:
                            child_ns = load_module(
                                child_dotted, child_found[0], child_found[1], stmt
                            )
                            sub_ns.children[alias.name] = child_ns
                            mod_aliases[local_name] = child_ns
                        else:
                            raise _MissingExportError(
                                f"Module '{target_dotted}' does not export '{alias.name}'",
                                span=span_of(stmt),
                                filename=str(resolved),
                            )
            elif isinstance(stmt, ast.Import):
                for alias in stmt.names:
                    sub_found = resolve_module(
                        alias.name,
                        resolved.parent if not pkg_parts else None,
                        stmt,
                        str(resolved),
                        strict=True,
                    )
                    assert sub_found is not None
                    sub_ns = load_module(alias.name, sub_found[0], sub_found[1], stmt)
                    _attach_dotted_namespace(mod_aliases, alias.name, sub_ns, alias.asname)
            else:
                raise UnsupportedFeatureError(
                    f"Imported module '{dotted}' may only contain definitions, constants, "
                    f"and imports (got {type(stmt).__name__})",
                    span=span_of(stmt),
                    filename=str(resolved),
                )

        # Second pass: resolve nested imports (including relative imports & native stdlib bridge).
        ttk_patch_fns: set[str] = set()
        if compat:
            for d in own_defs:
                if isinstance(d, ast.FunctionDef) and _is_compat_ttk_style_patch_fn(d):
                    ttk_patch_fns.add(d.name)
            ttk_guard_fns = {
                d.name
                for d in own_defs
                if isinstance(d, ast.FunctionDef)
                and d.name not in ttk_patch_fns
                and _is_compat_ttk_theme_guard_fn(d, ttk_patch_fns)
            }
            for d in own_defs:
                if isinstance(d, ast.FunctionDef) and (
                    d.name in ttk_patch_fns or d.name in ttk_guard_fns
                ):
                    d.body = [ast.copy_location(ast.Pass(), d)]
        for top_stmt in tree.body:
            _process_stmt(top_stmt)

        loaded[resolved] = ns
        visiting.discard(resolved)
        caller_dir = resolved.parent if not pkg_parts else None
        process_func_local_imports(own_defs, caller_dir, str(resolved), pkg_parts)
        renamer = _ScopeRenamer(
            name_map,
            const_map,
            mod_aliases,
            str(resolved),
            file_path=str(resolved),
            compat=compat,
        )
        for init_name, init_node in own_inits:
            merged_inits.append((init_name, cast(ast.stmt, renamer.visit(init_node))))
        for def_node in own_defs:
            assert isinstance(def_node, (ast.FunctionDef, ast.ClassDef))
            def_node.name = ns.symbols[def_node.name]
            merged_defs.append(cast(ast.stmt, renamer.visit(def_node)))

        dep_order.append(resolved)
        return ns

    def _can_compat_star_import(stmt: ast.ImportFrom) -> bool:
        return (
            compat
            and stmt.level == 0
            and stmt.module is not None
            and stmt.module != _NATIVE_BRIDGE_MODULE
            and stmt.module not in _SYSTEM_MODULES
        )

    def _expand_star_import(
        stmt: ast.ImportFrom,
        caller_dir: Path | None,
        caller_file: str,
        target_names: dict[str, str],
        target_consts: dict[str, ast.expr],
    ) -> None:
        assert stmt.module is not None
        star_found = resolve_module(stmt.module, caller_dir, stmt, caller_file, strict=True)
        assert star_found is not None
        star_ns = load_module(stmt.module, star_found[0], star_found[1], stmt)
        for exp_name, exp_sym in star_ns.symbols.items():
            if not exp_name.startswith("_"):
                target_names[exp_name] = exp_sym
        for exp_name, exp_val in star_ns.constants.items():
            if not exp_name.startswith("_"):
                target_consts[exp_name] = exp_val

    def _probe_load_for_try(
        dotted: str,
        found: tuple[Path, bool],
        stmt: ast.stmt,
    ) -> _ModuleNS | None:
        saved_imports = len(merged_imports)
        saved_defs = len(merged_defs)
        saved_inits = len(merged_inits)
        saved_dep = len(dep_order)
        saved_loaded = set(loaded)
        saved_visiting = set(visiting)
        saved_native = dict(native_imports)
        try:
            return load_module(dotted, found[0], found[1], stmt)
        except (_BinaryExtensionError, SyntaxError):
            raise
        except (UnsupportedFeatureError, _MissingExportError):
            if not compat:
                raise
            del merged_imports[saved_imports:]
            del merged_defs[saved_defs:]
            del merged_inits[saved_inits:]
            del dep_order[saved_dep:]
            for k in list(loaded):
                if k not in saved_loaded:
                    del loaded[k]
            visiting.clear()
            visiting.update(saved_visiting)
            native_imports.clear()
            native_imports.update(saved_native)
            return None

    # Helpers for static `try/except ImportError` and function-local imports (Stage 15b).
    def check_try_imports_available(
        stmts: Sequence[ast.stmt], caller_dir: Path | None, caller_file: str
    ) -> bool:
        for st in stmts:
            if isinstance(st, ast.Import):
                for alias in st.names:
                    found = resolve_module(alias.name, caller_dir, st, caller_file, strict=False)
                    if found is None:
                        return False
                    if compat and _probe_load_for_try(alias.name, found, st) is None:
                        return False
            elif isinstance(st, ast.ImportFrom):
                if any(a.name == "*" for a in st.names):
                    if not _can_compat_star_import(st):
                        raise UnsupportedFeatureError(
                            "Wildcard imports ('from ... import *') are not supported",
                            span=span_of(st),
                            filename=caller_file,
                        )
                    assert st.module is not None
                    star_found = resolve_module(
                        st.module, caller_dir, st, caller_file, strict=False
                    )
                    if star_found is None:
                        return False
                    if _probe_load_for_try(st.module, star_found, st) is None:
                        return False
                    continue
                if st.level == 0 and st.module in _SYSTEM_MODULES:
                    continue
                if st.level == 0 and st.module == _NATIVE_BRIDGE_MODULE:
                    raise UnsupportedFeatureError(
                        f"Private compiler bridge '{_NATIVE_BRIDGE_MODULE}' is only allowed "
                        "inside built-in stdlib_py modules",
                        span=span_of(st),
                        filename=caller_file,
                    )
                if st.level == 0 and st.module:
                    found = resolve_module(st.module, caller_dir, st, caller_file, strict=False)
                    if found is None:
                        return False
                    sub_ns = _probe_load_for_try(st.module, found, st)
                    if sub_ns is None:
                        return False
                    for alias in st.names:
                        if (
                            alias.name in sub_ns.symbols
                            or alias.name in sub_ns.constants
                            or alias.name in sub_ns.children
                        ):
                            continue
                        child_found = resolve_module(
                            f"{st.module}.{alias.name}",
                            caller_dir,
                            st,
                            caller_file,
                            strict=False,
                        )
                        if child_found is None:
                            return False
                        if (
                            compat
                            and _probe_load_for_try(f"{st.module}.{alias.name}", child_found, st)
                            is None
                        ):
                            return False
            elif (
                isinstance(st, ast.Try)
                and _find_import_error_handler(st.handlers, allow_exception=compat) is not None
                and _stmts_have_direct_import(st.body, allow_exception=compat)
            ):
                continue
        return True

    # Track optional-import flags proved False when `try: import ...; FLAG = True` fails.
    false_import_flags: set[str] = set()
    true_import_flags: set[str] = set()
    failed_optional_imports: set[str] = set()
    pruned_fn_refs: set[str] = set()
    pruned_method_refs: set[str] = set()

    def _record_pruned_refs(nodes: Sequence[ast.stmt]) -> None:
        for b in nodes:
            for nd in ast.walk(b):
                if isinstance(nd, ast.Name) and isinstance(nd.ctx, ast.Load):
                    pruned_fn_refs.add(nd.id)
                elif isinstance(nd, ast.Attribute):
                    pruned_method_refs.add(nd.attr)

    def _collect_bool_flag_assigns(body: Sequence[ast.stmt], val: bool) -> set[str]:
        found: set[str] = set()
        for b in body:
            if (
                isinstance(b, ast.Assign)
                and len(b.targets) == 1
                and isinstance(b.targets[0], ast.Name)
                and isinstance(b.value, ast.Constant)
                and b.value.value is val
            ):
                found.add(b.targets[0].id)
        return found

    def _prune_flag_stmts(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out_p: list[ast.stmt] = []
        for s in stmts:
            if isinstance(s, ast.If):
                if isinstance(s.test, ast.Name):
                    if s.test.id in false_import_flags:
                        _record_pruned_refs(s.body)
                        out_p.extend(_prune_flag_stmts(s.orelse))
                        continue
                    if s.test.id in true_import_flags:
                        _record_pruned_refs(s.orelse)
                        out_p.extend(_prune_flag_stmts(s.body))
                        if any(isinstance(b, (ast.Return, ast.Raise)) for b in s.body) and s.body:
                            last = s.body[-1]
                            if isinstance(last, (ast.Return, ast.Raise)):
                                break
                        continue
                elif (
                    isinstance(s.test, ast.BoolOp)
                    and isinstance(s.test.op, ast.Or)
                    and any(
                        isinstance(v, ast.UnaryOp)
                        and isinstance(v.op, ast.Not)
                        and isinstance(v.operand, ast.Name)
                        and v.operand.id in false_import_flags
                        for v in s.test.values
                    )
                ):
                    pruned_b = _prune_flag_stmts(s.body)
                    out_p.extend(pruned_b)
                    if pruned_b and isinstance(pruned_b[-1], (ast.Return, ast.Raise)):
                        break
                    continue
                elif (
                    isinstance(s.test, ast.BoolOp)
                    and isinstance(s.test.op, ast.And)
                    and any(
                        isinstance(v, ast.Name) and v.id in false_import_flags
                        for v in s.test.values
                    )
                ):
                    out_p.extend(_prune_flag_stmts(s.orelse))
                    continue
                elif (
                    isinstance(s.test, ast.UnaryOp)
                    and isinstance(s.test.op, ast.Not)
                    and isinstance(s.test.operand, ast.Name)
                ):
                    nm = s.test.operand.id
                    if nm in false_import_flags:
                        pruned_b = _prune_flag_stmts(s.body)
                        out_p.extend(pruned_b)
                        if pruned_b and isinstance(pruned_b[-1], (ast.Return, ast.Raise)):
                            _record_pruned_refs(stmts[stmts.index(s) + 1 :])
                            break
                        continue
                    if nm in true_import_flags:
                        out_p.extend(_prune_flag_stmts(s.orelse))
                        continue
                s.body = _prune_flag_stmts(s.body)
                s.orelse = _prune_flag_stmts(s.orelse)
                out_p.append(s)
            elif isinstance(s, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                s.body = _prune_flag_stmts(s.body)
                if (
                    isinstance(s, ast.FunctionDef)
                    and failed_optional_imports
                    and s.name not in ("main", "__init__")
                ):
                    bound_in_fn = {
                        a.arg for a in (*s.args.posonlyargs, *s.args.args, *s.args.kwonlyargs)
                    }
                    if any(
                        isinstance(nd, ast.Name)
                        and isinstance(nd.ctx, ast.Load)
                        and nd.id in failed_optional_imports
                        and nd.id not in bound_in_fn
                        for b in s.body
                        for nd in ast.walk(b)
                    ):
                        _record_pruned_refs(s.body)
                        s.body = [
                            ast.copy_location(
                                ast.Raise(
                                    exc=ast.Call(
                                        func=ast.Name(id="RuntimeError", ctx=ast.Load()),
                                        args=[
                                            ast.Constant(
                                                "Optional dependency is not available"
                                            )
                                        ],
                                        keywords=[],
                                    ),
                                    cause=None,
                                ),
                                s,
                            )
                        ]
                out_p.append(s)
            elif isinstance(s, ast.Try):
                s.body = _prune_flag_stmts(s.body)
                s.orelse = _prune_flag_stmts(s.orelse)
                s.finalbody = _prune_flag_stmts(s.finalbody)
                for h in s.handlers:
                    h.body = _prune_flag_stmts(h.body)
                out_p.append(s)
            elif isinstance(s, (ast.For, ast.While, ast.With)):
                s.body = _prune_flag_stmts(s.body)
                if isinstance(s, (ast.For, ast.While)):
                    s.orelse = _prune_flag_stmts(s.orelse)
                out_p.append(s)
            else:
                out_p.append(s)
        return out_p

    def expand_import_guards(
        stmts: list[ast.stmt], caller_dir: Path | None, caller_file: str
    ) -> tuple[list[ast.stmt], bool]:
        out: list[ast.stmt] = []
        changed = False
        for st in stmts:
            if isinstance(st, ast.Try) and _stmts_have_direct_import(
                st.body, allow_exception=compat
            ):
                handler = _find_import_error_handler(st.handlers, allow_exception=compat)
                if handler is not None:
                    # Only treat `except Exception:` as an import guard when an import fails.
                    is_broad = not _exc_matches_import_error(handler.type, allow_exception=False)
                    avail = check_try_imports_available(st.body, caller_dir, caller_file)
                    if is_broad and avail:
                        out.append(st)
                        continue
                    changed = True
                    if avail:
                        if compat:
                            t_flags = _collect_bool_flag_assigns(st.body, True)
                            f_flags = _collect_bool_flag_assigns(handler.body, False)
                            true_import_flags.update(t_flags & f_flags)
                        chosen = [*st.body, *st.orelse, *st.finalbody]
                    else:
                        if compat:
                            t_flags = _collect_bool_flag_assigns(st.body, True)
                            f_flags = _collect_bool_flag_assigns(handler.body, False)
                            false_import_flags.update(t_flags & f_flags)
                            for imp_st in st.body:
                                if isinstance(imp_st, ast.Import):
                                    for a in imp_st.names:
                                        failed_optional_imports.add(
                                            a.asname or a.name.split(".")[0]
                                        )
                                elif isinstance(imp_st, ast.ImportFrom):
                                    for a in imp_st.names:
                                        if a.name != "*":
                                            failed_optional_imports.add(a.asname or a.name)
                        chosen = [*handler.body, *st.finalbody]
                        if handler.name is not None:
                            chosen = [
                                ast.copy_location(
                                    ast.Assign(
                                        targets=[
                                            ast.copy_location(
                                                ast.Name(id=handler.name, ctx=ast.Store()),
                                                handler,
                                            )
                                        ],
                                        value=ast.copy_location(
                                            ast.Constant("ModuleNotFoundError"), handler
                                        ),
                                    ),
                                    handler,
                                ),
                                *chosen,
                            ]
                    sub_out, _ = expand_import_guards(chosen, caller_dir, caller_file)
                    out.extend(sub_out)
                    continue
            out.append(st)
        return out, changed

    def bind_local_import(
        stmt: ast.Import | ast.ImportFrom,
        caller_dir: Path | None,
        caller_file: str,
        name_map: dict[str, str],
        const_map: dict[str, ast.expr],
        mod_aliases: dict[str, _ModuleNS],
        pkg_parts: list[str] | None = None,
    ) -> None:
        if isinstance(stmt, ast.ImportFrom):
            if any(a.name == "*" for a in stmt.names):
                if not _can_compat_star_import(stmt):
                    raise UnsupportedFeatureError(
                        "Wildcard imports ('from ... import *') are not supported",
                        span=span_of(stmt),
                        filename=caller_file,
                    )
                _expand_star_import(stmt, caller_dir, caller_file, name_map, const_map)
                return
            if stmt.module in _SYSTEM_MODULES and stmt.level == 0:
                return
            if stmt.level == 0 and stmt.module == _NATIVE_BRIDGE_MODULE:
                raise UnsupportedFeatureError(
                    f"Private compiler bridge '{_NATIVE_BRIDGE_MODULE}' is only allowed "
                    "inside built-in stdlib_py modules",
                    span=span_of(stmt),
                    filename=caller_file,
                )
            if stmt.level > 0:
                parts = pkg_parts or []
                up = stmt.level - 1
                if up >= len(parts):
                    raise UnsupportedFeatureError(
                        "Relative imports inside functions require an enclosing package",
                        span=span_of(stmt),
                        filename=caller_file,
                    )
                base_parts = parts[: len(parts) - up]
                if not stmt.module:
                    base_dotted = ".".join(base_parts)
                    for alias in stmt.names:
                        local_name = alias.asname or alias.name
                        sub_dotted = ".".join([*base_parts, alias.name])
                        sub_found = resolve_module(
                            sub_dotted, caller_dir, stmt, caller_file, strict=False
                        )
                        if sub_found is not None:
                            sub_ns = load_module(sub_dotted, sub_found[0], sub_found[1], stmt)
                            mod_aliases[local_name] = sub_ns
                            continue
                        pkg_hit = _lookup_pkg_attr(base_dotted, alias.name, stmt, caller_file)
                        if pkg_hit is not None:
                            kind, val = pkg_hit
                            if kind == "const":
                                assert isinstance(val, ast.expr)
                                const_map[local_name] = val
                                continue
                            if kind == "sym":
                                assert isinstance(val, str)
                                name_map[local_name] = val
                                continue
                            if kind == "mod":
                                assert isinstance(val, _ModuleNS)
                                mod_aliases[local_name] = val
                                continue
                        resolve_module(sub_dotted, caller_dir, stmt, caller_file, strict=True)
                    return
                target_dotted = ".".join([*base_parts, stmt.module])
            else:
                assert stmt.module is not None
                target_dotted = stmt.module
            found = resolve_module(target_dotted, caller_dir, stmt, caller_file, strict=True)
            assert found is not None
            sub_ns = load_module(target_dotted, found[0], found[1], stmt)
            for alias in stmt.names:
                local_name = alias.asname or alias.name
                if alias.name in sub_ns.symbols:
                    name_map[local_name] = sub_ns.symbols[alias.name]
                elif alias.name in sub_ns.constants:
                    const_map[local_name] = sub_ns.constants[alias.name]
                elif alias.name in sub_ns.children:
                    mod_aliases[local_name] = sub_ns.children[alias.name]
                else:
                    child_dotted = f"{target_dotted}.{alias.name}"
                    child_found = resolve_module(
                        child_dotted, caller_dir, stmt, caller_file, strict=False
                    )
                    if child_found is not None:
                        child_ns = load_module(child_dotted, child_found[0], child_found[1], stmt)
                        sub_ns.children[alias.name] = child_ns
                        mod_aliases[local_name] = child_ns
                    else:
                        raise _MissingExportError(
                            f"Module '{target_dotted}' does not export '{alias.name}'",
                            span=span_of(stmt),
                            filename=caller_file,
                        )
            return

        for alias in stmt.names:
            found = resolve_module(alias.name, caller_dir, stmt, caller_file, strict=True)
            assert found is not None
            sub_ns = load_module(alias.name, found[0], found[1], stmt)
            _attach_dotted_namespace(mod_aliases, alias.name, sub_ns, alias.asname)

    def resolve_func_stmts(
        stmts: list[ast.stmt],
        caller_dir: Path | None,
        caller_file: str,
        name_map: dict[str, str],
        const_map: dict[str, ast.expr],
        mod_aliases: dict[str, _ModuleNS],
        pkg_parts: list[str] | None = None,
    ) -> tuple[list[ast.stmt], bool]:
        expanded, changed = expand_import_guards(stmts, caller_dir, caller_file)
        out: list[ast.stmt] = []
        for st in expanded:
            if isinstance(st, (ast.Import, ast.ImportFrom)):
                if compat and _is_compat_deferred_import(st):
                    out.append(st)
                    continue
                changed = True
                bind_local_import(
                    st, caller_dir, caller_file, name_map, const_map, mod_aliases, pkg_parts
                )
                continue
            if isinstance(st, (ast.If, ast.While, ast.For)):
                st.body, c_body = resolve_func_stmts(
                    st.body, caller_dir, caller_file, name_map, const_map, mod_aliases, pkg_parts
                )
                changed = changed or c_body
                if st.orelse:
                    st.orelse, c_else = resolve_func_stmts(
                        st.orelse,
                        caller_dir,
                        caller_file,
                        name_map,
                        const_map,
                        mod_aliases,
                        pkg_parts,
                    )
                    changed = changed or c_else
            elif isinstance(st, ast.With):
                st.body, c_body = resolve_func_stmts(
                    st.body, caller_dir, caller_file, name_map, const_map, mod_aliases, pkg_parts
                )
                changed = changed or c_body
            elif isinstance(st, ast.FunctionDef):
                c_nested = process_func_local_imports([st], caller_dir, caller_file, pkg_parts)
                changed = changed or c_nested
            elif isinstance(st, ast.Try):
                st.body, c_body = resolve_func_stmts(
                    st.body, caller_dir, caller_file, name_map, const_map, mod_aliases, pkg_parts
                )
                changed = changed or c_body
                for h in st.handlers:
                    h.body, c_h = resolve_func_stmts(
                        h.body,
                        caller_dir,
                        caller_file,
                        name_map,
                        const_map,
                        mod_aliases,
                        pkg_parts,
                    )
                    changed = changed or c_h
                if st.orelse:
                    st.orelse, c_else = resolve_func_stmts(
                        st.orelse,
                        caller_dir,
                        caller_file,
                        name_map,
                        const_map,
                        mod_aliases,
                        pkg_parts,
                    )
                    changed = changed or c_else
                if st.finalbody:
                    st.finalbody, c_fin = resolve_func_stmts(
                        st.finalbody,
                        caller_dir,
                        caller_file,
                        name_map,
                        const_map,
                        mod_aliases,
                        pkg_parts,
                    )
                    changed = changed or c_fin
            out.append(st)
        if not out:
            return [ast.Pass(lineno=1, col_offset=0)], changed
        return out, changed

    def process_func_local_imports(
        stmts: list[ast.stmt],
        caller_dir: Path | None,
        caller_file: str,
        pkg_parts: list[str] | None = None,
    ) -> bool:
        changed = False
        for st in stmts:
            if isinstance(st, ast.FunctionDef):
                fn_names: dict[str, str] = {}
                fn_consts: dict[str, ast.expr] = {}
                fn_mods: dict[str, _ModuleNS] = {}
                st.body, fn_changed = resolve_func_stmts(
                    st.body, caller_dir, caller_file, fn_names, fn_consts, fn_mods, pkg_parts
                )
                changed = changed or fn_changed
                if fn_names or fn_consts or fn_mods:
                    fn_renamer = _ScopeRenamer(
                        fn_names, fn_consts, fn_mods, caller_file, compat=compat
                    )
                    st.body = [cast(ast.stmt, fn_renamer.visit(b)) for b in st.body]
            elif isinstance(st, ast.ClassDef):
                cls_changed = process_func_local_imports(
                    st.body, caller_dir, caller_file, pkg_parts
                )
                changed = changed or cls_changed
            elif compat and isinstance(st, ast.If) and _is_main_guard(st):
                mg_names: dict[str, str] = {}
                mg_consts: dict[str, ast.expr] = {}
                mg_mods: dict[str, _ModuleNS] = {}
                st.body, mg_changed = resolve_func_stmts(
                    st.body, caller_dir, caller_file, mg_names, mg_consts, mg_mods, pkg_parts
                )
                changed = changed or mg_changed
                if mg_names or mg_consts or mg_mods:
                    mg_renamer = _ScopeRenamer(
                        mg_names, mg_consts, mg_mods, caller_file, compat=compat
                    )
                    st.body = [cast(ast.stmt, mg_renamer.visit(b)) for b in st.body]
        return changed

    # Process root module imports (expanding top-level `try/except ImportError` guards first).
    root_name_map: dict[str, str] = {}
    root_const_map: dict[str, ast.expr] = {}
    root_mod_aliases: dict[str, _ModuleNS] = {}
    kept_root_body: list[ast.stmt] = []
    root_body_expanded, did_expand = expand_import_guards(root_tree.body, base_dir, filename)
    if compat and (false_import_flags or true_import_flags):
        root_body_expanded = _prune_flag_stmts(root_body_expanded)
        if failed_optional_imports:
            def _ann_refs_failed_opt(ann: ast.expr) -> bool:
                if isinstance(ann, ast.Constant) and isinstance(ann.value, str):
                    return ann.value.split(".", 1)[0].strip() in failed_optional_imports
                if (
                    isinstance(ann, ast.Attribute)
                    and isinstance(ann.value, ast.Name)
                    and ann.value.id in failed_optional_imports
                ):
                    return True
                if isinstance(ann, ast.Subscript):
                    if isinstance(ann.slice, ast.Tuple):
                        return any(_ann_refs_failed_opt(e) for e in ann.slice.elts)
                    return _ann_refs_failed_opt(ann.slice)
                if isinstance(ann, ast.BinOp) and isinstance(ann.op, ast.BitOr):
                    return _ann_refs_failed_opt(ann.left) or _ann_refs_failed_opt(ann.right)
                return False

            def _opt_raise_stmt() -> ast.Raise:
                return ast.Raise(
                    exc=ast.Call(
                        func=ast.Name(id="RuntimeError", ctx=ast.Load()),
                        args=[ast.Constant("Optional dependency is not available")],
                        keywords=[],
                    ),
                    cause=None,
                )

            for top_s in root_body_expanded:
                if not isinstance(top_s, ast.ClassDef):
                    continue
                init_m = next(
                    (
                        m
                        for m in top_s.body
                        if isinstance(m, ast.FunctionDef) and m.name == "__init__"
                    ),
                    None,
                )
                init_uses_opt = init_m is not None and any(
                    a.annotation is not None and _ann_refs_failed_opt(a.annotation)
                    for a in init_m.args.args
                )
                for m in top_s.body:
                    if not isinstance(m, ast.FunctionDef):
                        continue
                    m_uses_opt = any(
                        a.annotation is not None and _ann_refs_failed_opt(a.annotation)
                        for a in m.args.args
                    )
                    if init_uses_opt and m.name == "__init__":
                        m.body = (
                            [
                                ast.Expr(
                                    ast.Call(
                                        ast.Attribute(
                                            ast.Call(ast.Name("super", ast.Load()), [], []),
                                            "__init__",
                                            ast.Load(),
                                        ),
                                        [],
                                        [],
                                    )
                                )
                            ]
                            if top_s.bases
                            else [ast.Pass()]
                        )
                    elif init_uses_opt or (m_uses_opt and m.name != "__init__"):
                        m.body = [_opt_raise_stmt()]

            def _scrub_opt_ann(ann: ast.expr) -> ast.expr:
                if isinstance(ann, ast.Constant) and isinstance(ann.value, str):
                    head = ann.value.split(".", 1)[0].strip()
                    if head in failed_optional_imports:
                        return ast.copy_location(ast.Name(id="Any", ctx=ast.Load()), ann)
                if (
                    isinstance(ann, ast.Attribute)
                    and isinstance(ann.value, ast.Name)
                    and ann.value.id in failed_optional_imports
                ):
                    return ast.copy_location(ast.Name(id="Any", ctx=ast.Load()), ann)
                if isinstance(ann, ast.Subscript):
                    if isinstance(ann.slice, ast.Tuple):
                        ann.slice.elts = [_scrub_opt_ann(e) for e in ann.slice.elts]
                    else:
                        ann.slice = _scrub_opt_ann(ann.slice)
                elif isinstance(ann, ast.BinOp) and isinstance(ann.op, ast.BitOr):
                    ann.left = _scrub_opt_ann(ann.left)
                    ann.right = _scrub_opt_ann(ann.right)
                return ann

            for top_s in root_body_expanded:
                for nd_a in ast.walk(top_s):
                    if isinstance(nd_a, ast.AnnAssign) or (
                        isinstance(nd_a, ast.arg) and nd_a.annotation is not None
                    ):
                        assert nd_a.annotation is not None
                        nd_a.annotation = _scrub_opt_ann(nd_a.annotation)
                    elif isinstance(nd_a, ast.FunctionDef) and nd_a.returns is not None:
                        nd_a.returns = _scrub_opt_ann(nd_a.returns)
        if pruned_fn_refs or pruned_method_refs:
            dead_classes: set[str] = set()
            dead_funcs: set[str] = set()
            changed_dc = True
            while changed_dc:
                changed_dc = False
                live_refs: set[str] = set()
                live_attrs: set[str] = set()
                for st in root_body_expanded:
                    if isinstance(st, ast.ClassDef) and st.name in dead_classes:
                        continue
                    if isinstance(st, ast.FunctionDef) and st.name in dead_funcs:
                        continue
                    for nd in ast.walk(st):
                        if (
                            isinstance(nd, ast.Name)
                            and isinstance(nd.ctx, ast.Load)
                            and not (isinstance(st, ast.ClassDef) and nd.id == st.name)
                            and not (isinstance(st, ast.FunctionDef) and nd.id == st.name)
                        ):
                            live_refs.add(nd.id)
                        elif isinstance(nd, ast.Attribute):
                            live_attrs.add(nd.attr)
                for st in root_body_expanded:
                    if (
                        isinstance(st, ast.ClassDef)
                        and st.name in pruned_fn_refs
                        and st.name not in dead_classes
                        and st.name not in live_refs
                    ):
                        dead_classes.add(st.name)
                        changed_dc = True
                    elif (
                        isinstance(st, ast.FunctionDef)
                        and st.name in pruned_fn_refs
                        and st.name != "main"
                        and st.name not in dead_funcs
                        and st.name not in live_refs
                    ):
                        dead_funcs.add(st.name)
                        changed_dc = True
                    elif isinstance(st, ast.ClassDef) and st.name not in dead_classes:
                        kept_b: list[ast.stmt] = []
                        for m in st.body:
                            if (
                                isinstance(m, ast.FunctionDef)
                                and not m.name.startswith("__")
                                and m.name in pruned_method_refs
                                and m.name not in live_attrs
                            ):
                                changed_dc = True
                                continue
                            kept_b.append(m)
                        st.body = kept_b
            if dead_classes or dead_funcs:
                root_body_expanded = [
                    st
                    for st in root_body_expanded
                    if not (isinstance(st, ast.ClassDef) and st.name in dead_classes)
                    and not (isinstance(st, ast.FunctionDef) and st.name in dead_funcs)
                ]
        did_expand = True

    for stmt in root_body_expanded:
        if isinstance(stmt, ast.ImportFrom) and stmt.level == 0 and stmt.module:
            if stmt.module in _SYSTEM_MODULES:
                kept_root_body.append(stmt)
                continue
            if any(a.name == "*" for a in stmt.names):
                if not _can_compat_star_import(stmt):
                    raise UnsupportedFeatureError(
                        "Wildcard imports ('from ... import *') are not supported",
                        span=span_of(stmt),
                        filename=filename,
                    )
                _expand_star_import(stmt, base_dir, filename, root_name_map, root_const_map)
                continue
            sub_found = resolve_module(stmt.module, base_dir, stmt, filename, strict=False)
            if sub_found is None:
                kept_root_body.append(stmt)
                continue
            sub_ns = load_module(stmt.module, sub_found[0], sub_found[1], stmt)
            for alias in stmt.names:
                local_name = alias.asname or alias.name
                if alias.name in sub_ns.symbols:
                    root_name_map[local_name] = sub_ns.symbols[alias.name]
                elif alias.name in sub_ns.constants:
                    root_const_map[local_name] = sub_ns.constants[alias.name]
                elif alias.name in sub_ns.children:
                    root_mod_aliases[local_name] = sub_ns.children[alias.name]
                else:
                    child_dotted = f"{stmt.module}.{alias.name}"
                    child_found = resolve_module(
                        child_dotted, base_dir, stmt, filename, strict=False
                    )
                    if child_found is not None:
                        child_ns = load_module(child_dotted, child_found[0], child_found[1], stmt)
                        sub_ns.children[alias.name] = child_ns
                        root_mod_aliases[local_name] = child_ns
                    else:
                        raise _MissingExportError(
                            f"Module '{stmt.module}' does not export '{alias.name}'",
                            span=span_of(stmt),
                            filename=filename,
                        )
        elif isinstance(stmt, ast.Import):
            all_resolved = True
            pending: list[tuple[str, str | None, Path, bool]] = []
            for alias in stmt.names:
                sub_found = resolve_module(alias.name, base_dir, stmt, filename, strict=False)
                if sub_found is None:
                    all_resolved = False
                    break
                pending.append((alias.name, alias.asname, sub_found[0], sub_found[1]))
            if not all_resolved:
                kept_root_body.append(stmt)
                continue
            for m_name, m_alias, m_path, m_is_pkg in pending:
                sub_ns = load_module(m_name, m_path, m_is_pkg, stmt)
                _attach_dotted_namespace(root_mod_aliases, m_name, sub_ns, m_alias)
        else:
            kept_root_body.append(stmt)

    future_stmts: list[ast.stmt] = []
    other_imports: list[ast.stmt] = []
    for imp in [*merged_imports, *kept_root_body]:
        if isinstance(imp, ast.ImportFrom) and imp.module == "__future__":
            future_stmts.append(imp)
        elif isinstance(imp, ast.ImportFrom) and imp.module in _SYSTEM_MODULES:
            other_imports.append(imp)
    root_rest = [
        s
        for s in kept_root_body
        if not (isinstance(s, ast.ImportFrom) and s.module in _SYSTEM_MODULES)
    ]
    # Process function-local imports before root renaming so locals properly shadow module imports.
    local_changed = process_func_local_imports(root_rest, base_dir, filename)
    if (
        not merged_defs
        and not root_name_map
        and not root_const_map
        and not root_mod_aliases
        and not did_expand
        and not local_changed
    ):
        return MergedImportsResult(
            tree=root_tree,
            dependencies=tuple(dep_order),
            native_imports=native_imports,
        )

    renamer = _ScopeRenamer(
        root_name_map, root_const_map, root_mod_aliases, filename, compat=compat
    )
    rewritten_root = [cast(ast.stmt, renamer.visit(s)) for s in root_rest]
    shaken_defs, shaken_inits = _tree_shake_defs(
        merged_defs, merged_inits, rewritten_root, compat=compat
    )

    # Prune native_imports not referenced by any surviving definition or module initializer.
    surviving_native = _collect_referenced_defs(
        [*shaken_defs, *shaken_inits], set(native_imports)
    )
    pruned_native = {k: v for k, v in native_imports.items() if k in surviving_native}

    return MergedImportsResult(
        tree=ast.Module(
            body=[*future_stmts, *other_imports, *shaken_defs, *shaken_inits, *rewritten_root],
            type_ignores=[],
        ),
        dependencies=tuple(dep_order),
        native_imports=pruned_native,
    )
