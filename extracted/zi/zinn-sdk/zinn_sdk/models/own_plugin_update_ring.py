from enum import StrEnum


class OwnPluginUpdateRing(StrEnum):
    CANARY = "canary"
    CUSTOMER = "customer"

    def __str__(self) -> str:
        return str(self.value)
