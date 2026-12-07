"""Find the resource links a Session message and its private context carry, and compare them."""

from collections.abc import Iterable, Mapping
from uuid import UUID

from pydantic import JsonValue

from ...core import protocol as core_protocol
from ...runtime.content import to_session_content
from .file_metadata import normalize_mime_type
from .models.content import ContentBlock, ContentBlockAdapter, ResourceLinkContentBlock
from .transport import SessionMessageRejectedError

type MessageContentBlock = ContentBlock | core_protocol.ContentBlock | Mapping[str, JsonValue]


def message_resource_link_blocks(
    message: Iterable[MessageContentBlock],
    context_contents: Iterable[Iterable[MessageContentBlock]] = (),
) -> list[ResourceLinkContentBlock]:
    """Read message and context links with their supplied metadata, without modifying content.

    Hosts unwrap their context-message envelopes before calling this function. Core links
    and Workflow JSON links are read through the Session models, annotations and meta
    included; a malformed JSON link raises ``SessionMessageRejectedError`` coded
    ``upload_link_invalid``.
    """
    links: list[ResourceLinkContentBlock] = []
    for content in (message, *context_contents):
        for block in content:
            if isinstance(block, ResourceLinkContentBlock):
                links.append(block)
                continue
            if isinstance(block, core_protocol.ResourceLinkContentBlock):
                [converted] = to_session_content([block])
                # A web image link reads back as an image, which names no upload.
                if isinstance(converted, ResourceLinkContentBlock):
                    links.append(converted)
                continue
            if isinstance(block, Mapping) and block.get("type") == "resource_link":
                try:
                    link = ContentBlockAdapter.validate_python(block)
                except ValueError as error:
                    raise SessionMessageRejectedError(
                        str(error), code="upload_link_invalid"
                    ) from error
                assert isinstance(link, ResourceLinkContentBlock)
                links.append(link)
    return links


def require_link_matches(
    link: ResourceLinkContentBlock,
    *,
    name: str,
    size: int,
    media_type: str,
    upload_id: UUID | None = None,
) -> None:
    """Refuse a link whose supplied name, size or MIME type differs from the stored file.

    A field the link omits passes, and MIME types are compared after normalization. Raises
    ``SessionMessageRejectedError`` coded ``upload_metadata_mismatch``.
    """
    # Core requires a name, so core conversion names an unnamed link by its URI.
    if link.name is not None and link.name != link.uri and link.name != name:
        field = "name"
    elif link.size is not None and link.size != size:
        field = "size"
    elif link.media_type is not None and normalize_mime_type(
        link.media_type
    ) != normalize_mime_type(media_type):
        field = "MIME type"
    else:
        return
    raise SessionMessageRejectedError(
        f"The {field} of {link.uri} does not match the stored file",
        code="upload_metadata_mismatch",
        upload_id=upload_id,
    )
