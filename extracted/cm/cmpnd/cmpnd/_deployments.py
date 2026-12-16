"""Deployment reads behind ``cmpnd.Client``: the record list, one record, its stored source and its typed metadata."""

from __future__ import annotations

import builtins
import io
import tokenize
import warnings
import zipfile
from collections.abc import Mapping
from pathlib import Path, PurePosixPath
from typing import Any, Protocol

from cmpnd_ingest.endpoints import Endpoints

from . import _http, configuration
from .deployment_metadata import DeploymentMetadataError, DeploymentSignatureResponse

MAX_DEPLOYMENTS_PER_PAGE = 500


class _JSONReader(Protocol):
    def get(self, path: str) -> Any: ...


def read_signature(client: _JSONReader, deployment_id: str) -> DeploymentSignatureResponse:
    """Read one deployment's persisted signature through an existing client."""
    value = client.get(f"/api/v1/deployments/{deployment_id}/signature")
    response = DeploymentSignatureResponse.from_dict(value)
    if response.deployment_id != deployment_id:
        raise DeploymentMetadataError(
            f"response deployment_id {response.deployment_id!r} does not match {deployment_id!r}"
        )
    return response


def get_signature(
    deployment_id: str,
    *,
    api_key: str,
    endpoint: str | Endpoints,
    timeout: float | None = None,
) -> DeploymentSignatureResponse:
    """Read one deployment's persisted signature with explicit credentials."""
    client = (
        _http.ApiClient(api_key, endpoint) if timeout is None else _http.ApiClient(api_key, endpoint, timeout=timeout)
    )
    return read_signature(client, deployment_id)


class DeploymentList(builtins.list[dict[str, Any]]):
    """One page of deployments, a list with the cursor of the page after it.

    ``next_cursor`` is ``None`` on the last page. Pass it as ``cursor=`` to read
    the next page.
    """

    next_cursor: str | None = None

    @classmethod
    def of(cls, answer: Mapping[str, Any]) -> DeploymentList:
        """The page a list answered."""
        page = cls(answer.get("deployments") or [])
        cursor = answer.get("next_cursor")
        page.next_cursor = cursor if isinstance(cursor, str) and cursor else None
        return page


def list_deployments(
    *,
    status: str | None = None,
    since: str | None = None,
    limit: int = 50,
    offset: int = 0,
    cursor: str | None = None,
    api_key: str,
    endpoint: str | Endpoints,
) -> dict[str, Any]:
    """List the organization's deployments, newest first.

    Returns ``{"deployments": [...], "has_more": bool, "next_cursor": ..., ...}``.
    ``status`` is one of ``pending``, ``parsing``, ``optimizing``, ``ready`` or
    ``failed``, and ``since`` is an ISO 8601 timestamp. ``limit`` is the page's
    size, at most 500, the most deployments the route returns per page.
    ``cursor`` is the ``next_cursor`` of the page before, which continues after
    that page's last deployment; ``next_cursor`` is null on the last page.
    ``offset`` is deprecated: it reads by page number, warns, and must be a
    multiple of ``limit``. A ``cursor`` beside an ``offset`` raises
    ``ValueError``.
    """
    if limit <= 0:
        raise _http.ApiError("limit must be positive")
    if limit > MAX_DEPLOYMENTS_PER_PAGE:
        raise _http.ApiError(
            f"limit must not exceed {MAX_DEPLOYMENTS_PER_PAGE}; the deployments route returns at most "
            f"{MAX_DEPLOYMENTS_PER_PAGE} per page"
        )
    if offset < 0:
        raise _http.ApiError("offset must not be negative")
    if cursor and offset:
        raise ValueError("pass cursor or offset, not both: cursor continues after the page before")
    params = {"per_page": str(limit)}
    if cursor:
        params["cursor"] = cursor
    elif offset:
        warnings.warn(
            "offset is deprecated: read the next page with cursor=<the page's next_cursor>, "
            "or walk every page with Client.iter_deployments()",
            DeprecationWarning,
            stacklevel=configuration._stacklevel_outside_cmpnd(),
        )
        if offset % limit != 0:
            lower = (offset // limit) * limit
            raise _http.ApiError(
                f"offset must be a multiple of limit (offset reads by page number); "
                f"try offset {lower} or {lower + limit}, or read by cursor"
            )
        params["page"] = str(offset // limit + 1)
    if status is not None:
        params["status"] = status
    if since is not None:
        params["since"] = since
    return _http.ApiClient(api_key, endpoint).get("/api/v1/deployments", params=params)


def get_deployment(deployment_id: str, *, api_key: str, endpoint: str | Endpoints) -> dict[str, Any]:
    """Read one deployment's record: its status, program, model and metadata."""
    return _http.ApiClient(api_key, endpoint).get(f"/api/v1/deployments/{deployment_id}")


def get_lineage(deployment_id: str, *, api_key: str, endpoint: str | Endpoints) -> dict[str, Any]:
    """Read the path from one deployment back to the version a user deployed.

    Returns ``{"deployment_id": ..., "lineage": [...]}``, nearest first. Each step
    names its version and how it was made: ``made_by`` is ``upload``,
    ``optimization`` or ``redeploy``, and an optimization names its run and the
    candidate of that run the version runs.
    """
    return _http.ApiClient(api_key, endpoint).get(f"/api/v1/deployments/{deployment_id}/lineage")


def get_state(deployment_id: str, *, api_key: str, endpoint: str | Endpoints) -> dict[str, Any]:
    """Read the program state a deployment runs.

    Returns ``{"deployment_id", "outcome", ...}``. A ``recorded`` state carries
    ``state_hash``, ``kernel_digest`` and ``state``, DSPy's ``Module.save`` document
    with each predictor's instructions and demos. ``unavailable`` carries a
    ``reason``, and ``pending`` means serve has not recorded it yet.
    """
    return _http.ApiClient(api_key, endpoint).get(f"/api/v1/deployments/{deployment_id}/state")


def diff(deployment_id: str, other_id: str, *, api_key: str, endpoint: str | Endpoints) -> dict[str, Any]:
    """Compare two deployments of one program, section by section.

    ``same`` says every section matches, and ``same_program`` says both run the
    same program state. ``components`` compares each predictor's instructions,
    demos and code, and ``interface``, ``tools``, ``bindings``, ``kernel`` and
    ``source`` each hold ``same`` and both sides.
    """
    return _http.ApiClient(api_key, endpoint).get(
        f"/api/v1/deployments/{deployment_id}/diff", params={"other": other_id}
    )


def get_source(deployment_id: str, *, path: str | None = None, api_key: str, endpoint: str | Endpoints) -> str:
    """Read one file of a deployment's stored source as text.

    Without ``path`` it reads the program file the stored bundle names. With
    ``path`` it reads that archive-relative member. It decodes the file with the
    encoding the file declares in a PEP 263 coding comment, and with UTF-8 when
    the file declares none.
    """
    client = _http.ApiClient(api_key, endpoint)
    route = f"/api/v1/deployments/{deployment_id}/source"
    if path is None:
        path = client.get(route).get("program")
        if not path:
            raise _http.ApiError(f"the stored source of deployment {deployment_id} names no program file")
    raw = client.get_bytes(route, params={"path": path})
    encoding, _lines = tokenize.detect_encoding(io.BytesIO(raw).readline)
    return raw.decode(encoding)


class _BytesReader(Protocol):
    def get_bytes(self, path: str, params: dict[str, str] | None = None) -> bytes: ...


def read_download(client: _BytesReader, deployment_id: str) -> bytes:
    """Read a deployment's download: one ZIP that runs the version outside cmpnd.

    It holds the version's source files as deployed, ``program.json`` (the version's
    state as DSPy's ``Module.save`` writes it), a ``main.py`` that configures the model
    as cmpnd's hosted runs send it, ``.env.example``, ``requirements.txt``, ``README.md``,
    and ``mcp_servers.json`` for a program with MCP tools.
    """
    return client.get_bytes(f"/api/v1/deployments/{deployment_id}/source.zip")


class UnsafeArchiveError(ValueError):
    """A download whose member would land outside its directory, or that is too large to unpack."""


# The most a download may unpack to. A serve download holds a source bundle within serve's
# upload limit and four small generated files, so this bounds a corrupt or hostile archive
# without refusing a real one.
MAX_DOWNLOAD_UNPACKED_BYTES = 1 << 30


def unpack_download(archive: bytes, directory: Path) -> list[Path]:
    """Write every member of a download into ``directory`` and return the files written.

    ``directory`` may exist only when empty. Every member is checked before any file is
    written: an absolute path, a drive or backslash, a path that climbs out of
    ``directory``, two members that land on one file, names that differ only in case
    (one file on a case-insensitive filesystem), a file where another member needs a
    directory, or an archive that unpacks past ``MAX_DOWNLOAD_UNPACKED_BYTES`` refuses
    the whole archive.
    """
    if directory.exists() and (not directory.is_dir() or any(directory.iterdir())):
        raise FileExistsError(f"{directory} already exists and is not an empty directory")
    with zipfile.ZipFile(io.BytesIO(archive)) as zf:
        members = [m for m in zf.infolist() if not m.is_dir()]
        # Compared case-folded, because a case-insensitive filesystem writes two names
        # that differ only in case to one file.
        files: dict[tuple[str, ...], str] = {}
        directories: dict[tuple[str, ...], str] = {}
        total = 0
        for member in members:
            name = PurePosixPath(member.filename)
            parts = tuple(p for p in name.parts if p != ".")
            if name.is_absolute() or ".." in parts or "\\" in member.filename or ":" in member.filename or not parts:
                raise UnsafeArchiveError(f"the download names {member.filename!r}, which is outside its directory")
            folded = tuple(p.casefold() for p in parts)
            if folded in files:
                raise UnsafeArchiveError(
                    f"the download names {member.filename!r} and {files[folded]!r}, which land on one file"
                )
            if folded in directories:
                raise UnsafeArchiveError(
                    f"the download names {member.filename!r} as a file and {directories[folded]!r} inside it"
                )
            for depth in range(1, len(folded)):
                if folded[:depth] in files:
                    raise UnsafeArchiveError(
                        f"the download names {files[folded[:depth]]!r} as a file and {member.filename!r} inside it"
                    )
                directories.setdefault(folded[:depth], member.filename)
            files[folded] = member.filename
            total += member.file_size
            if total > MAX_DOWNLOAD_UNPACKED_BYTES:
                raise UnsafeArchiveError(f"the download unpacks to more than {MAX_DOWNLOAD_UNPACKED_BYTES} bytes")
        written = []
        for member in members:
            parts = tuple(p for p in PurePosixPath(member.filename).parts if p != ".")
            target = directory.joinpath(*parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(member) as src:
                body = src.read(MAX_DOWNLOAD_UNPACKED_BYTES + 1)
            if len(body) != member.file_size:
                raise UnsafeArchiveError(f"the download's {member.filename!r} is not the size its archive states")
            target.write_bytes(body)
            written.append(target)
    return written
