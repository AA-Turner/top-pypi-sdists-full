from enum import StrEnum


class WebhookAckStatus(StrEnum):
    DUPLICATE = "duplicate"
    HANDLED = "handled"
    IGNORED = "ignored"

    def __str__(self) -> str:
        return str(self.value)
