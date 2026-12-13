from enum import StrEnum


class SyndicationOAuthCallbackProvider(StrEnum):
    GOOGLE_BUSINESS = "google_business"
    LINKEDIN = "linkedin"
    META = "meta"
    PINTEREST = "pinterest"
    REDDIT = "reddit"
    THREADS = "threads"
    TIKTOK = "tiktok"
    X = "x"
    YOUTUBE = "youtube"

    def __str__(self) -> str:
        return str(self.value)
