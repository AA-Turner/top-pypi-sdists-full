from enum import StrEnum


class EmailMarketingFlowStepWriteTemplate(StrEnum):
    BASIC = "basic"
    RAW = "raw"

    def __str__(self) -> str:
        return str(self.value)
