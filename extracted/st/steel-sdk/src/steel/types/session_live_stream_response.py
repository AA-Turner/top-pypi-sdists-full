# File generated from our OpenAPI spec. See CONTRIBUTING.md for details.

from pydantic import Field as FieldInfo

from .._models import BaseModel

__all__ = ["SessionLiveStreamResponse"]


class SessionLiveStreamResponse(BaseModel):
    """Read-only access to a running session's live video"""

    token: str
    """View-only token for the WHEP endpoint.

    It can't send input or fetch Steel's ICE servers.
    """

    expires_at: str = FieldInfo(alias="expiresAt")
    """When the token expires (ISO 8601).

    A stream that is already connected keeps playing after this time. Call the
    endpoint again for a new token.
    """

    session_id: str = FieldInfo(alias="sessionId")
    """Session ID"""

    whep_url: str = FieldInfo(alias="whepUrl")
    """WHEP endpoint for the session's live video.

    POST an SDP offer here with the token as a Bearer token to receive the stream.
    """
