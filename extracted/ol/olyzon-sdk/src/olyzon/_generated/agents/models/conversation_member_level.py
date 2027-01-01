from enum import StrEnum


class ConversationMemberLevel(StrEnum):
    READ = "read"

    def __str__(self) -> str:
        return str(self.value)
