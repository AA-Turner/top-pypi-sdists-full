"""The ``self.<layer>`` a model's ``forward`` returns, read with ``ast`` and never run.

A name is followed to its bindings; one binding the code cannot read (an
unpacking, a loop or ``with`` target, a ``match`` capture, an import, a nested
``def``) hides the layer rather than guess it.
"""

from __future__ import annotations

import ast
from typing import Any

from tracebloc.convert.owncode.source_tree import dotted

#: Calls that keep the class dimension of what they wrap: the head inside one is
#: still what ``forward`` returns (``F.log_softmax(self.classifier(x), dim=1)``).
_KEEPS_CLASSES = frozenset(
    {"softmax", "log_softmax", "sigmoid", "squeeze", "contiguous", "float", "double", "half"}
)

#: Owners of the function form of those calls (``F.softmax(x)``, ``torch.sigmoid(x)``).
_FUNCTIONAL = (
    ["F"],
    ["torch"],
    ["functional"],
    ["nn", "functional"],
    ["torch", "nn", "functional"],
)

#: Names a following name may pass through before the code stops looking.
_MAX_HOPS = 10

#: A binding: where it is, what it holds, and whether it is top-level in ``forward``.
#: What it holds is ``("layer", name)``, ``("name", other)``, ``("structure", "")``
#: (:func:`_is_structure`) or ``("unknown", "")``.
Binding = tuple[tuple[int, int], tuple[str, str], bool]


def unwrapped(value: ast.expr | None) -> ast.expr | None:
    """``value`` with every call in :data:`_KEEPS_CLASSES` around it taken off,
    as a function (``F.log_softmax(inner, ...)``, or ``input=inner``) or a
    method (``inner.squeeze()``)."""
    while isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute):
        owner = value.func.value
        if value.func.attr not in _KEEPS_CLASSES or dotted(owner) == ["self"]:
            break  # ``self.sigmoid(x)`` is a layer of the model, not a tensor method
        if dotted(owner) in _FUNCTIONAL:
            keywords = {k.arg: k.value for k in value.keywords if k.arg}
            value = value.args[0] if value.args else keywords.get("input")
        else:
            value = value.func.value
    return value


def self_call(value: ast.expr | None) -> str | None:
    """``<layer>`` when ``value`` is a ``self.<layer>(...)`` call, unwrapped."""
    value = unwrapped(value)
    if isinstance(value, ast.Call):
        parts = dotted(value.func)
        if parts and len(parts) == 2 and parts[0] == "self":
            return parts[1]
    return None


def _own_scope(function: Any) -> list[ast.AST]:
    """Every node of ``function``'s own body, not those of a nested ``def``,
    lambda or class (their names and returns are another scope's)."""
    nested = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)
    found: list[ast.AST] = []
    pending: list[ast.AST] = list(ast.iter_child_nodes(function))
    while pending:
        node = pending.pop()
        found.append(node)
        if not isinstance(node, nested):
            pending.extend(ast.iter_child_nodes(node))
    return found


_UNKNOWN = ("unknown", "")


def _is_structure(value: ast.expr | None) -> bool:
    """Whether ``value`` builds a tuple, a list, a dict or an output object, on
    either side of a conditional."""
    if isinstance(value, ast.IfExp):
        return _is_structure(value.body) or _is_structure(value.orelse)
    if isinstance(value, ast.Call):
        func = value.func
        name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
        return name.endswith("Output") or name in ("dict", "OrderedDict")
    return isinstance(value, (ast.Tuple, ast.List, ast.Dict))


def _held(value: ast.expr | None) -> tuple[str, str]:
    layer = self_call(value)
    if layer is not None:
        return ("layer", layer)
    inner = unwrapped(value)
    if isinstance(inner, ast.Name):
        return ("name", inner.id)
    return ("structure", "") if _is_structure(value) else _UNKNOWN


def _bound_by(node: ast.AST) -> list[tuple[ast.expr | str, tuple[str, str]]]:
    """The targets ``node`` binds and what each holds."""
    if isinstance(node, ast.Assign):
        held = _held(node.value) if len(node.targets) == 1 else _UNKNOWN
        return [(t, held) for t in node.targets]
    if isinstance(node, ast.AnnAssign) and node.value is not None:
        return [(node.target, _held(node.value))]
    if isinstance(node, (ast.AugAssign, ast.NamedExpr, ast.For, ast.AsyncFor)):
        return [(node.target, _UNKNOWN)]
    if isinstance(node, (ast.With, ast.AsyncWith)):
        return [(i.optional_vars, _UNKNOWN) for i in node.items if i.optional_vars is not None]
    names: list[str | None] = []
    if isinstance(node, ast.ExceptHandler):
        names = [node.name]
    elif isinstance(node, (ast.Import, ast.ImportFrom)):
        names = [a.asname or a.name.split(".")[0] for a in node.names]
    elif isinstance(
        node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.MatchAs, ast.MatchStar)
    ):
        names = [node.name]
    elif isinstance(node, ast.MatchMapping):
        names = [node.rest]
    return [(n, _UNKNOWN) for n in names if n]


def _bindings(forward: Any, nodes: list[ast.AST]) -> dict[str, list[Binding]]:
    top = {id(n) for n in forward.body}
    found: dict[str, list[Binding]] = {}

    def bind(target: ast.expr | str, at: Any, held: tuple[str, str]) -> None:
        if isinstance(target, str):
            found.setdefault(target, []).append(((at.lineno, at.col_offset), held, id(at) in top))
        elif isinstance(target, ast.Name):
            bind(target.id, at, held)
        elif isinstance(target, (ast.Tuple, ast.List)):
            for item in target.elts:  # unpacking binds the name to no single call
                bind(item, at, _UNKNOWN)
        elif isinstance(target, ast.Starred):
            bind(target.value, at, _UNKNOWN)

    for node in nodes:
        for target, held in _bound_by(node):
            bind(target, node, held)
    return found


def _reaching(
    every: list[Binding], at: tuple[int, int], loops: list[tuple[tuple[int, int], tuple[int, int]]]
) -> list[Binding]:
    """The bindings of one name that can reach a read at ``at``: the last
    top-level one before it, every one after that, and any after ``at`` inside
    a loop around it."""
    before = sorted(b for b in every if b[0] < at)
    settled = max((i for i, b in enumerate(before) if b[2]), default=0)
    reaching = before[settled:]
    if before:  # a loop reaches the read again after a later rebinding
        reaching += [
            b for b in every if b[0] > at and any(s <= at < e and b[0] < e for s, e in loops)
        ]
    return reaching


def _loops(nodes: list[ast.AST]) -> list[tuple[tuple[int, int], tuple[int, int]]]:
    """Where each loop among ``nodes`` starts and ends."""
    return [
        ((n.lineno, n.col_offset), (n.end_lineno or n.lineno, n.end_col_offset or 0))
        for n in nodes
        if isinstance(n, (ast.For, ast.AsyncFor, ast.While))
    ]


def returns_structure(forward: Any) -> bool:
    """Whether ``forward`` may return a tuple, a dict or an output object, built in
    the ``return`` or held by a name whose binding can reach it (:func:`_reaching`)."""
    if forward is None:
        return True
    returns = [n for n in ast.walk(forward) if isinstance(n, ast.Return)]
    if any(_is_structure(n.value) for n in returns):
        return True
    nodes = _own_scope(forward)
    bindings = _bindings(forward, nodes)
    loops = _loops(nodes)
    pending: list[tuple[str, tuple[int, int]]] = []
    for node in nodes:
        if isinstance(node, ast.Return) and node.value is not None:
            sides = [node.value]
            while sides:
                value = sides.pop()
                if isinstance(value, ast.IfExp):
                    sides += [value.body, value.orelse]
                elif isinstance(value, ast.Name):
                    pending.append((value.id, (node.lineno, node.col_offset)))
    seen: set[tuple[str, tuple[int, int]]] = set()
    while pending:
        name, at = pending.pop()
        if (name, at) in seen:
            continue
        seen.add((name, at))
        for position, (kind, other), _ in _reaching(bindings.get(name, []), at, loops):
            if kind == "structure":
                return True
            if kind == "name":
                pending.append((other, position))
    return False


def returned_layers(forward: Any) -> tuple[str, ...]:
    """The ``self.<layer>`` whose call ``forward`` returns (a tuple's first item),
    directly, wrapped in a call that keeps its classes, or through names: every
    binding that can reach the return decides (:func:`_reaching`), and one that
    holds no layer leaves the return unknown."""
    if forward is None:
        return ()
    nodes = _own_scope(forward)
    bindings = _bindings(forward, nodes)
    loops = _loops(nodes)

    def layers_of(name: str, at: tuple[int, int], hops: int) -> set[str] | None:
        reaching = _reaching(bindings.get(name, []), at, loops)
        if not reaching or hops > _MAX_HOPS:
            return None
        found: set[str] = set()
        for position, (kind, value), _ in reaching:
            if kind == "layer":
                found.add(value)
                continue
            inner = layers_of(value, position, hops + 1) if kind == "name" else None
            if inner is None:
                return None
            found |= inner
        return found

    found: set[str] = set()
    for node in nodes:
        if not isinstance(node, ast.Return) or node.value is None:
            continue
        value = node.value
        if isinstance(value, ast.Tuple) and value.elts:
            value = value.elts[0]
        kind, held = _held(value)
        if kind == "layer":
            found.add(held)
        elif kind == "name":
            found |= layers_of(held, (node.lineno, node.col_offset), 0) or set()
    return tuple(sorted(found))
