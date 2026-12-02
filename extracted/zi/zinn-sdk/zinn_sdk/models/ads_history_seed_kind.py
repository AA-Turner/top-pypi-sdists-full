from enum import StrEnum


class AdsHistorySeedKind(StrEnum):
    ACCOUNT = "account"
    SETTING = "setting"

    def __str__(self) -> str:
        return str(self.value)
