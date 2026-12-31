"""A live model object from the peer's notebook: ``upload_model(model)``.

The class's source is read with ``inspect`` and the code objects of its
methods, so a class typed into a notebook cell works as well as one imported
from a file. The globals it reads are captured the same way: the notebook's
own classes and functions as source, library ones as imports, plain values as
literals. Constructor values come from the object's own record first
(``hparams``, then the attributes it keeps), then the files beside it; the
weights are its ``state_dict()``. The object is the oracle the check compares
against, exactly.
"""

from __future__ import annotations

import ast
import dataclasses
import inspect
import linecache
import symtable
import sys
import textwrap
from pathlib import Path
from typing import Any, Callable, Mapping, cast

from tracebloc.convert.interfaces import (
    ConversionInput,
    ConversionRefusedError,
    Proof,
    Provenance,
    Recognition,
    RefusalCause,
    SourcedValue,
    ValueSource,
)
from tracebloc.convert.literals import as_source
from tracebloc.convert.owncode import arguments as args
from tracebloc.convert.owncode import remote
from tracebloc.convert.owncode.assemble import FAMILY
from tracebloc.convert.owncode.model_class import ClassIndex
from tracebloc.convert.owncode.repo import class_methods, class_state
from tracebloc.convert.owncode.source_tree import SourceTree
from tracebloc.convert.training_versions import refuse_code_failure
from tracebloc.utils.constants import Framework

#: The file a notebook's captured code is shipped from, and named by in messages.
NOTEBOOK_FILE = "notebook.py"

#: Packages whose classes a family converts; a live object of one is not own code.
LIBRARY_ROOTS = ("torch", "torchvision", "timm", "transformers")

_LITERAL = (int, float, str, bool, type(None))


def _refuse(why: str) -> ConversionRefusedError:
    return ConversionRefusedError(
        RefusalCause.NO_SOURCE,
        f"the object passed to upload_model {why}; pass a torch.nn.Module whose "
        "class is defined in your code or notebook",
    )


def _is_literal(value: Any) -> bool:
    if isinstance(value, (list, tuple)):
        return all(_is_literal(v) for v in cast("list[Any] | tuple[Any, ...]", value))
    if isinstance(value, dict):
        items = cast("dict[Any, Any]", value).items()
        return all(isinstance(k, str) and _is_literal(v) for k, v in items)
    return isinstance(value, _LITERAL)


def _functions(obj: Any) -> list[Any]:
    if inspect.isfunction(obj):
        return [obj]
    found: list[Any] = []
    # vars() of an Any matches two overloads, so pyright cannot pick a type.
    for value in cast("dict[str, Any]", vars(obj)).values():
        if isinstance(value, (staticmethod, classmethod)):
            bound = cast("staticmethod[..., Any] | classmethod[Any, ..., Any]", value)
            value = bound.__func__
        elif isinstance(value, property):
            value = value.fget
        if inspect.isfunction(value):
            found.append(value)
    return found


def source_of(obj: Any) -> str:
    """The source of a class or function, from a file or a notebook cell."""
    try:
        return textwrap.dedent(inspect.getsource(obj))
    except (OSError, TypeError):
        pass
    for function in _functions(obj):
        code = function.__code__
        lines = linecache.getlines(code.co_filename)
        if not lines:
            continue
        for node in ast.walk(ast.parse("".join(lines))):
            if (
                isinstance(node, (ast.ClassDef, ast.FunctionDef))
                and node.name == obj.__name__
                and node.lineno <= code.co_firstlineno <= (node.end_lineno or 0)
            ):
                start = min([node.lineno, *(d.lineno for d in node.decorator_list)])
                return textwrap.dedent("".join(lines[start - 1 : node.end_lineno]))
    raise _refuse(f"has a class, {obj.__name__}, whose source cannot be read")


def free_globals(source: str) -> set[str]:
    """The global names ``source`` reads, from the compiler's own symbol table."""
    names: set[str] = set()
    pending = [symtable.symtable(source, "<captured>", "exec")]
    while pending:
        table = pending.pop()
        for symbol in table.get_symbols():
            if symbol.is_referenced() and (
                symbol.is_global()
                or (table.get_type() == "module" and not symbol.is_assigned())
            ):
                names.add(symbol.get_name())
        pending.extend(table.get_children())
    return names


def _import_line(name: str, value: Any) -> str:
    if inspect.ismodule(value):
        full = value.__name__
        parent, _, last = full.rpartition(".")
        if full == name:
            return f"import {full}"
        if parent and last == name:
            return f"from {parent} import {last}"
        return f"import {full} as {name}"
    owner = value.__module__
    parts = owner.split(".")
    for end in range(1, len(parts) + 1):
        candidate = ".".join(parts[:end])
        if vars(sys.modules.get(candidate, object)).get(value.__name__) is value:
            owner = candidate
            break
    suffix = f" as {name}" if name != value.__name__ else ""
    return f"from {owner} import {value.__name__}{suffix}"


class _Capture:
    """The code a notebook class needs, read from the notebook's globals."""

    def __init__(self, namespace: Mapping[str, Any], module: str):
        self.namespace = namespace
        self.module = module
        self.imports: dict[str, str] = {}
        self.constants: dict[str, str] = {}
        self.definitions: list[str] = []
        self.seen: set[str] = set()

    def capture(self, obj: Any) -> None:
        if obj.__name__ in self.seen:
            return
        self.seen.add(obj.__name__)
        source = source_of(obj)
        for name in sorted(free_globals(source)):
            if name not in self.namespace or name.startswith("__"):
                continue
            self._dependency(name, self.namespace[name])
        self.definitions.append(source)

    def _dependency(self, name: str, value: Any) -> None:
        if inspect.ismodule(value):
            self.imports[name] = _import_line(name, value)
        elif inspect.isclass(value) or inspect.isfunction(value):
            if value.__module__ == self.module:
                self.capture(value)
            else:
                self.imports[name] = _import_line(name, value)
        elif _is_literal(value):
            self.constants[name] = f"{name} = {as_source(value)!r}"
        else:
            raise _refuse(
                f"uses `{name}`, a {type(value).__name__} from the notebook that "
                "cannot be written as code; build it inside the class instead"
            )

    def text(self) -> str:
        head = "\n".join([*sorted(self.imports.values()), *self.constants.values()])
        return head + "\n\n\n" + "\n\n\n".join(self.definitions)


def _model_of(obj: Any) -> tuple[Any, Mapping[str, Any], list[str]]:
    """The model a live object is, and the hyper-parameters it records.

    A Lightning module is a training wrapper: the model is the one child of it
    defined outside the libraries.
    """
    hyper: Mapping[str, Any] = (
        obj.hparams if isinstance(getattr(obj, "hparams", None), Mapping) else {}
    )
    names = [c.__name__ for c in type(obj).__mro__]
    if "LightningModule" not in names:
        return obj, dict(hyper), []
    children = [
        (name, child)
        for name, child in obj.named_children()
        if type(child).__module__.split(".")[0] not in LIBRARY_ROOTS
    ]
    if len(children) != 1:
        raise _refuse("is a Lightning module that does not hold exactly one model")
    name, child = children[0]
    return child, dict(hyper), [f"the model is the Lightning module's `{name}`"]


def _known(
    obj: Any, hyper: Mapping[str, Any], params: list[args.Parameter]
) -> dict[str, SourcedValue]:
    known: dict[str, SourcedValue] = {}
    attributes = cast("dict[str, Any]", vars(obj))
    for param in params:
        if param.name in hyper and _is_literal(hyper[param.name]):
            detail = Provenance(ValueSource.MODEL, "the object's hparams")
            known[param.name] = SourcedValue(hyper[param.name], detail)
        elif param.name in attributes and _is_literal(attributes[param.name]):
            detail = Provenance(
                ValueSource.MODEL, f"the object's `{param.name}` attribute"
            )
            known[param.name] = SourcedValue(attributes[param.name], detail)
    return known


#: Folder names an installed distribution lives under.
INSTALLED_DIRS = ("site-packages", "dist-packages")


def installed(file: Path) -> bool:
    """Whether ``file`` belongs to an installed package rather than the peer's code."""
    resolved = file.resolve()
    if any(part in INSTALLED_DIRS for part in resolved.parts):
        return True
    prefixes = {sys.prefix, sys.base_prefix, sys.exec_prefix}
    return any(resolved.is_relative_to(Path(p).resolve()) for p in prefixes)


def defining_file(cls: type, module: Any) -> Path | None:
    """The ``.py`` file that defines ``cls``; ``None`` for a notebook cell.

    A script run as ``__main__`` counts: its methods' code names the same file
    as ``__main__.__file__``.
    """
    file = getattr(module, "__file__", None)
    if not file or not str(file).endswith(".py") or not Path(file).is_file():
        return None
    if cls.__module__ != "__main__":
        return Path(file)
    same = Path(file).resolve()
    for function in _functions(cls):
        if Path(function.__code__.co_filename).resolve() == same:
            return same
    return None


def _module_name(file: Path, root: Path) -> str:
    parts = list(file.relative_to(root).with_suffix("").parts)
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def _package_root(path: Path) -> Path:
    root = path.parent
    while (root / "__init__.py").is_file():
        root = root.parent
    return root


def _reading(call: Callable[[], Any]) -> Any:
    """``call``'s result: it runs the peer's object, so its error is a refusal.
    Running out of memory here is this machine's, not the code's."""
    try:
        return call()
    except (ConversionRefusedError, MemoryError):
        raise
    except Exception as error:
        what = "reading the object passed to upload_model"
        raise refuse_code_failure(what, error) from error


def recognise(source: ConversionInput) -> Recognition | None:
    torch = sys.modules.get("torch")
    obj = source.live_object
    if torch is None or not isinstance(obj, torch.nn.Module):
        return None
    model, hyper, notes = _reading(lambda: _model_of(obj))
    cls = cast("type[Any]", type(model))
    module = sys.modules.get(cls.__module__)
    file = getattr(module, "__file__", None)
    if file and installed(Path(file)):
        raise _refuse(f"is {cls.__module__}.{cls.__name__}, a library class")
    weights = _reading(lambda: dict(model.state_dict()))
    if cls.__module__.startswith("transformers_modules.") and file:
        config = _reading(lambda: model.config.to_dict())
        found = remote.recognise_parts(source, Path(file).parent, config, weights, None)
        state = {**found.state, "live_object": model, "proof": Proof.EXACT}
        return dataclasses.replace(found, state=state)
    if cls.__module__.split(".")[0] in LIBRARY_ROOTS:
        raise _refuse(f"is {cls.__module__}.{cls.__name__}, a library class")
    source_file = defining_file(cls, module)
    if source_file is not None:
        root = _package_root(source_file)
        tree = SourceTree(root)
        detail = source_file.relative_to(root).as_posix()
        key = f"{_module_name(source_file, root)}.{cls.__name__}"
    else:
        capture = _Capture(vars(module) if module else {}, cls.__module__)
        capture.capture(cls)
        tree = SourceTree.from_text({NOTEBOOK_FILE: capture.text()})
        detail = "the notebook"
        key = f"notebook.{cls.__name__}"
    index = ClassIndex(tree)
    if key not in index.classes:
        raise _refuse(f"has a class, {cls.__name__}, that its source does not define")
    index.models.add(key)
    params = args.parameters(class_methods(index, key).get("__init__"))
    sources = args.Sources(tree, {}, detail)
    state = class_state(
        tree,
        index,
        key,
        sources,
        weights=weights,
        found={},
        notes=[*notes, *sources.notes],
        stem=cls.__name__.lower(),
        known=_known(model, hyper, params),
        proof=Proof.EXACT,
    )
    state["live_object"] = model
    state["entry_detail"] = detail
    return Recognition(
        family=FAMILY,
        source=source,
        framework=Framework.PYTORCH,
        values={
            "model_class": SourcedValue(
                cls.__name__,
                Provenance(ValueSource.MODEL, f"the live object ({detail})"),
            )
        },
        state=state,
    )
