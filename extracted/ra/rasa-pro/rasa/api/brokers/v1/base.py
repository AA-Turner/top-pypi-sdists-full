"""Mantle ``EventBroker`` abstract base (``rasa.api.brokers.v1``)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Optional

import structlog

from rasa.api.brokers.v1.types import EventBrokerSettings

structlogger = structlog.get_logger()


class EventBroker(ABC):
    """Published Mantle contract for event broker backends.

    Customers subclass this base, or a builtin from the same module, and import
    it from ``rasa.api.brokers.v1``. YAML names the class only; the import names
    the version.

    A backend implements ``connect``, ``publish``, and may override ``is_ready``
    and ``close``. A backend that publishes engine spans for Studio overrides
    ``supports_telemetry`` and ``publish_span``; by default spans are dropped.
    A subclass that drops or redacts events overrides ``filters_events``.
    """

    _logged_telemetry_unsupported: bool = False

    def __init__(self) -> None:
        """Create an unconnected event broker."""

    @abstractmethod
    async def connect(self, settings: EventBrokerSettings) -> None:
        """Connect or configure the broker using Mantle settings."""

    @abstractmethod
    def publish(self, event: dict[str, Any]) -> None:
        """Publish a JSON-formatted Rasa event."""

    def publish_batch(self, events: list[dict[str, Any]]) -> None:
        """Publish the new events of one conversation, in order.

        A transport that pays a per-request cost overrides this to send them
        together. Publishing them one at a time is what the caller would do
        otherwise, so a broker that has no use for the batch inherits exactly
        the behaviour it had before.
        """
        for event in events:
            self.publish(event)

    def raise_if_engine_unsupported(self, engine_version: Optional[str]) -> None:
        """Refuse a model whose events this broker cannot carry.

        Brokers carry every engine by default. Engine-specific transports can
        override this hook to reject an incompatible model before it is loaded.
        """

    def supports_telemetry(self) -> bool:
        """Return whether this broker publishes telemetry (spans) for Studio.

        Brokers that return ``False`` ignore :meth:`publish_span`, and no span
        sink is attached for them.
        """
        return False

    def filters_events(self) -> bool:
        """Return whether this broker drops or redacts events before publishing.

        Spans do not pass through :meth:`publish` or :meth:`publish_batch`, so
        a broker that filters events there returns ``True``. A broker that
        supports telemetry then exports no spans unless it also overrides
        :meth:`publish_span` to apply the same filtering to them.
        """
        return False

    def publishes_pii(self) -> bool:
        """Return whether the events this broker publishes may carry PII.

        Span content (prompts, messages, tool arguments) is only published
        when this is ``True``, so spans never carry PII the events would not.
        A broker that strips PII from events returns ``False``.
        """
        return True

    def publish_span(self, message: dict[str, Any], conversation_id: str) -> None:
        """Publish one span, encoded as an OTLP/JSON trace request.

        Called from the span export thread, never from the event loop, so an
        implementation must not block on the network. Spans do not pass
        through :meth:`publish` or :meth:`publish_batch`: a subclass that
        filters or transforms events there returns ``True`` from
        :meth:`filters_events` and overrides this method to apply the same
        filtering to spans. The default implementation drops the span; a
        broker that supports telemetry overrides it together with
        :meth:`supports_telemetry`.

        Args:
            message: One span as an OTLP/JSON ``ExportTraceServiceRequest``.
            conversation_id: The conversation the span belongs to
                (``rasa.conversation.id``).
        """
        if self._logged_telemetry_unsupported:
            return
        self._logged_telemetry_unsupported = True
        structlogger.debug(
            "event_broker.telemetry.unsupported",
            broker=type(self).__name__,
            event_info="The event broker does not support telemetry; spans are "
            "not published.",
        )

    def captures_span_content(self) -> bool:
        """Return whether published spans carry content.

        Content (prompts, messages, tool arguments and results) is only
        published when this is ``True``. The default follows
        :meth:`publishes_pii`, so spans never carry PII the events would not;
        a broker with its own content setting combines both.
        """
        return self.publishes_pii()

    def telemetry_destination_exists(self) -> bool:
        """Return whether the destination spans are published to exists.

        Checked once before the span sink is attached; ``False`` skips
        attaching it. May block on the network: the sink runs it off the
        event loop.
        """
        return True

    def flush_telemetry(self, timeout_seconds: float) -> bool:
        """Wait up to *timeout_seconds* for published spans to be delivered.

        Returns:
            Whether everything published so far was delivered in time.
        """
        return True

    def is_ready(self) -> bool:
        """Return whether the broker is ready to publish."""
        return True

    async def close(self) -> None:
        """Close the connection to the event broker."""
