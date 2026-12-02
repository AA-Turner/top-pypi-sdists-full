from enum import StrEnum


class ListPublicTldPricingCategory(StrEnum):
    CCTLD = "cctld"
    GTLD = "gtld"
    NEW_GTLD = "new_gtld"
    SPONSORED = "sponsored"

    def __str__(self) -> str:
        return str(self.value)
