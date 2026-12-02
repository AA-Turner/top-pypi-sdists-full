from enum import StrEnum


class AssistantRole(StrEnum):
    ASSISTANT = "assistant"
    CUSTOMER = "customer"

    def __str__(self) -> str:
        return str(self.value)
