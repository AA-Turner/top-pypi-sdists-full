"""What a research-thread write says: the projects and experiments it names (in its address, beside a card it moves, in
its links), and whether a comment says anything."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any
from urllib.parse import parse_qs, parse_qsl, unquote, urlsplit

from probe.foundation.idempotency import list_links_by_name, read_path

_THREAD_WRITE = re.compile(r"^/v1/(?:threads/([^/]+)|projects/([^/]+)/threads)(?:/|$)")
#: The links that name a project or experiment: `project:P`, `experiment:E`, `note:project/P`, `thread:P#12`.
_LINK_SCOPE = re.compile(r"(?:note\s*:\s*)?(?:project|experiment|thread)\s*[:/]([^#]+)", re.IGNORECASE)


def get_thread_names(path: str, body: Any) -> list[str]:
    """The slugs in a thread write: its project, the project of each `PROJECT#12`, and those its links name."""
    if (match := _THREAD_WRITE.match(read_path(path))) is None:
        return []
    threads = [match[1], *(body.get(field) for field in ("before_id", "after_id"))] if isinstance(body, dict) else [match[1]]
    named = [match[2], *parse_qs(path.partition("?")[2]).get("project_id", ())]
    named += [thread.rpartition("#")[0] for thread in threads if isinstance(thread, str)]
    named += [slug for link in list_links_by_name(body) for slug in _get_linked_names(link.strip())]
    return [slug.strip() for slug in named if slug]


def is_blank_comment(comment: Mapping[str, Any]) -> bool:
    """Neither words nor a link: Probe refuses it whenever it is sent. `text`: what clients from before 0791 call `body`."""
    return not (str(comment.get("body") or comment.get("text") or "").strip() or comment.get("links"))


def _get_linked_names(link: str) -> list[str]:
    """The projects and experiments a link names, read as the server reads it (`app/projects/threads/links/refs.py`):
    text by its kind, a page by its path and what it has open."""
    if not link.startswith(("/", "http://", "https://")):
        return [match[1]] if (match := _LINK_SCOPE.match(link)) else []
    try:
        page = urlsplit(link)
    except ValueError:  # no address: Probe refuses it
        return []
    parts = [unquote(part) for part in page.path.split("/") if part]
    if len(parts) < 2 or parts[0] != "projects":
        return []
    opened, _colon, name = dict(parse_qsl(page.query)).get("scope", "").partition(":")
    return [parts[1], *([name] if opened == "experiment" else [])]
