from enum import StrEnum


class ProposalStatus(StrEnum):
    ACCEPTED = "accepted"
    CHANGES_REQUESTED = "changes_requested"
    COMPLETED = "completed"
    DECLINED = "declined"
    DRAFT = "draft"
    PROJECT = "project"
    SENT = "sent"
    WITHDRAWN = "withdrawn"

    def __str__(self) -> str:
        return str(self.value)
