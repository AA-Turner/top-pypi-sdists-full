from enum import StrEnum


class AdsWordPressPathHealthStatus(StrEnum):
    OK = "ok"
    SHORT = "short"
    TOOFEW = "tooFew"

    def __str__(self) -> str:
        return str(self.value)
