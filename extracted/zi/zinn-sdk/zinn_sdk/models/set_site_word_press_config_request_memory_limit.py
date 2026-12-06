from enum import StrEnum


class SetSiteWordPressConfigRequestMemoryLimit(StrEnum):
    VALUE_0 = ""
    VALUE_1 = "64M"
    VALUE_2 = "128M"
    VALUE_3 = "256M"
    VALUE_4 = "512M"

    def __str__(self) -> str:
        return str(self.value)
