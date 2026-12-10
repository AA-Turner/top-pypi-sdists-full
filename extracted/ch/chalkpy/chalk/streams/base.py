from __future__ import annotations

import json
from typing import Any, ClassVar, Optional

from chalk.utils.collections import FrozenOrderedSet
from chalk.utils.pydanticutil.sdk import USE_PYDANTIC_V2


class StreamSource:
    """Base class for all stream sources generated from `@stream`."""

    registry: ClassVar[list[StreamSource]] = []
    name: Optional[str]

    def _config_to_json(self) -> Any:
        return self.config_to_json()  # for backcompat

    def config_to_json(self) -> str:
        raise NotImplementedError()

    def config_to_dict(self) -> dict:
        return json.loads(self.config_to_json())

    def _written_option_names(self) -> Optional[FrozenOrderedSet[str]]:
        """The options the caller wrote, or None when unknown, in which case every option is exported."""
        return None

    def _recreate_integration_variables(self) -> dict[str, str]:
        raise NotImplementedError()

    @property
    def streaming_type(self) -> str:
        """e.g. 'kafka' or 'kinesis' or 'pubsub'"""
        raise NotImplementedError()

    @property
    def dlq_name(self) -> str | None:
        """
        Identifier for the dead-letter queue (DLQ) for the stream.
        If not specified, failed messages will be dropped.
        Stream name for Kinesis, topic name for Kafka, subscription id for PubSub.
        """
        raise NotImplementedError()

    @property
    def stream_or_topic_name(self) -> str:
        """
        Identifier for the stream to consume.
        Stream name for Kinesis, topic name for Kafka, subscription id for PubSub
        """
        raise NotImplementedError()

    def supports_message_headers(self) -> bool:
        return False


def written_options(**values: Any) -> FrozenOrderedSet[str]:
    """The options a stream source's caller wrote. The constructors fill a falsy option from its
    integration variable, so only a truthy value is the caller's own."""
    return FrozenOrderedSet(option for option, value in values.items() if value)


class WrittenOptionsEquality:
    """Keeps a pydantic stream source's equality to its configuration.

    The written options are a private attribute, which native Pydantic 2 models compare in `__eq__`;
    they record how a source was constructed, not what it configures. Pydantic 1 models already
    ignore private attributes. Pydantic keeps generating the field-based hash.
    """

    if USE_PYDANTIC_V2:

        def __eq__(self, other: object) -> bool:
            if type(self) is not type(other):
                return NotImplemented
            return self.__dict__ == other.__dict__
