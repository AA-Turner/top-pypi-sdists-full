from enum import StrEnum


class ConnectLeadFindKeyVendor(StrEnum):
    ICYPEAS = "icypeas"
    LEADMAGIC = "leadmagic"

    def __str__(self) -> str:
        return str(self.value)
