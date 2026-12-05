"""What ``analyze_image`` and ``ocr_document`` share: reading a file from the Session's sandbox and bounding text.

Each failure the model can act on raises ``ToolError`` naming the tool, so the model reads it as written.
"""

import enum
import posixpath
from urllib.parse import unquote, urlsplit

from mistralai.vibe.harness.runtime.sandbox_loss import is_sandbox_lost_error
from mistralai.vibe_agents.sdk.authoring.contracts import ToolCallbackContext
from mistralai.vibe_agents.sdk.authoring.tool_errors import ToolError


class MediaType(enum.StrEnum):
    PDF = "application/pdf"
    GIF = "image/gif"
    JPEG = "image/jpeg"
    PNG = "image/png"
    WEBP = "image/webp"


def require_workspace(ctx: ToolCallbackContext, *, tool: str) -> str:
    """The workspace of the sandbox the call reaches; a ``ToolError`` when it reaches none."""

    sandbox = ctx.sandbox
    workspace = sandbox.workspace
    if not sandbox.is_executable or workspace is None:
        raise ToolError(f"{tool} needs the Session's sandbox, which this call cannot reach.")
    return workspace


def normalize_path(raw_path: str, workspace: str, *, tool: str) -> str:
    """An absolute sandbox path from a sandbox path or a ``file:///`` URI; relative paths resolve from ``workspace``."""

    try:
        parsed = urlsplit(raw_path)
    except ValueError:
        # A malformed URI, such as an unclosed IPv6 bracket.
        raise ToolError(f"{tool} cannot read the path {raw_path!r}.") from None
    candidate = raw_path
    if parsed.scheme == "upload":
        raise ToolError(
            f"{raw_path!r} is an uploaded file, not a sandbox path. Call materialize_resource with this URI "
            f"first, then call {tool} with the path it returns."
        )
    if parsed.scheme:
        if parsed.scheme != "file" or parsed.netloc or parsed.query or parsed.fragment:
            raise ToolError(f"{tool} accepts only sandbox paths or local file:/// URIs.")
        candidate = unquote(parsed.path)
    if not candidate or "\0" in candidate:
        raise ToolError(f"{tool} cannot read the path {raw_path!r}.")
    if not posixpath.isabs(candidate):
        candidate = posixpath.join(workspace, candidate)
    return posixpath.normpath(candidate)


async def read_bounded(ctx: ToolCallbackContext, path: str, max_bytes: int, *, tool: str, too_large: str) -> bytes:
    """The file at ``path``, of at most ``max_bytes``; ``too_large`` tells the model what a larger file cannot be."""

    try:
        content = await ctx.sandbox.read_file(path, max_bytes=max_bytes)
    except FileNotFoundError:
        raise ToolError(f"No file at {path} in the sandbox.") from None
    except Exception as error:
        # A lost sandbox leaves as raised, so the Session replaces it.
        if is_sandbox_lost_error(error):
            raise
        # Sandboxes refuse a file over max_bytes with a driver-specific error; none says it in a typed way.
        raise ToolError(f"Could not read {path} from the sandbox ({type(error).__name__}). {too_large}") from None
    if len(content) > max_bytes:
        raise ToolError(f"{path} is larger than {max_bytes} bytes, the most {tool} reads.")
    return content


def sniff_media_type(content: bytes) -> MediaType | None:
    """The file's type from its first bytes, as a file's name or extension is not trusted; None for another type."""

    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return MediaType.PNG
    if content.startswith(b"\xff\xd8\xff"):
        return MediaType.JPEG
    if content.startswith((b"GIF87a", b"GIF89a")):
        return MediaType.GIF
    if len(content) >= 12 and content.startswith(b"RIFF") and content[8:12] == b"WEBP":
        return MediaType.WEBP
    if b"%PDF-" in content[:1024]:
        return MediaType.PDF
    return None


def truncate_utf8(value: str, max_bytes: int) -> str:
    if max_bytes <= 0:
        return ""
    encoded = value.encode("utf-8")
    if len(encoded) <= max_bytes:
        return value
    return encoded[:max_bytes].decode("utf-8", errors="ignore")
