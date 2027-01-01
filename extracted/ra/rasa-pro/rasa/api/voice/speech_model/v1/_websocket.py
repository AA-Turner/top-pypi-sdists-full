"""The provider websocket of a speech model that speaks JSON events."""

import json
from typing import Any, Dict, Mapping, Optional, Union

import aiohttp
from aiohttp import ClientTimeout

from rasa.api.voice._websocket_client import (
    WebSocketClosed,
    create_ssl_client_session,
    open_websocket,
    receive,
)
from rasa.api.voice.speech_model.v1.exceptions import SpeechModelConnectionException


class SpeechModelWebSocket:
    """One speech model session's websocket, and the HTTP session it runs on.

    Errors come out as ``SpeechModelConnectionException`` naming the provider,
    so the voice channel sees one exception type whatever went wrong.

    Args:
        provider_name: Name used in error messages, e.g. "Rime Prism".
        websocket: An already open websocket to use instead of opening one.
            It is not closed by ``close``: whoever opened it owns it.
    """

    def __init__(
        self,
        provider_name: str,
        websocket: Optional[aiohttp.ClientWebSocketResponse] = None,
    ) -> None:
        self._provider_name = provider_name
        self._websocket = websocket
        self._owns_websocket = websocket is None
        self._session: Optional[aiohttp.ClientSession] = None

    @property
    def is_open(self) -> bool:
        """Return whether there is a websocket to talk on."""
        return self._websocket is not None

    async def open(self, url: str, headers: Mapping[str, str]) -> None:
        """Open the websocket, unless one is already open or was given.

        Raises:
            SpeechModelConnectionException: If the websocket could not be
                opened, with the transport error as the cause.
        """
        if self._websocket is not None:
            return
        # The handshake has its own timeout; the session must not time out a
        # websocket that stays open for the whole call.
        self._session = create_ssl_client_session(ClientTimeout(total=None))
        try:
            self._websocket = await open_websocket(self._session, url, headers)
        except (aiohttp.ClientError, TimeoutError) as error:
            await self._close_session()
            raise SpeechModelConnectionException(
                f"{self._provider_name} connection failed: {error}"
            ) from error
        self._owns_websocket = True

    async def send_json(self, event: Dict[str, Any]) -> None:
        """Send one JSON event.

        Raises:
            SpeechModelConnectionException: If the websocket is not open.
            aiohttp.ClientConnectionError: If the connection is gone.
        """
        await self._require_websocket().send_str(json.dumps(event))

    async def receive(self) -> Union[str, bytes]:
        """Wait for the provider's next message.

        Raises:
            SpeechModelConnectionException: If the websocket is not open, or
                closed instead, cleanly or not.
        """
        message = await receive(self._require_websocket())
        if isinstance(message, WebSocketClosed):
            raise SpeechModelConnectionException(
                f"{self._provider_name} closed the session "
                f"(close code {message.code}, reason {message.reason!r})."
            )
        return message

    async def receive_until_closed(self) -> Optional[Union[str, bytes]]:
        """Wait for the provider's next message; None once it ends the session.

        Raises:
            SpeechModelConnectionException: If the websocket is not open, or
                the connection dropped rather than being closed cleanly.
        """
        message = await receive(self._require_websocket())
        if not isinstance(message, WebSocketClosed):
            return message
        if message.is_clean:
            return None
        raise SpeechModelConnectionException(
            f"{self._provider_name} connection dropped (close code {message.code})."
        )

    async def close(self) -> None:
        """Close the websocket, if this object opened it, and the HTTP session."""
        websocket, self._websocket = self._websocket, None
        try:
            if websocket is not None and self._owns_websocket:
                await websocket.close()
        finally:
            await self._close_session()

    def _require_websocket(self) -> aiohttp.ClientWebSocketResponse:
        if self._websocket is None:
            raise SpeechModelConnectionException(
                f"{self._provider_name} session is not connected."
            )
        return self._websocket

    async def _close_session(self) -> None:
        session, self._session = self._session, None
        if session is not None and not session.closed:
            await session.close()
