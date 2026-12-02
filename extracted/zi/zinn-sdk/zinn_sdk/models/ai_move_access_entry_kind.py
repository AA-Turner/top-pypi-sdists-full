from enum import StrEnum


class AiMoveAccessEntryKind(StrEnum):
    CPANEL = "cpanel"
    DIRECTADMIN = "directadmin"
    PLESK = "plesk"

    def __str__(self) -> str:
        return str(self.value)
