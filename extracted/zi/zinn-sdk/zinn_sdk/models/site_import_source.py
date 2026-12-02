from enum import StrEnum


class SiteImportSource(StrEnum):
    ARCHIVE_URL = "archive_url"
    FTP = "ftp"
    SSH = "ssh"
    WAYBACK = "wayback"

    def __str__(self) -> str:
        return str(self.value)
