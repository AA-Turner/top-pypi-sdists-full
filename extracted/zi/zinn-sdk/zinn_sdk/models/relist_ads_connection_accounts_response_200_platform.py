from enum import StrEnum


class RelistAdsConnectionAccountsResponse200Platform(StrEnum):
    CHATGPT = "chatgpt"
    GOOGLE = "google"
    META = "meta"
    MICROSOFT = "microsoft"
    X = "x"

    def __str__(self) -> str:
        return str(self.value)
