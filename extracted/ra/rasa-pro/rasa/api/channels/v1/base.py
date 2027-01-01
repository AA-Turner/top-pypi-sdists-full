"""Mantle channel bases (``rasa.api.channels.v1``)."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, Dict, Iterable, Mapping, NoReturn, Optional

import structlog

from rasa.api.channels._response import ResponseDeliveryMixin
from rasa.api.channels.v1.transfer import TransferNotSupported
from rasa.api.channels.v1.types import (
    ChannelSettings,
    OnNewMessageType,
    OutputDeliveryResult,
)
from rasa.api.tracker._exceptions import MissingMandatoryEventPropertiesError
from rasa.cli import utils as cli_utils
from rasa.shared.constants import DOCS_URL_CONNECTORS
from rasa.shared.core.trackers import DialogueStateTracker, EventVerbosity
from rasa.shared.exceptions import RasaException

logger = structlog.get_logger(__name__)

if TYPE_CHECKING:
    from sanic import Blueprint
    from sanic.request import Request


class InputChannel:
    """Published Mantle contract for input channel backends.

    Customers subclass this base, or a builtin from the same module, and import
    it from ``rasa.api.channels.v1``. YAML names the class only; the import
    names the version.

    A backend implements ``connect`` and ``blueprint``. Sanic blueprints remain
    part of this surface.
    """

    def __init__(self) -> None:
        """Create an unconnected input channel."""

    @classmethod
    def name(cls) -> str:
        """Every input channel needs a name to identify it."""
        return cls.__name__

    def connect(self, settings: ChannelSettings) -> None:
        """Connect or configure the channel using Mantle settings."""

    def url_prefix(self) -> str:
        """Return the HTTP path prefix for this channel."""
        return self.name()

    def blueprint(self, on_new_message: OnNewMessageType) -> Optional[Blueprint]:
        """Define a Sanic blueprint for callback-based message handling."""
        return None

    @classmethod
    def raise_missing_credentials_exception(cls) -> NoReturn:
        raise RasaException(
            f"To use the {cls.name()} input channel, you need to "
            f"pass a credentials file using '--credentials'. "
            f"The argument should be a file path pointing to "
            f"a yml file containing the {cls.name()} authentication "
            f"information. Details in the docs: "
            f"{DOCS_URL_CONNECTORS}"
        )

    def get_output_channel(self) -> Optional[OutputChannel]:
        """Create an output channel from this input channel when possible."""
        return None

    def get_output_channel_for_conversation(
        self, conversation_id: str
    ) -> Optional[OutputChannel]:
        """Create an output channel for async updates to a conversation."""
        return self.get_output_channel()

    def get_metadata(self, request: Request) -> Optional[Dict[str, Any]]:
        """Extract additional information from the incoming request."""
        return None

    async def get_tracker_state(
        self,
        request: Request,
        sender_id: str,
        user_id: Optional[str] = None,
        verbosity: EventVerbosity = EventVerbosity.AFTER_RESTART,
    ) -> Optional[Dict[str, Any]]:
        """Return the serialised conversation state for ``sender_id``.

        Call it before handing a message to ``on_new_message``, and again after
        it returns if the channel needs the state the turn produced. With the
        default ``verbosity`` the result has the same shape as
        ``OutputChannel.tracker_state``; memory values are under ``slots``.

        Reading never stores anything. A conversation that does not exist yet
        returns its empty state.

        Args:
            request: The incoming request, used to find the loaded agent.
            sender_id: The ID of the conversation to read.
            user_id: The ID of the user, attached to the state if it has none.
            verbosity: How much of the tracker to serialise.

        Returns:
            The state dict, or ``None`` when no state can be read: the agent has
            no processor yet, or the stored conversation has events that lost
            their identity. ``on_new_message`` restarts such a conversation, so
            ``None`` matches the empty state its next turn starts from.

        Raises:
            RasaException: When no agent is loaded.
        """
        # Imported here because the runtime helpers import voice modules that
        # import this module.
        from rasa.api.channels._runtime import RuntimeAgent

        processor = RuntimeAgent(request.app).agent.processor
        if processor is None:
            logger.debug(
                "input_channel.get_tracker_state.no_processor", sender_id=sender_id
            )
            return None
        try:
            tracker = await processor.get_tracker_for_read(sender_id, user_id=user_id)
        except MissingMandatoryEventPropertiesError as error:
            logger.warning(
                "input_channel.get_tracker_state.unreadable_conversation",
                **error.log_fields,
            )
            return None
        return tracker.current_state(verbosity)


class OutputChannel(ResponseDeliveryMixin):
    """Published Mantle contract for output channel backends.

    Customers subclass this base, or ``CollectingOutputChannel``, and import it
    from ``rasa.api.channels.v1``. Response streaming lives in a private mixin
    so a later version can change delivery without copying that queue.
    """

    def __init__(self) -> None:
        """Create an output channel."""
        super().__init__()
        self.tracker_state: Optional[Dict[str, Any]] = None
        self._tracker: Optional[DialogueStateTracker] = None
        self._streaming_response_event_id: Optional[str] = None

    @classmethod
    def name(cls) -> str:
        """Every output channel needs a name to identify it."""
        return cls.__name__

    def attach_tracker_state(self, tracker: DialogueStateTracker) -> None:
        """Attach the tracker reference; compute state only if needed."""
        self._tracker = tracker
        if self.wants_tracker_state:
            self.tracker_state = tracker.current_state(EventVerbosity.AFTER_RESTART)

    @property
    def wants_tracker_state(self) -> bool:
        """Whether this channel needs the serialized tracker state."""
        return True

    @property
    def supports_streaming(self) -> bool:
        """Whether this channel can accept streamed chunks."""
        return False

    def send_text_message_awaits_playback(self) -> bool:
        """Whether ``send_text_message`` waits until playback has been sent."""
        return False

    @property
    def supports_response_writer(self) -> bool:
        """Whether LLM streaming should enqueue delivery for this channel."""
        return False

    async def send_response_chunk_start(
        self,
        recipient_id: str,
        **kwargs: Any,
    ) -> None:
        """Indicate the start of a streaming response.

        Args:
            recipient_id: The recipient ID.
            **kwargs: Delivery arguments. ``response_event_id`` names the
                ``BotUttered`` the stream becomes, when the caller knows it.
        """
        # Imported here because the voice events package imports this module.
        from rasa.core.voice.event_composition.events.constants import (
            RESPONSE_EVENT_ID_METADATA_KEY,
        )

        self._accumulated_streaming_text = ""
        self._streaming_response_event_id = kwargs.get(RESPONSE_EVENT_ID_METADATA_KEY)

    async def send_response_chunk(
        self,
        recipient_id: str,
        chunk: str,
        **kwargs: Any,
    ) -> None:
        """Send a chunk of a streaming response."""
        self._accumulated_streaming_text += chunk
        self._notify_streaming_response()

    async def send_response_chunk_end(
        self,
        recipient_id: str,
        **kwargs: Any,
    ) -> None:
        """Indicate the end of a streaming response."""

    def note_last_streamed_bot_message_was_filler(self, was_filler: bool) -> None:
        """Record whether the last streamed bot audio was a filler-style message."""

    async def send_response(
        self,
        recipient_id: str,
        message: Dict[str, Any],
    ) -> Optional[OutputDeliveryResult]:
        """Send a message to the client."""
        if message.get("quick_replies"):
            await self.send_quick_replies(
                recipient_id,
                message.pop("text"),
                message.pop("quick_replies"),
                **message,
            )
        elif message.get("buttons"):
            await self.send_text_with_buttons(
                recipient_id, message.pop("text"), message.pop("buttons"), **message
            )
        elif message.get("text"):
            await self.send_text_message(recipient_id, message.pop("text"), **message)

        if message.get("custom"):
            await self.send_custom_json(recipient_id, message.pop("custom"), **message)

        if message.get("image"):
            await self.send_image_url(recipient_id, message.pop("image"), **message)

        if message.get("attachment"):
            await self.send_attachment(
                recipient_id, message.pop("attachment"), **message
            )

        if message.get("elements"):
            await self.send_elements(recipient_id, message.pop("elements"), **message)

        return None

    def take_tts_delivery_result(
        self, recipient_id: str
    ) -> Optional[OutputDeliveryResult]:
        """Return a delivery signal for the message just delivered, if any."""
        return None

    async def send_text_message(
        self,
        recipient_id: str,
        text: str,
        **kwargs: Any,
    ) -> None:
        """Send a message through this channel."""
        raise NotImplementedError(
            "Output channel needs to implement a send message for simple texts."
        )

    async def send_image_url(
        self, recipient_id: str, image: str, **kwargs: Any
    ) -> None:
        """Send an image. Default posts the url as a string."""
        await self.send_text_message(recipient_id, f"Image: {image}")

    async def send_attachment(
        self, recipient_id: str, attachment: str, **kwargs: Any
    ) -> None:
        """Send an attachment. Default posts it as a string."""
        await self.send_text_message(recipient_id, f"Attachment: {attachment}")

    async def send_text_with_buttons(
        self,
        recipient_id: str,
        text: str,
        buttons: list[Dict[str, Any]],
        **kwargs: Any,
    ) -> None:
        """Send buttons to the output."""
        await self.send_text_message(recipient_id, text)
        for idx, button in enumerate(buttons):
            button_msg = cli_utils.button_to_string(button, idx)
            await self.send_text_message(recipient_id, button_msg)

    async def send_buttons(
        self,
        recipient_id: str,
        buttons: list[Dict[str, Any]],
        **kwargs: Any,
    ) -> None:
        """Send buttons without accompanying text."""
        if not buttons:
            return
        await self.send_text_with_buttons(recipient_id, "", buttons, **kwargs)

    async def send_text_with_buttons_concise(
        self,
        recipient_id: str,
        text: Optional[str],
        buttons: list[Dict[str, Any]],
        **kwargs: Any,
    ) -> None:
        """Send buttons in a concise spoken format."""
        spoken_text = (text or "").strip()
        if spoken_text and spoken_text[-1] not in {".", "!", "?", ":"}:
            spoken_text += "."
        if spoken_text:
            spoken_text += " "
        for idx, button in enumerate(buttons):
            spoken_text += button["title"]
            if idx != len(buttons) - 1:
                spoken_text += ", "
        await self.send_text_message(recipient_id, spoken_text)

    async def send_quick_replies(
        self,
        recipient_id: str,
        text: str,
        quick_replies: list[Dict[str, Any]],
        **kwargs: Any,
    ) -> None:
        """Send quick replies. Default sends them as buttons."""
        await self.send_text_with_buttons(recipient_id, text, quick_replies)

    async def send_elements(
        self, recipient_id: str, elements: Iterable[Dict[str, Any]], **kwargs: Any
    ) -> None:
        """Send elements to the output."""
        for element in elements:
            element_msg = "{title} : {subtitle}".format(
                title=element.get("title", ""), subtitle=element.get("subtitle", "")
            )
            await self.send_text_with_buttons(
                recipient_id, element_msg, element.get("buttons", [])
            )

    async def send_custom_json(
        self, recipient_id: str, json_message: Dict[str, Any], **kwargs: Any
    ) -> None:
        """Send a JSON dict to the output channel."""
        await self.send_text_message(recipient_id, json.dumps(json_message))

    async def hangup(self, recipient_id: str, **kwargs: Any) -> None:
        """Indicate that the conversation should be ended."""

    @property
    def supports_transfer(self) -> bool:
        """Whether this channel can request a call transfer."""
        return False

    def validate_transfer(
        self, target: str | None, context: Mapping[str, Any] | None
    ) -> None:
        """Validate a transfer before it is staged by a tool."""
        if not self.supports_transfer:
            raise TransferNotSupported("This output channel does not support transfer.")

    async def wait_for_transfer_playback(self) -> None:
        """Wait for response delivery before a transfer is sent."""
        await self.wait_for_response_deliveries()

    async def transfer(
        self,
        recipient_id: str,
        *,
        target: str | None = None,
        context: Mapping[str, Any] | None = None,
    ) -> None:
        """Request a transfer on this channel."""
        raise TransferNotSupported("This output channel does not support transfer.")

    async def notify_message_processing_started(self) -> None:
        """Notify that message processing started."""

    async def notify_message_processing_completed(self) -> None:
        """Notify that message processing completed."""

    async def notify_session_active(self, session_id: str) -> None:
        """Notify which conversation session the incoming message belongs to.

        Only engines that own session handling call this. The default does
        nothing.
        """
        del session_id

    async def record_turn_outcome(self, outcome: Any) -> None:
        """Record the engine's turn result. The default does nothing."""
        del outcome

    async def interrupt_response(self) -> None:
        """Interrupt any response currently being delivered by this channel."""

    async def resume_response(self) -> None:
        """Stop withholding responses because new user input is being processed."""

    @property
    def is_response_interrupted(self) -> bool:
        """Whether new responses are withheld until fresh user input arrives."""
        return False

    def _notify_streaming_response(self) -> None:
        """Notify plugins about streaming response progress."""
        if getattr(self, "_tracker", None):
            from rasa.plugin import plugin_manager

            plugin_manager().hook.after_response_chunk(
                tracker=self._tracker,
                accumulated_text=self._accumulated_streaming_text,
                response_event_id=getattr(self, "_streaming_response_event_id", None),
            )
