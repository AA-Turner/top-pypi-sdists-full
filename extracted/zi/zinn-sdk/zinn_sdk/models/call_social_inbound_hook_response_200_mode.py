from enum import StrEnum


class CallSocialInboundHookResponse200Mode(StrEnum):
    DRAFT = "draft"
    NOW = "now"
    QUEUE = "queue"

    def __str__(self) -> str:
        return str(self.value)
