from enum import Enum


class CreateAppRawSourceJsonBodyIconKind(str, Enum):
    IMAGE = "image"
    LUCIDE = "lucide"

    def __str__(self) -> str:
        return str(self.value)
