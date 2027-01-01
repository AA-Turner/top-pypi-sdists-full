from enum import StrEnum

class GitHubAppPermissionGranted(StrEnum):
    NONE = "none"
    READ = "read"

    def __str__(self) -> str:
        return str(self.value)
