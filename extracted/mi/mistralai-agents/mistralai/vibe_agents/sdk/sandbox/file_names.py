"""The name a copy of a caller's file takes in a sandbox."""

import os

from mistralai.vibe.harness.app_server.session.file_sources import sanitize_filename

# Linux and most other filesystems limit one path segment to 255 bytes, whatever the characters.
_MAX_SANDBOX_NAME_BYTES = 255
# The longest extension a cut keeps, as Harness `sanitize_filename` does; a longer one is part of the stem.
_MAX_KEPT_EXTENSION_CHARS = 16


def sandbox_file_name(name: str) -> str:
    """The name a copy of a caller's file takes in a sandbox: one path segment of 255 bytes at most.

    It is ``sanitize_filename``, then cut to 255 UTF-8 bytes, because a sandbox filesystem
    counts bytes: 180 characters can take 720. The cut keeps the extension as
    ``sanitize_filename`` does. Every SDK path that copies a caller's file into a sandbox names it
    with this function. The result is never empty, and naming it again returns it unchanged.
    """
    cleaned = sanitize_filename(name)
    if len(cleaned.encode()) <= _MAX_SANDBOX_NAME_BYTES:
        return cleaned
    stem, extension = os.path.splitext(cleaned)
    if len(extension) > _MAX_KEPT_EXTENSION_CHARS:
        stem, extension = cleaned, ""
    budget = _MAX_SANDBOX_NAME_BYTES - len(extension.encode())
    # Bytes cut inside a character do not decode; dropping them keeps whole characters only.
    cut = stem.encode()[:budget].decode(errors="ignore").rstrip(". ") + extension
    return cut.lstrip(" ").rstrip(". ") or "file"


__all__ = ["sandbox_file_name"]
