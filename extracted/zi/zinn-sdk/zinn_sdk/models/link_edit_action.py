from enum import StrEnum


class LinkEditAction(StrEnum):
    REWRITE = "rewrite"
    UNLINK = "unlink"

    def __str__(self) -> str:
        return str(self.value)
