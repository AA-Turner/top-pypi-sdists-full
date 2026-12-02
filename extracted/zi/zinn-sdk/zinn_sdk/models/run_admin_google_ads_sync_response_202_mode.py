from enum import StrEnum


class RunAdminGoogleAdsSyncResponse202Mode(StrEnum):
    LIVE = "live"
    OFF = "off"
    VALIDATE = "validate"

    def __str__(self) -> str:
        return str(self.value)
