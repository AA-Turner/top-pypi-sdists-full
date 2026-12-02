from enum import StrEnum


class ListStaffAssistantConversationsEscalated(StrEnum):
    TRUE = "true"

    def __str__(self) -> str:
        return str(self.value)
