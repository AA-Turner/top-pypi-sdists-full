from enum import StrEnum


class AdsSignalValueKind(StrEnum):
    ACTIVATION = "activation"
    SIGNUP = "signup"

    def __str__(self) -> str:
        return str(self.value)
