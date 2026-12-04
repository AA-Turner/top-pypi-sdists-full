from enum import StrEnum


class SeoClientDetailSearchConsole(StrEnum):
    DECLINED = "declined"
    GRANTED = "granted"
    NOT_GIVEN = "not_given"
    VALUE_3 = ""

    def __str__(self) -> str:
        return str(self.value)
