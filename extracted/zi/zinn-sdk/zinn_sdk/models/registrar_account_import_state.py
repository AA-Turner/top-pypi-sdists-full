from enum import StrEnum


class RegistrarAccountImportState(StrEnum):
    DONE = "done"
    IMPORTING = "importing"
    REFUSED = "refused"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
