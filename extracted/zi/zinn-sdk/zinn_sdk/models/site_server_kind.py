from enum import StrEnum


class SiteServerKind(StrEnum):
    EDGE = "edge"
    EXTERNAL = "external"
    FLEET = "fleet"
    MANAGED = "managed"
    OWN = "own"
    PANEL = "panel"
    UNPLACED = "unplaced"

    def __str__(self) -> str:
        return str(self.value)
