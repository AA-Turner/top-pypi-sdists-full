"""Linking a model the backend already stores.

The Run tab checks a model on the backend's ``check-model/checks/``, which
stores it. ``User.link_model_dataset(dataset, model=... | template=...)`` links
that stored copy instead of one the SDK uploads: the model is fetched and
checked here exactly as :meth:`User.upload_model` checks it -- the training plan
needs its framework, input shape and batch size -- but never uploaded, and the
link request names it (``stored_model`` / ``template``) in place of
``model_name`` + ``file_type``. The backend links it with the values its stored
check read off the file, and answers with the stored name the experiment
starts with.

A library entry (``library_model_id=`` with ``library_version=`` and, to start
from weights, ``weights_file_id=``; the model and weights file by the key the
library lists, or by numeric id) is fetched and checked the same way and
linked by what was given: the backend runs the upload checks on it again for the
dataset and answers with the stored name of the copy those checks keep.

Pure helpers, no ``User`` state: the user module keeps the orchestration.
"""

from __future__ import annotations

import atexit
import os
import shutil
import tempfile
from collections.abc import Mapping
from typing import Any, Protocol, cast

from ..api.responses import error_code, error_text
from ..exceptions import DatasetLinkingError
from .library import LibraryRef


#: ``fetch_model``'s ``{"model": path, "weights": path | None, "tokenizer": path | None}``.
Paths = Mapping[str, str | None]
#: The link request's reference to a stored model: its field and the value.
Reference = dict[str, Any]


class Fetcher(Protocol):
    """The ``User`` fetches :func:`fetch_stored_model` calls."""

    def fetch_model(self, model_name: str, directory: str = ".") -> Paths: ...

    def fetch_zoo_template(
        self, template_id: str, dataset: str, directory: str = "."
    ) -> Paths: ...

    def fetch_library_model(
        self,
        library_model_id: LibraryRef,
        library_version: int,
        weights_file_id: LibraryRef | None = None,
        directory: str = ".",
    ) -> Paths: ...


# The link request's field for each kind of stored model.
STORED_MODEL = "stored_model"
TEMPLATE = "template"
LIBRARY_MODEL_ID = "library_model_id"
LIBRARY_VERSION = "library_version"
WEIGHTS_FILE_ID = "weights_file_id"

#: The ``code`` of each refusal of a library link the backend names, and what
#: the person does about it. Its ``message`` comes first.
LIBRARY_REFUSAL_HINTS = {
    "LIBRARY_PICK_NOT_FOUND": (
        "Pick it again from your library: the model, version or weights file "
        "may have been deleted, or its use case no longer allows downloading "
        "its weights."
    ),
    "LIBRARY_PICK_CHECK_FAILED": (
        "Upload a fixed version of the model, then link that version."
    ),
    "ONE_MODEL_NAME": "Link one model at a time.",
    "MANDATORY_FIELDS": "Pass library_model_id with library_version.",
}

#: The backend's ``LOAD_FAILED`` for a stored model means it holds no live check
#: of the caller's under that name -- never checked, expired, or someone else's.
#: Uploading from the notebook again (``REUPLOAD_HINT``) is not the way back.
STORED_MODEL_HINT = (
    "The platform has no live check of this model of yours: check it again in "
    "the Run drawer, then link it."
)


def library_pick(
    library_model_id: Any, library_version: Any, weights_file_id: Any
) -> Reference | None:
    """The link reference to a library entry, or ``None`` when none is named.
    The model and weights file go as given, key or id: the backend takes
    either in ``library_model_id`` / ``weights_file_id``. A version or weights
    file without its model, or a model without its version, is a
    :class:`DatasetLinkingError`."""
    if library_model_id is None:
        if library_version is not None or weights_file_id is not None:
            raise DatasetLinkingError(
                "Pass library_model_id= with library_version= and "
                "weights_file_id=."
            )
        return None
    if library_version is None:
        raise DatasetLinkingError(
            "Pass library_version= with library_model_id=: the version's number "
            "your library lists."
        )
    pick: Reference = {LIBRARY_MODEL_ID: library_model_id, LIBRARY_VERSION: library_version}
    if weights_file_id is not None:
        pick[WEIGHTS_FILE_ID] = weights_file_id
    return pick


def raise_library_refusal(response: Any, reference: Mapping[str, Any] | None) -> None:
    """Raise the :class:`DatasetLinkingError` for a refused link of the library
    entry ``reference`` names, when the backend names the refusal by its
    ``code``; any other answer is left to the general link mapping."""
    if not reference or LIBRARY_MODEL_ID not in reference:
        return
    if response.status_code < 400:
        return
    try:
        answer: object = response.json()
    except ValueError:
        return
    if not isinstance(answer, dict):
        return
    body = cast("dict[str, Any]", answer)  # a JSON object
    code = error_code(body)
    if code not in LIBRARY_REFUSAL_HINTS:
        return
    message = error_text(body)
    hint = LIBRARY_REFUSAL_HINTS[code]
    raise DatasetLinkingError(f"{message}\n{hint}" if message else hint)


def fetch_stored_model(
    user: Fetcher,
    dataset_id: str,
    model: str | None,
    template: str | None,
    directory: str | None,
    library: Mapping[str, Any] | None = None,
) -> tuple[str, Paths, Reference]:
    """Fetch the stored model into ``directory`` (a new temporary one if None).

    ``library`` is :func:`library_pick`'s reference to a library entry.
    Returns ``(stem, paths, reference)``: the path ``upload_model``'s checks
    take, :func:`tracebloc.fetch.fetch_model`'s ``paths``, and the link
    request's reference to the model. More than one of ``model``, ``template``
    and ``library`` is a :class:`DatasetLinkingError`, raised before anything
    is fetched.
    """
    if sum(named is not None for named in (model, template, library)) > 1:
        raise DatasetLinkingError(
            "Pass one of model=, template= or library_model_id= to "
            "link_model_dataset, not more."
        )
    if directory is None:
        directory = tempfile.mkdtemp(prefix="tracebloc-link-")
        # The linked files are read again after linking (the training plan's
        # model path), so the directory outlives the call: it goes with the
        # interpreter. A directory the caller named is theirs and stays.
        atexit.register(shutil.rmtree, directory, ignore_errors=True)
    if library is not None:
        paths = user.fetch_library_model(
            library[LIBRARY_MODEL_ID],
            library[LIBRARY_VERSION],
            library.get(WEIGHTS_FILE_ID),
            directory=directory,
        )
        stem = os.path.splitext(_model_path(paths))[0]
        return _posix_stem(stem), paths, dict(library)
    if template is not None:
        paths = user.fetch_zoo_template(template, dataset_id, directory=directory)
        stem = os.path.splitext(_model_path(paths))[0]
        return _posix_stem(stem), paths, {TEMPLATE: template}
    assert model is not None, "one of model=, template= or library_model_id= is named"
    paths = user.fetch_model(model, directory=directory)
    return _posix_stem(os.path.join(directory, model)), paths, {STORED_MODEL: model}


def _model_path(paths: Paths) -> str:
    """The fetched model's path: every fetch writes the model part."""
    path = paths["model"]
    assert path is not None, "a fetch always writes the model"
    return path


def _posix_stem(path: str) -> str:
    """``path`` with POSIX separators. Every stem goes through here: the checks
    downstream split it on "/", and ``get_paths`` prefixes ``./`` to a path
    with no "/", so a Windows stem would resolve to no file."""
    return path.replace(os.sep, "/")


def stored_link_request(dataset_id: str, reference: Mapping[str, Any]) -> dict[str, Any]:
    """The link request for a stored model: the model is named, and nothing
    else about it is sent -- the backend uses its stored check's values."""
    return {"dataset_key": dataset_id, "type": "linking_dataset", **reference}


def stored_model_identity(content: Mapping[str, Any]) -> tuple[str, str]:
    """``(model_name, file_type)`` of the stored model a passed link names.

    A :class:`DatasetLinkingError` when the answer names none: an older
    backend that cannot link a stored model ignores the reference, and an
    experiment must never start under a guessed name.
    """
    name: object = content.get("model_name")
    file_type: object = content.get("file_type")
    if not isinstance(name, str) or not name or not isinstance(file_type, str):
        raise DatasetLinkingError(
            "Linking Failed! The platform did not name the stored model it "
            "linked; it may not support linking a stored model yet."
        )
    return name, file_type
