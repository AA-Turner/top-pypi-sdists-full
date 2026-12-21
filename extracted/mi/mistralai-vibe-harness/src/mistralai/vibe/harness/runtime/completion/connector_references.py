"""Show the model the Mistral connectors a user message references.

A user message can reference one of the user's Mistral connectors with a resource link whose URI
is ``connector://mistral/<uuid>``, with no MIME type or ``application/vnd.mistral.connector``.
The link names the connector only. Session history keeps it as the user sent it; the completion
request shows it in its place as text that names the connector and the tool group to call it
through, and adds one line of guidance before the message. A ``connector://`` URI of another
namespace is not a Mistral connector and stays a plain link.

Canonical IDs follow RFC 9562: UUID versions 1–8, Nil and Max, written as lowercase dashed
hexadecimal. This wire contract is shared with the backend's connector URI writer and reader.
"""

import re
from collections.abc import Mapping, Sequence
from uuid import UUID

from pydantic import ConfigDict

from ...core.protocol import (
    ContentBlock,
    Message,
    ResourceLinkContentBlock,
    TextContentBlock,
    UserMessage,
)
from ..model import RuntimeModel

CONNECTOR_REFERENCE_URI_SCHEME = "connector"
CONNECTOR_REFERENCE_NAMESPACE = "mistral"
CONNECTOR_REFERENCE_MIME_TYPE = "application/vnd.mistral.connector"

CONNECTOR_REFERENCE_GUIDANCE = (
    "The user referenced these connectors for this request: use their tools first, and say why "
    "if they cannot help."
)
UNAVAILABLE_TOOLS_NOTE = "tools are not available in this session"

# A title sits inside the marker's brackets, so brackets and line breaks in it would end or forge
# the marker.
_TITLE_UNSAFE_CHARACTERS = re.compile(r"[\[\]\s]+")

_URI_PREFIX = f"{CONNECTOR_REFERENCE_URI_SCHEME}://{CONNECTOR_REFERENCE_NAMESPACE}/"
_NAMESPACE_PREFIX = re.compile(
    re.escape(_URI_PREFIX.removesuffix("/")) + r"(?=$|[/:?#])", re.IGNORECASE
)


class MountedConnector(RuntimeModel):
    """A Mistral connector a capability revision mounts, as the model reaches it.

    Carried in `CompletionHistoryRequest`, so it rejects unknown fields on serialized payloads.
    """

    model_config = ConfigDict(frozen=True)

    # The name users see: the connector's display name, else its technical name.
    title: str
    # The tool group its tools are called through, None when it mounts no tool.
    tool_group: str | None


def show_connector_references(
    messages: Sequence[Message], connectors: Mapping[UUID, MountedConnector]
) -> list[Message]:
    """Replace each user message's connector links with their marker, after one line of guidance.

    ``connectors`` are the connectors the request's capability revision mounts.
    """

    return [_show(message, connectors) for message in messages]


def _show(message: Message, connectors: Mapping[UUID, MountedConnector]) -> Message:
    if not isinstance(message, UserMessage):
        return message
    markers = [_marker(block, connectors) for block in message.content]
    if all(marker is None for marker in markers):
        return message

    content = [
        block if marker is None else TextContentBlock(text=marker)
        for block, marker in zip(message.content, markers, strict=True)
    ]
    return message.model_copy(
        update={"content": [TextContentBlock(text=f"{CONNECTOR_REFERENCE_GUIDANCE}\n"), *content]}
    )


def _marker(block: ContentBlock, connectors: Mapping[UUID, MountedConnector]) -> str | None:
    """The marker shown in place of a connector link, or ``None`` for any other block."""

    if (
        not isinstance(block, ResourceLinkContentBlock)
        or _NAMESPACE_PREFIX.match(block.uri) is None
    ):
        return None

    connector_id = _connector_id(block)
    connector = connectors.get(connector_id) if connector_id is not None else None
    title = _sanitize_title(connector.title if connector is not None else _link_title(block))
    detail = (
        f"tools: {connector.tool_group}"
        if connector is not None and connector.tool_group is not None
        else UNAVAILABLE_TOOLS_NOTE
    )
    label = f"{title} ({detail})" if title else detail
    return f"[connector: {label}]"


def _connector_id(block: ResourceLinkContentBlock) -> UUID | None:
    """Read an exact canonical connector identity with the connector MIME type or none."""

    if block.mime_type not in (None, CONNECTOR_REFERENCE_MIME_TYPE):
        return None

    # Read the exact wire identity: URL parsers normalize case and remove control characters.
    value = block.uri.removeprefix(_URI_PREFIX)
    try:
        connector_id = UUID(value)
    except ValueError:
        return None
    if str(connector_id) != value:
        return None
    if connector_id.version not in range(1, 9) and connector_id.int not in (0, 2**128 - 1):
        return None
    return connector_id


def _link_title(block: ResourceLinkContentBlock) -> str:
    """The name a person reads for the link, as MCP shows one: its title, else its name.

    A name that only repeats the URI is how a link with no name reaches the Runtime, so it is none.
    """

    if block.title:
        return block.title
    return "" if block.name == block.uri else block.name


def _sanitize_title(title: str) -> str:
    return _TITLE_UNSAFE_CHARACTERS.sub(" ", title).strip()


__all__ = [
    "CONNECTOR_REFERENCE_GUIDANCE",
    "CONNECTOR_REFERENCE_MIME_TYPE",
    "CONNECTOR_REFERENCE_NAMESPACE",
    "CONNECTOR_REFERENCE_URI_SCHEME",
    "MountedConnector",
    "UNAVAILABLE_TOOLS_NOTE",
    "show_connector_references",
]
