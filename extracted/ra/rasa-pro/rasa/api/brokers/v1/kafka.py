import asyncio
import json
import logging
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from functools import cached_property
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Set, Tuple, Union

import structlog

import rasa.shared.core.events
from rasa.api.brokers._conversation_key import ConversationKeyMixin
from rasa.api.brokers.config_values import as_bool, positive_number
from rasa.api.brokers.v1.base import EventBroker
from rasa.api.brokers.v1.types import EventBrokerSettings
from rasa.shared.core.events import ErrorHandled
from rasa.shared.utils.io import DEFAULT_ENCODING, raise_warning

if TYPE_CHECKING:
    from confluent_kafka import KafkaError, Message, Producer
    from confluent_kafka.admin import ClusterMetadata

logger = logging.getLogger(__name__)
structlogger = structlog.get_logger()

CONCURRENT_KAFKA_BROKER_TYPE = "concurrent_kafka"
DEFAULT_KAFKA_TOPIC = "rasa_core_events"
"""Default topic of a CALM Kafka broker, built from ``endpoints.yml``."""
MANTLE_DEFAULT_KAFKA_TOPIC = "rasa-events"
"""Default topic of a Mantle Kafka broker, built from ``integrations.yml``.

Studio uses the same default topic.
"""
DEFAULT_PUBLISH_RETRIES = 60
DEFAULT_CONCURRENT_PUBLISH_RETRIES = 3
DEFAULT_RETRY_DELAY_IN_SECONDS = 5
_DEFAULT_EXECUTOR_DRAIN_TIMEOUT_IN_SECONDS = 30
_POLL_INTERVAL_IN_SECONDS = 0.1
# Each flush() returns this often to see whether close() was abandoned.
_FLUSH_SLICE_IN_SECONDS = 0.1
_POLL_THREAD_JOIN_TIMEOUT_IN_SECONDS = 5.0
_ERROR_LOG_INTERVAL_IN_SECONDS = 60.0
# wait_for_pending_publishes() gives up when no event reached the producer for
# this long, so an outage cannot hold it forever.
_PUBLISH_STALL_TIMEOUT_IN_SECONDS = 10.0
_PENDING_PUBLISH_CHECK_INTERVAL_IN_SECONDS = 0.05

SPANS_TOPIC_SUFFIX = "_spans"
"""Suffix of the default telemetry topic: ``<topic>_spans``."""

SPANS_TOPIC_CHECK_TIMEOUT_SECONDS = 5
SPANS_TOPIC_RECHECK_DELAY_SECONDS = 1.0
"""Pause before asking Kafka about a missing spans topic a second time.

With ``auto.create.topics.enable`` the first metadata request creates the
topic but still reports it unknown while the creation is in flight.
"""
# Upper bound for draining the span-only producer when the broker closes, so
# best-effort spans never hold up shutdown on an unreachable Kafka. The event
# producer is drained without a bound.
SPAN_PRODUCER_CLOSE_FLUSH_TIMEOUT_SECONDS = 30
SPAN_PRODUCER_MAX_QUEUED = 1000
"""Most messages a producer may queue for a span to still be handed to it.

librdkafka buffers up to 100,000 messages or 1 GB for up to 5 minutes while
Kafka is unreachable, which would defeat the span sink's 512-span memory cap.
A span arriving at a producer that already queues this many messages (spans
and, on the event producer, events) is dropped instead.
"""
# Pause after a failed poll so an unreachable Kafka does not spin the thread.
_POLL_FAILURE_BACKOFF_SECONDS = 1.0


class KafkaEventBroker(ConversationKeyMixin, EventBroker):
    """Kafka event broker."""

    def __init__(self) -> None:
        """Create an unconnected Kafka event broker."""
        super().__init__()
        _warn_if_original_kafka_broker(self)
        self.producer: Optional[Producer] = None
        # Spans use the event producer. Until it exists (the Studio sink checks
        # the spans topic before any event is published) they get their own
        # producer, which the first event producer replaces.
        self._span_producer: Optional[Producer] = None
        self._span_producer_attempted = False
        # Span-only producers the event producer took over from, polled until
        # their queued spans are delivered.
        self._retiring_producers: List[Producer] = []
        self._span_drop_logged = False
        self._undelivered_span_count = 0
        self._poll_failure_logged = False
        self._filtered_spans_logged = False
        self._cancelled = False
        self._producer_lock = threading.Lock()
        self._poll_thread: Optional[threading.Thread] = None

    async def connect(self, settings: EventBrokerSettings) -> None:
        """Configure the Kafka producer from Mantle settings.

        Only Mantle builds a broker through ``connect``; CALM configures it in
        the constructor. Without a ``topic``, events go to
        ``MANTLE_DEFAULT_KAFKA_TOPIC``, not CALM's ``DEFAULT_KAFKA_TOPIC``.
        """
        params = dict(settings.params)
        if params.get("topic") is None:
            params["topic"] = MANTLE_DEFAULT_KAFKA_TOPIC
        url = params.pop("url", None)
        self._configure(url, **params)

    def publish(
        self,
        event: Dict[str, Any],
        retries: int = DEFAULT_PUBLISH_RETRIES,
        retry_delay_in_seconds: float = DEFAULT_RETRY_DELAY_IN_SECONDS,
    ) -> None:
        """Publishes events."""
        from confluent_kafka import KafkaError, KafkaException

        if retries == 1:
            retries = 2

        if self.producer is None:
            with self._producer_lock:
                if self.producer is None:
                    self.producer = self._create_producer()
                    try:
                        self._check_kafka_connection()
                        logger.debug("Connection to kafka successful.")
                    except KafkaException as exc:
                        logger.debug(f"Failed to connect to kafka: {exc}")
                        self.producer = None
                        return
            self._retire_span_producer()

        while retries:
            try:
                self._publish(event)
                return
            except KafkaException as exc:
                if exc.args[0].code() == KafkaError.MSG_SIZE_TOO_LARGE:
                    logger.warning(
                        "Message size is too large for the Kafka broker. "
                        "Please check the message.max.bytes configuration. "
                        "Sending error event."
                    )

                    original_event_type = event.get("event", "")
                    conversation_key_name = self.conversation_key_name()
                    conversation_key = event.get(conversation_key_name, "")
                    event = ErrorHandled(
                        error_code=KafkaError.MSG_SIZE_TOO_LARGE,
                        metadata={
                            "error_msg": f"Skipping message for event type "
                            f"'{original_event_type}' because "
                            f"of Kafka message size limit: {exc.args[0].str()}.",
                            "error_source": "KafkaEventBroker",
                        },
                    ).as_dict()
                    event.update({conversation_key_name: conversation_key})
                    self._retry_connection(retry_delay_in_seconds)
                elif exc.args[0].code() == KafkaError._QUEUE_FULL:
                    # Queue full: poll to allow delivery, then retry; do not call
                    # _retry_publish (that is for connection recovery and sleeps 5s).
                    logger.error(
                        f"Could not publish message to kafka url '{self.url}'. "
                        f"Failed with error: {exc}"
                    )
                    self.producer.poll(1)
                else:
                    logger.error(
                        f"Could not publish message to kafka url '{self.url}'. "
                        f"Failed with error: {exc}"
                    )
                    self._retry_connection(retry_delay_in_seconds)
                retries -= 1
            except BufferError as exc:
                logger.error(
                    f"Local producer queue is full when publishing message to "
                    f"kafka url '{self.url}': {exc}"
                )
                self.producer.poll(1)
                retries -= 1
            except Exception as exc:
                logger.error(
                    f"An unexpected error occurred when publishing message to "
                    f"kafka url '{self.url}': {exc}"
                )
                self._retry_connection(retry_delay_in_seconds)
                retries -= 1

        logger.error("Failed to publish Kafka event.")

    def get_aws_iam_token(
        self, oauth_config: Any
    ) -> Tuple[Optional[str], Optional[float]]:
        """Callback function to fetch AWS IAM token for MSK authentication.

        The callback function requires this specific signature to work correctly.

        Args:
            oauth_config: OAuth configuration.

        Returns:
            A tuple of auth token and expiry time in seconds.
        """
        if self.iam_credentials_provider is None:
            return None, None

        temp_credentials = self.iam_credentials_provider.get_temporary_credentials()
        return temp_credentials.auth_token, temp_credentials.expiration

    async def close(self) -> None:
        """Stop polling and flush the producers.

        The event producer is flushed until every queued message is delivered,
        as the conversation events must not be dropped. Span-only producers
        (current and retiring) are flushed for at most
        :data:`SPAN_PRODUCER_CLOSE_FLUSH_TIMEOUT_SECONDS` in total.
        A flush that raises is logged and its queued messages are reported as
        undelivered; ``close()`` itself does not raise for it.
        """
        self._cancelled = True
        # Use a timeout so close() doesn't block forever when the poll thread is
        # stuck in producer.poll() (e.g. no broker available).
        if self._poll_thread is not None and self._poll_thread.ident is not None:
            self._poll_thread.join(timeout=5.0)
            if self._poll_thread.is_alive():
                structlogger.warning(
                    "rasa.api.brokers.kafka.KafkaEventBroker.close",
                    event_info="Kafka event broker poll thread did not stop within 5s; "
                    "proceeding with close (thread may still be running).",
                )
        if self.producer is not None:
            undelivered_events = self._flush_single_producer(self.producer, None)
            self._warn_undelivered_on_close(
                f"{undelivered_events} Kafka message(s) were not delivered when "
                "closing the broker.",
                undelivered_events,
            )
        span_producers = self._span_only_producers()
        if span_producers:
            undelivered_spans = self._flush_producers(
                span_producers, SPAN_PRODUCER_CLOSE_FLUSH_TIMEOUT_SECONDS
            )
            self._warn_undelivered_on_close(
                f"{undelivered_spans} span message(s) were not delivered within "
                f"{SPAN_PRODUCER_CLOSE_FLUSH_TIMEOUT_SECONDS}s of closing the broker.",
                undelivered_spans,
            )

    def supports_telemetry(self) -> bool:
        """Return whether spans are published to :attr:`spans_topic`.

        ``export_spans: false`` turns it off. A subclass that drops or redacts
        events returns ``True`` from :meth:`filters_events`; it publishes no
        spans (logged once) until it also overrides :meth:`publish_span` to
        apply the same filtering to them, so no span bypasses its filter.
        """
        if not self.export_spans:
            return False
        if not self.filters_events() or self._overrides_publish_span():
            return True
        if not self._filtered_spans_logged:
            self._filtered_spans_logged = True
            structlogger.info(
                "kafka.spans.filtering_without_publish_span",
                broker=type(self).__name__,
                event_info=(
                    "This Kafka broker filters events but does not override "
                    "publish_span, so engine spans are not published to "
                    "Studio. Override publish_span (applying the same "
                    "filtering as the events) to export spans."
                ),
            )
        return False

    def publishes_pii(self) -> bool:
        """Return the broker's ``stream_pii`` setting."""
        return bool(self.stream_pii)

    def captures_span_content(self) -> bool:
        """Return whether published spans carry content.

        ``capture_content`` and ``stream_pii`` must both be on: spans never
        carry PII the events would not.
        """
        return self.capture_content and self.publishes_pii()

    def telemetry_destination_exists(self) -> bool:
        """Return whether :attr:`spans_topic` exists, asking Kafka at most twice.

        Blocks for up to twice :data:`SPANS_TOPIC_CHECK_TIMEOUT_SECONDS` plus
        :data:`SPANS_TOPIC_RECHECK_DELAY_SECONDS`; the sink runs it off the
        event loop. Uses the span producer (the event producer, or a
        span-only one created here when no event has been published yet; see
        :meth:`publish_span`) and polls it first so an OAuth / IAM callback
        can complete before the metadata request. A metadata request for the
        topic also creates it when the Kafka cluster auto-creates topics, but
        reports it unknown while the creation is in flight, so a topic
        reported missing is asked about once more after
        :data:`SPANS_TOPIC_RECHECK_DELAY_SECONDS` and the second answer
        counts. When Kafka cannot be reached, the topic is assumed to exist
        so a broker that comes up later still receives spans.
        """
        with self._producer_lock:
            producer = self._span_producer_or_none()
        if producer is None:
            return True
        if self._spans_topic_exists(producer):
            return True
        time.sleep(SPANS_TOPIC_RECHECK_DELAY_SECONDS)
        return self._spans_topic_exists(producer)

    def publish_span(self, message: Dict[str, Any], conversation_id: str) -> None:
        """Publish one span to :attr:`spans_topic` without blocking.

        Uses the event producer, the ``RASA_ENVIRONMENT`` header of the events
        and, with ``partition_by_sender``, the conversation id as partition
        key. Runs on the span export thread, so it never waits for Kafka (it
        only waits for the producer lock, which the event path holds for up
        to its 5 second connection check when it creates or reconnects its
        producer): without an event producer it creates its own once
        (replaced by the event producer on the first event publish), and a
        span that cannot be handed to the producer (Kafka unreachable, local
        queue full, message too large) is dropped, as is a span arriving
        while the producer queues :data:`SPAN_PRODUCER_MAX_QUEUED` or more
        messages. A span Kafka later fails to deliver is counted as dropped
        too. The first drop is logged as a
        warning, later ones at debug level; delivered spans are not logged.

        Args:
            message: One span as an OTLP/JSON ``ExportTraceServiceRequest``.
            conversation_id: The conversation the span belongs to.
        """
        from confluent_kafka import KafkaException

        producer = self._queue_span(message, conversation_id)
        if producer is None:
            return
        # The span is queued; a failing poll (Kafka blip, error callback) is
        # not a drop, the queue is delivered on reconnect.
        try:
            producer.poll(0)
        except KafkaException as exc:
            structlogger.debug(
                "kafka.publish_span.poll_failed", topic=self.spans_topic, error=str(exc)
            )

    def flush_telemetry(self, timeout_seconds: float) -> bool:
        """Wait up to *timeout_seconds* in total for span-only producers to drain.

        Flushes the span-only producer and the retiring ones, each within the
        time left after the previous one. The event producer is not flushed,
        so a span flush never waits on the conversation events: spans queued
        in it are delivered with the events by the poll loop, and
        :meth:`close` drains it without a bound.

        Returns:
            Whether every message the span-only producers queued was
            delivered in time; ``True`` when there are none.
        """
        return self._flush_producers(self._span_only_producers(), timeout_seconds) == 0

    @cached_property
    def rasa_environment(self) -> Optional[str]:
        """Get value of the `RASA_ENVIRONMENT` environment variable."""
        return os.environ.get("RASA_ENVIRONMENT", "RASA_ENVIRONMENT_NOT_SET")

    def _configure(
        self,
        url: Union[str, List[str], None],
        topic: str = DEFAULT_KAFKA_TOPIC,
        client_id: Optional[str] = None,
        partition_by_sender: bool = False,
        sasl_username: Optional[str] = None,
        sasl_password: Optional[str] = None,
        sasl_mechanism: Optional[str] = "PLAIN",
        ssl_cafile: Optional[str] = None,
        ssl_certfile: Optional[str] = None,
        ssl_keyfile: Optional[str] = None,
        ssl_check_hostname: bool = False,
        security_protocol: str = "SASL_PLAINTEXT",
        spans_topic: Optional[str] = None,
        export_spans: bool = True,
        capture_content: bool = True,
        **kwargs: Any,
    ) -> None:
        """Apply Kafka configuration and start the poll thread.

        Args:
            url: Bootstrap server(s), ``url[:port]`` or a list of them.
            topic: Topic events are published to.
            client_id: Client name sent with every request.
            partition_by_sender: Whether messages are keyed by conversation
                (``sender_id``, or Mantle ``conversation_id``).
            sasl_username: Username for SASL authentication.
            sasl_password: Password for SASL authentication.
            sasl_mechanism: SASL mechanism (default ``PLAIN``).
            ssl_cafile: CA file for certificate verification.
            ssl_certfile: Client certificate file (PEM).
            ssl_keyfile: Client private key file.
            ssl_check_hostname: Whether the SSL handshake verifies the
                broker's hostname.
            security_protocol: PLAINTEXT, SSL, SASL_PLAINTEXT or SASL_SSL.
            spans_topic: Topic that telemetry spans for Studio are published
                to, one OTLP/JSON message per span. Defaults to
                ``<topic>_spans``.
            export_spans: Whether engine spans are published to
                ``spans_topic`` at all (Mantle projects). ``False`` turns the
                Studio span export off for this broker.
            capture_content: Whether published spans carry content (prompts,
                responses, tool definitions, arguments and results).
                ``stream_pii: false`` turns content off regardless, so spans
                never carry PII the events would not.
            **kwargs: Additional broker options such as ``queue_size``,
                ``stream_pii``, ``anonymization_topics``, and keepalive settings.
        """
        from rasa.core.constants import KAFKA_SERVICE_NAME
        from rasa.core.iam_credentials_providers.credentials_provider_protocol import (
            IAMCredentialsProviderInput,
            SupportedServiceType,
            create_iam_credentials_provider,
        )

        self.producer = None
        self.url = url
        self.topic = topic
        self.spans_topic = spans_topic or f"{topic}{SPANS_TOPIC_SUFFIX}"
        self.export_spans = export_spans
        self.capture_content = capture_content
        self.client_id = client_id
        self.partition_by_sender = partition_by_sender
        self.security_protocol = security_protocol.upper()
        self.sasl_username = sasl_username
        self.sasl_password = sasl_password
        self.sasl_mechanism = sasl_mechanism.upper() if sasl_mechanism else "PLAIN"
        self.ssl_cafile = ssl_cafile
        self.ssl_certfile = ssl_certfile
        self.ssl_keyfile = ssl_keyfile
        self.queue_size = kwargs.get("queue_size")
        self.ssl_check_hostname = "https" if ssl_check_hostname else None
        self.iam_credentials_provider = create_iam_credentials_provider(
            IAMCredentialsProviderInput(
                service_type=SupportedServiceType.EVENT_BROKER,
                service_name=KAFKA_SERVICE_NAME,
            )
        )

        # PII management attributes
        # Strict, so a `${VAR}` placeholder that expands to "false" holds PII
        # back rather than reading as true.
        self.stream_pii = as_bool(kwargs.get("stream_pii", True), "stream_pii")
        self.anonymization_topics = kwargs.get("anonymization_topics", [])

        # Async producer implementation followed from confluent-kafka asyncio example:
        # https://github.com/confluentinc/confluent-kafka-python/blob/master/examples/asyncio_example.py#L88  # noqa: E501
        # The event loop is resolved per publish call instead of here, so the broker can
        # also be constructed outside a running loop.
        self._cancelled = False
        # Guards lazy producer init and reconnect so concurrent publish paths don't
        # create or replace the producer twice.
        self._producer_lock = threading.Lock()
        # running as daemon prevents the process from hanging
        # (in tests or server crashes/restarts)
        if self._poll_thread is None or not self._poll_thread.is_alive():
            self._poll_thread = threading.Thread(target=self._poll_loop, daemon=True)
            self._poll_thread.start()

        # Keepalive settings to prevent idle connections from being closed by brokers
        self.socket_keepalive_enable = kwargs.get("socket_keepalive_enable", False)
        self.reconnect_backoff_ms = kwargs.get("reconnect_backoff_ms", 1000)
        self.reconnect_backoff_max_ms = kwargs.get("reconnect_backoff_max_ms", 10000)
        self.topic_metadata_refresh_interval_ms = kwargs.get(
            "topic_metadata_refresh_interval_ms", 300000
        )

    def _spans_topic_exists(self, producer: "Producer") -> bool:
        """Ask Kafka once whether :attr:`spans_topic` exists.

        ``True`` when Kafka cannot be reached (see
        :meth:`telemetry_destination_exists`).
        """
        from confluent_kafka import KafkaError, KafkaException

        try:
            metadata = _probe_topic(
                producer, self.spans_topic, SPANS_TOPIC_CHECK_TIMEOUT_SECONDS
            )
        except KafkaException as exc:
            structlogger.debug(
                "kafka.spans_topic.check_failed",
                topic=self.spans_topic,
                error=str(exc),
            )
            return True
        topic_metadata = metadata.topics.get(self.spans_topic)
        if topic_metadata is None or topic_metadata.error is None:
            return topic_metadata is not None
        return topic_metadata.error.code() != KafkaError.UNKNOWN_TOPIC_OR_PART

    def _overrides_publish_span(self) -> bool:
        """Whether this broker type replaces the stock :meth:`publish_span`."""
        return type(self).publish_span is not KafkaEventBroker.publish_span

    def _flush_producers(
        self, producers: List["Producer"], timeout_seconds: float
    ) -> int:
        """Flush *producers* within *timeout_seconds* in total.

        Each producer gets the time left after the previous one, so two
        producers never wait longer than one. A producer whose flush raises
        is logged at debug level and its queued messages are counted as
        undelivered; the next producer is still flushed.

        Returns:
            The number of messages still undelivered across all producers.
        """
        deadline = time.monotonic() + timeout_seconds
        remaining = timeout_seconds
        undelivered = 0
        for producer in producers:
            undelivered += self._flush_single_producer(producer, remaining)
            remaining = max(0.0, deadline - time.monotonic())
        return undelivered

    @staticmethod
    def _warn_undelivered_on_close(event_info: str, undelivered: int) -> None:
        if undelivered:
            structlogger.warning(
                "rasa.api.brokers.kafka.KafkaEventBroker.close",
                event_info=event_info,
            )

    @staticmethod
    def _flush_single_producer(
        producer: "Producer", timeout_seconds: Optional[float]
    ) -> int:
        """Flush *producer* and return its undelivered count, never raising.

        ``None`` waits until every queued message is delivered.
        """
        from confluent_kafka import KafkaException

        try:
            if timeout_seconds is None:
                return producer.flush()
            return producer.flush(timeout_seconds)
        except KafkaException as exc:
            structlogger.debug("kafka.flush.failed", error=str(exc))
            return len(producer)

    def _live_producers(self) -> List["Producer"]:
        """Return the producers currently created (events, then spans)."""
        if self.producer is None:
            return self._span_only_producers()
        return [self.producer, *self._span_only_producers()]

    def _span_only_producers(self) -> List["Producer"]:
        """Return the span-only producer, if any, then the retiring ones."""
        current = [self._span_producer] if self._span_producer is not None else []
        return [*current, *self._retiring_producers]

    def _drop_drained_retiring_producers(self) -> None:
        """Forget retiring producers that have no queued messages left."""
        if not self._retiring_producers:
            return
        with self._producer_lock:
            self._retiring_producers = [
                producer for producer in self._retiring_producers if len(producer)
            ]

    def _queue_span(
        self, message: Dict[str, Any], conversation_id: str
    ) -> Optional["Producer"]:
        """Hand one span to the span producer without blocking.

        The span is serialized before the producer lock is taken, so a large
        span never holds up the event path waiting for the lock. Choosing the
        producer and producing into it happen under the lock, so the event
        path cannot retire the producer in between and leave the span in a
        producer nobody polls or flushes.

        Returns:
            The producer the span was queued in, or ``None`` when it was
            dropped (logged).
        """
        from confluent_kafka import KafkaError, KafkaException

        try:
            serialized_span = json.dumps(message).encode(DEFAULT_ENCODING)
        except (TypeError, ValueError) as exc:
            self._log_dropped_span(f"{type(exc).__name__}: {exc}")
            return None
        with self._producer_lock:
            producer = self._span_producer_or_none()
            if producer is None:
                self._log_dropped_span("no Kafka producer is available")
                return None
            if len(producer) >= SPAN_PRODUCER_MAX_QUEUED:
                self._log_dropped_span(
                    f"the producer already queues {SPAN_PRODUCER_MAX_QUEUED} or "
                    "more messages"
                )
                return None
            try:
                self._produce_span(producer, serialized_span, conversation_id)
            except KafkaException as exc:
                if exc.args[0].code() == KafkaError.MSG_SIZE_TOO_LARGE:
                    self._log_dropped_span("the span exceeds the Kafka message size")
                else:
                    self._log_dropped_span(str(exc))
                return None
            except Exception as exc:
                self._log_dropped_span(f"{type(exc).__name__}: {exc}")
                return None
        return producer

    def _span_producer_or_none(self) -> Optional["Producer"]:
        """Return a producer for spans, creating a span-only one at most once.

        The event producer is preferred. The span path never assigns it: the
        event path owns its lifecycle and connection checks. Callers hold
        :attr:`_producer_lock`, so a concurrent :meth:`_retire_span_producer`
        cannot reset the creation flag between its check and its assignment.
        """
        from rasa.core.exceptions import KafkaProducerInitializationError

        if self.producer is not None:
            return self.producer
        if self._span_producer is None and not self._span_producer_attempted:
            self._span_producer_attempted = True
            try:
                self._span_producer = self._create_producer()
            except KafkaProducerInitializationError as exc:
                self._log_dropped_span(str(exc))
        return self._span_producer

    def _retire_span_producer(self) -> None:
        """Hand spans over to the event producer and retire the span-only one.

        Runs on the event publish path, so it never waits for Kafka: the
        span-only producer joins the retiring producers, which the poll loop
        keeps polling until their queued spans are delivered (or reported
        undelivered) and :meth:`close` flushes like the span-only producer.
        Should the event producer be lost later, the next span creates a
        span-only producer again, also when creating the previous one failed.
        """
        with self._producer_lock:
            span_producer = self._span_producer
            self._span_producer = None
            self._span_producer_attempted = False
            if span_producer is not None:
                self._retiring_producers.append(span_producer)

    def _log_dropped_span(
        self, reason: str, undelivered_span_count: Optional[int] = None
    ) -> None:
        """Log a dropped span: the first one per broker as a warning."""
        log = structlogger.debug if self._span_drop_logged else structlogger.warning
        self._span_drop_logged = True
        log(
            "kafka.publish_span.dropped",
            event_info="A span was not published to Kafka; spans are best effort.",
            topic=self.spans_topic,
            reason=reason,
            undelivered_span_count=undelivered_span_count,
        )

    def _produce_span(
        self, producer: "Producer", serialized_span: bytes, conversation_id: str
    ) -> None:
        partition_key = (
            bytes(conversation_id, encoding=DEFAULT_ENCODING)
            if self.partition_by_sender
            else None
        )
        structlogger.debug(
            "kafka.publish.span",
            topic=self.spans_topic,
            partition_key=partition_key,
            message_bytes=len(serialized_span),
        )
        producer.produce(
            self.spans_topic,
            value=serialized_span,
            key=partition_key,
            headers=self._headers(),
            on_delivery=self._span_delivery_report,
        )

    def _span_delivery_report(
        self, err: Optional["KafkaError"], msg: "Message"
    ) -> None:
        """Count and log a span Kafka failed to deliver; successes are silent.

        Runs on the thread polling the producer. The first failure per broker
        is logged as a warning, later ones at debug level.
        """
        if err is None:
            return
        self._undelivered_span_count += 1
        self._log_dropped_span(
            f"delivery failed: {err}",
            undelivered_span_count=self._undelivered_span_count,
        )

    def _headers(self) -> List[Tuple[str, bytes]]:
        """Return the message headers shared by events and spans."""
        if not self.rasa_environment:
            return []
        return [
            (
                "RASA_ENVIRONMENT",
                bytes(self.rasa_environment, encoding=DEFAULT_ENCODING),
            )
        ]

    def _retry_connection(self, retry_delay_in_seconds: float) -> None:
        """Retries publishing if the producer is not connected.

        Args:
            retry_delay_in_seconds: Seconds to wait before retrying after a
                failed reconnect attempt.
        """
        from confluent_kafka import KafkaException

        try:
            self._check_kafka_connection()
        except KafkaException:
            logger.debug("Connection to kafka lost, reconnecting...")
            with self._producer_lock:
                try:
                    self._check_kafka_connection()
                    return  # another thread already reconnected
                except KafkaException:
                    pass
                self.producer = self._create_producer()
                try:
                    self._check_kafka_connection()
                    logger.debug("Reconnection to kafka successful")
                    return
                except KafkaException:
                    self.producer = None
            time.sleep(retry_delay_in_seconds)

    def _check_kafka_connection(self) -> None:
        """Verifies connection with Kafka.

        Raises:
            KafkaException: if Kafka is disconnected.
        """
        if self.producer is not None:
            structlogger.debug(
                "rasa.api.brokers.kafka.KafkaEventBroker.check_kafka_connection",
            )
            _probe_topic(self.producer, self.topic, 5)

    def _get_kafka_config(self) -> Dict[str, Any]:
        config = {
            "client.id": self.client_id,
            "bootstrap.servers": self.url,
            "error_cb": kafka_error_callback,
        }

        if self.socket_keepalive_enable:
            config.update(
                {
                    "socket.keepalive.enable": self.socket_keepalive_enable,
                    "reconnect.backoff.ms": self.reconnect_backoff_ms,
                    "reconnect.backoff.max.ms": self.reconnect_backoff_max_ms,
                    "topic.metadata.refresh.interval.ms": self.topic_metadata_refresh_interval_ms,  # noqa: E501
                }
            )

        if self.queue_size:
            config["queue.buffering.max.messages"] = self.queue_size

        if self.security_protocol == "PLAINTEXT":
            authentication_params: Dict[str, Any] = {
                "security.protocol": self.security_protocol,
            }
        elif self.security_protocol == "SASL_PLAINTEXT":
            authentication_params = {
                "sasl.username": self.sasl_username,
                "sasl.password": self.sasl_password,
                "sasl.mechanism": self.sasl_mechanism,
                "security.protocol": self.security_protocol,
            }
        elif self.security_protocol == "SSL":
            authentication_params = {
                "ssl.ca.location": self.ssl_cafile,
                "ssl.certificate.location": self.ssl_certfile,
                "ssl.key.location": self.ssl_keyfile,
                "security.protocol": self.security_protocol,
            }
        elif self.security_protocol == "SASL_SSL":
            authentication_params = {
                "ssl.ca.location": self.ssl_cafile,
                "ssl.endpoint.identification.algorithm": self.ssl_check_hostname,
                "security.protocol": self.security_protocol,
                "sasl.mechanism": self.sasl_mechanism,
            }

            if self.iam_credentials_provider is not None:
                authentication_params.update(
                    {
                        "oauth_cb": self.get_aws_iam_token,
                    }
                )
            else:
                authentication_params.update(
                    {
                        "sasl.username": self.sasl_username,
                        "sasl.password": self.sasl_password,
                        "ssl.certificate.location": self.ssl_certfile,
                        "ssl.key.location": self.ssl_keyfile,
                    }
                )
        else:
            raise ValueError(
                f"Cannot initialise `KafkaEventBroker`: "
                f"Invalid `security_protocol` ('{self.security_protocol}')."
            )

        return {**config, **authentication_params}

    def _create_producer(self) -> "Producer":
        import confluent_kafka

        from rasa.core.exceptions import KafkaProducerInitializationError

        try:
            return confluent_kafka.Producer(self._get_kafka_config())
        except confluent_kafka.KafkaException as e:
            raise KafkaProducerInitializationError(
                f"Cannot initialise `KafkaEventBroker`: {e}"
            )

    def _publish(self, event: Dict[str, Any]) -> None:
        if self.partition_by_sender:
            partition_key = self._partition_key_for_event(event)
        else:
            partition_key = None

        headers = self._headers()

        reduced_event = rasa.shared.core.events.remove_parse_data(event)
        structlogger.debug(
            "kafka.publish.event",
            event_info="Logging a reduced version of the Kafka event",
            topic=self.topic,
            rasa_event=reduced_event,
            partition_key=partition_key,
            headers=headers,
        )

        serialized_event = json.dumps(event).encode(DEFAULT_ENCODING)

        if self.producer is None:
            from confluent_kafka import KafkaError, KafkaException

            raise KafkaException(KafkaError(KafkaError._ALL_BROKERS_DOWN))

        self.producer.produce(
            self.topic,
            value=serialized_event,
            key=partition_key,
            headers=headers,
            on_delivery=delivery_report,
        )

    def _partition_key_for_event(self, event: Dict[str, Any]) -> Optional[bytes]:
        """Return the Kafka partition key for a classic or Mantle event body."""
        conversation_key = event.get(self.conversation_key_name())
        if not isinstance(conversation_key, str):
            return None
        return bytes(conversation_key, encoding=DEFAULT_ENCODING)

    def _poll_loop(self) -> None:
        """Polls the producers for delivery reports and errors.

        Required to trigger the on_delivery callback passed to produce method.
        Services the span-only producer as well (with ``stream_pii: false``
        no events are published, so spans are its only traffic), and retiring
        span-only producers until their queues are empty. A poll that
        raises (the error callback raises for an unreachable or rejecting
        Kafka; the span producer is created without a connection check) is
        logged instead of ending the thread, which the event producer
        depends on for its delivery reports. After a round in which any
        producer raised, the loop pauses once, unless the broker is closing.
        """
        while not self._cancelled:
            producers = self._live_producers()
            if not producers:
                # producer not ready yet, wait and retry
                time.sleep(0.1)
                continue
            poll_failed = self._poll_producers(producers)
            self._drop_drained_retiring_producers()
            if poll_failed and not self._cancelled:
                time.sleep(_POLL_FAILURE_BACKOFF_SECONDS)

    def _poll_producers(self, producers: List["Producer"]) -> bool:
        """Poll each of *producers* once; return whether any poll raised."""
        from confluent_kafka import KafkaException

        poll_failed = False
        for producer in producers:
            try:
                producer.poll(0.1)
            except KafkaException as exc:
                self._log_poll_failure(exc)
                poll_failed = True
        return poll_failed

    def _log_poll_failure(self, error: Exception) -> None:
        """Log a failed poll: the first one per broker as a warning."""
        log = structlogger.debug if self._poll_failure_logged else structlogger.warning
        self._poll_failure_logged = True
        log(
            "kafka.poll.failed",
            event_info="Polling the Kafka producer failed; retrying.",
            error=str(error),
        )


class ConcurrentKafkaEventBroker(KafkaEventBroker):
    """A non-blocking Kafka event broker that offloads publishing to a thread pool.

    Intended to be subclassed for customer-specific filtering: override ``publish()``,
    apply any drop/transform logic synchronously, then call ``super().publish(...)`` so
    the parent handles executor offload and concurrency. Such a subclass also
    returns ``True`` from ``filters_events()`` and overrides ``publish_span()``
    with the same filtering; without that override it exports no spans.

    Accepts all configuration options of ``KafkaEventBroker`` plus:
        executor_max_workers: Background publish threads (default: 1). Values greater
            than 1 are supported; the confluent_kafka ``Producer`` is thread-safe for
            ``produce()``, but concurrent retries can reorder events for the same
            sender relative to their timestamps.
        close_timeout_in_seconds: Optional bound on ``close()``, a number greater
            than zero (default: unset). Half goes to draining running publishes,
            the rest to flushing the producer. Unset, the drain waits up to 30 s
            and the flush is unbounded.

    ``close()`` runs off the event loop and can be cancelled, and
    ``undelivered_message_count`` reports how many accepted events Kafka did not
    confirm as delivered by the time ``close()`` ended.

    Note: ``publish()`` defaults to ``retries=3`` (not the parent's 60) so that a
    background thread does not sleep for up to 5 minutes on repeated failures.
    Use type ``concurrent_kafka`` in ``integrations.yml`` to select this broker.
    """

    def __init__(self) -> None:
        """Create an unconnected concurrent Kafka event broker."""
        super().__init__()
        self._executor: Optional[ThreadPoolExecutor] = None
        self._executor_shutdown = False
        self._executor_max_workers = 1
        self._close_timeout_in_seconds: Optional[float] = None
        # Guards the delivery counters below; publish() and Kafka's delivery
        # callbacks update them from different threads.
        self._delivery_count_lock = threading.Lock()
        self._accepted_count = 0
        self._delivered_count = 0
        self._failed_delivery_count = 0
        # Deliveries confirmed when the last close() ended; None before that.
        self._delivered_count_at_close: Optional[int] = None
        # Publishes handed to the executor that have not finished yet, and when
        # the last one reached the producer (or the backlog started).
        self._pending_publish_count = 0
        self._last_publish_progress_at = time.monotonic()
        self._delivery_failures = _ThrottledErrorLog(
            "rasa.api.brokers.kafka.ConcurrentKafkaEventBroker.delivery_failed",
            "error",
        )

    async def connect(self, settings: EventBrokerSettings) -> None:
        """Configure the Kafka producer and start the publish executor.

        Raises:
            RasaException: If ``close_timeout_in_seconds`` is set but is not a
                finite number greater than zero.
        """
        params = dict(settings.params)
        self._executor_max_workers = int(params.pop("executor_max_workers", 1))
        self._set_close_timeout(params.pop("close_timeout_in_seconds", None))
        await super().connect(EventBrokerSettings(params=params))
        self._start_executor()

    def publish(
        self,
        event: Dict[str, Any],
        retries: int = DEFAULT_CONCURRENT_PUBLISH_RETRIES,
        retry_delay_in_seconds: float = DEFAULT_RETRY_DELAY_IN_SECONDS,
    ) -> None:
        """Fire-and-forget publish that offloads to a thread pool.

        Every call counts as an accepted event for ``undelivered_message_count``,
        including one dropped here because the executor is not running.
        """
        with self._delivery_count_lock:
            self._accepted_count += 1
        if self._executor is None:
            logger.debug("Kafka publish executor is not started; dropping event.")
            return
        self._add_pending_publish()
        try:
            loop = asyncio.get_running_loop()
            # run_in_executor returns an asyncio.Future wrapping the thread work.
            # We intentionally drop it: the Future is not awaited because this is a
            # fire-and-forget call. The executor still tracks and runs the submitted
            # thread, and close() drains it via executor.shutdown(wait=True).
            loop.run_in_executor(
                self._executor,
                self._safe_publish,
                event,
                retries,
                retry_delay_in_seconds,
            )
        except RuntimeError:
            # No running loop, or loop/executor is shutting down.
            try:
                self._executor.submit(
                    self._safe_publish,
                    event,
                    retries,
                    retry_delay_in_seconds,
                )
            except RuntimeError:
                self._finish_pending_publish()
                logger.debug("Kafka publish executor is shut down; dropping event.")

    async def wait_for_pending_publishes(self, max_pending: int = 0) -> bool:
        """Wait until at most ``max_pending`` accepted publishes are still queued.

        ``publish()`` only queues the event for a background thread. A caller
        that publishes faster than the thread works, such as ``rasa export``,
        calls this to apply backpressure while publishing, and with
        ``max_pending=0`` before ``close()``, so that ``close()`` does not start
        while the broker is still making progress on events it accepted.

        The wait is bounded by progress, not by a total: it continues while
        events keep reaching the producer, and returns once none has for
        10 seconds, for example because Kafka was unreachable from the start
        or the producer's queue is full. In that state later calls return at
        once, and ``close()`` then counts what was left behind.

        The event loop is not blocked while waiting.

        Returns:
            ``True`` when the wait ended because publishing stalled with more
            than ``max_pending`` publishes left, ``False`` when the backlog is
            at most ``max_pending``.
        """
        while True:
            stalled = self._publish_backlog_stalled(max_pending)
            if stalled is not None:
                return stalled
            await asyncio.sleep(_PENDING_PUBLISH_CHECK_INTERVAL_IN_SECONDS)

    @property
    def undelivered_message_count(self) -> int:
        """Return how many accepted events Kafka has not confirmed as delivered.

        An event is accepted when ``publish()`` is called with it, and delivered
        when Kafka acknowledges it to the delivery callback. Read the count after
        ``close()``: it is fixed when ``close()`` returns or is cancelled, and is
        the number of accepted events without a delivery confirmation at that
        moment, plus any event accepted afterwards (which is dropped).

        The count is an upper bound and does not under-report, with one
        exception: an event too large for Kafka is replaced by an
        ``ErrorHandled`` event, and counts as delivered once that replacement
        is. Apart from that, it covers events dropped before they reached the
        producer (Kafka unreachable at the first publish, retries exhausted, a
        producer replaced while it still buffered events, publishes cancelled
        when close() was cut short, errors in the background publish), failed
        deliveries and events still buffered when close() ended. It
        over-reports events that reach Kafka but whose confirmation arrives
        only after close() ended, for example from a broker that answers late,
        or that a publish thread abandoned by close() hands to Kafka later.

        Before the first ``close()`` ends, it is the number of accepted events
        not confirmed yet, including those still in flight.
        """
        with self._delivery_count_lock:
            delivered_count = (
                self._delivered_count
                if self._delivered_count_at_close is None
                else self._delivered_count_at_close
            )
            return self._accepted_count - delivered_count

    async def close(self) -> None:
        """Drain in-flight publishes, then stop the poll thread and flush.

        Without ``close_timeout_in_seconds`` the drain waits up to 30 s and the
        flush is unbounded. With it, the drain gets half of the timeout and the
        flush the rest. Queued publishes are cancelled when the drain times out
        or the caller cancels close().

        The flush runs off the event loop in short slices. When the caller
        cancels close(), for example through ``asyncio.wait_for`` at the end of
        the server's shutdown budget, the flush stops within one slice. If the
        cancel lands during the drain, nothing is flushed. The drain only takes
        long when publish threads are stuck, for example connecting to Kafka for
        the first time or waiting on a full queue; set
        ``close_timeout_in_seconds`` below the caller's budget to give the flush
        a share of it.

        Without ``close_timeout_in_seconds``, a flush during a permanent outage
        ends when the Kafka client expires the buffered messages
        (``message.timeout.ms``, 300 s by default).

        On every exit, including cancellation, the poll thread is told to stop
        and ``undelivered_message_count`` is fixed before close() returns.
        """
        try:
            await self._drain_and_close_producer()
        finally:
            self._cancelled = True
            self._record_undelivered_at_close()

    def _publish_backlog_stalled(self, max_pending: int) -> Optional[bool]:
        """Return whether the backlog stalled, or ``None`` to keep waiting.

        ``False`` means the backlog is at most ``max_pending``; ``True`` means
        it is larger and no event reached the producer for the stall interval.
        """
        with self._delivery_count_lock:
            pending = self._pending_publish_count
            last_progress_at = self._last_publish_progress_at
        if pending <= max_pending:
            return False
        if time.monotonic() - last_progress_at >= _PUBLISH_STALL_TIMEOUT_IN_SECONDS:
            return True
        return None

    def _add_pending_publish(self) -> None:
        with self._delivery_count_lock:
            if self._pending_publish_count == 0:
                # A new backlog starts; give it a full stall interval.
                self._last_publish_progress_at = time.monotonic()
            self._pending_publish_count += 1

    def _finish_pending_publish(self) -> None:
        with self._delivery_count_lock:
            self._pending_publish_count -= 1

    def _set_close_timeout(self, close_timeout_in_seconds: Any) -> None:
        """Store the optional total close timeout from the broker config.

        Raises:
            RasaException: If the value is set but is not a finite number
                greater than zero.
        """
        self._close_timeout_in_seconds = (
            None
            if close_timeout_in_seconds is None
            else positive_number(close_timeout_in_seconds, "close_timeout_in_seconds")
        )

    def _start_executor(self) -> None:
        """Create the background publish executor if needed."""
        if self._executor is None:
            self._executor = ThreadPoolExecutor(
                max_workers=self._executor_max_workers,
                thread_name_prefix="kafka-publish-",
            )

    def _safe_publish(
        self,
        event: Dict[str, Any],
        retries: int,
        retry_delay_in_seconds: float,
    ) -> None:
        """Run the blocking publish and log any exception it raises.

        An event whose publish raised has no delivery confirmation, so it stays
        in ``undelivered_message_count``.
        """
        try:
            super().publish(event, retries, retry_delay_in_seconds)
        except Exception as exc:
            structlogger.error(
                "rasa.api.brokers.kafka.ConcurrentKafkaEventBroker.publish",
                event_info="Background Kafka publish failed.",
                url=self.url,
                error=str(exc),
            )
        finally:
            self._finish_pending_publish()

    async def _drain_and_close_producer(self) -> None:
        """Drain the executor, then flush, within ``close_timeout_in_seconds``."""
        loop = asyncio.get_running_loop()
        started_at = loop.time()
        if not self._executor_shutdown and self._executor is not None:
            await self._drain_executor(self._executor)
        if self._close_timeout_in_seconds is None:
            await self._close_producer()
            return
        remaining = self._close_timeout_in_seconds - (loop.time() - started_at)
        try:
            await asyncio.wait_for(self._close_producer(), timeout=max(remaining, 0.0))
        except asyncio.TimeoutError:
            structlogger.warning(
                "rasa.api.brokers.kafka.ConcurrentKafkaEventBroker.close",
                event_info="Kafka producer did not flush within "
                "close_timeout_in_seconds; proceeding with close.",
            )

    async def _drain_executor(self, executor: ThreadPoolExecutor) -> None:
        """Wait for running publishes; cancel queued ones if the wait is cut short."""
        drain_timeout: float = _DEFAULT_EXECUTOR_DRAIN_TIMEOUT_IN_SECONDS
        if self._close_timeout_in_seconds is not None:
            drain_timeout = self._close_timeout_in_seconds / 2
        drained = False
        try:
            await asyncio.wait_for(
                asyncio.to_thread(executor.shutdown, True), timeout=drain_timeout
            )
            drained = True
        except asyncio.TimeoutError:
            structlogger.warning(
                "rasa.api.brokers.kafka.ConcurrentKafkaEventBroker.close",
                event_info=f"Kafka executor did not drain within {drain_timeout}s; "
                "proceeding with close.",
            )
        finally:
            self._executor_shutdown = True
            if not drained:
                self._start_cancelling_queued_publishes(executor)

    def _start_cancelling_queued_publishes(self, executor: ThreadPoolExecutor) -> None:
        """Cancel queued publishes on a daemon thread, without waiting for it.

        Cancelling takes about a second per 300k queued publishes, which would
        stall the event loop and push close() past its bound. Nothing waits
        for it: cancelled publishes are never delivered, so they are already
        part of ``undelivered_message_count`` whether or not the cancel has
        finished, and a daemon thread does not delay process exit.
        """
        threading.Thread(
            target=self._cancel_queued_publishes,
            args=(executor,),
            name="kafka-publish-cancel",
            daemon=True,
        ).start()

    @staticmethod
    def _cancel_queued_publishes(executor: ThreadPoolExecutor) -> None:
        """Cancel publishes that have not started yet.

        Already-running threads are not interruptible and may still touch the
        producer until done. Cancelled publishes are never delivered, so they
        stay in ``undelivered_message_count``.
        """
        try:
            executor.shutdown(wait=False, cancel_futures=True)
        except RuntimeError:
            structlogger.warning(
                "rasa.api.brokers.kafka.ConcurrentKafkaEventBroker.close",
                event_info="Forced executor shutdown failed; some tasks may still be running.",  # noqa: E501
            )

    async def _close_producer(self) -> None:
        """Stop the poll thread and flush buffered events, off the event loop."""
        self._cancelled = True
        stop_flush = threading.Event()
        try:
            await asyncio.to_thread(self._stop_poll_thread_and_flush, stop_flush)
        except asyncio.CancelledError:
            stop_flush.set()
            raise

    def _stop_poll_thread_and_flush(self, stop_flush: threading.Event) -> None:
        """Join the poll thread, then flush the producer until done or stopped."""
        if self._poll_thread is not None and self._poll_thread.ident is not None:
            self._poll_thread.join(timeout=_POLL_THREAD_JOIN_TIMEOUT_IN_SECONDS)
            if self._poll_thread.is_alive():
                structlogger.warning(
                    "rasa.api.brokers.kafka.ConcurrentKafkaEventBroker.close",
                    event_info="Kafka event broker poll thread did not stop within "
                    f"{_POLL_THREAD_JOIN_TIMEOUT_IN_SECONDS}s; proceeding with close "
                    "(thread may still be running).",
                )
        # Not truthiness: a Producer with nothing buffered has len() 0.
        if self.producer is not None:
            self._flush_producer(stop_flush)

    def _flush_producer(self, stop_flush: threading.Event) -> None:
        """Flush in short slices until nothing is buffered or ``stop_flush`` is set.

        A KafkaException raised by ``kafka_error_callback`` during a flush is
        logged, rate-limited, and the flush continues. The flush does not record
        anything for ``undelivered_message_count``: ``close()`` does that itself
        when it ends, so a flush thread that outlives an abandoned close cannot
        change the count afterwards.
        """
        from confluent_kafka import KafkaException

        producer = self.producer
        if producer is None:
            return
        flush_errors = _ThrottledErrorLog(
            "rasa.api.brokers.kafka.ConcurrentKafkaEventBroker.flush_failed",
            "warning",
        )
        while not stop_flush.is_set():
            try:
                if producer.flush(_FLUSH_SLICE_IN_SECONDS) == 0:
                    return
            except KafkaException as exc:
                flush_errors.log(exc)

    def _record_undelivered_at_close(self) -> None:
        """Fix ``undelivered_message_count`` as of now and log it if not zero.

        Runs synchronously at the end of every ``close()``, so the count is
        final when ``close()`` returns or raises.
        """
        with self._delivery_count_lock:
            self._delivered_count_at_close = self._delivered_count
            undelivered = self._accepted_count - self._delivered_count
            failed_deliveries = self._failed_delivery_count
        if not undelivered:
            return
        producer = self.producer
        structlogger.warning(
            "rasa.api.brokers.kafka.ConcurrentKafkaEventBroker.close_undelivered",
            event_info="Kafka event broker closed before Kafka confirmed every "
            "accepted event as delivered.",
            undelivered_messages=undelivered,
            failed_deliveries=failed_deliveries,
            buffered_messages=len(producer) if producer is not None else 0,
        )

    def _publish(self, event: Dict[str, Any]) -> None:
        """Produce one event with a delivery callback that counts failures.

        Mirrors ``KafkaEventBroker._publish``, which passes the module-level
        ``delivery_report`` and so cannot count deliveries. A subclass that
        overrides this method must pass ``on_delivery=self._report_delivery``
        to ``produce()``, or every event it produces is reported as
        undelivered, and should call ``self._record_publish_progress()`` after
        it, or ``wait_for_pending_publishes()`` treats the backlog as stalled.
        """
        partition_key = (
            self._partition_key_for_event(event) if self.partition_by_sender else None
        )

        headers = []
        if self.rasa_environment:
            headers = [
                (
                    "RASA_ENVIRONMENT",
                    bytes(self.rasa_environment, encoding=DEFAULT_ENCODING),
                )
            ]

        reduced_event = rasa.shared.core.events.remove_parse_data(event)
        structlogger.debug(
            "kafka.publish.event",
            event_info="Logging a reduced version of the Kafka event",
            topic=self.topic,
            rasa_event=reduced_event,
            partition_key=partition_key,
            headers=headers,
        )

        serialized_event = json.dumps(event).encode(DEFAULT_ENCODING)

        if self.producer is None:
            from confluent_kafka import KafkaError, KafkaException

            raise KafkaException(KafkaError(KafkaError._ALL_BROKERS_DOWN))

        self.producer.produce(
            self.topic,
            value=serialized_event,
            key=partition_key,
            headers=headers,
            on_delivery=self._report_delivery,
        )
        self._record_publish_progress()

    def _record_publish_progress(self) -> None:
        """Note that an event reached the producer, for the stall detection."""
        with self._delivery_count_lock:
            self._last_publish_progress_at = time.monotonic()

    def _report_delivery(self, err: Optional["KafkaError"], msg: "Message") -> None:
        """Count a delivery report and log it.

        Kafka calls this from whichever thread runs ``poll()`` or ``flush()``.
        A successful delivery is logged at DEBUG only, since it happens for
        every event. Failed deliveries come in bursts during an outage, so they
        are logged at most once per interval, with the number not logged.
        """
        if err is not None:
            with self._delivery_count_lock:
                self._failed_delivery_count += 1
            self._delivery_failures.log(err)
            return
        with self._delivery_count_lock:
            self._delivered_count += 1
        logger.debug(
            f"User record {msg.key()!r} successfully produced to "
            f"{msg.topic()} [{msg.partition()}] at offset {msg.offset()}."
        )

    def _poll_loop(self) -> None:
        """Poll the producer so Kafka runs the delivery callbacks.

        An error raised from a Kafka callback is logged, rate-limited, and does
        not end the loop, so delivery reports keep flowing after an outage.
        """
        poll_errors = _ThrottledErrorLog("rasa.api.brokers.kafka.poll_failed", "error")
        while not self._cancelled:
            if self.producer is None:
                time.sleep(_POLL_INTERVAL_IN_SECONDS)
                continue
            try:
                self.producer.poll(_POLL_INTERVAL_IN_SECONDS)
            except Exception as exc:
                poll_errors.log(exc)
                # Avoid a busy loop if poll() keeps failing straight away.
                time.sleep(_POLL_INTERVAL_IN_SECONDS)


# Keys of the deprecation warnings already emitted in this process.
_EMITTED_DEPRECATION_WARNINGS: Set[str] = set()
_EMITTED_DEPRECATION_WARNINGS_LOCK = threading.Lock()
# The classes that are the original, blocking Kafka broker rather than a
# customisation of it: this one and the CALM wrapper with the same name.
_ORIGINAL_KAFKA_BROKER_MODULES = (
    "rasa.api.brokers.v1.kafka",
    "rasa.core.brokers.kafka",
)


def deprecation_warning_key(broker_class: type) -> str:
    """Return the key under which ``broker_class``'s deprecation is warned once."""
    return f"{broker_class.__module__}.{broker_class.__qualname__}"


def warn_once(key: str, message: str, frames_to_caller: int = 1) -> None:
    """Emit ``message`` as a ``FutureWarning`` the first time ``key`` is seen.

    ``FutureWarning`` is the category Rasa uses for deprecations, because
    Python shows it to users by default. ``frames_to_caller`` counts the frames
    between the caller of ``warn_once`` and the code the warning should point
    at.
    """
    with _EMITTED_DEPRECATION_WARNINGS_LOCK:
        if key in _EMITTED_DEPRECATION_WARNINGS:
            return
        _EMITTED_DEPRECATION_WARNINGS.add(key)
    # raise_warning and warn_once are the first two frames.
    raise_warning(message, FutureWarning, stacklevel=2 + frames_to_caller)


def _warn_if_original_kafka_broker(broker: "KafkaEventBroker") -> None:
    """Warn once per class that the original, blocking Kafka broker is deprecated.

    ``ConcurrentKafkaEventBroker`` replaces it, so neither that class nor its
    subclasses are warned about. The decision names no removal version.
    """
    if isinstance(broker, ConcurrentKafkaEventBroker):
        return
    broker_class = type(broker)
    is_original = (
        broker_class.__qualname__ == KafkaEventBroker.__name__
        and broker_class.__module__ in _ORIGINAL_KAFKA_BROKER_MODULES
    )
    if is_original:
        message = (
            "KafkaEventBroker is deprecated. Use ConcurrentKafkaEventBroker "
            "('type: concurrent_kafka') instead; it publishes without blocking "
            "message handling."
        )
    else:
        message = (
            f"'{deprecation_warning_key(broker_class)}' subclasses "
            "KafkaEventBroker, which is deprecated. Subclass "
            "ConcurrentKafkaEventBroker instead; it publishes without blocking "
            "message handling."
        )
    # Point at the code that constructed the broker, past KafkaEventBroker's
    # __init__ and this function.
    warn_once(deprecation_warning_key(broker_class), message, frames_to_caller=3)


class _ThrottledErrorLog:
    """Log an error at most once per interval and count the ones skipped."""

    def __init__(
        self,
        event: str,
        level: str,
        interval_in_seconds: float = _ERROR_LOG_INTERVAL_IN_SECONDS,
    ) -> None:
        self._event = event
        self._level = level
        self._interval_in_seconds = interval_in_seconds
        self._last_logged_at: Optional[float] = None
        self._suppressed_errors = 0
        # Kafka callbacks can run on the poll thread and a flush thread at once.
        self._lock = threading.Lock()

    def log(self, error: Any) -> None:
        """Log ``error`` unless one was logged within the interval."""
        now = time.monotonic()
        with self._lock:
            if (
                self._last_logged_at is not None
                and now - self._last_logged_at < self._interval_in_seconds
            ):
                self._suppressed_errors += 1
                return
            suppressed_errors = self._suppressed_errors
            self._last_logged_at, self._suppressed_errors = now, 0
        getattr(structlogger, self._level)(
            self._event, error=str(error), suppressed_errors=suppressed_errors
        )


def _probe_topic(
    producer: "Producer", topic: str, timeout_seconds: float
) -> "ClusterMetadata":
    """Request *topic*'s metadata from Kafka through *producer*.

    Polls first so an OAuth / IAM callback (``oauth_cb``) can complete before
    the metadata request.

    Raises:
        KafkaException: When Kafka cannot be reached within *timeout_seconds*.
    """
    producer.poll(0)
    return producer.list_topics(topic, timeout=timeout_seconds)


def kafka_error_callback(err: "KafkaError") -> None:
    """Callback for Kafka errors.

    Any exception raised from this callback will be re-raised from the
    triggering flush() call.
    """
    from confluent_kafka import KafkaError, KafkaException

    # handle authentication / connection related issues, likely pointing
    # to a configuration error
    if (
        err.code() == KafkaError._ALL_BROKERS_DOWN
        or err.code() == KafkaError._AUTHENTICATION
        or err.code() == KafkaError._MAX_POLL_EXCEEDED
    ):
        raise KafkaException(err)
    else:
        logger.warning("A KafkaError has been raised.", exc_info=True)


def delivery_report(err: Exception, msg: "Message") -> None:
    """Reports the failure or success of a message delivery.

    Args:
        err (KafkaError): The error that occurred on None on success.
        msg (Message): The message that was produced or failed.
    """
    if err is not None:
        logger.error(f"Delivery failed for User record {msg.key()!r}: {err}")
        return

    logger.info(
        f"User record {msg.key()} successfully produced to "
        f"{msg.topic()} [{msg.partition()}] at offset {msg.offset()}."
    )
