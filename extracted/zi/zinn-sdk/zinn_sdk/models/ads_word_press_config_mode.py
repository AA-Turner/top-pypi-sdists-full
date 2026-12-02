from enum import StrEnum


class AdsWordPressConfigMode(StrEnum):
    BROWSER = "browser"
    ZARAZ = "zaraz"

    def __str__(self) -> str:
        return str(self.value)
