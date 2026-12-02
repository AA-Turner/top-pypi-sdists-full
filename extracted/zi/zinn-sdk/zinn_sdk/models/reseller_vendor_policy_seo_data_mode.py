from enum import StrEnum


class ResellerVendorPolicySeoDataMode(StrEnum):
    OWN_KEYS = "own_keys"
    PLATFORM_POOL = "platform_pool"

    def __str__(self) -> str:
        return str(self.value)
