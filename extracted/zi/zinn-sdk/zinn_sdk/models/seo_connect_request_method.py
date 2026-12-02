from enum import StrEnum


class SeoConnectRequestMethod(StrEnum):
    DEVICE = "device"
    SIGNUP = "signup"

    def __str__(self) -> str:
        return str(self.value)
