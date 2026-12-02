from enum import StrEnum


class AiProductSubscriptionStatus(StrEnum):
    ACTIVE = "active"
    STOPPED = "stopped"

    def __str__(self) -> str:
        return str(self.value)
