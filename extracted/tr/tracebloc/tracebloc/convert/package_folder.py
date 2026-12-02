"""The folder a conversion writes its package into.

Where it goes, which files an earlier conversion left there, and the move of a
staged package into it: the report last, so a folder with a report holds a
whole package.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterable
from dataclasses import replace
from pathlib import Path

from tracebloc.convert.interfaces import ConversionInput
from tracebloc.convert.package import WrittenPackage, file_stem
from tracebloc.convert.report import REPORT_FILE
from tracebloc.exceptions import ModelValidationError


def output_directory(
    source: ConversionInput, out_dir: Path | None
) -> tuple[Path, str]:
    """Where the package is written, and the model file's name."""
    if source.path is not None:
        stem = source.path.stem if source.path.is_file() else source.path.name
        default = source.path.parent / f"{file_stem(stem)}_tracebloc"
    else:
        stem = type(source.live_object).__name__
        default = Path.cwd() / f"{file_stem(stem)}_tracebloc"
    return (out_dir if out_dir is not None else default), stem


def earlier_conversion(directory: Path) -> list[Path]:
    """The files an earlier conversion wrote into ``directory``, its report last.

    A directory holding files but no readable report is not a conversion's,
    and is refused rather than written into.
    """
    if not directory.is_dir() or not any(directory.iterdir()):
        return []
    report = directory / REPORT_FILE
    try:
        files = json.loads(report.read_text(encoding="utf-8"))["files"]
        names = [files[key] for key in ("model_file", "weights", "tokenizer")]
    except (OSError, ValueError, KeyError, TypeError):
        raise ModelValidationError(
            f"{directory} already holds files and no readable {REPORT_FILE}, so "
            f"it is not an earlier conversion's; move it or pass out_dir."
        ) from None
    listed = [n for n in names if isinstance(n, str) and Path(n).name == n]
    return [directory / name for name in listed] + [report]


def publish_staged(
    directory: Path, stage: Path, staged: WrittenPackage, staged_report: Path
) -> tuple[WrittenPackage, Path]:
    """Move the staged package into ``directory``, its report last."""
    written = replace(
        staged,
        directory=directory,
        model_file=directory / staged.model_file.name,
        weights=directory / staged.weights.name if staged.weights else None,
        tokenizer=(
            directory / staged.tokenizer.name if staged.tokenizer else None
        ),
    )
    report_path = directory / staged_report.name
    for path in sorted(stage.iterdir()):
        if path != staged_report:
            os.replace(path, directory / path.name)
    os.replace(staged_report, report_path)
    return written, report_path


def remove_superseded(
    earlier: Iterable[Path], written: WrittenPackage, report_path: Path
) -> None:
    """Delete the files of the earlier conversion this one did not write again."""
    current = {written.model_file, written.weights, written.tokenizer, report_path}
    for stale in earlier:
        if stale not in current:
            stale.unlink(missing_ok=True)
