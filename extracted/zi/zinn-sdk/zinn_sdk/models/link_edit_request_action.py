from enum import StrEnum


class LinkEditRequestAction(StrEnum):
    REWRITE = "rewrite"
    UNLINK = "unlink"

    def __str__(self) -> str:
        return str(self.value)
