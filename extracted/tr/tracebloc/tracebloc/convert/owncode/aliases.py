"""Module-level names that can hold a class: handing one out hands the class out.

The scan fails closed. A module-level statement, or a whole ``def`` or
``class``, that mentions the class or a name already found taints every name
it references, whatever the statement does with them (``Alias = Net if f else
Other``, ``REG.append(Net)``, ``Pick = lambda: Net``, ``for A in rows``), so
no way a value moves is left out by listing the ones that count.
"""

from __future__ import annotations

import ast
import builtins
from collections.abc import Iterator

from tracebloc.convert.owncode.namespace_reach import opens_namespace

_DEFS = (ast.FunctionDef, ast.AsyncFunctionDef)
_SCOPES = (*_DEFS, ast.ClassDef)
#: Builtins: while a module leaves one unbound, it holds nothing it is given.
_BUILTINS = frozenset(dir(builtins))


def _module_statements(body: list[ast.stmt]) -> Iterator[ast.stmt]:
    """The statements that run at module level: ``body``, and what sits under its
    compound statements; a ``def`` or ``class`` is one statement, body included."""
    for stmt in body:
        yield stmt
        if isinstance(stmt, _SCOPES):
            continue
        for child in ast.iter_child_nodes(stmt):
            if isinstance(child, ast.stmt):
                yield from _module_statements([child])
            elif isinstance(child, (ast.ExceptHandler, ast.match_case)):
                yield from _module_statements(child.body)


def _units(stmt: ast.stmt, skip: frozenset[int]) -> list[list[ast.AST]]:
    """The coupled units of a module-level statement: what ``stmt`` runs, a ``def``
    or ``class`` in it whole, but not the statements under a compound statement
    (units of their own). A class whose node is in ``skip`` (by ``id``) gives one
    unit per class-level statement, its methods left out: the class's own check
    reads them where they run (``stored._writes_indirectly``). A nested class runs
    with the body, so it stays a unit."""
    if isinstance(stmt, ast.ClassDef) and id(stmt) in skip:
        return [list(ast.walk(s)) for s in stmt.body if not isinstance(s, _DEFS)]
    whole = isinstance(stmt, _SCOPES)
    found: list[ast.AST] = []
    stack: list[ast.AST] = [stmt]
    while stack:
        node = stack.pop()
        found.append(node)
        stack.extend(c for c in ast.iter_child_nodes(node) if whole or not isinstance(c, ast.stmt))
    return [found]


def _literal_name(value: object) -> bool:
    """Whether ``value`` is a string that can name an attribute or a global."""
    return isinstance(value, str) and value.isidentifier()


def _opaque(module: ast.Module, local_tops: frozenset[str]) -> set[str]:
    """The names that hold nothing a statement gives them: an ``import x`` (a store
    through it lands on the module, read back as ``x.attr``), a name imported from
    outside the source tree, and a builtin, unless the module also binds the name
    another way (``list = []``, a parameter, a ``def``). A star import can bind any
    name, so under one no name is opaque."""
    candidates: set[str] = set(_BUILTINS)
    bound: set[str] = set()
    for node in ast.walk(module):
        if isinstance(node, ast.Import):
            candidates.update((a.asname or a.name).split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            if any(a.name == "*" for a in node.names):
                return set()
            outside = not node.level and (node.module or "").split(".")[0] not in local_tops
            (candidates if outside else bound).update(a.asname or a.name for a in node.names)
        else:
            bound.update(_binds(node))
    return candidates - bound


def _binds(node: ast.AST) -> Iterator[str]:
    """The name ``node`` binds, if any, other than by an import."""
    if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
        yield node.id
    elif isinstance(node, ast.arg):
        yield node.arg
    elif isinstance(node, (*_SCOPES, ast.ExceptHandler, ast.MatchAs, ast.MatchStar)):
        if node.name:
            yield node.name
    elif isinstance(node, ast.MatchMapping) and node.rest:
        yield node.rest


def _references(
    nodes: list[ast.AST], names: set[str], opaque: set[str]
) -> tuple[bool, set[str], set[str], set[str]]:
    """Whether ``nodes`` mention one of ``names``, every name they reference that
    can hold or reach a value (a name, a parameter, a binding, a literal name as
    in ``setattr(pkg, "k", …)``, an attribute stored or handed through an
    ``opaque`` name (:func:`_module_keys`), a ``from`` import of a name in
    ``names`` as in ``from net import Net as N``), and the names they use as a
    value, not only to reach an attribute or make a call (``p = pkg``), and the
    keys alone, kept even where their name is opaque (``pkg.list = Net``)."""
    mentioned = False
    found: set[str] = set()
    through = {id(n.value) for n in nodes if isinstance(n, ast.Attribute)}
    through |= {id(n.func) for n in nodes if isinstance(n, ast.Call)}
    bare: set[str] = set()
    for node in nodes:
        if isinstance(node, ast.Name):
            found.add(node.id)
            if id(node) not in through:
                bare.add(node.id)
        elif isinstance(node, ast.Attribute):
            mentioned = mentioned or node.attr in names
            if id(node) not in through:
                bare.add(node.attr)  # ``pkg.sub`` handed on, a holder key
        elif isinstance(node, ast.Constant) and _literal_name(node.value):
            found.add(str(node.value))
        elif isinstance(node, ast.ImportFrom):
            hit = {a.asname or a.name for a in node.names if a.name in names}
            mentioned, found = mentioned or bool(hit), found | hit
        else:
            found.update(_binds(node))
    keys = set(_module_keys(nodes, opaque))  # an attribute name, opaque or not
    return mentioned or bool((found | keys) & names), found | keys, bare, keys


def _may_be_lambda(func: ast.AST) -> bool:
    """Whether a call's callee can be, or return, a lambda, so the call can hand its
    arguments back: fail closed on any callee that is not a plain name or attribute
    chain (``(f := lambda x: x)(…)``, ``[lambda x: x][0](…)``, ``(a if c else b)(…)``,
    ``(lambda: lambda x: x)()(…)``), and on a chain that runs through a lambda
    (``(lambda x: x).__call__(…)``)."""
    if not isinstance(func, (ast.Name, ast.Attribute)):
        return True
    return any(isinstance(n, ast.Lambda) for n in ast.walk(func))


def _roots(node: ast.AST) -> Iterator[ast.AST]:
    """The nodes an attribute, subscript or call chain can start from: through a
    conditional or boolean expression every branch, through a container or a
    comprehension its elements (a dict's and a dict comprehension's, their
    values), through a walrus, ``await``, ``yield`` or lambda what it hands on, a
    call whose callee may be a lambda (:func:`_may_be_lambda`) its arguments and defaults
    too (``(lambda x: x)(pkg.reg()).k``, ``(pkg.reg() if f else other).k``,
    ``[pkg.reg()][0].k``, ``[pkg.reg() for _ in rows][0].k``, ``(r := pkg.reg()).k``)."""
    stack = [node]
    while stack:
        node = stack.pop()
        if isinstance(node, ast.Call):
            stack.append(node.func)
            if _may_be_lambda(node.func):  # the arguments it can hand back
                stack.extend(node.args)
                stack.extend(k.value for k in node.keywords)
        elif isinstance(node, ast.IfExp):
            stack.extend((node.body, node.orelse))
        elif isinstance(node, ast.BoolOp):
            stack.extend(node.values)
        elif isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            stack.extend(node.elts)
        elif isinstance(node, (ast.ListComp, ast.SetComp, ast.GeneratorExp)):
            stack.append(node.elt)
        elif isinstance(node, ast.Dict):
            stack.extend(node.values)
        elif isinstance(node, ast.DictComp):
            stack.append(node.value)
        elif isinstance(node, ast.Lambda):
            stack.append(node.body)
            stack.extend(node.args.defaults)
            stack.extend(d for d in node.args.kw_defaults if d is not None)
        elif isinstance(
            node, (ast.Attribute, ast.Subscript, ast.Starred, ast.NamedExpr, ast.Await)
        ):
            stack.append(node.value)
        elif isinstance(node, ast.Yield):
            if node.value is not None:
                stack.append(node.value)
        else:
            yield node


def _holders(nodes: list[ast.AST], opaque: set[str]) -> Iterator[str]:
    """The ``opaque`` names a value can reach in ``nodes``: one stored or reached
    through (:func:`_module_keys`), or called on with an argument that is a name
    or a literal name (``pkg.register(x)``, ``pkg.register("Net")``); not one only
    called on other constants (``nn.Linear(1, 2)``)."""
    called = {id(n.func) for n in nodes if isinstance(n, ast.Call)}
    for node in nodes:
        if isinstance(node, ast.Attribute) and id(node) not in called:
            roots = _roots(node)
        elif isinstance(node, ast.Call) and any(
            isinstance(n, ast.Name) or isinstance(n, ast.Constant) and _literal_name(n.value)
            for a in (*node.args, *(k.value for k in node.keywords))
            for n in ast.walk(a)
        ):
            roots = _roots(node.func)
        else:
            continue
        for root in roots:
            if isinstance(root, ast.Name) and root.id in opaque:
                yield root.id


def _module_keys(nodes: list[ast.AST], opaque: set[str]) -> Iterator[str]:
    """The attributes ``nodes`` reach off an ``opaque`` name, however they use
    them: a target (``pkg.k = …``), a receiver or argument (``pkg.REG.append(…)``,
    ``keep(pkg.REG)``), a saved reference (``reg = pkg.REG``), each read back as
    ``pkg.k``. Only a method called in place (``nn.Linear(…)``) is no key."""
    called = {id(n.func) for n in nodes if isinstance(n, ast.Call)}
    for node in nodes:
        if not isinstance(node, ast.Attribute) or id(node) in called:
            continue
        if any(isinstance(r, ast.Name) and r.id in opaque for r in _roots(node.value)):
            yield node.attr


def module_aliases(
    module: ast.Module,
    names: set[str],
    local_tops: frozenset[str] = frozenset(),
    skip: frozenset[int] = frozenset(),
    held: set[str] | None = None,
    package: str = "",
) -> tuple[set[str], set[str], set[str]]:
    """The module-level names that can come to hold a class in ``names``, to a
    fixed point, then the import paths of the modules that can hold one under an
    attribute, and of those that can hold one under any name.
    A unit (a module-level statement, a whole ``def`` or ``class``) that mentions
    one of ``names`` or a name already found couples every name it references
    (:func:`_references`): a value can flow between any two of them (``Alias =
    Net``, ``REG.append(Net)``, ``push = REG.append; push(Net)``, ``keep(REG)``
    after ``def keep(r): r.append(Net)``), so none is told apart. An opaque name
    coupled in is a module (a holder): what it holds is read through an attribute,
    found here as a key, but handing it out hands all of it out. One used as a
    value (``p = pkg``) can be written through under any name, so it is an alias
    whole. A module or object is one under every name that imports it, so both,
    and a found name that is imported (``from helpers import REG``), are given as
    paths from ``package``, the module's own (:func:`names_reaching`). A unit that
    uses a holder as a value (``Alias = pkg``), here or one of ``held`` found
    elsewhere, mentions it. ``local_tops`` are the source tree's top-level
    packages; ``skip`` the ids of the class nodes whose own methods are
    read where they run."""
    opaque = _opaque(module, local_tops)
    units = [u for s in _module_statements(module.body) for u in _units(s, skip)]
    modules = opaque - _BUILTINS
    found: set[str] = set()
    holders: set[str] = set()
    whole: set[str] = set()
    changed = True
    while changed:
        changed = False
        for nodes in units:
            mentioned, referenced, bare, keys = _references(nodes, names | found, opaque)
            if not (mentioned or bare & (holders | (held or set()))):
                continue
            new = ((referenced - opaque) | keys | (bare & modules)) - names - found
            grown = (set(_holders(nodes, opaque)) | bare) & modules - holders
            holders |= grown
            whole |= bare & modules
            if new or grown:
                found |= new
                changed = True
    paths = import_paths(module, package)
    return (
        found,
        {p for n in holders for p in paths.get(n, ())},
        {p for n in whole | found for p in paths.get(n, ())},
    )


def import_paths(module: ast.Module, package: str = "") -> dict[str, set[str]]:
    """The modules each name of ``module`` is imported as, by absolute dotted
    path: ``import a.b`` binds ``a`` to ``a``, ``import a.b as x`` and ``from a
    import b as x`` bind ``x`` to ``a.b``; a relative import starts from
    ``package``, the module's own."""
    paths: dict[str, set[str]] = {}
    for node in ast.walk(module):
        if isinstance(node, ast.Import):
            for a in node.names:
                name = a.asname or a.name.split(".")[0]
                paths.setdefault(name, set()).add(a.name if a.asname else name)
        elif isinstance(node, ast.ImportFrom):
            base = package.split(".") if node.level and package else []
            base = base[: len(base) - node.level + 1] if node.level > 1 else base
            source = ".".join([*base, *([node.module] if node.module else [])])
            for a in node.names:
                path = f"{source}.{a.name}" if source else a.name
                paths.setdefault(a.asname or a.name, set()).add(path)
    return paths


def names_reaching(
    imports: dict[str, set[str]], paths: set[str]
) -> tuple[set[str], set[str], set[str]]:
    """The names in ``imports`` (a module's :func:`import_paths`) imported as one
    of ``paths`` or as a module inside one (``import pkg.sub`` under ``pkg``), those
    imported as a package holding one (``import pkg`` holds ``pkg.sub``), and the
    attributes that reach it from such a package (``sub``)."""
    same: set[str] = set()
    holding: set[str] = set()
    keys: set[str] = set()
    for name, own in imports.items():
        for p in paths:
            for o in own:
                if p == o or o.startswith(f"{p}."):
                    same.add(name)
                elif p.startswith(f"{o}."):
                    holding.add(name)
                    keys.update(p[len(o) + 1 :].split("."))
    return same, holding, keys


def _imports_one_of(
    stmt: ast.Import | ast.ImportFrom, names: set[str], homes: frozenset[str]
) -> bool:
    """Whether ``stmt`` imports one of ``names`` (under any alias, or by ``*``) or a
    module holding one (``homes``, the dotted modules of the classes)."""
    leaves = {h.rsplit(".", 1)[-1] for h in homes}
    if isinstance(stmt, ast.Import):
        return any(a.name in homes or a.name.split(".")[-1] in leaves for a in stmt.names)
    return bool(stmt.module in homes) or any(
        a.name in names or a.name == "*" or a.name in leaves for a in stmt.names
    )


def rebound(
    module: ast.Module,
    names: set[str],
    skip: frozenset[int],
    homes: frozenset[str] = frozenset(),
) -> set[str]:
    """The names in ``names`` that ``module`` binds at module level other than by
    an import or by a class in ``skip`` (``Net = make(Net)``, ``def Base()``, a
    ``global Net`` in a function, under ``if`` or ``try`` too): there, or in a
    module importing it from there, the name may not be the class.
    Where the module imports or defines one of ``names`` or a module in ``homes``
    (under any alias, or by ``*``), the scan fails closed on each unit (a
    statement, a whole ``def``): another class of the same name, and an attribute
    it stores or deletes (``net.Net = …``, ``sys.modules[__name__].Net = …``),
    count; one that reaches a namespace or code by a way no name spells
    (``namespace_reach.opens_namespace``: ``globals()``, ``setattr``, ``exec``,
    ``__dict__``) may bind any, so it binds them all. An unrelated module is
    left alone."""
    bound: set[str] = set()
    classes: set[str] = set()
    written: set[str] = set()
    opened = False
    imports = [n for n in ast.walk(module) if isinstance(n, (ast.Import, ast.ImportFrom))]
    related = any(_imports_one_of(n, names, homes) for n in imports)  # a function's too
    own = {b for n in ast.walk(module) for b in _binds(n)}
    builtin_modules = {k for k, v in import_paths(module).items() if "builtins" in v}
    for stmt in _module_statements(module.body):
        if isinstance(stmt, _SCOPES):
            if id(stmt) in skip:
                related = True
            else:
                (classes if isinstance(stmt, ast.ClassDef) else bound).add(stmt.name)
            bound.update(n for g in ast.walk(stmt) if isinstance(g, ast.Global) for n in g.names)
        if isinstance(stmt, (ast.Import, ast.ImportFrom)):
            continue
        for nodes in _units(stmt, skip):
            if not isinstance(stmt, _SCOPES):
                bound.update(b for n in nodes for b in _binds(n))
            written.update(
                n.attr
                for n in nodes
                if isinstance(n, ast.Attribute) and isinstance(n.ctx, (ast.Store, ast.Del))
            )
            opened = opened or opens_namespace(nodes, own, builtin_modules)
    if related:
        bound |= classes | written | (names if opened else set())
    return bound & names


#: Nodes whose names are their own scope's, not the method's.
_NESTED = (
    ast.FunctionDef,
    ast.AsyncFunctionDef,
    ast.Lambda,
    ast.ClassDef,
    ast.ListComp,
    ast.SetComp,
    ast.DictComp,
    ast.GeneratorExp,
)


def _own_scope(body: ast.FunctionDef) -> tuple[set[str], set[int]]:
    """The names ``body`` binds in its own scope (so a read of one there is never
    the module's), and the ids of its nodes read outside that scope: in a nested
    scope, or where it is defined (a default, a decorator, an annotation)."""
    local = {a.arg for a in ast.walk(body.args) if isinstance(a, ast.arg)}
    declared: set[str] = set()
    outside = [body.args, *body.decorator_list, *([body.returns] if body.returns else [])]
    nested = {id(n) for each in outside for n in ast.walk(each)}
    stack: list[ast.AST] = list(body.body)
    while stack:
        node = stack.pop()
        if isinstance(node, _NESTED):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                local.add(node.name)
            nested.update(id(n) for n in ast.walk(node))
            continue
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            local.add(node.id)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            local.update((a.asname or a.name).split(".")[0] for a in node.names)
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            declared.update(node.names)
        stack.extend(ast.iter_child_nodes(node))
    return local - declared, nested


def holds_alias(body: ast.FunctionDef, members: object) -> bool:
    """Whether ``body`` reads a name in ``members.aliases`` (``Alias``,
    ``mod.Alias``), however it uses it: the value may be the class, a collection
    holding it or a function returning it, so no read through it is known to be
    harmless. A name ``body`` binds itself is its own, unless a nested scope reads
    it. A literal naming an alias or one of ``members.classes`` (``getattr(pkg, "Net")``)
    is a lookup by name, so it counts as a read too, and so does one of
    ``members.holders`` read other than through an attribute or as a call
    (``stamp(pkg)``, ``stamp(pkg.sub)``)."""
    aliases: set[str] = set(getattr(members, "aliases", ()))
    modules: set[str] = set(getattr(members, "holders", ()))
    literal = aliases | set(getattr(members, "classes", ()))
    if any(
        isinstance(n, ast.Constant) and _literal_name(n.value) and n.value in literal
        for n in ast.walk(body)
    ):
        return True
    through = {id(n.value) for n in ast.walk(body) if isinstance(n, ast.Attribute)}
    through |= {id(n.func) for n in ast.walk(body) if isinstance(n, ast.Call)}
    if any(  # a holder handed on whole: ``pkg``, or ``pkg.sub`` that holds the class
        (
            isinstance(n, ast.Name)
            and n.id in modules
            or isinstance(n, ast.Attribute)
            and n.attr in modules
        )
        and id(n) not in through
        for n in ast.walk(body)
    ):
        return True
    if not aliases:
        return False
    local, nested = _own_scope(body)
    imported = {  # ``from aliases import Alias as K`` binds the module's value
        a.asname or a.name
        for node in ast.walk(body)
        if isinstance(node, ast.ImportFrom)
        for a in node.names
        if a.name in aliases
    }
    aliases, local = aliases | imported, local - imported
    for node in ast.walk(body):
        if not isinstance(getattr(node, "ctx", None), ast.Load):
            continue
        if isinstance(node, ast.Name) and node.id in aliases:
            if node.id not in local or id(node) in nested:
                return True
        elif isinstance(node, ast.Attribute) and node.attr in aliases:
            return True
    return False
