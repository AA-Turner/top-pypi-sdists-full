from datetime import datetime

from logging import Logger

from buz.event import Event
from buz.event.infrastructure.buz_kafka.models.kafka_delivery_context import KafkaDeliveryContext
from buz.event.infrastructure.models.execution_context import ExecutionContext
from buz.event.meta_subscriber import MetaSubscriber
from buz.metrics import MetricEmitter


class BaseSubscriberExecutor:
    def __init__(self, *, logger: Logger, metric_emitter: MetricEmitter) -> None:
        self._logger = logger
        self._metric_emitter = metric_emitter

    def _track_delivery_lag(
        self,
        *,
        event: Event,
        subscriber: MetaSubscriber,
        execution_context: ExecutionContext,
    ) -> None:
        delivery_context = execution_context.delivery_context

        if not isinstance(delivery_context, KafkaDeliveryContext):
            self._logger.error("Delivery context is not a KafkaDeliveryContext, skipping delivery lag tracking")
            return

        delivery_lag_ms = int((datetime.now().timestamp() * 1000) - delivery_context.timestamp)

        self._metric_emitter.timing(
            metric="messaging.sink_relay.delivery_lag_ms",
            ms=delivery_lag_ms,
            tags={
                "subscriber_fqn": subscriber.fqn(),
                "event_fqn": event.fqn(),
            },
        )

    def _track_increment_consumer_attempt(
        self,
        *,
        subscriber: MetaSubscriber,
        event: Event,
        execution_number: int,
    ) -> None:
        self._metric_emitter.histogram(
            metric="messaging.sink_relay.consume_attempts",
            value=execution_number + 1,
            tags={
                "subscriber_fqn": subscriber.fqn(),
                "event_fqn": event.fqn(),
            },
        )

    def _track_rejection(
        self,
        *,
        subscriber: MetaSubscriber,
        event: Event,
    ) -> None:
        self._metric_emitter.increment(
            metric="messaging.sink_relay.rejections",
            tags={
                "subscriber_fqn": subscriber.fqn(),
                "event_fqn": event.fqn(),
            },
        )

    def _track_middleware_lag(
        self,
        *,
        start_time: datetime,
        end_time: datetime,
        subscriber: MetaSubscriber,
        event: Event,
    ) -> None:
        self._metric_emitter.timing_difference(
            metric="messaging.sink_relay.middleware_ms",
            start_time=start_time,
            end_time=end_time,
            tags={
                "subscriber_fqn": subscriber.fqn(),
                "event_fqn": event.fqn(),
            },
        )

    def _track_successful_execution_time(
        self,
        *,
        start_time: datetime,
        subscriber: MetaSubscriber,
        event: Event,
    ) -> None:
        self._metric_emitter.timing_difference(
            metric="messaging.handler.duration_ms",
            start_time=start_time,
            tags={
                "subscriber_fqn": subscriber.fqn(),
                "event_fqn": event.fqn(),
            },
        )

    def _track_unsuccessful_execution_time(
        self,
        *,
        start_time: datetime,
        subscriber: MetaSubscriber,
        event: Event,
    ) -> None:
        self._metric_emitter.timing_difference(
            metric="messaging.handler.unsuccessful_duration_ms",
            start_time=start_time,
            tags={
                "subscriber_fqn": subscriber.fqn(),
                "event_fqn": event.fqn(),
            },
        )
