from enum import StrEnum


class LaunchWithdrawEffect(StrEnum):
    COUNTS = "counts"
    COUNTS_AND_WAITS = "counts_and_waits"
    FREE = "free"
    NOT_POSSIBLE = "not_possible"

    def __str__(self) -> str:
        return str(self.value)
