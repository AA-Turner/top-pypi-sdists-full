"""Runtime content conventions shared across protocol adapters and hosts."""

import base64
import binascii
import json
import re
from collections.abc import Collection, Mapping, Sequence
from pathlib import PurePosixPath
from typing import assert_never
from urllib.parse import unquote, urlparse

from pydantic import JsonValue, ValidationError

from ..app_server.session.models import content as session_content
from ..core import protocol as core_protocol
from ..session_values import EMBEDDED_RESOURCE_URI_PREFIX
from .image_sources import (
    check_image_reference,
    check_web_image_url,
    core_source_image,
    has_web_scheme,
    image_source_uri,
    is_image_reference_uri,
    web_image_uri,
)
from .meta_keys import RUNTIME_META_KEY_PREFIX, RUNTIME_META_KEY_PREFIXES

INLINE_IMAGE_ALT_TEXT_META_KEY = f"{RUNTIME_META_KEY_PREFIX}inline-image-alt-text"
# The media type of a web image given without one.
_ANY_IMAGE_MEDIA_TYPE = "image/*"
_MIME_ATOM_PATTERN = r"[!#$%&'*+\-.^_`|~0-9A-Za-z]+"
_SURROGATE_PATTERN = re.compile("[\ud800-\udfff]")
_IMAGE_MEDIA_TYPE_PATTERN = re.compile(
    rf"image/{_MIME_ATOM_PATTERN}(?:;{_MIME_ATOM_PATTERN}="
    rf'(?:{_MIME_ATOM_PATTERN}|"(?:[^"\\\r\n]|\\.)*"))*'
)


def to_core_content(
    blocks: Sequence[session_content.ContentBlock],
    *,
    image_reference_schemes: Collection[str] = (),
) -> list[core_protocol.ContentBlock]:
    """Translate Session content blocks into Runtime content, one block for one block.

    Block ``annotations`` and ``meta`` become the Core block's MCP ``annotations`` and
    ``_meta``, without the keys the Runtime owns. An image whose URI is an image reference with
    one of ``image_reference_schemes``, such as ``upload://agents/<id>`` with ``{"upload"}``,
    becomes a source image (``runtime/image_sources.py``). Only a trusted caller passes schemes:
    the Agents SDK's own resource tools, for their results. Every other caller, a client's message
    included, passes none, so an image reference is refused there like any other URI that is
    neither an HTTP(S) URL nor a base64 image data URI. A block a Hook hands back unchanged stays
    the Runtime block it was read from, a source image included.

    Raises ``ValueError`` for content a Turn cannot run: an image that is not an HTTP(S) URL, a
    base64 image data URI or, for a trusted caller, a well-formed image reference with an image
    media type, an embedded image with no data, any audio, a block still encrypted, or a block
    that ``refuse_unsupported_blocks`` refuses. An inline SVG image passes, so that a tool result
    may show one to its user; the Session refuses one in a user message.
    """

    content: list[core_protocol.ContentBlock] = []
    for block in blocks:
        if isinstance(block, session_content.EncryptedContentBlock):
            raise ValueError("an encrypted content block must be opened before a Turn reads it")
        origin = _unchanged_origin(block)
        if origin is not None:
            content.append(origin)
            continue
        if (
            not isinstance(block, session_content.UnknownContentBlock)
            and block._core_origin is not None
        ):
            # Changed by a Hook: refused like a block a client sends, whatever it was read from.
            block = block.model_copy()
            block._core_origin = None
        session_content.refuse_unsupported_blocks([block], refuse_unsupported_media=False)
        if isinstance(block, session_content.AudioContentBlock):
            # Until a completion provider takes it.
            raise ValueError(session_content.AUDIO_NOT_SUPPORTED)
        # Refused above; this narrows the type for the match.
        assert not isinstance(block, session_content.UnknownContentBlock)
        match block:
            case session_content.TextContentBlock():
                converted: core_protocol.ContentBlock = core_protocol.TextContentBlock(
                    text=block.text
                )
            case session_content.ImageContentBlock():
                converted = to_core_image_content(
                    block.uri,
                    media_type=block.media_type,
                    alt_text=block.alt_text,
                    image_reference_schemes=image_reference_schemes,
                )
            case session_content.ResourceLinkContentBlock():
                converted = core_protocol.ResourceLinkContentBlock(
                    uri=block.uri,
                    name=block.name or block.uri,
                    title=block.title,
                    description=block.description,
                    mime_type=block.media_type,
                    size=block.size,
                )
            case session_content.EmbeddedResourceContentBlock():
                converted = core_protocol.EmbeddedResourceContentBlock(
                    resource=_to_core_resource(block)
                )
            case _:
                assert_never(block)
        content.append(_with_core_block_metadata(converted, block))
    return content


def content_refusal_text(error: ValueError) -> str:
    """The words a host refuses content with, for ``error`` from reading or converting it.

    A ``pydantic.ValidationError`` quotes every bad input, so its text holds the content and
    grows with it: it becomes a fixed text with its error count and the first error's type, such
    as ``string_type``. Neither its message nor its location is kept: a validator's message, or
    a key in the location, can quote the content. Any other refusal of ``to_core_content``,
    ``refuse_unsupported_blocks``'s included, is kept as it is: none quotes a block type, an
    audience, a URI or data. All are fixed texts but one, which names a short value: a priority
    outside 0 to 1.
    """
    if not isinstance(error, ValidationError):
        return str(error)
    count = error.error_count()
    first = error.errors(include_url=False, include_context=False, include_input=False)[0]
    errors = "1 error:" if count == 1 else f"{count} errors, the first:"
    return f"the message holds content this Session cannot read ({errors} {first['type']})"


def to_session_content(
    content: Sequence[core_protocol.ContentBlock],
    *,
    keep_origin: bool = False,
) -> list[session_content.ContentBlock]:
    """Translate Runtime content into the Session content blocks that history shows.

    Inverts ``to_core_content`` except that an unnamed resource link is named after its URI and
    a data URI image takes its media type from the URI. A source image reads back as the image
    its URI names, a web image included, and a resource link always reads back as a link.
    Runtime-owned ``_meta`` keys stay private.

    With ``keep_origin``, each block keeps the Runtime block it was read from, and
    ``to_core_content`` gives that block back, as it was, while the Session block is unchanged:
    a Hook's view of the Turn, which a Hook can hand back without a lossy round trip.
    """

    public_content: list[session_content.ContentBlock] = []
    for block in content:
        match block:
            case core_protocol.TextContentBlock():
                converted: session_content.ContentBlock = session_content.TextContentBlock(
                    text=block.text
                )
            case core_protocol.ImageContentBlock():
                alt_text = (block.meta or {}).get(INLINE_IMAGE_ALT_TEXT_META_KEY)
                converted = session_content.ImageContentBlock(
                    uri=image_source_uri(block) or _data_uri(block.mime_type, block.data),
                    media_type=None
                    if block.mime_type == _ANY_IMAGE_MEDIA_TYPE
                    else block.mime_type,
                    alt_text=alt_text if isinstance(alt_text, str) else None,
                )
            case core_protocol.AudioContentBlock():
                converted = session_content.AudioContentBlock(
                    uri=_data_uri(block.mime_type, block.data),
                    media_type=block.mime_type,
                )
            case core_protocol.ResourceLinkContentBlock():
                converted = _to_session_resource_link(block)
            case core_protocol.EmbeddedResourceContentBlock():
                converted = _to_session_embedded_resource(block.resource)
            case _:
                assert_never(block)
        converted = _with_session_block_metadata(converted, block)
        if keep_origin and not isinstance(
            converted, session_content.UnknownContentBlock | session_content.EncryptedContentBlock
        ):
            converted._core_origin = block
        public_content.append(converted)
    return public_content


def _unchanged_origin(block: session_content.ContentBlock) -> core_protocol.ContentBlock | None:
    """The Runtime block ``block`` was read from, if ``block`` still reads the same."""
    if isinstance(
        block, session_content.UnknownContentBlock | session_content.EncryptedContentBlock
    ):
        return None
    origin = block._core_origin
    if origin is None:
        return None
    assert isinstance(origin, _CORE_CONTENT_BLOCKS)
    fresh = to_session_content([origin])[0]
    if type(fresh) is not type(block) or fresh.model_dump() != block.model_dump():
        return None
    return origin


_CORE_CONTENT_BLOCKS = (
    core_protocol.TextContentBlock,
    core_protocol.ImageContentBlock,
    core_protocol.AudioContentBlock,
    core_protocol.ResourceLinkContentBlock,
    core_protocol.EmbeddedResourceContentBlock,
)


def to_core_image_content(
    uri: str,
    *,
    media_type: str | None = None,
    alt_text: str | None = None,
    image_reference_schemes: Collection[str] = (),
) -> core_protocol.ImageContentBlock:
    """Translate a Session image into Runtime content.

    A base64 data URI is an image block. An HTTP(S) URL is a web image: a source image whose URI
    is that URL, with the given media type or ``image/*``, so history keeps it an image and never
    confuses it with a resource link. No resolver reads its bytes: a model that reads images
    gets the link ``web_image_link`` gives (ADR 0030), until web images are fetched when they
    enter history (ADR 0045). An image reference with one of ``image_reference_schemes``, which
    only a trusted caller passes, such as ``upload://agents/<id>`` with ``{"upload"}``, is a
    source image; it needs a ``media_type`` in ``MODEL_IMAGE_MEDIA_TYPES``, and the Runtime puts
    its bytes in before each completion. Any other URI, an image reference the caller passes no
    scheme for included, is refused.
    """
    if is_image_reference_uri(uri, image_reference_schemes):
        resolved_media_type = check_image_reference(uri, media_type)
        return core_source_image(
            uri,
            resolved_media_type,
            meta={INLINE_IMAGE_ALT_TEXT_META_KEY: alt_text} if alt_text is not None else None,
        )
    if has_web_scheme(uri):
        return core_source_image(
            check_web_image_url(uri),
            media_type or _ANY_IMAGE_MEDIA_TYPE,
            meta={INLINE_IMAGE_ALT_TEXT_META_KEY: alt_text} if alt_text is not None else None,
        )

    try:
        parsed = urlparse(uri)
    except ValueError as error:
        # ``urlparse`` quotes a malformed bracketed host, so map it to a fixed refusal text.
        raise ValueError("images must use an HTTP(S) URL or a base64 image data URI") from error
    prefix, separator, data = uri.partition(";base64,")
    parsed_media_type = prefix.removeprefix("data:")
    if (
        parsed.scheme != "data"
        or not separator
        or _IMAGE_MEDIA_TYPE_PATTERN.fullmatch(parsed_media_type) is None
    ):
        raise ValueError("images must use an HTTP(S) URL or a base64 image data URI")
    if not data:
        raise ValueError("image data must not be empty")
    try:
        base64.b64decode(data, validate=True)
    except (binascii.Error, ValueError) as error:
        raise ValueError("image data is not valid base64") from error
    return core_protocol.ImageContentBlock(
        data=data,
        mime_type=parsed_media_type,
        _meta={INLINE_IMAGE_ALT_TEXT_META_KEY: alt_text} if alt_text is not None else None,
    )


def to_model_json_text(value: object) -> str:
    """Render a JSON value as model text that keeps non-ASCII characters as written.

    `json.dumps` escapes them by default, and the model can quote `\\u00e9` back to the user.
    Surrogate code points stay escaped: UTF-8 cannot encode them.
    """
    text = json.dumps(value, sort_keys=True, ensure_ascii=False)
    return _SURROGATE_PATTERN.sub(lambda match: f"\\u{ord(match.group()):04x}", text)


DEFAULT_TOOL_ERROR_MESSAGE = "Tool returned an error"


def is_model_visible(block: core_protocol.ContentBlock) -> bool:
    """Whether the model sees ``block``: blocks whose audience excludes the assistant are
    for hosts and UIs only."""
    audience = block.annotations.audience if block.annotations is not None else []
    return not audience or "assistant" in audience


def embedded_file_label(uri: str) -> str:
    """The name the model reads for an embedded text file of this URI.

    A URI under ``EMBEDDED_RESOURCE_URI_PREFIX`` shows as its last segment, percent-decoded;
    any other URI shows as written.
    """
    if not uri.startswith(EMBEDDED_RESOURCE_URI_PREFIX):
        return uri
    return unquote(uri.rsplit("/", 1)[-1]) or uri


def says_nothing(parts: Sequence[object]) -> bool:
    """Whether an agent reply's parts hold no tool call and no visible text: only reasoning
    and blank text, or no part at all.

    Such a reply ends its turn with no text, and later model requests leave it out.
    """
    return all(
        isinstance(part, core_protocol.ReasoningPart)
        or (isinstance(part, core_protocol.TextContentBlock) and not part.text.strip())
        for part in parts
    )


def model_text(content: Sequence[core_protocol.ContentBlock]) -> str:
    """The text of ``content`` that the model reads: text meant only for the user is left out."""
    return "\n".join(
        block.text
        for block in content
        if isinstance(block, core_protocol.TextContentBlock) and is_model_visible(block)
    )


def tool_error_message(content: Sequence[core_protocol.ContentBlock]) -> str:
    """The message of a tool result flagged as an error, whichever path returned it.

    It is the text the model sees in the result, else ``DEFAULT_TOOL_ERROR_MESSAGE``.
    Text meant only for the user never reaches it.
    """
    return model_text(content) or DEFAULT_TOOL_ERROR_MESSAGE


def tool_returned_error(
    content: Sequence[core_protocol.ContentBlock],
) -> core_protocol.ProtocolError:
    """The error of a provided tool result its tool flagged as an error (MCP ``isError``)."""
    return core_protocol.ProtocolError(
        code="tool_returned_error",
        message=tool_error_message(content),
        retryable=False,
        details=None,
    )


def _with_core_block_metadata(
    converted: core_protocol.ContentBlock,
    block: session_content.TextContentBlock
    | session_content.ImageContentBlock
    | session_content.AudioContentBlock
    | session_content.ResourceLinkContentBlock
    | session_content.EmbeddedResourceContentBlock,
) -> core_protocol.ContentBlock:
    update: dict[str, object] = {}
    if block.annotations is not None:
        update["annotations"] = core_protocol.ContentAnnotations(
            # to_core_content has refused any other audience; this narrows the type.
            audience=[
                audience
                for audience in block.annotations.audience or []
                if audience in ("user", "assistant")
            ],
            priority=block.annotations.priority,
            last_modified=block.annotations.last_modified,
        )
    # A client cannot set the keys the Runtime owns.
    client_meta = _without_runtime_keys(block.meta)
    if client_meta:
        update["meta"] = {**client_meta, **(converted.meta or {})}
    return converted.model_copy(update=update) if update else converted


def _with_session_block_metadata(
    converted: session_content.ContentBlock,
    block: core_protocol.ContentBlock,
) -> session_content.ContentBlock:
    update: dict[str, object] = {}
    if block.annotations is not None:
        update["annotations"] = session_content.ContentAnnotations(
            audience=list(block.annotations.audience) or None,
            priority=block.annotations.priority,
            last_modified=block.annotations.last_modified,
        )
    public_meta = _without_runtime_keys(block.meta)
    if public_meta:
        update["meta"] = public_meta
    return converted.model_copy(update=update) if update else converted


def is_runtime_meta_key(key: str) -> bool:
    """Whether a block ``_meta`` key is in a namespace the Runtime owns."""
    return key.startswith(RUNTIME_META_KEY_PREFIXES)


def _without_runtime_keys(meta: Mapping[str, JsonValue] | None) -> dict[str, JsonValue]:
    return {key: value for key, value in (meta or {}).items() if not is_runtime_meta_key(key)}


def _data_uri(mime_type: str, data: str) -> str:
    return f"data:{mime_type};base64,{data}"


def web_image_link(
    image: core_protocol.ImageContentBlock,
) -> core_protocol.ResourceLinkContentBlock | None:
    """The link a model reads in place of ``image`` if it is a web image, else ``None``.

    A web image is a source image whose URI is an HTTP(S) URL (``to_core_image_content``). The
    link names it by the last segment of its path, titles it with its alt text, and keeps its
    media type, annotations and client ``_meta``: the link a web image was stored as before it
    was stored as an image.
    """
    uri = web_image_uri(image)
    if uri is None:
        return None
    path = urlparse(uri).path
    alt_text = (image.meta or {}).get(INLINE_IMAGE_ALT_TEXT_META_KEY)
    return core_protocol.ResourceLinkContentBlock(
        uri=uri,
        name=PurePosixPath(path).name or "image",
        title=alt_text if isinstance(alt_text, str) else None,
        mime_type=image.mime_type,
        annotations=image.annotations,
        _meta=_without_runtime_keys(image.meta) or None,
    )


def web_images_as_links[BlockT](
    content: Sequence[BlockT],
) -> list[BlockT | core_protocol.ResourceLinkContentBlock]:
    """``content`` with each web image replaced by the link a model reads in its place.

    For assistant content: Core refuses a source image there, since a model never names bytes the
    platform holds. An assistant's web image is stored as its link, as before web images were
    source images, and reads back as that link.
    """
    return [
        link
        if isinstance(block, core_protocol.ImageContentBlock)
        and (link := web_image_link(block)) is not None
        else block
        for block in content
    ]


def _to_session_resource_link(
    block: core_protocol.ResourceLinkContentBlock,
) -> session_content.ResourceLinkContentBlock:
    return session_content.ResourceLinkContentBlock(
        uri=block.uri,
        name=block.name,
        title=block.title,
        description=block.description,
        media_type=block.mime_type,
        size=block.size,
    )


def _to_session_embedded_resource(
    resource: core_protocol.ResourceContents,
) -> session_content.EmbeddedResourceContentBlock:
    match resource:
        case core_protocol.TextResourceContents():
            return session_content.EmbeddedResourceContentBlock(
                uri=resource.uri, media_type=resource.mime_type, text=resource.text
            )
        case core_protocol.BlobResourceContents():
            return session_content.EmbeddedResourceContentBlock(
                uri=resource.uri, media_type=resource.mime_type, blob=resource.blob
            )
        case _:
            assert_never(resource)


def is_image_media_type(media_type: str | None) -> bool:
    """Whether ``media_type`` names an image, read regardless of case as Core reads it.

    The rule of ``embedded_image`` in Core's ``model_input_projection.rs``, which turns an
    embedded resource that holds an image into ``[Image]`` for a model without image input. A
    notice about that replacement must match it.
    """
    return (media_type or "").lower().startswith("image/")


def _to_core_resource(
    block: session_content.EmbeddedResourceContentBlock,
) -> core_protocol.TextResourceContents | core_protocol.BlobResourceContents:
    if block.text is not None:
        return core_protocol.TextResourceContents(
            uri=block.uri, mime_type=block.media_type, text=block.text
        )
    if block.blob is None:
        # A validated Session block holds exactly one of the two.
        raise AssertionError("embedded resources hold text or blob")
    if not block.blob and is_image_media_type(block.media_type):
        # A model would get an image with no bytes, which a provider refuses.
        raise ValueError("embedded image data must not be empty")
    return core_protocol.BlobResourceContents(
        uri=block.uri, mime_type=block.media_type, blob=block.blob
    )


__all__ = [
    "DEFAULT_TOOL_ERROR_MESSAGE",
    "INLINE_IMAGE_ALT_TEXT_META_KEY",
    "RUNTIME_META_KEY_PREFIX",
    "RUNTIME_META_KEY_PREFIXES",
    "content_refusal_text",
    "is_image_media_type",
    "is_model_visible",
    "is_runtime_meta_key",
    "model_text",
    "to_core_content",
    "to_core_image_content",
    "to_model_json_text",
    "to_session_content",
    "tool_error_message",
    "tool_returned_error",
]
