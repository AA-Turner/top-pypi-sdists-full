"""Validation for custom generic-connection audiences, mirroring the Fabric workload's checks."""

import re
import uuid
from urllib.parse import urlsplit

MAX_CUSTOM_AUDIENCE_LENGTH = 512

_DISALLOWED_CHARACTERS = re.compile(r"[\s\x00-\x1f\x7f]")


def is_valid_custom_audience(audience) -> bool:
    """Return True if ``audience`` is an application ID (GUID) or an https/api resource URI without a scope."""
    if (not isinstance(audience, str)
            or not audience
            or len(audience) > MAX_CUSTOM_AUDIENCE_LENGTH
            or "*" in audience
            or _DISALLOWED_CHARACTERS.search(audience)):
        return False

    if len(audience) == 36:
        try:
            uuid.UUID(audience)
            return True
        except ValueError:
            pass

    try:
        parts = urlsplit(audience)
    except ValueError:
        return False

    # Scopes ("/.default") are not resources; the platform requests tokens by resource.
    if (audience.lower().endswith("/.default")
            or "?" in audience
            or "#" in audience
            or "@" in parts.netloc
            or not parts.netloc):
        return False

    return parts.scheme.lower() in ("https", "api")


def validate_custom_audience(audience) -> str:
    """Raise ValueError if ``audience`` is not an acceptable custom audience; otherwise return it."""
    if not is_valid_custom_audience(audience):
        raise ValueError(
            f"Invalid connection audience '{audience}'. Use an application ID (GUID) or an https:// or api:// "
            "resource URI without a scope, query, or wildcard.")
    return audience
