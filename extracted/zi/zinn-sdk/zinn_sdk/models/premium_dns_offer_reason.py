from enum import StrEnum


class PremiumDnsOfferReason(StrEnum):
    DNS_SERVED_BY_US = "dns_served_by_us"
    NOT_REGISTERED = "not_registered"
    NO_ZONE_OF_ITS_OWN = "no_zone_of_its_own"
    REGISTERED_ELSEWHERE = "registered_elsewhere"
    REGISTRAR_LOCKS_NAMESERVERS = "registrar_locks_nameservers"
    REGISTRY_UNAVAILABLE = "registry_unavailable"

    def __str__(self) -> str:
        return str(self.value)
