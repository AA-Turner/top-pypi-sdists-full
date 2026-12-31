"""The model's constructor values, read from the peer's files in a fixed order.

Each value comes from the first of these that has it:

1. the checkpoint's saved hyper-parameters;
2. a YAML or JSON config in the repo, by a key matching the parameter; it
   replaces a constructor's default only when the code reads that file;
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
from tracebloc.convert.owncode.config_reads import ConfigReads
from tracebloc.convert.owncode.source_tree import SourceTree, dotted
from tracebloc.convert.owncode.recording import reads_recording
from tracebloc.convert.owncode.stored import stored_parameters, targets_of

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
        self.unread: set[str] = set()  # the configs no code in the tree reads
        configs = ConfigReads(tree)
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
                if not configs.reads(detail):
                    self.unread.add(detail)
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

    def replacing(self, name: str) -> tuple[SourcedValue | None, list[SourcedValue]]:
        """The value that replaces ``name``'s default, from the first source that
        may, and the values passed over before it: a config no code reads says
        nothing about the model."""
        unread: list[SourcedValue] = []
        for provenance, found in self.ordered:
            unique, value = _unique(found, name)
            if unique and provenance.detail not in self.unread:
                return SourcedValue(value, provenance), unread
            if unique:
                unread.append(SourcedValue(value, provenance))
        return None, unread


def _argparse_defaults(path: Path) -> dict[str, tuple[Any, int]]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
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


def _final_linear_out(value: ast.expr) -> ast.expr | None:
    """The ``out_features`` of the ``Linear`` that ``value`` ends in: the call
    itself, or the last argument of a ``Sequential``. Any other call (a block
    with an inner ``Linear``, a factory) ends in no ``Linear`` the code can see."""
    if not isinstance(value, ast.Call):
        return None
    parts = dotted(value.func)
    if parts and parts[-1] == "Sequential":
        return _final_linear_out(value.args[-1]) if value.args else None
    if not parts or parts[-1] != "Linear":
        return None
    keywords = {k.arg: k.value for k in value.keywords if k.arg}
    out = keywords.get("out_features")
    if out is None and len(value.args) > 1:
        out = value.args[1]
    return out


def head_layers(
    init: ast.FunctionDef | None, methods: Mapping[str, ast.FunctionDef] | None = None
) -> dict[str, str]:
    """``self.<layer>`` to the constructor parameter that sets the
    ``out_features`` of the ``Linear`` it ends in, for each layer ``__init__``
    builds so, directly or through ``self.<attr>`` it stores the parameter in
    (:func:`stored_parameters`). A layer replaced inside another is named by its
    module path (``net.fc``), until the outer one is bound again. The last top-level
    binding decides, and so does every branch binding after it, since either can be
    the one that ran: a layer they size with different parameters, or one that
    builds no ``Linear``, is no head."""
    if init is None:
        return {}
    names = {p.name for p in parameters(init)}
    stored = stored_parameters(init, names, methods or {})
    top = {id(n) for n in init.body}
    bound: dict[str, list[str | None]] = {}
    binding = (ast.Assign, ast.AnnAssign, ast.AugAssign)
    nodes = sorted(
        (
            n
            for n in ast.walk(init)
            if isinstance(n, binding) and not (isinstance(n, ast.AnnAssign) and n.value is None)
        ),
        key=lambda n: (n.lineno, n.col_offset),
    )
    for node in nodes:
        if isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        else:
            targets, value = [node.target], getattr(node, "value", None)
        out = _final_linear_out(value) if value is not None else None
        sizing = out.id if isinstance(out, ast.Name) and out.id in names else None
        if sizing is None and out is not None:
            parts = dotted(out)
            own = parts and len(parts) == 2 and parts[0] == "self"
            entry = stored.get(parts[1]) if own else None  # type: ignore[index]
            if entry is not None and entry[1] < (node.lineno, node.col_offset):
                sizing = entry[0]  # the store ran before this layer was built
        for target in targets:
            single = not isinstance(target, (ast.Tuple, ast.List, ast.Starred))
            for leaf in _leaves(target):
                path = _layer_path(leaf)
                if path is None:
                    continue
                layer = sizing if single else None
                inner = [k for k in bound if k.startswith(f"{path}.")]
                if id(node) in top:
                    bound[path] = [layer]
                    for key in inner:  # the layers of the module this one replaced
                        del bound[key]
                else:
                    bound.setdefault(path, []).append(layer)
                    for key in inner:
                        bound[key].append(None)
    return {
        layer: sizes[0]
        for layer, sizes in bound.items()
        if sizes[0] is not None and all(s == sizes[0] for s in sizes)
    }


def _layer_path(target: ast.expr) -> str | None:
    """The module path under ``self`` that ``target`` replaces: ``net.fc`` for
    ``self.net.fc``, ``net.classifier.6`` for ``self.net.classifier[6]``. ``[-1]``
    is the container's own path, since the container's last weight is that layer's.
    ``None`` for any other index, or a target not rooted at ``self``."""
    parts: list[str] = []
    node = target
    while isinstance(node, (ast.Attribute, ast.Subscript)):
        if isinstance(node, ast.Attribute):
            parts.append(node.attr)
        else:
            try:
                index = ast.literal_eval(node.slice)
            except _NOT_LITERAL:
                return None
            if type(index) is not int or index < -1 or (index == -1 and node is not target):
                return None
            if index >= 0:
                parts.append(str(index))
        node = node.value
    if not (parts and isinstance(node, ast.Name) and node.id == "self"):
        return None
    return ".".join(reversed(parts))


def _leaves(target: ast.expr) -> list[ast.expr]:
    """The names and attributes a target binds, unpacking tuples, lists and stars."""
    if isinstance(target, (ast.Tuple, ast.List)):
        return [leaf for item in target.elts for leaf in _leaves(item)]
    if isinstance(target, ast.Starred):
        return _leaves(target.value)
    return [target]


def class_count_parameter(
    init: ast.FunctionDef | None,
    returned: tuple[str, ...],
    methods: Mapping[str, ast.FunctionDef] | None = None,
) -> tuple[str | None, str | None]:
    """The constructor parameter that sets the class count, whatever it is
    called, and the layer it sizes when that layer is known.

    A conventional name (:data:`CLASS_COUNT_PARAMETERS`) first; otherwise the
    parameter that sizes the one layer ``forward`` returns. A ``Linear`` that
    ``forward`` does not return is never taken for the head. One replaced inside
    the returned layer (``self.net.fc``) counts for a conventional name only: any
    other parameter there may be a width in the middle of ``self.net``.
    """
    names = [p.name for p in parameters(init)]
    heads = head_layers(init, methods)
    named = next((p for p in CLASS_COUNT_PARAMETERS if p in names), None)
    if named is not None:
        sized = [k for k, v in heads.items() if v == named]
        # With a known return, a layer it does not return is no head.
        picked = [k for k in sized if k in returned]
        picked = picked or [k for k in sized if k.split(".")[0] in returned]
        picked = picked or ([] if returned else sized)
        return named, picked[0] if picked else None
    if len(returned) == 1 and returned[0] in heads:
        sizing = heads[returned[0]]
        if _sizes_only(init, sizing, returned[0], methods or {}):
            return sizing, returned[0]
    return None, None


#: Calls that only report a value: reading the count there shares no width.
_REPORTING = {"print", "warn", "debug", "info", "warning", "error", "exception", "critical", "log"}


def _reads(node: ast.AST, name: str) -> bool:
    return any(isinstance(n, ast.Name) and n.id == name for n in ast.walk(node))


def _sizes_only(
    init: ast.FunctionDef | None,
    name: str,
    layer: str,
    methods: Mapping[str, ast.FunctionDef],
) -> bool:
    """Whether ``name`` sets only ``layer``'s width: nothing else in ``__init__``
    is built from it, so it is no width shared with other layers. A guard, an
    assertion or a log reads it and shares nothing; ``self.n = name`` only records
    it, unless ``__init__`` or a method it calls reads it back (see
    :func:`~tracebloc.convert.owncode.recording.reads_recording`)."""
    if init is None:
        return False
    reporting: set[int] = set()
    for node in ast.walk(init):
        if isinstance(node, (ast.Assert, ast.Raise)) or (
            isinstance(node, ast.Call) and (dotted(node.func) or [""])[-1] in _REPORTING
        ):
            reporting.update(id(n) for n in ast.walk(node))
    recorded: set[tuple[str, ...]] = set()
    assigned: set[int] = set()
    for node in ast.walk(init):
        if isinstance(node, ast.AugAssign) and (
            _reads(node.value, name) or _reads(node.target, name)
        ):
            return False  # ``other += name`` or ``name += 1``: shared or changed
        if isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets, value = [node.target], node.value
        else:
            continue
        assigned.update(id(n) for n in ast.walk(value))
        uses = [n for n in ast.walk(value) if isinstance(n, ast.Name) and n.id == name]
        if not uses:
            continue
        parts = [dotted(t) for t in targets]
        if isinstance(value, ast.Name) and all(
            p and len(p) > 1 and p[0] == "self" for p in parts
        ):
            recorded.update(tuple(p) for p in parts if p)
            continue  # ``self.n = name`` records it; ``cfg.n = name`` may share it
        if len(uses) == 1 and all(p == ["self", layer] for p in parts):
            continue  # the head, built the same way on any branch
        return False
    for node in ast.walk(init):
        if id(node) in reporting:
            continue
        # a call outside an assignment (``self.blocks.append(nn.Linear(n, 4))``)
        if isinstance(node, ast.Call) and id(node) not in assigned and _reads(node, name):
            return False
    heads = [
        (n.value, out)
        for n in ast.walk(init)
        if isinstance(n, (ast.Assign, ast.AnnAssign))
        and n.value is not None
        and all(dotted(t) == ["self", layer] for t in targets_of(n))
        and (out := _final_linear_out(n.value)) is not None
        and tuple(dotted(out) or ()) in recorded
    ]
    if any(_reads(value, name) for value, _ in heads):
        return False  # the output is the stored count: a direct read is another width
    head_reads = {
        id(n)
        for _, out in heads
        if isinstance(out, ast.Attribute) and len(dotted(out) or ()) == 2
        for n in (out, out.value)
    }
    return not recorded or not reads_recording(init, recorded, methods, head_reads)
