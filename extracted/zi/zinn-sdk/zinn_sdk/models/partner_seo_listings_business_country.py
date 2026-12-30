from enum import StrEnum


class PartnerSeoListingsBusinessCountry(StrEnum):
    AUS = "AUS"
    CAN = "CAN"
    GBR = "GBR"
    IRL = "IRL"
    NZL = "NZL"
    USA = "USA"

    def __str__(self) -> str:
        return str(self.value)
