"""Weights over the platform's single-request cap, sent in numbered parts.

``check-model/`` takes weights of up to :data:`SINGLE_REQUEST_CAP_BYTES` in its
own request. Larger ones, up to :data:`IN_PARTS_CAP_BYTES`, go to
``check-model/weights-uploads/`` first: the upload is started with the file's
size and SHA-256, each part is sent with its own SHA-256, and once the platform
has checked the whole file ``check-model/`` names the upload as
``weights_upload`` instead of carrying the file.
"""

from __future__ import annotations

import hashlib
import os
import time
from typing import IO, TYPE_CHECKING, Any, BinaryIO, Callable, MutableMapping, cast

from tqdm import tqdm

from tracebloc.api.responses import (
    _extract_error_message,  # pyright: ignore[reportPrivateUsage]
)
from tracebloc.exceptions import APIError
from tracebloc.utils.errors import format_exception

if TYPE_CHECKING:
    from tracebloc.api.multipart import FileSlice

from tracebloc.utils.weights_caps import GIB, IN_PARTS_CAP_BYTES, SINGLE_REQUEST_CAP_BYTES

_UPLOADS = "check-model/weights-uploads/"
_HASH_CHUNK = 8 * 1024 * 1024
#: Chunks the part hashing may fall behind the whole-file hashing.
_HASH_AHEAD = 2
#: The part size the platform answers with; the parts' hashes are taken for it
#: in the pass that hashes the whole file, and again per part for any other.
_EXPECTED_PART_BYTES = 64 * 1024 * 1024
#: A part is at most 64 MiB; at a slow 1 MB/s that is about a minute.
_PART_TIMEOUT_SECONDS = 300
_PART_ATTEMPTS = 3
#: The platform reads the whole file once to check it (minutes at 7 GiB).
_VERIFY_TIMEOUT_SECONDS = 30 * 60
_POLL_SECONDS = (1, 2, 5, 10)


class WeightsUploadError(Exception):
    """The weights could not be sent in parts; the message says why."""


def needs_parts(path: str | os.PathLike[str]) -> bool:
    """Whether the weights at ``path`` are over one request's cap."""
    return os.path.getsize(path) > SINGLE_REQUEST_CAP_BYTES


class _PartHashes:
    """SHA-256 of each ``part_bytes``-long run of the bytes fed to it."""

    def __init__(self, part_bytes: int) -> None:
        self.part_bytes = part_bytes
        self.digests: list[str] = []
        self._current = hashlib.sha256()
        self._filled = 0

    def update(self, chunk: bytes) -> None:
        view = memoryview(chunk)
        while view:
            take = min(len(view), self.part_bytes - self._filled)
            self._current.update(view[:take])
            self._filled += take
            view = view[take:]
            if self._filled == self.part_bytes:
                self._close()

    def finish(self) -> list[str]:
        if self._filled:
            self._close()
        return self.digests

    def _close(self) -> None:
        self.digests.append(self._current.hexdigest())
        self._current = hashlib.sha256()
        self._filled = 0


def _hashes(path: str | os.PathLike[str], part_bytes: int) -> tuple[str, list[str]]:
    """The whole file's SHA-256 and each ``part_bytes`` part's, in one read.
    The parts hash on a second thread, in order, while this one reads and
    hashes the whole; hashlib releases the GIL for large updates, so the two
    run side by side. At most :data:`_HASH_AHEAD` chunks wait for that thread."""
    from collections import deque
    from concurrent.futures import Future, ThreadPoolExecutor

    whole = hashlib.sha256()
    parts = _PartHashes(part_bytes)
    pending: deque[Future[None]] = deque()
    with open(path, "rb") as handle, ThreadPoolExecutor(max_workers=1) as pool:
        for chunk in iter(lambda: handle.read(_HASH_CHUNK), b""):
            pending.append(pool.submit(parts.update, chunk))
            whole.update(chunk)
            while len(pending) > _HASH_AHEAD:
                pending.popleft().result()
        for done in pending:
            done.result()
    return whole.hexdigest(), parts.finish()


def _slice_sha256(handle: BinaryIO, offset: int, length: int) -> str:
    """SHA-256 of ``length`` bytes of ``handle`` from ``offset``, read in chunks."""
    digest = hashlib.sha256()
    handle.seek(offset)
    left = length
    while left:
        chunk = handle.read(min(_HASH_CHUNK, left))
        if not chunk:
            break
        digest.update(chunk)
        left -= len(chunk)
    return digest.hexdigest()


def _json_object(response: Any, *keys: str) -> dict[str, Any]:
    """A 2xx answer's JSON object carrying ``keys``; a
    :class:`WeightsUploadError` when the platform's answer is anything else."""
    try:
        body = response.json()
    except ValueError as error:
        raise WeightsUploadError(
            f"the platform's answer could not be read: {format_exception(error)}"
        ) from error
    if not isinstance(body, dict) or any(key not in body for key in keys):
        raise WeightsUploadError(
            "the platform's answer is not the one expected "
            f"(missing {', '.join(keys) or 'a JSON object'})"
        )
    return cast(dict[str, Any], body)


def _cancel(client: Any, upload_id: str) -> None:
    """Best-effort delete of the upload; the failure that led here is the one
    to report."""
    try:
        client.delete(f"{_UPLOADS}{upload_id}/", raise_on_error=False)
    except APIError:
        pass


def _start(
    client: Any, path: str | os.PathLike[str], sha256: str
) -> dict[str, Any]:
    size = os.path.getsize(path)
    response = client.post(
        _UPLOADS,
        json={
            "size_bytes": size,
            "sha256": sha256,
            "file_name": os.path.basename(os.fspath(path)),
        },
        raise_on_error=False,
    )
    if response.status_code == 404:
        raise WeightsUploadError(
            f"this tracebloc platform takes weights of up to "
            f"{SINGLE_REQUEST_CAP_BYTES / GIB:.0f} GiB; these are {size / GIB:.2f} GiB"
        )
    if response.status_code != 201:
        raise WeightsUploadError(
            f"the upload was refused: {_extract_error_message(response)}"
        )
    try:
        return _json_object(response, "id", "part_bytes", "part_count")
    except WeightsUploadError:
        # The platform created the upload; cancel it if its answer names it.
        try:
            created = response.json()
        except ValueError:
            created = None
        if isinstance(created, dict) and "id" in created:
            _cancel(client, cast(dict[str, Any], created)["id"])
        raise


def _send_part(
    client: Any, upload_id: str, number: int, part: FileSlice, sha256: str
) -> None:
    for attempt in range(1, _PART_ATTEMPTS + 1):
        try:
            response = client.put(
                f"{_UPLOADS}{upload_id}/parts/{number}/",
                files={"part": ("part", part)},
                data={"sha256": sha256},
                raise_on_error=False,
                timeout=_PART_TIMEOUT_SECONDS,
            )
        except APIError as error:
            if attempt == _PART_ATTEMPTS:
                raise WeightsUploadError(
                    f"part {number} was not sent: {format_exception(error)}"
                ) from error
            continue
        if response.status_code == 200:
            return
        if response.status_code < 500 or attempt == _PART_ATTEMPTS:
            raise WeightsUploadError(
                f"part {number} was refused: {_extract_error_message(response)}"
            )


def _wait_until_checked(
    client: Any, upload_id: str, sleep: Callable[[float], None]
) -> None:
    deadline = time.monotonic() + _VERIFY_TIMEOUT_SECONDS
    polls = 0
    while time.monotonic() < deadline:
        try:
            response = client.get(f"{_UPLOADS}{upload_id}/", raise_on_error=False)
        except APIError as error:
            raise WeightsUploadError(
                f"the check could not be followed: {format_exception(error)}"
            ) from error
        if not 200 <= response.status_code < 300:
            raise WeightsUploadError(
                f"the check could not be followed: {_extract_error_message(response)}"
            )
        upload = _json_object(response, "state")
        if upload["state"] == "ready":
            return
        if upload["state"] != "verifying":
            raise WeightsUploadError(
                f"the platform did not take the weights: {upload.get('reason') or upload['state']}"
            )
        sleep(_POLL_SECONDS[min(polls, len(_POLL_SECONDS) - 1)])
        polls += 1
    raise WeightsUploadError("the platform did not finish checking the weights in time")


def send_in_parts(
    client: Any,
    path: str | os.PathLike[str],
    progress: Callable[[int], object] = lambda _sent: None,
    sleep: Callable[[float], None] = time.sleep,
    on_contact: Callable[[], object] = lambda: None,
) -> str:
    """Send the weights at ``path`` in parts and return the upload's id, which
    ``check-model/`` takes as ``weights_upload`` once the platform has checked
    the whole file. ``progress`` is called with each part's byte count.

    The file is hashed once up front, the whole and each expected part
    together; each part is then sent from a slice of the open file.
    ``on_contact`` is called just before the platform is first asked."""
    from tracebloc.api.multipart import FileSlice

    size = os.path.getsize(path)
    if size > IN_PARTS_CAP_BYTES:
        raise WeightsUploadError(
            f"the weights are {size / GIB:.2f} GiB, over the "
            f"{IN_PARTS_CAP_BYTES / GIB:.0f} GiB limit"
        )
    sha256, part_hashes = _hashes(path, _EXPECTED_PART_BYTES)
    on_contact()
    upload = _start(client, path, sha256)
    upload_id, part_bytes = upload["id"], upload["part_bytes"]
    if part_bytes != _EXPECTED_PART_BYTES:
        part_hashes = []
    try:
        with open(path, "rb") as handle:
            for number in range(1, upload["part_count"] + 1):
                offset = (number - 1) * part_bytes
                length = max(0, min(part_bytes, size - offset))
                part_sha256 = (
                    part_hashes[number - 1]
                    if number <= len(part_hashes)
                    else _slice_sha256(handle, offset, length)
                )
                _send_part(
                    client, upload_id, number, FileSlice(handle, offset, length), part_sha256
                )
                progress(length)
        response = client.post(f"{_UPLOADS}{upload_id}/finish/", raise_on_error=False)
        if response.status_code != 202:
            raise WeightsUploadError(
                f"the parts could not be finished: {_extract_error_message(response)}"
            )
        _wait_until_checked(client, upload_id, sleep)
    except BaseException:
        _cancel(client, upload_id)
        raise
    return upload_id


def attach_weights(
    client: Any,
    path: str | os.PathLike[str],
    files: MutableMapping[str, Any],
    values: MutableMapping[str, Any],
    on_contact: Callable[[], object] = lambda: None,
) -> IO[bytes] | None:
    """Put the weights at ``path`` on a ``check-model/`` request: as its
    ``upload_weights`` file within one request's cap, else sent in parts first
    and named as ``weights_upload``. Returns the file it opened, for the caller
    to close. ``on_contact`` is passed on to ``send_in_parts``."""
    if not needs_parts(path):
        handle = open(path, "rb")
        files["upload_weights"] = handle
        return handle
    size = os.path.getsize(path)
    with tqdm(total=size, unit="B", unit_scale=True, desc="Weights upload") as bar:
        values["weights_upload"] = send_in_parts(
            client, path, progress=bar.update, on_contact=on_contact
        )
    return None
