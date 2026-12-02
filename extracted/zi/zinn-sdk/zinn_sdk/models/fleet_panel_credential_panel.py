from enum import StrEnum


class FleetPanelCredentialPanel(StrEnum):
    FILEMANAGER = "filemanager"
    IMUNIFY = "imunify"
    LITESPEED = "litespeed"
    PHPMYADMIN = "phpmyadmin"

    def __str__(self) -> str:
        return str(self.value)
