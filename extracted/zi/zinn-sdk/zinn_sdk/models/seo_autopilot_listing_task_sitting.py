from enum import StrEnum


class SeoAutopilotListingTaskSitting(StrEnum):
    APPLE = "apple"
    GOOGLE = "google"
    LINKEDIN = "linkedin"
    META = "meta"
    MICROSOFT = "microsoft"
    OTHER = "other"
    PHONE = "phone"
    POSTCARD_VIDEO = "postcard_video"

    def __str__(self) -> str:
        return str(self.value)
