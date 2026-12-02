from enum import StrEnum


class MigrationSource(StrEnum):
    CPANEL = "cpanel"
    DIRECTADMIN = "directadmin"
    FTP = "ftp"
    PLESK = "plesk"
    SSH = "ssh"

    def __str__(self) -> str:
        return str(self.value)
