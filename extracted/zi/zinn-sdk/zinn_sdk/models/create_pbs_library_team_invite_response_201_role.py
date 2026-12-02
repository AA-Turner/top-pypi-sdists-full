from enum import StrEnum


class CreatePbsLibraryTeamInviteResponse201Role(StrEnum):
    READ = "read"
    WRITE = "write"

    def __str__(self) -> str:
        return str(self.value)
