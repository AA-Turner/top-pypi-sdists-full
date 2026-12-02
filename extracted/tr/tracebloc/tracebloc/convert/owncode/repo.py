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
from collections.abc import Mapping
from pathlib import Path
from typing import Any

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
from tracebloc.convert.owncode.checkpoint import (
    NO_SOURCE_SUFFIXES,
    WEIGHT_SUFFIXES,
    Checkpoint,
    load,
    refuse_no_source,
    strip,
)
from tracebloc.convert.owncode.generate import returns_structure
from tracebloc.convert.owncode.model_class import ClassIndex, choose
from tracebloc.convert.owncode.source_tree import (
    RUN_DIRS,
    SKIPPED_DIRS,
    SourceTree,
    dotted,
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


def _checkpoint_files(root: Path, tree: SourceTree) -> list[Path]:
    files = tree.files(WEIGHT_SUFFIXES, skipped=SKIPPED_DIRS - RUN_DIRS)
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
        raise refuse_no_source(
            path.name, "is weights without the code that defines them"
        )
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
    files = [] if single else _checkpoint_files(root, tree)
    if not files:
        return None, []
    tried: list[str] = []
    for chosen in files:
        relative = chosen.relative_to(root).as_posix()
        try:
            checkpoint = load(chosen, relative)
        except ConversionRefusedError as error:
            if "holds pickled Python objects" in error.message:
                raise
            tried.append(error.message)
            continue
        others = [p.relative_to(root).as_posix() for p in files if p is not chosen]
        notes: list[str] = []
        if others:
            notes.append(f"weights read from {relative}, not {', '.join(others)}")
        return checkpoint, notes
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
    params = args.parameters(index.method(key, "__init__"))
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
    forward = index.method(key, "forward")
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
        "trained_classes": sources.first(args.CLASS_COUNT_PARAMETERS),
        "return_heads": returned_layers(forward),
    }


def returned_layers(forward: Any) -> tuple[str, ...]:
    """The ``self.<layer>`` whose call ``forward`` returns (a tuple's first item)."""
    found: set[str] = set()
    for node in ast.walk(forward) if forward is not None else ():
        if not isinstance(node, ast.Return) or node.value is None:
            continue
        value = node.value
        if isinstance(value, ast.Tuple) and value.elts:
            value = value.elts[0]
        if isinstance(value, ast.Call):
            parts = dotted(value.func)
            if parts and len(parts) == 2 and parts[0] == "self":
                found.add(parts[1])
    return tuple(sorted(found))


def forward_required(forward: Any) -> tuple[str, ...]:
    """The inputs ``forward`` cannot run without, ``self`` left out."""
    if forward is None or forward.args.vararg is not None:
        return ()
    params = args.parameters(forward)
    return tuple(p.name for p in params if p.required)
