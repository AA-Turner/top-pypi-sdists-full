from enum import StrEnum


class WebhookAckMode(StrEnum):
    TEST = "test"

    def __str__(self) -> str:
        return str(self.value)
