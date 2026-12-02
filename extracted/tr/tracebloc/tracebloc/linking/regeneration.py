"""A converted package, regenerated for the dataset it is linked to (RFC-0309 U-D4, G14).

At link the dataset's counts and class names arrive. A package the converter
generated is rebuilt from the peer's original with the dataset's counts when a
count the link compares differs, or with the dataset's class names when its
task names its head for them (``NAMED_AT_LINK``), and its head is then fitted to
the dataset's classes: a head whose class names are the dataset's keeps its
rows, reordered into the dataset's order; any other head the checkpoint carried
starts fresh.
A file the peer wrote (Layer 0) is never rewritten here.
"""

from __future__ import annotations

import os
import re
import shutil
import tempfile
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from collections.abc import Generator
from typing import Any, Mapping, Sequence, cast

from tracebloc.convert.gate import ConversionOutcome, convert

# The converter's own version stamp, which a report it rewrites carries.
from tracebloc.convert.gate import _tracebloc_version  # pyright: ignore[reportPrivateUsage]
from tracebloc.convert.interfaces import (
    COUNT_NAMES,
    ComparedOutput,
    ConversionRefusedError,
    GeneratedPackage,
    Provenance,
    Recognition,
    SourcedValue,
    UseCaseTask,
    ValueSource,
)
from tracebloc.convert.heads import NAMED_AT_LINK
from tracebloc.convert.package import SEED_EXCLUDED_PREFIXES, WrittenPackage, write_package
from tracebloc.convert.report import report_document, write_report
from tracebloc.utils.constants import TaskCategory
from tracebloc.validation.header_rules import NO_OUTPUT_CLASSES, SINGLE_OUTPUT

#: The package values naming, once a head is aligned, the order its rows follow
#: and the prefixes it was declared under before it stopped starting fresh.
HEAD_CLASS_ORDER = "head_class_order"
ALIGNED_HEAD = "aligned_head_prefixes"
#: The package value naming the head's fresh keys (the Hugging Face family's).
HEAD_PREFIXES = "head_prefixes"
#: The checkpoint's class names, as the conversion recorded them.
ID2LABEL = "id2label"

#: transformers' names for a head saved without labels: no class names at all.
_PLACEHOLDER_LABEL = re.compile(r"^LABEL_\d+$")


def _positive_int(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        return None
    return value


def _class_count(category: str, content: Mapping[str, Any]) -> int | None:
    """The head width the dataset needs: one for a single-output task, distinct
    BIO tags for token classification."""
    if category in SINGLE_OUTPUT:
        return 1
    if category == TaskCategory.TOKEN_CLASSIFICATION:
        names = content.get("class_names") or ()
        tags = {tag for sequence in names for tag in str(sequence).split()}
        return len(tags) or None
    return _positive_int(content.get("dataset_classes"))


def dataset_counts(
    content: Mapping[str, Any], category: str, features: Mapping[str, Any] | None
) -> dict[str, int]:
    """The counts the link answer gives for the dataset, by :data:`COUNT_NAMES`.

    Classes for a task that has them, and the feature count from the match point
    the model was compared on. The answer carries no sequence length or
    vocabulary size, so a package keeps its own.
    """
    counts: dict[str, int] = {}
    if category not in NO_OUTPUT_CLASSES:
        classes = _class_count(category, content)
        if classes is not None:
            counts["output_classes"] = classes
    match_points: object = content.get("match_points")
    if isinstance(match_points, Mapping):
        points = cast("Mapping[str, object]", match_points)
        for key in features or {}:
            point = points.get(key)
            if isinstance(point, Mapping):
                expected = _positive_int(cast("Mapping[str, object]", point).get("expected"))
                if expected is not None:
                    counts["num_feature_points"] = expected
    return counts


def changed_counts(
    header: Mapping[str, SourcedValue], dataset: Mapping[str, int]
) -> dict[str, tuple[Any, int]]:
    """``{name: (package's, dataset's)}`` for each count the package must take again."""
    changed: dict[str, tuple[Any, int]] = {}
    for name, wanted in dataset.items():
        declared = header.get(name)
        if declared is not None and declared.value != wanted:
            changed[name] = (declared.value, wanted)
    return changed


@contextmanager
def _restored_on_error(directory: Path) -> Generator[None, None, None]:
    """Leave ``directory`` as it was if the block raises.

    The weights, model file and report are written one after another; a failure
    between them must not leave files that disagree about the head. The snapshot
    sits beside ``directory`` so the put-back renames; if it fails, the snapshot
    stays on disk as the only intact copy.
    """
    scratch = Path(tempfile.mkdtemp(prefix=".tracebloc_saved_", dir=directory.parent))
    saved = scratch / "package"
    try:
        shutil.copytree(directory, saved)
    except BaseException:
        shutil.rmtree(scratch, ignore_errors=True)
        raise
    try:
        yield
    except BaseException:
        _put_back(saved, directory)
        shutil.rmtree(scratch, ignore_errors=True)
        raise
    shutil.rmtree(scratch, ignore_errors=True)


def _remove(entry: Path) -> None:
    if entry.is_dir() and not entry.is_symlink():
        shutil.rmtree(entry)
    else:
        entry.unlink()


def _put_back(saved: Path, directory: Path) -> None:
    """Make ``directory`` hold exactly ``saved``'s entries, moving each in whole."""
    kept = {entry.name for entry in saved.iterdir()}
    for entry in directory.iterdir():
        if entry.name not in kept:
            _remove(entry)
    for entry in saved.iterdir():
        target = directory / entry.name
        if target.exists() or target.is_symlink():
            _remove(target)
        os.replace(entry, target)


def _folded(name: Any) -> str:
    return str(name).strip().casefold()


def head_rows(
    checkpoint: Sequence[Any], dataset: Sequence[Any]
) -> tuple[int, ...] | None:
    """The checkpoint row each dataset class takes, in the dataset's order.

    ``rows[i]`` is the checkpoint's row for ``dataset[i]``. ``None`` unless the
    two name the same classes: as many, each once, compared ignoring case and
    surrounding whitespace, and not transformers' ``LABEL_i`` placeholders. This
    is the backend's class-order rule (``datasets/class_order.py``).
    """
    if not checkpoint or len(checkpoint) != len(dataset):
        return None
    if all(_PLACEHOLDER_LABEL.match(str(name)) for name in checkpoint):
        return None
    index = {_folded(name): row for row, name in enumerate(checkpoint)}
    wanted = [_folded(name) for name in dataset]
    if len(index) != len(checkpoint) or len(set(wanted)) != len(wanted):
        return None
    if set(index) != set(wanted):
        return None
    return tuple(index[name] for name in wanted)


def _head_keys(state: Mapping[str, Any], prefixes: Sequence[str]) -> list[str]:
    return sorted(key for key in state if any(key.startswith(p) for p in prefixes))


def _rewrite(
    outcome: ConversionOutcome,
    before: GeneratedPackage,
    written: WrittenPackage,
    recognition: Recognition,
    header: Mapping[str, SourcedValue],
    values: Mapping[str, SourcedValue],
    notes: tuple[str, ...],
    task: UseCaseTask,
    compared_output: ComparedOutput,
) -> ConversionOutcome:
    """``outcome`` with its model file and report written again, the weights as they are."""
    package = replace(
        before,
        header=header,
        values=values,
        notes=notes,
        compared_output=compared_output,
    )
    write_package(
        replace(package, weights=None, tokenizer=None),
        written.directory,
        outcome.model_file.stem,
    )
    files = {
        "model_file": written.model_file.name,
        "weights": written.weights.name if written.weights else None,
        "tokenizer": written.tokenizer.name if written.tokenizer else None,
    }
    document = report_document(
        source=outcome.source,
        layer=outcome.layer.value,
        package=package,
        task=task,
        recognition=recognition,
        files=files,
        acceptance=outcome.acceptance.status.value,
        findings=outcome.acceptance.findings or (),
        licence=outcome.licence,
        tracebloc_version=_tracebloc_version(),
    )
    write_report(written.directory, document)
    return replace(outcome, package=package, task=task)


def align_head(
    outcome: ConversionOutcome, class_order: Sequence[Any]
) -> tuple[ConversionOutcome, str] | None:
    """The package with its head fitted to ``class_order``, and what changed.

    Only a head the checkpoint carried into the package is touched, which is a
    head the conversion did not start fresh. When its class names are the
    dataset's, its rows are reordered into ``class_order`` and the head is no
    longer declared in ``SEED_EXCLUDED_PREFIXES``, so it loads strictly. When
    they are not, its keys leave the weights and the declared prefix lets it
    start fresh. ``None`` when nothing changes.
    """
    package, written = outcome.package, outcome.written
    if not class_order or package is None or written is None:
        return None
    weights = written.weights
    declared = package.header.get(SEED_EXCLUDED_PREFIXES)
    declared = package.values.get(ALIGNED_HEAD, declared)
    recognition = outcome.recognition
    names = recognition.values.get(ID2LABEL) if recognition else None
    if weights is None or weights.suffix != ".safetensors" or declared is None:
        return None
    if recognition is None or names is None or HEAD_PREFIXES in package.values:
        return None
    current = package.values.get(HEAD_CLASS_ORDER, names).value
    prefixes = tuple(declared.value)
    rows = head_rows(current, class_order)
    if rows == tuple(range(len(rows or ()))):
        return None

    import torch

    # safetensors leaves load_file's and save_file's other parameters unannotated.
    from safetensors.torch import load_file, save_file  # pyright: ignore[reportUnknownVariableType]

    state = load_file(str(weights))
    keys = _head_keys(state, prefixes)
    if not keys:
        return None
    header, values = dict(package.header), dict(package.values)
    order = tuple(str(name) for name in class_order)
    head = ", ".join(prefixes)
    if rows is not None and all(state[k].shape[:1] == (len(rows),) for k in keys):
        index = torch.tensor(rows)
        for key in keys:
            state[key] = state[key].index_select(0, index).contiguous()
        header.pop(SEED_EXCLUDED_PREFIXES, None)
        values[ALIGNED_HEAD] = declared
        values[HEAD_CLASS_ORDER] = SourcedValue(
            order, Provenance(ValueSource.DATASET, "class_order", verified=True)
        )
        note = f"{head} keeps the checkpoint's rows, reordered to the dataset's classes"
        compared = package.compared_output
        said = "the head's rows reordered to the dataset's classes"
    else:
        for key in keys:
            del state[key]
        header[SEED_EXCLUDED_PREFIXES] = declared
        for name in (ALIGNED_HEAD, HEAD_CLASS_ORDER):
            values.pop(name, None)
        values[HEAD_PREFIXES] = SourcedValue(
            prefixes, Provenance(ValueSource.DATASET, "class names differ", True)
        )
        note = f"{head} starts fresh: the checkpoint's classes are not the dataset's"
        compared = ComparedOutput.BACKBONE
        said = "the head started fresh for the dataset's classes"
    with _restored_on_error(written.directory):
        save_file(state, str(weights))
        assert outcome.task is not None, "a converted package has its task"
        task = replace(outcome.task, class_names=order)
        notes = (*package.notes, note)
        rewritten = _rewrite(
            outcome, package, written, recognition, header, values, notes, task, compared
        )
        return rewritten, said


def regenerated_for_link(
    conversion: ConversionOutcome | None,
    content: Mapping[str, Any],
    *,
    category: str,
    features: Mapping[str, Any] | None,
) -> tuple[ConversionOutcome, str] | None:
    """The package to upload again before the link is retried, and what changed.

    ``conversion`` is the outcome the last upload sent; ``content`` the link
    answer. ``None`` when the upload was not converted, the package already
    fits the dataset, or the converter refuses the dataset's counts.
    """
    if conversion is None or not conversion.converted or conversion.package is None:
        return None
    counts = dataset_counts(content, category, features)
    changed = changed_counts(conversion.package.header, counts)
    listed: object = content.get("class_order")
    order = (
        tuple(str(name) for name in cast("list[object]", listed))
        if isinstance(listed, list)
        else ()
    )
    outcome, said = conversion, list[str]()
    assert conversion.written is not None, "a converted package is written"
    assert conversion.task is not None, "a converted package has its task"
    unnamed = (
        bool(order)
        and category in NAMED_AT_LINK
        and order != conversion.task.class_names
    )
    if changed or unnamed:
        task = UseCaseTask(
            conversion.task.category,
            from_use_case=True,
            counts={k: v for k, v in counts.items() if k in COUNT_NAMES},
            class_names=order,
        )
        source = conversion.source
        model = source.path if source.path is not None else source.live_object
        try:
            with _restored_on_error(conversion.written.directory):
                outcome = convert(
                    model,
                    task=task,
                    out_dir=conversion.written.directory,
                    licence_confirmed=getattr(conversion.licence, "confirmation", None),
                )
        except ConversionRefusedError:
            return None  # the link's mismatch report names the counts
        said.extend(f"{name} {old} -> {new}" for name, (old, new) in changed.items())
        if unnamed:
            said.append("the head's classes named as the dataset's")
    aligned = align_head(outcome, order)
    if aligned is not None:
        outcome = aligned[0]
        said.append(aligned[1])
    if outcome is conversion:
        return None
    return outcome, "; ".join(said)
