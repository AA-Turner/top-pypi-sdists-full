"""REST Mantle input channel builtin."""

from __future__ import annotations

import asyncio
import inspect
import json
from asyncio import CancelledError, Queue
from functools import partial
from typing import Any, Awaitable, Callable, Dict, NoReturn, Optional, Union

import structlog
from sanic import Blueprint, response
from sanic.request import Request
from sanic.response import BaseHTTPResponse, HTTPResponse, ResponseStream

import rasa.utils.endpoints
from rasa.api.channels._credentials import peer_class
from rasa.api.channels._runtime import RuntimeAgent
from rasa.api.channels._tracker_store_outage import (
    TRACKER_STORE_UNAVAILABLE_ERROR_CODE,
    TRACKER_STORE_UNAVAILABLE_STATUS,
    TrackerStoreOutageRecorder,
    tracker_store_outage_body,
)
from rasa.api.channels.v1.base import InputChannel, OutputChannel
from rasa.api.channels.v1.collector import CollectingOutputChannel
from rasa.api.channels.v1.types import ChannelSettings, OnNewMessageType, UserMessage

structlogger = structlog.get_logger()

FailureRecovery = Callable[[BaseException, str, OutputChannel], Awaitable[bool]]
"""Answers a failed message handler; returns whether the user was answered."""


async def recover_with_agent(
    agent: Any,
    error: BaseException,
    sender_id: str,
    output_channel: OutputChannel,
    *,
    input_channel: Optional[str] = None,
) -> bool:
    """Ask the agent to answer a message handler failure.

    Never raises: a missing or broken agent leaves the failure to the caller.
    """
    from rasa.mantle.builtin_skills import InternalErrorReason

    try:
        return bool(
            await agent.recover_from_outside_turn_failure(
                InternalErrorReason.REST_MESSAGE_FAILED.value,
                error,
                sender_id,
                output_channel,
                input_channel=input_channel,
            )
        )
    except Exception as exc:
        structlogger.error(
            "rest.message.recovery_failed", error_type=type(exc).__name__
        )
        return False


def _failure_recovery_for(
    request: Request, input_channel: Optional[str] = None
) -> Optional[FailureRecovery]:
    agent = getattr(request.app.ctx, "agent", None)
    if agent is None:
        return None
    return partial(recover_with_agent, agent, input_channel=input_channel)


class OutageRecordingCollector(TrackerStoreOutageRecorder, CollectingOutputChannel):
    """Collector that can answer a tracker store outage with status 503.

    Whoever answers the failed turn produces the reply; the record it leaves
    here only decides the status and the body. The 503 body carries the
    messages that answer the failure: those sent after the record, plus the
    ones the record says were already sent. Earlier replies belong to a turn
    that was not stored.
    """

    _messages_before_tracker_store_outage: int = 0

    def _record_tracker_store_outage(self, turn_executed: bool) -> bool:
        self._messages_before_tracker_store_outage = max(
            len(self.messages) - self.tracker_store_outage_replies_already_sent, 0
        )
        return super()._record_tracker_store_outage(turn_executed)

    def tracker_store_outage_response(self) -> Optional[HTTPResponse]:
        """Return the 503 answer, or ``None`` when the turn did not fail."""
        turn_executed = self.tracker_store_outage_turn_executed
        if turn_executed is None:
            return None
        return response.json(
            tracker_store_outage_body(
                turn_executed,
                self.messages[self._messages_before_tracker_store_outage :],
            ),
            status=TRACKER_STORE_UNAVAILABLE_STATUS,
        )


def _tracker_store_outage_response(collector: Any) -> Optional[HTTPResponse]:
    """Return the collector's 503 answer; ``None`` for one that records none."""
    outage_response = getattr(collector, "tracker_store_outage_response", None)
    return outage_response() if outage_response is not None else None


class _RestOutputChannel(OutageRecordingCollector):
    """Output channel for the built-in, non-streaming REST webhook handler."""

    @property
    def wants_tracker_state(self) -> bool:
        """This channel never reads tracker_state."""
        return False


class RestInput(InputChannel):
    """HTTP input channel for chat frontends.

    Builders subclass this channel and override ``get_metadata`` to attach
    request data to each message, or ``blueprint`` to change the routes. The
    ``_extract_*`` request hooks are internal and may change between versions.
    """

    @classmethod
    def name(cls) -> str:
        return "rest"

    def connect(self, settings: ChannelSettings) -> None:
        """Accept settings without opening an external connection."""

    def _rest_output_channel_class(self) -> type:
        """Output channel class used by the non-streaming webhook."""
        return peer_class(self, _RestOutputChannel)

    def _queue_output_channel_class(self) -> type:
        """Output channel class used by the streaming webhook."""
        return peer_class(self, QueueOutputChannel)

    @staticmethod
    async def on_message_wrapper(
        on_new_message: Callable[[UserMessage], Awaitable[Any]],
        text: str,
        queue: Queue,
        sender_id: str,
        input_channel: str,
        metadata: Optional[Dict[str, Any]],
        on_failure: Optional[FailureRecovery] = None,
        output_channel_class: Optional[type] = None,
    ) -> None:
        collector = (output_channel_class or QueueOutputChannel)(queue)
        try:
            message = UserMessage(
                text,
                collector,
                sender_id,
                input_channel=input_channel,
                metadata=metadata,
            )
            await on_new_message(message)
        except Exception as exc:
            # Answer before the DONE sentinel so the client still gets the reply.
            if on_failure is None or not await on_failure(exc, sender_id, collector):
                raise
        finally:
            turn_executed = getattr(
                collector, "tracker_store_outage_turn_executed", None
            )
            if turn_executed is not None:
                # The status was sent with the first line, so a tracker store
                # outage is the last line, after the reply that answers it.
                await queue.put(
                    {
                        "error": TRACKER_STORE_UNAVAILABLE_ERROR_CODE,
                        "turn_executed": turn_executed,
                    }
                )
            await queue.put("DONE")

    async def _extract_sender(self, req: Request) -> Optional[str]:
        return req.json.get("sender", None)

    async def _authenticate_request(self, request: Request, sender_id: Any) -> None:
        app_context = getattr(getattr(request, "app", None), "ctx", None)
        authenticator = getattr(app_context, "channel_authenticator", None)
        if authenticator is None:
            return
        # Check the id the conversation is stored under: `UserMessage` turns a
        # JSON number sender into a string, and a user JWT names it as a string.
        conversation_id = str(sender_id) if sender_id is not None else None
        await authenticator(request, conversation_id=conversation_id)

    def _extract_message(self, req: Request) -> Optional[str]:
        return req.json.get("message", None)

    def _extract_input_channel(self, req: Request) -> str:
        return req.json.get("input_channel") or self.name()

    def get_metadata(self, request: Request) -> Optional[Dict[str, Any]]:
        """Extract metadata from the incoming request body."""
        return request.json.get("metadata", None)

    async def stream_response(
        self,
        on_new_message: Callable[[UserMessage], Awaitable[None]],
        text: str,
        sender_id: str,
        input_channel: str,
        metadata: Optional[Dict[str, Any]],
        resp: ResponseStream,
        on_failure: Optional[FailureRecovery] = None,
    ) -> None:
        """Stream the response to the client."""
        q: Queue = Queue()
        task = asyncio.ensure_future(
            self.on_message_wrapper(
                on_new_message,
                text,
                q,
                sender_id,
                input_channel,
                metadata,
                on_failure=on_failure,
                output_channel_class=self._queue_output_channel_class(),
            )
        )
        while True:
            result = await q.get()
            if result == "DONE":
                break
            await resp.write(json.dumps(result) + "\n")

        try:
            await task
        except Exception:
            # The 200 status is already sent, so only end the stream; the wire
            # format stays unchanged.
            structlogger.exception(
                "rest.stream.message_handling_failed", sender_id=sender_id
            )

    async def receive_messages(
        self, request: Request, on_new_message: Callable[[UserMessage], Awaitable[None]]
    ) -> Union[BaseHTTPResponse, ResponseStream]:
        sender_id = await self._extract_sender(request)
        await self._authenticate_request(request, sender_id)
        text = self._extract_message(request)
        should_use_stream = rasa.utils.endpoints.bool_arg(
            request, "stream", default=False
        )
        input_channel = self._extract_input_channel(request)
        metadata = self.get_metadata(request)
        on_failure = _failure_recovery_for(request, input_channel)

        if should_use_stream:
            return ResponseStream(
                partial(
                    self.stream_response,
                    on_new_message,
                    text,
                    sender_id,
                    input_channel,
                    metadata,
                    on_failure=on_failure,
                ),
                content_type="text/event-stream",
            )

        collector = self._rest_output_channel_class()()
        try:
            await on_new_message(
                UserMessage(
                    text,
                    collector,
                    sender_id,
                    input_channel=input_channel,
                    metadata=metadata,
                    headers=request.headers,
                )
            )
        except CancelledError:
            structlogger.error(
                "rest.message.received.timeout",
                event_info="Message processing was cancelled.",
            )
        except Exception as exc:
            structlogger.exception(
                "rest.message.received.failure",
                event_info="Message processing failed.",
            )
            if on_failure is not None:
                await on_failure(exc, sender_id, collector)

        # The reply comes from whoever answered the failed turn. A tracker
        # store outage recorded on the collector only changes the status and
        # the body; every other failed turn keeps status 200.
        return _tracker_store_outage_response(collector) or response.json(
            collector.messages
        )

    def blueprint(self, on_new_message: OnNewMessageType) -> Blueprint:
        """Group the collection of endpoints used by the REST channel."""
        module_type = inspect.getmodule(self)
        module_name = module_type.__name__ if module_type is not None else None

        custom_webhook = Blueprint(
            "custom_webhook_{}".format(type(self).__name__),
            module_name,
        )

        @custom_webhook.route("/", methods=["GET"])
        async def health(request: Request) -> HTTPResponse:
            return response.json({"status": "ok"})

        @custom_webhook.route("/webhook", methods=["POST"])
        async def receive(request: Request) -> Union[ResponseStream, BaseHTTPResponse]:
            return await self.receive_messages(request, on_new_message)

        @custom_webhook.route(
            "/cancel_background_tasks/<sender_id:str>", methods=["POST"]
        )
        async def cancel_background_tasks(
            request: Request, sender_id: str
        ) -> HTTPResponse:
            """Cancel any in-flight background processing for the given sender."""
            await self._authenticate_request(request, sender_id)
            structlogger.debug(
                "rest.cancel_background_tasks",
                sender_id=sender_id,
            )
            try:
                cancelled = RuntimeAgent(request.app).cancel_in_flight_turn(sender_id)
            except Exception as e:
                structlogger.warning(
                    "rest.cancel_background_tasks.error",
                    sender_id=sender_id,
                    error=str(e),
                )
                return response.json({"cancelled": False}, status=500)

            return response.json({"cancelled": cancelled})

        return custom_webhook


class QueueOutputChannel(TrackerStoreOutageRecorder, CollectingOutputChannel):
    """Output channel that puts messages onto an asyncio queue."""

    messages: Queue  # type: ignore[assignment]

    @classmethod
    def name(cls) -> str:
        """Name of QueueOutputChannel."""
        return "queue"

    def __init__(self, message_queue: Optional[Queue] = None) -> None:
        super().__init__()
        self.messages = Queue() if not message_queue else message_queue

    def latest_output(self) -> NoReturn:
        raise NotImplementedError("A queue doesn't allow to peek at messages.")

    async def _persist_message(self, message: Dict[str, Any]) -> None:
        await self.messages.put(message)

    @property
    def supports_streaming(self) -> bool:
        """QueueOutputChannel supports streaming chunks onto the SSE queue."""
        return True

    @property
    def wants_tracker_state(self) -> bool:
        """This channel never reads tracker_state."""
        return False

    async def send_response_chunk(
        self,
        recipient_id: str,
        chunk: str,
        **kwargs: Any,
    ) -> None:
        """Forward a streamed text chunk directly onto the SSE queue."""
        await super().send_response_chunk(recipient_id, chunk, **kwargs)
        await self.messages.put({"recipient_id": recipient_id, "text": chunk})

    async def send_text_message(
        self,
        recipient_id: str,
        text: str,
        **kwargs: Any,
    ) -> None:
        """Enqueue a text message, skipping duplicates of streamed content."""
        if self._is_duplicate_of_last_streamed_response(text):
            return
        await super().send_text_message(recipient_id, text, **kwargs)
