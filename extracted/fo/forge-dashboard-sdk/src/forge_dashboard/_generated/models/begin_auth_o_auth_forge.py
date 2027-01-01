from enum import StrEnum

class BeginAuthOAuthForge(StrEnum):
    FORGEJO = "forgejo"
    GITHUB = "github"

    def __str__(self) -> str:
        return str(self.value)
