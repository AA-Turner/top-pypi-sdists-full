from enum import StrEnum


class SiteDnsChoiceRegistrarScopedItemReason(StrEnum):
    REGISTERED_IN_YOUR_ACCOUNT = "registered_in_your_account"

    def __str__(self) -> str:
        return str(self.value)
