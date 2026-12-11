from enum import StrEnum


class SeoAutopilotBrandIntakeInputCompanyType(StrEnum):
    CORPORATION = "corporation"
    LIMITED_COMPANY = "limited_company"
    LLC = "llc"
    NON_PROFIT = "non_profit"
    OTHER = "other"
    PARTNERSHIP = "partnership"
    SOLE_TRADER = "sole_trader"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
