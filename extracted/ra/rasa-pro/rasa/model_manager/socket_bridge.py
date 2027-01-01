from datetime import datetime, timezone
from typing import Any, Dict, Optional

import structlog
from socketio import AsyncClient, AsyncServer  # type: ignore[attr-defined]
from socketio.exceptions import ConnectionRefusedError

from rasa.model_manager import auth as studio_auth
from rasa.model_manager.runner_service import (
    BotSession,
    bot_path,
    inspector_socketio_path,
)

structlogger = structlog.get_logger()


# A simple in-memory store for active chat connections to studio frontend
socket_proxy_clients = {}


async def socketio_websocket_traffic_wrapper(
    sio_server: AsyncServer,
    running_bots: Dict[str, BotSession],
    sid: str,
    environ: Dict[str, Any],
    auth: Optional[Dict],
) -> bool:
    """Wrapper for bridging the user chat websocket and the bot server.

    Authenticates once at connection establishment (accepted exception:
    revocation does not disconnect an established bridge — SWI-1437).
    Reconnects re-authenticate automatically because this handler runs per
    connection.
    """
    await _authenticate_socket_connection(environ, sid, auth)

    deployment_id = auth.get("deployment_id") if isinstance(auth, dict) else None

    if not isinstance(deployment_id, str) or not deployment_id:
        structlogger.error("model_runner.bot_no_deployment_id", sid=sid)
        raise ConnectionRefusedError("model_runner.bot_no_deployment_id")

    bot = running_bots.get(deployment_id)
    if bot is None:
        structlogger.error("model_runner.bot_not_found", deployment_id=deployment_id)
        raise ConnectionRefusedError("model_runner.bot_not_found")

    if not bot.is_alive():
        structlogger.error("model_runner.bot_not_alive", deployment_id=deployment_id)
        raise ConnectionRefusedError("model_runner.bot_not_alive")

    try:
        client = await create_bridge_client(
            sio_server, bot.internal_url, sid, deployment_id, running_bots
        )
    except Exception as exc:
        structlogger.error(
            "model_runner.bot_connection_failed",
            deployment_id=deployment_id,
            error=str(exc),
        )
        raise ConnectionRefusedError("model_runner.bot_connection_failed") from exc

    if client.sid is not None:
        structlogger.debug(
            "model_runner.bot_connection_established", deployment_id=deployment_id
        )
        socket_proxy_clients[sid] = client
        return True
    else:
        structlogger.error(
            "model_runner.bot_connection_failed", deployment_id=deployment_id
        )
        raise ConnectionRefusedError("model_runner.bot_connection_failed")


async def _authenticate_socket_connection(
    environ: Dict[str, Any], sid: str, auth: Optional[Dict]
) -> None:
    """Verify the Authorization header token, else the CONNECT payload token.

    Studio's backend proxy sends its service token in the header and cannot
    strip a payload token, so the header wins over any payload token. Browsers
    that connect directly send a session token in the payload. Legacy mode has
    no bearer token check, so it uses the payload token only.
    """
    request = environ.get("sanic.request")
    policy = studio_auth.policy_from_app(request.app) if request is not None else None
    if policy is None or policy.socket_verifier is None:
        structlogger.error("model_runner.socket_auth_not_configured", sid=sid)
        raise ConnectionRefusedError("model_runner.auth_not_configured")

    header_token = None
    if policy.rest_verifier is not None:
        header_token = studio_auth.bearer_token(environ.get("HTTP_AUTHORIZATION"))
    payload_token = _payload_token(auth)
    if header_token is None and payload_token is None:
        structlogger.error("model_runner.user_no_token", sid=sid)
        raise ConnectionRefusedError("model_runner.user_no_token")

    token_source = "header" if header_token is not None else "payload"
    try:
        if header_token is not None:
            await policy.verify_bearer_token(header_token)
        elif payload_token is not None:
            await policy.socket_verifier.verify(payload_token)
    except studio_auth.AuthenticationError as error:
        structlogger.error(
            "model_runner.user_authentication_failed",
            sid=sid,
            token_source=token_source,
            error_type=type(error.__cause__ or error).__name__,
        )
        raise ConnectionRefusedError("model_runner.user_authentication_failed")
    except studio_auth.AuthUnavailableError:
        structlogger.error(
            "model_runner.auth_unavailable", sid=sid, token_source=token_source
        )
        raise ConnectionRefusedError("model_runner.auth_unavailable")


def _payload_token(auth: Any) -> Optional[str]:
    """Return the CONNECT payload's token, or None when it is missing or not text."""
    token = auth.get("token") if isinstance(auth, dict) else None
    return token if isinstance(token, str) and token else None


def create_bridge_server(
    sio_server: AsyncServer, running_bots: Dict[str, BotSession]
) -> None:
    """Create handlers for the socket server side.

    Forwards messages coming from the user to the bot.
    """

    @sio_server.on("connect")
    async def socketio_websocket_traffic(
        sid: str, environ: Dict, auth: Optional[Dict]
    ) -> bool:
        """Bridge websockets between user chat socket and bot server."""
        return await socketio_websocket_traffic_wrapper(
            sio_server, running_bots, sid, environ, auth
        )

    @sio_server.on("disconnect")
    async def disconnect(sid: str, reason: Optional[str] = None) -> None:
        """Close the bot connection of a browser socket that went away."""
        structlogger.debug("model_runner.bot_disconnect", sid=sid, reason=reason)
        client = socket_proxy_clients.pop(sid, None)
        if client is not None:
            await client.disconnect()

    @sio_server.on("*")
    async def handle_message(event: str, sid: str, data: Dict[str, Any]) -> None:
        """Bridge messages between user and bot.

        Both incoming user messages to the bot_url and
        bot responses sent back to the client need to
        happen in parallel in an async way.
        """
        client = socket_proxy_clients.get(sid)
        if client is None:
            structlogger.error("model_runner.bot_not_connected", sid=sid)
            return

        await client.emit(event, data)


async def create_bridge_client(
    sio_server: AsyncServer,
    url: str,
    sid: str,
    deployment_id: str,
    running_bots: Dict[str, BotSession],
) -> AsyncClient:
    """Create a new socket bridge client.

    Forwards messages coming from the bot to the user.
    """
    # The browser socket is bound to this bot process. When the process goes
    # away the browser has to connect again, so it reaches whatever process
    # now runs under the deployment id instead of this one's old port.
    client = AsyncClient(reconnection=False)

    await client.connect(
        url, socketio_path=inspector_socketio_path(bot_path(deployment_id))
    )

    @client.event  # type: ignore[misc]
    async def session_confirm(data: Dict[str, Any]) -> None:
        structlogger.debug(
            "model_runner.bot_session_confirmed", deployment_id=deployment_id
        )
        await sio_server.emit("session_confirm", data, room=sid)

    @client.event  # type: ignore[misc]
    async def bot_message(data: Dict[str, Any]) -> None:
        structlogger.debug("model_runner.bot_message", deployment_id=deployment_id)
        if bot := running_bots.get(deployment_id):
            bot.last_active_at = datetime.now(timezone.utc)
        await sio_server.emit("bot_message", data, room=sid)

    @client.event  # type: ignore[misc]
    async def error(data: Dict[str, Any]) -> None:
        structlogger.debug(
            "model_runner.bot_error", deployment_id=deployment_id, data=data
        )
        await sio_server.emit("error", data, room=sid)

    @client.event  # type: ignore[misc]
    async def voice_error(data: Dict[str, Any]) -> None:
        structlogger.debug(
            "model_runner.bot_voice_error", deployment_id=deployment_id, data=data
        )
        await sio_server.emit("voice_error", data, room=sid)

    @client.event  # type: ignore[misc]
    async def rasa_error(data: Dict[str, Any]) -> None:
        structlogger.debug(
            "model_runner.bot_rasa_error", deployment_id=deployment_id, data=data
        )
        await sio_server.emit("rasa_error", data, room=sid)

    @client.event  # type: ignore[misc]
    async def tracker(data: Dict[str, Any]) -> None:
        await sio_server.emit("tracker", data, room=sid)

    @client.event  # type: ignore[misc]
    async def span(data: Dict[str, Any]) -> None:
        await sio_server.emit("span", data, room=sid)

    @client.event  # type: ignore[misc]
    async def disconnect(reason: Optional[str] = None) -> None:
        structlogger.debug(
            "model_runner.bot_connection_closed",
            deployment_id=deployment_id,
            reason=reason,
        )
        await _disconnect_browser_from_lost_bot(sio_server, sid)

    @client.event  # type: ignore[misc]
    async def connect_error(data: Any = None) -> None:
        structlogger.error(
            "model_runner.bot_connection_error", deployment_id=deployment_id
        )
        await _disconnect_browser_from_lost_bot(sio_server, sid)

    return client


async def _disconnect_browser_from_lost_bot(sio_server: AsyncServer, sid: str) -> None:
    """Disconnect the browser socket whose bot connection went away.

    The bot client is only forgotten, not closed: it is already closing, and
    this runs inside its own read loop, which closing it would wait on.
    """
    socket_proxy_clients.pop(sid, None)
    await sio_server.disconnect(sid)
