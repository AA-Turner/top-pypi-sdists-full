from enum import StrEnum


class SiteMakerPublicationStatus(StrEnum):
    BACKING_UP = "backing_up"
    CANCELLED = "cancelled"
    FAILED = "failed"
    HELD = "held"
    PLANNED = "planned"
    PUBLISHED = "published"
    RUNNING = "running"

    def __str__(self) -> str:
        return str(self.value)
