from enum import StrEnum


class UpdateFeeQuoteLineKind(StrEnum):
    DOMAIN_UPDATE_FEE = "domain_update_fee"

    def __str__(self) -> str:
        return str(self.value)
