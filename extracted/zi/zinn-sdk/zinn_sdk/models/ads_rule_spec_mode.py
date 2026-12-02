from enum import StrEnum


class AdsRuleSpecMode(StrEnum):
    APPROVE = "approve"
    AUTO = "auto"

    def __str__(self) -> str:
        return str(self.value)
