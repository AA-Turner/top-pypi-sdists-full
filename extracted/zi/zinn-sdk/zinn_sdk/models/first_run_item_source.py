from enum import StrEnum


class FirstRunItemSource(StrEnum):
    ADDON = "addon"
    SIGNUP = "signup"
    SUBSCRIPTION = "subscription"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)
