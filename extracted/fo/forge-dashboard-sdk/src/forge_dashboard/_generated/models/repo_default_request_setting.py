from enum import StrEnum

class RepoDefaultRequestSetting(StrEnum):
    AUTOUPDATEBRANCH = "autoUpdateBranch"
    REBASEBOTS = "rebaseBots"

    def __str__(self) -> str:
        return str(self.value)
