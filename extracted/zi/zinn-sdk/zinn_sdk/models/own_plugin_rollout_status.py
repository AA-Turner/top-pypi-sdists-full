from enum import StrEnum


class OwnPluginRolloutStatus(StrEnum):
    COMPLETE = "complete"
    HALTED = "halted"
    ROLLING_OUT = "rolling_out"
    SUPERSEDED = "superseded"

    def __str__(self) -> str:
        return str(self.value)
