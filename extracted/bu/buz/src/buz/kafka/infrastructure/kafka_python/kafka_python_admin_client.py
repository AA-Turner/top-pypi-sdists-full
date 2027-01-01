from __future__ import annotations

from datetime import datetime
from logging import Logger
import re
import threading
import time
from typing import Any, Callable, Optional, Sequence, TypeVar, cast

from cachetools import TTLCache
from kafka import KafkaConsumer, errors as kafka_errors
from kafka.admin import KafkaAdminClient as KafkaPythonLibraryAdminClient, NewTopic
from kafka.errors import (
    KafkaConnectionError,
    KafkaError,
    KafkaTimeoutError,
    NodeNotReadyError,
    NoError,
    TopicAlreadyExistsError,
)
from kafka.net import KafkaNetClient
from kafka.protocol.admin import CreatePartitionsRequest
from kafka.structs import TopicPartition, OffsetAndTimestamp

from buz.kafka.domain.exceptions.consumer_group_not_found_exception import ConsumerGroupNotFoundException
from buz.kafka.domain.exceptions.not_all_partition_assigned_exception import NotAllPartitionAssignedException
from buz.kafka.domain.exceptions.not_valid_partition_number_exception import NotValidPartitionNumberException
from buz.kafka.domain.exceptions.topic_already_created_exception import KafkaTopicsAlreadyCreatedException
from buz.kafka.domain.exceptions.topic_not_found_exception import TopicNotFoundException
from buz.kafka.domain.models.consumer_initial_offset_position import ConsumerInitialOffsetPosition
from buz.kafka.domain.models.create_kafka_topic import CreateKafkaTopic
from buz.kafka.domain.models.kafka_connection_config import KafkaConnectionConfig
from buz.kafka.domain.services.kafka_admin_client import KafkaAdminClient

from buz.kafka.infrastructure.kafka_python.translators.consumer_initial_offset_position_translator import (
    KafkaPythonConsumerInitialOffsetPositionTranslator,
)

INTERNAL_KAFKA_TOPICS = {"__consumer_offsets", "_schema"}
TOPIC_CACHE_KEY = "topics"
T = TypeVar("T")


class KafkaPythonAdminClient(KafkaAdminClient):
    __PYTHON_KAFKA_DUPLICATED_TOPIC_ERROR_CODE = 36
    __CREATE_PARTITIONS_TIMEOUT_MS = 30000
    __FORCE_ASSIGNMENT_TIMEOUT_SECONDS = 10.0
    __FORCE_ASSIGNMENT_POLL_TIMEOUT_MS = 500
    __REQUEST_TIMEOUT_MS = 30000
    __RETRY_BACKOFF_MS = 100
    __RECONNECT_BACKOFF_MS = 50
    __RECONNECT_BACKOFF_MAX_MS = 30000
    __ADMIN_OPERATION_MAX_ATTEMPTS = 2
    __ADMIN_OPERATION_BASE_WAIT_SECONDS = 1.0
    __ADMIN_OPERATION_MAX_WAIT_SECONDS = 1.0
    __TRANSIENT_ADMIN_ERRORS = (KafkaConnectionError, KafkaTimeoutError, NodeNotReadyError)

    _kafka_admin: Optional[KafkaPythonLibraryAdminClient] = None
    _kafka_client: Optional[KafkaNetClient] = None

    def __init__(
        self,
        *,
        logger: Logger,
        connection_config: KafkaConnectionConfig,
        cache_ttl_seconds: int = 0,
    ):
        self._logger = logger
        self.__connection_config = connection_config
        self._config_in_library_format = self.__get_kafka_config_in_library_format(self.__connection_config)
        self.__ttl_cache: TTLCache[str, Any] = TTLCache(maxsize=1, ttl=cache_ttl_seconds)
        self.__admin_operation_lock = threading.RLock()

    def __get_kafka_config_in_library_format(self, config: KafkaConnectionConfig) -> dict:
        return {
            "client_id": config.client_id,
            "bootstrap_servers": config.bootstrap_servers,
            "security_protocol": config.credentials.security_protocol.value,
            "sasl_mechanism": config.credentials.sasl_mechanism.value if config.credentials.sasl_mechanism else None,
            "sasl_plain_username": config.credentials.user,
            "sasl_plain_password": config.credentials.password,
            "request_timeout_ms": self.__REQUEST_TIMEOUT_MS,
            "retry_backoff_ms": self.__RETRY_BACKOFF_MS,
            "reconnect_backoff_ms": self.__RECONNECT_BACKOFF_MS,
            "reconnect_backoff_max_ms": self.__RECONNECT_BACKOFF_MAX_MS,
        }

    def connect(self):
        self._get_kafka_admin()
        self._get_kafka_client()

    def disconnect(self):
        with self.__admin_operation_lock:
            self.__close_clients()

    def __close_clients(self) -> None:
        kafka_admin = self._kafka_admin
        kafka_client = self._kafka_client
        self._kafka_admin = None
        self._kafka_client = None
        try:
            if kafka_admin is not None:
                kafka_admin.close()
        finally:
            if kafka_client is not None:
                kafka_client.close()

    def __run_admin_operation(
        self,
        operation: Callable[[], T],
        *,
        max_attempts: int = __ADMIN_OPERATION_MAX_ATTEMPTS,
        base_wait_seconds: float = __ADMIN_OPERATION_BASE_WAIT_SECONDS,
        max_wait_seconds: float = __ADMIN_OPERATION_MAX_WAIT_SECONDS,
    ) -> T:
        with self.__admin_operation_lock:
            for attempt in range(1, max_attempts + 1):
                try:
                    return operation()
                except self.__TRANSIENT_ADMIN_ERRORS as error:
                    self.__close_clients()
                    if attempt == max_attempts:
                        raise
                    wait_seconds = min(base_wait_seconds * (2 ** (attempt - 1)), max_wait_seconds)
                    self._logger.warning(
                        f"Kafka admin operation failed ({error}). "
                        f"Disconnecting and retrying in {wait_seconds:.1f}s "
                        f"(attempt {attempt}/{max_attempts})"
                    )
                    time.sleep(wait_seconds)
            raise ValueError("max_attempts must be at least 1")

    def _get_kafka_admin(self) -> KafkaPythonLibraryAdminClient:
        if not self._kafka_admin:
            self._kafka_admin = KafkaPythonLibraryAdminClient(**self._config_in_library_format)
        return self._kafka_admin

    def _get_kafka_client(self) -> KafkaNetClient:
        if not self._kafka_client:
            self._kafka_client = KafkaNetClient(**self._config_in_library_format)
        return self._kafka_client

    def create_topics(
        self,
        *,
        topics: Sequence[CreateKafkaTopic],
    ) -> None:
        new_topics = [
            NewTopic(
                name=topic.name,
                num_partitions=topic.partitions,
                replication_factor=topic.replication_factor,
                topic_configs=topic.configs,
            )
            for topic in topics
        ]

        try:
            self.__run_admin_operation(lambda: self._get_kafka_admin().create_topics(new_topics=new_topics))
        except TopicAlreadyExistsError as error:
            topic_names = self.__get_list_of_kafka_topics_from_topic_already_exists_error(error)
            raise KafkaTopicsAlreadyCreatedException(topic_names=topic_names)

    def __get_list_of_kafka_topics_from_topic_already_exists_error(self, error: TopicAlreadyExistsError) -> list[str]:
        message = str(error)
        duplicated_code = str(self.__PYTHON_KAFKA_DUPLICATED_TOPIC_ERROR_CODE)
        return re.findall(r"name='([^']*)'[^)]*?error_code=" + duplicated_code, message)

    def is_topic_created(
        self,
        topic: str,
    ) -> bool:
        return topic in self.get_topics()

    def get_topics(
        self,
    ) -> set[str]:
        return self.__resolve_cached_property(
            TOPIC_CACHE_KEY,
            lambda: set(self.__run_admin_operation(lambda: self._get_kafka_admin().list_topics()))
            - INTERNAL_KAFKA_TOPICS,
        )

    def __resolve_cached_property(self, property_key: str, callback: Callable) -> Any:
        value = self.__ttl_cache.get(property_key)
        if value is not None:
            return value
        value = callback()
        self.__ttl_cache[property_key] = value
        return value

    def delete_topics(
        self,
        *,
        topics: set[str],
    ) -> None:
        self._get_kafka_admin().delete_topics(
            topics=topics,
        )
        self.__remove_cache_property(TOPIC_CACHE_KEY)

    def __remove_cache_property(self, property_key: str) -> None:
        self.__ttl_cache.pop(property_key, None)

    def delete_subscription_groups(
        self,
        *,
        subscription_groups: set[str],
    ) -> list[tuple[str, Any]]:
        results = self._get_kafka_admin().delete_groups(group_ids=list(subscription_groups))
        results_items = results.items() if isinstance(results, dict) else results
        return [(group_id, self.__translate_delete_group_result(result)) for group_id, result in results_items]

    @staticmethod
    def __translate_delete_group_result(result: Any) -> Any:
        if not isinstance(result, str):
            return result
        if result == "OK":
            return NoError
        return getattr(kafka_errors, result, KafkaError)

    def get_cluster_consumer_groups(
        self,
    ) -> set[str]:
        return set([group["group_id"] for group in self._get_kafka_admin().list_groups()])

    def _wait_for_cluster_update(self) -> None:
        future = self._get_kafka_client().cluster.request_update()
        self._get_kafka_client().poll(future=future)

    def move_offsets_to_datetime(
        self,
        *,
        consumer_group: str,
        topic: str,
        target_datetime: datetime,
    ) -> None:
        (consumer, topic_partitions) = self.__get_consumer_with_all_partitions_assigned(
            consumer_group=consumer_group,
            topic=topic,
        )

        offsets_for_date = self.__get_first_offset_after_date(
            consumer=consumer,
            topic_partitions=topic_partitions,
            target_datetime=target_datetime,
        )

        try:
            end_offsets = consumer.end_offsets(topic_partitions)

            if end_offsets is None or len(end_offsets.keys()) != len(topic_partitions):
                raise Exception(f'There was an error extracting the end offsets of the topic "{topic}"')

            for topic_partition in topic_partitions:
                offset_and_timestamp = offsets_for_date.get(topic_partition)
                if offset_and_timestamp:
                    self._logger.info(f'moving "{topic_partition}" to the offset "{offset_and_timestamp.offset}"')
                    consumer.seek(topic_partition, offset_and_timestamp.offset)
                else:
                    self._logger.info(
                        f'moving "{topic_partition}" to the end of the topic because there are no messages later than "{target_datetime}"'
                    )
                    consumer.seek(topic_partition, end_offsets[topic_partition])

            consumer.commit()
        except Exception as exception:
            consumer.close()
            raise exception

        consumer.close()

    def __get_consumer_with_all_partitions_assigned(
        self,
        consumer_group: str,
        topic: str,
    ) -> tuple[KafkaConsumer, Sequence[TopicPartition]]:
        consumer = KafkaConsumer(
            group_id=consumer_group,
            enable_auto_commit=False,
            auto_offset_reset=KafkaPythonConsumerInitialOffsetPositionTranslator.to_kafka_supported_format(
                ConsumerInitialOffsetPosition.BEGINNING
            ),
            **self._config_in_library_format,
        )

        try:
            partitions = self.get_number_of_partitions(topic)

            topic_partitions = [TopicPartition(topic=topic, partition=partition) for partition in range(partitions)]

            consumer.subscribe([topic])

            self.__force_partition_assignment(consumer)

            # We need all the partitions in order to update the offsets
            if len(consumer.assignment()) != len(topic_partitions):
                raise NotAllPartitionAssignedException(
                    topic_name=topic,
                    consumer_group=consumer_group,
                )

            # This could produce a race condition, but it is a limitation of kafka admin (we are not able to check if all the partition are assigned using the manual assignment)
            # https://github.com/dpkp/kafka-python/blob/master/kafka/consumer/group.py#L430
            consumer.unsubscribe()
            consumer.assign(topic_partitions)
            self.__force_partition_assignment(consumer)

            return (consumer, topic_partitions)
        except Exception as exception:
            consumer.close()
            raise exception

    def __get_first_offset_after_date(
        self,
        *,
        consumer: KafkaConsumer,
        topic_partitions: Sequence[TopicPartition],
        target_datetime: datetime,
    ) -> dict[TopicPartition, Optional[OffsetAndTimestamp]]:
        offset_for_times: dict[TopicPartition, Optional[int]] = {}
        timestamp_ms = int(target_datetime.timestamp() * 1000)

        for topic_partition in topic_partitions:
            offset_for_times[topic_partition] = timestamp_ms

        return cast(
            dict[TopicPartition, Optional[OffsetAndTimestamp]],
            consumer.offsets_for_times(offset_for_times),
        )

    # We are not to commit the new offset, but we need to execute a polling in order to start the partition assignment
    def __force_partition_assignment(self, consumer: KafkaConsumer) -> None:
        deadline = time.monotonic() + self.__FORCE_ASSIGNMENT_TIMEOUT_SECONDS
        while True:
            consumer.poll(max_records=1, timeout_ms=self.__FORCE_ASSIGNMENT_POLL_TIMEOUT_MS)
            if consumer.assignment() or time.monotonic() >= deadline:
                return

    def increase_topic_partitions_and_set_offset_of_related_consumer_groups_to_the_beginning_of_the_new_ones(
        self,
        *,
        topic: str,
        new_number_of_partitions: int,
        consumer_groups_to_ignore: Optional[set[str]] = None,
    ) -> None:
        self._logger.info(
            f'Increasing topic "{topic}" partitions: Verifying the new number of partitions "{new_number_of_partitions}"'
        )

        previous_partitions_number = self.get_number_of_partitions(topic)
        topic_partitions = [
            TopicPartition(topic=topic, partition=partition) for partition in range(previous_partitions_number)
        ]

        if previous_partitions_number >= new_number_of_partitions:
            raise NotValidPartitionNumberException(
                partition_number=new_number_of_partitions,
                min_partition_number=len(topic_partitions),
            )

        self._logger.info(f'Increasing topic "{topic}" partitions: Extracting related consumer groups')
        related_consumer_groups = self.__get_consumer_groups_related_to_a_topic(topic_partitions)

        if consumer_groups_to_ignore:
            consumer_groups_to_ignore_set = set[str](consumer_groups_to_ignore)
            related_consumer_groups = related_consumer_groups - consumer_groups_to_ignore_set

        self._logger.info(
            f'Increasing topic "{topic}" partitions: The following consumer groups will be updated:"{related_consumer_groups}"'
        )

        consumers_to_update: list[KafkaConsumer] = []
        new_partitions_consumer: Optional[KafkaConsumer] = None

        try:
            for consumer_group in related_consumer_groups:
                self._logger.info(
                    f'Increasing topic "{topic}" partitions: Requesting the assignment of the partitions of the group "{consumer_group}"'
                )
                (consumer_with_all_partitions, _) = self.__get_consumer_with_all_partitions_assigned(
                    consumer_group=consumer_group,
                    topic=topic,
                )
                consumers_to_update.append(consumer_with_all_partitions)

            self._logger.info(
                f'Increasing topic "{topic}" partitions: Incrementing the partition to "{new_number_of_partitions}"'
            )

            self.__increase_partitions_in_broker(topic=topic, new_number_of_partitions=new_number_of_partitions)

            new_partitions = [
                TopicPartition(
                    topic=topic,
                    partition=partition_index,
                )
                for partition_index in range(previous_partitions_number, new_number_of_partitions)
            ]

            for consumer_group in related_consumer_groups:
                self._logger.info(
                    f'Increasing topic "{topic}" partitions: Moving the offset of the consumer group "{consumer_group}" to the beginning of the new partitions'
                )
                # We need to create a new consumer because kafka-python has a limitation that does not allow to assign specific partitions to a consumer subscribed to an entire topic
                new_partitions_consumer = KafkaConsumer(
                    group_id=consumer_group,
                    enable_auto_commit=False,
                    auto_offset_reset=KafkaPythonConsumerInitialOffsetPositionTranslator.to_kafka_supported_format(
                        ConsumerInitialOffsetPosition.BEGINNING
                    ),
                    **self._config_in_library_format,
                )
                new_partitions_consumer.assign(new_partitions)
                for new_partition in new_partitions:
                    new_partitions_consumer.seek(new_partition, 0)
                new_partitions_consumer.commit()
                new_partitions_consumer.close()

            self._logger.info(f'Increasing topic "{topic}" partitions: Process complete')

        except Exception as exception:
            for consumer_with_all_partitions in consumers_to_update:
                consumer_with_all_partitions.close()

            if new_partitions_consumer is not None:
                new_partitions_consumer.close()

            self._logger.error(f'Increasing topic "{topic}" partitions: unexpected error {exception}')
            raise exception

        return

    def increase_topic_partitions(
        self,
        *,
        topic: str,
        new_number_of_partitions: int,
    ) -> None:
        previous_partitions_number = self.get_number_of_partitions(topic)

        if previous_partitions_number >= new_number_of_partitions:
            raise NotValidPartitionNumberException(
                partition_number=new_number_of_partitions,
                min_partition_number=previous_partitions_number,
            )

        self.__increase_partitions_in_broker(topic=topic, new_number_of_partitions=new_number_of_partitions)

    def __increase_partitions_in_broker(self, topic: str, new_number_of_partitions: int) -> None:
        admin = self._get_kafka_admin()
        request = CreatePartitionsRequest(
            topics=[
                CreatePartitionsRequest.CreatePartitionsTopic(
                    name=topic,
                    count=new_number_of_partitions,
                    assignments=None,
                )
            ],
            timeout_ms=self.__CREATE_PARTITIONS_TIMEOUT_MS,
            validate_only=False,
        )

        def response_errors(response: Any) -> Any:
            for result in response.results:
                yield kafka_errors.for_code(result.error_code)

        admin._manager.run(admin._send_request_to_controller, request, response_errors, True)

    def get_number_of_partitions(self, topic: str) -> int:
        consumer = KafkaConsumer(
            enable_auto_commit=False,
            auto_offset_reset=KafkaPythonConsumerInitialOffsetPositionTranslator.to_kafka_supported_format(
                ConsumerInitialOffsetPosition.BEGINNING
            ),
            **self._config_in_library_format,
        )

        try:
            partitions = consumer.partitions_for_topic(topic)
            if partitions is None or len(partitions) == 0:
                raise TopicNotFoundException(topic_name=topic)

            return len(partitions)
        finally:
            consumer.close()

    # The purpose of this function is to get all the consumer groups that are consuming from the topic
    # It is a heavy tasks because we need to get the offset of all the partitions of the topic
    def __get_consumer_groups_related_to_a_topic(self, topic_partitions: Sequence[TopicPartition]) -> set[str]:
        cluster_consumer_groups = self.get_cluster_consumer_groups()

        related_consumer_groups: set[str] = set()

        for consumer_group in cluster_consumer_groups:
            partitions_offsets = list(
                self._get_kafka_admin().list_group_offsets({consumer_group: topic_partitions})[consumer_group].values()
            )

            partitions_with_valid_offsets = [partition for partition in partitions_offsets if partition.offset != -1]

            if len(partitions_with_valid_offsets) == 0:
                continue

            related_consumer_groups.add(consumer_group)

        return related_consumer_groups

    def get_consumer_group_offsets(self, *, consumer_group: str, topic: str) -> dict[int, int]:
        self._logger.info(f'Getting consumer group offsets for group "{consumer_group}" on topic "{topic}"')

        if not self.is_topic_created(topic):
            raise TopicNotFoundException(topic_name=topic)

        cluster_consumer_groups = self.get_cluster_consumer_groups()
        if consumer_group not in cluster_consumer_groups:
            raise ConsumerGroupNotFoundException(consumer_group=consumer_group)

        partitions = self.get_number_of_partitions(topic)
        topic_partitions = [TopicPartition(topic=topic, partition=partition) for partition in range(partitions)]

        offsets_response = self._get_kafka_admin().list_group_offsets({consumer_group: topic_partitions})[
            consumer_group
        ]

        # Build the result dictionary, filtering out partitions with no committed offset (-1)
        result: dict[int, int] = {}
        for topic_partition, offset_and_metadata in offsets_response.items():
            if offset_and_metadata.offset >= 0:
                result[topic_partition.partition] = offset_and_metadata.offset

        return result
