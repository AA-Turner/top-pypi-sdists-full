from enum import StrEnum


class UserTextClass(StrEnum):
    COMMUNICATION = "communication"
    STRUCTURED = "structured"
    VERBATIM = "verbatim"

    def __str__(self) -> str:
        return str(self.value)
