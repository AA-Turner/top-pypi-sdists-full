from enum import StrEnum


class TrackedKeywordDevice(StrEnum):
    DESKTOP = "desktop"
    MOBILE = "mobile"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
