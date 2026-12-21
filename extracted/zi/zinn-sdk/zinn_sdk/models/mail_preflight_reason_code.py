from enum import StrEnum


class MailPreflightReasonCode(StrEnum):
    ALREADY_OURS = "already_ours"
    FOREIGN_MX = "foreign_mx"
    HAS_MAIL_SERVICE = "has_mail_service"
    NO_NAMESERVERS = "no_nameservers"
    READY = "ready"
    ZONE_UNREADABLE = "zone_unreadable"

    def __str__(self) -> str:
        return str(self.value)
