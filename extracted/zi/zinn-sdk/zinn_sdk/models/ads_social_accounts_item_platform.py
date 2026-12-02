from enum import StrEnum


class AdsSocialAccountsItemPlatform(StrEnum):
    META = "meta"
    PINTEREST = "pinterest"
    TIKTOK = "tiktok"
    X = "x"

    def __str__(self) -> str:
        return str(self.value)
