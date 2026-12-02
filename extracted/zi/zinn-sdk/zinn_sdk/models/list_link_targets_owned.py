from enum import StrEnum


class ListLinkTargetsOwned(StrEnum):
    EXTERNAL = "external"
    OWN = "own"

    def __str__(self) -> str:
        return str(self.value)
