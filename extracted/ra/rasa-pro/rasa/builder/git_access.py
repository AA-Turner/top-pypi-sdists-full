import base64
import binascii
from typing import Mapping, Optional

import structlog

from rasa.builder.constants import HEADER_GIT_ACCESS
from rasa.builder.models import GitAccess

structlogger = structlog.get_logger()


class GitAccessUnavailable(Exception):
    """Studio sent no usable Git access for this request."""


def read_git_access(headers: Mapping[str, str]) -> Optional[GitAccess]:
    """Return the Git access Studio attached, or None when it sent no header."""
    value = headers.get(HEADER_GIT_ACCESS)
    if value is None:
        return None
    try:
        if value == "unavailable":
            raise GitAccessUnavailable
        return GitAccess.model_validate_json(base64.b64decode(value, validate=True))
    except (binascii.Error, ValueError, GitAccessUnavailable) as exc:
        structlogger.warning(
            "builder.git_access.unusable_header", reason=type(exc).__name__
        )
        raise GitAccessUnavailable("Git access is unavailable.") from None
