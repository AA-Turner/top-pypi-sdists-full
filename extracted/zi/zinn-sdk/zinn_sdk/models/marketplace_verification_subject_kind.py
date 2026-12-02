from enum import StrEnum


class MarketplaceVerificationSubjectKind(StrEnum):
    BENEFICIAL_OWNER = "beneficial_owner"
    PRIMARY = "primary"

    def __str__(self) -> str:
        return str(self.value)
