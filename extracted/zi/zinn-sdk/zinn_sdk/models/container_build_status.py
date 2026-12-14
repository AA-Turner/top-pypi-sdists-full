from enum import StrEnum


class ContainerBuildStatus(StrEnum):
    BUILDING = "building"
    FAILED = "failed"
    QUEUED = "queued"
    SUCCEEDED = "succeeded"

    def __str__(self) -> str:
        return str(self.value)
