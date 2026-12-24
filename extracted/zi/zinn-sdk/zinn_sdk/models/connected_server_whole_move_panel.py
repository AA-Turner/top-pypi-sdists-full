from enum import StrEnum


class ConnectedServerWholeMovePanel(StrEnum):
    CPANEL = "cpanel"
    PLESK = "plesk"

    def __str__(self) -> str:
        return str(self.value)
