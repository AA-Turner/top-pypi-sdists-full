from enum import StrEnum


class SeoAutopilotAccessPlatformPlatform(StrEnum):
    APPLE = "apple"
    GOOGLE_BUSINESS = "google_business"
    LINKEDIN = "linkedin"
    META = "meta"
    YOUTUBE = "youtube"

    def __str__(self) -> str:
        return str(self.value)
