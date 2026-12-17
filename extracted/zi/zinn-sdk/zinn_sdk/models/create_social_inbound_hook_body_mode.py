from enum import StrEnum


class CreateSocialInboundHookBodyMode(StrEnum):
    DRAFT = "draft"
    NOW = "now"
    QUEUE = "queue"

    def __str__(self) -> str:
        return str(self.value)
