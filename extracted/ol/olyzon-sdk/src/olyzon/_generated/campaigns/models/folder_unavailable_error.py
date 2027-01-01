from enum import StrEnum


class FolderUnavailableError(StrEnum):
    FOLDER_UNAVAILABLE = "folder_unavailable"

    def __str__(self) -> str:
        return str(self.value)
