from enum import StrEnum


class ProjectKind(StrEnum):
    PRIVATE = "private"
    PROJECT = "project"
    ROOT = "root"
    TEAM = "team"

    def __str__(self) -> str:
        return str(self.value)
