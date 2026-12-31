from enum import StrEnum


class AdsSocialAccountsItemPlatform(StrEnum):
    LINKEDIN = "linkedin"
    META = "meta"
    PINTEREST = "pinterest"
    TIKTOK = "tiktok"
    X = "x"

    def __str__(self) -> str:
        return str(self.value)
