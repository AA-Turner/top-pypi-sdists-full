from enum import StrEnum


class AdsRuleMode(StrEnum):
    APPROVE = "approve"
    AUTO = "auto"

    def __str__(self) -> str:
        return str(self.value)
