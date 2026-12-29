"""Fetch a library entry -- a version of your own model or of a ready-made model,
and optionally a weights file on it -- by the keys ``model-library/`` lists, from
``GET model-library/<key>/versions/<number>/<part>/``. A model's or weights
file's numeric id works in place of its key.

It is :func:`tracebloc.fetch.fetch_model`'s fetch, with two differences. The
files are named after the model, so the stem is the one the backend names the
model part with, accepted only as a plain file stem; that part is downloaded
before the directory is checked for foreign files, and discarded if the check
refuses. And a weights file asked for and not served is a refusal: it was
deleted, or its use case no longer allows downloading it, and the run must not
start from random weights instead.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

# fetch_model's fetch, with the library's ids (see the module docstring).
from ..fetch import _fetch_parts  # pyright: ignore[reportPrivateUsage]

if TYPE_CHECKING:
    from ..client import TraceblocClient


#: A library model's or weights file's key as the backend issues it: twelve
#: URL-safe characters, never all digits (that would read as an id).
_LIBRARY_KEY = re.compile(r"[A-Za-z0-9_-]{12}")
_DIGITS = "0123456789"

#: A library model or weights file: its ``key``, or its numeric ``id``.
LibraryRef = str | int


def _library_id(value: object, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(
            f"{name} must be the positive integer your library lists, got {value!r}."
        )
    return value


def _library_ref(value: object, name: str) -> LibraryRef:
    """``value`` as it goes into the path or query: a key, or a positive id."""
    if isinstance(value, str) and _LIBRARY_KEY.fullmatch(value) and value.strip(_DIGITS):
        return value
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    raise ValueError(
        f"{name} must be the key your library lists (12 characters) or its "
        f"positive integer id, got {value!r}."
    )


def fetch_library_model(
    client: TraceblocClient,
    library_model_id: LibraryRef,
    library_version: int,
    weights_file_id: LibraryRef | None = None,
    directory: str = ".",
) -> dict[str, str | None]:
    """Download version ``library_version`` of the model ``library_model_id``
    from your library (or a ready-made model) into ``directory``, with the
    weights file ``weights_file_id`` when one is given.

    These are what ``model-library/`` lists: the model's ``key``, a version's
    number, and a weights file's ``key`` on that version. A model's or weights
    file's numeric ``id`` still works in place of its key. The backend
    serves only an entry a run could start from: your own model, or a
    ready-made one, and a weights file you may use, which for trained weights
    means while their use case allows downloading them. Writes
    ``<name>.py`` (or ``.zip``), ``<name>_weights.<ext>`` and
    ``<name>_tokenizer.json`` under the model's name, with the same safety
    rules and manifest as :func:`tracebloc.fetch.fetch_model` (see the module docstring for the
    differences).

    Returns ``{"model": path, "weights": path | None, "tokenizer": path | None}``.

    Raises:
        ValueError: A model or weights file is neither a key nor a positive
            integer id, or the version is not a positive integer.
        FileNotFoundError / FileExistsError: as :func:`fetch_model`.
        APIError: No such model or version for this account (404 on the
            model), no such weights file on it for this account (404 on the
            weights), the backend refused the call or named a file this
            function would not write, or the download was interrupted.
    """
    model_id = _library_ref(library_model_id, "library_model_id")
    version = _library_id(library_version, "library_version")
    base = f"model-library/{model_id}/versions/{version}"
    requests_by_part: dict[str, tuple[str, Mapping[str, LibraryRef] | None]] = {
        "model": (f"{base}/model/", None),
        "tokenizer": (f"{base}/tokenizer/", None),
    }
    missing = (
        f"Your library has no version {version} of model {model_id} that "
        "you can use. Pick it again from your library."
    )
    missing_weights = None
    if weights_file_id is not None:
        weights_id = _library_ref(weights_file_id, "weights_file_id")
        requests_by_part["weights"] = (
            f"{base}/weights/",
            {"weights_file_id": weights_id},
        )
        missing_weights = (
            f"Your library has no weights file {weights_id} on version {version} "
            f"of model {model_id} that you can use: it was deleted, or its use "
            "case no longer allows downloading its weights."
        )
    return _fetch_parts(
        client,
        None,
        requests_by_part,
        directory,
        what=f"version {version} of library model {model_id}",
        missing=missing,
        missing_weights=missing_weights,
    )


def user_fetch_library_model(
    self: Any,
    library_model_id: LibraryRef,
    library_version: int,
    weights_file_id: LibraryRef | None = None,
    directory: str = ".",
) -> dict[str, str | None]:
    """``User.fetch_library_model``: a version of a model in your library, or of
    a ready-made model, by the keys (or ids) your library lists. See
    :func:`fetch_library_model`."""
    return fetch_library_model(
        self._User__session_client(),
        library_model_id,
        library_version,
        weights_file_id,
        directory,
    )
