"""The peer's files, read and parsed, never imported or run.

A :class:`SourceTree` indexes the ``.py`` files under a root as dotted module
names, resolves their imports to one another, and answers which top-level
statement binds a name. Everything here works on text and ``ast`` alone.
"""

from __future__ import annotations

import ast
import builtins
import os
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Iterator, Mapping, cast

#: Folders that never hold model code: caches, environments, run outputs.
SKIPPED_DIRS = frozenset(
    {
        "__pycache__",
        "node_modules",
        "site-packages",
        "venv",
        "env",
        "build",
        "dist",
        "wandb",
        "lightning_logs",
        "mlruns",
    }
)

#: Training-run output folders: no model code, but where trainers keep checkpoints.
RUN_DIRS = frozenset({"wandb", "lightning_logs", "mlruns"})

#: Files that are compiled code, not source.
COMPILED_SUFFIXES = (".so", ".pyd", ".dylib", ".dll")

#: How far a re-export chain is followed before a name counts as unresolved.
RESOLUTION_DEPTH = 5

#: One keyword switched off: line, start and end column, the new value, the note.
SwitchEdit = tuple[int, int, int | None, str, str]


@dataclass(frozen=True)
class SourceModule:
    """One parsed ``.py`` file of the peer's."""

    name: str
    relative: str
    text: str
    tree: ast.Module
    is_package: bool

    @property
    def package(self) -> str:
        """The package a relative import in this module starts from."""
        return self.name if self.is_package else self.name.rpartition(".")[0]


def statement_start(node: ast.stmt) -> int:
    """The first line of ``node``, its decorators included."""
    decorators: list[ast.expr] = getattr(node, "decorator_list", None) or []
    return min([node.lineno, *(d.lineno for d in decorators)])


def bound_names(node: ast.stmt) -> set[str]:
    """The module-level names a top-level statement binds."""
    names: set[str] = set()
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        names.add(node.name)
    elif isinstance(node, ast.Import):
        for alias in node.names:
            names.add(alias.asname or alias.name.split(".")[0])
    elif isinstance(node, ast.ImportFrom):
        names.update(alias.asname or alias.name for alias in node.names)
    elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        for target in targets:
            names.update(
                n.id
                for n in ast.walk(target)
                if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)
            )
    elif isinstance(node, (ast.If, ast.Try, ast.With, ast.For)):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.stmt):
                names |= bound_names(child)
            elif isinstance(child, ast.ExceptHandler):
                for inner in child.body:
                    names |= bound_names(inner)
    return names


def loaded_names(node: ast.AST) -> set[str]:
    """Every name ``node`` reads, wherever in it."""
    return {
        n.id
        for n in ast.walk(node)
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)
    }


def stored_names(node: ast.AST) -> set[str]:
    """Every name ``node`` binds below its top level: assignment and loop
    targets, parameters, nested definitions, imports and handler names."""
    found: set[str] = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and not isinstance(n.ctx, ast.Load):
            found.add(n.id)
        elif isinstance(n, ast.arg):
            found.add(n.arg)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            found.add(n.name)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            found.add(n.name)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            found.update(
                (a.asname or a.name).split(".")[0] for a in n.names if a.name != "*"
            )
    return found


def unbound_reads(stmt: ast.stmt, names: set[str]) -> list[str]:
    """The ``names`` ``stmt`` reads that neither it nor the builtins bind."""
    return sorted(n for n in names - stored_names(stmt) if not hasattr(builtins, n))


def dotted(node: ast.AST) -> list[str] | None:
    """``a.b.c`` as ``["a", "b", "c"]``; ``None`` unless rooted at a name."""
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return None
    parts.append(node.id)
    return parts[::-1]


class SourceTree:
    """The ``.py`` files under ``root``, by dotted module name.

    ``recursive`` false indexes ``root``'s own files and the packages under it
    only, which is what a single ``.py`` input reaches.
    """

    def __init__(self, root: Path, recursive: bool = True):
        self.root = root
        self.modules: dict[str, SourceModule] = {}
        self.compiled: dict[str, str] = {}
        self.unreadable: dict[str, str] = {}
        for path in self._walk(recursive):
            self._add(path)
        self.local_tops = frozenset(
            name.split(".")[0] for name in (*self.modules, *self.compiled)
        )

    @classmethod
    def from_text(cls, files: Mapping[str, str]) -> "SourceTree":
        """A tree of in-memory files, keyed by relative posix path."""
        tree = cls.__new__(cls)
        tree.root = Path(".")
        tree.modules, tree.compiled, tree.unreadable = {}, {}, {}
        for relative, text in files.items():
            tree._add_text(relative, text)
        tree.local_tops = frozenset(name.split(".")[0] for name in tree.modules)
        return tree

    def _walk(self, recursive: bool) -> Iterator[Path]:
        for directory, subdirs, files in os.walk(self.root):
            here = Path(directory)
            subdirs[:] = sorted(
                d
                for d in subdirs
                if not d.startswith(".")
                and d not in SKIPPED_DIRS
                and (recursive or (here / d / "__init__.py").is_file())
            )
            for name in sorted(files):
                if name.endswith(".py") or name.endswith(COMPILED_SUFFIXES):
                    yield here / name

    def _module_name(self, relative: str) -> str | None:
        parts = list(PurePosixPath(relative).parts)
        stem = parts[-1].split(".")[0]
        parts[-1] = stem
        if stem == "__init__":
            parts = parts[:-1]
        if not parts or not all(part.isidentifier() for part in parts):
            return None
        return ".".join(parts)

    def _add(self, path: Path) -> None:
        relative = path.relative_to(self.root).as_posix()
        if path.name.endswith(COMPILED_SUFFIXES):
            name = self._module_name(relative)
            if name:
                self.compiled[name] = relative
            return
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            name = self._module_name(relative)
            if name:
                self.unreadable[name] = f"{relative}: {error}"
            return
        self._add_text(relative, text)

    def _add_text(self, relative: str, text: str) -> None:
        name = self._module_name(relative)
        if name is None:
            return
        try:
            tree = ast.parse(text, filename=relative)
        except SyntaxError as error:
            self.unreadable[name] = f"{relative}:{error.lineno}: {error.msg}"
            return
        is_package = PurePosixPath(relative).name == "__init__.py"
        self.modules[name] = SourceModule(name, relative, text, tree, is_package)

    def is_local(self, module: str) -> bool:
        return module.lstrip(".").split(".")[0] in self.local_tops

    def absolute(self, module: SourceModule, node: ast.ImportFrom) -> str:
        """The absolute dotted name an ``ImportFrom`` in ``module`` names."""
        if not node.level:
            return node.module or ""
        base = module.package.split(".") if module.package else []
        base = base[: len(base) - (node.level - 1)] if node.level > 1 else base
        return ".".join([*base, *([node.module] if node.module else [])])

    def bindings(self, module: SourceModule) -> dict[str, str]:
        """Module-level import bindings: bound name to the dotted name it means."""
        bound: dict[str, str] = {}
        for node in module.tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.asname:
                        bound[alias.asname] = alias.name
                    else:
                        top = alias.name.split(".")[0]
                        bound[top] = top
            elif isinstance(node, ast.ImportFrom):
                source = self.absolute(module, node)
                for alias in node.names:
                    if alias.name != "*":
                        bound[alias.asname or alias.name] = f"{source}.{alias.name}"
        return bound

    def qualify(
        self, module: SourceModule, node: ast.AST, depth: int = RESOLUTION_DEPTH
    ) -> str | None:
        """The dotted name an expression means in ``module``, or ``None``.

        A name a local star import supplies means what the starred module
        itself means by it, so a library name it only re-exports stays the
        library's."""
        parts = dotted(node)
        if parts is None:
            return None
        bound = self.bindings(module).get(parts[0])
        if bound is not None:
            return ".".join([bound, *parts[1:]])
        if any(parts[0] in bound_names(stmt) for stmt in module.tree.body):
            return ".".join([module.name, *parts])
        if depth > 0 and (star := self.local_star(module, parts[0])) is not None:
            source = self.modules[self.absolute(module, star)]
            return self.qualify(source, node, depth - 1)
        stars = self.library_stars(module)
        # A name nothing binds may come from a library's star import: read it as
        # that library's, the only reading the source allows.
        return ".".join([stars[0], *parts]) if len(stars) == 1 else None

    def local_star(self, module: SourceModule, name: str) -> ast.ImportFrom | None:
        """The local ``from x import *`` in ``module`` that supplies ``name``, the
        last such line (Python binds the last star that has the name); ``None``
        when none does."""
        for node in reversed(module.tree.body):
            if isinstance(node, ast.ImportFrom) and any(
                alias.name == "*" for alias in node.names
            ):
                source = self.absolute(module, node)
                if self.is_local(source) and name in self.star_exports(source):
                    return node
        return None

    def library_stars(self, module: SourceModule) -> list[str]:
        """The libraries ``module`` star-imports (``from torch.nn import *``)."""
        return [
            node.module
            for node in module.tree.body
            if isinstance(node, ast.ImportFrom)
            and not node.level
            and node.module
            and not self.is_local(node.module)
            and any(alias.name == "*" for alias in node.names)
        ]

    def resolve_module(self, dotted_name: str) -> str | None:
        """The local module ``a.b.c`` names, read the way Python reads it: each
        segment as the module before it binds it by import, else as its own
        submodule; ``None`` when a segment is neither."""
        parts = dotted_name.split(".")
        current = parts[0] if parts[0] in self.modules else None
        for part in parts[1:]:
            if current is None:
                return None
            bound = self.bindings(self.modules[current]).get(part)
            if bound is not None and bound in self.modules:
                current = bound
            elif f"{current}.{part}" in self.modules:
                current = f"{current}.{part}"
            else:
                return None
        return current

    def definition(
        self, module_name: str, name: str, depth: int = RESOLUTION_DEPTH
    ) -> tuple[SourceModule, ast.stmt] | None:
        """The local statement that defines ``module_name.name``.

        Follows re-exports such as a package ``__init__`` importing the class
        from a submodule; ``None`` for a name defined outside the tree.
        """
        module = self.modules.get(module_name)
        if module is None and (resolved := self.resolve_module(module_name)):
            module = self.modules.get(resolved)
        if module is None or depth == 0:
            return None
        for node in module.tree.body:
            if isinstance(
                node, (ast.ClassDef, ast.FunctionDef, ast.Assign, ast.AnnAssign)
            ):
                if name in bound_names(node):
                    return module, node
        target = self.bindings(module).get(name)
        if target is None:
            return self._through_stars(module, name, depth)
        if not self.is_local(target):
            return None
        owner, _, member = target.rpartition(".")
        if f"{owner}.{member}" in self.modules:
            return None
        return self.definition(owner, member, depth - 1)

    def _through_stars(
        self, module: SourceModule, name: str, depth: int
    ) -> tuple[SourceModule, ast.stmt] | None:
        """``name`` as ``module``'s last local ``from x import *`` line that
        supplies it defines it; ``None`` when none does."""
        star = self.local_star(module, name)
        if star is None:
            return None
        return self.definition(self.absolute(module, star), name, depth - 1)

    def star_exports(self, module_name: str) -> frozenset[str]:
        """The names ``from <module_name> import *`` binds: a literal ``__all__``,
        else every top-level name without a leading underscore, those its own
        local star imports supply included. Empty when ``__all__`` is built any
        other way (see ``star_unreadable``), so nothing is guessed; a library
        star adds no names, so the locally defined ones stay listed."""
        return self._star_names(module_name, frozenset())[0] or frozenset()

    def star_unreadable(self, module_name: str) -> bool:
        """Whether ``from <module_name> import *`` binds names this tree cannot
        list: an ``__all__`` built any way but one literal, or a library star
        with no ``__all__``, in the module or in a local star it follows."""
        return not self._star_names(module_name, frozenset())[1]

    def opaque_local_star(self, module: SourceModule) -> ast.ImportFrom | None:
        """The last local ``from x import *`` in ``module`` whose names cannot be
        listed; ``None`` when every local star is readable."""
        for node in reversed(module.tree.body):
            if isinstance(node, ast.ImportFrom) and any(
                alias.name == "*" for alias in node.names
            ):
                source = self.absolute(module, node)
                if self.is_local(source) and self.star_unreadable(source):
                    return node
        return None

    def _star_names(
        self, module_name: str, seen: frozenset[str]
    ) -> tuple[frozenset[str] | None, bool]:
        """``star_exports`` and whether it is complete: ``None`` names for an
        ``__all__`` that cannot be read, a partial set when a library star
        supplies names this tree cannot list."""
        module = self.modules.get(module_name)
        if module is None or module_name in seen:
            return frozenset(), True
        touching = [
            node
            for node in module.tree.body
            if "__all__" in bound_names(node) | loaded_names(node)
        ]
        if touching:
            node = touching[0]
            if len(touching) > 1 or not isinstance(node, (ast.Assign, ast.AnnAssign)):
                return None, False
            try:
                listed = ast.literal_eval(node.value) if node.value else None
            except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
                return None, False
            if not isinstance(listed, (list, tuple)) or not all(
                isinstance(item, str) for item in cast("list[Any] | tuple[Any, ...]", listed)
            ):
                return None, False
            return frozenset(cast("list[str] | tuple[str, ...]", listed)), True
        names: set[str] = set()
        complete = True
        for node in module.tree.body:
            names |= bound_names(node)
            if isinstance(node, ast.ImportFrom) and any(
                alias.name == "*" for alias in node.names
            ):
                source = self.absolute(module, node)
                if not self.is_local(source):
                    complete = False
                    continue
                nested, nested_complete = self._star_names(source, seen | {module_name})
                if nested is None:
                    return None, False
                names |= nested
                complete = complete and nested_complete
        return frozenset(
            n for n in names if not n.startswith("_") and n != "*"
        ), complete

    def files(
        self,
        suffixes: tuple[str, ...],
        named: str | None = None,
        skipped: frozenset[str] = SKIPPED_DIRS,
    ) -> list[Path]:
        """Files under the root with one of ``suffixes``, shallowest first,
        outside the ``skipped`` folders."""
        if not self.root.is_dir() or self.root == Path("."):
            return []
        found: list[Path] = []
        for directory, subdirs, names in os.walk(self.root):
            subdirs[:] = sorted(
                d for d in subdirs if not d.startswith(".") and d not in skipped
            )
            found += [
                Path(directory) / name
                for name in names
                if name.endswith(suffixes) and (named is None or name == named)
            ]
        return sorted(found, key=lambda p: (len(p.relative_to(self.root).parts), p))


def switch_edits(
    module: SourceModule, call: ast.Call, switches: dict[str, str]
) -> list[SwitchEdit]:
    edits: list[SwitchEdit] = []
    for keyword in call.keywords:
        value = keyword.value
        off = switches.get(keyword.arg or "")
        if off is None or value.lineno != value.end_lineno:
            continue
        current = ast.get_source_segment(module.text, value) or ""
        if current in (off, "None") or current == "False":
            continue
        text = f"{module.relative}:{value.lineno} {keyword.arg}={current} -> {off}"
        edits.append((value.lineno, value.col_offset, value.end_col_offset, off, text))
    return edits
