from enum import StrEnum


class BulkCdnRebalanceMovesItemReason(StrEnum):
    HEAVY_NETWORK = "heavy_network"
    SHARED_ACCOUNT = "shared_account"

    def __str__(self) -> str:
        return str(self.value)
