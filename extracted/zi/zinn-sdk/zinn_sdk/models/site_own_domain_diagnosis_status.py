from enum import StrEnum


class SiteOwnDomainDiagnosisStatus(StrEnum):
    FOUND = "found"
    LIVE = "live"
    NO_DOMAIN = "no_domain"
    SSL = "ssl"
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)
