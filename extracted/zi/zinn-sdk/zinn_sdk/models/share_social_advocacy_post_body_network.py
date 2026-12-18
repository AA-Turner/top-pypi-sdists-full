from enum import StrEnum


class ShareSocialAdvocacyPostBodyNetwork(StrEnum):
    BLUESKY = "bluesky"
    COPY = "copy"
    FACEBOOK = "facebook"
    LINKEDIN = "linkedin"
    REDDIT = "reddit"
    THREADS = "threads"
    X = "x"

    def __str__(self) -> str:
        return str(self.value)
