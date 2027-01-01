from logging import Logger
from typing import Any, Coroutine, Optional, Sequence, Type, TypeVar, Callable

from aiokafka.coordinator.assignors.abstract import AbstractPartitionAssignor
from buz.event.subscriber_configuration import SubscriberConfiguration
from buz.kafka.domain.services.context_extractor import ContextExtractor
from buz.event import Event
from buz.event.async_subscriber import AsyncSubscriber
from buz.event.infrastructure.buz_kafka.base_buz_aiokafka_async_consumer import BaseBuzAIOKafkaAsyncConsumer
from buz.event.infrastructure.buz_kafka.consume_strategy.consume_strategy import KafkaConsumeStrategy
from buz.event.infrastructure.buz_kafka.consume_strategy.kafka_on_fail_strategy import KafkaOnFailStrategy
from buz.event.infrastructure.buz_kafka.kafka_event_async_subscriber_executor import KafkaEventAsyncSubscriberExecutor
from buz.event.infrastructure.buz_kafka.retry_context import RetryContext
from buz.event.infrastructure.buz_kafka.kafka_event_subscriber_executor import KafkaEventSubscriberExecutor
from buz.event.meta_subscriber import MetaSubscriber
from buz.health.async_dependencies_health_checker import AsyncDependenciesHealthChecker
from buz.event.middleware.async_consume_middleware import AsyncConsumeMiddleware
from buz.event.strategies.retry.async_simple_consume_retrier import AsyncSimpleConsumeRetrier
from buz.event.strategies.retry.reject_callback import RejectCallback
from buz.kafka.domain.models.auto_create_topic_configuration import AutoCreateTopicConfiguration
from buz.kafka.domain.models.consumer_initial_offset_position import ConsumerInitialOffsetPosition
from buz.kafka.domain.models.kafka_connection_config import KafkaConnectionConfig
from buz.kafka.domain.services.kafka_admin_client import KafkaAdminClient
from buz.kafka.infrastructure.deserializers.byte_deserializer import ByteDeserializer
from buz.kafka.infrastructure.deserializers.bytes_to_message_deserializer import BytesToMessageDeserializer
from buz.kafka.infrastructure.deserializers.implementations.json_bytes_to_message_deserializer import (
    JSONBytesToMessageDeserializer,
)
from buz.kafka.infrastructure.serializers.kafka_header_serializer import KafkaHeaderSerializer
from buz.metrics import MetricEmitter

T = TypeVar("T", bound=Event)


class BuzAIOKafkaAsyncConsumer(BaseBuzAIOKafkaAsyncConsumer):
    def __init__(
        self,
        *,
        connection_config: KafkaConnectionConfig,
        kafka_admin_client: KafkaAdminClient | None,
        consume_strategy: KafkaConsumeStrategy,
        on_fail_strategy: KafkaOnFailStrategy,
        metric_emitter: MetricEmitter,
        max_queue_size: int,
        max_records_retrieved_per_poll: int,
        kafka_partition_assignors: tuple[Type[AbstractPartitionAssignor], ...] = (),
        subscribers: Optional[Sequence[AsyncSubscriber]] = None,
        subscriber_configurations: Optional[dict[AsyncSubscriber, SubscriberConfiguration | None]] = None,
        logger: Logger,
        consumer_initial_offset_position: Optional[ConsumerInitialOffsetPosition] = None,
        deserializers_per_subscriber: dict[MetaSubscriber, BytesToMessageDeserializer[T]],
        worker_instance_id: str | None = None,
        consume_middlewares: Sequence[AsyncConsumeMiddleware] | None = None,
        consume_retrier: AsyncSimpleConsumeRetrier,
        reject_callback: RejectCallback | None = None,
        auto_create_topic_configuration: AutoCreateTopicConfiguration | None = None,
        ms_between_executions_if_there_are_no_tasks_in_the_queue: int | None = None,
        ms_between_polls_if_there_are_tasks_in_the_queue: int | None = None,
        ms_between_polls_if_there_are_no_new_tasks: int | None = None,
        ms_to_wait_between_rebalancing_in_progress: int | None = None,
        seconds_between_executions_if_there_are_no_tasks_in_the_queue: int | None = None,
        seconds_between_polls_if_there_are_tasks_in_the_queue: int | None = None,
        seconds_between_polls_if_there_are_no_new_tasks: int | None = None,
        max_number_of_concurrent_polling_tasks: int | None = None,
        session_timeout_ms: int | None = None,
        max_poll_interval_ms: int | None = None,
        heartbeat_interval_ms: int | None = None,
        health_check_port: int | None = None,
        wait_for_connection_to_cluster_ms: int | None = None,
        milliseconds_between_retries: int = 5000,
        context_extractor: ContextExtractor | None = None,
        on_retry_callback: Callable[[RetryContext], Coroutine[Any, Any, None]] | None = None,
        metadata_max_age_ms: int | None = None,
        dependencies_health_checkers: Sequence[AsyncDependenciesHealthChecker] = (),
    ):
        ms_between_executions_if_there_are_no_tasks_in_the_queue = (
            seconds_between_executions_if_there_are_no_tasks_in_the_queue * 1000
            if seconds_between_executions_if_there_are_no_tasks_in_the_queue is not None
            else ms_between_executions_if_there_are_no_tasks_in_the_queue
        )
        ms_between_polls_if_there_are_tasks_in_the_queue = (
            seconds_between_polls_if_there_are_tasks_in_the_queue * 1000
            if seconds_between_polls_if_there_are_tasks_in_the_queue is not None
            else ms_between_polls_if_there_are_tasks_in_the_queue
        )
        ms_between_polls_if_there_are_no_new_tasks = (
            seconds_between_polls_if_there_are_no_new_tasks * 1000
            if seconds_between_polls_if_there_are_no_new_tasks is not None
            else ms_between_polls_if_there_are_no_new_tasks
        )
        super().__init__(
            connection_config=connection_config,
            kafka_admin_client=kafka_admin_client,
            consume_strategy=consume_strategy,
            max_queue_size=max_queue_size,
            max_records_retrieved_per_poll=max_records_retrieved_per_poll,
            kafka_partition_assignors=kafka_partition_assignors,
            subscribers=subscribers,
            logger=logger,
            metric_emitter=metric_emitter,
            consumer_initial_offset_position=consumer_initial_offset_position,
            subscriber_configurations=subscriber_configurations,  # type: ignore[arg-type]
            auto_create_topic_configuration=auto_create_topic_configuration,
            ms_between_executions_if_there_are_no_tasks_in_the_queue=ms_between_executions_if_there_are_no_tasks_in_the_queue,
            ms_between_polls_if_there_are_tasks_in_the_queue=ms_between_polls_if_there_are_tasks_in_the_queue,
            ms_between_polls_if_there_are_no_new_tasks=ms_between_polls_if_there_are_no_new_tasks,
            ms_to_wait_between_rebalancing_in_progress=ms_to_wait_between_rebalancing_in_progress,
            max_number_of_concurrent_polling_tasks=max_number_of_concurrent_polling_tasks,
            session_timeout_ms=session_timeout_ms,
            max_poll_interval_ms=max_poll_interval_ms,
            heartbeat_interval_ms=heartbeat_interval_ms,
            health_check_port=health_check_port,
            wait_for_connection_to_cluster_ms=wait_for_connection_to_cluster_ms,
            worker_instance_id=worker_instance_id,
            milliseconds_between_retries=milliseconds_between_retries,
            metadata_max_age_ms=metadata_max_age_ms,
            dependencies_health_checkers=dependencies_health_checkers,
        )
        self.__on_fail_strategy = on_fail_strategy
        self.__consume_middlewares = consume_middlewares
        self.__consume_retrier = consume_retrier
        self.__reject_callback = reject_callback
        self._deserializers_per_subscriber = deserializers_per_subscriber
        self.__milliseconds_between_retries = milliseconds_between_retries
        self.__context_extractor = context_extractor
        self.__on_retry_callback = on_retry_callback

    async def _create_kafka_consumer_executor(
        self,
        subscriber: MetaSubscriber,
        subscriber_configuration: Optional[SubscriberConfiguration],
    ) -> KafkaEventSubscriberExecutor:
        if not isinstance(subscriber, AsyncSubscriber):
            raise TypeError(
                f"Subscriber {subscriber.__class__.__name__} is not a subclass of Subscriber, probably you are trying to use a synchronous subscriber"
            )

        byte_deserializer: ByteDeserializer[Event] = self._deserializers_per_subscriber.get(
            subscriber
        ) or JSONBytesToMessageDeserializer(
            # todo: it looks like in next python versions the inference engine is powerful enough to ensure this type, so we can remove it when we upgrade the python version of the library
            event_class=subscriber.handles()  # type: ignore
        )

        return KafkaEventAsyncSubscriberExecutor(
            subscriber=subscriber,
            subscriber_configuration=subscriber_configuration,
            logger=self._logger,
            metric_emitter=self._metric_emitter,
            consume_middlewares=self.__consume_middlewares,
            milliseconds_between_retries=self.__milliseconds_between_retries,
            byte_deserializer=byte_deserializer,
            header_deserializer=KafkaHeaderSerializer(),
            on_fail_strategy=self.__on_fail_strategy,
            consume_retrier=self.__consume_retrier,
            reject_callback=self.__reject_callback,
            context_extractor=self.__context_extractor,
            on_retry_callback=self.__on_retry_callback,
        )
