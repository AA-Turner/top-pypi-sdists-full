from enum import StrEnum


class RunAdsTrackingCheckBodyRecoveryMode(StrEnum):
    VALIDATE = "validate"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
