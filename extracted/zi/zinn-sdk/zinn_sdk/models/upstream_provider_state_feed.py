from enum import StrEnum


class UpstreamProviderStateFeed(StrEnum):
    HTML = "html"
    JSON = "json"
    NONE = "none"
    RSS = "rss"
    STATUSPAGE = "statuspage"

    def __str__(self) -> str:
        return str(self.value)
