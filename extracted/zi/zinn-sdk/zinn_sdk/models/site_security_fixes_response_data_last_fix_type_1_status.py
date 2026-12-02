from enum import StrEnum


class SiteSecurityFixesResponseDataLastFixType1Status(StrEnum):
    APPLIED = "applied"
    FAILED = "failed"
    HELD = "held"
    QUEUED = "queued"
    RUNNING = "running"

    def __str__(self) -> str:
        return str(self.value)
