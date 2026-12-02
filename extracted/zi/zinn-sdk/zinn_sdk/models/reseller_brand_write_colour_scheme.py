from enum import StrEnum


class ResellerBrandWriteColourScheme(StrEnum):
    DARK = "dark"
    LIGHT = "light"
    SYSTEM = "system"
    VALUE_3 = ""

    def __str__(self) -> str:
        return str(self.value)
