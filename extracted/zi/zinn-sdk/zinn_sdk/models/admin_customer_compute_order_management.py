from enum import StrEnum


class AdminCustomerComputeOrderManagement(StrEnum):
    BARE = "bare"
    PANEL = "panel"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
