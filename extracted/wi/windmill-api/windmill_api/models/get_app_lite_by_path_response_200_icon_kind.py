from enum import Enum


class GetAppLiteByPathResponse200IconKind(str, Enum):
    IMAGE = "image"
    LUCIDE = "lucide"

    def __str__(self) -> str:
        return str(self.value)
