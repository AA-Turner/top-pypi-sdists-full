from enum import StrEnum


class SiteStatusReason(StrEnum):
    PROVISIONING_FAILED = "provisioning_failed"
    PROVISIONING_NOT_STARTED = "provisioning_not_started"
    PROVISIONING_TIMED_OUT = "provisioning_timed_out"
    WAITING_FOR_ROOM = "waiting_for_room"

    def __str__(self) -> str:
        return str(self.value)
