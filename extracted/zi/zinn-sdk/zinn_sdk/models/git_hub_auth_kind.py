from enum import StrEnum


class GitHubAuthKind(StrEnum):
    APP = "app"
    PAT = "pat"

    def __str__(self) -> str:
        return str(self.value)
