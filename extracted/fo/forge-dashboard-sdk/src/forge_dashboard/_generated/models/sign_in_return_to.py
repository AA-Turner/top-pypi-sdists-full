from enum import StrEnum

class SignInReturnTo(StrEnum):
    ACCOUNT = "account"
    SETTINGS = "settings"
    SETUP = "setup"

    def __str__(self) -> str:
        return str(self.value)
