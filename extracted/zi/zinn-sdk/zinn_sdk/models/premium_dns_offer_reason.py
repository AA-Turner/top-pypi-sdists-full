from enum import StrEnum


class PremiumDnsOfferReason(StrEnum):
    NOT_REGISTERED = "not_registered"
    NO_ZONE_OF_ITS_OWN = "no_zone_of_its_own"
    REGISTRAR_LOCKS_NAMESERVERS = "registrar_locks_nameservers"
    REGISTRY_UNAVAILABLE = "registry_unavailable"

    def __str__(self) -> str:
        return str(self.value)
