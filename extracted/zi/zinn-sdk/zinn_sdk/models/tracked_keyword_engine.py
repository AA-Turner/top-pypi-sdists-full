from enum import StrEnum


class TrackedKeywordEngine(StrEnum):
    BING = "bing"
    GOOGLE = "google"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
