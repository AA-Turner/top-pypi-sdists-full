from enum import StrEnum


class UpdateAdsMerchantFeedBodyMode(StrEnum):
    OFF = "off"
    SUGGEST = "suggest"

    def __str__(self) -> str:
        return str(self.value)
