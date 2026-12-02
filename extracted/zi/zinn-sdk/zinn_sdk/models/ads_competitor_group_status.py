from enum import StrEnum


class AdsCompetitorGroupStatus(StrEnum):
    APPLIED = "applied"
    FAILED = "failed"
    OFF = "off"
    PROPOSED = "proposed"
    REFUSED = "refused"
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)
