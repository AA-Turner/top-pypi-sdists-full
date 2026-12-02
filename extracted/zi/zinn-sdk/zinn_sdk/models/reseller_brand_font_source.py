from enum import StrEnum


class ResellerBrandFontSource(StrEnum):
    CATALOGUE = "catalogue"
    GOOGLE = "google"
    VALUE_2 = ""

    def __str__(self) -> str:
        return str(self.value)
