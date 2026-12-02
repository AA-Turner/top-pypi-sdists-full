from enum import StrEnum


class AdsZarazSkippedReason(StrEnum):
    NEEDSSERVERKEY = "needsServerKey"
    NOCOMPONENT = "noComponent"
    NOIDSETTING = "noIdSetting"

    def __str__(self) -> str:
        return str(self.value)
