from enum import StrEnum


class SiteSecretsState(StrEnum):
    FAILED = "failed"
    IDLE = "idle"
    RUNNING = "running"

    def __str__(self) -> str:
        return str(self.value)
