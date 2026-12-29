"""Fetch the model uploaded from the Run tab into this directory, or the
model zoo template picked there (:func:`fetch_zoo_template`).

The browser posts the model file once, to the backend's
``check-model/checks/``, and the notebook pod reads its copy back with
``GET check-model/uploads/<model_name>/<part>/`` -- the one egress the pod has.
:func:`fetch_model` makes those GETs and writes each part under the file name
``get_paths`` resolves, so ``tracebloc.checks.trains(model_name, ...)`` and
``User.upload_model(model_name, ...)`` find them:

* ``<model_name>.py`` (or ``.zip``),
* ``<model_name>_weights.safetensors`` -- the backend stores weights as
  ``_weights.pth`` whatever the bytes are, and it names the part by its bytes
  (``Content-Disposition``), so SafeTensors weights arrive as ``.safetensors``
  and legacy ones as ``.pth`` / ``.pkl``,
* ``<model_name>_tokenizer.json``.

``model_name`` is the name the Run tab sent to ``check-model/checks/``: the
uploaded file's name without ``.py`` / ``.zip`` (``resnet (1)`` for
``resnet (1).py``), NOT the uuid-prefixed ``model_name`` that endpoint answers
with.

The file name comes from the backend, but it is only ACCEPTED if it is one of
those exact names for ``model_name``: nothing the server says can put a file
anywhere else. Each part is streamed to a temporary file in the same directory
and only once EVERY part is in hand are they renamed into place, so a failed
download -- of any part -- leaves the directory exactly as it was: never a
truncated file, and never a new model beside an older fetch's weights.
Renaming several files cannot be one atomic step, so if a rename, a stale-part
removal or the manifest write fails part-way the fetch raises, removes its
temporary files, and leaves only files the manifest lists: re-running
``fetch_model`` completes the fetch rather than refusing its own output.

A re-fetch must not leave an older fetch's part behind (``get_paths`` prefers
``.safetensors`` over ``.pth`` and ``.zip`` over ``.py``, so a stale one would
win silently), and it must never delete a file the user put there. Both hold
because every fetch records what it wrote in :data:`MANIFEST` in the same
directory, and only a file that manifest lists -- and that is one of the names
above -- is ever removed or overwritten. If the directory already holds one of
those names that no fetch wrote (the user's own ``resnet.py``, say), the fetch
refuses before downloading anything, and the file is untouched.

:func:`fetch_zoo_template` is the same fetch for a zoo template, from ``GET
model-zoo/templates/<part>/?dataset=<key>&template=<id>``: the backend serves it
at the zoo commit the notebook image pins, and only for a template its
``model-zoo/`` list offers for that dataset. It writes ``<stem>.py`` (``.zip``
for a folder template) and ``<stem>_tokenizer.json`` under the same rules and
the same manifest, and never a weights file -- so an earlier fetch's weights of
the same stem are removed, as for an upload without weights.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import time
from collections.abc import Iterable, Mapping
from typing import TYPE_CHECKING, Dict, Optional, cast
from urllib.parse import quote

import requests

from .api.responses import extract_error_message as _error_message
from .exceptions import APIError
from .utils.errors import format_exception

if TYPE_CHECKING:
    from _hashlib import HASH
    from .client import TraceblocClient

PARTS = ("model", "weights", "tokenizer")

#: What this module wrote, per ``model_name``, in the target directory.
MANIFEST = ".tracebloc_fetch.json"

#: The backend's own rule (``experiments/services/run_tab_upload_service.py``):
#: at most 64 characters; letters, digits, space and ``_ . - ( ) [ ] + , = @ ~``;
#: starting with a letter, digit or ``_``; no trailing ``.`` or space, no ``..``.
_SAFE_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9 _.()\[\]+,=@~-]{0,63}")
_FILENAME = re.compile(r'filename="([^"]+)"')
#: The backend's zoo template id rule (``experiments/data/sync_model_zoo_index.py``).
_TEMPLATE_ID = re.compile(r"[a-z0-9_]+/[a-z0-9_]+/[a-z0-9_]+(/model)?")
#: A dataset key: sent as a query parameter, so no more than a plain token.
_DATASET_KEY = re.compile(r"[A-Za-z0-9_.:-]{1,255}")
_CHUNK = 1024 * 1024
_TEMP_PREFIX = ".tracebloc-fetch-"
#: A temporary file untouched this long belongs to a fetch that was killed.
_ABANDONED_AFTER_SECONDS = 24 * 60 * 60


def is_safe_model_name(name: object) -> bool:
    return (
        isinstance(name, str)
        and bool(_SAFE_NAME.fullmatch(name))
        and ".." not in name
        and not name.endswith((" ", "."))
    )


def expected_names(model_name: str) -> Dict[str, tuple[str, ...]]:
    """Every file name each part may be written under, in ``get_paths`` order."""
    return {
        "model": (f"{model_name}.py", f"{model_name}.zip"),
        "weights": tuple(f"{model_name}_weights{ext}" for ext in (".safetensors", ".pth", ".pkl")),
        "tokenizer": (f"{model_name}_tokenizer.json",),
    }


def model_file_stem(name: object) -> Optional[str]:
    """The stem of ``name`` when it is a model file under a plain file stem
    (``<stem>.py`` or ``<stem>.zip``), else ``None``."""
    for ext in (".py", ".zip"):
        if isinstance(name, str) and name.endswith(ext):
            stem = name[: -len(ext)]
            return stem if is_safe_model_name(stem) else None
    return None


def _served_name(response: requests.Response, allowed: tuple[str, ...] | None) -> str:
    """The part's served name: one of ``allowed``, or any plain model file if ``None``."""
    header = response.headers.get("Content-Disposition", "")
    match = _FILENAME.search(header)
    name = match.group(1) if match else ""
    if allowed is None:
        accepted = model_file_stem(name) is not None
        expected = "a model file <name>.py or <name>.zip"
    else:
        accepted = name in allowed
        expected = f"one of {list(allowed)}"
    if not accepted:
        raise APIError(
            response.status_code,
            f"The backend named this file {name!r}, which is not {expected}; "
            "nothing was written.",
        )
    return name


def _expected_length(response: requests.Response) -> Optional[int]:
    """The body's length in bytes as ``iter_content`` will yield it, or ``None``
    when that cannot be known: no ``Content-Length``, or a ``Content-Encoding``
    that ``iter_content`` decodes, so the header counts different bytes."""
    headers = response.headers
    if headers.get("Content-Encoding", "identity").strip().lower() != "identity":
        return None
    try:
        length = int(headers.get("Content-Length", ""))
    except (TypeError, ValueError):
        return None
    return length if length >= 0 else None


def _stage(response: requests.Response, directory: str, digest: HASH | None = None) -> str:
    """Stream ``response`` into a temporary file in ``directory``; return its path.
    Each chunk also feeds ``digest`` (a ``hashlib`` object), when one is given."""
    tmp = None
    try:
        # Inside the try: a missing or unwritable ``directory`` raises here,
        # and the streamed GET must still be closed.
        fd, tmp = tempfile.mkstemp(dir=directory or ".", prefix=_TEMP_PREFIX)
        expected = _expected_length(response)
        received = 0
        with os.fdopen(fd, "wb") as out:
            try:
                for chunk in response.iter_content(chunk_size=_CHUNK):
                    if chunk:
                        out.write(chunk)
                        received += len(chunk)
                        if digest is not None:
                            digest.update(chunk)
            except requests.RequestException as error:
                # ``stream=True`` returns after the headers, so a connection
                # dropped mid-body is raised here, past the client's handler.
                raise APIError(
                    0, f"The download was interrupted: {format_exception(error)}"
                ) from error
        # urllib3 1.x ends a body cut short by the server without raising (2.x
        # raises IncompleteRead, handled above), and ``requests`` is not pinned
        # to either, so the length is checked here rather than trusted.
        if expected is not None and received != expected:
            raise APIError(
                0,
                f"The download was interrupted: received {received} of "
                f"{expected} bytes.",
            )
    except BaseException:
        if tmp and os.path.exists(tmp):
            os.remove(tmp)
        raise
    finally:
        response.close()
    return tmp


def _clear_abandoned_temps(directory: str) -> None:
    """Remove temporary files a killed fetch left behind (a weights part can be
    GiBs). Only this module's prefix, and only files older than
    :data:`_ABANDONED_AFTER_SECONDS`, so a fetch running beside this one into
    the same directory keeps its own. Best-effort: a file that cannot be
    removed is left for the next fetch."""
    cutoff = time.time() - _ABANDONED_AFTER_SECONDS
    try:
        entries = os.listdir(directory or ".")
    except OSError:
        return
    for name in entries:
        if not name.startswith(_TEMP_PREFIX):
            continue
        path = os.path.join(directory, name)
        try:
            if os.path.isfile(path) and not os.path.islink(path) and (
                os.path.getmtime(path) < cutoff
            ):
                os.remove(path)
        except OSError:
            pass


def _read_manifest(directory: str) -> dict[str, object]:
    """The manifest, or ``{}`` if it is missing or unreadable -- which only ever
    means "delete nothing"."""
    try:
        with open(os.path.join(directory, MANIFEST), encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return {}
    return cast("dict[str, object]", data) if isinstance(data, dict) else {}  # JSON keys are str


def _write_manifest(directory: str, manifest: dict[str, object]) -> None:
    fd, tmp = tempfile.mkstemp(dir=directory or ".", prefix=_TEMP_PREFIX)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            json.dump(manifest, out, indent=2, sort_keys=True)
        os.replace(tmp, os.path.join(directory, MANIFEST))
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def _refuse_foreign_files(
    directory: str, names: Mapping[str, tuple[str, ...]], fetched_before: set[str]
) -> None:
    """Refuse a directory holding any of this model's part names that no fetch
    wrote: those are the user's, and are never overwritten or deleted."""
    foreign = sorted(
        name
        for candidates in names.values()
        for name in candidates
        if name not in fetched_before
        and os.path.lexists(os.path.join(directory, name))
    )
    if foreign:
        raise FileExistsError(
            # Worded without a function name: fetch_model and
            # fetch_zoo_template both reach this refusal.
            f"{directory} already holds {foreign}, which no fetch wrote; it "
            "will not overwrite or delete them. Move them, or pass another "
            "directory=."
        )


def _remove_stale(directory: str, names: Iterable[str], keep: Optional[str] = None) -> None:
    """Drop an earlier fetch's copy of a part, so ``get_paths`` never pairs the
    new model with an older upload's weights. Only reached once
    ``_refuse_foreign_files`` has established that every one of these names
    present was written by a fetch."""
    for name in names:
        if name != keep:
            path = os.path.join(directory, name)
            if os.path.isfile(path):
                os.remove(path)


def _discard(staged: Mapping[str, tuple[str, str] | None]) -> None:
    """Remove every staged temporary file that has not been renamed into place."""
    for entry in staged.values():
        if entry and os.path.exists(entry[1]):
            os.remove(entry[1])


def _download(
    client: TraceblocClient, path: str, params: Mapping[str, str | int] | None, part: str,
    allowed: tuple[str, ...] | None, directory: str, what: str,
) -> tuple[str, str] | None:
    """GET one part: ``None`` when the backend has no such part (404), else
    ``(name, tmp)``. ``what`` names the thing fetched, for the error."""
    response = client.get(path, params=params, raise_on_error=False, stream=True)
    if response.status_code == 404:
        response.close()
        return None
    if not response.ok:
        # The server's own reason (a throttle's retry-after, a scope refusal)
        # is what tells the user what to do; read it before closing. The GET
        # is streamed, so reading that body can itself fail mid-transfer: the
        # refusal still raises ``APIError`` and the response is still closed.
        try:
            message = _error_message(response)
        except requests.RequestException:
            message = getattr(response, "reason", "") or "Unknown error"
        finally:
            response.close()
        raise APIError(
            response.status_code,
            f"Fetching the {part} of {what} failed "
            f"({response.status_code}): {message}",
        )
    try:
        name = _served_name(response, allowed)
    except APIError:
        response.close()
        raise
    return name, _stage(response, directory)


def _fetch_parts(client: TraceblocClient, stem: Optional[str], requests_by_part: Mapping[str, tuple[str, Mapping[str, str | int] | None]], directory: str, what: str, missing: str, missing_weights: Optional[str] = None):
    """Download ``requests_by_part`` (``{part: (path, params)}``) into
    ``directory`` under ``stem``'s names; see the module docstring. A ``stem``
    of ``None`` is the one the backend names the model part with.

    Every one of :data:`PARTS` is accounted for: a part with no request, or
    whose GET is a 404, is absent, and an earlier fetch's copy of it is removed
    so ``get_paths`` never pairs it with the new model. A 404 on the model
    raises ``APIError(404, missing)``, and on the weights ``missing_weights``, if given.
    """
    # Before any request: every GET spends one of the endpoint's throttle.
    if not os.path.isdir(directory or "."):
        raise FileNotFoundError(
            f"{directory!r} is not a directory; create it, or pass another "
            "directory=."
        )
    _clear_abandoned_temps(directory)
    # Download every part before touching any existing file: a failure on a
    # later part must not leave the new model beside an older fetch's weights.
    staged: dict[str, tuple[str, str] | None] = {}
    try:
        if stem is None:
            path, params = requests_by_part["model"]
            staged["model"] = _download(client, path, params, "model", None, directory, what)
            if staged["model"] is None:
                raise APIError(404, missing)
            stem = cast(str, model_file_stem(staged["model"][0]))  # _served_name took a model file
        names = expected_names(stem)
        manifest = _read_manifest(directory)
        listed = manifest.get(stem)
        fetched_before = set(cast("list[str]", listed)) if isinstance(listed, list) else set[str]()
        _refuse_foreign_files(directory, names, fetched_before)
        for part in PARTS:
            if part in staged:
                continue
            if part not in requests_by_part:
                staged[part] = None
                continue
            path, params = requests_by_part[part]
            staged[part] = _download(client, path, params, part, names[part], directory, what)
            refusal = {"model": missing, "weights": missing_weights}.get(part)
            if refusal and staged[part] is None:
                raise APIError(404, refusal)
    except BaseException:
        _discard(staged)
        raise
    # Write-ahead: before any rename, the manifest lists every name this fetch
    # may leave on disk, on top of what earlier fetches wrote. The renames and
    # removals below are several filesystem operations and cannot be atomic
    # together, so if one of them -- or the final manifest write -- fails, the
    # directory holds only files a manifest lists, and re-running the fetch
    # finishes the job instead of refusing the fetch's own output as foreign.
    incoming = {entry[0] for entry in staged.values() if entry}
    try:
        manifest[stem] = sorted(fetched_before | incoming)
        _write_manifest(directory, manifest)
    except BaseException:
        _discard(staged)
        raise
    written: Dict[str, Optional[str]] = {}
    try:
        for part in PARTS:
            entry = staged[part]
            if entry is None:
                _remove_stale(directory, names[part])
                written[part] = None
                continue
            name, tmp = entry
            path = os.path.join(directory, name)
            os.replace(tmp, path)
            _remove_stale(directory, names[part], keep=name)
            written[part] = path
    except BaseException:
        _discard(staged)
        raise
    manifest[stem] = sorted(os.path.basename(path) for path in written.values() if path)
    _write_manifest(directory, manifest)
    return written


def fetch_model(
    client: TraceblocClient, model_name: str, directory: str = "."
) -> Dict[str, Optional[str]]:
    """Download ``model_name``'s parts into ``directory``; see the module docstring.

    Returns ``{"model": path, "weights": path | None, "tokenizer": path | None}``.

    Raises:
        ValueError: ``model_name`` is not a plain file stem.
        FileNotFoundError: ``directory`` is not a directory; nothing is
            requested.
        FileExistsError: ``directory`` holds a file of one of the names above
            that no fetch wrote; nothing is downloaded or changed.
        APIError: The backend has no live upload of ``model_name`` for this
            account (404 on the model), refused the call, named a file this
            function would not write, or the download was interrupted or
            came up short of its ``Content-Length`` (``status_code`` 0).
    """
    if not is_safe_model_name(model_name):
        raise ValueError(
            "model_name must be the uploaded file's name without .py / .zip: "
            "at most 64 characters of letters, digits, space and _ . - ( ) [ ] "
            f"+ , = @ ~, starting with a letter, digit or _, got {model_name!r}."
        )
    base = f"check-model/uploads/{quote(model_name, safe='')}"
    return _fetch_parts(
        client,
        model_name,
        {part: (f"{base}/{part}/", None) for part in PARTS},
        directory,
        what=repr(model_name),
        missing=(
            f"No uploaded model named {model_name!r} for this account. "
            "Upload it from the Run drawer and let its checks pass; an "
            "upload can be fetched for 24 hours after that."
        ),
    )


def zoo_template_stem(template_id: object) -> Optional[str]:
    """The file stem ``template_id`` is written under, or ``None`` if it is not
    a zoo template id: ``<category>/<framework>/<name>`` (stem ``<name>``) or
    ``<category>/<framework>/<folder>/model`` (stem ``<folder>``, a ``.zip``)."""
    if not isinstance(template_id, str) or not _TEMPLATE_ID.fullmatch(template_id):
        return None
    return template_id.split("/")[2]


def fetch_zoo_template(
    client: TraceblocClient, template_id: str, dataset: str, directory: str = "."
) -> Dict[str, Optional[str]]:
    """Download the model zoo template ``template_id`` into ``directory``.

    The backend serves it at the zoo commit the notebook image pins, and only
    for a template ``model-zoo/?dataset=<dataset>`` lists. Writes
    ``<stem>.py`` -- ``<folder>.zip`` for a folder template such as the YOLOs --
    and, when the template ships one, ``<stem>_tokenizer.json``: the names
    ``get_paths`` and ``tracebloc.checks.trains`` look for. The same safety
    rules as :func:`fetch_model` -- the file lands only under those names, a
    failed download changes nothing, a file no fetch wrote is never touched --
    and it shares that function's manifest, so a zoo template replaces an
    earlier fetch of the same stem, weights included.

    Returns ``{"model": path, "weights": None, "tokenizer": path | None}``.

    Raises:
        ValueError: ``template_id`` is not a zoo template id, or ``dataset``
            is not a dataset key.
        FileNotFoundError / FileExistsError: as :func:`fetch_model`.
        APIError: The template is not listed for ``dataset``, or the dataset
            is not this account's to read (404 on the model); the backend
            refused the call or could not read the zoo (503); or the download
            was interrupted.
    """
    stem = zoo_template_stem(template_id)
    if stem is None:
        raise ValueError(
            "template_id must be a ready-made model's id from the Run drawer's "
            "list, like 'image_classification/pytorch/resnet_18', got "
            f"{template_id!r}."
        )
    # A caller can still pass a non-str ``dataset`` at runtime.
    if not isinstance(dataset, str) or not _DATASET_KEY.fullmatch(dataset):  # pyright: ignore[reportUnnecessaryIsInstance]
        raise ValueError(f"dataset must be the dataset's key, got {dataset!r}.")
    params = {"dataset": dataset, "template": template_id}
    return _fetch_parts(
        client,
        stem,
        {
            "model": ("model-zoo/templates/model/", params),
            "tokenizer": ("model-zoo/templates/tokenizer/", params),
        },
        directory,
        what=f"ready-made model {template_id!r}",
        missing=(
            f"There is no ready-made model {template_id!r} for dataset "
            f"{dataset!r} that this account can read. Pick one from the Run "
            "drawer's list for this dataset."
        ),
    )
