from enum import StrEnum


class PartnerPanelInviteStatus(StrEnum):
    ALREADY_MEMBER = "already_member"
    INVITED = "invited"

    def __str__(self) -> str:
        return str(self.value)
