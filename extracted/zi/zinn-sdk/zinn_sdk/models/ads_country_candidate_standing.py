from enum import StrEnum


class AdsCountryCandidateStanding(StrEnum):
    EXCLUDED = "excluded"
    MONTHLY_LIMIT = "monthly_limit"
    OFF = "off"
    PROPOSED = "proposed"
    READY = "ready"
    WATCHING = "watching"

    def __str__(self) -> str:
        return str(self.value)
