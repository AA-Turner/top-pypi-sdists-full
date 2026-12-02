from enum import StrEnum


class EmailMarketingFlowStepTemplate(StrEnum):
    BASIC = "basic"
    RAW = "raw"

    def __str__(self) -> str:
        return str(self.value)
