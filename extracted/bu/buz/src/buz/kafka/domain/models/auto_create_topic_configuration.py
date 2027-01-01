from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from buz.kafka.domain.models.create_kafka_topic import CreateKafkaTopic

AUTO_CREATE_TOPIC_DEFAULT_CONFIGS: dict[str, Any] = {"message.timestamp.type": "LogAppendTime"}


@dataclass(frozen=True)
class AutoCreateTopicConfiguration:
    partitions: int
    replication_factor: int
    configs: dict[str, Any]

    def to_create_kafka_topic(self, name: str) -> CreateKafkaTopic:
        return CreateKafkaTopic(
            name=name,
            partitions=self.partitions,
            replication_factor=self.replication_factor,
            configs={**AUTO_CREATE_TOPIC_DEFAULT_CONFIGS, **self.configs},
        )
