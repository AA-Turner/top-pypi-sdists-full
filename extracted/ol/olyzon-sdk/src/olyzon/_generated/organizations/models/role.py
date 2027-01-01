from enum import StrEnum


class Role(StrEnum):
    ORGADMIN = "org:admin"
    ORGMEMBER = "org:member"

    def __str__(self) -> str:
        return str(self.value)
