from enum import StrEnum


class SeoAutopilotSaleOfferKind(StrEnum):
    ADDON = "addon"
    BUNDLE = "bundle"
    PACKAGE = "package"
    PLAN = "plan"

    def __str__(self) -> str:
        return str(self.value)
