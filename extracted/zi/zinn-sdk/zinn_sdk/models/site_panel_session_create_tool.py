from enum import StrEnum


class SitePanelSessionCreateTool(StrEnum):
    FILEMANAGER = "filemanager"
    PHPMYADMIN = "phpmyadmin"
    WEB_IDE = "web_ide"

    def __str__(self) -> str:
        return str(self.value)
