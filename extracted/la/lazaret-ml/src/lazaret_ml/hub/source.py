"""Parse what the user asked for into a Hugging Face model repo and revision.

Accepts a model URL on huggingface.co or hf.co (optionally with ``/tree/<revision>``)
or a bare ``owner/name``. Datasets, Spaces and other hosts are refused.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import unquote, urlparse

HF_HOSTS = frozenset({"huggingface.co", "www.huggingface.co", "hf.co"})

_NAME = r"[A-Za-z0-9](?:[A-Za-z0-9._-]{0,94}[A-Za-z0-9])?"
_REPO_ID = re.compile(rf"{_NAME}/{_NAME}")
_REVISION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,254}")


class SourceError(ValueError):
    """The model reference cannot be used."""


@dataclass(frozen=True)
class ModelRef:
    repo_id: str
    revision: str

    @property
    def url(self) -> str:
        return f"https://huggingface.co/{self.repo_id}"


def parse_model_ref(ref: str, revision: str | None = None) -> ModelRef:
    """Return the repo id and requested revision. ``revision`` defaults to ``main``.

    A revision given both in the URL and as ``revision`` must agree.
    """
    ref = ref.strip()
    if "://" in ref:
        repo_id, url_revision = _parse_url(ref)
    else:
        repo_id, url_revision = ref.strip("/"), None

    if not _REPO_ID.fullmatch(repo_id) or ".." in repo_id:
        raise SourceError(f"not a model repo id: {repo_id!r} (expected owner/name)")

    if revision is not None and url_revision is not None and revision != url_revision:
        raise SourceError(f"revision {revision!r} does not match {url_revision!r} in the URL")

    chosen = revision or url_revision or "main"
    if not _REVISION.fullmatch(chosen) or ".." in chosen:
        raise SourceError(f"not a valid revision: {chosen!r}")

    return ModelRef(repo_id=repo_id, revision=chosen)


def _parse_url(ref: str) -> tuple[str, str | None]:
    url = urlparse(ref)
    if url.scheme != "https":
        raise SourceError("only https URLs are accepted")
    if (url.hostname or "").lower() not in HF_HOSTS or url.port is not None:
        raise SourceError(f"not a Hugging Face URL: {url.netloc}")
    if url.username or url.password:
        raise SourceError("URLs with credentials are not accepted")

    parts = [unquote(p) for p in url.path.split("/") if p]
    if parts and parts[0] in {"datasets", "spaces", "collections", "papers"}:
        raise SourceError(f"only model repos are supported, not {parts[0]}")
    if len(parts) < 2:
        raise SourceError("URL does not name a model repo (expected /owner/name)")

    repo_id = f"{parts[0]}/{parts[1]}"
    rest = parts[2:]
    if not rest:
        return repo_id, None
    if rest[0] == "tree" and len(rest) >= 2:
        return repo_id, "/".join(rest[1:])
    raise SourceError("URL should point at the repo root or /tree/<revision>")
