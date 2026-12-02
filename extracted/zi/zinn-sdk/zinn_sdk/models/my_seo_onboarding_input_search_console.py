from enum import StrEnum


class MySeoOnboardingInputSearchConsole(StrEnum):
    DECLINED = "declined"
    GRANTED = "granted"
    NOT_GIVEN = "not_given"

    def __str__(self) -> str:
        return str(self.value)
