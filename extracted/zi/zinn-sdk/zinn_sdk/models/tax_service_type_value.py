from enum import StrEnum


class TaxServiceTypeValue(StrEnum):
    ELECTRONICALLY_SUPPLIED = "electronically_supplied"
    GENERAL_SERVICE = "general_service"

    def __str__(self) -> str:
        return str(self.value)
