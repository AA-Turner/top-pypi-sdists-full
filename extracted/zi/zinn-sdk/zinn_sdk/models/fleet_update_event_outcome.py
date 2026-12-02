from enum import StrEnum


class FleetUpdateEventOutcome(StrEnum):
    APPLIED = "applied"
    FAILED = "failed"
    PROPOSED = "proposed"
    REFUSED = "refused"
    ROLLED_BACK = "rolled_back"

    def __str__(self) -> str:
        return str(self.value)
