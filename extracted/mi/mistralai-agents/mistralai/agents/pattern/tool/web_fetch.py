"""A tool that fetches a web page through an egress proxy."""

import asyncio
import zlib
from typing import Any
from urllib.parse import urlparse

import httpx
from markdownify import MarkdownConverter
from pydantic import BaseModel, Field, field_validator

from mistralai.vibe_agents.sdk.app.config import WebFetchSettings
from mistralai.vibe_agents.sdk.authoring.tool import tool
from mistralai.vibe_agents.sdk.authoring.tool_errors import ToolError

__all__ = ["web_fetch"]

_PROXY_ENV = "AGENTS_SDK_WEB_FETCH_EGRESS_PROXY_URL"
_MAX_CONTENT_BYTES = 120_000
_MAX_HTML_BYTES = 1_000_000
_HTML_MEDIA_TYPES = ("text/html", "application/xhtml+xml")
_MAX_REDIRECTS = 3
_TRUNCATED_SUFFIX = "\n\n[Content truncated due to size limit]"
_TOO_MANY_REQUESTS = 429
_GONE = frozenset({404, 410})
# The encodings the tool can decompress with a bound on its output; zlib reads the gzip and the zlib wrapper
# with this window.
_COMPRESSED = frozenset({"gzip", "x-gzip", "deflate"})
_ZLIB_ANY_HEADER = 32 + zlib.MAX_WBITS
# Many sites refuse httpx's default user agent, so the tool sends the headers of the Vibe web_fetch builtin, and
# asks only for the encodings it can decompress with a bound.
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate",
}
_BINARY_MEDIA_FAMILIES = ("image/", "audio/", "video/", "font/")
_TEXT_IMAGE_TYPES = frozenset({"image/svg+xml"})
_BINARY_MEDIA_TYPES = frozenset(
    {
        "application/pdf",
        "application/zip",
        "application/gzip",
        "application/x-gzip",
        "application/x-tar",
        "application/x-bzip2",
        "application/x-xz",
        "application/zstd",
        "application/x-7z-compressed",
        "application/x-rar-compressed",
        "application/vnd.rar",
        "application/msword",
        "application/wasm",
    }
)
_BINARY_MEDIA_PREFIXES = (
    "application/vnd.ms-",
    "application/vnd.openxmlformats-",
    "application/vnd.oasis.opendocument.",
)
_SNIFF_BYTES = 1024
_BINARY_SIGNATURES = (b"%PDF-", b"\x89PNG", b"GIF8", b"\xff\xd8\xff", b"PK\x03\x04", b"\x1f\x8b")
_DEFAULT_TIMEOUT_SECONDS = 30
_MAX_TIMEOUT_SECONDS = 120


class WebFetchArgs(BaseModel):
    url: str = Field(description="URL to fetch (http/https).")
    timeout: int = Field(
        default=_DEFAULT_TIMEOUT_SECONDS,
        description=f"Timeout in seconds (max {_MAX_TIMEOUT_SECONDS}).",
    )

    @field_validator("url")
    @classmethod
    def _normalize_url(cls, value: str) -> str:
        url = value.strip()
        if not url:
            raise ValueError("URL cannot be empty")
        raw = url.lstrip("/") if url.startswith("//") else url
        scheme = urlparse(raw).scheme
        if scheme and scheme not in {"http", "https"}:
            raise ValueError(f"Invalid URL scheme: {scheme}. Must be http or https.")
        return raw if raw.startswith(("http://", "https://")) else "https://" + raw

    @field_validator("timeout", mode="before")
    @classmethod
    def _default_timeout(cls, value: Any) -> Any:
        return _DEFAULT_TIMEOUT_SECONDS if value is None else value

    @field_validator("timeout")
    @classmethod
    def _validate_timeout(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("Timeout must be a positive number")
        if value > _MAX_TIMEOUT_SECONDS:
            raise ValueError(f"Timeout cannot exceed {_MAX_TIMEOUT_SECONDS} seconds")
        return value


class WebFetchResult(BaseModel):
    url: str
    content: str
    content_type: str
    was_truncated: bool = False


class _MarkdownConverter(MarkdownConverter):
    """Drops the elements that hold code or embedded objects, not text a reader sees."""

    convert_script = convert_style = convert_noscript = convert_iframe = convert_object = convert_embed = (
        lambda *_, **__: ""
    )


def _is_binary_media_type(media_type: str) -> bool:
    if media_type in _TEXT_IMAGE_TYPES:
        return False
    return (
        media_type.startswith(_BINARY_MEDIA_FAMILIES)
        or media_type in _BINARY_MEDIA_TYPES
        or media_type.startswith(_BINARY_MEDIA_PREFIXES)
    )


def _looks_binary(head: bytes, charset: str) -> bool:
    if head.startswith(_BINARY_SIGNATURES):
        return True
    return b"\x00" in head and not charset.lower().replace("_", "-").startswith(("utf-16", "utf-32"))


@tool(
    name="web_fetch",
    description=(
        "Fetch content from a URL. Converts HTML to markdown for readability. "
        "Reads text only (HTML, JSON, XML, plain text), not PDFs, images or other binary files."
    ),
    input_schema=WebFetchArgs,
)
async def web_fetch(args: WebFetchArgs) -> WebFetchResult:
    """Fetch a web page through an egress proxy, and return it as markdown.

    Give it to the agent in ``tools=``: ``agents.Agent(tools=[agents.pattern.tool.web_fetch])``. The model chooses
    the URL, and a page can redirect anywhere, so a direct fetch could reach a private address of the process that
    runs the tool, such as the cloud metadata address or an internal service. Every request, redirects included,
    therefore goes through the proxy, which must refuse private, loopback and link-local addresses. Without
    ``AGENTS_SDK_WEB_FETCH_EGRESS_PROXY_URL``, the tool fetches nothing.

    It reads text only (HTML, JSON, XML, plain text): a PDF, an image or other binary content raises
    ``agents.ToolError``. An HTML page is read up to 1,000,000 bytes and other content up to 120,000 bytes. Content
    over 120,000 bytes, counted after an HTML page becomes markdown, is cut there and ends with a truncation note,
    and ``was_truncated`` is then ``True``, as it is when a page was cut at its read limit. A failed fetch raises
    ``agents.ToolError`` with its cause, so the model can try another URL or try again later.

    Args:
        args: The URL to fetch, ``http`` or ``https`` (``https`` when it has no scheme), and the timeout in
            seconds: 30 by default, at most 120.
    """
    proxy = WebFetchSettings().egress_proxy_url
    if proxy is None:
        raise ToolError(f"Web fetch is not configured: {_PROXY_ENV} is not set. Tell the user it is unavailable.")
    try:
        client = httpx.AsyncClient(
            proxy=proxy, follow_redirects=True, max_redirects=_MAX_REDIRECTS, timeout=args.timeout
        )
    except (ValueError, httpx.InvalidURL) as error:
        raise ToolError(
            f"Web fetch is not configured: {_PROXY_ENV} is not a valid proxy URL ({error}). "
            "Tell the user it is unavailable."
        ) from error
    body = bytearray()
    async with client:
        try:
            async with client.stream("GET", args.url, headers=_HEADERS) as response:
                if response.status_code in _GONE:
                    raise ToolError(
                        f"Could not fetch {args.url}: the page does not exist (HTTP {response.status_code}). "
                        "Try another URL."
                    )
                if response.status_code == _TOO_MANY_REQUESTS or response.is_server_error:
                    raise ToolError(
                        f"Could not fetch {args.url}: the site is busy (HTTP {response.status_code}). Try again later."
                    )
                if response.is_error:
                    # A proxy that refuses an http URL answers 403 too.
                    raise ToolError(
                        f"Could not fetch {args.url}: the request was refused (HTTP {response.status_code})."
                    )
                content_type = response.headers.get("content-type", "text/plain")
                media_type = content_type.split(";", 1)[0].strip().lower()
                if _is_binary_media_type(media_type):
                    raise ToolError(
                        f"Could not fetch {args.url}: its content type {media_type!r} is not supported. "
                        "This tool reads only text, such as HTML, JSON or XML. For a PDF or another document, "
                        "look for an HTML version of it, or use another tool that reads that format."
                    )
                charset = response.charset_encoding or "utf-8"
                is_html = media_type in _HTML_MEDIA_TYPES
                read_limit = _MAX_HTML_BYTES if is_html else _MAX_CONTENT_BYTES
                encoding = response.headers.get("content-encoding", "identity").strip().lower()
                if encoding not in _COMPRESSED | {"", "identity"}:
                    raise ToolError(
                        f"Could not fetch {args.url}: the site sent the content encoding {encoding!r}, "
                        "which this tool does not read."
                    )
                decoder = zlib.decompressobj(_ZLIB_ANY_HEADER) if encoding in _COMPRESSED else None
                # Raw bytes, decompressed here with a bound: httpx would expand a small compressed page in
                # full before the size check.
                async for raw in response.aiter_raw():
                    chunk = decoder.decompress(raw, read_limit + 1 - len(body)) if decoder else raw
                    body.extend(chunk)
                    if len(body) > read_limit:
                        break
                # A stream cut before its end leaves the decoder short of its trailer, with no zlib error. A page
                # cut at the read limit stops early on purpose.
                if decoder and not decoder.eof and len(body) <= read_limit:
                    raise ToolError(
                        f"Could not fetch {args.url}: its compressed content ends before its end. Try again later."
                    )
        except zlib.error as error:
            raise ToolError(f"Could not fetch {args.url}: its compressed content is not valid ({error}).") from error
        except httpx.ProxyError as error:
            raise ToolError(f"The egress proxy refused {args.url}: {error}. Try another URL.") from error
        except httpx.TimeoutException as error:
            raise ToolError(f"Could not fetch {args.url}: it timed out after {args.timeout} seconds.") from error
        except httpx.TooManyRedirects as error:
            raise ToolError(f"Could not fetch {args.url}: more than {_MAX_REDIRECTS} redirects.") from error
        except httpx.RequestError as error:
            raise ToolError(f"Could not fetch {args.url}: {error}") from error

    if _looks_binary(bytes(body[:_SNIFF_BYTES]), charset):
        raise ToolError(
            f"Could not fetch {args.url}: its content is binary, not text, and this tool reads only text, "
            "such as HTML, JSON or XML. Try another URL."
        )
    cut_at_read_limit = len(body) > read_limit
    del body[read_limit:]
    try:
        content = body.decode(charset, errors="ignore")
    except LookupError:
        content = body.decode("utf-8", errors="ignore")
    if is_html:
        content = await asyncio.to_thread(_MarkdownConverter(heading_style="ATX", bullets="-").convert, content)
    encoded = content.encode("utf-8")
    was_truncated = cut_at_read_limit or len(encoded) > _MAX_CONTENT_BYTES
    if was_truncated:
        content = encoded[:_MAX_CONTENT_BYTES].decode("utf-8", errors="ignore") + _TRUNCATED_SUFFIX
    return WebFetchResult(url=args.url, content=content, content_type=content_type, was_truncated=was_truncated)
