from enum import StrEnum


class SiteVitalsSource(StrEnum):
    FIELD = "field"
    LAB = "lab"
    VALUE_2 = ""

    def __str__(self) -> str:
        return str(self.value)
