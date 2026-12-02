from enum import StrEnum


class SiteProviderRefusalKind(StrEnum):
    CERTIFICATE_REFUSED = "certificate_refused"
    HELD_ELSEWHERE = "held_elsewhere"
    HOSTNAME_TAKEN = "hostname_taken"
    NAME_REFUSED = "name_refused"
    NOT_REGISTERED = "not_registered"
    SUBDOMAIN_REFUSED = "subdomain_refused"

    def __str__(self) -> str:
        return str(self.value)
