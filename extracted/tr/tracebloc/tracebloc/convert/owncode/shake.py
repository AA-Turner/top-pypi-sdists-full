"""Ship only the code the model needs, as flat files, copied byte for byte.

Starting from the model class, the shaker follows the names each kept
definition reads, across the peer's local imports, and keeps exactly the
top-level statements that bind them. Kept definitions are copied line for line
from the peer's file. Three things change, each recorded:

* import lines, rewritten to the flat file names (``models/net.py`` becomes
  ``tb_src_models_net.py``) and cut to the names still used;
* an optional import of compiled GPU code inside ``try/except ImportError``,
  replaced by its fallback, so the standard path runs;
* a build-time weights download in a known backbone call, switched off because
  the checkpoint already holds those weights.
"""

from __future__ import annotations

import ast
import textwrap
from dataclasses import dataclass, field

from tracebloc.convert.interfaces import ConversionRefusedError, RefusalCause
from tracebloc.convert.owncode.import_check import judge_import
from tracebloc.convert.owncode.source_tree import (
    SourceModule,
    SourceTree,
    SwitchEdit,
    bound_names,
    dotted,
    loaded_names,
    statement_start,
    switch_edits,
    unbound_reads,
)

#: The prefix of every flat file made from one of the peer's modules.
FLAT_PREFIX = "tb_src_"

#: Exceptions whose handler makes an import optional.
IMPORT_ERRORS = ("ImportError", "ModuleNotFoundError", "Exception")

#: Keyword arguments that download a known backbone's weights, and the value
#: that switches the download off, per library.
DOWNLOAD_SWITCHES = {
    "timm.": {"pretrained": "False"},
    "torchvision.models.": {
        "pretrained": "False",
        "pretrained_backbone": "False",
        "weights": "None",
        "weights_backbone": "None",
    },
}

#: Calls that fetch a model or weights from a hub while the model is built.
HUB_FETCHES = ("from_pretrained", "hf_hub_download", "snapshot_download")


def flat_name(module: str) -> str:
    return FLAT_PREFIX + module.replace(".", "_")


@dataclass
class FlatModule:
    """One shipped file: its text, and the peer's line behind each of its lines."""

    source: SourceModule
    name: str
    text: str = ""
    origin: list[int] = field(default_factory=list[int])


@dataclass(frozen=True)
class Shaken:
    modules: tuple[FlatModule, ...]
    notes: tuple[str, ...]
    changed_arguments: tuple[str, ...]


class Shaker:
    """Collects what the model needs from ``tree``, then renders it flat."""

    def __init__(self, tree: SourceTree):
        self.tree = tree
        self.needed: dict[str, set[str]] = {}
        self.kept: dict[str, set[int]] = {}
        self.optional: dict[tuple[str, int], str] = {}
        self.notes: list[str] = []
        self.changes: list[str] = []

    def need(self, module_name: str, name: str) -> None:
        module = self.tree.modules.get(module_name)
        if module is None or name in self.needed.setdefault(module_name, set()):
            return
        self.needed[module_name].add(name)
        for index, stmt in enumerate(module.tree.body):
            if name in bound_names(stmt) and not _is_guard(stmt):
                self._keep(module, index)

    def _keep(self, module: SourceModule, index: int) -> None:
        kept = self.kept.setdefault(module.name, set())
        stmt = module.tree.body[index]
        if isinstance(stmt, ast.ImportFrom) and stmt.module == "__future__":
            kept.add(index)
            return
        if isinstance(stmt, (ast.Import, ast.ImportFrom)):
            # Each newly needed alias of an import already kept is followed too.
            kept.add(index)
            self._follow_import(module, stmt)
            return
        if index in kept:
            return
        kept.add(index)
        if isinstance(stmt, ast.Try) and self._optional_fallback(module, stmt):
            handler = self.optional[(module.name, stmt.lineno)]
            uses = loaded_names(ast.parse(handler))
        else:
            uses = loaded_names(stmt)
        top = set[str]().union(*(bound_names(s) for s in module.tree.body))
        for name in sorted(uses & top):
            self.need(module.name, name)
        self._refuse_local_star(module, stmt, uses - top)
        self._follow_attributes(module, stmt)

    def _follow_import(self, module: SourceModule, stmt: ast.stmt) -> None:
        needed = self.needed[module.name]
        if isinstance(stmt, ast.ImportFrom):
            source = self.tree.absolute(module, stmt)
            if not self.tree.is_local(source):
                return
            for name in (source, *(f"{source}.{a.name}" for a in stmt.names)):
                if name in self.tree.compiled:
                    raise ConversionRefusedError(
                        RefusalCause.COMPILED_CODE,
                        f"{module.relative}:{stmt.lineno} imports compiled code "
                        f"({self.tree.compiled[name]}), which cannot be uploaded "
                        "or scanned: use a pure Python version of that part",
                    )
            for alias in stmt.names:
                if alias.name == "*":
                    raise ConversionRefusedError(
                        RefusalCause.NO_SOURCE,
                        f"{module.relative}:{stmt.lineno} imports `*` from "
                        f"`{source}`; import the names the model uses instead",
                    )
                if (alias.asname or alias.name) in needed:
                    self._need_member(source, alias.name)
        elif isinstance(stmt, ast.Import):
            for alias in stmt.names:
                if self.tree.is_local(alias.name) and not alias.asname:
                    raise ConversionRefusedError(
                        RefusalCause.NO_SOURCE,
                        f"{module.relative}:{stmt.lineno} imports `{alias.name}` "
                        "without a name for it; write `from "
                        f"{alias.name.rpartition('.')[0] or alias.name} import ...`",
                    )

    def _refuse_local_star(
        self, module: SourceModule, stmt: ast.stmt, names: set[str]
    ) -> None:
        """A kept statement reading a name only a local ``import *`` supplies, or
        one a local star whose names cannot be listed may supply."""
        for name in sorted(names):
            star = self.tree.local_star(module, name)
            if star is not None:
                raise ConversionRefusedError(
                    RefusalCause.NO_SOURCE,
                    f"{module.relative}:{star.lineno} imports `*` from "
                    f"`{self.tree.absolute(module, star)}` and the model uses "
                    f"`{name}` from it; import the names the model uses instead",
                )
        opaque = self.tree.opaque_local_star(module)
        unbound = unbound_reads(stmt, names) if opaque else []
        if opaque is not None and unbound:
            raise ConversionRefusedError(
                RefusalCause.NO_SOURCE,
                f"{module.relative}:{opaque.lineno} imports `*` from "
                f"`{self.tree.absolute(module, opaque)}`, whose names cannot be "
                f"listed, and the model uses `{unbound[0]}`; import the names "
                "the model uses instead",
            )

    def _need_member(self, source: str, member: str) -> None:
        for name in (f"{source}.{member}", source):
            if name in self.tree.unreadable:
                raise ConversionRefusedError(
                    RefusalCause.NO_SOURCE,
                    f"the model needs {self.tree.unreadable[name]}, which cannot be "
                    "read as Python",
                )
        if f"{source}.{member}" in self.tree.modules:
            self.needed.setdefault(f"{source}.{member}", set())
            return
        found = self.tree.definition(source, member)
        target = found[0].name if found else source
        self.need(target, member)

    def _follow_attributes(self, module: SourceModule, stmt: ast.stmt) -> None:
        bindings = self.tree.bindings(module)
        for node in ast.walk(stmt):
            if not isinstance(node, ast.Attribute):
                continue
            parts = dotted(node)
            if not parts or parts[0] not in bindings:
                continue
            target = bindings[parts[0]]
            if target not in self.tree.modules or len(parts) < 2:
                continue
            self.need(module.name, parts[0])
            self.follow_chain(module, node.lineno, target, parts)

    def follow_chain(
        self, module: SourceModule, line: int, target: str, parts: list[str]
    ) -> None:
        """Need each link of ``alias.sub.Class``, read the way Python reads it.

        A link is first the name the current module's imports bind (``from .
        import encoder as enc``, ``from .vision import resnet``), then its own
        submodule. Every module link is needed as its package binds it, so the
        flat file carries the name; the chain ends on a member, needed as the
        module it is read from binds it.
        """
        for index, part in enumerate(parts[1:], 1):
            reached = ".".join(parts[: index + 1])
            bound = self.link(target, part)
            if bound is not None and bound in self.tree.modules:
                self.need(target, part)
                target = bound
                continue
            submodule = f"{target}.{part}"
            if submodule in self.tree.modules and bound is None:
                package = self.tree.modules[target]
                if not any(
                    part in bound_names(s) and not _is_guard(s)
                    for s in package.tree.body
                ):
                    raise self._unreachable(
                        module,
                        line,
                        reached,
                        f"a submodule `{target}` never imports",
                        f"write `from {target} import {part}`",
                    )
                self.need(target, part)
                target = submodule
                continue
            if index < len(parts) - 1:
                lacking = self.cannot_supply(target, part, parts[index + 1])
                if lacking is not None:
                    raise self._unreachable(
                        module,
                        line,
                        f"{reached}.{parts[index + 1]}",
                        f"`{target}.{part}` is a {lacking} with no "
                        f"`{parts[index + 1]}`",
                        "import what the model uses by name",
                    )
            # A value is needed and the chain stops here: the flat file carries
            # it, and the rest of the chain is read off it at run time.
            self.need(target, part)
            self._need_member(target, part)
            return

    def link(self, target: str, part: str) -> str | None:
        """What ``part`` means in module ``target`` when one of its imports binds
        it: the dotted name it is bound to."""
        return self.tree.bindings(self.tree.modules[target]).get(part)

    def cannot_supply(self, target: str, part: str, name: str) -> str | None:
        """The type of ``target.part`` when it is a literal that has no attribute
        ``name``, so the chain cannot go on; ``None`` whenever it may (a class, an
        object built at run time, anything outside the tree)."""
        found = self.tree.definition(target, part)
        if found is None or not isinstance(found[1], (ast.Assign, ast.AnnAssign)):
            return None
        if found[1].value is None:
            return None
        try:
            value = ast.literal_eval(found[1].value)
        except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
            return None
        return None if hasattr(value, name) else type(value).__name__

    @staticmethod
    def _unreachable(
        module: SourceModule, line: int, reached: str, why: str, fix: str
    ) -> ConversionRefusedError:
        return ConversionRefusedError(
            RefusalCause.NO_SOURCE,
            f"{module.relative}:{line} reaches `{reached}`, {why}, which a model "
            f"file cannot follow: {fix}",
        )

    def _optional_fallback(self, module: SourceModule, stmt: ast.Try) -> bool:
        key = (module.name, stmt.lineno)
        if key in self.optional:
            return True
        imports = [s for s in stmt.body if isinstance(s, (ast.Import, ast.ImportFrom))]
        plain = all(
            isinstance(s, (ast.Import, ast.ImportFrom, ast.Assign)) for s in stmt.body
        )
        catches = all(
            h.type is None or any(n in IMPORT_ERRORS for n in loaded_names(h.type))
            for h in stmt.handlers
        )
        if not imports or not catches or not plain:
            return False
        blocked = [
            name for name in self._imported(module, imports) if self._blocked(name)
        ]
        if not blocked or any(
            isinstance(n, ast.Raise) for h in stmt.handlers for n in ast.walk(h)
        ):
            return False
        lines = module.text.splitlines()
        body = stmt.handlers[0].body
        handler = textwrap.dedent(
            "\n".join(lines[body[0].lineno - 1 : body[-1].end_lineno])
        )
        self.optional[key] = handler
        self.notes.append(
            f"{module.relative}:{stmt.lineno} imports {blocked[0]} only if it is "
            "installed; it needs compiled GPU code, so the standard path is used"
        )
        return True

    def _imported(
        self, module: SourceModule, imports: list[ast.Import | ast.ImportFrom]
    ) -> list[str]:
        names: list[str] = []
        for stmt in imports:
            if isinstance(stmt, ast.ImportFrom):
                names.append(self.tree.absolute(module, stmt))
            else:
                names += [alias.name for alias in stmt.names]
        return names

    def _blocked(self, name: str, depth: int = 3) -> bool:
        """Whether importing ``name`` reaches code training cannot run."""
        if not self.tree.is_local(name):
            return judge_import(name, self.tree.is_local) is not None
        module = self.tree.modules.get(name)
        if name in self.tree.compiled:
            return True
        if module is None or depth == 0:
            return False
        for node in ast.walk(module.tree):
            if isinstance(node, ast.Import):
                if any(self._blocked(a.name, depth - 1) for a in node.names):
                    return True
            elif isinstance(node, ast.ImportFrom):
                if self._blocked(self.tree.absolute(module, node), depth - 1):
                    return True
        return False

    def render(self) -> Shaken:
        order = [n for n in sorted(self.tree.modules) if self.kept.get(n)]
        flats = tuple(self._render(self.tree.modules[n]) for n in order)
        return Shaken(flats, tuple(self.notes), tuple(self.changes))

    def _render(self, module: SourceModule) -> FlatModule:
        flat = FlatModule(module, flat_name(module.name))
        lines = self._switch_downloads(module)
        pieces: list[tuple[str, int, bool]] = []
        for index, stmt in enumerate(module.tree.body):
            if index not in self.kept[module.name]:
                continue
            key = (module.name, stmt.lineno)
            if key in self.optional:
                pieces.append((self.optional[key], stmt.lineno, False))
            elif isinstance(stmt, (ast.Import, ast.ImportFrom)):
                text = self._import_text(module, stmt)
                if text:
                    pieces.append((text, stmt.lineno, False))
            else:
                start = statement_start(stmt)
                segment = "\n".join(lines[start - 1 : stmt.end_lineno])
                pieces.append((segment, start, True))
        for number, (text, start, verbatim) in enumerate(pieces):
            if number:
                gap = 2 if verbatim or pieces[number - 1][2] else 0
                flat.text += "\n" * gap
                flat.origin += [start] * gap
            flat.text += text + "\n"
            count = text.count("\n") + 1
            flat.origin += [start + i if verbatim else start for i in range(count)]
        return flat

    def _import_text(
        self, module: SourceModule, stmt: ast.Import | ast.ImportFrom
    ) -> str:
        needed = self.needed.get(module.name, set())
        is_future = isinstance(stmt, ast.ImportFrom) and stmt.module == "__future__"
        is_future = is_future or _library_star(stmt)
        kept = [
            a
            for a in stmt.names
            if is_future or (a.asname or a.name.split(".")[0]) in needed
        ]
        if not kept:
            return ""
        if isinstance(stmt, ast.Import):
            out: list[str] = []
            for alias in kept:
                if self.tree.is_local(alias.name):
                    out.append(f"import {flat_name(alias.name)} as {alias.asname}")
                else:
                    out.append(ast.unparse(ast.Import(names=[alias])))
            return "\n".join(out)
        source = self.tree.absolute(module, stmt)
        if not self.tree.is_local(source):
            if len(kept) == len(stmt.names) and not stmt.level:
                return ast.get_source_segment(module.text, stmt) or ast.unparse(stmt)
            return ast.unparse(ast.ImportFrom(module=source, names=kept, level=0))
        out = []
        for alias in kept:
            bound = alias.asname or alias.name
            submodule = f"{source}.{alias.name}"
            if submodule in self.tree.modules:
                if self.kept.get(submodule):
                    out.append(f"import {flat_name(submodule)} as {bound}")
                continue
            found = self.tree.definition(source, alias.name)
            owner = found[0].name if found else source
            suffix = f" as {bound}" if bound != alias.name else ""
            out.append(f"from {flat_name(owner)} import {alias.name}{suffix}")
        return "\n".join(out)

    def _switch_downloads(self, module: SourceModule) -> list[str]:
        lines = module.text.splitlines()
        edits: list[SwitchEdit] = []
        kept = [module.tree.body[i] for i in sorted(self.kept[module.name])]
        for stmt in kept:
            for node in ast.walk(stmt):
                if not isinstance(node, ast.Call):
                    continue
                name = self.tree.qualify(module, node.func) or ".".join(
                    dotted(node.func) or []
                )
                if name.split(".")[-1] in HUB_FETCHES or name.startswith("torch.hub."):
                    raise ConversionRefusedError(
                        RefusalCause.MISSING_PART,
                        f"{module.relative}:{node.lineno} calls `{name}`, which "
                        "downloads while the model is built and training never "
                        "downloads: save those weights into your checkpoint and "
                        "build the part from its config",
                    )
                for library, switches in DOWNLOAD_SWITCHES.items():
                    if name.startswith(library):
                        edits += switch_edits(module, node, switches)
        for line, start, end, value, text in sorted(edits, reverse=True):
            lines[line - 1] = lines[line - 1][:start] + value + lines[line - 1][end:]
            self.changes.append(text)
        return lines


def _is_guard(stmt: ast.stmt) -> bool:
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


def _library_star(stmt: ast.stmt) -> bool:
    """An absolute ``from x import *``."""
    return (
        isinstance(stmt, ast.ImportFrom)
        and not stmt.level
        and any(alias.name == "*" for alias in stmt.names)
    )


def shake(tree: SourceTree, roots: list[tuple[str, str]]) -> Shaken:
    """The flat files that ``roots`` (``(module, name)`` pairs) need."""
    shaker = Shaker(tree)
    for module_name, name in roots:
        shaker.need(module_name, name)
    for module_name in list(shaker.kept):
        module = tree.modules[module_name]
        for index, stmt in enumerate(module.tree.body):
            if not isinstance(stmt, ast.ImportFrom):
                continue
            future = stmt.module == "__future__"
            star = _library_star(stmt) and not tree.is_local(stmt.module or "")
            if future or star:
                shaker.kept[module_name].add(index)
    return shaker.render()
