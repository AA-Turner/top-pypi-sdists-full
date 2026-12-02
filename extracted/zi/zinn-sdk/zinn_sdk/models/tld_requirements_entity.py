from enum import StrEnum


class TldRequirementsEntity(StrEnum):
    ANY = "any"
    COMPANY = "company"
    INDIVIDUAL = "individual"

    def __str__(self) -> str:
        return str(self.value)
