"""``upload_model``'s front door: any model in, the file today's upload takes out.

A ``.py`` or ``.zip`` whose header today's checks accept goes down today's path
untouched. Anything else (a Hugging Face folder, a checkpoint, the peer's own
code, a live object) goes through the converter, whose package is uploaded
only once its acceptance check passed and its licence is confirmed. The use
case's task comes from ``dataset_id``: ``dataset/<dataset_id>/task/`` answers
it for a dataset the peer can link a model to, and its 404 refuses any other.
"""

from __future__ import annotations

import contextlib
import io
import os
from dataclasses import dataclass
from typing import Any, Mapping, cast
from urllib.parse import quote

from tracebloc.convert.gate import (
    ConversionOutcome,
    convert,
    resolve_model_file,
    upload_file_for,
)
from tracebloc.convert.interfaces import COUNT_NAMES, UseCaseTask
from tracebloc.convert.licence import ask_to_confirm
from tracebloc.exceptions import APIError, ModelValidationError
from tracebloc.utils.constants import TaskCategory
from tracebloc.utils.errors import format_exception
from tracebloc.validation.header_rules import NO_OUTPUT_CLASSES

#: A dataset's category and counts, for a dataset the peer can link a model to.
DATASET_TASK_PATH = "dataset/{dataset_id}/task/"
#: ``licence_confirmed``'s default: ask the peer, in a notebook only.
ASK = "ask"


@dataclass(frozen=True)
class UploadInput:
    """What today's upload is called with, and the conversion behind it."""

    model_name: Any
    weights: bool
    tokenizer: str | None
    conversion: ConversionOutcome | None = None

    @property
    def arguments(self) -> tuple[Any, bool, str | None]:
        return self.model_name, self.weights, self.tokenizer


def _json(response: Any, what: str) -> Any:
    """``response``'s JSON body, or an ``APIError`` saying ``what`` was unreadable."""
    try:
        return response.json()
    except ValueError as error:
        raise APIError(
            response.status_code,
            f"{what} could not be read (unreadable answer: {format_exception(error)})",
        ) from error


def _category(dataset: Mapping[str, Any], dataset_id: str) -> TaskCategory:
    try:
        return TaskCategory(dataset["category"])
    except (KeyError, ValueError) as error:
        raise APIError(
            200,
            f"dataset '{dataset_id}' has no known task category "
            f"({format_exception(error)})",
        ) from error


def _not_found(dataset_id: str) -> ModelValidationError:
    return ModelValidationError(
        f"'{dataset_id}' is not the key of a dataset you can link a model to, so "
        "its task is unknown. Check the dataset key on the use case's page."
    )


def dataset_task(client: Any, dataset_id: str) -> UseCaseTask:
    """The task of ``dataset_id``, a dataset the peer can link a model to.

    Its category, and every count the server records for it; a class count
    only for a task with a class per label. A 404 is the dataset's refusal.
    """
    path = DATASET_TASK_PATH.format(dataset_id=quote(str(dataset_id), safe=""))
    response = client.get(path, raise_on_error=False)
    if response.status_code == 404:
        raise _not_found(dataset_id)
    what = f"the task of dataset '{dataset_id}'"
    if response.status_code != 200:
        raise APIError(response.status_code, f"{what} could not be read")
    body = _json(response, what)
    if not isinstance(body, Mapping):
        raise APIError(200, f"{what} could not be read (unreadable answer: {body!r})")
    body = cast("Mapping[str, Any]", body)  # a JSON object's keys are strings
    category = _category(body, dataset_id)
    counts = {name: body[name] for name in COUNT_NAMES if body.get(name) is not None}
    if category in NO_OUTPUT_CLASSES:
        counts.pop("output_classes", None)
    try:
        return UseCaseTask(category, from_use_case=True, counts=counts)
    except ValueError as error:
        raise APIError(
            200,
            f"{what} could not be read (unreadable answer: {format_exception(error)})",
        ) from error


def _todays_path(model: Any) -> bool:
    """True for what today's upload takes as it is, or refuses with today's message."""
    if not isinstance(model, (str, os.PathLike)):
        return (
            type(model).__module__ == "builtins"
        )  # None, a number, a list: not a model
    path = cast("str | os.PathLike[str]", model)
    if not os.fspath(path).strip():
        return True
    return resolve_model_file(path) is None and not os.path.exists(path)


def refuse_unsendable(outcome: ConversionOutcome) -> None:
    """The upload's refusals of a converted package, before its checks run.

    The rule is :func:`upload_file_for`'s; its licence line is printed once,
    when the package is sent.
    """
    with contextlib.redirect_stdout(io.StringIO()):
        upload_file_for(str(outcome.model_file), outcome)


def for_upload(
    model: Any,
    weights: bool,
    tokenizer: str | None,
    *,
    task: UseCaseTask | None,
    licence_confirmed: Any,
    confirmed_by: str | None,
) -> UploadInput:
    """What today's upload is called with for ``model``: a path or a live object."""
    if _todays_path(model):
        return UploadInput(model, weights, tokenizer)
    if licence_confirmed == ASK:
        licence_confirmed = ask_to_confirm
    outcome = convert(
        model,
        task=task,
        licence_confirmed=licence_confirmed,
        confirmed_by=confirmed_by,
    )
    if not outcome.converted:
        return UploadInput(model, weights, tokenizer)
    refuse_unsendable(outcome)
    written = outcome.written
    assert written is not None, "a converted model's package is written"
    shipped = str(written.tokenizer) if written.tokenizer else tokenizer
    return UploadInput(
        outcome.model_name, written.weights is not None, shipped, outcome
    )
