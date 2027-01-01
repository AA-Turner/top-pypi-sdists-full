from asyncio import sleep
from datetime import datetime
from logging import Logger
from typing import Any, Coroutine, Sequence, cast, Callable

from buz.event.infrastructure.models.process_context import ProcessContext

from buz.event import Event
from buz.event.async_subscriber import AsyncSubscriber
from buz.event.infrastructure.buz_kafka.consume_strategy.kafka_on_fail_strategy import KafkaOnFailStrategy
from buz.event.infrastructure.buz_kafka.exceptions.max_consumer_retry_exception import MaxConsumerRetryException
from buz.event.infrastructure.buz_kafka.exceptions.duplicate_event_exception import DuplicateEventException
from buz.event.infrastructure.buz_kafka.exceptions.retry_exception import ConsumerRetryException
from buz.event.infrastructure.buz_kafka.base_subscriber_executor import BaseSubscriberExecutor
from buz.event.infrastructure.buz_kafka.kafka_event_subscriber_executor import KafkaEventSubscriberExecutor
from buz.event.infrastructure.buz_kafka.models.kafka_delivery_context import KafkaDeliveryContext
from buz.event.infrastructure.buz_kafka.retry_context import RetryContext
from buz.event.infrastructure.models.execution_context import ExecutionContext
from buz.event.middleware.async_consume_middleware import AsyncConsumeMiddleware
from buz.event.middleware.async_consume_middleware_chain_resolver import AsyncConsumeMiddlewareChainResolver
from buz.event.meta_subscriber import MetaSubscriber
from buz.event.strategies.retry.async_simple_consume_retrier import AsyncSimpleConsumeRetrier
from buz.event.strategies.retry.reject_callback import RejectCallback
from buz.event.subscriber_configuration import SubscriberConfiguration
from buz.kafka.domain.exceptions.not_valid_kafka_message_exception import NotValidKafkaMessageException
from buz.kafka.domain.models.kafka_consumer_record import KafkaConsumerRecord
from buz.kafka.domain.models.kafka_poll_record import KafkaPollRecord
from buz.kafka.domain.services.context_extractor import ContextExtractor
from buz.kafka.infrastructure.deserializers.byte_deserializer import ByteDeserializer
from buz.kafka.infrastructure.serializers.kafka_header_serializer import KafkaHeaderSerializer
from buz.metrics import MetricEmitter


class KafkaEventAsyncSubscriberExecutor(BaseSubscriberExecutor, KafkaEventSubscriberExecutor):
    def __init__(
        self,
        *,
        subscriber: AsyncSubscriber,
        logger: Logger,
        metric_emitter: MetricEmitter,
        consume_middlewares: Sequence[AsyncConsumeMiddleware] | None = None,
        milliseconds_between_retries: int = 5000,
        byte_deserializer: ByteDeserializer[Event],
        header_deserializer: KafkaHeaderSerializer,
        on_fail_strategy: KafkaOnFailStrategy,
        context_extractor: ContextExtractor | None = None,
        consume_retrier: AsyncSimpleConsumeRetrier,
        reject_callback: RejectCallback | None = None,
        on_retry_callback: Callable[[RetryContext], Coroutine[Any, Any, None]] | None = None,
        subscriber_configuration: SubscriberConfiguration | None = None,
    ):
        super().__init__(logger=logger, metric_emitter=metric_emitter)
        self.__subscriber = subscriber
        self.__logger = logger
        self.__consume_middleware_chain_resolver = AsyncConsumeMiddlewareChainResolver(consume_middlewares or [])
        self.__seconds_between_retries = milliseconds_between_retries / 1000.0
        self.__on_fail_strategy = on_fail_strategy
        self.__consume_retrier = consume_retrier
        self.__reject_callback = reject_callback
        self.__byte_deserializer = byte_deserializer
        self.__header_deserializer = header_deserializer
        self.__context_extractor = context_extractor
        self.__on_retry_callback = on_retry_callback
        self.__subscriber_configuration = subscriber_configuration

    async def consume(
        self,
        *,
        kafka_poll_record: KafkaPollRecord,
    ) -> None:
        try:
            if kafka_poll_record.value is None:
                raise NotValidKafkaMessageException("Message is None")

            kafka_record_value = cast(bytes, kafka_poll_record.value)

            deserialized_value = await self.__deserialize_value(kafka_poll_record=kafka_poll_record)

            process_context = ProcessContext()

            if self.__context_extractor is not None:
                try:
                    process_context = await self.__context_extractor.extract_process_context(kafka_record_value)
                except Exception as exception:
                    self.__logger.error(exception)

            self.__logger.info(
                f"consuming the event '{deserialized_value.id}' by the subscriber '{self.__subscriber.fqn()}', "
                + f"topic: '{kafka_poll_record.topic}', partition: '{kafka_poll_record.partition}', offset: '{kafka_poll_record.offset}'"
            )

            await self.__consumption_callback(
                self.__subscriber,
                KafkaConsumerRecord(
                    value=deserialized_value,
                    headers=self.__header_deserializer.deserialize(kafka_poll_record.headers),
                ),
                ExecutionContext(
                    delivery_context=KafkaDeliveryContext(
                        topic=kafka_poll_record.topic,
                        consumer_group=self.__subscriber.fqn(),
                        partition=kafka_poll_record.partition,
                        timestamp=kafka_poll_record.timestamp,
                    ),
                    process_context=process_context,
                    subscriber_configuration=self.__subscriber_configuration,
                ),
            )
        except NotValidKafkaMessageException:
            self.__logger.error(
                f'The message "{str(kafka_poll_record.value)}" is not valid, it will be consumed but not processed'
            )

    async def __deserialize_value(self, *, kafka_poll_record: KafkaPollRecord) -> Event:
        event_fqn = kafka_poll_record.topic.removeprefix("json.")
        event = await self._metric_emitter.timing_async_callback(
            metric="messaging.sink_relay.deserialize_ms",
            callback=lambda: self.__byte_deserializer.deserialize(cast(bytes, kafka_poll_record.value)),
            tags={
                "subscriber_fqn": self.__subscriber.fqn(),
                "event_fqn": event_fqn,
            },
        )
        return event

    async def __consumption_callback(
        self, subscriber: AsyncSubscriber, message: KafkaConsumerRecord[Event], execution_context: ExecutionContext
    ) -> None:
        start_time = datetime.now()
        await self.__consume_middleware_chain_resolver.resolve(
            event=message.value,
            subscriber=subscriber,
            execution_context=execution_context,
            consume=lambda event, subscriber, execution_context: self.__perform_consume(
                event=event,
                subscriber=subscriber,
                execution_context=execution_context,
                start_time=start_time,
            ),
        )

    async def __perform_consume(
        self,
        *,
        event: Event,
        subscriber: AsyncSubscriber,
        execution_context: ExecutionContext,
        start_time: datetime,
    ) -> None:
        self._track_middleware_lag(
            start_time=start_time,
            end_time=datetime.now(),
            subscriber=subscriber,
            event=event,
        )
        self._track_delivery_lag(
            event=event,
            subscriber=subscriber,
            execution_context=execution_context,
        )
        last_exception: Exception | None = None
        while True:
            try:
                await self.__register_execution(event=event, subscriber=subscriber)
            except DuplicateEventException:
                self.__logger.info(
                    f"Event {event.id} is a duplicate for subscriber {subscriber.fqn()}, skipping consumption"
                )
                return
            except MaxConsumerRetryException as max_retry_exception:
                max_retry_exception.with_cause(last_exception)
                self.__logger.error(
                    f"The event {event.id} with subscriber {subscriber.fqn()} has reached the max number of retries",
                    exc_info=max_retry_exception,
                )
                if self.__handle_rejection(event=event, subscriber=subscriber, exception=max_retry_exception):
                    raise
                await self.__consume_retrier.mark_as_exhausted(event, subscriber)
                return

            try:
                await self.__execute_subscriber_handler(event=event, subscriber=subscriber)

                await self.__consume_retrier.mark_as_processed(event, subscriber)
                return
            except Exception as exception:
                last_exception = exception
                self.__logger.warning(
                    ConsumerRetryException(
                        number_of_executions=await self.__consume_retrier.get_retry_count(
                            event=event, subscriber=subscriber
                        ),
                        event_id=event.id,
                        subscriber_fqn=subscriber.fqn(),
                    ),
                    exc_info=exception,
                )
                if self.__on_retry_callback is not None:
                    await self.__on_retry_callback(RetryContext(exception=exception, event_id=event.id))
                await sleep(self.__seconds_between_retries)

    async def __register_execution(self, *, event: Event, subscriber: AsyncSubscriber) -> None:
        execution_number = await self.__consume_retrier.register_execution(event, subscriber)
        self._track_increment_consumer_attempt(
            subscriber=subscriber,
            event=event,
            execution_number=execution_number,
        )

    async def __execute_subscriber_handler(self, *, event: Event, subscriber: AsyncSubscriber) -> None:
        start_time = datetime.now()

        try:
            await subscriber.consume(event)
            self._track_successful_execution_time(
                start_time=start_time,
                subscriber=subscriber,
                event=event,
            )
        except Exception as exception:
            self._track_unsuccessful_execution_time(
                start_time=start_time,
                subscriber=subscriber,
                event=event,
            )
            raise exception

    def __handle_rejection(
        self,
        *,
        event: Event,
        subscriber: MetaSubscriber,
        exception: Exception,
    ) -> bool:
        self._track_rejection(subscriber=subscriber, event=event)
        if self.__reject_callback is not None:
            self.__reject_callback.on_reject(event=event, subscribers=[subscriber], exception=exception)
        return self.__on_fail_strategy == KafkaOnFailStrategy.STOP_ON_FAIL
