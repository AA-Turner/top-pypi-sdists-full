from enum import StrEnum


class ServerCollaboratorCreateRole(StrEnum):
    MANAGER = "manager"
    OPERATOR = "operator"
    VIEWER = "viewer"

    def __str__(self) -> str:
        return str(self.value)
