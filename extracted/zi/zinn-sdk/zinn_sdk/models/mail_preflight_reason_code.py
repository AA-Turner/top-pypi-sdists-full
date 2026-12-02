from enum import StrEnum


class MailPreflightReasonCode(StrEnum):
    ALREADY_OURS = "already_ours"
    FOREIGN_MX = "foreign_mx"
    NO_NAMESERVERS = "no_nameservers"
    READY = "ready"
    ZONE_UNREADABLE = "zone_unreadable"

    def __str__(self) -> str:
        return str(self.value)
