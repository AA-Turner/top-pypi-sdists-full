from enum import StrEnum


class AdsAutopilotStepsItemMode(StrEnum):
    APPROVE = "approve"
    AUTO = "auto"
    OFF = "off"

    def __str__(self) -> str:
        return str(self.value)
