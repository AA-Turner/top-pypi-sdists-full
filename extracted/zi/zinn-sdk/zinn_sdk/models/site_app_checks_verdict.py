from enum import StrEnum


class SiteAppChecksVerdict(StrEnum):
    OK = "ok"
    RED = "red"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
