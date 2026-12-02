from enum import StrEnum


class SiteRepoSyncResolveKeep(StrEnum):
    REPOSITORY = "repository"
    SITE = "site"

    def __str__(self) -> str:
        return str(self.value)
