"""Constructor parameters a model stores on ``self`` unchanged, so a layer
sized by ``self.<attr>`` after the store is sized by the parameter."""

from __future__ import annotations

import ast
from collections.abc import Iterable, Iterator, Mapping
from typing import cast

from tracebloc.convert.owncode.aliases import holds_alias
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
    ``classes`` are the names a method can refer to the class by (its own, and
    each local base as the class names it, alias included), which it can pass
    on to code that writes to the class.
    """

    def __init__(self) -> None:
        super().__init__()
        self.attributes: set[str] = set()
        self.opaque = False
        self.classes: set[str] = set()  # the class's own name and its local bases'
        self.aliases: set[str] = set()  # module-level names that can hold one of those
        self.holders: set[str] = set()  # imported modules that can, under an attribute
        self.modules: set[str] = set()  # names its module imports: ``nn``, ``torch``
        self.factories: set[str] = set()  # functions its module defines: ``def Make(): return Net``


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
        (dotted(d) or [""])[-1] not in ("staticmethod", "classmethod") for d in body.decorator_list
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


def _names_by_name(node: ast.AST) -> bool:
    """Whether ``node`` names a call that writes an attribute by name, called or
    not: ``reg = self.register_buffer; reg("n", t)`` writes as the call does."""
    return (isinstance(node, ast.Name) and node.id in _BY_NAME) or (
        isinstance(node, ast.Attribute) and node.attr in _BY_NAME
    )


def _constructs(
    value: ast.expr,
    shadowed: set[str],
    modules: frozenset[str] | set[str],
    factories: frozenset[str] | set[str] = frozenset(),
) -> bool:
    """Whether ``value`` builds a new object: a literal, or a call to a bare
    capitalised name the method never binds (``Box()``). A call to anything else
    (``m.get(k)``, ``next(it)``, ``copy.copy(Net)``, ``getattr(...)``), or to a
    name the method binds (a nested ``def Box``, a parameter, a lambda) or the
    module defines as a function (``factories``: ``def Make(): return Net``), can
    hand back the class."""
    if isinstance(value, (ast.Constant, ast.List, ast.Dict, ast.Set, ast.Tuple)):
        return True
    if not isinstance(value, ast.Call):
        return False
    func = value.func
    if isinstance(func, ast.Name):
        return func.id[:1].isupper() and func.id not in shadowed and func.id not in factories
    # ``nn.Linear(...)``: a capitalised name off a root the module imports and the
    # method never binds. A module-level object (``factory = Factory()``) is no
    # module: its ``factory.Make()`` may hand back the class. A capitalised part
    # before the last (``Net.Make()``,
    # ``mods.Net.Make()``) may be a factory handing the class back.
    parts = dotted(func)
    return bool(
        parts
        and len(parts) > 1
        and parts[-1][:1].isupper()
        and all(part[:1].islower() for part in parts[:-1])
        and parts[0] != "self"
        and parts[0] in modules
        and parts[0] not in shadowed
    )


def _own_scope(body: ast.FunctionDef) -> Iterator[ast.AST]:
    """The nodes of ``body`` that bind in its own scope: a nested ``def``, lambda
    or class is yielded but not entered, as its names are its own."""
    stack: list[ast.AST] = list(reversed(body.body))
    while stack:
        node = stack.pop()
        yield node
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
            stack.extend(reversed(list(ast.iter_child_nodes(node))))


def _made_here(
    body: ast.FunctionDef,
    modules: frozenset[str] | set[str] = frozenset(),
    factories: frozenset[str] | set[str] = frozenset(),
) -> set[str]:
    """Names ``body`` binds only to a new object (``_constructs``). An alias
    (``k = Net``), a loop or ``with`` target, an import, a parameter, a ``global``
    or ``nonlocal`` or any second binding of the name is not one: it may be the
    class. Only an assignment in the method's own scope builds one, but a store of
    the name anywhere (a nested ``def``, a default's walrus) is a second binding:
    its ``box.n = ...`` there is not the object built here."""
    shadowed = {
        n.id for n in ast.walk(body) if isinstance(n, ast.Name) and not isinstance(n.ctx, ast.Load)
    }
    other = {a.arg for a in ast.walk(body) if isinstance(a, ast.arg)}
    other |= _bound_names(body, plain=False)  # an import, ``def``, handler, pattern or ``global``
    shadowed |= other
    binds: dict[str, int] = {}
    built: set[str] = set()
    for node in ast.walk(body):
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            binds[node.id] = binds.get(node.id, 0) + 1
    for node in _own_scope(body):
        target, value = None, None
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target, value = node.targets[0], node.value
        elif isinstance(node, ast.AnnAssign):
            target, value = node.target, node.value
        if (
            isinstance(target, ast.Name)
            and value is not None
            and _constructs(value, shadowed, modules, factories)
        ):
            built.add(target.id)
    return {n for n in built if binds[n] == 1} - other


def _built_fields(
    bodies: list[ast.FunctionDef],
    reserved: set[str],
    modules: frozenset[str] | set[str] = frozenset(),
    factories: frozenset[str] | set[str] = frozenset(),
) -> set[str]:
    """The ``self.<attr>`` fields every store of which, in any of ``bodies``, is a
    plain assignment of a new object (``self.encoder = nn.Linear(...)``), and the
    class body does not bind (``reserved``). A write to ``self.<attr>.n`` then lands on
    that object, never on the class or on ``self``."""
    stores: dict[str, int] = {}
    built: dict[str, int] = {}
    for body in bodies:
        shadowed = _module_shadowed(body)
        for node in ast.walk(body):
            if (
                isinstance(node, ast.Attribute)
                and isinstance(node.ctx, ast.Store)
                and isinstance(node.value, ast.Name)
                and node.value.id == "self"
            ):
                stores[node.attr] = stores.get(node.attr, 0) + 1
            if isinstance(node, ast.Assign) and len(node.targets) == 1:
                target, value = node.targets[0], node.value
            elif isinstance(node, ast.AnnAssign) and node.value is not None:
                target, value = node.target, node.value
            else:
                continue
            if (
                isinstance(target, ast.Attribute)
                and isinstance(target.value, ast.Name)
                and target.value.id == "self"
                and _constructs(value, shadowed, modules, factories)
            ):
                built[target.attr] = built.get(target.attr, 0) + 1
    return {a for a, n in stores.items() if built.get(a) == n} - reserved


def _module_shadowed(body: ast.FunctionDef) -> set[str]:
    """Names ``body`` binds in any way: a parameter, an import, a ``def`` or a store."""
    names = {a.arg for a in ast.walk(body) if isinstance(a, ast.arg)}
    names |= _bound_names(body)
    return names


def _writes_elsewhere(node: ast.AST, fresh: set[str], fields: frozenset[str] = frozenset()) -> bool:
    """Whether ``node`` stores an attribute on something other than ``self``
    itself, a ``self.<field>`` in ``fields`` (``_built_fields``) or a name
    ``_made_here``: the class (``self.__class__.n``, ``Net.n``, an alias of
    it), or anything reached through contents (``self.owner.n``,
    ``items[0].n``), where a descriptor then answers what ``self.n`` reads."""
    if isinstance(node, ast.Attribute) and node.attr == "__class__":
        return True
    if not (isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store)):
        return False
    owner = node.value
    if (
        isinstance(owner, ast.Attribute)
        and isinstance(owner.value, ast.Name)
        and owner.value.id == "self"
        and owner.attr in fields
    ):
        return False
    return not (isinstance(owner, ast.Name) and owner.id in {"self", *fresh})


#: Calls that read a class without storing anything on it.
_READS_CLASS = {"super", "isinstance", "issubclass"}
#: Attributes of a class that are another class: handing one out is handing out that class.
_OTHER_CLASSES = {"__base__", "__bases__", "__mro__", "__subclasses__", "mro"}


def _checked_names(arg: ast.expr) -> Iterator[ast.expr]:
    """The names ``isinstance``'s class argument reads: ``Net``, ``(Net, Other)``,
    ``Net | Other``. A call inside it is not read, it runs."""
    if isinstance(arg, (ast.Tuple, ast.List)):
        for item in arg.elts:
            yield from _checked_names(item)
    elif isinstance(arg, ast.BinOp) and isinstance(arg.op, ast.BitOr):
        yield from _checked_names(arg.left)
        yield from _checked_names(arg.right)
    else:
        yield arg


def _inert(annotation: ast.expr) -> Iterator[ast.AST]:
    """The nodes of an annotation that only name: a call in it runs, so it and
    what it receives are left out."""
    stack: list[ast.AST] = [annotation]
    while stack:
        node = stack.pop()
        if not isinstance(node, ast.Call):
            yield node
            stack.extend(ast.iter_child_nodes(node))


def _hands_out_class(
    body: ast.FunctionDef, classes: set[str], bound_on_class: Iterable[str] = ()
) -> bool:
    """Whether ``body`` lets the class itself escape by name: ``stamp(Net)``,
    ``k = Net``, ``mod.Net``, ``[Net]``. Whatever then holds it can install a data descriptor
    on it, out of sight. Reading through it (``Net.n``), constructing it
    (``Net()``), an annotation and ``super(Net, self)`` / ``isinstance(x, Net)`` do not
    hand it out. ``bound_on_class`` are members that carry the class when read off it
    (a decorated method, a classmethod), so reading one hands it out too."""
    quiet: set[int] = set()
    loud = _OTHER_CLASSES | set(bound_on_class)
    rebound = _bound_names(body) | {a.arg for a in ast.walk(body) if isinstance(a, ast.arg)}
    for node in ast.walk(body):
        if isinstance(node, (ast.Import, ast.ImportFrom)):  # ``from net import Net as K``
            classes = classes | {
                a.asname for a in node.names if a.asname and a.name.split(".")[-1] in classes
            }
        if isinstance(node, ast.Attribute) and node.attr not in loud:
            quiet.add(id(node.value))
        elif isinstance(node, ast.Call):
            quiet.add(id(node.func))
            if (
                isinstance(node.func, ast.Name)
                and node.func.id in _READS_CLASS
                and node.func.id not in rebound
            ):
                for arg in node.args:
                    quiet.update(id(n) for n in _checked_names(arg))
        elif isinstance(node, (ast.arg, ast.AnnAssign)) and node.annotation:
            quiet.update(id(n) for n in _inert(node.annotation))
    if body.returns:
        quiet.update(id(n) for n in _inert(body.returns))

    def named(n: ast.AST) -> bool:
        if isinstance(n, ast.Name):
            return n.id in classes and isinstance(n.ctx, ast.Load)
        if isinstance(n, ast.Attribute):  # ``module.Net``
            return n.attr in classes and isinstance(n.ctx, ast.Load)
        return False

    return any(named(n) and id(n) not in quiet for n in ast.walk(body))


def _decorated(methods: Iterable[str]) -> set[str]:
    """The methods a class read can bind to the class: any with a decorator."""
    if not isinstance(methods, dict):
        return set()
    members = cast("dict[str, ast.FunctionDef]", methods)
    return {name for name, fn in members.items() if fn.decorator_list}


def _writes_indirectly(
    bodies: Iterable[ast.FunctionDef],
    methods: Iterable[str] = (),
    classes: set[str] | None = None,
    reserved: Iterable[str] = (),
    modules: frozenset[str] | set[str] = frozenset(),
    factories: frozenset[str] | set[str] = frozenset(),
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
    fields_built = frozenset(_built_fields(bodies, set(reserved), modules, factories))
    by_name: dict[str, list[ast.FunctionDef]] = {}
    for body in bodies:
        by_name.setdefault(body.name, []).append(body)
    for body in bodies:
        receiver = body.args.posonlyargs + body.args.args
        if decorated(body) or "self" in _bound_names(body) or holds_alias(body, methods):
            return True  # a module name may hold the class (``aliases``)
        if receiver and receiver[0].arg != "self":
            return True  # another receiver name stores or reads where nothing looks
        if any(
            isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda))
            and n is not body
            and any(a.arg == "self" for a in ast.walk(n.args) if isinstance(a, ast.arg))
            for n in ast.walk(body)
        ):
            return True  # a nested ``self`` is another object: its field writes land elsewhere
        if classes and _hands_out_class(body, classes, _decorated(methods)):
            return True
        fresh = _made_here(body, modules, factories)
        for node in ast.walk(body):
            if _names_by_name(node) or _writes_elsewhere(node, fresh, fields_built):
                return True
            if isinstance(node, ast.Call) and _runs_outside(node, trusted, by_name):
                return True
            if isinstance(node, ast.Attribute) and node.attr in HIDDEN_WRITES:
                return True
            if isinstance(node, ast.Delete):
                return True
        attributed = {id(n.value) for n in ast.walk(body) if isinstance(n, ast.Attribute)}
        for node in ast.walk(body):
            if (
                isinstance(node, ast.Name)
                and node.id == "self"
                and isinstance(node.ctx, ast.Load)
                and id(node) not in attributed
            ):
                return True  # ``self`` passed, aliased, packed or unpacked: it escapes
    return False


def _bound_names(init: ast.FunctionDef, plain: bool = True) -> set[str]:
    """Every name ``__init__`` binds, by any statement or pattern; ``plain=False``
    leaves out the names a plain store or ``del`` binds."""
    found: set[str] = set()
    for node in ast.walk(init):
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            if plain:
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
        or _writes_indirectly(
            bodies,
            methods,
            getattr(methods, "classes", None),
            attributes,
            getattr(methods, "modules", frozenset()),
            getattr(methods, "factories", frozenset()),
        )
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
