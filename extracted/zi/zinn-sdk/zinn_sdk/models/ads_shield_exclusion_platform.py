from enum import StrEnum


class AdsShieldExclusionPlatform(StrEnum):
    AMAZON = "amazon"
    CHATGPT = "chatgpt"
    GOOGLE = "google"
    LINKEDIN = "linkedin"
    META = "meta"
    MICROSOFT = "microsoft"
    PINTEREST = "pinterest"
    TIKTOK = "tiktok"
    X = "x"

    def __str__(self) -> str:
        return str(self.value)
