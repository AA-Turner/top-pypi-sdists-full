from enum import StrEnum


class DomainNameserverResyncLastTrigger(StrEnum):
    AUTHORITY_MOVED = "authority_moved"
    CDN_CHANGED = "cdn_changed"
    DNS_PROVIDER_CHANGED = "dns_provider_changed"
    MANUAL = "manual"
    PLAN_CHANGED = "plan_changed"
    REGISTRAR_CONNECTED = "registrar_connected"
    REGISTRATION = "registration"
    SITE_MOVED = "site_moved"
    SITE_PROVISIONED = "site_provisioned"
    SITE_RENAMED = "site_renamed"
    SITE_TRANSFERRED = "site_transferred"
    TRANSFER_IN = "transfer_in"

    def __str__(self) -> str:
        return str(self.value)
