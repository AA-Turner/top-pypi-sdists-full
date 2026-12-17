from enum import StrEnum


class PartnerSiteFixRunStatus(StrEnum):
    APPLIED = "applied"
    DONE = "done"
    HELD = "held"
    PENDING = "pending"
    PLANNED = "planned"
    ROLLED_BACK = "rolled_back"
    RUNNING = "running"

    def __str__(self) -> str:
        return str(self.value)
