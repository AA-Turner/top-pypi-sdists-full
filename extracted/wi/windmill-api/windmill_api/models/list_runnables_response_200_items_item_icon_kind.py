from enum import Enum


class ListRunnablesResponse200ItemsItemIconKind(str, Enum):
    IMAGE = "image"
    LUCIDE = "lucide"

    def __str__(self) -> str:
        return str(self.value)
