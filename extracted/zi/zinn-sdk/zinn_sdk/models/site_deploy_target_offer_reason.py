from enum import StrEnum


class SiteDeployTargetOfferReason(StrEnum):
    NOT_SELECTABLE = "not_selectable"
    NO_ALLOWANCE = "no_allowance"
    NO_CONNECTION = "no_connection"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
