"""Checks that run on this machine and report a structured result.

``trains`` is the Run drawer's **Trainable** check. It runs the
upload's own local training step (``raw_upload_failure``: the smoke
training loop, then the averaging round-trip, skipped where the upload skips
it) and never uploads anything. Each check runs in a new Python process
(:mod:`tracebloc.utils.fresh_process`), so a model file that changes torch, or
crashes, cannot fail the next model.

When the check itself fails, and not the model, the one finding's ``param`` is
:data:`CHECK_ITSELF`. No finding about a model carries that value.

Under IPython it emits the result as a ``display_data`` output whose MIME
bundle carries the payload under :data:`CHECK_RESULT_MIME`, plus a
``text/plain`` line for a person reading the notebook. The payload is the
backend's ``CheckModelResults`` component (``schema/openapi.yaml``) with one
``trains`` row, bounded the way ``check-model/checks/`` bounds its own: at
most :data:`MAX_FINDINGS` rows, :data:`MAX_FIELD_CHARS` characters per
string, and ``truncated`` when anything was cut.

The result is produced by code the user controls, in the user's own kernel,
so it is a **UI gate only**. The Run drawer re-applies the bounds itself, and
nothing server-side reads the kernel's verdict.
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Mapping, Sequence
from typing import Protocol, TypedDict, cast

from tracebloc.raw_mode.frame_recording import raw_upload_failure
from tracebloc.utils import fresh_process
from tracebloc.utils.errors import format_exception
from tracebloc.utils.model_loading import remove_tmp_file
from tracebloc.utils.warnings_once import warnings_once

#: The ``display_data`` MIME type the payload travels under. Versioned: a
#: change to the payload's shape is a new type, never an edit to this one.
CHECK_RESULT_MIME = "application/vnd.tracebloc.check-result.v1+json"

# The bounds of ``check-model/checks/`` (backend
# ``experiments/services/check_model_results.py``). The contract test pins
# them against the committed schema's descriptions.
MAX_FINDINGS = 20
MAX_FIELD_CHARS = 200
MAX_TEXT_CHARS = 1000
ELLIPSIS = "…"

TRAINS = "trains"
PASSED = "passed"
FAILED = "failed"

_FINDING_KEYS = ("param", "expected", "expected_why", "found", "found_why", "fix")
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")

#: ``findings[0].param`` when the check itself failed: it says nothing about the model.
CHECK_ITSELF = "check"

# One row per place the step can stop: (param, expected, fix).
_ROWS = {
    "model": (
        "model file",
        "a model file that passes the checks run before training",
        "Fix the model file as the message says, then run the check again.",
    ),
    "weights": (
        "weights",
        "the weights file loads onto the model",
        "Check the weights file matches the model file, then run the check again.",
    ),
    "training": (
        "training",
        "one training pass on dummy data completes",
        "Fix the model or loss as the message says, then run the check again.",
    ),
    "averaging": (
        "averaging",
        "the trained weights average and load back onto the model",
        "Make every trainable parameter's shape fixed by the model file, "
        "then run the check again.",
    ),
    "model_type": (
        "model_type",
        "a model_type this task's training step supports",
        "Set model_type in the model file to a supported value, then run the "
        "check again.",
    ),
    CHECK_ITSELF: (
        CHECK_ITSELF,
        "the check runs to its end",
        "The check itself failed, not your model. Run the check again.",
    ),
}

#: One finding row: each of :data:`_FINDING_KEYS`, a string or ``None``.
Finding = dict[str, "str | None"]

#: ``(phase, message)`` or ``(phase, message, fix)``; see :func:`build_payload`.
Outcome = tuple[str, str] | tuple[str, str, "str | None"]


class TrainsCheck(TypedDict):
    """The one ``trains`` row of a ``CheckModelResults`` body."""

    id: str
    state: str
    duration_ms: int | None
    findings: list[Finding]
    truncated: bool


class CheckModelResults(TypedDict):
    """The backend's ``CheckModelResults`` component, as :func:`build_payload` fills it."""

    check_status: bool
    text: str | None
    model_name: None
    parameter_count: int | None
    checks: list[TrainsCheck]


class _Closable(Protocol):
    def close(self) -> None: ...


class _CheckTask(Protocol):
    """What :func:`trains` reads of the upload's task handler (an upload ``Model``)."""

    failure_reason: str | None
    framework: str
    model: object
    progress_bar: _Closable
    tmp_dir_path: str

    def copy_weights_if_enabled(self) -> bool: ...

    def run_training_step(self) -> tuple[str, BaseException] | None: ...


def trains(
    model_name: str, weights: bool = False, tokenizer: str | None = None, *, display: bool = True
) -> CheckModelResults:
    """Run the local training step and return a ``CheckModelResults`` dict.

    Args:
        model_name: The model file, as for ``User.upload_model``: a path
            without the ``.py`` extension.
        weights: Also stage and load the companion weights file, as
            ``upload_model(weights=True)`` does.
        tokenizer: Optional ``tokenizer.json`` path, as for ``upload_model``.
        display: Emit the result as a ``display_data`` output when running
            under IPython. Outside a kernel nothing is displayed.

    Nothing is uploaded and no session is needed. The check runs in a new
    Python process, which holds the model's memory and frees it at the end. A
    model the step refuses is reported as a ``failed`` row, not raised; the
    general file checks that run first still raise ``ModelValidationError``
    exactly as the upload does. A check that cannot finish is a ``failed`` row
    whose ``param`` is :data:`CHECK_ITSELF`.
    """
    arguments = {
        # A name that is no string is refused there, with the upload's message.
        "model_name": model_name if isinstance(model_name, str) else None,  # pyright: ignore[reportUnnecessaryIsInstance]
        "weights": bool(weights),
        "tokenizer": None if tokenizer is None else str(tokenizer),
    }
    error: Exception | None = None
    try:
        answer = json.loads(fresh_process.call(f"{__name__}:answer", arguments))
        payload = cast(CheckModelResults, answer["payload"])
        if answer["raised"] is not None:
            error = fresh_process.rebuilt_error(*answer["raised"])
    except fresh_process.ProcessFailedError as failure:
        payload = build_payload(
            outcome=(CHECK_ITSELF, str(failure)), duration_ms=None, parameter_count=None
        )
    if display:
        _display(payload)
    if error is not None:
        raise error
    return payload


def answer(model_name: str, weights: bool, tokenizer: str | None) -> bytes:
    """What the check's own process gives back: ``payload``, and ``raised``, the
    ``[class name, message]`` of an error ``trains`` raises after showing it."""
    payload, error = _check(model_name, weights, tokenizer)
    raised = None if error is None else [type(error).__name__, str(error)]
    return json.dumps({"payload": payload, "raised": raised}).encode()


@warnings_once()
def _check(
    model_name: str, weights: bool, tokenizer: str | None
) -> tuple[CheckModelResults, Exception | None]:
    """The check in this process: its payload, and the error to raise after it."""
    # Imported here: ``tracebloc.user`` is the SDK's import root, and this
    # module must stay importable on its own.
    from tracebloc.user import User

    # ``User``'s own entry points for this module, private to the SDK.
    user = User._for_local_checks()  # pyright: ignore[reportPrivateUsage]
    try:
        # The registry picks the handler's class, so it is read through _CheckTask.
        task = cast(
            _CheckTask,
            user._prepare_model_check(model_name, weights, tokenizer),  # pyright: ignore[reportPrivateUsage]
        )
    except (Exception, SystemExit) as raised:  # noqa: BLE001 - reported here, raised by trains
        # The file failed the checks that run before training (the backend's
        # Structure reports the same). Trains cannot run, so it fails with
        # that message -- never a silent absence -- and the error is raised
        # as ``upload_model`` would raise it.
        error = raised if isinstance(raised, Exception) else fresh_process.ended_python()
        bar = getattr(user, "_User__progress_bar", None)
        if bar is not None:
            bar.close()
        # The general checks stage the model into a temp dir before the
        # steps that can still fail here (validation params, handler lookup,
        # the handler's constructor); the ``finally`` below never runs for
        # them, so remove it now.
        staged = getattr(user, "_User__general_checks_obj", None)
        staged_path = getattr(staged, "tmp_file_path", None)
        if staged_path:
            remove_tmp_file(tmp_dir_path=staged_path)
        return _failed("model", error), error
    started = time.monotonic()
    try:
        try:
            outcome = _training_outcome(task)
        except SystemExit:
            outcome = _outcome("training", fresh_process.ended_python())
        payload = build_payload(
            outcome=outcome,
            duration_ms=int((time.monotonic() - started) * 1000),
            parameter_count=_parameter_count(task),
        )
    finally:
        task.progress_bar.close()
        remove_tmp_file(tmp_dir_path=task.tmp_dir_path)
    return payload, None


def _training_outcome(task: _CheckTask) -> Outcome | None:
    if not task.copy_weights_if_enabled():
        return "weights", task.failure_reason or "the weights did not load"
    failure: tuple[str, BaseException] | None = raw_upload_failure(task)
    return None if failure is None else _outcome(*failure)


def _outcome(phase: str, error: BaseException) -> tuple[str, str, str | None]:
    """``(phase, message, fix)``; ``fix`` is the error's own, if it names one."""
    return phase, format_exception(error), getattr(error, "fix", None)


def _failed(phase: str, error: BaseException) -> CheckModelResults:
    return build_payload(
        outcome=_outcome(phase, error),
        duration_ms=None,
        parameter_count=None,
    )


def build_payload(
    *, outcome: Outcome | None, duration_ms: int | None, parameter_count: int | None
) -> CheckModelResults:
    """The bounded ``CheckModelResults`` body for one ``trains`` row.

    ``outcome`` is ``None`` for a pass, else ``(phase, message)`` or
    ``(phase, message, fix)``; a ``fix`` replaces the row's own when set.
    """
    findings: list[Finding] = []
    text = ""
    if outcome is not None:
        phase, message, *own_fix = outcome
        param, expected, fix = _ROWS.get(phase, _ROWS["training"])
        fix = next((f for f in own_fix if f), fix)
        text = _sanitise(message)
        findings.append(
            {
                "param": param,
                "expected": expected,
                "expected_why": None,
                "found": text,
                "found_why": None,
                "fix": fix,
            }
        )
    rows, truncated = bound_findings(findings)
    check: TrainsCheck = {
        "id": TRAINS,
        "state": PASSED if outcome is None else FAILED,
        "duration_ms": duration_ms,
        "findings": rows,
        "truncated": truncated,
    }
    return {
        "check_status": outcome is None,
        "text": clip(text, MAX_TEXT_CHARS)[0],
        # The backend's stored name; the kernel stores nothing.
        "model_name": None,
        "parameter_count": parameter_count,
        "checks": [check],
    }


def clip(value: object, limit: int = MAX_FIELD_CHARS) -> tuple[str | None, bool]:
    """``(value, was_cut)``: ``value`` cut to ``limit`` characters, ending in
    an ellipsis. ``None`` passes through."""
    if value is None:
        return None, False
    value = str(value)
    if len(value) <= limit:
        return value, False
    return value[: limit - 1] + ELLIPSIS, True


def bound_findings(findings: Sequence[Mapping[str, object]]) -> tuple[list[Finding], bool]:
    """``(rows, truncated)``: at most ``MAX_FINDINGS`` rows, every string
    clipped, and ``truncated`` when anything was cut."""
    truncated = len(findings) > MAX_FINDINGS
    rows: list[Finding] = []
    for finding in findings[:MAX_FINDINGS]:
        row: Finding = {}
        for key in _FINDING_KEYS:
            row[key], cut = clip(finding.get(key))
            truncated = truncated or cut
        rows.append(row)
    return rows, truncated


def summary(payload: CheckModelResults) -> str:
    """The ``text/plain`` line shown beside the payload."""
    check = payload["checks"][0]
    if check["state"] == PASSED:
        line = f"Trains: passed in {check['duration_ms']} ms"
        if payload["parameter_count"] is not None:
            line += f", {payload['parameter_count']:,} parameters"
        return line + "."
    row = check["findings"][0]
    if row["param"] == CHECK_ITSELF:
        return f"{row['fix']} What happened: {row['found']}."
    return f"Trains: failed at {row['param']}: {row['found']}"


def _sanitise(message: object) -> str:
    """One line, no control characters: never a traceback."""
    return " ".join(_CONTROL.sub(" ", str(message)).split())


def _parameter_count(task: _CheckTask) -> int | None:
    """PyTorch models only, as the backend's ``parameter_count``."""
    from tracebloc.utils.constants import PYTORCH_FRAMEWORK
    from tracebloc.utils.model_params import get_model_params_count

    if task.framework != PYTORCH_FRAMEWORK:
        return None
    try:
        return int(get_model_params_count(framework=task.framework, model=task.model))
    except Exception:  # noqa: BLE001 - counts through the user's own model code
        return None


def _display(payload: CheckModelResults) -> None:
    # IPython is there only under a kernel; no extra installs it, so nor does
    # the type-check environment.
    try:
        from IPython import get_ipython  # pyright: ignore[reportMissingImports, reportUnknownVariableType]
        from IPython.display import display  # pyright: ignore[reportMissingImports, reportUnknownVariableType]
    except ImportError:
        return
    if get_ipython() is None:
        return
    display({CHECK_RESULT_MIME: payload, "text/plain": summary(payload)}, raw=True)
