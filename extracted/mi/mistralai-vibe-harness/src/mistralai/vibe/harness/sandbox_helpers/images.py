"""Image reads shared by the sandbox helper and the Bashkit sandbox.

The module uses only the Python standard library, like the rest of the helper bundle.
"""

import base64
import json

from .results import JsonValue, SandboxToolError

# The same limit as the total size of the images attached to one message.
MAX_IMAGE_BYTES = 1_000_000


def image_mime_type(raw: bytes) -> str | None:
    """The image type that ``raw``, a file's first bytes, starts with, if any."""
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if raw.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if raw.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if raw.startswith(b"RIFF") and raw[8:12] == b"WEBP":
        return "image/webp"
    return None


def image_too_large(path: str, size: int) -> SandboxToolError:
    return SandboxToolError(
        "image_too_large",
        f"Image is too large to read: {path} is {size} bytes, "
        f"over the {MAX_IMAGE_BYTES}-byte limit",
        details={"path": path, "limit_bytes": MAX_IMAGE_BYTES, "size_bytes": size},
    )


def is_binary(prefix: bytes) -> bool:
    """Whether a file whose first bytes are ``prefix`` is binary.

    A UTF-16 or UTF-32 text file holds NUL bytes after its byte-order mark; any other
    file holding one is binary.
    """
    return b"\x00" in prefix and not prefix.startswith(
        (b"\xff\xfe", b"\xfe\xff", b"\x00\x00\xfe\xff")
    )


def binary_file(path: str) -> SandboxToolError:
    return SandboxToolError(
        "binary_file",
        f"Cannot read a binary file that is not a PNG, JPEG, GIF or WebP image: {path}",
        details={"path": path},
    )


def image_read(path: str, data: bytes, mime_type: str) -> tuple[JsonValue, list[JsonValue]]:
    """The output and content of a whole image read.

    The output describes the image and carries none of its bytes, so a program
    receives only that. The model receives it as text, then the image itself.
    """
    output: dict[str, JsonValue] = {
        "path": path,
        "mime_type": mime_type,
        "file_size_bytes": len(data),
    }
    return output, [
        {"type": "text", "text": json.dumps(output, ensure_ascii=False, separators=(",", ":"))},
        {"type": "image", "data": base64.b64encode(data).decode("ascii"), "mimeType": mime_type},
    ]
