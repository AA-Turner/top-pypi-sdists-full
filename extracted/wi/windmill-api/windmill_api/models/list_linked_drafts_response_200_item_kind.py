from enum import Enum


class ListLinkedDraftsResponse200ItemKind(str, Enum):
    AGENT = "agent"
    SCRIPT = "script"

    def __str__(self) -> str:
        return str(self.value)
