from enum import StrEnum


class SyndicationChannelOauthProvider(StrEnum):
    GOOGLE_BUSINESS = "google_business"
    LINKEDIN = "linkedin"
    META = "meta"
    PINTEREST = "pinterest"
    REDDIT = "reddit"
    THREADS = "threads"
    TIKTOK = "tiktok"
    VALUE_9 = ""
    X = "x"
    YOUTUBE = "youtube"

    def __str__(self) -> str:
        return str(self.value)
