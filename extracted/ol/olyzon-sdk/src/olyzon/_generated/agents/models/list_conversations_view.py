from enum import StrEnum


class ListConversationsView(StrEnum):
    MINE = "mine"
    SHARED = "shared"

    def __str__(self) -> str:
        return str(self.value)
