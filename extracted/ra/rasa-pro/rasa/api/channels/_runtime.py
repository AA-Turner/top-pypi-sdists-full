"""Private host helpers used while running channel integrations.

This module supports legacy ``conversation_blueprint`` implementations and
turn completion without adding either concern to a published API version.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional

from rasa.core.voice.call_config import VoiceCallConfig
from rasa.core.voice.interruptions import InterruptionConfig
from rasa.shared.exceptions import RasaException

if TYPE_CHECKING:
    from sanic import Sanic

    from rasa.core.agent import Agent
    from rasa.core.brokers.broker import EventBroker
    from rasa.core.channels.voice_stream.channel_controller.channel_controller import (
        ChannelController,
    )
    from rasa.core.config.available_endpoints import RecordingConfig
    from rasa.engine.storage.storage import ModelMetadata
    from rasa.shared.core.trackers import DialogueStateTracker


class RuntimeAgent:
    """Accesses the loaded agent through the Sanic app context."""

    def __init__(self, app: Sanic) -> None:
        self._app = app

    @property
    def agent(self) -> Agent:
        """Return the currently loaded agent."""
        agent = getattr(self._app.ctx, "agent", None)
        if agent is None:
            raise RasaException("Agent is not initialized.")
        return agent

    @property
    def model_metadata(self) -> Optional[ModelMetadata]:
        """Return model metadata from the currently loaded agent."""
        return self.agent.model_metadata

    @property
    def recording_config(self) -> Optional[RecordingConfig]:
        """Return call recording configuration for the loaded agent."""
        return self.agent.endpoints.recordings if self.agent.endpoints else None

    @property
    def event_broker(self) -> Optional[EventBroker]:
        """Return the event broker configured on the tracker store."""
        return self.agent.tracker_store.event_broker

    @property
    def voice_silence_timeout(self) -> Optional[float]:
        """Return the agent-wide voice silence timeout, in seconds."""
        processor = self.agent.processor
        if processor is None:
            return None
        return processor.voice_silence_timeout()

    @property
    def voice_interruptions(self) -> Optional[InterruptionConfig]:
        """Return ``voice.interruptions`` from the loaded agent, if any."""
        processor = self.agent.processor
        if processor is None:
            return None
        return processor.voice_interruptions()

    async def handle_conversation(
        self,
        input_queue: Any,
        output_channel: Any,
        channel_controller: Optional[ChannelController] = None,
        *,
        call_config: VoiceCallConfig,
    ) -> None:
        """Delegate queued conversation handling to the currently loaded agent."""
        await self.agent.handle_conversation(
            input_queue,
            output_channel,
            channel_controller,
            call_config=call_config,
        )

    async def handle_message(self, message: Any) -> None:
        """Delegate message handling to the currently loaded agent."""
        await self.agent.handle_message(message)

    def cancel_in_flight_turn(self, sender_id: str) -> bool:
        """Cancel the in-flight turn for *sender_id* when one is active.

        Returns:
            ``True`` if an active turn was signalled, ``False`` otherwise.
        """
        return self.agent.cancel_background_tasks(sender_id)


def caller_requested_streaming(output_channel: Any) -> bool:
    """Whether this turn should deliver tokens as they arrive."""
    chosen = getattr(output_channel, "streaming_chosen", None)
    if isinstance(chosen, bool):
        return chosen
    return bool(output_channel.supports_streaming)


async def complete_channel_turn(
    output_channel: Any, tracker: DialogueStateTracker
) -> None:
    """Attach ``tracker`` and notify that message processing completed."""
    output_channel.attach_tracker_state(tracker)
    await output_channel.notify_message_processing_completed()
