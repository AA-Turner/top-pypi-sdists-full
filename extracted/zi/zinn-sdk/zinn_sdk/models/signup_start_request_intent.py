from enum import StrEnum


class SignupStartRequestIntent(StrEnum):
    REGISTER = "register"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)
