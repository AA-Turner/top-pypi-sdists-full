from enum import StrEnum


class PublicNewsSubscribeSource(StrEnum):
    FOOTER = "footer"
    NEWSLETTER_PAGE = "newsletter_page"

    def __str__(self) -> str:
        return str(self.value)
