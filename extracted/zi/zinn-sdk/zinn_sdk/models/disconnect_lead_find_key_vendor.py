from enum import StrEnum


class DisconnectLeadFindKeyVendor(StrEnum):
    ICYPEAS = "icypeas"
    LEADMAGIC = "leadmagic"

    def __str__(self) -> str:
        return str(self.value)
