from enum import StrEnum


class AdminHostileSignalCode(StrEnum):
    BURST_404 = "burst_404"
    BURST_ADMIN_403 = "burst_admin_403"
    BURST_WRITE_ERRORS = "burst_write_errors"
    SAME_ACTOR = "same_actor"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
