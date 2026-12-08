from enum import Enum


class ListableAppIconKind(str, Enum):
    IMAGE = "image"
    LUCIDE = "lucide"

    def __str__(self) -> str:
        return str(self.value)
