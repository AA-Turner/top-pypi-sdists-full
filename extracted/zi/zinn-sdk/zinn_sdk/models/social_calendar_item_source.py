from enum import StrEnum


class SocialCalendarItemSource(StrEnum):
    AI = "ai"
    API = "api"
    BULK = "bulk"
    CONTENT_POST = "content_post"
    MANUAL = "manual"
    MCP = "mcp"
    RSS = "rss"
    WORDPRESS = "wordpress"

    def __str__(self) -> str:
        return str(self.value)
