from enum import StrEnum


class SiteCollaboratorRole(StrEnum):
    EDITOR = "editor"
    MANAGER = "manager"
    VIEWER = "viewer"

    def __str__(self) -> str:
        return str(self.value)
