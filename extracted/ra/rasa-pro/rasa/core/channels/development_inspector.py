from __future__ import annotations

import asyncio
import json
import time
from typing import (
    TYPE_CHECKING,
    Any,
    Awaitable,
    Callable,
    Dict,
    List,
    Optional,
    Set,
    Text,
    Union,
)
from urllib.parse import urlencode

import structlog
from sanic import (  # type: ignore[attr-defined]
    Blueprint,
    Sanic,
    Websocket,
    exceptions,
    response,
)
from sanic.request import Request
from socketio import AsyncServer

from rasa.api.channels.v1.base import OutputChannel as PublishedOutputChannel
from rasa.api.tracker._storage_context import without_identity_guard
from rasa.core.channels.channel import (
    InputChannel,
    RuntimeAgent,
)
from rasa.core.channels.inspector_spans import (
    SPANS_KEY,
    InspectorSpanFeed,
    tracker_as_dump,
)
from rasa.shared.utils.cli import print_info
from rasa.utils.json_utils import dumps_compact

if TYPE_CHECKING:
    from sanic.response import HTTPResponse

    from rasa.core.channels.channel import UserMessage
    from rasa.core.processor import MessageProcessor
    from rasa.shared.core.trackers import DialogueStateTracker

from rasa.hooks import hookimpl
from rasa.plugin import plugin_manager

INSPECT_TEMPLATE_PATH = "inspector/dist"
SPAN_RELAY_MESSAGE_TYPE = "span"

structlogger = structlog.get_logger()


class DevelopmentInspectorPlugin:
    """Plugin for broadcasting tracker updates to development inspector clients."""

    def __init__(self, inspector: DevelopmentInspectProxy) -> None:
        """Initializes the plugin."""
        self.inspector = inspector
        self.tasks: List[asyncio.Task] = []

    async def _cancel_tasks(self) -> None:
        """Cancel all remaining tasks."""
        for task in self.tasks:
            if not task.done():
                task.cancel()
                await task
        self.tasks = []

    def _cleanup_completed_tasks(self) -> None:
        """Remove tasks that have already completed."""
        self.tasks = [task for task in self.tasks if not task.done()]

    def _create_broadcast_task(self, tracker: DialogueStateTracker) -> None:
        """Creates a task to broadcast tracker updates."""
        task = asyncio.create_task(self.inspector.on_tracker_updated(tracker))
        self.tasks.append(task)
        self._cleanup_completed_tasks()

    @hookimpl
    def after_new_user_message(self, tracker: DialogueStateTracker) -> None:
        """Broadcasts tracker updates after a new user message."""
        self._create_broadcast_task(tracker)

    @hookimpl
    def after_action_executed(self, tracker: DialogueStateTracker) -> None:
        """Broadcasts tracker updates after an action is executed."""
        self._create_broadcast_task(tracker)

    @hookimpl
    def after_response_chunk(
        self,
        tracker: DialogueStateTracker,
        accumulated_text: str,
        response_event_id: Optional[str],
    ) -> None:
        """Broadcasts tracker updates with streaming response text."""
        task = asyncio.create_task(
            self.inspector.on_streaming_response(
                tracker, accumulated_text, response_event_id
            )
        )
        self.tasks.append(task)
        self._cleanup_completed_tasks()

    @hookimpl
    async def after_server_stop(self) -> None:
        """Cancels all remaining tasks when the server stops."""
        await self._cancel_tasks()


class DevelopmentInspectProxy(InputChannel):
    """Development inspector to inspect channel communication.

    It wraps a Rasa Pro input / output providing an inspect ui showing
    the state of the conversation.
    """

    def __init__(
        self,
        underlying: InputChannel,
        server_url: Optional[Text] = None,
    ) -> None:
        """Initializes the DevelopmentInspectProxy channel."""
        super().__init__()
        self.underlying = underlying
        self.server_url = server_url if server_url and server_url != "0.0.0.0" else None
        self.processor: Optional[MessageProcessor] = None
        self.tracker_stream = TrackerStream(get_tracker=self.retrieve_tracker_dump)
        self._turn_start_times: Dict[Text, float] = {}
        self.span_feed = self._inspect_mode_span_feed(underlying)
        # Register the plugin to get tracker updates
        plugin_manager().register(DevelopmentInspectorPlugin(self))

    def name(self) -> Text:  # type: ignore[override]
        """Channel name."""
        return self.underlying.name()

    def _inspect_mode_span_feed(self, underlying: InputChannel) -> InspectorSpanFeed:
        """Build this proxy's span feed; the proxy only exists under ``rasa inspect``.

        When the wrapped channel has a feed (the Inspector channel), that feed
        switches to the inspect-mode default and this proxy shares its history
        store. Other channels get the inspect-mode default store (see
        :func:`~rasa.core.channels.inspector_spans.span_history_store_for`).
        """
        underlying_feed = getattr(underlying, "span_feed", None)
        if isinstance(underlying_feed, InspectorSpanFeed):
            underlying_feed.enable_inspect_mode()
            return underlying_feed.with_sink(self.on_span_message)
        return InspectorSpanFeed(self.on_span_message, inspect_mode=True)

    @classmethod
    def from_credentials(cls, credentials: Optional[Dict[Text, Any]]) -> "InputChannel":
        raise NotImplementedError(
            "Method `from_credentials` not supported for the inspect proxy."
        )

    def url_prefix(self) -> Text:
        return self.underlying.name()

    def get_output_channel(self) -> Optional[PublishedOutputChannel]:
        return self.underlying.get_output_channel()

    def get_metadata(self, request: Request) -> Optional[Dict[Text, Any]]:
        return self.underlying.get_metadata(request)

    def inspect_html_path(self) -> Text:
        """Returns the path to the inspect.html file."""
        from importlib.resources import files

        # `importlib.resources.files` replaces the deprecated
        # `pkg_resources.resource_filename`. Anchored at this module's package
        # (`rasa.core.channels`), it resolves the bundled inspector assets to the
        # same on-disk location the old call returned.
        return str(files(__package__).joinpath(INSPECT_TEMPLATE_PATH))

    async def _get_tracker(self, sender_id: Text) -> DialogueStateTracker:
        """Returns the tracker for the given sender ID."""
        if not self.processor:
            structlogger.error(
                "development_inspector._get_tracker.agent_not_initialized"
            )
            raise ValueError("Agent processor is not initialized.")
        # The guard stops a conversation from being continued; the inspector
        # only displays it, and a broken conversation is the one worth seeing.
        with without_identity_guard():
            return await self.processor.get_tracker(sender_id)

    def _tracker_state(self, tracker: DialogueStateTracker) -> Dict[Text, Any]:
        """Builds the tracker state dict sent to inspector clients."""
        return tracker_as_dump(tracker, self.processor)

    async def retrieve_tracker_dump(self, sender_id: str) -> str:
        """Return the tracker state of *sender_id* as a JSON string.

        Answers a client's ``retrieve`` request, so it also replays the
        conversation's span history under ``spans``; broadcasts never carry
        that key. Named apart from
        :meth:`rasa.api.channels.v1.InputChannel.get_tracker_state`, which
        returns the published dict shape for custom channels.
        """
        tracker = await self._get_tracker(sender_id)
        state = self._tracker_state(tracker)
        state[SPANS_KEY] = await self.span_feed.history(sender_id)
        return dumps_compact(state)

    async def on_tracker_updated(self, tracker: DialogueStateTracker) -> None:
        """Notifies all clients about tracker updates in real-time."""
        if self.tracker_stream and tracker.sender_id:
            state = self._tracker_state(tracker)
            tracker_dump = dumps_compact(state)
            await self.tracker_stream.broadcast(tracker_dump)

    async def on_streaming_response(
        self,
        tracker: DialogueStateTracker,
        accumulated_text: str,
        response_event_id: Optional[str] = None,
    ) -> None:
        """Notifies clients about streaming response text in real-time.

        Creates a synthetic tracker state that includes the accumulated
        streaming text as a temporary bot event.

        Args:
            tracker: Tracker the frame's history is read from.
            accumulated_text: Response text streamed so far.
            response_event_id: Event id of the ``BotUttered`` this text becomes,
                when known. Clients drop the frame once they hold that event.
        """
        if self.tracker_stream and tracker.sender_id:
            from rasa.core.channels.inspector import streaming_bot_event

            state = self._tracker_state(tracker)
            state["events"] = state.get("events", []) + [
                streaming_bot_event(accumulated_text, response_event_id)
            ]
            tracker_dump = dumps_compact(state)
            await self.tracker_stream.broadcast(tracker_dump)

    def start_span_feed(self, loop: asyncio.AbstractEventLoop) -> None:
        """Start relaying engine spans to ``/tracker_stream`` clients."""
        self.span_feed.start(loop)

    async def on_span_message(
        self, conversation_id: str, message: Dict[str, Any]
    ) -> None:
        """Broadcast one span lifecycle message to ``/tracker_stream`` clients.

        Like tracker state, span envelopes go to every connected client by
        design (a local, unauthenticated development tool); the envelope names
        the conversation so clients keep only theirs. Its ``type`` key tells it
        apart from tracker state messages, which carry no ``type``.
        """
        envelope = {
            "type": SPAN_RELAY_MESSAGE_TYPE,
            "conversation_id": conversation_id,
            "span": message,
        }
        await self.tracker_stream.broadcast(dumps_compact(envelope))

    def _record_turn_start_time(self, sender_id: Text) -> None:
        """Records the start time of a new turn."""
        self._turn_start_times[sender_id] = time.time()

    async def serve_inspect_html(self) -> HTTPResponse:
        """Serves the inspect.html file."""
        return await response.file(self.inspect_html_path() + "/index.html")

    def conversation_blueprint(self, agent: RuntimeAgent) -> "Blueprint":
        """Defines a Sanic blueprint."""
        self.sio_server = AsyncServer(async_mode="sanic", cors_allowed_origins=[])

        async def on_new_message(message: "UserMessage") -> None:
            await agent.handle_message(message)

        legacy_blueprint = getattr(self.underlying, "conversation_blueprint", None)
        underlying_webhook = (
            legacy_blueprint(agent) if legacy_blueprint is not None else None
        ) or self.underlying.blueprint(on_new_message)

        if underlying_webhook is None:
            raise NotImplementedError(
                f"{self.underlying.__class__.__name__} needs to provide blueprint()."
            )

        underlying_webhook.static("/assets", self.inspect_html_path() + "/assets")

        @underlying_webhook.route(  # type: ignore[misc]
            "/inspect.html", methods=["GET"], name="inspect"
        )
        async def inspect(_: Request) -> HTTPResponse:
            return await self.serve_inspect_html()

        @underlying_webhook.listener("after_server_start")  # type: ignore[misc]
        async def after_server_start(
            app: Sanic, loop: asyncio.AbstractEventLoop
        ) -> None:
            """Prints a message after the server has started with inspect URL."""
            self.processor = app.ctx.agent.processor
            self.start_span_feed(loop)

            from rasa.core.channels.socketio import SocketIOInput

            if isinstance(self.underlying, SocketIOInput):

                def _cancel_background_tasks_on_disconnect(sender_id: str) -> None:
                    structlogger.debug(
                        "development_inspector.on_disconnect.cancel_background_tasks",
                        sender_id=sender_id,
                        event_info=f"Client disconnected, cancelling "
                        f"background tasks for senderID {sender_id}.",
                    )
                    app.ctx.agent.cancel_background_tasks(sender_id)

                self.underlying.on_disconnect_callback = (
                    _cancel_background_tasks_on_disconnect
                )

            # allow server_url override (e.g. behind a proxy/tunnel),
            # otherwise fall back to the server's serve_location with
            # 0.0.0.0 replaced by localhost
            serve_location = self.server_url or app.serve_location.replace(
                "0.0.0.0", "localhost"
            )

            query_string = urlencode(
                {"projectUrl": serve_location, "channel": self.name()}
            )
            print_info(
                f"Development inspector for channel {self.name()} is running. To "
                f"inspect conversations, visit "
                f"{serve_location}/webhooks/{self.name()}/inspect.html?{query_string}"
            )

        @underlying_webhook.listener("after_server_stop")  # type: ignore[misc]
        async def stop_span_feed(_: Sanic, __: asyncio.AbstractEventLoop) -> None:
            """Stop relaying spans and let queued history reach the disk."""
            self.span_feed.stop()
            await self.span_feed.drain()

        underlying_webhook.add_websocket_route(
            self.tracker_stream, "/tracker_stream", name="tracker_stream"
        )

        return underlying_webhook


def _parse_client_message(message_str: Union[str, bytes]) -> Optional[Dict[str, Any]]:
    """Parse a message from an Inspector client, or return `None` if it is invalid.

    The tracker stream has no authentication, so a message may be anything.
    Only a JSON object is a valid message.

    Args:
        message_str: Raw message received on the websocket.

    Returns:
        The parsed message, or `None` if it is not valid JSON, is nested too
        deeply to parse, or is not a JSON object.
    """
    try:
        message = json.loads(message_str)
    except (ValueError, RecursionError):
        return None
    return message if isinstance(message, dict) else None


class TrackerStream:
    """Stream tracker state to connected clients."""

    def __init__(self, get_tracker: Callable[[str], Awaitable[str]]) -> None:
        """Initializes the TrackerStream."""
        self._connected_clients: Set[Websocket] = set()
        self.get_tracker = get_tracker

    def __name__(self) -> str:
        """Name of the stream."""
        return "tracker_stream"

    async def __call__(self, *args: Any, **kwargs: Any) -> None:
        """Starts the stream."""
        await self.stream(*args, **kwargs)

    async def stream(self, request: Request, ws: Websocket) -> None:
        """Handles connection of a new client."""
        self._connected_clients.add(ws)
        try:
            async for message_str in ws:
                message = _parse_client_message(message_str)
                if message is None:
                    structlogger.warning(
                        "development_inspector.tracker_stream.invalid_message"
                    )
                    continue
                # allows frontend to request the tracker state
                # used when websocket begins
                # also used when URL changes (sender updated)
                if message.get("action") == "retrieve":
                    sender_id = message.get("sender_id")
                    if not sender_id:
                        structlogger.warning(
                            "development_insector.tracker_stream.missing_sender_id"
                        )
                        continue
                    tracker_dump = await self.get_tracker(sender_id)
                    await self._send(ws, tracker_dump)
                else:
                    structlogger.warning(
                        "development_inspector.tracker_stream.unknown_action",
                        message=message,  # no pii
                    )
        finally:
            self._connected_clients.remove(ws)

    async def _send(self, ws: Websocket, message: str) -> None:
        """Sends a message to a connected client."""
        try:
            await ws.send(message)
        except (exceptions.WebsocketClosed, asyncio.CancelledError):
            pass

    async def broadcast(self, message: str) -> None:
        """Broadcasts a message to all connected clients."""
        if not self._connected_clients:
            return
        # create & track tasks to avoid orphaned tasks on shutdown
        tasks = [
            asyncio.create_task(self._send(websocket, message))
            for websocket in self._connected_clients
        ]
        if tasks:
            _, pending = await asyncio.wait(tasks, return_when=asyncio.ALL_COMPLETED)
            # Cancel any pending tasks
            for task in pending:
                task.cancel()
                await task
