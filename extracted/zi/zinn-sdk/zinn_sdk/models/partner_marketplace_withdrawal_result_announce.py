from enum import StrEnum


class PartnerMarketplaceWithdrawalResultAnnounce(StrEnum):
    INLINE = "inline"
    NONE = "none"
    WORKFLOW = "workflow"

    def __str__(self) -> str:
        return str(self.value)
