from enum import Enum


class GetAppEmbedTokenByCustomPathResponse200IconKind(str, Enum):
    IMAGE = "image"
    LUCIDE = "lucide"

    def __str__(self) -> str:
        return str(self.value)
