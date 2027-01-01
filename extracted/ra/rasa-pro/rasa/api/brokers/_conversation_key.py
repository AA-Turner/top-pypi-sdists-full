"""Conversation field selection for brokers that key events by conversation.

Kafka and SQL need to know whether an event identifies its conversation as
``sender_id`` or ``conversation_id``. That choice follows the loaded engine
and is not part of the published ``EventBroker`` port. A later broker version
can reuse this mixin without copying it onto the storage contract.

This module does not import a published version.
"""

from __future__ import annotations

from rasa.shared.engine_version import DEFAULT_ENGINE_VERSION, MANTLE_ENGINE_VERSION


class ConversationKeyMixin:
    """Select the event field that identifies a conversation.

    ``engine_version`` is set from the loaded model. Until then the default
    engine version selects ``sender_id``.
    """

    engine_version: str = DEFAULT_ENGINE_VERSION

    def conversation_key_name(self) -> str:
        """Return the event field that identifies the conversation."""
        if self.engine_version == MANTLE_ENGINE_VERSION:
            return "conversation_id"
        return "sender_id"
