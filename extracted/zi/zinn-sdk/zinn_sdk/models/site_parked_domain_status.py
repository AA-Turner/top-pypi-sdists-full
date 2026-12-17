from enum import StrEnum


class SiteParkedDomainStatus(StrEnum):
    ACTIVE = "active"
    DOMAIN_CHANGE = "domain_change"
    FAILED = "failed"
    QUEUED = "queued"
    REMOVING = "removing"
    RUNNING = "running"

    def __str__(self) -> str:
        return str(self.value)
