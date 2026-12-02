from enum import StrEnum


class ResellerBrandWriteFontSource(StrEnum):
    CATALOGUE = "catalogue"
    GOOGLE = "google"
    VALUE_2 = ""

    def __str__(self) -> str:
        return str(self.value)
