from enum import StrEnum


class TaxServiceType(StrEnum):
    ADVERTISING_SERVICE = "advertising_service"
    ELECTRONICALLY_SUPPLIED = "electronically_supplied"
    GENERAL_SERVICE = "general_service"

    def __str__(self) -> str:
        return str(self.value)
