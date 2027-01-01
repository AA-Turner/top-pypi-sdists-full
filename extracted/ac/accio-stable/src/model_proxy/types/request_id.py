"""Readable local request identifiers and safe recognition of archived IDs."""

from datetime import datetime, timezone
import re
from secrets import token_urlsafe

from model_proxy.types.endpoint import ModelEndpoint


_PATTERN = re.compile(
    r"(?:chat|msg|resp|models)-[0-9]{4}-[0-9]{9}Z-[A-Za-z0-9_-]{8}|[0-9a-f]{32}")


def new_request_id(endpoint: ModelEndpoint) -> str:
    """Include endpoint and UTC milliseconds; 48 random bits separate concurrent processes."""
    prefix = {ModelEndpoint.CHAT_COMPLETIONS: "chat", ModelEndpoint.MESSAGES: "msg",
              ModelEndpoint.RESPONSES: "resp", ModelEndpoint.MODELS: "models"}[endpoint]
    now = datetime.now(timezone.utc)
    return f"{prefix}-{now:%m%d-%H%M%S}{now.microsecond // 1000:03d}Z-{token_urlsafe(6)}"


def is_request_id(value: object) -> bool:
    """Recognize generated IDs and legacy UUID hex without publishing arbitrary metadata."""
    return isinstance(value, str) and _PATTERN.fullmatch(value) is not None
