from enum import StrEnum


class ListEgressEventsKind(StrEnum):
    PROXY_FAILED = "proxy_failed"
    RATE_LIMITED = "rate_limited"
    SUCCESS = "success"
    UPSTREAM_ERROR = "upstream_error"

    def __str__(self) -> str:
        return str(self.value)
