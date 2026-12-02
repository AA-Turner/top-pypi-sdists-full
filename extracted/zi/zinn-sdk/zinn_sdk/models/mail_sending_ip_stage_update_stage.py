from enum import StrEnum


class MailSendingIpStageUpdateStage(StrEnum):
    COLD = "cold"
    HELD = "held"
    WARM = "warm"
    WARMING = "warming"

    def __str__(self) -> str:
        return str(self.value)
