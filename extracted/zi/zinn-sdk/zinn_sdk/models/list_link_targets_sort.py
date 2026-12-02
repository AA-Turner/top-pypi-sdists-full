from enum import StrEnum


class ListLinkTargetsSort(StrEnum):
    HOST = "host"
    LINKS = "links"
    POSTS = "posts"
    RECENT = "recent"
    SITES = "sites"

    def __str__(self) -> str:
        return str(self.value)
