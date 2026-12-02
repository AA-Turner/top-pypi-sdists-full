from enum import StrEnum


class BuildMode(StrEnum):
    CI = "ci"
    PUBLISH = "publish"

    def __str__(self) -> str:
        return str(self.value)
