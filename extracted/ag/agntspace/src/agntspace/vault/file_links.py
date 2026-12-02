"""The in-app address of a vault file (2026-11-14).

Every file in the vault has a page: ``/files?path=<path>``. In chat the same
link opens the file in a dock panel beside the conversation instead of leaving
the chat (``MessageBubble``'s anchor). The /files reader accepts the logical
path the agent and its tools speak (``knowledge/main/library/…``) as well as
the physical one the /files tree sends (``agntspace-knowledge/main/…``).

This is the one place the server builds that address, so the ``link`` a tool
hands the agent and the address the agent is told to build look the same.
Slashes stay readable; everything a markdown link destination cannot carry
(spaces, parentheses, ``+``, ``&``, ``#``) is percent-encoded.
"""

from __future__ import annotations

from urllib.parse import quote

FILE_ROUTE = "/files"


def file_link(path: str) -> str:
    """``/files?path=<path>`` for a vault-relative path (logical or physical)."""
    rel = (path or "").replace("\\", "/").strip("/")
    return f"{FILE_ROUTE}?path={quote(rel, safe='/')}"


def is_linkable_vault_path(path: object) -> bool:
    """A search hit or read result that names a vault FILE (not a chat
    message doc id such as ``messages:42``, which has no file to open)."""
    return isinstance(path, str) and bool(path.strip()) and not path.startswith("messages:")
