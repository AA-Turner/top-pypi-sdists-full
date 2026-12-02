from enum import StrEnum


class SeoSearchAnalyticsQueryType(StrEnum):
    DISCOVER = "discover"
    GOOGLENEWS = "googleNews"
    IMAGE = "image"
    NEWS = "news"
    VIDEO = "video"
    WEB = "web"

    def __str__(self) -> str:
        return str(self.value)
