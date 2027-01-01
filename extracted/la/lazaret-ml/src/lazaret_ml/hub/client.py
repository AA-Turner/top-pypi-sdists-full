"""A small read-only client for the Hugging Face Hub API.

Only metadata is read: model info at a revision, account overviews, and the oldest
model in a namespace. Repo files are never downloaded here. For gated and private
models, :meth:`HttpHubClient.signed_url` turns a file into a short-lived signed link,
so the sandbox can fetch it without the token. The token, if any, is sent only to the
Hub and never logged.
"""

from __future__ import annotations

import hashlib
import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal, Protocol
from urllib.parse import quote

import httpx

from lazaret_ml import run_log

HF_ENDPOINT = "https://huggingface.co"
TIMEOUT_SECONDS = 20.0
MAX_RESPONSE_BYTES = 50 * 1024 * 1024

_COMMIT = re.compile(r"[0-9a-f]{40}")
_SHA256 = re.compile(r"[0-9a-f]{64}")

ErrorKind = Literal["not_found", "unauthorized", "unavailable", "bad_response"]


class HubError(Exception):
    def __init__(self, kind: ErrorKind, message: str) -> None:
        super().__init__(message)
        self.kind = kind


@dataclass(frozen=True)
class RepoFile:
    path: str
    size: int
    blob_id: str
    sha256: str | None = None  # set for LFS files only


@dataclass(frozen=True)
class ModelInfo:
    repo_id: str
    commit: str
    author: str | None
    created_at: datetime | None
    last_modified: datetime | None
    gated: bool
    disabled: bool
    private: bool
    license: str | None
    license_name: str | None
    files: tuple[RepoFile, ...]
    config: dict[str, Any] = field(default_factory=dict)
    base_models: tuple[str, ...] = ()  # from the model card's base_model
    safetensors_parameters: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class Account:
    name: str
    kind: Literal["user", "org"]
    created_at: datetime | None
    num_models: int | None
    verified: bool = False


class HubClient(Protocol):
    def model_info(self, repo_id: str, revision: str) -> ModelInfo: ...

    def account(self, name: str) -> Account | None: ...

    def oldest_model_created(self, author: str) -> datetime | None: ...

    def signed_url(self, repo_id: str, commit: str, path: str) -> str | None: ...

    def fetch_small(
        self,
        repo_id: str,
        commit: str,
        path: str,
        max_bytes: int,
        lfs_sha256: str | None = None,
    ) -> bytes: ...

    def fetch_head(
        self,
        repo_id: str,
        commit: str,
        path: str,
        size: int,
        lfs_sha256: str | None = None,
    ) -> bytes: ...


def resolve_url(repo_id: str, commit: str, path: str, endpoint: str = HF_ENDPOINT) -> str:
    return f"{endpoint}/{repo_id}/resolve/{commit}/{quote(path)}"


def is_hub_host(host: str) -> bool:
    host = host.lower().rstrip(".")
    return host == "huggingface.co" or host.endswith((".huggingface.co", ".hf.co"))


class HttpHubClient:
    def __init__(
        self,
        token: str | None = None,
        endpoint: str = HF_ENDPOINT,
        transport: httpx.BaseTransport | None = None,
        timeout: float = TIMEOUT_SECONDS,
    ) -> None:
        self._has_token = token is not None
        headers = {"User-Agent": "lazaret-ml"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        self._client = httpx.Client(
            base_url=endpoint,
            headers=headers,
            timeout=timeout,
            transport=transport,
            follow_redirects=True,
        )
        self._host = httpx.URL(endpoint).host

    def close(self) -> None:
        self._client.close()

    def model_info(self, repo_id: str, revision: str) -> ModelInfo:
        data = self._get_json(
            f"/api/models/{repo_id}/revision/{quote(revision, safe='')}",
            params={"blobs": "true"},
            what=f"model {repo_id} at {revision}",
        )
        if not isinstance(data, dict):
            raise HubError("bad_response", "model info is not an object")
        try:
            return _parse_model_info(data)
        except (KeyError, TypeError, ValueError) as exc:
            raise HubError("bad_response", f"unexpected model info for {repo_id}: {exc}") from None

    def account(self, name: str) -> Account | None:
        for kind, path in (("user", "users"), ("org", "organizations")):
            try:
                data = self._get_json(f"/api/{path}/{quote(name, safe='')}/overview", what=name)
            except HubError as exc:
                if exc.kind == "not_found":
                    continue
                raise
            if not isinstance(data, dict):
                raise HubError("bad_response", f"account overview for {name} is not an object")
            return Account(
                name=name,
                kind="user" if kind == "user" else "org",
                created_at=_date(data.get("createdAt")),
                num_models=_int_or_none(data.get("numModels")),
                verified=bool(data.get("isVerified", False)),
            )
        return None

    def oldest_model_created(self, author: str) -> datetime | None:
        data = self._get_json(
            "/api/models",
            params={"author": author, "sort": "createdAt", "direction": "1", "limit": "1"},
            what=f"models by {author}",
        )
        if not isinstance(data, list):
            raise HubError("bad_response", f"model list for {author} is not a list")
        if not data:
            return None
        first = data[0]
        return _date(first.get("createdAt")) if isinstance(first, dict) else None

    def signed_url(self, repo_id: str, commit: str, path: str) -> str | None:
        """A token-free link for one file, or None if the Hub does not give one.

        The Hub answers a resolve request for a large (LFS) file with a redirect to a
        signed CDN link that works without the token for a short time. Small files
        are served from the Hub itself and get no such link.
        """
        if not _COMMIT.fullmatch(commit):
            raise HubError("bad_response", "signed links need a pinned commit")
        url = resolve_url(repo_id, commit, path, str(self._client.base_url).rstrip("/"))
        try:
            response = self._client.head(url, follow_redirects=False)
        except httpx.HTTPError as exc:
            raise HubError("unavailable", f"cannot reach the Hub: {type(exc).__name__}") from None
        if response.status_code in {401, 403}:
            raise HubError("unauthorized", f"no access to {path} with the HF_TOKEN given")
        if response.status_code == 404:
            raise HubError("not_found", f"{path} not found at {commit}")
        if response.status_code not in {301, 302, 303, 307, 308}:
            return None
        location = httpx.URL(response.headers.get("location", ""))
        if location.scheme != "https" or not location.host or location.host == self._host:
            return None
        if not is_hub_host(location.host):
            raise HubError("bad_response", f"{path} redirects away from the Hub")
        return str(location)

    def fetch_small(
        self,
        repo_id: str,
        commit: str,
        path: str,
        max_bytes: int,
        lfs_sha256: str | None = None,
    ) -> bytes:
        """Raw bytes of a small file from the Hub, capped at ``max_bytes``.

        An LFS file is served from the Hub's CDN, so with ``lfs_sha256`` (from the file
        listing) a redirect to a Hub host is followed and the bytes must match it. httpx
        drops the token on a redirect to another host.
        """
        if not _COMMIT.fullmatch(commit):
            raise HubError("bad_response", "downloads need a pinned commit")
        url = resolve_url(repo_id, commit, path, str(self._client.base_url).rstrip("/"))
        try:
            with self._client.stream("GET", url) as response:
                run_log.emit(f"Hub GET repository file status={response.status_code}")
                host = response.url.host
                if host != self._host and not (lfs_sha256 and is_hub_host(host)):
                    raise HubError("bad_response", f"{path} redirects away from the Hub")
                if response.status_code in {401, 403}:
                    raise HubError("unauthorized", f"no access to {path} with the HF_TOKEN given")
                if response.status_code != 200:
                    raise HubError("unavailable", f"the Hub returned {response.status_code}")
                data = bytearray()
                for chunk in response.iter_bytes():
                    data.extend(chunk)
                    if len(data) > max_bytes:
                        raise HubError("bad_response", f"{path} is larger than {max_bytes} bytes")
        except httpx.HTTPError as exc:
            raise HubError("unavailable", f"cannot reach the Hub: {type(exc).__name__}") from None
        if lfs_sha256 is not None and hashlib.sha256(data).hexdigest() != lfs_sha256:
            raise HubError("bad_response", f"{path} does not match its sha256 on the Hub")
        return bytes(data)

    def fetch_head(
        self,
        repo_id: str,
        commit: str,
        path: str,
        size: int,
        lfs_sha256: str | None = None,
    ) -> bytes:
        """The first ``size`` bytes of a file, or all of a shorter one. Part of a file
        cannot be checked against its sha256, so use this only to raise a finding."""
        if not _COMMIT.fullmatch(commit):
            raise HubError("bad_response", "downloads need a pinned commit")
        url = resolve_url(repo_id, commit, path, str(self._client.base_url).rstrip("/"))
        data = bytearray()
        try:
            headers = {"Range": f"bytes=0-{size - 1}", "Accept-Encoding": "identity"}
            with self._client.stream("GET", url, headers=headers) as response:
                run_log.emit(f"Hub GET start of repository file status={response.status_code}")
                host = response.url.host
                if host != self._host and not (lfs_sha256 and is_hub_host(host)):
                    raise HubError("bad_response", f"{path} redirects away from the Hub")
                if response.status_code in {401, 403}:
                    raise HubError("unauthorized", f"no access to {path} with the HF_TOKEN given")
                if response.status_code == 416:  # an empty file has no first byte
                    return b""
                if response.status_code not in {200, 206}:
                    raise HubError("unavailable", f"the Hub returned {response.status_code}")
                for chunk in response.iter_bytes():
                    data.extend(chunk)
                    if len(data) >= size:
                        break
        except httpx.HTTPError as exc:
            raise HubError("unavailable", f"cannot reach the Hub: {type(exc).__name__}") from None
        return bytes(data[:size])

    def _get_json(self, path: str, what: str, params: dict[str, str] | None = None) -> Any:  # noqa: ANN401
        started = time.monotonic()
        try:
            response = self._client.get(path, params=params)
        except httpx.TimeoutException:
            run_log.emit("Hub GET metadata timed out")
            raise HubError("unavailable", f"timed out reading {what} from the Hub") from None
        except httpx.HTTPError as exc:
            run_log.emit(f"Hub GET metadata failed ({type(exc).__name__})")
            raise HubError("unavailable", f"cannot reach the Hub: {type(exc).__name__}") from None
        run_log.emit(
            f"Hub GET {self._host}{path.split('?', 1)[0]} status={response.status_code} "
            f"duration={time.monotonic() - started:.3f}s"
        )

        if response.url.host != self._host:
            raise HubError("bad_response", f"redirected away from the Hub to {response.url.host}")
        status = response.status_code
        if status == 401 or status == 403:
            if self._has_token:
                raise HubError("unauthorized", f"no access to {what} with the HF_TOKEN given")
            raise HubError(
                "unauthorized",
                f"{what} is private, gated or does not exist; set HF_TOKEN if you have access",
            )
        if status == 404:
            raise HubError("not_found", f"{what} not found")
        if status == 429 or status >= 500:
            raise HubError("unavailable", f"the Hub returned {status} for {what}")
        if status != 200:
            raise HubError("bad_response", f"the Hub returned {status} for {what}")
        if len(response.content) > MAX_RESPONSE_BYTES:
            raise HubError("bad_response", f"response for {what} is too large")
        try:
            return response.json()
        except ValueError:
            raise HubError("bad_response", f"response for {what} is not JSON") from None


def _parse_model_info(data: dict[str, Any]) -> ModelInfo:
    commit = data["sha"]
    if not isinstance(commit, str) or not _COMMIT.fullmatch(commit):
        raise ValueError("commit is not a 40-character hash")

    files = []
    for sibling in data["siblings"]:
        path = sibling["rfilename"]
        if not isinstance(path, str):
            raise ValueError("file name is not a string")
        lfs = sibling.get("lfs") or {}
        sha256 = lfs.get("sha256")
        if sha256 is not None and not (isinstance(sha256, str) and _SHA256.fullmatch(sha256)):
            raise ValueError(f"bad sha256 for {path}")
        size = sibling.get("size", lfs.get("size"))
        if type(size) is not int or not 0 <= size < 2**63:
            raise ValueError(f"invalid or missing size for {path}")
        files.append(
            RepoFile(
                path=path,
                size=size,
                blob_id=str(sibling.get("blobId", "")),
                sha256=sha256,
            )
        )

    card = data.get("cardData") or {}
    licenses = _licenses(card.get("license"))
    if licenses is None:
        tags = [t for t in data.get("tags", []) if isinstance(t, str) and t.startswith("license:")]
        licenses = _licenses([t.removeprefix("license:") for t in tags])
    config = data.get("config")
    tensors = data.get("safetensors")
    counts = tensors.get("parameters") if isinstance(tensors, dict) else None
    if not isinstance(counts, dict) or not all(type(n) is int and n >= 0 for n in counts.values()):
        counts = {}

    return ModelInfo(
        repo_id=str(data["id"]),
        commit=commit,
        author=data.get("author"),
        created_at=_date(data.get("createdAt")),
        last_modified=_date(data.get("lastModified")),
        gated=bool(data.get("gated", False)),
        disabled=bool(data.get("disabled", False)),
        private=bool(data.get("private", False)),
        license=LICENSE_JOIN.join(licenses) if licenses else None,
        license_name=card.get("license_name")
        if isinstance(card.get("license_name"), str)
        else None,
        files=tuple(files),
        config=config if isinstance(config, dict) else {},
        base_models=_base_models(card.get("base_model")),
        safetensors_parameters=counts,
    )


# A card may list several licenses; they are kept as one string, joined with this.
LICENSE_JOIN = " AND "


def _licenses(value: object) -> list[str] | None:
    """The license(s) a card or its tags declare: a string or a list of strings."""
    items = [value] if isinstance(value, str) else value
    if not isinstance(items, list) or not items:
        return None
    if not all(isinstance(item, str) and item.strip() for item in items):
        return None
    return list(dict.fromkeys(item.strip() for item in items))


_REPO_ID = re.compile(r"[A-Za-z0-9][\w.-]{0,95}/[A-Za-z0-9][\w.-]{0,95}")


def _base_models(value: object) -> tuple[str, ...]:
    """The model card's base_model: one repo id or a list. Anything else is ignored."""
    items = value if isinstance(value, list) else [value]
    found = [v for v in items if isinstance(v, str) and _REPO_ID.fullmatch(v) and ".." not in v]
    return tuple(dict.fromkeys(found))[:5]


def _date(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def _int_or_none(value: object) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None
