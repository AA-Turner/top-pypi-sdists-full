from enum import StrEnum


class DeletedSiteReasonCode(StrEnum):
    ABUSE_HOLD = "abuse_hold"
    ALREADY_RESTORED = "already_restored"
    DOMAIN_IN_USE = "domain_in_use"
    NO_BACKUP = "no_backup"
    NO_SERVER = "no_server"
    ORG_CLOSED = "org_closed"
    PURGED = "purged"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
