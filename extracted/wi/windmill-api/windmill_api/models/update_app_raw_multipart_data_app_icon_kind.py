from enum import Enum


class UpdateAppRawMultipartDataAppIconKind(str, Enum):
    IMAGE = "image"
    LUCIDE = "lucide"

    def __str__(self) -> str:
        return str(self.value)
