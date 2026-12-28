"""Recognise the peer's own repo, folder, ``.zip`` or ``.py`` without running it.

Reads the source with ``ast``, the configs as data and the checkpoint with
``weights_only=True``; nothing of the peer's is imported. What it finds goes
into the recognition's ``state`` for :func:`assemble.build`.
"""

from __future__ import annotations

import ast
import atexit
import json
import shutil
import tempfile
import zipfile
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any, cast

from tracebloc.convert.interfaces import (
    ConversionInput,
    ConversionRefusedError,
    Provenance,
    Recognition,
    RefusalCause,
    SourcedValue,
    ValueSource,
)
from tracebloc.convert.owncode import arguments as args
from tracebloc.convert.owncode.aliases import (
    import_paths,
    module_aliases,
    names_reaching,
    rebound,
)
from tracebloc.convert.owncode.checkpoint import (
    NO_SOURCE_SUFFIXES,
    WEIGHT_SUFFIXES,
    Checkpoint,
    load,
    refuse_lone_weights,
    refuse_no_source,
    strip,
)
from tracebloc.convert.owncode.generate import returns_structure
from tracebloc.convert.owncode.head import last_head
from tracebloc.convert.owncode.model_class import ClassIndex, choose
from tracebloc.convert.owncode.returns import returned_layers
from tracebloc.convert.owncode.stored import ACCESS_HOOKS, ClassMembers, decorated
from tracebloc.convert.owncode.source_tree import (
    RUN_DIRS,
    SKIPPED_DIRS,
    SourceTree,
)
from tracebloc.utils.constants import Framework

#: Bytes extracted from a ``.zip`` before it is refused as too large.
ZIP_LIMIT = 4 * 1024**3


def _extract(path: Path) -> Path:
    target = Path(tempfile.mkdtemp(prefix="tracebloc-owncode-"))
    atexit.register(shutil.rmtree, target, ignore_errors=True)
    with zipfile.ZipFile(path) as archive:
        if sum(info.file_size for info in archive.infolist()) > ZIP_LIMIT:
            raise refuse_no_source(path.name, "unpacks to more than 4 GiB")
        for info in archive.infolist():
            destination = (target / info.filename).resolve()
            if not destination.is_relative_to(target.resolve()):
                raise refuse_no_source(
                    path.name, f"has an entry outside it ({info.filename})"
                )
        archive.extractall(target)
    entries = [p for p in target.iterdir() if not p.name.startswith((".", "__MACOSX"))]
    return entries[0] if len(entries) == 1 and entries[0].is_dir() else target


def _modified(path: Path) -> float:
    """Modification time; a file that cannot be statted sorts last, so ``load``
    refuses it like any unreadable candidate."""
    try:
        return path.stat().st_mtime
    except OSError:
        return float("-inf")


def _beside(root: Path) -> list[Path]:
    """A lone ``.py``'s weights: the files beside it, never below it."""
    return _ranked(
        sorted(p for p in root.iterdir() if p.is_file() and p.suffix in WEIGHT_SUFFIXES)
    )


def _checkpoint_files(root: Path, tree: SourceTree) -> list[Path]:
    return _ranked(tree.files(WEIGHT_SUFFIXES, skipped=SKIPPED_DIRS - RUN_DIRS))


def _ranked(files: list[Path]) -> list[Path]:
    best = [p for p in files if p.name.startswith("best")]
    last = [p for p in files if p.name.startswith("last")]
    rest = sorted(
        (p for p in files if p not in best and p not in last),
        key=_modified,
        reverse=True,
    )
    # Every candidate, in the order tried: one that cannot be read gives way
    # to the next.
    return [*best, *last, *rest]


def is_remote_code(root: Path) -> bool:
    config = root / "config.json"
    if not config.is_file():
        return False
    try:
        return "auto_map" in json.loads(config.read_text(encoding="utf-8"))
    except ValueError:
        return False


def unpack(path: Path) -> Path:
    """The input as a folder or a file: a ``.zip`` is extracted, contained and
    capped, so what it holds is told apart like a folder."""
    if not path.exists():
        raise refuse_no_source(str(path), "does not exist")
    if path.suffix in NO_SOURCE_SUFFIXES:
        raise refuse_no_source(path.name, "holds a compiled model with no source")
    if path.is_file() and path.suffix in WEIGHT_SUFFIXES:
        raise refuse_lone_weights(path)
    return _extract(path) if path.suffix == ".zip" else path


def prepare(path: Path) -> tuple[Path, SourceTree, str | None]:
    """The root, its tree, and the module a single ``.py`` input names."""
    if path.is_dir():
        return path, SourceTree(path), None
    tree = SourceTree(path.parent, recursive=False)
    return path.parent, tree, path.stem


def read_checkpoint(
    root: Path, tree: SourceTree, single: bool
) -> tuple[Checkpoint | None, list[str]]:
    files = _beside(root) if single else _checkpoint_files(root, tree)
    if not files:
        return None, []
    tried: list[str] = []
    pickled: ConversionRefusedError | None = None
    skipped: list[str] = []
    for chosen in files:
        relative = chosen.relative_to(root).as_posix()
        try:
            checkpoint = load(chosen, relative)
        except ConversionRefusedError as error:
            # A pickled file gives way to a readable sibling like any other
            # unreadable one; it is refused only when nothing else loads.
            if "holds pickled Python objects" in error.message:
                pickled = pickled or error
                skipped.append(relative)
            else:
                tried.append(error.message)
            continue
        others = [p.relative_to(root).as_posix() for p in files if p is not chosen]
        notes: list[str] = []
        if others:
            notes.append(f"weights read from {relative}, not {', '.join(others)}")
        if skipped:
            notes.append(
                f"{', '.join(skipped)} holds pickled Python objects, which are "
                "never unpickled, so its weights were not used"
            )
        return checkpoint, notes
    if pickled is not None:
        raise pickled
    raise none_readable(tried)


def none_readable(tried: list[str]) -> ConversionRefusedError:
    """One refusal for every candidate that failed, each with its reason."""
    return ConversionRefusedError(
        RefusalCause.NO_SOURCE,
        f"no weights file could be read ({len(tried)} tried): {' | '.join(tried)}",
    )


def recognise(source: ConversionInput, path: Path) -> Recognition | None:
    """``path`` is the input as :func:`unpack` left it."""
    root, tree, only = prepare(path)
    label = Path(source.path).name  # type: ignore[arg-type]
    index = ClassIndex(tree)
    if only is not None:
        index.models = {k for k in index.models if index.classes[k].module.name == only}
    checkpoint, notes = read_checkpoint(root, tree, only is not None)
    if not index.models and index.registry_builder() is None:
        return None
    keys = list(checkpoint.weights) if checkpoint else None
    choice = choose(index, keys, label)
    key = choice.model.qualified
    hyper: Mapping[str, Any] = checkpoint.hyper_parameters if checkpoint else {}
    sources = args.Sources(tree, hyper, checkpoint.relative if checkpoint else label)
    found: dict[str, SourcedValue] = {}
    side = args.image_size(tree, sources)
    if side is not None:
        found["image_size"] = side
    weights = strip(checkpoint.weights, choice.prefix) if checkpoint else None
    if checkpoint and choice.prefix:
        notes.append(
            f"weight names had the prefix `{choice.prefix}`, which is stripped"
        )
    if checkpoint and not choice.covered:
        notes.append(
            f"{choice.model.name}'s attributes could not be read for every weight; "
            "the strict load decides"
        )
    return Recognition(
        family="own_code",
        source=source,
        framework=Framework.PYTORCH,
        values={
            "model_class": SourcedValue(
                key,
                Provenance(
                    ValueSource.REPO_FILE,
                    f"{choice.model.module.relative} ({choice.reason})",
                ),
            )
        },
        state=class_state(
            tree,
            index,
            key,
            sources,
            weights=weights,
            found=found,
            notes=[*notes, *sources.notes],
            stem=choice.model.name.lower(),
        ),
    )


def class_state(
    tree: SourceTree,
    index: ClassIndex,
    key: str,
    sources: args.Sources,
    *,
    weights: Any,
    found: dict[str, SourcedValue],
    notes: list[str],
    stem: str,
    known: dict[str, SourcedValue] | None = None,
    proof: Any = None,
) -> dict[str, Any]:
    """What :func:`assemble.build` reads for one model class of ``tree``.

    ``known`` are values that outrank ``sources``: a live object's own record.
    """
    model = index.classes[key]
    methods = class_methods(index, key)
    init = methods.get("__init__")  # the definition Python binds, as every helper is read
    params = args.parameters(init)
    forward = methods.get("forward")
    returned = returned_layers(forward)
    class_count, layer = args.class_count_parameter(init, returned, methods)
    values: dict[str, SourcedValue] = {}
    defaults: dict[str, SourcedValue] = {}
    for param in params:
        value = (known or {}).get(param.name) or sources.first([param.name])
        if value is not None:
            values[param.name] = value
            continue
        has_default, default = args.default_value(param)
        if has_default:
            defaults[param.name] = SourcedValue(
                default, Provenance(ValueSource.DEFAULT, f"{model.name}.__init__")
            )
    trained = _trained_rows(weights, layer)  # only a layer the count sizes
    default = defaults.get(class_count or "")
    # The weights' count is recorded where the constructor would build another.
    if (
        class_count
        and class_count not in values
        and trained is not None
        and (default is None or default.value != trained.value)
    ):
        values[class_count] = trained
        defaults.pop(class_count, None)
    return {
        "tree": tree,
        "roots": ((model.module.name, model.name),),
        "module": model.module.name,
        "class_name": model.name,
        "parameters": [p.name for p in params],
        "required": [p.name for p in params if p.required],
        "arguments": values,
        "defaults": defaults,
        "adapter": returns_structure(forward),
        "forward_required": forward_required(forward),
        "weights": weights,
        "found": found,
        "notes": notes,
        "stem": stem,
        "proof": proof,
        "entry_detail": model.module.relative,
        "class_count": class_count,
        "trained_classes": sources.first(args.CLASS_COUNT_PARAMETERS),
        "return_heads": returned,
    }


def _class_level(body: list[ast.stmt]) -> list[ast.stmt]:
    """The statements a class body runs, through a class-level ``if``, ``try``,
    ``with`` or loop, in order."""
    found: list[ast.stmt] = []
    for stmt in body:
        if isinstance(stmt, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith)):
            found += _class_level(stmt.body) + _class_level(getattr(stmt, "orelse", []))
        elif isinstance(stmt, (ast.Try, ast.TryStar)):
            found += _class_level(stmt.body)
            for handler in stmt.handlers:
                found += _class_level(handler.body)
            found += _class_level(stmt.orelse) + _class_level(stmt.finalbody)
        else:
            found.append(stmt)
    return found


def _readable(value: ast.expr | None) -> bool:
    try:
        ast.literal_eval(value)  # type: ignore[arg-type]
    except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
        return False
    return True


def _binds_names(body: list[ast.stmt]) -> bool:
    """Whether a class body binds a name through a loop or ``with`` target, an
    exception name or a walrus, none of which :func:`_members` follows."""
    stack: list[ast.AST] = list(body)
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        if (
            isinstance(node, (ast.For, ast.AsyncFor, ast.NamedExpr))
            or (isinstance(node, ast.ExceptHandler) and node.name)
            or (
                isinstance(node, (ast.With, ast.AsyncWith))
                and any(item.optional_vars for item in node.items)
            )
        ):
            return True
        stack.extend(ast.iter_child_nodes(node))
    return False


def _members(members: ClassMembers, body: list[ast.stmt]) -> dict[str, ast.FunctionDef]:
    """One class body's methods, the last definition of each name (the one
    Python binds), with what it assigns recorded on ``members``. The class is left
    ``opaque`` when the body binds a name in a way that cannot be followed: a name
    defined twice or under a class-level branch (which one runs depends on the
    branch), an access hook, a
    decorated method, or any statement other than a ``def``, ``class``, assignment
    or bare expression (``import``, ``match``, ``del``, a loop or ``with`` target)."""
    own: dict[str, ast.FunctionDef] = {}
    top = {id(s) for s in body}
    for stmt in _class_level(body):
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            method = cast("ast.FunctionDef", stmt)
            # A def under a class-level ``if``/``try``/loop may not run, so the
            # one Python binds is the base's when the branch is not taken.
            if (
                id(stmt) not in top
                or stmt.name in own
                or stmt.name in ACCESS_HOOKS
                or decorated(method)
            ):
                members.opaque = True
            own[stmt.name] = method
        elif isinstance(stmt, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
            members.attributes.update(
                n.id for t in targets for n in ast.walk(t) if isinstance(n, ast.Name)
            )
            if stmt.value is not None and not _readable(stmt.value):
                members.opaque = True
        elif isinstance(stmt, ast.ClassDef):
            members.attributes.add(stmt.name)
        elif not isinstance(stmt, (ast.Expr, ast.Pass)):
            members.opaque = True
    if _binds_names(body):
        members.opaque = True
    return own


def _module_functions(stmt: ast.AST) -> Iterator[str]:
    """Names of the functions a module-level statement defines, one under an ``if``,
    ``try``, ``with``, loop or ``match`` included; a function or class body is a
    scope of its own."""
    if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
        yield stmt.name
    elif not isinstance(stmt, ast.ClassDef):
        for child in ast.iter_child_nodes(stmt):
            if isinstance(child, (ast.stmt, ast.match_case, ast.excepthandler)):
                yield from _module_functions(child)


def class_methods(index: ClassIndex, key: str) -> ClassMembers:
    """Every method ``key`` has, its own and its local bases', depth first as
    :meth:`ClassIndex.method` resolves a name, the nearest definition under its
    name. A definition it overrides is kept too, as ``<name>@<base>``, since
    ``super().<name>()`` runs it: an inherited helper is read like the class's own.
    A class decorator, or an overridden name under several local bases (where Python's
    order may differ from this one), leaves the class ``opaque``.
    ``async def`` and a def under a class-level ``if`` or ``try`` count, and what
    the bodies assign is recorded (:class:`ClassMembers`)."""
    found = ClassMembers()
    seen: set[str] = set()
    forked = False

    def visit(current: str) -> None:
        nonlocal forked
        if current in seen:
            return
        seen.add(current)
        node = index.classes[current].node
        for stmt in index.classes[current].module.tree.body:
            if isinstance(stmt, ast.Import):
                found.modules.update((a.asname or a.name).split(".")[0] for a in stmt.names)
            elif isinstance(stmt, ast.ImportFrom):
                found.modules.update(a.asname or a.name for a in stmt.names if a.name != "*")
            found.factories.update(_module_functions(stmt))
        found.classes.add(node.name)
        found.classes.update(index.local_base_names(current))
        if index.foreign_bases(current) or node.decorator_list:
            found.opaque = True  # an unreadable base or a class decorator can rewrite any member
        if len(index.local_bases(current)) > 1:
            forked = True
        for name, stmt in _members(found, node.body).items():
            if name not in found:
                found[name] = stmt
            else:
                found.setdefault(f"{name}@{current}", stmt)
        for base in index.local_bases(current):
            visit(base)

    visit(key)
    # An alias can sit in a module visited early, or in one the walk never reached
    # and be imported (``from aliases import Alias``): close over every module.
    skip = frozenset(id(index.classes[k].node) for k in seen)
    modules = list(index.tree.modules.values())
    imports = [import_paths(m.tree, m.package) for m in modules]
    while True:
        before = len(found.aliases), len(found.holders)
        for module in modules:
            aliases, holders, whole = module_aliases(
                module.tree,
                found.classes | found.aliases,
                index.tree.local_tops,
                skip,
                found.holders,
                module.package,
            )
            found.aliases |= aliases - found.classes
            for other in imports:  # one module or object under every name importing it
                same, holding, keys = names_reaching(other, holders)
                whole_same, whole_holding, whole_keys = names_reaching(other, whole)
                found.holders |= same | holding | keys | whole_holding
                found.aliases |= whole_same | whole_keys
        if (len(found.aliases), len(found.holders)) == before:
            break
    homes = frozenset(k.rsplit(".", 1)[0] for k in seen if "." in k)
    for module in modules:  # a class name a module binds again may hold something else
        found.aliases |= rebound(module.tree, found.classes, skip, homes)
    if forked and any("@" in name for name in found):
        found.opaque = True  # multiple bases: Python's order may bind another definition
    return found


def _trained_rows(weights: Any, layer: str | None) -> SourcedValue | None:
    """The class count the weights were trained for: the rows of ``layer``'s
    last 2-D weight, the one ``forward`` returns or the class count sizes."""
    if not weights or layer is None:
        return None
    path = last_head(weights, None, under=layer)
    if path is None:
        return None
    rows = int(weights[f"{path}.weight"].shape[0])
    return SourcedValue(
        rows, Provenance(ValueSource.MODEL, f"the weights' {path}.weight ({rows} rows)")
    )


def forward_required(forward: Any) -> tuple[str, ...]:
    """The inputs ``forward`` cannot run without, ``self`` left out."""
    if forward is None or forward.args.vararg is not None:
        return ()
    params = args.parameters(forward)
    return tuple(p.name for p in params if p.required)
