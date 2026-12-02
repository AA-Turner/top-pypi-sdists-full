from enum import StrEnum


class ListAdminPrivacyRequestsKind(StrEnum):
    ERASURE = "erasure"
    EXPORT = "export"

    def __str__(self) -> str:
        return str(self.value)
