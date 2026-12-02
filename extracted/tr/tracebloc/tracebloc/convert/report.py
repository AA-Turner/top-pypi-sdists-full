"""The conversion report, ``tracebloc_conversion.json``.

It records every value the converter determined with its source, the family
or path that produced the package, the files written, and what the acceptance
check found. It is written next to the generated package, so the peer and
support can see what was inferred without learning the file format.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict
from enum import Enum
from pathlib import Path
from typing import Any, Mapping, Sequence, cast

from tracebloc.convert.interfaces import (
    CheckFinding,
    ConversionInput,
    ConverterWiringError,
    GeneratedPackage,
    Licence,
    Provenance,
    Recognition,
    SourcedValue,
    UseCaseTask,
)
from tracebloc.convert.package import as_path

#: The report's file name.
REPORT_FILE = "tracebloc_conversion.json"

#: The report's format version; it changes when a reader would misread the old one.
REPORT_VERSION = 1


def _plain(value: Any, where: str) -> Any:
    """``value`` as JSON: enums by value, tuples and lists as lists, paths as str."""
    if isinstance(value, Enum):
        return value.value
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            raise ConverterWiringError(f"{where} is {value!r}, which JSON cannot hold")
        return value
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, (tuple, list)):
        return [_plain(item, where) for item in cast("Sequence[Any]", value)]
    if isinstance(value, Mapping):
        mapping = cast("Mapping[Any, Any]", value)
        return {str(key): _plain(item, f"{where}.{key}") for key, item in mapping.items()}
    raise ConverterWiringError(
        f"{where} is a {type(value).__name__}, which the report cannot record"
    )


def _provenance(provenance: Provenance) -> dict[str, Any]:
    return {
        "source": provenance.source.value,
        "detail": provenance.detail,
        "verified": provenance.verified,
    }


def _value_rows(
    header: Mapping[str, SourcedValue], *others: Mapping[str, SourcedValue]
) -> list[dict[str, Any]]:
    """One row per value; a header value wins over the same name elsewhere."""
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for in_header, values in ((True, header), *((False, other) for other in others)):
        for name, sourced in values.items():
            if name in seen:
                continue
            seen.add(name)
            rows.append(
                {
                    "name": name,
                    "value": _plain(sourced.value, name),
                    "in_header": in_header,
                    **_provenance(sourced.provenance),
                }
            )
    return rows


def _source(source: ConversionInput) -> dict[str, Any]:
    if source.path is not None:
        return {"path": str(source.path), "live_object": None}
    kind = cast("type[Any]", type(source.live_object))
    return {"path": None, "live_object": f"{kind.__module__}.{kind.__qualname__}"}


def _licence(licence: Licence | None) -> dict[str, Any] | None:
    """The licence line: its id, where it was read, and the peer's confirmation."""
    if licence is None:
        return None
    confirmation = licence.confirmation
    return {
        "name": licence.name,
        "spdx": licence.spdx,
        "text": licence.text,
        "gated": licence.gated,
        **_provenance(licence.provenance),
        "confirmed": confirmation is not None,
        "confirmation": None if confirmation is None else asdict(confirmation),
    }


def report_document(
    *,
    source: ConversionInput,
    layer: str,
    package: GeneratedPackage,
    task: UseCaseTask,
    recognition: Recognition,
    files: Mapping[str, str | None],
    acceptance: str,
    findings: Sequence[CheckFinding],
    licence: Licence | None,
    tracebloc_version: str,
) -> dict[str, Any]:
    """The report as a JSON-ready dict.

    ``package`` is the package as written, its header complete. ``files`` maps
    ``model_file``, ``weights`` and ``tokenizer`` to the names written.
    ``acceptance`` is the check's status, ``not_run`` until it has run.
    """
    return {
        "version": REPORT_VERSION,
        "tracebloc_version": tracebloc_version,
        "source": _source(source),
        "layer": layer,
        "family": package.family,
        "task": {
            "category": task.category.value,
            "from_use_case": task.from_use_case,
            "counts": dict(task.counts),
            "class_names": list(task.class_names),
        },
        "values": _value_rows(package.header, package.values, recognition.values),
        "files": {
            "model_file": files["model_file"],
            "entry_file": package.entry_file,
            "members": [generated.name for generated in package.files],
            "weights": files.get("weights"),
            "tokenizer": files.get("tokenizer"),
        },
        "changed_arguments": list(package.changed_arguments),
        "notes": list(package.notes),
        "licence": _licence(licence),
        "acceptance": {
            "status": acceptance,
            "proof": package.proof.value,
            "compared_output": package.compared_output.value,
            "findings": [
                {
                    "check": finding.check,
                    "passed": finding.passed,
                    "detail": finding.detail,
                }
                for finding in findings
            ],
        },
    }


def write_report(
    directory: str | os.PathLike[str], document: Mapping[str, Any]
) -> Path:
    """Write ``document`` to ``directory/tracebloc_conversion.json`` and return its path."""
    path = as_path(directory, "report directory") / REPORT_FILE
    text = json.dumps(document, indent=2, allow_nan=False, ensure_ascii=False)
    path.write_text(text + "\n", encoding="utf-8")
    return path
