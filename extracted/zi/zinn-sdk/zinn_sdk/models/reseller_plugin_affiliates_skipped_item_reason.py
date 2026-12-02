from enum import StrEnum


class ResellerPluginAffiliatesSkippedItemReason(StrEnum):
    NO_KEYS = "no_keys"

    def __str__(self) -> str:
        return str(self.value)
