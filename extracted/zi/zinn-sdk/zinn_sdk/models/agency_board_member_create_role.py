from enum import StrEnum


class AgencyBoardMemberCreateRole(StrEnum):
    CLIENT = "client"
    MANAGER = "manager"
    MEMBER = "member"

    def __str__(self) -> str:
        return str(self.value)
