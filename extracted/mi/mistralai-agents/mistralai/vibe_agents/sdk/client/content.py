"""The content of a user message: the one type that ``agent.run`` and the handles' sends take."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from mistralai.vibe.harness.app_server import session as harness_session
from mistralai.vibe.harness.app_server.session.models.content import (
    AUDIO_NOT_SUPPORTED,
    ContentBlockAdapter,
    drop_refused_metadata,
    refuse_unsupported_blocks,
)
from mistralai.vibe_agents.sdk.authoring.errors import SdkError, UnsupportedAgentFeatureError

__all__ = ["UserContentLike", "refuse_empty_message", "to_session_content"]

type UserContentLike = (
    str
    | Sequence[
        harness_session.TextContentBlock
        | harness_session.ImageContentBlock
        | harness_session.AudioContentBlock
        | harness_session.ResourceLinkContentBlock
        | harness_session.EmbeddedResourceContentBlock
        | Mapping[str, Any]
    ]
)
"""A user message: a string, or a list of Session content blocks, as models or as dicts with
camelCase or snake_case keys, such as ``{"type": "text", "text": "..."}``.

The blocks are the Session's: text, image, resource link and embedded resource, with their
annotations and meta. A resource link is the block ``upload_file()`` returns, such as an
``upload://agents/<id>`` link from ``experimental.upload_file(agent, ...)``. Audio is a Session
block, but no Turn runs it yet, so a send refuses it. A send also refuses an inline SVG image, which
no completion provider takes."""

_EMPTY_MESSAGE = "Turn messages must contain at least one content block"

_SESSION_BLOCK_MODELS = (
    harness_session.TextContentBlock,
    harness_session.ImageContentBlock,
    harness_session.AudioContentBlock,
    harness_session.ResourceLinkContentBlock,
    harness_session.EmbeddedResourceContentBlock,
)


def to_session_content(content: UserContentLike) -> list[harness_session.ContentBlock]:
    """Return the Session content blocks of a user message, refusing what the Session refuses.

    A malformed block of a Session type raises pydantic's ``ValidationError``; audio and any other
    block the Session refuses raise ``UnsupportedAgentFeatureError``. Annotations or meta the Session
    refuses are dropped from their block.
    """
    if isinstance(content, str):
        return [harness_session.TextContentBlock(text=content)]
    # Annotations and meta the Session refuses are dropped, as 1.1.0 dropped them, not refused.
    blocks = [drop_refused_metadata(_session_block(item)) for item in content]
    try:
        return refuse_unsupported_blocks(blocks)
    except ValueError as error:
        raise UnsupportedAgentFeatureError("user_content", str(error)) from error


def _session_block(item: object) -> harness_session.ContentBlock:
    if isinstance(item, _SESSION_BLOCK_MODELS):
        return item
    if not isinstance(item, Mapping):
        raise UnsupportedAgentFeatureError("user_content", f"the Session cannot accept {type(item).__name__} content")
    if not isinstance(item.get("type"), str):
        raise UnsupportedAgentFeatureError("user_content", f"the Session cannot accept {item.get('type')!r} content")
    # Refused whatever its fields, as 1.1.0 refused it, so a malformed clip is not a ValidationError.
    if item["type"] == "audio":
        raise UnsupportedAgentFeatureError("user_content", AUDIO_NOT_SUPPORTED)
    # A block of an unknown type becomes UnknownContentBlock, which refuse_unsupported_blocks refuses.
    return ContentBlockAdapter.validate_python(item)


def refuse_empty_message(blocks: list[harness_session.ContentBlock]) -> list[harness_session.ContentBlock]:
    """Return ``blocks``, or raise ``SdkError`` when there are none or all are blank text."""
    if all(isinstance(block, harness_session.TextContentBlock) and not block.text.strip() for block in blocks):
        raise SdkError(_EMPTY_MESSAGE)
    return blocks
