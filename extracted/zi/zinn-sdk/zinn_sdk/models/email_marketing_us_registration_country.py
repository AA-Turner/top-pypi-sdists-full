from enum import StrEnum


class EmailMarketingUsRegistrationCountry(StrEnum):
    US = "US"

    def __str__(self) -> str:
        return str(self.value)
