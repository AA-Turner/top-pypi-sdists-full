"""The module-level statements that change an object without binding its name.

``CFG["scale"] = 3.0``, ``Net.forward = forward`` and ``LAYERS.append(8)`` run
when the peer's file is imported and change what the model is, yet bind no
name, so following names alone would leave them out.
"""

from __future__ import annotations

import ast
from collections.abc import Iterator

from tracebloc.convert.owncode.source_tree import SourceModule, SourceTree, dotted, loaded_names

#: Methods that change the list, dict, set or module they are called on.
CHANGING_METHODS = frozenset(
    {
        "add",
        "append",
        "clear",
        "discard",
        "extend",
        "insert",
        "pop",
        "popitem",
        "remove",
        "reverse",
        "setdefault",
        "sort",
        "update",
        "__setitem__",
        "__delitem__",
        "__setattr__",
    }
)

#: Calls that only report: leaving one out changes nothing.
REPORTING = frozenset({"print", "warn", "debug", "info", "warning", "error", "critical", "log"})

#: How many aliases of aliases are followed.
ALIAS_DEPTH = 5

_DEFINITIONS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)


def is_guard(stmt: ast.stmt) -> bool:
    """A block that never runs when the model is built, with no ``else`` that
    does: ``if __name__ == "__main__":`` or ``if TYPE_CHECKING:``."""
    if not isinstance(stmt, ast.If) or stmt.orelse:
        return False
    test = stmt.test
    if isinstance(test, (ast.Name, ast.Attribute)):
        return (dotted(test) or [""])[-1] == "TYPE_CHECKING"
    return (
        isinstance(test, ast.Compare)
        and isinstance(test.left, ast.Name)
        and test.left.id == "__name__"
        and len(test.ops) == 1
        and isinstance(test.ops[0], ast.Eq)
        and isinstance(test.comparators[0], ast.Constant)
        and test.comparators[0].value == "__main__"
    )


def _running(node: ast.AST) -> Iterator[ast.AST]:
    """``node`` and what runs with it: a definition's body runs later, if at all."""
    stack = [node]
    while stack:
        current = stack.pop()
        if isinstance(current, _DEFINITIONS):
            continue
        yield current
        stack.extend(ast.iter_child_nodes(current))


def _path(node: ast.AST) -> list[str] | None:
    """The object an expression reaches into: ``C.CFG["a"].b`` as ``[C, CFG]``;
    ``None`` unless it starts at a name."""
    attributes: list[str] = []
    while not isinstance(node, ast.Name):
        if isinstance(node, ast.Attribute):
            attributes.append(node.attr)
            node = node.value
        elif isinstance(node, ast.Subscript):
            attributes.clear()
            node = node.value
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            attributes.clear()
            node = node.func.value
        else:
            return None
    return [node.id, *reversed(attributes)]


def _changes(stmt: ast.stmt) -> Iterator[list[str]]:
    for node in _running(stmt):
        target: ast.AST | None = None
        if isinstance(node, (ast.Attribute, ast.Subscript)):
            if not isinstance(node.ctx, ast.Load):
                target = node
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Attribute) and node.func.attr in CHANGING_METHODS:
                target = node.func.value
            elif isinstance(node.func, ast.Name) and node.func.id in ("setattr", "delattr"):
                target = node.args[0] if node.args else None
        path = _path(target) if target is not None else None
        if path is not None:
            yield path


def _aliases(module: SourceModule) -> dict[str, list[str]]:
    """Names a top-level statement binds to a part of another object
    (``model = CFG["model"]``, ``for layer in LAYERS:``)."""
    found: dict[str, list[str]] = {}
    for stmt in module.tree.body:
        for node in _running(stmt):
            if isinstance(node, ast.Assign):
                pairs = [(target, node.value) for target in node.targets]
            elif isinstance(node, ast.For):
                pairs = [(node.target, node.iter)]
            else:
                continue
            for target, value in pairs:
                path = _path(value)
                if isinstance(target, ast.Name) and path and path[0] != target.id:
                    found[target.id] = path
    return found


class ModuleChanges:
    """What the top-level statements of ``tree``'s modules change."""

    def __init__(self, tree: SourceTree):
        self.tree = tree
        self._read: dict[str, list[list[list[str]]]] = {}

    def of(self, module: SourceModule) -> list[list[list[str]]]:
        """For each top-level statement, the paths it changes, each as written
        and as the object an alias stands for. A guarded block changes none."""
        if module.name not in self._read:
            aliases = _aliases(module)
            read: list[list[list[str]]] = []
            for stmt in module.tree.body:
                paths: list[list[str]] = []
                for path in () if is_guard(stmt) else _changes(stmt):
                    paths.append(path)
                    for _ in range(ALIAS_DEPTH):
                        if path[0] not in aliases:
                            break
                        path = [*aliases[path[0]], *path[1:]]
                        paths.append(path)
                read.append(paths)
            self._read[module.name] = read
        return self._read[module.name]

    def changing(self, module: SourceModule, name: str) -> Iterator[int]:
        """The top-level statements that change the peer's object ``name`` holds.
        A library's object is not the peer's: see :meth:`left_out`."""
        bound = self.tree.bindings(module).get(name)
        if bound is not None and not self.tree.is_local(bound):
            return
        for index, paths in enumerate(self.of(module)):
            if any(path[0] == name for path in paths):
                yield index

    def left_out(
        self, kept: dict[str, set[int]], needed: dict[str, set[str]]
    ) -> list[str]:
        """A note for each statement the model's files leave out that may change
        what they hold: a call or a library setting in a kept file, or a change
        another file makes."""
        notes: list[str] = []
        for module in sorted(self.tree.modules.values(), key=lambda m: m.relative):
            for index, stmt in enumerate(module.tree.body):
                if index in kept.get(module.name, ()) or is_guard(stmt):
                    continue
                changed = self.of(module)[index]
                where = f"{module.relative}:{stmt.lineno}"
                names = needed.get(module.name, set())
                if kept.get(module.name) and loaded_names(stmt) & names and (
                    changed or _calls(stmt)
                ):
                    notes.append(
                        f"{where} `{_first_line(module, stmt)}` runs when your file is "
                        "imported and is left out of the converted model: if the model "
                        "needs it, do it in the class"
                    )
                    continue
                owner = next((o for p in changed if (o := self._kept(module, p, needed))), None)
                if owner is not None:
                    notes.append(
                        f"{where} changes `{owner}`, which the model uses, from a file the "
                        "converted model leaves out: if the model needs it, do it in the class"
                    )
        return notes

    def _kept(
        self, module: SourceModule, path: list[str], needed: dict[str, set[str]]
    ) -> str | None:
        """The kept name ``path`` reaches through ``module``'s imports."""
        bound = self.tree.bindings(module).get(path[0])
        if bound is None:
            return None
        parts = [*bound.split("."), *path[1:]]
        for end in range(1, len(parts)):
            found = self.tree.definition(".".join(parts[:end]), parts[end])
            if found is not None and parts[end] in needed.get(found[0].name, ()):
                return parts[end]
        return None


def _calls(stmt: ast.stmt) -> bool:
    """Whether ``stmt`` is a bare call that may do more than report."""
    if not isinstance(stmt, ast.Expr) or not isinstance(stmt.value, ast.Call):
        return False
    return (dotted(stmt.value.func) or [""])[-1] not in REPORTING


def _first_line(module: SourceModule, stmt: ast.stmt) -> str:
    text = (ast.get_source_segment(module.text, stmt) or ast.unparse(stmt)).splitlines()
    return text[0].strip() + (" ..." if len(text) > 1 else "")
