from enum import StrEnum


class UptimeMonitorCreateHttpMethod(StrEnum):
    GET = "GET"
    HEAD = "HEAD"
    PATCH = "PATCH"
    POST = "POST"
    PUT = "PUT"

    def __str__(self) -> str:
        return str(self.value)
