from enum import StrEnum


class ContentRunPublishPolicy(StrEnum):
    DRAFT_AND_SCHEDULE = "draft_and_schedule"
    DRAFT_ONLY = "draft_only"
    UNATTENDED = "unattended"

    def __str__(self) -> str:
        return str(self.value)
