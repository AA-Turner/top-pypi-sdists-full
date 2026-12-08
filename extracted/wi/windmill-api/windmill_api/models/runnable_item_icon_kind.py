from enum import Enum


class RunnableItemIconKind(str, Enum):
    IMAGE = "image"
    LUCIDE = "lucide"

    def __str__(self) -> str:
        return str(self.value)
