from __future__ import annotations

import time
from logging import Logger
from typing import Optional

from kafka import KafkaConsumer, KafkaProducer
from kafka.admin import NewTopic
from kafka.coordinator.assignors.range import RangePartitionAssignor
from kafka.errors import TopicAlreadyExistsError

from buz.kafka.domain.models.kafka_poll_record import KafkaPollRecord
from buz.kafka.domain.models.consumer_initial_offset_position import ConsumerInitialOffsetPosition
from buz.kafka.domain.models.kafka_connection_config import KafkaConnectionConfig
from buz.kafka.domain.services.kafka_admin_test_client import (
    DEFAULT_NUMBER_OF_MESSAGES_TO_POLL,
    KafkaAdminTestClient,
)
from buz.kafka.infrastructure.kafka_python.kafka_python_admin_client import KafkaPythonAdminClient
from buz.kafka.infrastructure.kafka_python.translators.consumer_initial_offset_position_translator import (
    KafkaPythonConsumerInitialOffsetPositionTranslator,
)


CONSUMER_POLL_TIMEOUT_MS = 1000
GET_MESSAGES_MAX_WAIT_SECONDS = 10.0


class KafkaPythonAdminTestClient(KafkaPythonAdminClient, KafkaAdminTestClient):
    def __init__(
        self,
        *,
        logger: Logger,
        connection_config: KafkaConnectionConfig,
    ):
        super().__init__(
            connection_config=connection_config,
            logger=logger,
        )

    def send_message_to_topic(
        self,
        *,
        topic: str,
        message: bytes,
        headers: Optional[list[tuple[str, bytes]]] = None,
        partition_key: Optional[str] = None,
        partition_number: Optional[int] = None,
    ) -> None:
        producer = KafkaProducer(**self._config_in_library_format)

        producer.send(
            topic=topic,
            value=message,
            headers=headers,
            key=partition_key,
            partition=partition_number,
        )
        producer.flush()
        producer.close()

    def get_messages_from_topic(
        self,
        *,
        topic: str,
        consumer_group: Optional[str] = None,
        max_number_of_messages_to_polling: int = DEFAULT_NUMBER_OF_MESSAGES_TO_POLL,
        offset: ConsumerInitialOffsetPosition = ConsumerInitialOffsetPosition.BEGINNING,
    ) -> list[KafkaPollRecord]:
        consumer = KafkaConsumer(
            **self._config_in_library_format,
            group_id=consumer_group,
            enable_auto_commit=True,
            auto_offset_reset=KafkaPythonConsumerInitialOffsetPositionTranslator.to_kafka_supported_format(offset),
            partition_assignment_strategy=(RangePartitionAssignor,),
        )

        consumer.subscribe(topics=[topic])

        try:
            topic_records: list[KafkaPollRecord] = []
            deadline = time.monotonic() + GET_MESSAGES_MAX_WAIT_SECONDS
            while True:
                poll_result = consumer.poll(
                    timeout_ms=CONSUMER_POLL_TIMEOUT_MS,
                    max_records=max_number_of_messages_to_polling,
                )
                for partition_records in poll_result.values():
                    topic_records.extend(partition_records)

                if topic_records or time.monotonic() >= deadline:
                    return topic_records[:max_number_of_messages_to_polling]
        finally:
            consumer.close()

    def delete_all_resources(
        self,
    ) -> None:
        topics = self.get_topics()
        self.delete_topics(topics=topics)
        self.delete_subscription_groups(subscription_groups=self.get_cluster_consumer_groups())
        self._wait_for_cluster_update()
        self.__wait_until_topics_are_recreatable(topics)

    def __wait_until_topics_are_recreatable(self, topic_names: set[str]) -> None:
        pending = set(topic_names)
        deadline = time.monotonic() + 60
        while pending and time.monotonic() < deadline:
            for topic_name in list(pending):
                try:
                    self._get_kafka_admin().create_topics(
                        new_topics=[NewTopic(name=topic_name, num_partitions=1, replication_factor=1)],
                        validate_only=True,
                    )
                    pending.discard(topic_name)
                except TopicAlreadyExistsError:
                    pass
            if pending:
                time.sleep(0.1)

        if pending:
            raise TimeoutError(f"Timed out waiting for topics to become recreatable after deletion: {sorted(pending)}")
