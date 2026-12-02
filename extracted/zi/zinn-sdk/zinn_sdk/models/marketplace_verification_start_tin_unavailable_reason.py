from enum import StrEnum


class MarketplaceVerificationStartTinUnavailableReason(StrEnum):
    JURISDICTION_DOES_NOT_ISSUE = "jurisdiction_does_not_issue"
    JURISDICTION_DOES_NOT_REQUIRE = "jurisdiction_does_not_require"

    def __str__(self) -> str:
        return str(self.value)
