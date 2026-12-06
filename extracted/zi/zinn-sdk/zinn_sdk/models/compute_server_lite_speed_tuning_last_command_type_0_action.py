from enum import StrEnum


class ComputeServerLiteSpeedTuningLastCommandType0Action(StrEnum):
    LSWS_TUNE_APPLY = "lsws_tune_apply"
    LSWS_TUNE_ROLLBACK = "lsws_tune_rollback"

    def __str__(self) -> str:
        return str(self.value)
