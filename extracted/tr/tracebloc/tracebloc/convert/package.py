"""Write a generated package as the files the platform accepts.

One model file is written as ``<name>.py``; several go in a flat ``<name>.zip``.
The header goes at the top of the entry file in the format the upload's
``ModelFileRewriter`` reads: one unindented ``name = literal`` line per value.
Weights and the tokenizer sit next to the model file under the names the
upload looks for, ``<name>_weights<suffix>`` and ``<name>_tokenizer.json``.

The head's ``SEED_EXCLUDED_PREFIXES`` are derived, never declared: the model
is built twice with two class counts, and the keys whose shapes differ are the
head. Stdlib and ``tracebloc`` core only at import; torch is imported only to
build a model for that derivation.
"""

from __future__ import annotations

import ast
import importlib.util
import io
import os
import re
import shutil
import sys
import tempfile
import uuid
import zipfile
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Callable, Mapping, cast

from tracebloc.utils.weights_caps import IN_PARTS_CAP_BYTES, SINGLE_REQUEST_CAP_BYTES
from tracebloc.convert.interfaces import (
    OWN_CODE_FAMILY,
    ConversionRefusedError,
    ConverterWiringError,
    GeneratedPackage,
    Proof,
    RefusalCause,
    SourcedValue,
)
from tracebloc.convert.heads import collapse, fresh_head
from tracebloc.convert.training_versions import refuse_code_failure
from tracebloc.convert.zip_sources import top_level_sources
from tracebloc.exceptions import ModelValidationError
from tracebloc.validation.rewriter import ModelFileRewriter

#: The header constant naming the head's keys, read by the upload and the engine.
SEED_EXCLUDED_PREFIXES = "SEED_EXCLUDED_PREFIXES"

#: The order the header lines are written in; names not listed follow, sorted.
HEADER_ORDER = (
    "framework",
    "category",
    "model_type",
    "output_classes",
    "image_size",
    "num_feature_points",
    "sequence_length",
    "forecast_horizon",
    "vocab_size",
    "batch_size",
    "DATA_PREPARATION",
    SEED_EXCLUDED_PREFIXES,
)

GIB = 1024**3

#: Weights over one check-model request's cap ship in bf16 (decided 2026-10-28).
WEIGHTS_CAP_BYTES = SINGLE_REQUEST_CAP_BYTES
#: The most weights the backend takes at all, sent in parts
#: (``tracebloc.upload.weights_parts``): over it in bf16 is a hard stop.
WEIGHTS_IN_PARTS_CAP_BYTES = IN_PARTS_CAP_BYTES

#: The two class counts the head is derived with. Neither is 1 or 2, which
#: several heads special-case, nor a usual default that could equal the
#: template's own and diff to nothing. The model-zoo derivation uses the same.
PROBE_CLASSES = (7, 13)

#: The zip members' timestamp, so one package always zips to the same bytes.
_ZIP_DATE = (1980, 1, 1, 0, 0, 0)

_NOT_IN_A_NAME = re.compile(r"[^A-Za-z0-9_]")


@dataclass(frozen=True)
class WrittenPackage:
    """Where :func:`write_package` put a package's files."""

    directory: Path
    model_file: Path
    entry_file: str
    weights: Path | None = None
    tokenizer: Path | None = None


def as_path(value: str | os.PathLike[str], what: str) -> Path:
    """``value`` as a :class:`Path`; an empty one names ``what`` was not given.

    An empty string would otherwise be the working directory.
    """
    # The annotation is not enforced: a caller can hand in any value.
    if not isinstance(value, (str, os.PathLike)):  # pyright: ignore[reportUnnecessaryIsInstance]
        raise TypeError(f"the {what} is a {type(value).__name__}, not a path")
    if not os.fspath(value):
        raise ModelValidationError(f"No {what} was given.")
    return Path(value)


def file_stem(name: str) -> str:
    """``name`` as a model file stem: letters, digits and ``_`` only."""
    stem = _NOT_IN_A_NAME.sub("_", name).strip("_")
    return stem or "model"


def _literal(name: str, value: Any) -> str:
    """``value`` as Python source that ``ast.literal_eval`` reads back equal."""
    if isinstance(value, str):
        text = '"' + str(value).replace("\\", "\\\\").replace('"', '\\"') + '"'
    elif isinstance(value, (bool, int, float)):
        text = repr(value)
    elif isinstance(value, (tuple, list)):
        items = [_literal(name, item) for item in cast("tuple[Any, ...] | list[Any]", value)]
        text = "(" + ", ".join(items) + ("," if len(items) == 1 else "") + ")"
    else:
        raise ConverterWiringError(
            f"header value {name} = {value!r} is not a str, number or tuple"
        )
    expected = tuple(cast("list[Any]", value)) if isinstance(value, list) else cast(object, value)
    try:
        same = "\n" not in text and ast.literal_eval(text) == expected
    except (ValueError, SyntaxError):
        same = False
    if not same:
        raise ConverterWiringError(
            f"header value {name} = {value!r} does not read back as itself"
        )
    return text


def render_header(header: Mapping[str, SourcedValue]) -> str:
    """The header's lines, one ``name = literal`` per value, in :data:`HEADER_ORDER`."""
    rank = {name: index for index, name in enumerate(HEADER_ORDER)}
    names = sorted(header, key=lambda name: (rank.get(name, len(rank)), name))
    lines: list[str] = []
    for name in names:
        if not name.isidentifier():
            raise ConverterWiringError(f"header name {name!r} is not an identifier")
        lines.append(f"{name} = {_literal(name, header[name].value)}\n")
    return "".join(lines)


def _assigned_names(tree: ast.Module) -> set[str]:
    names: set[str] = set()
    for node in tree.body:
        targets: list[ast.expr] = []
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign)):
            targets = [node.target]
        names.update(t.id for t in targets if isinstance(t, ast.Name))
    return names


def place_header(source: str, header: Mapping[str, SourcedValue]) -> str:
    """``source`` with the header inserted after its docstring and future imports.

    A ``from __future__`` import must stay the first statement, so the header
    follows it. A file that assigns a header name itself is refused: the
    upload reads the last assignment, which would not be the header's.
    """
    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        raise ConverterWiringError(f"the generated entry file does not parse: {error}") from error
    clash = sorted(_assigned_names(tree) & set(header))
    if clash:
        raise ConverterWiringError(
            f"the generated entry file assigns {clash}, which the header declares"
        )
    after = 0
    for index, node in enumerate(tree.body):
        docstring = (
            index == 0
            and isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        )
        future = isinstance(node, ast.ImportFrom) and node.module == "__future__"
        if not (docstring or future):
            break
        after = node.end_lineno or after
    lines = list(io.StringIO(source))  # split on "\n" alone, as ast counts lines
    if after and not lines[after - 1].endswith("\n"):
        lines[after - 1] += "\n"
    head = "".join(lines[:after])
    gap = "\n" if after else ""
    return f"{head}{gap}{render_header(header)}\n{''.join(lines[after:])}"


def _zip_files(target: Path, members: Mapping[str, str]) -> None:
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, source in members.items():
            info = zipfile.ZipInfo(name, date_time=_ZIP_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, source.encode("utf-8"))


def write_package(
    package: GeneratedPackage, directory: str | os.PathLike[str], name: str
) -> WrittenPackage:
    """Write ``package`` into ``directory`` as ``<name>.py`` or a flat ``<name>.zip``.

    ``package.header`` is written as it is; :func:`derive_seed_excluded_prefixes`
    gives the value to add to it first.
    """
    stem = file_stem(name)
    directory = as_path(directory, "output directory")
    directory.mkdir(parents=True, exist_ok=True)
    members = {
        generated.name: (
            place_header(generated.source, package.header)
            if generated.name == package.entry_file
            else generated.source
        )
        for generated in package.files
    }
    if len(members) == 1:
        model_file = directory / f"{stem}.py"
        model_file.write_text(members[package.entry_file], encoding="utf-8")
    else:
        model_file = directory / f"{stem}.zip"
        _zip_files(model_file, members)
    weights = tokenizer = None
    if package.weights is not None:
        weights = directory / f"{stem}_weights{package.weights.suffix}"
        shutil.copyfile(package.weights, weights)
    if package.tokenizer is not None:
        tokenizer = directory / f"{stem}_tokenizer.json"
        shutil.copyfile(package.tokenizer, tokenizer)
    return WrittenPackage(directory, model_file, package.entry_file, weights, tokenizer)


def python_sources(
    model_file: str | os.PathLike[str], into: str | os.PathLike[str]
) -> list[Path]:
    """The root-level ``.py`` files of a ``.py`` or ``.zip``, as today's checker reads them.

    A ``.zip``'s are extracted into ``into``; members in folders are skipped.
    """
    model_file, into = as_path(model_file, "model file"), as_path(into, "directory")
    if model_file.suffix == ".py":
        return [model_file]
    sources: list[Path] = []
    with zipfile.ZipFile(model_file) as archive:
        for member in top_level_sources(archive):
            target = into / member
            target.write_bytes(archive.read(member))
            sources.append(target)
    return sources


def read_header(model_file: str | os.PathLike[str]) -> dict[str, Any]:
    """The header the upload reads from ``model_file``, through the upload's own reader.

    Raises what the upload's header check raises for a header it refuses.
    """
    from tracebloc.utils.weight_loaders import read_seed_excluded_prefixes

    model_file = as_path(model_file, "model file")
    rewriter = ModelFileRewriter()
    with tempfile.TemporaryDirectory(prefix="tracebloc_header_") as raw:
        main = None
        for source in python_sources(model_file, Path(raw)):
            # validation/'s rewriter is not typed yet.
            if rewriter.get_variables(str(source))[0]:  # pyright: ignore[reportUnknownMemberType]
                main = source
        if main is None:
            raise ConverterWiringError(f"{model_file.name} declares no framework")
        read = {
            field: getattr(rewriter, field)
            for field in ModelFileRewriter.STATE_FIELDS
            if field in HEADER_ORDER
        }
        read[SEED_EXCLUDED_PREFIXES] = read_seed_excluded_prefixes(str(main))
    return read


def head_prefixes(
    first: Mapping[str, tuple[int, ...]], second: Mapping[str, tuple[int, ...]]
) -> tuple[str, ...]:
    """The shortest prefixes covering the keys whose shapes differ between two builds.

    ``fc.weight`` and ``fc.bias`` give ``fc.``; a key with no dot is its own
    prefix. Builds whose key sets differ are refused: something other than the
    head moved with the class count, and a prefix would hide it.
    """
    if set(first) != set(second):
        moved = sorted(set(first) ^ set(second))[:5]
        raise ConverterWiringError(
            f"the model's keys change with the class count, not only its head's "
            f"shapes: {moved}"
        )
    varying = sorted(key for key in first if tuple(first[key]) != tuple(second[key]))
    prefixes = sorted(
        {key.rsplit(".", 1)[0] + "." if "." in key else key for key in varying}
    )
    return tuple(
        prefix
        for prefix in prefixes
        if not any(other != prefix and prefix.startswith(other) for other in prefixes)
    )


def load_entry_module(written: WrittenPackage, workdir: Path) -> Any:
    """The written package's entry module, imported from ``workdir``; its own
    modules are importable while it loads and forgotten after."""
    sources = python_sources(written.model_file, workdir)
    names = {source.stem for source in sources}
    if written.model_file.suffix == ".py":
        entry = written.model_file
    else:
        entry = workdir / written.entry_file
    if entry not in sources:
        raise ConverterWiringError(
            f"{written.model_file.name} has no {written.entry_file}"
        )
    saved = {name: sys.modules.pop(name) for name in names if name in sys.modules}
    module_name = f"_tracebloc_probe_{uuid.uuid4().hex}"
    folder = str(entry.parent)
    sys.path.insert(0, folder)
    wrote_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True  # a __pycache__ in the staged package would be shipped
    try:
        spec = importlib.util.spec_from_file_location(module_name, entry)
        if spec is None or spec.loader is None:
            raise ConverterWiringError(f"cannot import {entry.name}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.dont_write_bytecode = wrote_bytecode
        sys.path.remove(folder)
        for name in names:
            sys.modules.pop(name, None)
        sys.modules.update(saved)


def meta_model(written: WrittenPackage) -> Any:
    """The PyTorch ``MyModel`` a written package builds, without its weights.

    Built on the meta device, which allocates no memory, and on the CPU when
    the model's constructor cannot run there.
    """
    from tracebloc.compat.frameworks import require_module

    torch = require_module("torch", purpose="reading a converted PyTorch model")
    with tempfile.TemporaryDirectory(prefix="tracebloc_probe_") as raw:
        module = load_entry_module(written, Path(raw))
        if not callable(getattr(module, "MyModel", None)):
            raise ConverterWiringError(f"{written.entry_file} defines no MyModel")
        try:
            with torch.device("meta"):
                return module.MyModel()
        except Exception:  # noqa: BLE001 - the model's own constructor; retried on the CPU
            return module.MyModel()


def state_dict_shapes(written: WrittenPackage) -> dict[str, tuple[int, ...]]:
    """``{key: shape}`` of the PyTorch ``MyModel`` a written package builds."""
    model = meta_model(written)
    return {key: tuple(value.shape) for key, value in model.state_dict().items()}


def code_failure(written: WrittenPackage, error: Exception) -> ConversionRefusedError:
    """The refusal for the peer's own code in ``written`` raising ``error`` when run."""
    with tempfile.TemporaryDirectory(prefix="tracebloc_sources_") as raw:
        sources = [
            path.read_text(encoding="utf-8")
            for path in python_sources(written.model_file, Path(raw))
        ]
    return refuse_code_failure("the converted model's code", error, sources)


def derive_seed_excluded_prefixes(
    build_for_classes: Callable[[int, Path], GeneratedPackage],
    shapes: Callable[
        [WrittenPackage], Mapping[str, tuple[int, ...]]
    ] = state_dict_shapes,
) -> tuple[str, ...]:
    """The head's prefixes: build with each of :data:`PROBE_CLASSES` and diff.

    ``build_for_classes(count, workdir)`` builds the package for ``count``
    output classes, which for a family is its ``build`` with that count. The
    peer's own code raising when it runs here is its :func:`code_failure`. The
    head is also every key :func:`fresh_head` finds in the first build.
    """
    built: list[Mapping[str, tuple[int, ...]]] = []
    fresh = set[str]()
    for count in PROBE_CLASSES:
        with tempfile.TemporaryDirectory(prefix="tracebloc_derive_") as raw:
            workdir, out = Path(raw) / "build", Path(raw) / "package"
            workdir.mkdir()
            package = build_for_classes(count, workdir)
            written = write_package(package, out, "probe")
            try:
                built.append(shapes(written))
            except (ConversionRefusedError, ConverterWiringError):
                raise
            except Exception as error:
                if package.family != OWN_CODE_FAMILY:
                    raise
                raise code_failure(written, error) from error
            if len(built) == 1:
                fresh = fresh_head(package, built[0])
    varying = head_prefixes(*built)
    kept = [key for key in built[0] if not key.startswith(varying)]
    found = {*varying, *collapse((k for k in fresh if k in kept), kept)}
    return tuple(
        sorted(p for p in found if not any(o != p and p.startswith(o) for o in found))
    )


def cast_weights_to_bf16(path: str | os.PathLike[str]) -> int:
    """Rewrite a SafeTensors weights file with its float tensors in bfloat16.

    Integer and bool tensors and the file's metadata stay as they are. Returns
    the new file's size in bytes.
    """
    import torch
    from safetensors import safe_open
    from safetensors.torch import save_file  # pyright: ignore[reportUnknownVariableType]

    path = as_path(path, "weights file")
    # safetensors' stub leaves the handle's type open.
    reader: Any = safe_open(str(path), framework="pt")
    with reader as handle:
        metadata = handle.metadata()
        tensors = {key: handle.get_tensor(key) for key in handle.keys()}
    bf16 = {
        key: tensor.to(torch.bfloat16) if tensor.is_floating_point() else tensor
        for key, tensor in tensors.items()
    }
    save_file(
        {k: v.contiguous() for k, v in bf16.items()}, str(path), metadata=metadata
    )
    return path.stat().st_size


def weights_cap() -> int:
    """The weights cap, read when asked so a test can lower it."""
    return WEIGHTS_CAP_BYTES


def weights_in_parts_cap() -> int:
    """The most weights the backend takes, read when asked so a test can lower it."""
    return WEIGHTS_IN_PARTS_CAP_BYTES


def _gib(size: int) -> str:
    return f"{size / GIB:.2f} GiB" if size >= GIB / 100 else f"{size} bytes"


def ship_within_weights_cap(
    package: GeneratedPackage, written: WrittenPackage
) -> GeneratedPackage:
    """Ship the weights in bf16 when in fp32 they are over the weights cap.

    Still over the most the backend takes (sent in parts) in bf16 is a hard
    stop. bf16 weights no longer match bit for bit, so an exact proof becomes a
    tolerance one.
    """
    weights, cap = written.weights, weights_cap()
    if weights is None or weights.suffix != ".safetensors":
        return package
    size = weights.stat().st_size
    if size <= cap:
        return package
    limit = weights_in_parts_cap()
    if cast_weights_to_bf16(weights) > limit:
        raise ConversionRefusedError(
            RefusalCause.SIZE_CAP,
            f"the {package.family} weights are {_gib(size)} in fp32 and still over "
            f"the {_gib(limit)} weights limit in bf16; bring a smaller model",
        )
    note = (
        f"the weights ship in bf16: in fp32 they are {_gib(size)}, over the "
        f"{_gib(cap)} weights cap"
    )
    proof = Proof.TOLERANCE if package.proof is Proof.EXACT else package.proof
    return replace(package, proof=proof, notes=(*package.notes, note))
