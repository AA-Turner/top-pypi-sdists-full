"""Fetch a model zoo template's pretrained seed weights.

``User.upload_model(name, weights=True)`` uploads the ``<name>_weights.pkl``
beside the template, so a user who picks a seeded zoo template needs that file
first. The seeds live in a private bucket; ``GET zoo-weights/<template>/`` (the
SDK's normal auth) answers ``{"template", "file", "sha256", "size_bytes",
"url", "expires_in"}``, where ``url`` is a short-lived presigned GET on an AWS
host. :func:`fetch_seed_weights` downloads it and writes
``<template>_weights.pkl`` -- the name ``get_paths`` resolves for ``<template>``.

* A stem is not a template: ``bert_base_uncased`` ships in both
  ``text_classification`` and ``sentence_pair_classification``, with a seed
  apiece. So a full id asks ``zoo-weights/<stem>/?category=<category>`` and the
  backend answers the seed built for that category, which must say so
  (``category`` in its record) -- a backend that resolves by the stem alone
  would pass the other category's seed, valid sha and all. A bare stem asks by
  the backend's key alone, as before.
* The presigned GET goes out on the client's session, with its timeout and
  retries, through ``client.get_external``, which sends no tracebloc header:
  the ``Authorization`` header must not reach another host.
* The file is streamed to a temporary file in the target directory, checked
  against ``size_bytes`` and ``sha256``, and only then renamed into place, so a
  failed or corrupt download leaves no partial ``_weights.pkl``.
* A ``<template>_weights.pkl`` already holding those bytes is kept and nothing
  is downloaded (a seed can be GiBs).
* It follows :mod:`tracebloc.fetch`'s rules and shares its manifest: a weights
  or ``.safetensors`` of this stem that no fetch wrote is the user's, and is
  never replaced or left to shadow the seed (``get_paths`` prefers
  ``.safetensors`` over ``.pkl``) -- the fetch refuses instead. An earlier
  fetch's weights of this stem, any extension, are replaced.
  ``fetch_zoo_template`` and ``fetch_model`` replace a seed like any other
  fetched weights, so fetch the template first.

The presigned host is not one of the tracebloc hosts the embedded notebook pod
may reach, so there the download fails with a message saying so.

:func:`skipped_seed_warning` is ``upload_model``'s guard for the other side
(#767): a seeded template uploaded without ``weights=True`` trains from random
weights, so the upload names the seed and how to fetch it.
"""

from __future__ import annotations

import hashlib
import os
import re
import zipfile
from typing import TYPE_CHECKING, Any, Protocol, TypedDict, cast
from urllib.parse import urlsplit

import requests

from ..api.responses import extract_error_message
from ..exceptions import APIError

# The seed is staged and recorded exactly as a fetch's parts are (module
# docstring), so these helpers are shared with ``fetch`` on purpose.
from ..fetch import _CHUNK  # pyright: ignore[reportPrivateUsage]
from ..fetch import _clear_abandoned_temps  # pyright: ignore[reportPrivateUsage]
from ..fetch import _read_manifest  # pyright: ignore[reportPrivateUsage]
from ..fetch import _remove_stale  # pyright: ignore[reportPrivateUsage]
from ..fetch import _stage  # pyright: ignore[reportPrivateUsage]
from ..fetch import _write_manifest  # pyright: ignore[reportPrivateUsage]
from ..fetch import expected_names, zoo_template_stem

from ..utils.errors import format_exception, print_error

if TYPE_CHECKING:
    from _hashlib import HASH


#: The backend's seed key: a zoo template's file stem.
_STEM = re.compile(r"[a-z0-9_]{1,128}")
_SHA256 = re.compile(r"[0-9a-f]{64}")
#: Every seeded zoo template names its own seed file, ``<stem>_weights.pkl``,
#: in its text (the upload instructions in its docstring), so the name survives
#: a renamed copy such as ``distilgpt2_bs4.py``.
_SEED_FILE = re.compile(r"(?<![A-Za-z0-9_])([a-z0-9_]{1,128})_weights\.pkl\b")
#: Every zoo template declares its ``category`` and ``framework`` at module
#: level; with its stem they are its id.
_DECLARED = re.compile(
    r"^(category|framework)\s*=\s*[\"']([a-z0-9_]{1,128})[\"']\s*$", re.M
)

_POD_HINT = (
    "The tracebloc notebook pod can reach only tracebloc hosts, not AWS, so "
    "a seed cannot be fetched there: run fetch_seed_weights on your own "
    "machine, then upload_model(..., weights=True) from there."
)


class SeedClient(Protocol):
    """The two ``TraceblocClient`` calls a seed fetch makes."""

    def get(self, path: str, **kwargs: Any) -> requests.Response: ...

    def get_external(self, url: str, *, stream: bool = False) -> requests.Response: ...


class SeedRecord(TypedDict):
    """The backend's seed record, as :func:`_describe` has validated it."""

    file: str
    size_bytes: int
    sha256: str
    url: str


def _sha256_of(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(_CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _describe(client: SeedClient, stem: str, category: str | None = None) -> SeedRecord:
    """The backend's seed record for ``stem`` -- the one built for ``category``
    when given -- validated."""
    query = {"params": {"category": category}} if category else {}
    response = client.get(f"zoo-weights/{stem}/", raise_on_error=False, **query)
    if response.status_code == 404:
        which = f"{category}/.../{stem}" if category else stem
        raise APIError(
            404,
            f"The model zoo has no pretrained seed for template {which!r}. "
            "Upload the template with weights=False, or with your own "
            f"{stem}_weights file.",
        )
    if not response.ok:
        # The backend refuses the notebook pod's token (403): say why.
        hint = f" {_POD_HINT}" if response.status_code == 403 else ""
        raise APIError(
            response.status_code,
            f"Asking for the seed of {stem!r} failed ({response.status_code}): "
            f"{extract_error_message(response)}.{hint}",
        )
    try:
        payload: object = response.json()
    except ValueError:
        payload = None
    # A JSON object's keys are strings.
    body = cast("dict[str, object]", payload) if isinstance(payload, dict) else {}
    size, sha, url = body.get("size_bytes"), body.get("sha256"), body.get("url")
    if not (
        body.get("file") == f"{stem}_weights.pkl"
        and isinstance(size, int)
        and not isinstance(size, bool)
        and size >= 0
        and isinstance(sha, str)
        and _SHA256.fullmatch(sha)
        and isinstance(url, str)
        and urlsplit(url).scheme in ("http", "https")
    ):
        raise APIError(
            response.status_code,
            f"The backend's seed record for {stem!r} is malformed; nothing "
            "was written.",
        )
    if category and body.get("category") != category:
        raise APIError(
            response.status_code,
            f"Asked for the {category} seed of {stem!r}, the backend answered "
            f"one built for {body.get('category')!r}: it does not resolve seeds "
            "by category yet, and a stem can ship in several categories with a "
            "seed apiece. Nothing was written.",
        )
    # Validated above: the fields SeedRecord names hold its types.
    return cast(SeedRecord, body)


def _refuse_foreign_weights(
    directory: str, stem: str, fetched_before: set[str], record: SeedRecord
) -> bool:
    """``True`` when ``<stem>_weights.pkl`` already holds the seed. Refuses a
    weights file of ``stem`` no fetch wrote that the seed would replace, or
    that ``get_paths`` would pick instead of it."""
    target = f"{stem}_weights.pkl"
    names = (target, f"{stem}_weights.safetensors")
    present = os.path.join(directory, target)
    # The size first: hashing a GiB file that is plainly not the seed is waste.
    have_seed = (
        os.path.isfile(present)
        and os.path.getsize(present) == record["size_bytes"]
        and _sha256_of(present) == record["sha256"]
    )
    foreign = sorted(
        name
        for name in names
        if name not in fetched_before
        and os.path.lexists(os.path.join(directory, name))
        and not (name == target and have_seed)
    )
    if foreign:
        raise FileExistsError(
            f"{directory} already holds {foreign}, which no tracebloc fetch "
            "wrote; fetch_seed_weights will not overwrite them or leave them "
            "to shadow the seed. Move them, or pass another directory=."
        )
    return have_seed


def _open_presigned(client: SeedClient, url: str) -> requests.Response:
    host = urlsplit(url).hostname
    try:
        response = client.get_external(url, stream=True)
    except requests.RequestException as error:
        raise APIError(
            0,
            f"Could not reach the seed download host {host}: "
            f"{format_exception(error)}. {_POD_HINT}",
        ) from error
    if not response.ok:
        status = response.status_code
        response.close()
        raise APIError(
            status,
            f"The seed download from {host} was refused ({status}). The link "
            "is short-lived, so call fetch_seed_weights again; if it is refused "
            "again, the seed is not downloadable yet -- tell tracebloc support.",
        )
    return response


def _verify(tmp: str, record: SeedRecord, digest: HASH) -> None:
    size = os.path.getsize(tmp)
    if size != record["size_bytes"]:
        problem = f"{size} bytes, expected {record['size_bytes']}"
    elif digest.hexdigest() != record["sha256"]:
        problem = f"sha256 {digest.hexdigest()}, expected {record['sha256']}"
    else:
        return
    raise APIError(
        0, f"The downloaded seed is corrupt ({problem}); nothing was written."
    )


def fetch_seed_weights(client: SeedClient, template: str, directory: str = ".") -> str:
    """Download ``template``'s pretrained seed to ``<stem>_weights.pkl`` in
    ``directory``; see the module docstring. Returns that file's path.

    ``template`` is a zoo template's stem (``resnet_18``) or its full id
    (``image_classification/pytorch/resnet_18``). Pass the full id: a stem can
    ship in several categories, and only the id says whose seed is wanted.

    Raises:
        ValueError: ``template`` is neither.
        FileNotFoundError: ``directory`` is not a directory.
        FileExistsError: ``directory`` holds a weights file of this stem no
            fetch wrote; nothing is downloaded or changed.
        APIError: No seed for ``template`` (404), the backend refused the call
            or sent a malformed record, the download host was unreachable or
            refused the link, or the bytes failed the size / sha256 check
            (``status_code`` 0) -- nothing is written.
    """
    stem = zoo_template_stem(template)
    category = template.split("/")[0] if stem else None
    stem = stem or template
    # A caller can still pass a non-str ``template`` at runtime.
    if not isinstance(stem, str) or not _STEM.fullmatch(stem):  # pyright: ignore[reportUnnecessaryIsInstance]
        raise ValueError(
            "template must be a model zoo template's name like 'resnet_18' or "
            f"its id like 'image_classification/pytorch/resnet_18', got {template!r}."
        )
    if not os.path.isdir(directory or "."):
        raise FileNotFoundError(
            f"{directory!r} is not a directory; create it, or pass another directory=."
        )
    record = _describe(client, stem, category)
    names = expected_names(stem)["weights"]
    target = os.path.join(directory, f"{stem}_weights.pkl")
    manifest = _read_manifest(directory)
    listed = manifest.get(stem)
    # The manifest lists file names; only a fetch writes it.
    fetched_before: set[str] = set(cast("list[str]", listed)) if isinstance(listed, list) else set()
    seed = os.path.basename(target)
    have_seed = _refuse_foreign_weights(directory, stem, fetched_before, record)
    if not have_seed:
        _clear_abandoned_temps(directory)
        digest = hashlib.sha256()
        response = _open_presigned(client, record["url"])
        tmp = _stage(response, directory, digest)
        try:
            _verify(tmp, record, digest)
            # Write-ahead, as fetch._fetch_parts: the manifest lists the seed
            # before it lands, so a failure past here is finished by a re-run.
            manifest[stem] = sorted(fetched_before | {seed})
            _write_manifest(directory, manifest)
            os.replace(tmp, target)
        except BaseException:
            if os.path.exists(tmp):
                os.remove(tmp)
            raise
    # An earlier fetch's other weights of this stem would pair with the
    # template; only a fetch's own, so the user's ``.pth`` is left alone.
    _remove_stale(directory, [n for n in names if n in fetched_before], keep=seed)
    owned = {name for name in fetched_before if name not in names}
    if not have_seed or seed in fetched_before:
        owned.add(seed)
    if owned or stem in manifest:
        manifest[stem] = sorted(owned)
        _write_manifest(directory, manifest)
    return target


def _model_source(model_file_path: str) -> str:
    """The model's text: the ``.py``, or a folder template's ``.py`` members."""
    if model_file_path.endswith(".zip"):
        with zipfile.ZipFile(model_file_path) as archive:
            return "\n".join(
                archive.read(name).decode("utf-8-sig", "replace")
                for name in archive.namelist()
                if name.endswith(".py")
            )
    with open(model_file_path, encoding="utf-8-sig", errors="replace") as handle:
        return handle.read()


def seed_template_of(model_file_path: str) -> str | None:
    """The zoo template stem whose seed ``model_file_path`` names, or ``None``.

    Read from the file's text, not its name: a renamed copy keeps it, and a
    model of the user's own that only shares a template's name does not name
    the seed. Several names, none the file's own stem, are ambiguous: ``None``.
    """
    names = set(_SEED_FILE.findall(_model_source(model_file_path)))
    if len(names) == 1:
        return names.pop()
    stem = os.path.splitext(os.path.basename(model_file_path))[0]
    return stem if stem in names else None


def _template_id_of(model_file_path: str, stem: str) -> str | None:
    """The zoo id of the template ``model_file_path`` is, from the ``category``
    and ``framework`` it declares, or ``None`` when it does not declare exactly
    one of each."""
    declared: dict[str, set[str]] = {}
    for name, value in _DECLARED.findall(_model_source(model_file_path)):
        declared.setdefault(name, set()).add(value)
    if any(len(declared.get(name, ())) != 1 for name in ("category", "framework")):
        return None
    folder = "/model" if model_file_path.endswith(".zip") else ""
    template_id = (
        f"{next(iter(declared['category']))}/{next(iter(declared['framework']))}"
        f"/{stem}{folder}"
    )
    return template_id if zoo_template_stem(template_id) == stem else None


def skipped_seed_warning(client: SeedClient, model_file_path: str) -> str | None:
    """The warning for uploading ``model_file_path`` without weights when it is
    a zoo template with a seed in the store, else ``None``.

    Best effort: an unreadable file, or a lookup the backend fails (no seed,
    refused, unreachable, malformed: :class:`APIError`), is ``None`` -- never
    an error, and never a warning the backend did not confirm.
    """
    try:
        template = seed_template_of(model_file_path)
        if template is None:
            return None
        # By the template's id where it declares one: its stem alone can name
        # another category's seed (``bert_base_uncased``).
        fetch_as = _template_id_of(model_file_path, template) or template
    except Exception:  # noqa: BLE001 - the user's file or archive, after its upload succeeded
        return None
    category = fetch_as.split("/")[0] if fetch_as != template else None
    try:
        _describe(client, template, category)
    except APIError:
        return None
    directory = os.path.dirname(model_file_path) or "."
    stem = os.path.splitext(os.path.basename(model_file_path))[0]
    rename = (
        ""
        if stem == template
        else f", rename {template}_weights.pkl to {stem}_weights.pkl"
    )
    return (
        f"Warning: '{stem}' is the model zoo template '{template}', which has "
        "pretrained seed weights, but it was uploaded without them: this model "
        "will train from random weights. To start from the seed, run "
        f"user.fetch_seed_weights({fetch_as!r}, directory={directory!r}){rename}, "
        f"then user.upload_model({os.path.join(directory, stem)!r}, weights=True)."
    )


def warn_if_seed_skipped(client: SeedClient, model_file_path: str, weights: bool) -> None:
    """``upload_model``'s hook: print :func:`skipped_seed_warning` after an
    upload without weights (``weights`` false), when there is one."""
    warning = None if weights else skipped_seed_warning(client, model_file_path)
    if warning:
        print_error(text=warning, color="yellow")
