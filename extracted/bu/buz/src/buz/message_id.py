from collections.abc import Callable
from typing import NewType
from uuid import UUID

from uuid_utils.compat import uuid7

MessageId = NewType("MessageId", str)
MessageIdGenerator = Callable[[], UUID]


def default_message_id_generator() -> UUID:
    return uuid7()


message_id_generator: MessageIdGenerator = default_message_id_generator


def set_message_id_generator(generator: MessageIdGenerator) -> None:
    global message_id_generator
    message_id_generator = generator


def reset_message_id_generator() -> None:
    global message_id_generator
    message_id_generator = default_message_id_generator


def generate_message_id() -> MessageId:
    return MessageId(str(message_id_generator()))
