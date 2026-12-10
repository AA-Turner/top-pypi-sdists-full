from enum import StrEnum


class ExternalShopCheckState(StrEnum):
    FAILING = "failing"
    NOT_CHECKED = "not_checked"
    OK = "ok"

    def __str__(self) -> str:
        return str(self.value)
