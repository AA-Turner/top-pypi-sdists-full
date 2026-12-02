from enum import StrEnum


class SiteOwnDomainDiagnosisProblem(StrEnum):
    NAMESERVERS_NOT_CHANGED = "nameservers_not_changed"
    NOT_REGISTERED = "not_registered"
    NO_DOMAIN = "no_domain"
    POINTED_ELSEWHERE = "pointed_elsewhere"
    PROPAGATING = "propagating"
    RECORD_MISSING = "record_missing"
    SSL_PENDING = "ssl_pending"
    VALUE_0 = ""
    ZONE_EXPIRED = "zone_expired"

    def __str__(self) -> str:
        return str(self.value)
