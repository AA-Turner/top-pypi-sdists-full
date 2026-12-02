from enum import StrEnum


class MySeoOnboardingContactMethod(StrEnum):
    EMAIL = "email"
    TELEGRAM = "telegram"

    def __str__(self) -> str:
        return str(self.value)
