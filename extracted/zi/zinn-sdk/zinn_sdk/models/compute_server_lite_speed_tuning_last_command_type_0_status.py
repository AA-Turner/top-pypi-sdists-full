from enum import StrEnum


class ComputeServerLiteSpeedTuningLastCommandType0Status(StrEnum):
    CLAIMED = "claimed"
    FAILED = "failed"
    PENDING = "pending"
    SUCCEEDED = "succeeded"

    def __str__(self) -> str:
        return str(self.value)
