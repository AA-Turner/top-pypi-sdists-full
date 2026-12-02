from enum import StrEnum


class SiteMetricsSslStatus(StrEnum):
    ACTIVE = "active"
    NONE = "none"
    PENDING = "pending"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
