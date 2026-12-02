from enum import StrEnum


class PartnerPanelSessionRequestNext(StrEnum):
    VALUE_0 = "/store"
    VALUE_1 = "/servers/new"
    VALUE_2 = "/billing/plan"
    VALUE_3 = "/sites/new/buy"

    def __str__(self) -> str:
        return str(self.value)
