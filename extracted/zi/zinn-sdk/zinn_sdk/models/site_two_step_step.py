from enum import StrEnum


class SiteTwoStepStep(StrEnum):
    IDLE = "idle"
    QUEUED = "queued"
    SITE = "site"

    def __str__(self) -> str:
        return str(self.value)
