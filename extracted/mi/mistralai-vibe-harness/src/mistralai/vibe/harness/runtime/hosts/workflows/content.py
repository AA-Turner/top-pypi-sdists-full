"""Resolve Workflow-hosted attachments into Harness content blocks."""

import base64
import binascii
import posixpath
import re
from collections import defaultdict, deque
from collections.abc import Sequence
from pathlib import PurePosixPath
from urllib.parse import unquote, urlsplit

from ....app_server.session.file_metadata import normalize_mime_type
from ....core import protocol as core_protocol
from ...model import RuntimeModel
from ...sandbox import (
    SandboxPort,
    SandboxReadFileRequest,
)

VIBE_CODE_UPLOAD_ROOT = "/mnt/vibefs/uploads"
MAX_TOTAL_IMAGE_BYTES = 1_000_000
# Uploads sent as image content: `_detect_image_mime_type` must recognise each. Any other upload,
# SVG included, goes as a file link the agent reads with its tools. `image/jpg` is a JPEG that some
# clients label so, and uploads accept it.
_IMAGE_UPLOAD_MIME_TYPES = frozenset(
    {"image/png", "image/jpeg", "image/jpg", "image/gif", "image/webp"}
)

_CONTENT_MARKER_PATTERN = re.compile(
    r"\[image: (?P<image>data:[^\]]+)\]|\[resource: (?P<resource>[^\]]+)\]"
)


class WorkflowAttachmentReference(RuntimeModel):
    uri: str
    name: str | None = None
    mime_type: str | None = None


def requires_workflow_attachment_resolution(
    attachments: Sequence[WorkflowAttachmentReference],
) -> bool:
    return any(_is_vibe_code_upload_image(attachment) for attachment in attachments)


async def resolve_workflow_attachment_content(
    sandbox: SandboxPort,
    attachments: Sequence[WorkflowAttachmentReference],
) -> list[core_protocol.ContentBlock]:
    content: list[core_protocol.ContentBlock] = []
    total_image_bytes = 0
    for attachment in attachments:
        if not _is_vibe_code_upload_image(attachment):
            content.append(resource_link_content(attachment))
            continue
        source = await sandbox.read_file(
            SandboxReadFileRequest(
                path=_vibe_code_upload_path(attachment.uri),
                max_bytes=MAX_TOTAL_IMAGE_BYTES,
            )
        )
        if total_image_bytes + source.size_bytes > MAX_TOTAL_IMAGE_BYTES:
            raise ValueError(
                f"Vibe Code image attachments exceed the {MAX_TOTAL_IMAGE_BYTES}-byte total limit"
            )
        total_image_bytes += source.size_bytes
        content.append(
            _image_content_from_bytes(
                data=source.content_base64,
                content=source.content_bytes(),
            )
        )
    return content


def materialize_marked_content(
    prompt: str,
    attachments: Sequence[WorkflowAttachmentReference],
    resolved_attachment_content: Sequence[core_protocol.ContentBlock],
) -> list[core_protocol.ContentBlock]:
    if len(attachments) != len(resolved_attachment_content):
        raise ValueError("resolved attachment content must match attachment references")

    content: list[core_protocol.ContentBlock] = []
    attachment_indexes: dict[str, deque[int]] = defaultdict(deque)
    for index, attachment in enumerate(attachments):
        attachment_indexes[attachment.uri].append(index)

    consumed_indexes: set[int] = set()
    position = 0
    for marker in _CONTENT_MARKER_PATTERN.finditer(prompt):
        image_url = marker.group("image")
        if image_url is not None:
            _append_text(content, prompt[position : marker.start()])
            content.append(_image_content(image_url))
            position = marker.end()
            continue

        resource_uri = marker.group("resource")
        if resource_uri is None or not attachment_indexes[resource_uri]:
            continue
        attachment_index = attachment_indexes[resource_uri].popleft()
        _append_text(content, prompt[position : marker.start()])
        content.append(resolved_attachment_content[attachment_index])
        consumed_indexes.add(attachment_index)
        position = marker.end()

    _append_text(content, prompt[position:])
    content.extend(
        attachment_content
        for index, attachment_content in enumerate(resolved_attachment_content)
        if index not in consumed_indexes
    )
    return _validate_final_image_content(content or [core_protocol.TextContentBlock(text="")])


def resource_link_content(
    attachment: WorkflowAttachmentReference,
) -> core_protocol.ResourceLinkContentBlock:
    return core_protocol.ResourceLinkContentBlock(
        uri=attachment.uri,
        name=attachment.name or attachment.uri,
        mime_type=attachment.mime_type,
    )


def _is_vibe_code_upload_image(attachment: WorkflowAttachmentReference) -> bool:
    if attachment.mime_type is None:
        return False
    if normalize_mime_type(attachment.mime_type) not in _IMAGE_UPLOAD_MIME_TYPES:
        return False
    try:
        _vibe_code_upload_path(attachment.uri)
    except ValueError:
        return False
    return True


def _vibe_code_upload_path(uri: str) -> str:
    parsed = urlsplit(uri)
    if parsed.scheme != "file" or parsed.netloc or parsed.query or parsed.fragment:
        raise ValueError("Vibe Code image attachments must use a local file URI")
    path = _validate_sandbox_path(unquote(parsed.path))
    if path == VIBE_CODE_UPLOAD_ROOT or not path.startswith(f"{VIBE_CODE_UPLOAD_ROOT}/"):
        raise ValueError("Vibe Code image attachments must be stored under /mnt/vibefs/uploads")
    return path


def _validate_sandbox_path(path: str) -> str:
    if not path:
        raise ValueError("sandbox path cannot be empty")
    if "\0" in path:
        raise ValueError(f"sandbox path cannot contain NUL bytes: {path!r}")
    pure_path = PurePosixPath(path)
    if not pure_path.is_absolute():
        raise ValueError(f"sandbox path must be absolute: {path!r}")
    if ".." in pure_path.parts:
        raise ValueError(f"sandbox path cannot contain parent traversal: {path!r}")
    return posixpath.normpath(path)


def _detect_image_mime_type(content: bytes) -> str:
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if content.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if len(content) >= 12 and content.startswith(b"RIFF") and content[8:12] == b"WEBP":
        return "image/webp"
    raise ValueError("Vibe Code image attachments support only PNG, JPEG, GIF, and WebP files")


def _image_content_from_bytes(data: str, content: bytes) -> core_protocol.ImageContentBlock:
    return core_protocol.ImageContentBlock(
        data=data,
        mime_type=_detect_image_mime_type(content),
    )


def _decode_image_data(data: str) -> bytes:
    try:
        return base64.b64decode(data.encode("ascii"), validate=True)
    except (binascii.Error, UnicodeEncodeError) as error:
        raise ValueError("image data must be valid base64") from error


def _validate_final_image_content(
    content: Sequence[core_protocol.ContentBlock],
) -> list[core_protocol.ContentBlock]:
    total_image_bytes = 0
    validated_content: list[core_protocol.ContentBlock] = []
    for block in content:
        if not isinstance(block, core_protocol.ImageContentBlock):
            validated_content.append(block)
            continue
        image_bytes = _decode_image_data(block.data)
        if total_image_bytes + len(image_bytes) > MAX_TOTAL_IMAGE_BYTES:
            raise ValueError(
                f"Vibe Code images exceed the {MAX_TOTAL_IMAGE_BYTES}-byte total limit"
            )
        total_image_bytes += len(image_bytes)
        validated_content.append(
            block.model_copy(
                update={"mime_type": _detect_image_mime_type(image_bytes)},
            )
        )
    return validated_content


def _append_text(content: list[core_protocol.ContentBlock], text: str) -> None:
    if text:
        content.append(core_protocol.TextContentBlock(text=text))


def _image_content(image_url: str) -> core_protocol.ImageContentBlock:
    data_prefix, separator, data = image_url.partition(";base64,")
    if not separator or not data_prefix.startswith("data:"):
        raise ValueError("inline images must use a base64 data URI")
    declared_mime_type = data_prefix.removeprefix("data:").partition(";")[0]
    if not declared_mime_type.lower().startswith("image/"):
        raise ValueError("inline image data URIs must declare an image media type")
    return _image_content_from_bytes(data=data, content=_decode_image_data(data))


__all__ = [
    "MAX_TOTAL_IMAGE_BYTES",
    "VIBE_CODE_UPLOAD_ROOT",
    "WorkflowAttachmentReference",
    "materialize_marked_content",
    "requires_workflow_attachment_resolution",
    "resolve_workflow_attachment_content",
    "resource_link_content",
]
