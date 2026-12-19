from enum import Enum


class ListLinkedDraftsJsonBodyFlowValueNotesItemType(str, Enum):
    FREE = "free"
    GROUP = "group"

    def __str__(self) -> str:
        return str(self.value)
