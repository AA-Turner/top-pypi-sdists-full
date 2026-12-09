from __future__ import annotations
from pydantic import Field
from typing import Optional
from typing import Any
from .utils.base_model import BaseModel


class RelaySession(BaseModel):
    """RelaySession

    :param session_id: Pass this ID when submitting relay jobs that share this session.
    :type session_id: str
    :param relay_url: HTTP address scoped to this relay session.
    :type relay_url: str
    :param session_websocket_url: Complete WebSocket URL for the training connector. Authenticate with the session owner's Harbor API key.
    :type session_websocket_url: str
    """

    session_id: str = Field(
        description="Pass this ID when submitting relay jobs that share this session."
    )
    relay_url: str = Field(description="HTTP address scoped to this relay session.")
    session_websocket_url: str = Field(
        description="Complete WebSocket URL for the training connector. Authenticate with the session owner's Harbor API key."
    )
