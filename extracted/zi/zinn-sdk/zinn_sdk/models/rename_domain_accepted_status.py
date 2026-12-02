from enum import StrEnum


class RenameDomainAcceptedStatus(StrEnum):
    ACCEPTED = "accepted"
    IN_PROGRESS = "in_progress"
    WAITING_FOR_DNS = "waiting_for_dns"

    def __str__(self) -> str:
        return str(self.value)
