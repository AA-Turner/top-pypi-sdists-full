from enum import StrEnum


class SeoSiteConnectionMethod(StrEnum):
    DEVICE = "device"
    SIGNUP = "signup"

    def __str__(self) -> str:
        return str(self.value)
