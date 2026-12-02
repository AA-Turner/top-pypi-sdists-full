from enum import StrEnum


class ResellerVendorPolicyWriteSeoDataMode(StrEnum):
    OWN_KEYS = "own_keys"
    PLATFORM_POOL = "platform_pool"

    def __str__(self) -> str:
        return str(self.value)
