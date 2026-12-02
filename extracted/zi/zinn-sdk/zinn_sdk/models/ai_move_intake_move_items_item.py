from enum import StrEnum


class AiMoveIntakeMoveItemsItem(StrEnum):
    DATABASES = "databases"
    DNS = "dns"
    FILES = "files"
    MAIL = "mail"
    OTHER_SITES = "other_sites"

    def __str__(self) -> str:
        return str(self.value)
