"""A thread's link that is a picture: the server says so by its `image`, the address it is drawn from (null, or left out by
an older server: no picture)."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

#: `image`: the file, and its number when the link is to one version. Any other address goes into no command.
_IMAGE = re.compile(r"/v1/artifacts/(?P<id>[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})(?:/versions/(?P<version>[0-9]+))?/preview")
_ENDING = re.compile(r"[A-Za-z0-9]{1,5}")
_UNSAFE = re.compile(r"[^A-Za-z0-9_]+")
_MAX_STEM_CHARS = 40


def is_picture(link: Mapping[str, Any]) -> bool:
    return bool(link.get("image"))


def build_download_command(link: Mapping[str, Any]) -> str | None:
    """The whole command that saves a link's picture, at the version it names; None for any other link."""
    found = _IMAGE.fullmatch(str(link.get("image") or ""))
    if found is None:
        return None
    version = found["version"]
    command = f"probe artifact download {found['id']} -o {_make_file_name(link.get('title'), found['id'], version)}"
    return f"{command} --version {version}" if version else command


def _make_file_name(title: Any, artifact_id: str, version: str | None) -> str:
    """Its own name, safe in a shell, with the start of its ID: every pasted picture is an `image.png`, and none may land on
    another or on a file already there."""
    name = str(title or "").rsplit("/", 1)[-1]
    stem, dot, ending = name.rpartition(".")
    if not dot or not _ENDING.fullmatch(ending):
        stem, ending = name, ""
    stem = _UNSAFE.sub("-", stem).strip("-")[:_MAX_STEM_CHARS].rstrip("-") or "picture"
    parts = [stem, artifact_id[:8], *([f"v{version}"] if version else [])]
    return "-".join(parts) + (f".{ending}" if ending else "")
