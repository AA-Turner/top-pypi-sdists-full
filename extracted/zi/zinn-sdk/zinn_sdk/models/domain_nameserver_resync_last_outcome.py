from enum import StrEnum


class DomainNameserverResyncLastOutcome(StrEnum):
    ALIGNED = "aligned"
    ALREADY = "already"
    BYO = "byo"
    DEFERRED = "deferred"
    FAILED = "failed"
    KEPT_DNS = "kept_dns"
    LOCKED = "locked"
    MISSING = "missing"
    NO_REGISTRAR = "no_registrar"
    NO_SITE = "no_site"
    REGISTRY_WAITING = "registry_waiting"
    UNKNOWN = "unknown"
    UPDATE_FEE_REQUIRED = "update_fee_required"
    ZONE_NOT_ANSWERING = "zone_not_answering"
    ZONE_PREPARED = "zone_prepared"

    def __str__(self) -> str:
        return str(self.value)
