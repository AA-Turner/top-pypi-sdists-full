"""The model's constructor values, read from the peer's files in a fixed order.

Each value comes from the first of these that has it:

1. the checkpoint's saved hyper-parameters;
2. a YAML or JSON config in the repo, by a key matching the parameter;
3. ``train.py``'s argparse defaults, read with ``ast`` and never run;
4. the constructor's own default.

The checkpoint's strict load proves what these sources say.
"""

from __future__ import annotations

import ast
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, cast

from tracebloc.convert.interfaces import Provenance, SourcedValue, ValueSource
from tracebloc.convert.owncode.source_tree import SourceTree, dotted

#: Constructor parameters that set the number of classes.
CLASS_COUNT_PARAMETERS = (
    "num_classes",
    "n_classes",
    "nb_classes",
    "num_labels",
    "output_classes",
    "out_classes",
)

#: Config keys and argparse options that give the input image's side.
IMAGE_SIZE_KEYS = ("img_size", "image_size", "input_size", "resolution", "crop_size")

#: Transforms whose first argument is the input image's side.
RESIZE_CALLS = ("Resize", "RandomResizedCrop", "CenterCrop", "RandomCrop")

#: Config files larger than this are data, not configuration.
CONFIG_BYTES = 1_000_000

_LITERAL = (int, float, str, bool, type(None))

#: What ``ast.literal_eval`` raises on a node that is not a literal: a
#: ``ValueError`` for a name or a call, a ``TypeError`` for a dict or set
#: literal with an unhashable key (``{[1]: 2}``), which parses but cannot be
#: built, and the rest for a literal too deep or too big to build. The same
#: set ``source_tree`` and ``shake`` catch around their own ``literal_eval``.
_NOT_LITERAL = (ValueError, TypeError, SyntaxError, MemoryError, RecursionError)


@dataclass(frozen=True)
class Parameter:
    name: str
    default: ast.expr | None
    required: bool


def parameters(init: ast.FunctionDef | None) -> list[Parameter]:
    """The constructor's named parameters, ``self`` and ``*args`` left out."""
    if init is None:
        return []
    args = init.args
    positional = [*args.posonlyargs, *args.args][1:]
    defaults = [None] * (len(positional) - len(args.defaults)) + list(args.defaults)
    found = [Parameter(a.arg, d, d is None) for a, d in zip(positional, defaults, strict=True)]
    found += [
        Parameter(a.arg, d, d is None)
        for a, d in zip(args.kwonlyargs, args.kw_defaults, strict=True)
    ]
    return found


def _literal(value: Any) -> bool:
    if isinstance(value, (list, tuple)):
        return all(_literal(v) for v in cast("list[Any] | tuple[Any, ...]", value))
    return isinstance(value, _LITERAL)


def _flatten(document: Any, found: dict[str, list[Any]]) -> None:
    if isinstance(document, Mapping):
        for key, value in cast("Mapping[Any, Any]", document).items():
            if isinstance(value, Mapping):
                _flatten(value, found)
            elif isinstance(key, str) and _literal(value):
                found.setdefault(key, []).append(value)


def _unique(found: dict[str, list[Any]], name: str) -> tuple[bool, Any]:
    values = found.get(name, [])
    distinct = {json.dumps(v, sort_keys=True) for v in values}
    return (len(distinct) == 1, values[0] if values else None)


class Sources:
    """The ordered sources of constructor values in one tree."""

    def __init__(
        self, tree: SourceTree, hyper_parameters: Mapping[str, Any], label: str
    ):
        self.notes: list[str] = []
        self.ordered: list[tuple[Provenance, dict[str, list[Any]]]] = []
        if hyper_parameters:
            found: dict[str, list[Any]] = {}
            _flatten(hyper_parameters, found)
            detail = f"{label} hyper_parameters"
            self.ordered.append((Provenance(ValueSource.MODEL, detail), found))
        for path in tree.files((".yaml", ".yml", ".json")):
            document = self._config(path)
            if document is not None:
                found = {}
                _flatten(document, found)
                detail = path.relative_to(tree.root).as_posix()
                self.ordered.append((Provenance(ValueSource.REPO_FILE, detail), found))
        for path in tree.files((".py",), named="train.py"):
            for name, (value, line) in _argparse_defaults(path).items():
                detail = f"{path.relative_to(tree.root).as_posix()}:{line}"
                self.ordered.append(
                    (Provenance(ValueSource.REPO_FILE, detail), {name: [value]})
                )

    def _config(self, path: Path) -> Any:
        if path.stat().st_size > CONFIG_BYTES or path.name.startswith("tokenizer"):
            return None
        text = path.read_text(encoding="utf-8", errors="replace")
        if path.suffix == ".json":
            try:
                return json.loads(text)
            except ValueError:
                return None
        try:
            import yaml  # type: ignore[import-untyped]
        except ImportError:
            self.notes.append(f"{path.name} not read: PyYAML is not installed")
            return None
        try:
            return yaml.safe_load(text)
        except yaml.YAMLError:
            return None

    def first(self, names: Iterable[str]) -> SourcedValue | None:
        """The value of the first of ``names`` the first source holds unambiguously."""
        for provenance, found in self.ordered:
            for name in names:
                unique, value = _unique(found, name)
                if unique:
                    return SourcedValue(value, provenance)
        return None


def _argparse_defaults(path: Path) -> dict[str, tuple[Any, int]]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeDecodeError):
        return {}
    found: dict[str, tuple[Any, int]] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        parts = dotted(node.func)
        if not parts:
            continue
        keywords = {k.arg: k.value for k in node.keywords if k.arg}
        if parts[-1] == "set_defaults":
            for name, value in keywords.items():
                _put(found, name, value, None, node.lineno)
        elif parts[-1] == "add_argument" and "default" in keywords:
            options = [
                a.value
                for a in node.args
                if isinstance(a, ast.Constant) and isinstance(a.value, str)
            ]
            dest = keywords.get("dest")
            if isinstance(dest, ast.Constant) and isinstance(dest.value, str):
                name = dest.value
            else:
                long = [o for o in options if o.startswith("--")] or options
                if not long:
                    continue
                name = long[0].lstrip("-").replace("-", "_")
            _put(found, name, keywords["default"], keywords.get("type"), node.lineno)
    return found


_CONVERTERS: dict[str, Callable[[str], Any]] = {"int": int, "float": float}


def _put(
    found: dict[str, tuple[Any, int]],
    name: str,
    node: ast.expr,
    kind: ast.expr | None,
    line: int,
) -> None:
    try:
        value = ast.literal_eval(node)
    except _NOT_LITERAL:
        return
    convert = _CONVERTERS.get(kind.id) if isinstance(kind, ast.Name) else None
    if convert is not None and isinstance(value, str):
        try:
            value = convert(value)
        except ValueError:
            return
    if _literal(value):
        found.setdefault(name, (value, line))


def default_value(parameter: Parameter) -> tuple[bool, Any]:
    if parameter.default is None:
        return False, None
    try:
        return True, ast.literal_eval(parameter.default)
    except _NOT_LITERAL:
        return False, None


def image_size(tree: SourceTree, sources: Sources) -> SourcedValue | None:
    """The input image's side, from a config or argparse key, then a resize call."""
    found = sources.first(IMAGE_SIZE_KEYS)
    if found is not None:
        side = _side(found.value)
        if side is not None:
            return SourcedValue(side, found.provenance)
    for module in sorted(tree.modules.values(), key=lambda m: m.relative):
        for node in ast.walk(module.tree):
            if not isinstance(node, ast.Call):
                continue
            parts = dotted(node.func)
            if parts and parts[-1] in RESIZE_CALLS and node.args:
                try:
                    side = _side(ast.literal_eval(node.args[0]))
                except _NOT_LITERAL:
                    continue
                if side is not None:
                    detail = f"{module.relative}:{node.lineno}"
                    return SourcedValue(side, Provenance(ValueSource.REPO_FILE, detail))
    return None


def _side(value: Any) -> int | None:
    if isinstance(value, (list, tuple)) and value:
        value = max(cast("list[Any] | tuple[Any, ...]", value))
    return value if isinstance(value, int) and not isinstance(value, bool) else None
