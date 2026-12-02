from enum import StrEnum


class HolderVerificationStaffSource(StrEnum):
    REGISTRAR_NOTICE = "registrar_notice"
    REGISTRAR_POLL = "registrar_poll"
    STAFF = "staff"

    def __str__(self) -> str:
        return str(self.value)
