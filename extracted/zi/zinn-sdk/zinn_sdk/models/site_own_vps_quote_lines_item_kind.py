from enum import StrEnum


class SiteOwnVpsQuoteLinesItemKind(StrEnum):
    COMPUTE_SERVER = "compute_server"

    def __str__(self) -> str:
        return str(self.value)
