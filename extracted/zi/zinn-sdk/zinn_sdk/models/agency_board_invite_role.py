from enum import StrEnum


class AgencyBoardInviteRole(StrEnum):
    CLIENT = "client"
    MANAGER = "manager"
    MEMBER = "member"
    VIEWER = "viewer"

    def __str__(self) -> str:
        return str(self.value)
