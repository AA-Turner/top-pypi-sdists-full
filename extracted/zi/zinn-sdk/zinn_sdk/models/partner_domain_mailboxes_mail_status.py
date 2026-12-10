from enum import StrEnum


class PartnerDomainMailboxesMailStatus(StrEnum):
    ACTIVE = "active"
    FAILED = "failed"
    PENDING_DOMAIN = "pending_domain"
    PROVISIONING = "provisioning"

    def __str__(self) -> str:
        return str(self.value)
