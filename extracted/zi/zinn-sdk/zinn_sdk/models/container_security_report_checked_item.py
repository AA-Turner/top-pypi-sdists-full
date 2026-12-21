from enum import StrEnum


class ContainerSecurityReportCheckedItem(StrEnum):
    EXPOSED_FILES = "exposed_files"
    HEADERS = "headers"
    OWASP = "owasp"

    def __str__(self) -> str:
        return str(self.value)
