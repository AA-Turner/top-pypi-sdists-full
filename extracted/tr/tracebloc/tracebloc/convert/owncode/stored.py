"""Constructor parameters a model stores on ``self`` unchanged, so a layer
sized by ``self.<attr>`` after the store is sized by the parameter."""

from __future__ import annotations

import ast
from collections.abc import Iterable, Mapping

from tracebloc.convert.owncode.source_tree import dotted

#: Calls that write or read an attribute by name, which the code cannot follow.
_BY_NAME = {
    "setattr",
    "delattr",
    "vars",
    "register_buffer",
    "register_parameter",
    "add_module",
    "register_module",
}

#: Attributes through which an object's attributes change out of sight.
HIDDEN_WRITES = {"__dict__", "__setattr__", "__delattr__", "__getattribute__", "__getattr__"}

#: Methods that, defined on a class, change or answer every attribute access.
ACCESS_HOOKS = {
    "__setattr__",
    "__delattr__",
    "__set__",
    "__set_name__",
    "__getattr__",
    "__getattribute__",
}


class ClassMembers(dict[str, ast.FunctionDef]):
    """A class's methods by name, and what its body binds besides them.

    ``attributes`` are the names a class body assigns; ``opaque`` says one of
    those assignments is a value the code cannot read (a call, a descriptor,
    a lambda), so an attribute or a helper it names cannot be followed.
    """

    def __init__(self) -> None:
        super().__init__()
        self.attributes: set[str] = set()
        self.opaque = False


def targets_of(node: ast.Assign | ast.AnnAssign) -> list[ast.expr]:
    """The expressions a plain or annotated assignment stores to."""
    return node.targets if isinstance(node, ast.Assign) else [node.target]


def has_hook(methods: Mapping[str, ast.FunctionDef]) -> bool:
    """Whether the class defines an access hook, its own or a base's."""
    return any(k.split("@")[0] in ACCESS_HOOKS for k in methods)


def decorated(body: ast.FunctionDef) -> bool:
    """Whether ``body`` has a decorator other than ``staticmethod`` or
    ``classmethod``: any other can make the method a data descriptor, which changes
    a value on store or load."""
    return any(
        (dotted(d) or [""])[-1] not in ("staticmethod", "classmethod")
        for d in body.decorator_list
    )


def _touches_arguments(bodies: Iterable[ast.FunctionDef]) -> bool:
    """Whether any of ``bodies`` uses a parameter other than its receiver: a
    callback gets the module (``self`` itself, for ``apply``) as that argument, so
    ``module.num_tags = 3`` or ``module.hidden`` reaches ``self`` under another name."""
    for body in bodies:
        args = body.args
        positional = args.posonlyargs + args.args
        params = {a.arg for a in [*positional[1:], *args.kwonlyargs]}
        params |= {a.arg for a in (args.vararg, args.kwarg) if a is not None}
        if any(isinstance(n, ast.Name) and n.id in params for n in ast.walk(body)):
            return True
    return False


def _runs_outside(
    call: ast.Call,
    trusted: frozenset[str],
    bodies: Mapping[str, list[ast.FunctionDef]] | None = None,
) -> bool:
    """Whether ``call`` hands a callback that is not a method of the class to the
    module (``self.apply(fn)``, a hook registration): it runs on the model and
    can store any attribute. ``trusted`` names the class's methods; a
    ``self.<name>`` outside it may be an instance field holding any function. A
    method of the class counts only while it leaves the module argument alone
    (``bodies`` maps each method name to its definitions)."""
    name = (dotted(call.func) or [""])[-1]
    if name != "apply" and not (name.startswith("register_") and "hook" in name):
        return False
    return any(
        not (
            isinstance(arg, ast.Attribute)
            and isinstance(arg.value, ast.Name)
            and arg.value.id == "self"
            and arg.attr in trusted
            and not _touches_arguments((bodies or {}).get(arg.attr, []))
        )
        for arg in [*call.args, *(k.value for k in call.keywords)]
    )


def _writes_indirectly(
    bodies: Iterable[ast.FunctionDef], methods: Iterable[str] = ()
) -> bool:
    """Whether any of ``bodies`` can change an attribute of ``self`` out of
    sight: ``setattr``/``delattr``/``vars``, ``__dict__``/``__setattr__``, a
    property setter, ``del``, ``self`` rebound, or ``self`` used other than as an
    attribute's owner. ``methods`` are the class's method names (``name@base``
    keys included); a callback ``self.<name>`` counts as the class's own only for
    one of them that no body also stores as an instance field."""
    bodies = list(bodies)
    fields = {
        n.attr
        for body in bodies
        for n in ast.walk(body)
        if isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Store)
    }
    trusted = frozenset({m.split("@")[0] for m in methods} - fields)
    by_name: dict[str, list[ast.FunctionDef]] = {}
    for body in bodies:
        by_name.setdefault(body.name, []).append(body)
    for body in bodies:
        receiver = body.args.posonlyargs + body.args.args
        if decorated(body) or "self" in _bound_names(body):
            return True
        if receiver and receiver[0].arg != "self":
            return True  # another receiver name stores or reads where nothing looks
        for node in ast.walk(body):
            if isinstance(node, ast.Call) and (dotted(node.func) or [""])[-1] in _BY_NAME:
                return True
            if isinstance(node, ast.Call) and _runs_outside(node, trusted, by_name):
                return True
            if isinstance(node, ast.Attribute) and node.attr in HIDDEN_WRITES:
                return True
            if isinstance(node, ast.Delete):
                return True
        attributed = {
            id(n.value) for n in ast.walk(body) if isinstance(n, ast.Attribute)
        }
        for node in ast.walk(body):
            if (
                isinstance(node, ast.Name)
                and node.id == "self"
                and isinstance(node.ctx, ast.Load)
                and id(node) not in attributed
            ):
                return True  # ``self`` passed, aliased, packed or unpacked: it escapes
    return False


def _bound_names(init: ast.FunctionDef) -> set[str]:
    """Every name ``__init__`` binds, by any statement or pattern."""
    found: set[str] = set()
    for node in ast.walk(init):
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            found.add(node.id)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            found.add(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            found.update(a.asname or a.name.split(".")[0] for a in node.names)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node is not init:
                found.add(node.name)
        elif isinstance(node, (ast.MatchAs, ast.MatchStar)) and node.name:
            found.add(node.name)
        elif isinstance(node, ast.MatchMapping) and node.rest:
            found.add(node.rest)
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            found.update(node.names)
    return found


def stored_parameters(
    init: ast.FunctionDef, names: set[str], methods: Mapping[str, ast.FunctionDef]
) -> dict[str, tuple[str, tuple[int, int]]]:
    """``self.<attr>`` to the constructor parameter a top-level statement of
    ``__init__`` stores there unchanged (``self.num_tags = num_tags``), and where
    it does: only a layer built after that reads the parameter. It holds when the
    store is the class's only store of ``self.<attr>``, nothing writes ``self``'s
    attributes out of sight, and ``__init__`` never rebinds the parameter."""
    bodies = list({id(b): b for b in [init, *methods.values()]}.values())
    attributes: set[str] = getattr(methods, "attributes", set())
    if (
        getattr(methods, "opaque", False)
        or has_hook(methods)
        or attributes & ACCESS_HOOKS
        or _writes_indirectly(bodies, methods)
    ):
        return {}
    stores: dict[str, int] = {}
    for body in bodies:
        for node in ast.walk(body):
            if (
                isinstance(node, ast.Attribute)
                and isinstance(node.ctx, ast.Store)
                and isinstance(node.value, ast.Name)
                and node.value.id == "self"
            ):
                stores[node.attr] = stores.get(node.attr, 0) + 1
    unchanged = names - _bound_names(init)
    found: dict[str, tuple[str, tuple[int, int]]] = {}
    for stmt in init.body:
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
            target, value = stmt.targets[0], stmt.value
        elif isinstance(stmt, ast.AnnAssign) and stmt.value is not None:
            target, value = stmt.target, stmt.value
        else:
            continue
        parts = dotted(target)
        if (
            isinstance(value, ast.Name)
            and value.id in unchanged
            and parts
            and len(parts) == 2
            and parts[0] == "self"
            and stores.get(parts[1]) == 1
            and parts[1] not in attributes  # a class-level name may be a descriptor
        ):
            found[parts[1]] = (value.id, (stmt.lineno, stmt.col_offset))
    return found
