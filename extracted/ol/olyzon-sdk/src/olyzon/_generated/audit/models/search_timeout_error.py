from enum import StrEnum


class SearchTimeoutError(StrEnum):
    SEARCH_TIMEOUT = "search_timeout"

    def __str__(self) -> str:
        return str(self.value)
