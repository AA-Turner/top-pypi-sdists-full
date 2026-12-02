from enum import StrEnum


class SeoClientOrderInputSearchConsole(StrEnum):
    DECLINED = "declined"
    GRANTED = "granted"
    NOT_GIVEN = "not_given"

    def __str__(self) -> str:
        return str(self.value)
