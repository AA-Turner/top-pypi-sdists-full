from enum import StrEnum


class SiteShopCheckoutCheckState(StrEnum):
    FAILING = "failing"
    NOT_APPLICABLE = "not_applicable"
    NOT_CHECKED = "not_checked"
    OK = "ok"

    def __str__(self) -> str:
        return str(self.value)
