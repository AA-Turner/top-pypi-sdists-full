from enum import StrEnum


class SiteMakerDisposition(StrEnum):
    ADD_TO = "add_to"
    REPLACE = "replace"
    REVAMP = "revamp"
    WORDPRESS = "wordpress"

    def __str__(self) -> str:
        return str(self.value)
