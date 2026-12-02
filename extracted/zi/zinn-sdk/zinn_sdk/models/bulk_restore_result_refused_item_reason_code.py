from enum import StrEnum


class BulkRestoreResultRefusedItemReasonCode(StrEnum):
    ABUSE_HOLD = "abuse_hold"
    ALREADY_RESTORED = "already_restored"
    DOMAIN_IN_USE = "domain_in_use"
    NOT_IN_GOOD_STANDING = "not_in_good_standing"
    NO_BACKUP = "no_backup"
    NO_SERVER = "no_server"
    ORG_CLOSED = "org_closed"
    PURGED = "purged"
    UNAVAILABLE = "unavailable"

    def __str__(self) -> str:
        return str(self.value)
