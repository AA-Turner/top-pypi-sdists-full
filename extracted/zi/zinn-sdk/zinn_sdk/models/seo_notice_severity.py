from enum import StrEnum


class SeoNoticeSeverity(StrEnum):
    CRITICAL = "critical"
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"

    def __str__(self) -> str:
        return str(self.value)
