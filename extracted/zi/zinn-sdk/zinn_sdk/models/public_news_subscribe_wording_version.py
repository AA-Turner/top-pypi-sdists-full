from enum import StrEnum


class PublicNewsSubscribeWordingVersion(StrEnum):
    NEWS_V1 = "news-v1"

    def __str__(self) -> str:
        return str(self.value)
