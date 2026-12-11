from enum import StrEnum


class SyndicationChannelOauthProvider(StrEnum):
    GOOGLE_BUSINESS = "google_business"
    LINKEDIN = "linkedin"
    META = "meta"
    PINTEREST = "pinterest"
    REDDIT = "reddit"
    TIKTOK = "tiktok"
    VALUE_8 = ""
    X = "x"
    YOUTUBE = "youtube"

    def __str__(self) -> str:
        return str(self.value)
