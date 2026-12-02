from enum import StrEnum


class MenuSection(StrEnum):
    AGENCY = "agency"
    MARKETPLACE = "marketplace"
    RESELLER = "reseller"
    SELLER = "seller"

    def __str__(self) -> str:
        return str(self.value)
