from enum import StrEnum


class SeoAutopilotSaleOfferKind(StrEnum):
    PACKAGE = "package"
    PLAN = "plan"

    def __str__(self) -> str:
        return str(self.value)
