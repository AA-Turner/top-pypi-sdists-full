"""A conversion in its own Python process, and its outcome brought back.

The converter runs the peer's code to check it (:mod:`tracebloc.convert.gate`).
:func:`convert_path` runs that in a new process
(:mod:`tracebloc.utils.fresh_process`), which also holds the checkpoint's memory
and frees it. The outcome comes back without the tensors and source trees the
converter worked on: linking converts from the peer's path again.
"""

from __future__ import annotations

import copyreg
import io
import os
import pickle
from collections.abc import Mapping
from dataclasses import asdict, replace
from pathlib import Path
from types import MappingProxyType
from typing import Any, cast

from tracebloc.convert import interfaces
from tracebloc.convert.gate import (
    ConversionOutcome,
    _tracebloc_version,  # pyright: ignore[reportPrivateUsage]
    convert_here,
    header_refusal,
    resolve_model_file,
)
from tracebloc.convert.interfaces import (
    ConversionRefusedError,
    ConverterWiringError,
    RefusalCause,
    UseCaseTask,
)
from tracebloc.convert.licence import Confirmation, LicenceConfirmation, confirm_licence
from tracebloc.convert.package import as_path
from tracebloc.convert.report import report_document, write_report
from tracebloc.exceptions import ModelValidationError
from tracebloc.utils import fresh_process
from tracebloc.utils.constants import TaskCategory

#: What of the converter's working state comes back: names and counts.
_PLAIN = (str, int, float, bool, type(None), Path)


def runs_code(model: Any) -> bool:
    """Whether converting ``model`` runs the peer's code in this process.

    Not for a file whose header passes, which goes up unchanged, nor for a path
    with nothing there. A live object's code already is in this process.
    """
    if not isinstance(model, (str, os.PathLike)) or not os.fspath(model):
        return False
    path = Path(cast("str | os.PathLike[str]", model))
    file = resolve_model_file(path)
    return path.exists() if file is None else header_refusal(file) is not None


def convert_path(
    path: str | os.PathLike[str],
    *,
    task: UseCaseTask | None,
    out_dir: str | os.PathLike[str] | None,
    licence_confirmed: Confirmation,
    confirmed_by: str | None,
) -> ConversionOutcome:
    """``gate.convert_here(path, ...)`` in a new process.

    A ``licence_confirmed`` that asks the peer is called here, once the
    conversion is done.
    """
    asks = callable(licence_confirmed)
    record = isinstance(licence_confirmed, LicenceConfirmation)
    arguments = {
        "path": os.fspath(path),
        "task": None if task is None else _task_as_json(task),
        "out_dir": None if out_dir is None else str(as_path(out_dir, "output directory (out_dir)")),
        "confirmed": asdict(licence_confirmed) if record else licence_confirmed is True,
        "confirmed_by": confirmed_by,
    }
    try:
        kind, *answer = _loads(fresh_process.call(f"{__name__}:answer", arguments))
    except fresh_process.ProcessFailedError as error:
        raise ModelValidationError(
            f"The conversion itself failed, not your model: {error}. Run it again."
        ) from error
    if kind == "refused":
        raise ConversionRefusedError(RefusalCause(answer[0]), answer[1])
    if kind == "raised":
        name, message = answer
        if name == ConverterWiringError.__name__:
            raise ConverterWiringError(message)
        raise fresh_process.rebuilt_error(name, message)
    outcome = cast(ConversionOutcome, answer[0])
    return _asked(outcome, licence_confirmed, confirmed_by) if asks else outcome


def answer(
    path: str,
    task: dict[str, Any] | None,
    out_dir: str | None,
    confirmed: bool | dict[str, Any],
    confirmed_by: str | None,
) -> bytes:
    """What the conversion's own process gives back: its outcome or its refusal."""
    try:
        outcome = convert_here(
            path,
            task=None if task is None else _task_from_json(task),
            out_dir=out_dir,
            licence_confirmed=(
                LicenceConfirmation(**confirmed) if isinstance(confirmed, dict) else confirmed
            ),
            confirmed_by=confirmed_by,
        )
    except ConversionRefusedError as error:
        return _dumps(("refused", error.cause.value, error.message))
    except (Exception, SystemExit) as raised:  # noqa: BLE001 - raised again in the caller's process
        error = raised if isinstance(raised, Exception) else fresh_process.ended_python()
        return _dumps(("raised", type(error).__name__, str(error)))
    return _dumps(("outcome", _light(outcome)))


def _asked(
    outcome: ConversionOutcome, confirmed: Confirmation, by: str | None
) -> ConversionOutcome:
    """``outcome`` with the peer's own answer recorded, in it and in its report."""
    licence = confirm_licence(outcome.licence, confirmed, by)
    if not outcome.converted or licence is outcome.licence:
        return outcome
    package, task, written = outcome.package, outcome.task, outcome.written
    recognition, report = outcome.recognition, outcome.report
    assert package and task and written and recognition and report, "a converted model has these"
    document = report_document(
        source=outcome.source,
        layer=outcome.layer.value,
        package=package,
        task=task,
        recognition=recognition,
        files={
            "model_file": written.model_file.name,
            "weights": written.weights.name if written.weights else None,
            "tokenizer": written.tokenizer.name if written.tokenizer else None,
        },
        acceptance=outcome.acceptance.status.value,
        findings=outcome.acceptance.findings or (),
        licence=licence,
        tracebloc_version=_tracebloc_version(),
    )
    write_report(report.parent, document)
    return replace(outcome, licence=licence)


def _light(outcome: ConversionOutcome) -> ConversionOutcome:
    recognition = outcome.recognition
    if recognition is None:
        return outcome
    state = {name: value for name, value in recognition.state.items() if isinstance(value, _PLAIN)}
    return replace(outcome, recognition=replace(recognition, state=state))


def _task_as_json(task: UseCaseTask) -> dict[str, Any]:
    return {
        "category": task.category.value,
        "from_use_case": task.from_use_case,
        "counts": dict(task.counts),
        "class_names": list(task.class_names),
    }


def _task_from_json(task: Mapping[str, Any]) -> UseCaseTask:
    return UseCaseTask(
        TaskCategory(task["category"]),
        from_use_case=task["from_use_case"],
        counts=task["counts"],
        class_names=tuple(task["class_names"]),
    )


def _proxy(mapping: MappingProxyType[str, Any]) -> tuple[Any, tuple[dict[str, Any]]]:
    return interfaces._frozen, (dict(mapping),)  # pyright: ignore[reportPrivateUsage]


def _dumps(value: Any) -> bytes:
    stream = io.BytesIO()
    pickler = pickle.Pickler(stream)
    pickler.dispatch_table = copyreg.dispatch_table.copy()
    pickler.dispatch_table[MappingProxyType] = _proxy
    pickler.dump(value)
    return stream.getvalue()


def _ours(module_name: str) -> bool:
    return module_name.split(".")[0] in ("tracebloc", "pathlib")


class _OutcomeReader(pickle.Unpickler):
    """Reads the converter's own types and paths, and nothing that runs code."""

    def find_class(self, module_name: str, global_name: str, /) -> Any:
        found = super().find_class(module_name, global_name) if _ours(module_name) else None
        frozen = interfaces._frozen  # pyright: ignore[reportPrivateUsage]
        if found is frozen or (isinstance(found, type) and _ours(found.__module__)):
            return cast(Any, found)
        raise pickle.UnpicklingError(f"{module_name}.{global_name} is not part of an outcome")


def _loads(content: bytes) -> Any:
    return _OutcomeReader(io.BytesIO(content)).load()
