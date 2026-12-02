from enum import StrEnum


class AdminTicketPluginCredentialsItemKind(StrEnum):
    CPANEL = "cpanel"
    FILE_MANAGER = "file_manager"
    FTP = "ftp"
    OTHER = "other"
    TEMPORARY_ACCESS = "temporary_access"
    WP_ADMIN = "wp_admin"

    def __str__(self) -> str:
        return str(self.value)
