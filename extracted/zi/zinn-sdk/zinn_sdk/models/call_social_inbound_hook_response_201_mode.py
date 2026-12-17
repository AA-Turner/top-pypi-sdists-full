from enum import StrEnum


class CallSocialInboundHookResponse201Mode(StrEnum):
    DRAFT = "draft"
    NOW = "now"
    QUEUE = "queue"

    def __str__(self) -> str:
        return str(self.value)
