# Python internals
from enum import StrEnum


class OrganizationMembershipRole(StrEnum):
    COLLABORATOR = "collaborator"
    MEMBER = "member"
    OWNER = "owner"

    def __str__(self) -> str:
        return str(self.value)
