from enum import StrEnum


class AdsWordPressHeartbeatBodyMode(StrEnum):
    BROWSER = "browser"
    ZARAZ = "zaraz"

    def __str__(self) -> str:
        return str(self.value)
