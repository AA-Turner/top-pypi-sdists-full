from enum import StrEnum


class OrgMemberRemovalBlock(StrEnum):
    LAST_OWNER = "last_owner"
    MORE_PRIVILEGED = "more_privileged"

    def __str__(self) -> str:
        return str(self.value)
