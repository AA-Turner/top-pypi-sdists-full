from enum import StrEnum


class JoinPbsLibraryTeamResponse201Role(StrEnum):
    READ = "read"
    WRITE = "write"

    def __str__(self) -> str:
        return str(self.value)
